/*
 * ac_driver/servizio/driver_io.c
 * ==============================
 * Canale tra il servizio e il driver: avvia e ferma il servizio del driver (avvio su richiesta),
 * apre il device e manda gli IOCTL controllando dimensione e intestazione di ogni risposta.
 * Funzioni coperte: SPEC D.18, D165.
 */
#include "iyac_servizio.h"

#define IYAC_OPEN_RETRIES 20
#define IYAC_OPEN_WAIT_MS 150

static SC_HANDLE IyacApriServizioDriver(SC_HANDLE *scm, DWORD access)
{
    SC_HANDLE svc;
    *scm = OpenSCManagerW(NULL, NULL, SC_MANAGER_CONNECT);
    if (*scm == NULL) {
        return NULL;
    }
    svc = OpenServiceW(*scm, IYAC_DRIVER_SERVICE_NAME, access);
    if (svc == NULL) {
        CloseServiceHandle(*scm);
        *scm = NULL;
    }
    return svc;
}

DWORD IyacDriverTipoAvvio(void)
{
    SC_HANDLE scm = NULL;
    SC_HANDLE svc = IyacApriServizioDriver(&scm, SERVICE_QUERY_CONFIG);
    BYTE buffer[8192];
    DWORD needed = 0;
    DWORD result = MAXDWORD;

    if (svc == NULL) {
        return result;
    }
    if (QueryServiceConfigW(svc, (LPQUERY_SERVICE_CONFIGW)buffer, sizeof(buffer), &needed)) {
        result = ((LPQUERY_SERVICE_CONFIGW)buffer)->dwStartType;
    }
    CloseServiceHandle(svc);
    CloseServiceHandle(scm);
    return result;
}

BOOL IyacDriverQuery(IYAC_DRIVER *d, DWORD code, const void *in, DWORD inLen, void *out, DWORD outLen)
{
    DWORD returned = 0;

    if (out != NULL && outLen > 0) {
        ZeroMemory(out, outLen);
    }
    if (d->handle == INVALID_HANDLE_VALUE || d->handle == NULL) {
        return FALSE;
    }
    if (!DeviceIoControl(d->handle, code, (LPVOID)in, inLen, out, outLen, &returned, NULL)) {
        return FALSE;
    }
    if (returned != outLen) {
        return FALSE;
    }
    if (outLen >= sizeof(IYAC_HEADER)) {
        const IYAC_HEADER *h = (const IYAC_HEADER *)out;
        if (h->Size != outLen || h->Version != IYAC_ABI_VERSION) {
            return FALSE;
        }
    }
    return TRUE;
}

BOOL IyacDriverAvvia(IYAC_DRIVER *d)
{
    SC_HANDLE scm = NULL;
    SC_HANDLE svc;
    int attempt;

    ZeroMemory(d, sizeof(*d));
    d->handle = INVALID_HANDLE_VALUE;

    svc = IyacApriServizioDriver(&scm, SERVICE_START | SERVICE_QUERY_STATUS);
    if (svc == NULL) {
        return FALSE;
    }
    if (StartServiceW(svc, 0, NULL)) {
        d->serviceStarted = TRUE;
    } else if (GetLastError() == ERROR_SERVICE_ALREADY_RUNNING) {
        d->serviceStarted = TRUE;
    }
    CloseServiceHandle(svc);
    CloseServiceHandle(scm);
    if (!d->serviceStarted) {
        return FALSE;
    }

    for (attempt = 0; attempt < IYAC_OPEN_RETRIES; attempt++) {
        d->handle = CreateFileW(IYAC_USER_DEVICE_PATH, GENERIC_READ | GENERIC_WRITE, 0, NULL, OPEN_EXISTING,
                                FILE_ATTRIBUTE_NORMAL, NULL);
        if (d->handle != INVALID_HANDLE_VALUE) {
            break;
        }
        Sleep(IYAC_OPEN_WAIT_MS);
    }
    if (d->handle == INVALID_HANDLE_VALUE) {
        IyacDriverFerma(d);
        return FALSE;
    }

    if (!IyacDriverQuery(d, IOCTL_IYAC_GET_VERSION, NULL, 0, &d->version, sizeof(d->version)) ||
        d->version.AbiVersion != IYAC_ABI_VERSION) {
        IyacDriverFerma(d);
        return FALSE;
    }
    return TRUE;
}

BOOL IyacDriverProteggi(IYAC_DRIVER *d)
{
    DWORD returned = 0;
    if (d->handle == INVALID_HANDLE_VALUE) {
        return FALSE;
    }
    return DeviceIoControl(d->handle, IOCTL_IYAC_PROTECT_SELF, NULL, 0, NULL, 0, &returned, NULL);
}

void IyacDriverFerma(IYAC_DRIVER *d)
{
    SC_HANDLE scm = NULL;
    SC_HANDLE svc;
    SERVICE_STATUS status;

    if (d->handle != INVALID_HANDLE_VALUE && d->handle != NULL) {
        CloseHandle(d->handle);
    }
    d->handle = INVALID_HANDLE_VALUE;

    /*
     * Torneo aperto (StartType 1): il driver deve restare caricato fino alla chiusura del torneo,
     * altrimenti la copertura dall'avvio (D188) si perderebbe a ogni fine sessione.
     */
    if (d->serviceStarted && IyacDriverTipoAvvio() == SERVICE_SYSTEM_START) {
        d->serviceStarted = FALSE;
    }
    if (d->serviceStarted) {
        /* Fine sessione: il driver si scarica. Niente resta in memoria. */
        svc = IyacApriServizioDriver(&scm, SERVICE_STOP | SERVICE_QUERY_STATUS);
        if (svc != NULL) {
            ControlService(svc, SERVICE_CONTROL_STOP, &status);
            CloseServiceHandle(svc);
            CloseServiceHandle(scm);
        }
        d->serviceStarted = FALSE;
    }
}
