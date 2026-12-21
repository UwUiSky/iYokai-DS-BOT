/*
 * ac_driver/servizio/main.c
 * =========================
 * Servizio Windows iYokaiAC (avvio su richiesta, LocalSystem). All'avvio si auto-controlla (autocontrollo.c). Una sessione: avvia il driver,
 * si fa proteggere, serve la pipe del Desktop, poi chiude tutto e scarica il driver.
 * `iyac_servizio.exe prova <nonce>` fa lo stesso una volta da riga di comando (serve SYSTEM) e
 * stampa il rapporto: è il modo di provarlo nella VM di test.
 * Funzioni coperte: SPEC D.18, D165.
 */
#include "iyac_servizio.h"
#define IYAC_AVVISO_DEFINISCI
#include "../include/iyac_avviso.h"   /* avviso in chiaro contro il reverse engineering (D197) */

static SERVICE_STATUS_HANDLE g_statusHandle;
static SERVICE_STATUS g_status;
static IYAC_CONTESTO g_contesto;

static void IyacImpostaStato(DWORD state, DWORD exitCode, DWORD waitHint)
{
    static DWORD checkPoint = 1;
    g_status.dwServiceType = SERVICE_WIN32_OWN_PROCESS;
    g_status.dwCurrentState = state;
    g_status.dwWin32ExitCode = exitCode;
    g_status.dwWaitHint = waitHint;
    g_status.dwControlsAccepted = (state == SERVICE_RUNNING) ? (SERVICE_ACCEPT_STOP | SERVICE_ACCEPT_SHUTDOWN) : 0;
    g_status.dwCheckPoint = (state == SERVICE_RUNNING || state == SERVICE_STOPPED) ? 0 : checkPoint++;
    if (g_statusHandle != NULL) {
        SetServiceStatus(g_statusHandle, &g_status);
    }
}

static DWORD WINAPI IyacControllo(DWORD control, DWORD eventType, LPVOID eventData, LPVOID context)
{
    UNREFERENCED_PARAMETER(eventType);
    UNREFERENCED_PARAMETER(eventData);
    UNREFERENCED_PARAMETER(context);

    switch (control) {
    case SERVICE_CONTROL_STOP:
    case SERVICE_CONTROL_SHUTDOWN:
        IyacImpostaStato(SERVICE_STOP_PENDING, NO_ERROR, 5000);
        SetEvent(g_contesto.stopEvent);
        return NO_ERROR;
    case SERVICE_CONTROL_INTERROGATE:
        return NO_ERROR;
    default:
        return ERROR_CALL_NOT_IMPLEMENTED;
    }
}

/* Avvio comune a servizio e prova. FALSE = niente sessione (il driver resta fermo). */
static BOOL IyacSessioneApri(IYAC_CONTESTO *c)
{
    ULONGLONG now = GetTickCount64();
    c->startTick = now;
    c->lastActivityTick = now;
    c->elenco.stato = IYAC_ELENCO_ASSENTE;

    /* Prima di tutto: il servizio guarda se stesso. Se è manomesso non ha ancora segreti da azzerare; i comandi con i segreti
     * riceveranno l'avviso e il servizio si fermerà. Il resto (driver, pulizia) funziona, così nessun giocatore resta bloccato. */
    IyacManomissioneControlla(c, TRUE, NULL);
    if (!IyacDriverAvvia(&c->driver)) {
        return FALSE;
    }
    /* Se la protezione non parte la sessione continua: il rapporto lo dirà. */
    IyacDriverProteggi(&c->driver);
    /* Niente chiave fissa (D197): la chiave del torneo nasce con il comando SESSIONE. Fino ad allora i rapporti dicono
     * "firma_non_disponibile". La chiave fissa dell'AC3, se è rimasta, si cancella. */
    IyacFirmaCancellaVecchia();
    /* Il registro dall'avvio e gli altri dati nel tempo si raccolgono finché la sessione dura. */
    IyacCampionatoreAvvia(&c->driver);
    IyacSmmAvvia(&c->driver);
    IyacInputAvvia();                 /* dispositivi di input (AC6) */
    IyacDmaAvvia(&c->driver);         /* IOMMU e WHEA (AC6) */
    return TRUE;
}

static void IyacSessioneChiudi(IYAC_CONTESTO *c)
{
    /* Il filo del campionatore usa il driver: si ferma prima di chiudere il device. */
    IyacSmmFerma();
    IyacInputFerma();
    IyacDmaFerma();
    IyacCampionatoreFerma();
    IyacEventiLibera();
    IyacOverlayLibera();
    IyacDriverFerma(&c->driver);
    IyacFirmaChiudi(&c->firma);
    IyacElencoLibera(&c->elenco);
}

static void WINAPI IyacServiceMain(DWORD argc, LPWSTR *argv)
{
    DWORD result;

    UNREFERENCED_PARAMETER(argc);
    UNREFERENCED_PARAMETER(argv);

    g_statusHandle = RegisterServiceCtrlHandlerExW(IYAC_SERVICE_NAME, IyacControllo, NULL);
    if (g_statusHandle == NULL) {
        return;
    }
    IyacImpostaStato(SERVICE_START_PENDING, NO_ERROR, 10000);

    g_contesto.stopEvent = CreateEventW(NULL, TRUE, FALSE, NULL);
    if (g_contesto.stopEvent == NULL) {
        IyacImpostaStato(SERVICE_STOPPED, GetLastError(), 0);
        return;
    }

    if (!IyacSessioneApri(&g_contesto)) {
        IyacSessioneChiudi(&g_contesto);
        CloseHandle(g_contesto.stopEvent);
        IyacImpostaStato(SERVICE_STOPPED, ERROR_SERVICE_DEPENDENCY_FAIL, 0);
        return;
    }

    IyacImpostaStato(SERVICE_RUNNING, NO_ERROR, 0);
    result = IyacPipeServi(&g_contesto);

    IyacImpostaStato(SERVICE_STOP_PENDING, NO_ERROR, 5000);
    IyacSessioneChiudi(&g_contesto);
    CloseHandle(g_contesto.stopEvent);
    IyacImpostaStato(SERVICE_STOPPED, g_contesto.manomissione != 0 ? IYAC_ERR_MANOMESSO : result, 0);
}

static int IyacProva(const WCHAR *nonceW)
{
    IYAC_CONTESTO c;
    IYAC_JSON report;
    char nonce[IYAC_NONCE_HEX_CHARS + 1];
    size_t i;

    ZeroMemory(&c, sizeof(c));
    if (nonceW == NULL || wcslen(nonceW) != IYAC_NONCE_HEX_CHARS) {
        fwprintf(stderr, L"uso: iyac_servizio.exe prova <nonce di 64 caratteri esadecimali minuscoli>\n");
        return 2;
    }
    for (i = 0; i < IYAC_NONCE_HEX_CHARS; i++) {
        WCHAR ch = nonceW[i];
        if (!((ch >= L'0' && ch <= L'9') || (ch >= L'a' && ch <= L'f'))) {
            fwprintf(stderr, L"nonce non valido\n");
            return 2;
        }
        nonce[i] = (char)ch;
    }
    nonce[IYAC_NONCE_HEX_CHARS] = '\0';

    if (!IyacSessioneApri(&c)) {
        IyacSessioneChiudi(&c);
        fwprintf(stderr, L"driver non disponibile (serve SYSTEM e il servizio %s installato)\n", IYAC_DRIVER_SERVICE_NAME);
        return 1;
    }
    if (c.manomissione != 0) {   /* servizio manomesso: niente rapporto, solo l'avviso */
        fwrite(c.notizia, 1, c.notiziaLen, stdout);
        fputc('\n', stdout);
        IyacSessioneChiudi(&c);
        return 3;
    }
    if (!IyacJsonInit(&report, IYAC_REPORT_MAX_BYTES)) {
        IyacSessioneChiudi(&c);
        return 1;
    }
    IyacRapportoCostruisci(&c.driver, &c.elenco, nonce, &c.firma, &report);
    fwrite(report.data, 1, report.len, stdout);
    fputc('\n', stdout);
    IyacJsonFree(&report);
    IyacSessioneChiudi(&c);
    return 0;
}

int wmain(int argc, WCHAR **argv)
{
    SERVICE_TABLE_ENTRYW table[] = {
        { (LPWSTR)IYAC_SERVICE_NAME, IyacServiceMain },
        { NULL, NULL }
    };

    volatile char avviso = ((const volatile char *)IyacAvviso)[0];   /* l'avviso resta nel file: il linker non lo toglie (D197) */
    (void)avviso;

    /* Niente DLL caricate dalla cartella corrente o dal PATH. */
    SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_SYSTEM32);

    if (argc >= 2 && wcscmp(argv[1], L"prova") == 0) {
        return IyacProva(argc >= 3 ? argv[2] : NULL);
    }
    if (!StartServiceCtrlDispatcherW(table)) {
        return (int)GetLastError();
    }
    return 0;
}
