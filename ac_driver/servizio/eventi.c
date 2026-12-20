/*
 * ac_driver/servizio/eventi.c
 * ===========================
 * Legge dal driver il registro dall'avvio (processi, immagini, moduli del kernel) a pagine, a ogni giro
 * del campionatore e prima di ogni rapporto, e lo tiene in memoria con tetto: i primi eventi restano, poi gli ultimi.
 * Nel rapporto i percorsi hanno il nome dell'utente nascosto (\Users\nome\ diventa \Users\*\): il rapporto non
 * porta nomi di persone. Quello che il driver manda è dato non fidato: conteggi, numeri d'ordine e stringhe si controllano.
 * Funzioni coperte: SPEC D.18, D188.
 */
#include "iyac_servizio.h"

static SRWLOCK g_lock = SRWLOCK_INIT;
static IYAC_EVENT_RECORD *g_head;        /* IYAC_EVENTI_HEAD record */
static IYAC_EVENT_RECORD *g_ring;        /* IYAC_EVENTI_RING record, anello */
static ULONG g_headCount;
static ULONG g_ringStart;
static ULONG g_ringCount;
static ULONGLONG g_ringPersi;            /* eventi usciti dall'anello del servizio */
static ULONG g_nextSeq;
static ULONGLONG g_mancanti;
static IYAC_EVENTI_STATO g_stato;
static ULONG g_saltati;                  /* immagini non registrate dal driver */
static ULONGLONG g_nowIntr;              /* tempo del driver all'ultima lettura (100 ns) */
static ULONGLONG g_nowUnix;              /* ora di Windows alla stessa lettura (secondi unix) */

static ULONGLONG IyacU64(const IYAC_U64 *v)
{
    return ((ULONGLONG)v->High << 32) | v->Low;
}

static ULONGLONG IyacUnixOra(void)
{
    FILETIME ft;
    ULARGE_INTEGER t;
    GetSystemTimeAsFileTime(&ft);
    t.LowPart = ft.dwLowDateTime;
    t.HighPart = ft.dwHighDateTime;
    return (t.QuadPart - 116444736000000000ull) / 10000000ull;
}

void IyacEventiLibera(void)
{
    AcquireSRWLockExclusive(&g_lock);
    if (g_head != NULL) HeapFree(GetProcessHeap(), 0, g_head);
    if (g_ring != NULL) HeapFree(GetProcessHeap(), 0, g_ring);
    g_head = NULL;
    g_ring = NULL;
    g_headCount = g_ringStart = g_ringCount = g_nextSeq = 0;
    g_ringPersi = 0;
    g_mancanti = 0;
    g_saltati = 0;
    ZeroMemory(&g_stato, sizeof(g_stato));
    ReleaseSRWLockExclusive(&g_lock);
}

/* Aggiunge un evento già controllato: i primi restano nella parte fissa, gli altri nell'anello. */
static void IyacEventoAggiungi(const IYAC_EVENT_RECORD *r)
{
    if (g_headCount < IYAC_EVENTI_HEAD) {
        g_head[g_headCount++] = *r;
        return;
    }
    if (g_ringCount < IYAC_EVENTI_RING) {
        g_ring[(g_ringStart + g_ringCount) % IYAC_EVENTI_RING] = *r;
        g_ringCount++;
        return;
    }
    g_ring[g_ringStart] = *r;
    g_ringStart = (g_ringStart + 1) % IYAC_EVENTI_RING;
    g_ringPersi++;
}

BOOL IyacEventiAggiorna(IYAC_DRIVER *d)
{
    IYAC_EVENT_OUT *out;
    IYAC_EVENT_IN in;
    ULONG pagina;
    ULONG i;
    BOOL ok = TRUE;

    AcquireSRWLockExclusive(&g_lock);
    if (g_head == NULL) {
        g_head = (IYAC_EVENT_RECORD *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(IYAC_EVENT_RECORD) * IYAC_EVENTI_HEAD);
        g_ring = (IYAC_EVENT_RECORD *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(IYAC_EVENT_RECORD) * IYAC_EVENTI_RING);
        if (g_head == NULL || g_ring == NULL) {
            if (g_head != NULL) HeapFree(GetProcessHeap(), 0, g_head);
            if (g_ring != NULL) HeapFree(GetProcessHeap(), 0, g_ring);
            g_head = NULL;
            g_ring = NULL;
            ReleaseSRWLockExclusive(&g_lock);
            return FALSE;
        }
    }
    out = (IYAC_EVENT_OUT *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(IYAC_EVENT_OUT));
    if (out == NULL) {
        ReleaseSRWLockExclusive(&g_lock);
        return FALSE;
    }

    for (pagina = 0; pagina < IYAC_EVENTI_PAGINE_MAX; pagina++) {
        ZeroMemory(&in, sizeof(in));
        in.Header.Size = sizeof(in);
        in.Header.Version = IYAC_ABI_VERSION;
        in.FromSeq = g_nextSeq;
        if (!IyacDriverQuery(d, IOCTL_IYAC_GET_EVENTS, &in, sizeof(in), out, sizeof(*out)) ||
            out->Count > IYAC_EVENT_PER_PAGE) {
            ok = FALSE;
            break;
        }
        g_stato.letto = TRUE;
        g_stato.attivo = (out->Flags & IYAC_LOG_ACTIVE) != 0;
        g_stato.processi = (out->Flags & IYAC_LOG_PROCESS_NOTIFY) != 0;
        g_stato.immagini = (out->Flags & IYAC_LOG_IMAGE_NOTIFY) != 0;
        g_stato.moduliAllAvvio = (out->Flags & IYAC_LOG_MODULES_DONE) != 0;
        g_stato.volumeSistema = (out->Flags & IYAC_LOG_SYSTEM_VOLUME) != 0;
        g_stato.sovrascritti = out->Dropped;
        g_saltati = out->UserImagesSkipped;
        g_nowIntr = IyacU64(&out->NowTime100ns);
        g_nowUnix = IyacUnixOra();

        for (i = 0; i < out->Count; i++) {
            IYAC_EVENT_RECORD *r = &out->Records[i];
            if (r->Seq < g_nextSeq) {
                continue;                        /* già visto o fuori ordine: si ignora */
            }
            if (r->Seq > g_nextSeq) {
                g_mancanti += (ULONGLONG)(r->Seq - g_nextSeq);   /* eventi sovrascritti prima che li leggessimo */
            }
            r->Path[IYAC_EVENT_PATH_CHARS - 1] = L'\0';
            if (r->Kind < IYAC_EVENT_PROCESS_CREATE || r->Kind > IYAC_EVENT_MODULE_AT_START) {
                r->Kind = 0;
            }
            if (!g_stato.primoEventoNoto) {
                g_stato.primoEventoNoto = TRUE;
                g_stato.primoEventoMs = IyacU64(&r->Time100ns) / 10000ull;
            }
            IyacEventoAggiungi(r);
            g_nextSeq = r->Seq + 1;
        }
        if (out->Count < IYAC_EVENT_PER_PAGE || g_nextSeq >= out->NextSeq) {
            break;
        }
    }
    g_stato.mancanti = g_mancanti;
    HeapFree(GetProcessHeap(), 0, out);
    ReleaseSRWLockExclusive(&g_lock);
    return ok;
}

void IyacEventiStato(IYAC_EVENTI_STATO *s)
{
    AcquireSRWLockShared(&g_lock);
    *s = g_stato;
    ReleaseSRWLockShared(&g_lock);
}

/* \Users\nome\ -> \Users\*\ (senza distinguere maiuscole): nel rapporto non ci sono nomi di persone. */
void IyacRedigiPercorso(const WCHAR *src, WCHAR *dst, size_t dstChars)
{
    static const WCHAR users[] = L"\\users\\";   /* 7 caratteri */
    size_t i = 0;
    size_t o = 0;
    BOOL salta = FALSE;

    if (dstChars == 0) {
        return;
    }
    while (src[i] != L'\0' && o + 1 < dstChars) {
        if (salta) {
            if (src[i] == L'\\') {
                salta = FALSE;                 /* fine del nome: si riprende a copiare dal separatore */
            } else {
                i++;
                continue;
            }
        }
        dst[o++] = src[i++];
        if (!salta && o >= 7 && dst[o - 1] == L'\\' && _wcsnicmp(&dst[o - 7], users, 7) == 0 && o + 1 < dstChars) {
            dst[o++] = L'*';
            salta = TRUE;
        }
    }
    dst[o] = L'\0';
}

static const char *IyacNomeEvento(ULONG kind)
{
    switch (kind) {
    case IYAC_EVENT_PROCESS_CREATE:  return "processo_creato";
    case IYAC_EVENT_PROCESS_EXIT:    return "processo_chiuso";
    case IYAC_EVENT_IMAGE_LOAD:      return "immagine";
    case IYAC_EVENT_MODULE_AT_START: return "modulo_all_avvio";
    default:                         return "sconosciuto";
    }
}

static void IyacScriviEvento(IYAC_JSON *j, const IYAC_EVENT_RECORD *r)
{
    WCHAR path[IYAC_EVENT_PATH_CHARS];

    IyacRedigiPercorso(r->Path, path, ARRAYSIZE(path));
    IyacJsonItem(j);
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "t_ms"); IyacJsonUInt(j, IyacU64(&r->Time100ns) / 10000ull);
    IyacJsonKey(j, "tipo"); IyacJsonStr(j, IyacNomeEvento(r->Kind), 24);
    IyacJsonKey(j, "pid"); IyacJsonUInt(j, r->Pid);
    IyacJsonKey(j, "padre"); IyacJsonUInt(j, r->ParentPid);
    IyacJsonKey(j, "dimensione"); IyacJsonUInt(j, r->ImageSize);
    IyacJsonKey(j, "kernel"); IyacJsonBool(j, (r->Flags & IYAC_EVENT_KERNEL_IMAGE) != 0);
    IyacJsonKey(j, "percorso");
    if (r->Flags & IYAC_EVENT_PATH_MISSING) IyacJsonNull(j); else IyacJsonStrW(j, path, ARRAYSIZE(path));
    IyacJsonRaw(j, "}");
}

void IyacEventiScrivi(IYAC_JSON *j, IYAC_EVENTI_STATO *s)
{
    ULONG i;
    ULONG daHead;
    ULONG daRing;
    ULONGLONG totale;
    ULONGLONG scritti;

    AcquireSRWLockShared(&g_lock);
    *s = g_stato;
    daHead = (g_headCount < IYAC_EVENTI_RAPPORTO_HEAD) ? g_headCount : IYAC_EVENTI_RAPPORTO_HEAD;
    daRing = (g_ringCount < IYAC_EVENTI_RAPPORTO_RING) ? g_ringCount : IYAC_EVENTI_RAPPORTO_RING;
    totale = (ULONGLONG)g_headCount + g_ringCount + g_ringPersi;
    scritti = (ULONGLONG)daHead + daRing;

    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "attivo"); IyacJsonBool(j, s->attivo);
    IyacJsonKey(j, "processi"); IyacJsonBool(j, s->processi);
    IyacJsonKey(j, "immagini"); IyacJsonBool(j, s->immagini);
    IyacJsonKey(j, "moduli_all_avvio"); IyacJsonBool(j, s->moduliAllAvvio);
    IyacJsonKey(j, "volume_sistema"); IyacJsonBool(j, s->volumeSistema);
    IyacJsonKey(j, "avvio_unix");
    if (s->letto && g_nowUnix > g_nowIntr / 10000000ull) IyacJsonUInt(j, g_nowUnix - g_nowIntr / 10000000ull); else IyacJsonNull(j);
    IyacJsonKey(j, "totale"); IyacJsonUInt(j, totale);
    IyacJsonKey(j, "sovrascritti_driver"); IyacJsonUInt(j, s->sovrascritti);
    IyacJsonKey(j, "mancanti"); IyacJsonUInt(j, s->mancanti);
    IyacJsonKey(j, "immagini_non_registrate"); IyacJsonUInt(j, g_saltati);
    IyacJsonKey(j, "omessi_nel_rapporto"); IyacJsonUInt(j, totale - scritti);
    IyacJsonKey(j, "primo_evento_ms");
    if (s->primoEventoNoto) IyacJsonUInt(j, s->primoEventoMs); else IyacJsonNull(j);
    IyacJsonKey(j, "eventi");
    IyacJsonRaw(j, "[");
    for (i = 0; i < daHead; i++) {
        IyacScriviEvento(j, &g_head[i]);
    }
    for (i = 0; i < daRing; i++) {
        IyacScriviEvento(j, &g_ring[(g_ringStart + g_ringCount - daRing + i) % IYAC_EVENTI_RING]);
    }
    IyacJsonRaw(j, "]");
    IyacJsonRaw(j, "}");
    ReleaseSRWLockShared(&g_lock);
}
