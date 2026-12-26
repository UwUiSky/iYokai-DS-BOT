/*
 * ac_driver/tests/finto/dll_finte.c
 * =================================
 * Solo per le prove con Wine: `tbs.dll`, `wevtapi.dll` e `ncrypt.dll` finte (una per compilazione, con -DFINTA_TBS, -DFINTA_WEVTAPI o
 * -DFINTA_NCRYPT). Fanno finta che ci siano un TPM e il registro eventi, così i due servizi, C e Rust, passano da tutte le strade.
 * Ogni domanda va in fondo al file IYAC_TRACCIA: i due servizi devono chiedere le stesse cose. Le chiavi ECDSA sono vere (bcrypt).
 * Funzioni coperte: D205, D237
 */
#define _WIN32_WINNT 0x0A00
#include <windows.h>
#include <winternl.h>
#include <bcrypt.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void Traccia(const char *formato, ...)
{
    const char *nome = getenv("IYAC_TRACCIA");
    FILE *f = nome != NULL ? fopen(nome, "ab") : NULL;
    va_list a;
    if (f == NULL) return;
    va_start(a, formato);
    vfprintf(f, formato, a);
    va_end(a);
    fputc('\n', f);
    fclose(f);
}
static const char *Hex(const void *dati, DWORD n)
{
    static __thread char t[4100];
    DWORD i;
    if (dati == NULL) return "-";
    for (i = 0; i < n && i < 2048; i++) sprintf(t + 2 * i, "%02x", ((const BYTE *)dati)[i]);
    t[2 * i] = 0;
    return t;
}

#ifdef FINTA_TBS
/*
 * Ciò che Wine non ha o dà vuoto: variabili UEFI, tabelle SMBIOS e WSMT, elenco a blocchi degli oggetti con nome, indirizzi degli oggetti. Questa DLL si carica prima di `main` nei due servizi e mette le
 * sue copie nella tabella delle funzioni importate del programma. Il C le chiede per nome: vedi `driver_finto.c`.
 */
LONG WINAPI VariabiliUefi(ULONG classe, BYTE *b, ULONG *n)
{
    static const WCHAR *nomi[] = {L"SecureBoot", L"BootOrder", L"Boot0000", L"dbx", L"NomeMoltoLungoChePassaIlTettoDeiQuarantottoCaratteriDelRapporto",
                                  L"Lojax\\\"strano", L"NataDopo"};
    /* L'ultima compare quando la prova crea quel file: variabile nuova in sessione. */
    unsigned quante = ARRAYSIZE(nomi) - (GetFileAttributesA("C:\\nata.txt") == INVALID_FILE_ATTRIBUTES), i;
    ULONG serve = 0, qui = 0;
    if (classe != 1) return (LONG)0xC000000D;
    for (i = 0; i < quante; i++) serve += (20 + 2 * ((ULONG)wcslen(nomi[i]) + 1) + 3) & ~3u;
    if (b == NULL || *n < serve) { *n = serve; return (LONG)0xC0000023; }
    memset(b, 0, serve);
    for (i = 0; i < quante; i++) {
        ULONG byte = (20 + 2 * ((ULONG)wcslen(nomi[i]) + 1) + 3) & ~3u;
        *(ULONG *)(b + qui) = i + 1 < quante ? byte : 0;
        memset(b + qui + 4, 0x11 * (i + 1), 15);
        b[qui + 19] = 0x0A;
        memcpy(b + qui + 20, nomi[i], 2 * wcslen(nomi[i]));
        qui += byte;
    }
    *n = serve;
    CloseHandle(CreateFileA("C:\\lette.txt", GENERIC_WRITE, 7, NULL, CREATE_ALWAYS, 0, NULL));   /* lo dice alla prova */
    return 0;
}
typedef struct { UNICODE_STRING nome, tipo; } VOCE;
typedef LONG(WINAPI *ELENCO)(HANDLE, void *, ULONG, BOOLEAN, BOOLEAN, ULONG *, ULONG *);
/* Wine ne dà uno alla volta: qui se ne mettono 3 per blocco, come fa Windows, con STATUS_MORE_ENTRIES finché ce ne sono. */
LONG WINAPI ElencoOggetti(HANDLE h, void *b, ULONG n, BOOLEAN uno, BOOLEAN capo, ULONG *dove, ULONG *avuti)
{
    static ELENCO vera;
    VOCE *voci = (VOCE *)b;
    BYTE *testi = (BYTE *)b + 4 * sizeof(VOCE);
    LONG st = 0;
    int i;
    if (vera == NULL) vera = (ELENCO)(void *)GetProcAddress(GetModuleHandleA("ntdll.dll"), "NtQueryDirectoryObject");
    if (uno || n < 32768) return (LONG)0xC000000D;
    memset(voci, 0, 4 * sizeof(VOCE));
    for (i = 0; i < 3; i++) {
        BYTE una[4096];
        const VOCE *v = (const VOCE *)una;
        st = vera(h, una, sizeof(una), TRUE, capo && i == 0, dove, avuti);
        if (st < 0) break;
        voci[i] = *v;
        voci[i].nome.Buffer = (WCHAR *)testi;
        memcpy(testi, v->nome.Buffer, v->nome.Length + 2);
        testi += v->nome.Length + 2;
        voci[i].tipo.Buffer = (WCHAR *)testi;
        memcpy(testi, v->tipo.Buffer, v->tipo.Length + 2);
        testi += v->tipo.Length + 2;
    }
    return st < 0 ? (i == 0 ? st : 0) : 0x105;
}
/*
 * La tabella degli handle: Wine lascia gli indirizzi a zero, come può fare Windows 11 24H2. Con IYAC_INDIRIZZI gli oggetti degli overlay ne
 * hanno uno finto, uguale per chi tiene lo stesso oggetto.
 */
typedef struct { void *oggetto; ULONG_PTR pid, handle; ULONG accesso; USHORT traccia, tipo; ULONG attributi, resto; } HANDLE_VISTO;
typedef struct { ULONG_PTR quanti, resto; HANDLE_VISTO voci[1]; } HANDLE_TUTTI;
typedef LONG(WINAPI *INFO)(ULONG, void *, ULONG, ULONG *);
typedef LONG(WINAPI *NOME)(HANDLE, ULONG, void *, ULONG, ULONG *);
LONG WINAPI InfoSistema(ULONG classe, void *b, ULONG n, ULONG *avuti)
{
    HMODULE nt = GetModuleHandleA("ntdll.dll");
    LONG st = ((INFO)(void *)GetProcAddress(nt, "NtQuerySystemInformation"))(classe, b, n, avuti);
    NOME nome = (NOME)(void *)GetProcAddress(nt, "NtQueryObject");
    HANDLE_TUTTI *t = (HANDLE_TUTTI *)b;
    ULONG_PTR i;
    if (classe != 64 || st < 0 || getenv("IYAC_INDIRIZZI") == NULL) return st;
    for (i = 0; i < t->quanti; i++) {
        BYTE dati[2048];
        UNICODE_STRING *u = (UNICODE_STRING *)dati;
        HANDLE p = OpenProcess(PROCESS_DUP_HANDLE, FALSE, (DWORD)t->voci[i].pid), h = NULL;
        ULONG visti, k;
        ULONG_PTR somma = 0xFFFF8000;
        if (p == NULL) continue;
        if (DuplicateHandle(p, (HANDLE)t->voci[i].handle, GetCurrentProcess(), &h, 0, FALSE, DUPLICATE_SAME_ACCESS)) {
            if (nome(h, 1, dati, sizeof(dati), &visti) >= 0 && u->Buffer != NULL && u->Length < 1024) {
                for (k = 0; k < u->Length / 2u; k++) somma = somma * 31 + u->Buffer[k];
                u->Buffer[u->Length / 2u] = 0;
                if (wcsstr(u->Buffer, L"Overlay") != NULL) t->voci[i].oggetto = (void *)somma;
            }
            CloseHandle(h);
        }
        CloseHandle(p);
    }
    return st;
}
static UINT WINAPI Tabella(DWORD fornitore, DWORD quale, BYTE *b, DWORD n)
{
    static BYTE dati[8192];
    DWORD byte = 0;
    if (fornitore == 0x52534D42 && getenv("IYAC_SMBIOS") != NULL) {   /* RSMB */
        FILE *f = fopen(getenv("IYAC_SMBIOS"), "rb");
        if (f != NULL) { byte = (DWORD)fread(dati, 1, sizeof(dati), f); fclose(f); }
    } else if (fornitore == 0x41435049 && quale == 0x544D5357) {   /* ACPI, WSMT */
        memset(dati, 0, 40);
        memcpy(dati, "WSMT", 4);
        dati[4] = 40;
        dati[36] = 5;
        byte = 40;
    }
    if (b != NULL && n >= byte) memcpy(b, dati, byte);
    return byte;
}
static void Devia(const char *nome, void *dove)
{
    BYTE *base = (BYTE *)GetModuleHandleA(NULL);
    IMAGE_NT_HEADERS64 *nt = (IMAGE_NT_HEADERS64 *)(base + ((IMAGE_DOS_HEADER *)base)->e_lfanew);
    IMAGE_IMPORT_DESCRIPTOR *d = (IMAGE_IMPORT_DESCRIPTOR *)(base + nt->OptionalHeader.DataDirectory[1].VirtualAddress);
    for (; d->Name != 0; d++) {
        ULONGLONG *nomi = (ULONGLONG *)(base + d->OriginalFirstThunk), *dove_sono = (ULONGLONG *)(base + d->FirstThunk);
        for (; *nomi != 0; nomi++, dove_sono++) {
            DWORD prima;
            if ((*nomi >> 63) != 0 || strcmp((char *)base + *nomi + 2, nome) != 0) continue;
            VirtualProtect(dove_sono, 8, PAGE_READWRITE, &prima);
            *dove_sono = (ULONGLONG)dove;
            VirtualProtect(dove_sono, 8, prima, &prima);
        }
    }
}
BOOL WINAPI DllMain(HINSTANCE h, DWORD perche, void *r)
{
    (void)h; (void)r;
    if (perche == DLL_PROCESS_ATTACH) {
        Devia("NtEnumerateSystemEnvironmentValuesEx", (void *)VariabiliUefi);
        Devia("NtQueryDirectoryObject", (void *)ElencoOggetti);
        Devia("NtQuerySystemInformation", (void *)InfoSistema);
        Devia("GetSystemFirmwareTable", (void *)Tabella);
    }
    return TRUE;
}

static int g_contesto;
UINT32 WINAPI Tbsi_Context_Create(const UINT32 *p, void **c)
{
    if (getenv("IYAC_TCG") == NULL) return 0x8028400Fu;   /* TBS_E_TPM_NOT_FOUND */
    if (p[0] != 2 || (p[1] & 4u) == 0) Traccia("contesto sbagliato %u %u", p[0], p[1]);
    *c = &g_contesto;
    return 0;
}
UINT32 WINAPI Tbsip_Context_Close(void *c) { return c == &g_contesto ? 0 : 1; }
UINT32 WINAPI Tbsi_GetDeviceInfo(UINT32 n, UINT32 *i)
{
    if (n != 16) return 1;
    i[0] = 1; i[1] = 2; i[2] = 3; i[3] = 0;
    return 0;
}
UINT32 WINAPI Tbsi_Get_TCG_Log(void *c, BYTE *b, UINT32 *n)
{
    FILE *f = fopen(getenv("IYAC_TCG"), "rb");
    long byte;
    (void)c;
    if (f == NULL) return 1;
    fseek(f, 0, SEEK_END);
    byte = ftell(f);
    rewind(f);
    if (b != NULL && *n >= (UINT32)byte) byte = (long)fread(b, 1, byte, f);
    fclose(f);
    *n = (UINT32)byte;
    return 0;
}
UINT32 WINAPI Tbsip_Submit_Command(void *c, UINT32 l, UINT32 p, const BYTE *cmd, UINT32 nc, BYTE *r, UINT32 *nr)
{
    /* TPM2_GetCapability: costruttore INTC, testo «Finto», firmware 1.2. */
    static const DWORD v[][2] = {{0x105, 0x494E5443}, {0x106, 0x46696E74}, {0x107, 0x6F000000}, {0x10B, 0x00010002}, {0x10C, 3}};
    BYTE *q = r + 19;
    unsigned i, k;
    (void)c;
    Traccia("tpm %u %u %s", l, p, Hex(cmd, nc));
    memcpy(r, "\x80\x01\0\0\0\0\0\0\0\0\0\0\0\0\x06\0\0\0\x05", 19);
    for (i = 0; i < 5; i++) for (k = 0; k < 8; k++) *q++ = (BYTE)(v[i][k / 4] >> (24 - 8 * (k % 4)));
    r[5] = (BYTE)(q - r);
    *nr = (UINT32)(q - r);
    return 0;
}
#endif

#ifdef FINTA_WEVTAPI
/* Tre voci per ricerca, con un testo ciascuna. */
typedef struct { int tipo; int resta; } FINTO;
HANDLE WINAPI EvtQuery(HANDLE s, LPCWSTR canale, LPCWSTR domanda, DWORD flag)
{
    FINTO *f = calloc(1, sizeof(*f));
    (void)s;
    Traccia("eventi %ls %ls %lx", canale, domanda, flag & ~0x100ul);
    f->resta = 3;
    return f;
}
HANDLE WINAPI EvtCreateRenderContext(DWORD n, LPCWSTR *p, DWORD flag)
{
    Traccia("valore %lu %ls %lu", n, p[0], flag);
    return calloc(1, sizeof(FINTO));
}
BOOL WINAPI EvtNext(HANDLE q, DWORD n, HANDLE *e, DWORD attesa, DWORD flag, DWORD *avuti)
{
    FINTO *f = q;
    (void)attesa; (void)flag;
    for (*avuti = 0; f->resta > 0 && *avuti < n; f->resta--) {
        FINTO *v = calloc(1, sizeof(*v));
        v->resta = f->resta;
        e[(*avuti)++] = v;
    }
    if (*avuti == 0) SetLastError(ERROR_NO_MORE_ITEMS);
    return *avuti != 0;
}
BOOL WINAPI EvtRender(HANDLE c, HANDLE e, DWORD flag, DWORD byte, void *b, DWORD *usati, DWORD *n)
{
    static const WCHAR *testi[] = {L"\\SystemRoot\\System32\\drivers\\finto.sys", L"C:\\Users\\Mario\\a.sys", L"\\??\\C:\\windows\\win.ini"};
    WCHAR *t = (WCHAR *)((BYTE *)b + 16);
    (void)c; (void)flag; (void)byte;
    wcscpy(t, testi[((FINTO *)e)->resta - 1]);
    *(WCHAR **)b = t;
    ((DWORD *)b)[2] = 0;
    ((DWORD *)b)[3] = 1;   /* EvtVarTypeString */
    *usati = 16 + 2 * ((DWORD)wcslen(t) + 1);
    *n = 1;
    return TRUE;
}
BOOL WINAPI EvtClose(HANDLE h) { free(h); return TRUE; }
#endif

#ifdef FINTA_NCRYPT
typedef struct { int tpm; int chiave; int finita; int nominata; BCRYPT_ALG_HANDLE a; BCRYPT_KEY_HANDLE k; } FINTO;

LONG WINAPI NCryptOpenStorageProvider(ULONG_PTR *h, LPCWSTR nome, DWORD flag)
{
    FINTO *f = calloc(1, sizeof(*f));
    f->tpm = wcsstr(nome, L"Platform") != NULL && getenv("IYAC_TCG") != NULL;
    if (!f->tpm && wcsstr(nome, L"Platform") != NULL) { free(f); return (LONG)0x80090030; }   /* NTE_DEVICE_NOT_READY */
    Traccia("fornitore %ls %lx", nome, flag);
    *h = (ULONG_PTR)f;
    return 0;
}
LONG WINAPI NCryptOpenKey(ULONG_PTR p, ULONG_PTR *h, LPCWSTR nome, DWORD tipo, DWORD flag)
{
    (void)p; (void)h; (void)tipo;
    Traccia("apri chiave %ls %lx", nome, flag);
    return (LONG)0x80090016;   /* NTE_BAD_KEYSET */
}
LONG WINAPI NCryptDeleteKey(ULONG_PTR h, DWORD flag) { (void)h; Traccia("cancella %lx", flag); return 0; }
LONG WINAPI NCryptCreatePersistedKey(ULONG_PTR p, ULONG_PTR *h, LPCWSTR alg, LPCWSTR nome, DWORD tipo, DWORD flag)
{
    FINTO *f = calloc(1, sizeof(*f));
    Traccia("chiave nuova %ls %ls %lu %lx", alg, nome != NULL ? nome : L"-", tipo, flag);
    f->tpm = ((FINTO *)p)->tpm;
    f->chiave = 1 + (wcscmp(alg, L"RSA") == 0);
    if (f->chiave == 1) {
        BCryptOpenAlgorithmProvider(&f->a, BCRYPT_ECDSA_P256_ALGORITHM, NULL, 0);
        BCryptGenerateKeyPair(f->a, &f->k, 256, 0);
    }
    *h = (ULONG_PTR)f;
    return 0;
}
LONG WINAPI NCryptSetProperty(ULONG_PTR h, LPCWSTR nome, BYTE *v, DWORD n, DWORD flag)
{
    Traccia("scrivi %d %ls %s %lx", ((FINTO *)h)->chiave, nome, Hex(v, n), flag);
    return 0;
}
LONG WINAPI NCryptFinalizeKey(ULONG_PTR h, DWORD flag)
{
    FINTO *f = (FINTO *)h;
    Traccia("pronta %d %lx", f->chiave, flag);
    f->finita = 1;
    return f->k != NULL ? BCryptFinalizeKeyPair(f->k, 0) : 0;
}
LONG WINAPI NCryptExportKey(ULONG_PTR h, ULONG_PTR e, LPCWSTR tipo, BCryptBufferDesc *p, BYTE *b, DWORD n, DWORD *avuti, DWORD flag)
{
    (void)e; (void)p;
    Traccia("esporta %ls %lx", tipo, flag);
    return BCryptExportKey(((FINTO *)h)->k, NULL, tipo, b, n, avuti, 0);
}
LONG WINAPI NCryptSignHash(ULONG_PTR h, void *p, BYTE *d, DWORD nd, BYTE *f, DWORD nf, DWORD *avuti, DWORD flag)
{
    (void)p;
    Traccia("firma %lu %lu %lx", nd, nf, flag);
    return BCryptSignHash(((FINTO *)h)->k, NULL, d, nd, f, nf, avuti, 0);
}
LONG WINAPI NCryptGetProperty(ULONG_PTR h, LPCWSTR nome, BYTE *v, DWORD n, DWORD *avuti, DWORD flag)
{
    char t[300];
    if (wcscmp(nome, L"PCP_EKNVCERT") == 0) return (LONG)0x80090011;   /* NTE_NOT_FOUND: così si prova anche quello di Windows */
    sprintf(t, "finto:%ls", nome);
    *avuti = wcsstr(nome, L"IDACTIVATION") != NULL ? 32 : 250;
    if (v == NULL) return 0;
    Traccia("leggi %d %ls %lx", ((FINTO *)h)->chiave, nome, flag);
    if (n < *avuti) return (LONG)0x80090028;
    memset(v, 0x5A, *avuti);
    memcpy(v, t, strlen(t) < *avuti ? strlen(t) : *avuti);
    return 0;
}
LONG WINAPI NCryptCreateClaim(ULONG_PTR s, ULONG_PTR a, DWORD tipo, BCryptBufferDesc *p, BYTE *b, DWORD n, DWORD *avuti, DWORD flag)
{
    DWORD testa[6] = {0x5344414B, 1, 24, 32, 32, 36}, i;
    *avuti = 24 + 100;
    if (b == NULL) return 0;
    Traccia("dichiarazione %d %d %lu %lx", ((FINTO *)s)->chiave, a != 0 ? ((FINTO *)a)->chiave : 0, tipo, flag);
    for (i = 0; i < p->cBuffers; i++) Traccia("  pezzo %lu %lu %s", p->pBuffers[i].BufferType, p->pBuffers[i].cbBuffer, p->pBuffers[i].cbBuffer == 4 ? Hex(p->pBuffers[i].pvBuffer, 4) : "");
    if (n < *avuti) return (LONG)0x80090028;
    memset(b, 0x33, *avuti);
    memcpy(b, testa, 24);
    memcpy(b + 24, p->pBuffers[p->cBuffers - 1].pvBuffer, 32);   /* il nonce chiesto: nel rapporto si vede su che cosa è fatta */
    return 0;
}
LONG WINAPI NCryptFreeObject(ULONG_PTR h)
{
    FINTO *f = (FINTO *)h;
    if (f->k != NULL) BCryptDestroyKey(f->k);
    if (f->a != NULL) BCryptCloseAlgorithmProvider(f->a, 0);
    free(f);
    return 0;
}
#endif
