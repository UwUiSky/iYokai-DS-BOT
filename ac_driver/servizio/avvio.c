/*
 * ac_driver/servizio/avvio.c
 * ==========================
 * Avvio del driver con Windows solo finché un torneo con l'AC è aperto (D188): il servizio porta il
 * StartType del driver a 1 (avvio di sistema: prima di ogni processo utente; non 0, perché un driver caricato dal boot loader che fallisce è molto più difficile da recuperare) all'apertura e a 3 (su richiesta) alla chiusura. Dice se il driver è
 * davvero partito con Windows e, se non è partito, avvisa il riavvio: «Riavvia ora» (10 secondi) oppure
 * conto alla rovescia di 5 minuti, rimandabile UNA volta; a T-5 (D197) riavvio forzato: dopo l'avviso chiaro del Desktop e un
 * minuto di avviso di Windows i programmi si chiudono (il lavoro non salvato si perde). Il rinvio dopo un riavvio forzato resta
 * forzato. Mai un riavvio senza avviso; mai un riavvio se il driver è già partito con Windows.
 * Funzioni coperte: SPEC D.18, D188, D197.
 *
 * D210: «torneo aperto» solo con il messaggio «apri» firmato dal server (torneo.c), salvato in HKLM e riverificato a ogni lettura
 * (firma, torneo, build, scadenza). Senza messaggio valido il torneo è chiuso. Il riavvio vuole un'autorizzazione del server.
 * Il servizio cambia solo il StartType del proprio driver (nessun altro servizio).
 */
#include "iyac_servizio.h"
#include "torneo_analisi.h"

#ifndef SHTDN_REASON_MAJOR_APPLICATION
#define SHTDN_REASON_MAJOR_APPLICATION 0x00040000
#endif
#ifndef SHTDN_REASON_MINOR_INSTALLATION
#define SHTDN_REASON_MINOR_INSTALLATION 0x00000002
#endif
#ifndef SHTDN_REASON_FLAG_PLANNED
#define SHTDN_REASON_FLAG_PLANNED 0x80000000
#endif

static BOOL IyacRegLeggi(const WCHAR *nome, DWORD *valore)
{
    DWORD size = sizeof(*valore);
    DWORD type = 0;
    return RegGetValueW(HKEY_LOCAL_MACHINE, IYAC_REG_KEY, nome, RRF_RT_REG_DWORD, &type, valore, &size) == ERROR_SUCCESS;
}

static BOOL g_registroPulito;   /* dopo PULIZIA la chiave non si ricrea */

static BOOL IyacRegScrivi(const WCHAR *nome, DWORD valore)
{
    HKEY key = NULL;
    LONG result;
    if (g_registroPulito) {
        return FALSE;
    }
    result = RegCreateKeyExW(HKEY_LOCAL_MACHINE, IYAC_REG_KEY, 0, NULL, 0, KEY_SET_VALUE, NULL, &key, NULL);
    if (result != ERROR_SUCCESS) {
        return FALSE;
    }
    result = RegSetValueExW(key, nome, 0, REG_DWORD, (const BYTE *)&valore, sizeof(valore));
    RegCloseKey(key);
    return result == ERROR_SUCCESS;
}

static BOOL IyacRegScriviBinario(const WCHAR *nome, const BYTE *dati, DWORD len)
{
    HKEY key = NULL;
    LONG result;
    if (g_registroPulito) {
        return FALSE;
    }
    result = RegCreateKeyExW(HKEY_LOCAL_MACHINE, IYAC_REG_KEY, 0, NULL, 0, KEY_SET_VALUE, NULL, &key, NULL);
    if (result != ERROR_SUCCESS) {
        return FALSE;
    }
    result = (dati != NULL && len != 0) ? RegSetValueExW(key, nome, 0, REG_BINARY, dati, len) : RegDeleteValueW(key, nome);
    RegCloseKey(key);
    return result == ERROR_SUCCESS || result == ERROR_FILE_NOT_FOUND;
}

/* Cache dell'ultima apertura verificata: la firma si ricontrolla solo se il testo salvato cambia. */
static SRWLOCK g_apertura = SRWLOCK_INIT;
static BYTE g_aperturaTesto[IYAC_TORNEO_TESTO_MAX];
static DWORD g_aperturaLen;
static DWORD g_aperturaScadenza;
static BOOL g_aperturaValida;

static BOOL IyacAperturaSalvataValida(DWORD scadenza)
{
    BYTE testo[IYAC_TORNEO_TESTO_MAX];
    DWORD len = sizeof(testo);
    DWORD type = 0;
    BOOL valida;

    ZeroMemory(testo, sizeof(testo));
    if (RegGetValueW(HKEY_LOCAL_MACHINE, IYAC_REG_KEY, IYAC_REG_TORNEO_FIRMATO, RRF_RT_REG_BINARY, &type, testo, &len) != ERROR_SUCCESS ||
        len == 0 || len > sizeof(testo)) {
        return FALSE;
    }
    AcquireSRWLockExclusive(&g_apertura);
    if (g_aperturaLen == len && g_aperturaScadenza == scadenza && memcmp(g_aperturaTesto, testo, len) == 0) {
        valida = g_aperturaValida;
    } else {
        valida = IyacTorneoAperturaValida(testo, len, scadenza);
        CopyMemory(g_aperturaTesto, testo, len);
        g_aperturaLen = len;
        g_aperturaScadenza = scadenza;
        g_aperturaValida = valida;
    }
    ReleaseSRWLockExclusive(&g_apertura);
    return valida;
}

/* Secondi Unix di adesso (bastano 32 bit fino al 2106). */
static DWORD IyacOraUnix(void)
{
    FILETIME ft;
    ULARGE_INTEGER u;
    GetSystemTimeAsFileTime(&ft);
    u.LowPart = ft.dwLowDateTime;
    u.HighPart = ft.dwHighDateTime;
    return (DWORD)((u.QuadPart - 116444736000000000ull) / 10000000ull);
}

/*
 * Torneo aperto? Solo con l'apertura firmata dal server ancora valida (D210). Se la scadenza è passata (o manca) il torneo si
 * chiude qui: il driver torna su richiesta anche se nessuno l'ha chiuso (D188: con Windows SOLO finché il torneo è aperto).
 * Un'apertura salvata che non vale (firma, torneo, build) non apre nulla, ma non si cancella: la chiude solo la scadenza.
 */
BOOL IyacAvvioTorneoAperto(void)
{
    DWORD valore = 0;
    DWORD scadenza = 0;
    if (!IyacRegLeggi(IYAC_REG_TORNEO_APERTO, &valore) || valore != 1) {
        return FALSE;
    }
    if (!IyacRegLeggi(IYAC_REG_TORNEO_SCADENZA, &scadenza) || IyacOraUnix() > scadenza) {
        (void)IyacAvvioImposta(FALSE, NULL, 0, 0);
        return FALSE;
    }
    return IyacAperturaSalvataValida(scadenza);
}

/* Il file del driver sta dove il caricatore di avvio lo cerca (System32\drivers)? Altrimenti non si cambia nulla. */
static BOOL IyacDriverNelPercorsoDiAvvio(void)
{
    WCHAR path[MAX_PATH + 32];
    UINT n = GetSystemDirectoryW(path, MAX_PATH);
    if (n == 0 || n >= MAX_PATH) {
        return FALSE;
    }
    if (wcscat_s(path, ARRAYSIZE(path), L"\\drivers\\iyac.sys") != 0) {
        return FALSE;
    }
    return GetFileAttributesW(path) != INVALID_FILE_ATTRIBUTES;
}

BOOL IyacAvvioImposta(BOOL apri, const char *firmato, size_t firmatoLen, unsigned long long scadenza)
{
    SC_HANDLE scm;
    SC_HANDLE svc;
    BOOL ok;

    /* Aprire vuole il messaggio firmato (già verificato da IyacTorneoAutorizza) e la sua scadenza, entro il tetto di 72 ore. */
    if (apri && (firmato == NULL || firmatoLen == 0 || firmatoLen > IYAC_TORNEO_TESTO_MAX || scadenza == 0 ||
                 scadenza > (unsigned long long)IyacOraUnix() + IYAC_TORNEO_ORE_MAX * 3600ull + IYAC_TORNEO_ANTICIPO_S)) {
        SetLastError(ERROR_INVALID_PARAMETER);
        return FALSE;
    }
    if (apri && !IyacDriverNelPercorsoDiAvvio()) {
        SetLastError(ERROR_FILE_NOT_FOUND);
        return FALSE;
    }
    scm = OpenSCManagerW(NULL, NULL, SC_MANAGER_CONNECT);
    if (scm == NULL) {
        return FALSE;
    }
    svc = OpenServiceW(scm, IYAC_DRIVER_SERVICE_NAME, SERVICE_CHANGE_CONFIG);
    if (svc == NULL) {
        CloseServiceHandle(scm);
        return FALSE;
    }
    /* Solo il tipo di avvio: percorso, gruppo, dipendenze e account restano come sono. */
    ok = ChangeServiceConfigW(svc, SERVICE_NO_CHANGE, apri ? SERVICE_SYSTEM_START : SERVICE_DEMAND_START,
                              SERVICE_NO_CHANGE, NULL, NULL, NULL, NULL, NULL, NULL, NULL);
    CloseServiceHandle(svc);
    CloseServiceHandle(scm);
    if (!ok) {
        return FALSE;
    }
    /* Prima il messaggio e la scadenza, poi il flag: un'apertura a metà non vale (manca la firma o non torna la scadenza). */
    IyacRegScriviBinario(IYAC_REG_TORNEO_FIRMATO, apri ? (const BYTE *)firmato : NULL, apri ? (DWORD)firmatoLen : 0u);
    IyacRegScrivi(IYAC_REG_TORNEO_SCADENZA, apri ? (DWORD)scadenza : 0u);
    IyacRegScrivi(IYAC_REG_TORNEO_APERTO, apri ? 1u : 0u);
    /* Il conto dei rinvii resta per torneo: chiudi + apri non ne regala un altro. Lo toglie la PULIZIA (chiave di registro cancellata)
     * o un riavvio riuscito (IyacAvvioCopertura). */
    return TRUE;
}

void IyacAvvioCopertura(IYAC_DRIVER *d, IYAC_COPERTURA *c)
{
    IYAC_BOOTINFO_OUT info;

    ZeroMemory(c, sizeof(*c));
    c->torneoAperto = IyacAvvioTorneoAperto();
    c->tipoAvvio = IyacDriverTipoAvvio();
    IyacRegLeggi(IYAC_REG_RIAVVIO_RINVII, &c->rinvii);

    if (IyacDriverQuery(d, IOCTL_IYAC_GET_BOOTINFO, NULL, 0, &info, sizeof(info)) &&
        (info.Flags & IYAC_BOOT_TIME_VALID) != 0) {
        ULONGLONG load = ((ULONGLONG)info.LoadTime100ns.High << 32) | info.LoadTime100ns.Low;
        c->tempiValidi = TRUE;
        c->caricatoDopoSecondi = load / 10000000ull;
        c->partitoConWindows = (c->tipoAvvio == SERVICE_SYSTEM_START && c->caricatoDopoSecondi <= IYAC_BOOT_ENTRO_SECONDI);
    }
    c->riavvioNecessario = c->torneoAperto && !c->partitoConWindows;

    /* Dopo un riavvio riuscito il conto dei rinvii riparte da zero. */
    if (c->partitoConWindows && c->rinvii != 0) {
        IyacRegScrivi(IYAC_REG_RIAVVIO_RINVII, 0);
        IyacRegScrivi(IYAC_REG_RIAVVIO_FORZATO, 0);
        c->rinvii = 0;
    }
}

void IyacCoperturaJson(IYAC_JSON *j, const IYAC_COPERTURA *c)
{
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "torneo_aperto"); IyacJsonBool(j, c->torneoAperto);
    IyacJsonKey(j, "tipo_avvio");
    if (c->tipoAvvio != MAXDWORD) IyacJsonUInt(j, c->tipoAvvio); else IyacJsonNull(j);
    IyacJsonKey(j, "caricato_dopo_secondi");
    if (c->tempiValidi) IyacJsonUInt(j, c->caricatoDopoSecondi); else IyacJsonNull(j);
    IyacJsonKey(j, "partito_con_windows"); IyacJsonBool(j, c->partitoConWindows);
    IyacJsonKey(j, "riavvio_necessario"); IyacJsonBool(j, c->riavvioNecessario);
    IyacJsonKey(j, "rinvii"); IyacJsonUInt(j, c->rinvii);
    IyacJsonRaw(j, "}");
}

static BOOL IyacPrivilegioSpegnimento(void)
{
    HANDLE token = NULL;
    TOKEN_PRIVILEGES tp;
    BOOL ok;

    if (!OpenProcessToken(GetCurrentProcess(), TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY, &token)) {
        return FALSE;
    }
    ZeroMemory(&tp, sizeof(tp));
    tp.PrivilegeCount = 1;
    tp.Privileges[0].Attributes = SE_PRIVILEGE_ENABLED;
    if (!LookupPrivilegeValueW(NULL, SE_SHUTDOWN_NAME, &tp.Privileges[0].Luid)) {
        CloseHandle(token);
        return FALSE;
    }
    ok = AdjustTokenPrivileges(token, FALSE, &tp, 0, NULL, NULL) && GetLastError() == ERROR_SUCCESS;
    CloseHandle(token);
    return ok;
}

static ULONGLONG g_forzatoScade;     /* GetTickCount64 (ms) a cui il riavvio forzato doveva partire; 0 = nessuno in attesa */
static DWORD g_riprogrammazioni;     /* quante volte il servizio ha riprogrammato un riavvio forzato annullato */

static DWORD IyacAvviaConto(DWORD secondi, BOOL forzato)
{
    static WCHAR messaggio[] =
        L"iYokai AC deve riavviare il PC per attivare il controllo fin dall'accensione del torneo. "
        L"Salva il lavoro aperto: puoi annullare con shutdown /a.";
    static WCHAR messaggioForzato[] =
        L"iYokai AC riavvia il PC tra un minuto: il torneo inizia tra poco e il controllo deve partire con Windows. "
        L"I programmi aperti verranno chiusi e il lavoro non salvato andra' perso.";
    if (!IyacPrivilegioSpegnimento()) {
        return GetLastError();
    }
    /* bForceAppsClosed: FALSE di norma (i programmi possono chiedere di salvare); TRUE solo nel riavvio forzato di T-5. */
    /* C28159 chiede di evitare il riavvio: qui è voluto (D197, l'AC deve partire con Windows), annullabile con shutdown /a. */
#ifdef _MSC_VER
#pragma warning(suppress: 28159)
#endif
    if (!InitiateSystemShutdownExW(NULL, forzato ? messaggioForzato : messaggio, secondi, forzato, TRUE,
                                   SHTDN_REASON_MAJOR_APPLICATION | SHTDN_REASON_MINOR_INSTALLATION |
                                   SHTDN_REASON_FLAG_PLANNED)) {
        return GetLastError();
    }
    /* Chi annulla con «shutdown /a» non annulla il riavvio forzato: se il PC è ancora qui dopo la scadenza, IyacAvvioVigila lo riprogramma. */
    g_forzatoScade = forzato ? GetTickCount64() + (ULONGLONG)secondi * 1000ull : 0ull;
    return 0;
}

void IyacAvvioVigila(IYAC_DRIVER *d)
{
    IYAC_COPERTURA cop;

    if (g_forzatoScade == 0 || GetTickCount64() < g_forzatoScade + IYAC_RIAVVIO_MARGINE_S * 1000ull) {
        return;
    }
    g_forzatoScade = 0;
    if (g_registroPulito || !IyacAvvioTorneoAperto() || g_riprogrammazioni >= IYAC_RIAVVIO_RIPROGRAMMA_MAX) {
        return;   /* torneo chiuso, pulizia fatta, o troppi tentativi: mai un ciclo senza fine */
    }
    IyacAvvioCopertura(d, &cop);
    if (cop.partitoConWindows) {
        return;   /* il driver è già partito con Windows: il PC è pronto */
    }
    g_riprogrammazioni++;
    IyacAvviaConto(IYAC_RIAVVIO_FORZATO_S, TRUE);
}

DWORD IyacAvvioRiavvia(IYAC_DRIVER *d, IYAC_RIAVVIO_MODO modo, DWORD secondiRinvio)
{
    DWORD rinvii = 0;
    DWORD forzato = 0;
    IYAC_COPERTURA cop;

    /* Il riavvio si chiede solo per un torneo aperto: fuori dal torneo il servizio non spegne nulla. */
    if (!IyacAvvioTorneoAperto()) {
        return IYAC_ERR_TORNEO_CHIUSO;
    }
    IyacRegLeggi(IYAC_REG_RIAVVIO_RINVII, &rinvii);
    IyacRegLeggi(IYAC_REG_RIAVVIO_FORZATO, &forzato);
    if (secondiRinvio < IYAC_RINVIO_MIN_S || secondiRinvio > IYAC_RINVIO_MAX_S) {
        return ERROR_INVALID_PARAMETER;
    }

    switch (modo) {
    case IYAC_RIAVVIO_ORA:
        return IyacAvviaConto(IYAC_RIAVVIO_ORA_S, FALSE);
    case IYAC_RIAVVIO_ATTESA:
        return IyacAvviaConto(IYAC_RIAVVIO_ATTESA_S, FALSE);
    case IYAC_RIAVVIO_FORZATO:
        /* Se il driver è già partito con Windows il PC è pronto: niente riavvio forzato. */
        IyacAvvioCopertura(d, &cop);
        if (cop.partitoConWindows) {
            return IYAC_ERR_RIAVVIO_INUTILE;
        }
        IyacRegScrivi(IYAC_REG_RIAVVIO_FORZATO, 1u);
        AbortSystemShutdownW(NULL);   /* un conto già partito si sostituisce con quello forzato */
        return IyacAvviaConto(IYAC_RIAVVIO_FORZATO_S, TRUE);
    case IYAC_RIAVVIO_RIMANDA:
        if (rinvii >= IYAC_RIAVVIO_RINVII_MAX) {
            return IYAC_ERR_RINVIO_USATO;
        }
        /* Il rinvio si conta prima: se il nuovo conto non parte, il giocatore non guadagna un altro rinvio. */
        IyacRegScrivi(IYAC_REG_RIAVVIO_RINVII, rinvii + 1u);
        AbortSystemShutdownW(NULL);
        return IyacAvviaConto(secondiRinvio, forzato == 1u);
    }
    return ERROR_INVALID_PARAMETER;
}

/* PULIZIA (D197): via tutta la chiave HKLM\SOFTWARE\iYokai\AC (torneo aperto, rinvii, Desktop registrato). Solo la nostra. */
BOOL IyacAvvioPulisciRegistro(void)
{
    LONG r;
    g_registroPulito = TRUE;
    r = RegDeleteTreeW(HKEY_LOCAL_MACHINE, IYAC_REG_KEY);
    return r == ERROR_SUCCESS || r == ERROR_FILE_NOT_FOUND;
}
