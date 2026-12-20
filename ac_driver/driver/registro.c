/*
 * ac_driver/driver/registro.c
 * ===========================
 * Registro dall'avvio (D188): processi creati e chiusi, driver e immagini caricate fuori dalle cartelle
 * di Windows, moduli del kernel già presenti quando il driver parte. Le callback di sistema OSSERVANO
 * soltanto: non fermano un processo, non cambiano nulla, non toccano la memoria di altri.
 * I dati stanno in un buffer di pool non paginato con tetto fisso: i primi IYAC_EVENT_HEAD eventi restano
 * (sono quelli dell'avvio), poi un anello di IYAC_EVENT_RING eventi in cui il più vecchio lascia posto al nuovo.
 * Il servizio li legge a pagine con IOCTL_IYAC_GET_EVENTS e li porta nel rapporto.
 * Funzioni coperte: SPEC D.18, D188.
 *
 * Le callback girano a PASSIVE_LEVEL (con gli APC speciali bloccati): dentro il blocco a spin si copia
 * soltanto un record già pronto, senza chiamare altro.
 * Dentro il blocco a spin (DISPATCH_LEVEL) si tocca solo memoria non paginata: il registro stesso e la sua
 * pagina di appoggio. L'uscita dell'IOCTL (memoria paginata) si scrive dopo, fuori dal blocco.
 */
#include "iyac.h"

#ifndef PS_IMAGE_NOTIFY_CONFLICTING_ARCHITECTURE
#define PS_IMAGE_NOTIFY_CONFLICTING_ARCHITECTURE 0x1
#endif

/* Percorsi già visti (impronta di 64 bit del percorso in minuscolo): ogni DLL di terzi si registra una volta sola. */
#define IYAC_SEEN_SLOTS 4096u
/* Moduli del kernel registrati all'avvio: non devono riempire la parte fissa del buffer. */
#define IYAC_MODULES_LOG_MAX (IYAC_EVENT_HEAD / 2u)

typedef struct _IYAC_LOG {
    KSPIN_LOCK Lock;
    ULONG NextSeq;                       /* sotto Lock */
    volatile LONG Stopping;
    volatile LONG UserImagesSkipped;
    ULONG Flags;                         /* IYAC_LOG_*, scritto solo da IyacLogInit */
    NTSTATUS ProcessStatus;
    NTSTATUS ImageStatus;
    ULONGLONG Seen[IYAC_SEEN_SLOTS];     /* sotto Lock */
    IYAC_EVENT_RECORD Records[IYAC_EVENT_MAX];
    FAST_MUTEX CollectLock;              /* una lettura alla volta usa la pagina di appoggio */
    IYAC_EVENT_RECORD Page[IYAC_EVENT_PER_PAGE];   /* sotto CollectLock: copia fatta sotto Lock */
} IYAC_LOG;

static IYAC_LOG *g_Log;

/* Cartelle di Windows: le immagini di utente lì dentro si contano e non si registrano. */
static const WCHAR *const g_WindowsPaths[] = {
    L"\\windows\\system32\\",
    L"\\windows\\syswow64\\",
    L"\\windows\\winsxs\\",
    L"\\windows\\systemapps\\",
    L"\\windows\\microsoft.net\\",
};

#ifdef ALLOC_PRAGMA
#pragma alloc_text(PAGE, IyacLogInit)
#pragma alloc_text(PAGE, IyacLogShutdown)
#endif

static WCHAR
IyacLower(_In_ WCHAR c)
{
    return (c >= L'A' && c <= L'Z') ? (WCHAR)(c - L'A' + L'a') : c;
}

/* Il percorso NT \Device\HarddiskVolumeN\Windows\System32\... sta in una cartella di Windows? */
static BOOLEAN
IyacIsWindowsPath(_In_reads_(Chars) const WCHAR *Path, _In_ ULONG Chars)
{
    ULONG start = 0;
    ULONG slashes = 0;
    ULONG i;
    ULONG p;

    /* Si salta «\Device\HarddiskVolumeN»: dopo il terzo separatore comincia il percorso sul volume. */
    for (i = 0; i < Chars; i++) {
        if (Path[i] == L'\\') {
            slashes++;
            if (slashes == 3) {
                start = i;
                break;
            }
        }
    }
    if (slashes < 3) {
        return FALSE;
    }
    for (p = 0; p < RTL_NUMBER_OF(g_WindowsPaths); p++) {
        const WCHAR *prefix = g_WindowsPaths[p];
        ULONG k = 0;
        while (prefix[k] != L'\0' && start + k < Chars && IyacLower(Path[start + k]) == prefix[k]) {
            k++;
        }
        if (prefix[k] == L'\0') {
            return TRUE;
        }
    }
    return FALSE;
}

/* Impronta FNV-1a a 64 bit del percorso in minuscolo. */
static ULONGLONG
IyacHashPath(_In_reads_(Chars) const WCHAR *Path, _In_ ULONG Chars)
{
    ULONGLONG hash = 14695981039346656037ull;
    ULONG i;
    for (i = 0; i < Chars; i++) {
        hash ^= (ULONGLONG)IyacLower(Path[i]);
        hash *= 1099511628211ull;
    }
    return hash;
}

/* Prima volta che si vede questo percorso? Se sì lo segna. */
static BOOLEAN
IyacFirstSeen(_In_ ULONGLONG Hash)
{
    KIRQL irql;
    BOOLEAN first;
    ULONG slot;

    if (Hash == 0) {
        Hash = 1;
    }
    slot = (ULONG)(Hash % IYAC_SEEN_SLOTS);
    KeAcquireSpinLock(&g_Log->Lock, &irql);
    first = (BOOLEAN)(g_Log->Seen[slot] != Hash);
    g_Log->Seen[slot] = Hash;
    KeReleaseSpinLock(&g_Log->Lock, irql);
    return first;
}

/* Aggiunge un evento. Il record si prepara fuori dal blocco a spin; dentro si copia soltanto. */
static VOID
IyacLogAdd(_In_ ULONG Kind, _In_ ULONG Pid, _In_ ULONG ParentPid, _In_reads_opt_(Chars) const WCHAR *Path,
           _In_ ULONG Chars, _In_ ULONG ImageSize, _In_ ULONG ExtraFlags)
{
    IYAC_EVENT_RECORD record;
    ULONG slot;
    ULONG i;
    KIRQL irql;
    IYAC_LOG *log = g_Log;

    if (log == NULL || log->Stopping != 0) {
        return;
    }

    RtlZeroMemory(&record, sizeof(record));
    record.Kind = Kind;
    record.Pid = Pid;
    record.ParentPid = ParentPid;
    record.ImageSize = ImageSize;
    record.Flags = ExtraFlags;
    IyacSetU64(&record.Time100ns, KeQueryInterruptTime());

    if (Path == NULL || Chars == 0) {
        record.Flags |= IYAC_EVENT_PATH_MISSING;
    } else {
        for (i = 0; i < Chars && Path[i] != L'\0'; i++) {
            if (i + 1 >= IYAC_EVENT_PATH_CHARS) {
                record.Flags |= IYAC_EVENT_PATH_TRUNCATED;
                break;
            }
            record.Path[i] = Path[i];
        }
    }

    KeAcquireSpinLock(&log->Lock, &irql);
    record.Seq = log->NextSeq;
    slot = (record.Seq < IYAC_EVENT_HEAD) ? record.Seq : IYAC_EVENT_HEAD + (record.Seq - IYAC_EVENT_HEAD) % IYAC_EVENT_RING;
    RtlCopyMemory(&log->Records[slot], &record, sizeof(record));
    log->NextSeq++;
    KeReleaseSpinLock(&log->Lock, irql);
}

/* Processi: creazione (con processo padre e percorso) e chiusura. Mai CreationStatus: non si blocca nulla. */
static VOID
IyacProcessNotify(_Inout_ PEPROCESS Process, _In_ HANDLE ProcessId, _Inout_opt_ PPS_CREATE_NOTIFY_INFO CreateInfo)
{
    UNREFERENCED_PARAMETER(Process);

    if (CreateInfo != NULL) {
        const UNICODE_STRING *name = CreateInfo->ImageFileName;
        if (name != NULL && name->Buffer != NULL) {
            IyacLogAdd(IYAC_EVENT_PROCESS_CREATE, HandleToULong(ProcessId), HandleToULong(CreateInfo->ParentProcessId),
                       name->Buffer, name->Length / (ULONG)sizeof(WCHAR), 0, 0);
        } else {
            IyacLogAdd(IYAC_EVENT_PROCESS_CREATE, HandleToULong(ProcessId), HandleToULong(CreateInfo->ParentProcessId),
                       NULL, 0, 0, 0);
        }
    } else {
        IyacLogAdd(IYAC_EVENT_PROCESS_EXIT, HandleToULong(ProcessId), 0, NULL, 0, 0, 0);
    }
}

/* Immagini: tutti i driver; le DLL e gli EXE di utente solo fuori dalle cartelle di Windows e una volta per percorso. */
static VOID
IyacImageNotify(_In_opt_ PUNICODE_STRING FullImageName, _In_ HANDLE ProcessId, _In_ PIMAGE_INFO ImageInfo)
{
    const WCHAR *path = NULL;
    ULONG chars = 0;
    ULONG size;
    ULONG flags = 0;

    if (g_Log == NULL || ImageInfo == NULL) {
        return;
    }
    if (FullImageName != NULL && FullImageName->Buffer != NULL) {
        path = FullImageName->Buffer;
        chars = FullImageName->Length / (ULONG)sizeof(WCHAR);
    }
    size = (ImageInfo->ImageSize > 0xFFFFFFFFull) ? 0xFFFFFFFFu : (ULONG)ImageInfo->ImageSize;

    if (ImageInfo->SystemModeImage) {
        flags |= IYAC_EVENT_KERNEL_IMAGE;
    } else if (path != NULL && (IyacIsWindowsPath(path, chars) || !IyacFirstSeen(IyacHashPath(path, chars)))) {
        InterlockedIncrement(&g_Log->UserImagesSkipped);
        return;
    }
    IyacLogAdd(IYAC_EVENT_IMAGE_LOAD, HandleToULong(ProcessId), 0, path, chars, size, flags);
}

/* Moduli del kernel già caricati: il nome che dà AuxKlib è ANSI, si allarga a WCHAR. */
static VOID
IyacLogModulesAtStart(VOID)
{
    AUX_MODULE_EXTENDED_INFO *modules = NULL;
    ULONG count = 0;
    ULONG i;

    if (!NT_SUCCESS(IyacQueryModules(&modules, &count)) || modules == NULL) {
        return;
    }
    if (count > IYAC_MODULES_LOG_MAX) {
        count = IYAC_MODULES_LOG_MAX;
    }
    for (i = 0; i < count; i++) {
        WCHAR wide[IYAC_EVENT_PATH_CHARS];
        ULONG n;
        RtlZeroMemory(wide, sizeof(wide));
        for (n = 0; n + 1 < IYAC_EVENT_PATH_CHARS && n < AUX_KLIB_MODULE_PATH_LEN; n++) {
            UCHAR c = modules[i].FullPathName[n];
            if (c == 0) {
                break;
            }
            wide[n] = (WCHAR)c;
        }
        IyacLogAdd(IYAC_EVENT_MODULE_AT_START, 0, 0, wide, n, modules[i].ImageSize, IYAC_EVENT_KERNEL_IMAGE);
    }
    ExFreePoolWithTag(modules, IYAC_POOL_TAG);
    g_Log->Flags |= IYAC_LOG_MODULES_DONE;
}

_Use_decl_annotations_
VOID
IyacLogInit(VOID)
{
    IYAC_LOG *log;

    PAGED_CODE();

    log = (IYAC_LOG *)ExAllocatePool2(POOL_FLAG_NON_PAGED, sizeof(IYAC_LOG), IYAC_POOL_TAG);
    if (log == NULL) {
        return;     /* nessun registro: il servizio lo vede dai flag (IYAC_LOG_ACTIVE assente) */
    }
    KeInitializeSpinLock(&log->Lock);
    ExInitializeFastMutex(&log->CollectLock);
    log->Flags = IYAC_LOG_ACTIVE;
    log->ProcessStatus = STATUS_NOT_SUPPORTED;
    log->ImageStatus = STATUS_NOT_SUPPORTED;
    g_Log = log;

    /* Prima le callback, poi i moduli già presenti: un modulo che compare a metà risulta due volte, mai zero. */
    log->ProcessStatus = PsSetCreateProcessNotifyRoutineEx(IyacProcessNotify, FALSE);
    if (NT_SUCCESS(log->ProcessStatus)) {
        log->Flags |= IYAC_LOG_PROCESS_NOTIFY;
    }
    log->ImageStatus = PsSetLoadImageNotifyRoutineEx(IyacImageNotify, PS_IMAGE_NOTIFY_CONFLICTING_ARCHITECTURE);
    if (NT_SUCCESS(log->ImageStatus)) {
        log->Flags |= IYAC_LOG_IMAGE_NOTIFY;
    }
    IyacLogModulesAtStart();
}

_Use_decl_annotations_
VOID
IyacLogShutdown(VOID)
{
    IYAC_LOG *log = g_Log;

    PAGED_CODE();

    if (log == NULL) {
        return;
    }
    InterlockedExchange(&log->Stopping, 1);
    /* Le due rimozioni aspettano le callback in corso: dopo non ne arrivano più. */
    if ((log->Flags & IYAC_LOG_PROCESS_NOTIFY) != 0) {
        PsSetCreateProcessNotifyRoutineEx(IyacProcessNotify, TRUE);
    }
    if ((log->Flags & IYAC_LOG_IMAGE_NOTIFY) != 0) {
        PsRemoveLoadImageNotifyRoutine(IyacImageNotify);
    }
    g_Log = NULL;
    ExFreePoolWithTag(log, IYAC_POOL_TAG);
}

/*
 * Una pagina di eventi con numero d'ordine >= FromSeq, in ordine. Se FromSeq è nel tratto già
 * sovrascritto dell'anello si riparte dal più vecchio ancora presente: il servizio vede il salto nei Seq.
 * Out può stare in memoria paginata (il buffer di lavoro dell'IOCTL): sotto il blocco a spin si copia solo
 * nella pagina di appoggio non paginata del registro; Out si scrive dopo il rilascio (SC4-1).
 */
_Use_decl_annotations_
VOID
IyacLogCollect(ULONG FromSeq, IYAC_EVENT_OUT *Out)
{
    IYAC_LOG *log = g_Log;
    KIRQL irql;
    ULONG next;
    ULONG oldestRing;
    ULONG seq;
    ULONG count = 0;

    /* Niente PAGED_CODE: la funzione prende lo spinlock del registro e resta in memoria non paginabile. */

    Out->NextSeq = 0;
    Out->Count = 0;
    IyacSetU64(&Out->NowTime100ns, KeQueryInterruptTime());
    if (log == NULL) {
        return;
    }
    Out->Flags = log->Flags;
    Out->ProcessStatus = log->ProcessStatus;
    Out->ImageStatus = log->ImageStatus;
    Out->UserImagesSkipped = (ULONG)InterlockedCompareExchange(&log->UserImagesSkipped, 0, 0);

    ExAcquireFastMutex(&log->CollectLock);
    KeAcquireSpinLock(&log->Lock, &irql);
    next = log->NextSeq;
    oldestRing = (next > IYAC_EVENT_MAX) ? next - IYAC_EVENT_RING : IYAC_EVENT_HEAD;
    seq = FromSeq;
    while (seq < next && count < IYAC_EVENT_PER_PAGE) {
        ULONG slot;
        if (seq >= IYAC_EVENT_HEAD && seq < oldestRing) {
            seq = oldestRing;           /* tratto sovrascritto: si salta */
            continue;
        }
        slot = (seq < IYAC_EVENT_HEAD) ? seq : IYAC_EVENT_HEAD + (seq - IYAC_EVENT_HEAD) % IYAC_EVENT_RING;
        RtlCopyMemory(&log->Page[count], &log->Records[slot], sizeof(IYAC_EVENT_RECORD));
        count++;
        seq++;
    }
    KeReleaseSpinLock(&log->Lock, irql);

    /* Fuori dal blocco a spin (APC_LEVEL al massimo): qui un errore di pagina su Out è lecito. */
    Out->NextSeq = next;
    Out->Dropped = (next > IYAC_EVENT_MAX) ? next - IYAC_EVENT_MAX : 0;
    Out->Count = count;
    RtlCopyMemory(Out->Records, log->Page, (SIZE_T)count * sizeof(IYAC_EVENT_RECORD));
    ExReleaseFastMutex(&log->CollectLock);
}
