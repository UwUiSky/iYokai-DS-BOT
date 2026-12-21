/*
 * ac_driver/servizio/autocontrollo.c
 * ==================================
 * Il servizio guarda se stesso: un debugger agganciato al SUO processo o il suo codice cambiato in memoria (patch, hook inline) sono
 * una manomissione. Reazione unica e limitata (D164, D190, D210, D213): l'avviso per lo staff si firma una volta con la chiave di
 * sessione (se c'è), poi la chiave di firma, la AIK del TPM e la sfida si azzerano, non si firma più nulla e il servizio si ferma
 * quando ha consegnato l'avviso. Niente file toccati, niente ban, niente arresti, niente decisioni: lo staff decide.
 * Non guarda lo stato del sistema (il debugger del kernel resta solo un segnale del rapporto) né le DLL di Windows (gli antivirus
 * vi mettono hook leciti). Il codice si confronta col FILE del servizio, non con un valore messo alla costruzione: un'impronta
 * scritta dentro il file cambierebbe il file stesso; il file intero lo controlla già la variante del rapporto (D172).
 * Funzioni coperte: SPEC D.18 (anti-manomissione del servizio).
 * Dipende da: autocontrollo_analisi.c (logica pura)
 */
#include "iyac_servizio.h"
#include "autocontrollo_analisi.h"

#define IYAC_PROCESS_DEBUG_PORT          7u
#define IYAC_PROCESS_DEBUG_OBJECT_HANDLE 0x1Eu
#define IYAC_PROCESS_DEBUG_FLAGS         0x1Fu

#define IYAC_MANO_SEZIONE_MAX            (32u * 1024u * 1024u)   /* il nostro codice è piccolo: oltre non si confronta */
#define IYAC_MANO_RILOCAZIONI_BYTE_MAX   (4u * 1024u * 1024u)
#define IYAC_MANO_SEZIONI_MAX            96u

typedef LONG (NTAPI *IYAC_NT_QUERY_INFO_PROCESS)(HANDLE, ULONG, PVOID, ULONG, PULONG);

/* Gli indizi trovati, mai tolti fino alla fine del processo: una manomissione non si cancella staccando il debugger. */
static volatile LONG g_maschera = 0;

BOOL IyacManomesso(void)
{
    return InterlockedCompareExchange(&g_maschera, 0, 0) != 0;
}

static void IyacManoRegistra(DWORD indizi)
{
    LONG vecchio;
    LONG nuovo;

    do {
        vecchio = InterlockedCompareExchange(&g_maschera, 0, 0);
        nuovo = (LONG)((DWORD)vecchio | indizi);
    } while (InterlockedCompareExchange(&g_maschera, nuovo, vecchio) != vecchio);
}

/* Debugger agganciato al NOSTRO processo (solo lettura, quattro domande a Windows). */
static DWORD IyacManoDebugger(void)
{
    DWORD indizi = 0;
    BOOL remoto = FALSE;
    HMODULE nt;
    IYAC_NT_QUERY_INFO_PROCESS qip = NULL;

    if (IsDebuggerPresent()) indizi |= IYAC_MANO_DEBUGGER;
    if (CheckRemoteDebuggerPresent(GetCurrentProcess(), &remoto) && remoto) indizi |= IYAC_MANO_DEBUG_REMOTO;

    nt = GetModuleHandleW(L"ntdll.dll");
    if (nt != NULL) qip = (IYAC_NT_QUERY_INFO_PROCESS)(void *)GetProcAddress(nt, "NtQueryInformationProcess");
    if (qip != NULL) {
        ULONG_PTR porta = 0;
        HANDLE oggetto = NULL;
        ULONG flags = 1;     /* il valore di un processo senza debugger: se la domanda fallisce resta questo */
        ULONG lunghezza = 0;
        LONG stato;

        stato = qip(GetCurrentProcess(), IYAC_PROCESS_DEBUG_PORT, &porta, (ULONG)sizeof(porta), &lunghezza);
        if (IyacManoPortaAgganciata(stato >= 0, (unsigned long long)porta)) indizi |= IYAC_MANO_DEBUG_PORTA;

        lunghezza = 0;
        stato = qip(GetCurrentProcess(), IYAC_PROCESS_DEBUG_OBJECT_HANDLE, &oggetto, (ULONG)sizeof(oggetto), &lunghezza);
        if (IyacManoOggettoAgganciato((long)stato)) {
            indizi |= IYAC_MANO_DEBUG_OGGETTO;
            if (oggetto != NULL) CloseHandle(oggetto);   /* la domanda ne aveva aperta una copia */
        }

        lunghezza = 0;
        stato = qip(GetCurrentProcess(), IYAC_PROCESS_DEBUG_FLAGS, &flags, (ULONG)sizeof(flags), &lunghezza);
        if (IyacManoFlagsAgganciati(stato >= 0, (unsigned long)flags)) indizi |= IYAC_MANO_DEBUG_FLAGS;
    }
    return indizi;
}

/* Tutte le pagine di [p, p+len) sono in memoria e leggibili? Altrimenti non si confronta (non è un'accusa). */
static BOOL IyacManoLeggibile(const BYTE *p, size_t len)
{
    const BYTE *cursore = p;
    const BYTE *fine = p + len;

    while (cursore < fine) {
        MEMORY_BASIC_INFORMATION mbi;
        const BYTE *finePezzo;

        ZeroMemory(&mbi, sizeof(mbi));
        if (VirtualQuery(cursore, &mbi, sizeof(mbi)) == 0) return FALSE;
        if (mbi.State != MEM_COMMIT || mbi.Protect == 0 || (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)) != 0) return FALSE;
        finePezzo = (const BYTE *)mbi.BaseAddress + mbi.RegionSize;
        if (finePezzo <= cursore) return FALSE;
        cursore = finePezzo;
    }
    return TRUE;
}

/*
 * I tratti della sezione [da, da+len) (RVA) che il caricatore ha riscritto spostando l'immagine: da non confrontare. Li dà la tabella
 * delle rilocazioni dell'immagine. Un tipo di rilocazione che non conosciamo dentro la sezione: non si può dire (FALSE).
 */
static BOOL IyacManoRilocazioni(const BYTE *base, const IMAGE_NT_HEADERS *nt, DWORD da, DWORD len, IYAC_MANO_INTERVALLO **intervalli,
                                size_t *quanti)
{
    const IMAGE_DATA_DIRECTORY *dir = &nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_BASERELOC];
    IYAC_MANO_INTERVALLO *lista;
    size_t n = 0;
    size_t capienza;
    DWORD pos = 0;

    *intervalli = NULL;
    *quanti = 0;
    if (dir->Size == 0 || dir->VirtualAddress == 0) return TRUE;   /* niente rilocazioni: nulla da saltare */
    if (dir->Size > IYAC_MANO_RILOCAZIONI_BYTE_MAX || (ULONGLONG)dir->VirtualAddress + dir->Size > nt->OptionalHeader.SizeOfImage ||
        !IyacManoLeggibile(base + dir->VirtualAddress, dir->Size)) {
        return FALSE;
    }
    capienza = (size_t)(dir->Size / sizeof(WORD)) + 1u;
    lista = (IYAC_MANO_INTERVALLO *)HeapAlloc(GetProcessHeap(), 0, capienza * sizeof(*lista));
    if (lista == NULL) return FALSE;

    while (pos + sizeof(IMAGE_BASE_RELOCATION) <= dir->Size) {
        const IMAGE_BASE_RELOCATION *blocco = (const IMAGE_BASE_RELOCATION *)(base + dir->VirtualAddress + pos);
        const WORD *voci = (const WORD *)(blocco + 1);
        DWORD dimensione = blocco->SizeOfBlock;
        DWORD voce;
        DWORD quante;

        if (dimensione < sizeof(IMAGE_BASE_RELOCATION) || dimensione > dir->Size - pos) {
            HeapFree(GetProcessHeap(), 0, lista);
            return FALSE;
        }
        quante = (dimensione - (DWORD)sizeof(IMAGE_BASE_RELOCATION)) / (DWORD)sizeof(WORD);
        for (voce = 0; voce < quante; voce++) {
            DWORD tipo = (DWORD)(voci[voce] >> 12);
            DWORD rva = blocco->VirtualAddress + (DWORD)(voci[voce] & 0x0FFFu);
            DWORD larghezza;

            if (tipo == IMAGE_REL_BASED_ABSOLUTE) continue;   /* riempitivo */
            larghezza = (tipo == IMAGE_REL_BASED_DIR64) ? 8u : (tipo == IMAGE_REL_BASED_HIGHLOW) ? 4u : 0u;
            if (larghezza == 0) {
                if (rva < da + len && rva + 8u > da) {   /* un tipo che non sappiamo leggere dentro il nostro codice */
                    HeapFree(GetProcessHeap(), 0, lista);
                    return FALSE;
                }
                continue;
            }
            if (rva + larghezza <= da || rva >= da + len) continue;   /* fuori dalla sezione */
            if (rva < da || rva + larghezza > da + len || n >= capienza) {   /* a cavallo del bordo: non si può dire */
                HeapFree(GetProcessHeap(), 0, lista);
                return FALSE;
            }
            lista[n].da = (unsigned long)(rva - da);
            lista[n].lunghezza = (unsigned long)larghezza;
            n++;
        }
        pos += dimensione;
    }
    *intervalli = lista;
    *quanti = n;
    return TRUE;
}

/* Una sezione eseguibile: i byte in memoria contro quelli dello stesso tratto nel file. */
static IYAC_MANO_ESITO IyacManoSezione(const BYTE *base, const IMAGE_NT_HEADERS *nt, HANDLE file, const IMAGE_SECTION_HEADER *sezione,
                                       DWORD len)
{
    IYAC_MANO_ESITO esito = IYAC_MANO_NON_VERIFICABILE;
    IYAC_MANO_INTERVALLO *intervalli = NULL;
    size_t quanti = 0;
    BYTE *copia;
    LARGE_INTEGER posizione;
    DWORD letti = 0;

    if (len == 0 || len > IYAC_MANO_SEZIONE_MAX || (ULONGLONG)sezione->VirtualAddress + len > nt->OptionalHeader.SizeOfImage) {
        return IYAC_MANO_NON_VERIFICABILE;
    }
    if (!IyacManoLeggibile(base + sezione->VirtualAddress, len)) return IYAC_MANO_NON_VERIFICABILE;
    copia = (BYTE *)HeapAlloc(GetProcessHeap(), 0, len);
    if (copia == NULL) return IYAC_MANO_NON_VERIFICABILE;

    posizione.QuadPart = (LONGLONG)sezione->PointerToRawData;
    if (SetFilePointerEx(file, posizione, NULL, FILE_BEGIN) && ReadFile(file, copia, len, &letti, NULL) && letti == len &&
        IyacManoRilocazioni(base, nt, sezione->VirtualAddress, len, &intervalli, &quanti)) {
        esito = IyacManoConfronta(base + sezione->VirtualAddress, copia, len, intervalli, quanti);
    }
    if (intervalli != NULL) HeapFree(GetProcessHeap(), 0, intervalli);
    HeapFree(GetProcessHeap(), 0, copia);
    return esito;
}

/*
 * Il codice del servizio in memoria è quello del suo file? IYAC_MANO_DIVERSA solo se un byte fuori dalle rilocazioni è cambiato: ogni
 * altra difficoltà (file illeggibile, intestazioni strane, pagine non leggibili) è «non verificabile» e NON è una manomissione.
 */
static IYAC_MANO_ESITO IyacManoIntegritaCodice(void)
{
    const BYTE *base = (const BYTE *)GetModuleHandleW(NULL);
    const IMAGE_DOS_HEADER *dos;
    const IMAGE_NT_HEADERS *nt;
    const IMAGE_SECTION_HEADER *sezioni;
    WCHAR percorso[MAX_PATH + 1];
    DWORD n;
    HANDLE file;
    WORD i;
    BOOL trovata = FALSE;
    BOOL dubbio = FALSE;
    IYAC_MANO_ESITO esito = IYAC_MANO_NON_VERIFICABILE;

    if (base == NULL || !IyacManoLeggibile(base, sizeof(IMAGE_DOS_HEADER))) return IYAC_MANO_NON_VERIFICABILE;
    dos = (const IMAGE_DOS_HEADER *)base;
    if (dos->e_magic != IMAGE_DOS_SIGNATURE || dos->e_lfanew <= 0 || dos->e_lfanew > 0x1000) return IYAC_MANO_NON_VERIFICABILE;
    if (!IyacManoLeggibile(base + dos->e_lfanew, sizeof(IMAGE_NT_HEADERS))) return IYAC_MANO_NON_VERIFICABILE;
    nt = (const IMAGE_NT_HEADERS *)(base + dos->e_lfanew);
    if (nt->Signature != IMAGE_NT_SIGNATURE || nt->OptionalHeader.Magic != IMAGE_NT_OPTIONAL_HDR_MAGIC ||
        nt->FileHeader.NumberOfSections == 0 || nt->FileHeader.NumberOfSections > IYAC_MANO_SEZIONI_MAX) {
        return IYAC_MANO_NON_VERIFICABILE;
    }
    sezioni = IMAGE_FIRST_SECTION(nt);
    if (!IyacManoLeggibile((const BYTE *)sezioni, (size_t)nt->FileHeader.NumberOfSections * sizeof(IMAGE_SECTION_HEADER))) {
        return IYAC_MANO_NON_VERIFICABILE;
    }

    ZeroMemory(percorso, sizeof(percorso));
    n = GetModuleFileNameW(NULL, percorso, MAX_PATH);
    if (n == 0 || n >= MAX_PATH) return IYAC_MANO_NON_VERIFICABILE;
    file = CreateFileW(percorso, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL, OPEN_EXISTING,
                       FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) return IYAC_MANO_NON_VERIFICABILE;

    for (i = 0; i < nt->FileHeader.NumberOfSections; i++) {
        const IMAGE_SECTION_HEADER *s = &sezioni[i];
        DWORD len;
        IYAC_MANO_ESITO e;

        if ((s->Characteristics & IMAGE_SCN_MEM_EXECUTE) == 0 || (s->Characteristics & IMAGE_SCN_MEM_WRITE) != 0) continue;
        len = (s->Misc.VirtualSize < s->SizeOfRawData) ? s->Misc.VirtualSize : s->SizeOfRawData;
        if (len == 0) continue;
        trovata = TRUE;
        e = IyacManoSezione(base, nt, file, s, len);
        if (e == IYAC_MANO_DIVERSA) {
            esito = IYAC_MANO_DIVERSA;
            break;
        }
        if (e == IYAC_MANO_NON_VERIFICABILE) dubbio = TRUE;
    }
    CloseHandle(file);
    if (esito == IYAC_MANO_DIVERSA) return esito;
    return (trovata && !dubbio) ? IYAC_MANO_INTEGRA : IYAC_MANO_NON_VERIFICABILE;
}

static DWORD IyacManoMisura(BOOL conIntegrita)
{
    DWORD indizi = IyacManoDebugger();

    if (conIntegrita && IyacManoIntegritaCodice() == IYAC_MANO_DIVERSA) indizi |= IYAC_MANO_INTEGRITA;
    return indizi;
}

/* L'avviso: testo con i segnali e, se la chiave di sessione c'è ancora, la sua firma (stesso formato del rapporto). Una sola volta. */
static void IyacManoNotizia(IYAC_CONTESTO *c, const char *nonceHex)
{
    static const char generico[] = "{\"errore\":\"servizio_manomesso\"}";
    IYAC_JSON j;
    const char *nomi[IYAC_MANO_SEGNALI_MAX] = {0};   /* non con ZeroMemory: su un array di puntatori a const dà C4090 con /sdl */
    int n;
    int i;
    FILETIME ft;
    ULARGE_INTEGER t;

    ZeroMemory(&j, sizeof(j));
    ZeroMemory(&ft, sizeof(ft));
    GetSystemTimeAsFileTime(&ft);
    t.LowPart = ft.dwLowDateTime;
    t.HighPart = ft.dwHighDateTime;
    n = IyacManoSegnali(c->manomissione, nomi);

    c->notiziaLen = 0;
    c->notizia[0] = '\0';
    if (!IyacJsonInit(&j, IYAC_NOTIZIA_MAX - 1u)) {
        CopyMemory(c->notizia, generico, sizeof(generico));
        c->notiziaLen = sizeof(generico) - 1u;
        return;
    }
    IyacJsonRaw(&j, "{");
    IyacJsonKey(&j, "errore"); IyacJsonStr(&j, "servizio_manomesso", 32);
    IyacJsonKey(&j, "codice"); IyacJsonUInt(&j, IYAC_ERR_MANOMESSO);
    IyacJsonKey(&j, "ora_unix"); IyacJsonUInt(&j, (t.QuadPart - 116444736000000000ull) / 10000000ull);
    if (nonceHex != NULL) { IyacJsonKey(&j, "nonce"); IyacJsonStr(&j, nonceHex, IYAC_NONCE_HEX_CHARS); }
    IyacJsonKey(&j, "segnali");
    IyacJsonRaw(&j, "[");
    for (i = 0; i < n; i++) {
        IyacJsonItem(&j);
        IyacJsonStr(&j, nomi[i], 64);
    }
    IyacJsonRaw(&j, "]");
    IyacJsonRaw(&j, "}");

    if (!j.overflow && c->firma.ready) {
        BYTE firma[64];
        char hex[129];

        ZeroMemory(firma, sizeof(firma));
        if (IyacFirmaFirma(&c->firma, (const BYTE *)j.data, j.len, firma)) {   /* l'ultima firma: poi la chiave muore */
            IyacJsonRaw(&j, "\nFIRMA ");
            IyacHexEncode(firma, 64, hex);
            IyacJsonRaw(&j, hex);
            IyacJsonRaw(&j, "\nCHIAVE ");
            IyacHexEncode(c->firma.publicKey, 64, hex);
            IyacJsonRaw(&j, hex);
            IyacJsonRaw(&j, c->firma.tpm ? "\nFORNITORE tpm\n" : "\nFORNITORE software\n");
        }
    }
    if (j.overflow || j.len == 0 || j.len >= IYAC_NOTIZIA_MAX) {
        CopyMemory(c->notizia, generico, sizeof(generico));
        c->notiziaLen = sizeof(generico) - 1u;
    } else {
        CopyMemory(c->notizia, j.data, j.len);
        c->notizia[j.len] = '\0';
        c->notiziaLen = j.len;
    }
    IyacJsonFree(&j);
}

/* I segreti di sessione: chiave di firma, AIK del TPM, sfida del server. La chiave della build non resta in RAM (si toglie la
 * maschera in un buffer che IyacBuildFirma cancella subito) e dopo la manomissione IyacBuildFirma non firma più. */
static void IyacManoAzzera(IYAC_CONTESTO *c)
{
    IyacFirmaChiudi(&c->firma);
    IyacTpmChiudi();
    SecureZeroMemory(c->sfidaTorneo, sizeof(c->sfidaTorneo));
    c->sfidaValida = FALSE;
    c->sfidaTick = 0;
}

DWORD IyacManomissioneControlla(IYAC_CONTESTO *c, BOOL conIntegrita, const char *nonceHex)
{
    DWORD indizi = IyacManoMisura(conIntegrita);

    if (indizi != 0) {
        BOOL primaVolta = (c->manomissione == 0);

        IyacManoRegistra(indizi);
        c->manomissione |= indizi;
        if (primaVolta) {
            IyacManoNotizia(c, nonceHex);   /* prima: serve la chiave per firmare l'avviso */
            IyacManoAzzera(c);              /* poi: via ogni segreto */
        }
    }
    return c->manomissione;
}

void IyacManomissioneRisposta(IYAC_CONTESTO *c, IYAC_JSON *out)
{
    IyacJsonRaw(out, c->notiziaLen != 0 ? c->notizia : "{\"errore\":\"servizio_manomesso\"}");
    c->endRequested = TRUE;   /* l'avviso è consegnato: il servizio si ferma pulito */
}

int IyacManomissioneSegnali(const char **nomi, int max)
{
    const char *tutti[IYAC_MANO_SEGNALI_MAX] = {0};   /* non con ZeroMemory: array di puntatori a const → C4090 con /sdl */
    int n;
    int i;

    n = IyacManoSegnali((unsigned)InterlockedCompareExchange(&g_maschera, 0, 0), tutti);
    for (i = 0; i < n && i < max; i++) nomi[i] = tutti[i];
    return i;
}
