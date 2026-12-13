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
 * Il servizio cambia solo il StartType del proprio driver (nessun altro servizio).
 */
#include "iyac_servizio.h"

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
 * Torneo aperto? Se la scadenza è passata (o manca) il torneo si chiude qui: il driver torna su richiesta
 * anche se il Desktop non ha mai mandato «AVVIO chiudi» (D188: con Windows SOLO finché il torneo è aperto).
 */
BOOL IyacAvvioTorneoAperto(void)
{
    DWORD valore = 0;
    DWORD scadenza = 0;
    if (!IyacRegLeggi(IYAC_REG_TORNEO_APERTO, &valore) || valore != 1) {
        return FALSE;
    }
    if (!IyacRegLeggi(IYAC_REG_TORNEO_SCADENZA, &scadenza) || IyacOraUnix() > scadenza) {
        (void)IyacAvvioImposta(FALSE);
        return FALSE;
    }
    return TRUE;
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

BOOL IyacAvvioImposta(BOOL apri)
{
    SC_HANDLE scm;
    SC_HANDLE svc;
    BOOL ok;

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
    IyacRegScrivi(IYAC_REG_TORNEO_SCADENZA, apri ? IyacOraUnix() + IYAC_TORNEO_ORE_MAX * 3600u : 0u);
    IyacRegScrivi(IYAC_REG_TORNEO_APERTO, apri ? 1u : 0u);
    if (!apri) {
        IyacRegScrivi(IYAC_REG_RIAVVIO_RINVII, 0);
        IyacRegScrivi(IYAC_REG_RIAVVIO_FORZATO, 0);
    }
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
    if (!InitiateSystemShutdownExW(NULL, forzato ? messaggioForzato : messaggio, secondi, forzato, TRUE,
                                   SHTDN_REASON_MAJOR_APPLICATION | SHTDN_REASON_MINOR_INSTALLATION |
                                   SHTDN_REASON_FLAG_PLANNED)) {
        return GetLastError();
    }
    return 0;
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
