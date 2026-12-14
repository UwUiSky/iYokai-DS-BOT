/*
 * ac_driver/servizio/campionatore.c
 * =================================
 * Un solo filo, acceso con la sessione e spento prima di chiudere il driver: ogni IYAC_CAMPIONE_MS
 * aggiorna ciò che si deve seguire nel tempo (per ora il registro dall'avvio letto dal driver).
 * Non prende mai decisioni: legge e accumula.
 * Funzioni coperte: SPEC D.18, D188.
 */
#include "iyac_servizio.h"

#define IYAC_CAMPIONATORE_ATTESA_STOP_MS INFINITE

static HANDLE g_thread;
static HANDLE g_ferma;
static IYAC_DRIVER *g_driver;

static DWORD WINAPI IyacCampionatoreFilo(LPVOID parametro)
{
    UNREFERENCED_PARAMETER(parametro);
    for (;;) {
        if (WaitForSingleObject(g_ferma, IYAC_CAMPIONE_MS) != WAIT_TIMEOUT) {
            break;   /* fermato (o evento non valido): si esce */
        }
        IyacEventiAggiorna(g_driver);
        IyacOverlayCampiona();
        IyacPcieCampiona(g_driver);
        IyacAvvioVigila(g_driver);
    }
    return 0;
}

BOOL IyacCampionatoreAvvia(IYAC_DRIVER *d)
{
    if (g_thread != NULL) {
        return TRUE;
    }
    g_driver = d;
    g_ferma = CreateEventW(NULL, TRUE, FALSE, NULL);
    if (g_ferma == NULL) {
        return FALSE;
    }
    g_thread = CreateThread(NULL, 0, IyacCampionatoreFilo, NULL, 0, NULL);
    if (g_thread == NULL) {
        CloseHandle(g_ferma);
        g_ferma = NULL;
        return FALSE;
    }
    return TRUE;
}

void IyacCampionatoreFerma(void)
{
    if (g_thread == NULL) {
        return;
    }
    SetEvent(g_ferma);
    WaitForSingleObject(g_thread, IYAC_CAMPIONATORE_ATTESA_STOP_MS);
    CloseHandle(g_thread);
    CloseHandle(g_ferma);
    g_thread = NULL;
    g_ferma = NULL;
    g_driver = NULL;
}
