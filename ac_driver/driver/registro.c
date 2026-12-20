/*
 * ac_driver/driver/registro.c
 * ===========================
 * Registro dall'avvio (D188): processi creati e chiusi, driver e immagini caricate fuori dalle cartelle
 * di Windows, moduli del kernel già presenti quando il driver parte. «Cartella di Windows» vale solo sul
 * volume di sistema (risolto da \SystemRoot all'avvio) e mai nelle sottocartelle scrivibili dagli utenti;
 * una DLL di terzi si registra una volta per processo, non una volta in tutto (W3). Le callback di sistema OSSERVANO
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

/* Immagini già viste (impronta di 64 bit di percorso, processo ed epoca del processo, con un seme casuale):
 * una DLL di terzi si registra una volta per processo. Un posto sovrascritto fa solo registrare di nuovo. */
#define IYAC_SEEN_SLOTS 4096u
/* Epoche dei processi: un pid riusato da un processo nuovo non eredita le DLL già viste. */
#define IYAC_PROC_SLOTS 4096u
/* Volume e cartella di Windows risolti all'avvio (\device\harddiskvolumeN, \windows: in minuscolo). */
#define IYAC_SYSVOL_CHARS 96u
#define IYAC_WINDIR_CHARS 64u
#define IYAC_LINK_CHARS   256u
#define IYAC_LINK_DEPTH   4u
/* Moduli del kernel registrati all'avvio: non devono riempire la parte fissa del buffer. */
#define IYAC_MODULES_LOG_MAX (IYAC_EVENT_HEAD / 2u)

typedef struct _IYAC_PROC_EPOCH {
    ULONG Pid;
    ULONG Epoch;
} IYAC_PROC_EPOCH;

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
    ULONG NextEpoch;                     /* sotto Lock */
    IYAC_PROC_EPOCH Procs[IYAC_PROC_SLOTS];        /* sotto Lock */
    ULONGLONG HashSeed;                  /* scritti solo da IyacLogInit, prima delle callback */
    WCHAR SysVolume[IYAC_SYSVOL_CHARS];
    ULONG SysVolumeChars;
    WCHAR WinDir[IYAC_WINDIR_CHARS];
    ULONG WinDirChars;
} IYAC_LOG;

static IYAC_LOG *g_Log;

/*
 * Cartelle di Windows (dentro la cartella di Windows del volume di sistema): le immagini di utente lì dentro
 * si contano e non si registrano.
 */
static const WCHAR *const g_WindowsDirs[] = {
    L"system32\\",
    L"syswow64\\",
    L"winsxs\\",
    L"systemapps\\",
    L"microsoft.net\\",
};

/*
 * Sottocartelle di Windows in cui un utente standard può scrivere (e quindi mettere una DLL): un'immagine lì
 * dentro si registra sempre. È l'UNICA lista: vale prima di g_WindowsDirs. Le cartelle fuori da
 * g_WindowsDirs (Temp, Tracing, ...) sono qui lo stesso, perché nessuno le aggiunga là per errore.
 */
static const WCHAR *const g_UserWritableDirs[] = {
    /* coda di stampa: drivers\color, PRINTERS e SERVERS sono scrivibili dagli utenti */
    L"system32\\spool\\",
    /* attività pianificate: cartelle scrivibili da chi crea un'attività */
    L"system32\\tasks\\",
    L"system32\\tasks_migrated\\",
    L"syswow64\\tasks\\",
    /* chiavi delle macchine: ogni utente può crearvi file */
    L"system32\\microsoft\\crypto\\rsa\\machinekeys\\",
    /* fax e dump di COM+: scrivibili dagli utenti */
    L"system32\\fxstmp\\",
    L"syswow64\\fxstmp\\",
    L"system32\\com\\dmp\\",
    L"syswow64\\com\\dmp\\",
    /* .NET: file temporanei di ASP.NET */
    L"microsoft.net\\framework\\v2.0.50727\\temporary asp.net files\\",
    L"microsoft.net\\framework\\v4.0.30319\\temporary asp.net files\\",
    L"microsoft.net\\framework64\\v2.0.50727\\temporary asp.net files\\",
    L"microsoft.net\\framework64\\v4.0.30319\\temporary asp.net files\\",
    /* fuori da g_WindowsDirs, ma scrivibili: restano fuori anche domani */
    L"temp\\",
    L"tracing\\",
    L"tasks\\",
    L"registration\\crmlog\\",
};

/* Dichiarate qui: alloc_text vuole le funzioni già dichiarate. */
static NTSTATUS IyacQueryLink(_In_reads_(NameChars) const WCHAR *Name, _In_ ULONG NameChars,
                              _Out_writes_to_(Chars, *Length) WCHAR *Target, _In_ ULONG Chars, _Out_ ULONG *Length);
static BOOLEAN IyacResolveSystemRoot(_Inout_ IYAC_LOG *Log);

#ifdef ALLOC_PRAGMA
#pragma alloc_text(PAGE, IyacLogInit)
#pragma alloc_text(PAGE, IyacLogShutdown)
#pragma alloc_text(PAGE, IyacQueryLink)
#pragma alloc_text(PAGE, IyacResolveSystemRoot)
#endif

static WCHAR
IyacLower(_In_ WCHAR c)
{
    return (c >= L'A' && c <= L'Z') ? (WCHAR)(c - L'A' + L'a') : c;
}

/* Lunghezza di una stringa costante (niente wcslen: i test usano WCHAR a 16 bit). */
static ULONG
IyacLen(_In_z_ const WCHAR *Text)
{
    ULONG n = 0;
    while (Text[n] != L'\0') {
        n++;
    }
    return n;
}

/* Path[At..] comincia con Prefix (già in minuscolo)? Senza maiuscole, solo lettere ASCII. */
static BOOLEAN
IyacStartsWith(_In_reads_(Chars) const WCHAR *Path, _In_ ULONG Chars, _In_ ULONG At,
               _In_reads_(PrefixChars) const WCHAR *Prefix, _In_ ULONG PrefixChars)
{
    ULONG k;

    if (At > Chars || Chars - At < PrefixChars) {
        return FALSE;
    }
    for (k = 0; k < PrefixChars; k++) {
        if (IyacLower(Path[At + k]) != Prefix[k]) {
            return FALSE;
        }
    }
    return TRUE;
}

/* Nomi che possono portare altrove: nome corto (~), flusso (:), «.» o «..», separatori doppi o in fondo. */
static BOOLEAN
IyacHasTrickyName(_In_reads_(Chars) const WCHAR *Path, _In_ ULONG Chars, _In_ ULONG From)
{
    ULONG i;

    for (i = From; i < Chars; i++) {
        WCHAR c = Path[i];
        if (c == L'~' || c == L':' || c == L'/' || c == L'\0') {
            return TRUE;
        }
        if (c == L'\\') {
            if (i + 1 >= Chars || Path[i + 1] == L'\\') {
                return TRUE;
            }
            if (Path[i + 1] == L'.' &&
                (i + 2 >= Chars || Path[i + 2] == L'\\' || (Path[i + 2] == L'.' && (i + 3 >= Chars || Path[i + 3] == L'\\')))) {
                return TRUE;
            }
        }
    }
    return FALSE;
}

/*
 * Il percorso NT sta in una cartella di Windows? Solo così:
 * - «\SystemRoot\...» (il collegamento del kernel, che un utente non può ridefinire), oppure
 * - il volume di sistema ESATTO + la cartella di Windows (es. \Device\HarddiskVolume3\Windows\...);
 * poi niente nomi strani, niente sottocartelle scrivibili dagli utenti, e una delle cartelle di g_WindowsDirs.
 * Chiavetta, CD/ISO, \Device\Mup (rete), \??\C: (lettera ridefinibile dall'utente): mai di Windows.
 */
static BOOLEAN
IyacIsWindowsPath(_In_reads_(Chars) const WCHAR *Path, _In_ ULONG Chars)
{
    static const WCHAR systemRoot[] = L"\\systemroot\\";
    const IYAC_LOG *log = g_Log;
    ULONG rest;
    ULONG p;

    if (IyacStartsWith(Path, Chars, 0, systemRoot, (ULONG)(RTL_NUMBER_OF(systemRoot) - 1))) {
        rest = (ULONG)(RTL_NUMBER_OF(systemRoot) - 1);
    } else {
        if (log == NULL || (log->Flags & IYAC_LOG_SYSTEM_VOLUME) == 0) {
            return FALSE;       /* volume di sistema sconosciuto: ogni immagine si registra */
        }
        rest = log->SysVolumeChars + log->WinDirChars;
        if (!IyacStartsWith(Path, Chars, 0, log->SysVolume, log->SysVolumeChars) ||
            !IyacStartsWith(Path, Chars, log->SysVolumeChars, log->WinDir, log->WinDirChars) ||
            rest >= Chars || Path[rest] != L'\\') {
            return FALSE;
        }
        rest++;
    }
    if (IyacHasTrickyName(Path, Chars, rest - 1)) {
        return FALSE;
    }
    for (p = 0; p < RTL_NUMBER_OF(g_UserWritableDirs); p++) {
        if (IyacStartsWith(Path, Chars, rest, g_UserWritableDirs[p], IyacLen(g_UserWritableDirs[p]))) {
            return FALSE;
        }
    }
    for (p = 0; p < RTL_NUMBER_OF(g_WindowsDirs); p++) {
        if (IyacStartsWith(Path, Chars, rest, g_WindowsDirs[p], IyacLen(g_WindowsDirs[p]))) {
            return TRUE;
        }
    }
    return FALSE;
}

/* Impronta FNV-1a a 64 bit di percorso (in minuscolo), processo ed epoca, partendo dal seme casuale. */
static ULONGLONG
IyacHashImage(_In_reads_(Chars) const WCHAR *Path, _In_ ULONG Chars, _In_ ULONG Pid, _In_ ULONG Epoch)
{
    ULONGLONG hash = 14695981039346656037ull ^ g_Log->HashSeed;
    ULONG i;

    for (i = 0; i < Chars; i++) {
        hash ^= (ULONGLONG)IyacLower(Path[i]);
        hash *= 1099511628211ull;
    }
    for (i = 0; i < 4; i++) {
        hash ^= (ULONGLONG)((Pid >> (8u * i)) & 0xFFu);
        hash *= 1099511628211ull;
        hash ^= (ULONGLONG)((Epoch >> (8u * i)) & 0xFFu);
        hash *= 1099511628211ull;
    }
    return hash;
}

static ULONG
IyacProcSlot(_In_ ULONG Pid)
{
    return (Pid >> 2) % IYAC_PROC_SLOTS;
}

/* Un processo nuovo prende un'epoca nuova; quando esce il suo posto si libera. */
static VOID
IyacProcessEpochSet(_In_ ULONG Pid, _In_ BOOLEAN Begins)
{
    IYAC_LOG *log = g_Log;
    IYAC_PROC_EPOCH *slot;
    KIRQL irql;

    if (log == NULL || log->Stopping != 0 || Pid == 0) {
        return;
    }
    slot = &log->Procs[IyacProcSlot(Pid)];
    KeAcquireSpinLock(&log->Lock, &irql);
    if (Begins) {
        log->NextEpoch++;
        if (log->NextEpoch == 0) {
            log->NextEpoch = 1;
        }
        slot->Pid = Pid;
        slot->Epoch = log->NextEpoch;
    } else if (slot->Pid == Pid) {
        slot->Pid = 0;
        slot->Epoch = 0;
    }
    KeReleaseSpinLock(&log->Lock, irql);
}

/* Epoca del processo; 0 se non si conosce (nato prima del driver, o posto preso da un altro pid). */
static ULONG
IyacProcessEpoch(_In_ ULONG Pid)
{
    IYAC_LOG *log = g_Log;
    const IYAC_PROC_EPOCH *slot = &log->Procs[IyacProcSlot(Pid)];
    KIRQL irql;
    ULONG epoch;

    KeAcquireSpinLock(&log->Lock, &irql);
    epoch = (slot->Pid == Pid) ? slot->Epoch : 0;
    KeReleaseSpinLock(&log->Lock, irql);
    return epoch;
}

/* Prima volta che si vede questa immagine (percorso, processo, epoca)? Se sì la segna. */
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
        IyacProcessEpochSet(HandleToULong(ProcessId), TRUE);
        if (name != NULL && name->Buffer != NULL) {
            IyacLogAdd(IYAC_EVENT_PROCESS_CREATE, HandleToULong(ProcessId), HandleToULong(CreateInfo->ParentProcessId),
                       name->Buffer, name->Length / (ULONG)sizeof(WCHAR), 0, 0);
        } else {
            IyacLogAdd(IYAC_EVENT_PROCESS_CREATE, HandleToULong(ProcessId), HandleToULong(CreateInfo->ParentProcessId),
                       NULL, 0, 0, 0);
        }
    } else {
        IyacLogAdd(IYAC_EVENT_PROCESS_EXIT, HandleToULong(ProcessId), 0, NULL, 0, 0, 0);
        IyacProcessEpochSet(HandleToULong(ProcessId), FALSE);
    }
}

/* Immagini: tutti i driver; le DLL e gli EXE di utente solo fuori dalle cartelle di Windows e una volta per processo. */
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
    } else if (path != NULL) {
        ULONG pid = HandleToULong(ProcessId);
        if (IyacIsWindowsPath(path, chars) ||
            !IyacFirstSeen(IyacHashImage(path, chars, pid, IyacProcessEpoch(pid)))) {
            InterlockedIncrement(&g_Log->UserImagesSkipped);
            return;
        }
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

/* Destinazione di un collegamento simbolico del gestore degli oggetti (\SystemRoot, \Device\BootDevice, ...). */
static NTSTATUS
IyacQueryLink(_In_reads_(NameChars) const WCHAR *Name, _In_ ULONG NameChars,
              _Out_writes_to_(Chars, *Length) WCHAR *Target, _In_ ULONG Chars, _Out_ ULONG *Length)
{
    OBJECT_ATTRIBUTES attributes;
    UNICODE_STRING name;
    UNICODE_STRING target;
    HANDLE link = NULL;
    NTSTATUS status;

    PAGED_CODE();
    *Length = 0;
    if (NameChars == 0 || NameChars > 0x7FFFu / sizeof(WCHAR) || Chars > 0x7FFFu / sizeof(WCHAR)) {
        return STATUS_INVALID_PARAMETER;
    }
    name.Buffer = (PWSTR)Name;
    name.Length = (USHORT)(NameChars * sizeof(WCHAR));
    name.MaximumLength = name.Length;
    InitializeObjectAttributes(&attributes, &name, OBJ_KERNEL_HANDLE | OBJ_CASE_INSENSITIVE, NULL, NULL);
    status = ZwOpenSymbolicLinkObject(&link, SYMBOLIC_LINK_QUERY, &attributes);
    if (!NT_SUCCESS(status)) {
        return status;
    }
    target.Buffer = Target;
    target.Length = 0;
    target.MaximumLength = (USHORT)(Chars * sizeof(WCHAR));
    status = ZwQuerySymbolicLinkObject(link, &target, NULL);
    ZwClose(link);
    if (NT_SUCCESS(status)) {
        *Length = target.Length / (ULONG)sizeof(WCHAR);
    }
    return status;
}

/*
 * Volume e cartella di Windows da \SystemRoot (es. \Device\BootDevice\Windows): ogni parte iniziale che è un
 * collegamento si sostituisce (\Device\BootDevice -> \Device\HarddiskVolume3), al più IYAC_LINK_DEPTH volte.
 * Alla fine deve restare «\Device\Nome\Cartella». Se no il volume resta sconosciuto (lato prudente).
 */
static BOOLEAN
IyacResolveSystemRoot(_Inout_ IYAC_LOG *Log)
{
    static const WCHAR systemRoot[] = L"\\SystemRoot";
    static const WCHAR device[] = L"\\device\\";
    WCHAR *path;
    WCHAR *link;
    ULONG chars = 0;
    ULONG depth;
    ULONG i;
    ULONG separators[4] = { 0, 0, 0, 0 };
    ULONG found = 0;
    BOOLEAN ok = FALSE;

    PAGED_CODE();
    path = (WCHAR *)ExAllocatePool2(POOL_FLAG_PAGED, 2u * IYAC_LINK_CHARS * sizeof(WCHAR), IYAC_POOL_TAG);
    if (path == NULL) {
        return FALSE;
    }
    link = path + IYAC_LINK_CHARS;
    if (!NT_SUCCESS(IyacQueryLink(systemRoot, (ULONG)(RTL_NUMBER_OF(systemRoot) - 1), path, IYAC_LINK_CHARS, &chars)) ||
        chars > IYAC_LINK_CHARS) {
        goto fine;
    }
    for (depth = 0; depth <= IYAC_LINK_DEPTH; depth++) {
        BOOLEAN replaced = FALSE;
        ULONG separatorCount = 0;
        /* Si prova ogni parte iniziale che finisce prima di un separatore, dalla terza «\» in poi. */
        for (i = 1; i < chars && !replaced; i++) {
            ULONG linkChars = 0;
            if (path[i] != L'\\' || ++separatorCount < 2) {
                continue;
            }
            if (!NT_SUCCESS(IyacQueryLink(path, i, link, IYAC_LINK_CHARS, &linkChars))) {
                continue;
            }
            if (depth == IYAC_LINK_DEPTH || linkChars == 0 || linkChars > IYAC_LINK_CHARS ||
                chars - i > IYAC_LINK_CHARS - linkChars) {
                goto fine;      /* collegamenti in cerchio o troppo lunghi */
            }
            RtlCopyMemory(link + linkChars, path + i, (SIZE_T)(chars - i) * sizeof(WCHAR));
            chars = linkChars + (chars - i);
            RtlCopyMemory(path, link, (SIZE_T)chars * sizeof(WCHAR));
            replaced = TRUE;
        }
        if (!replaced) {
            break;
        }
    }
    /* Esattamente \Device\Nome\Cartella: tre separatori, nomi non vuoti. */
    for (i = 0; i < chars; i++) {
        if (path[i] == L'\\') {
            if (found == RTL_NUMBER_OF(separators)) {
                goto fine;
            }
            separators[found++] = i;
        }
    }
    if (found != 3 || !IyacStartsWith(path, chars, 0, device, (ULONG)(RTL_NUMBER_OF(device) - 1)) ||
        separators[2] == separators[1] + 1 || separators[2] + 1 >= chars ||
        separators[2] > IYAC_SYSVOL_CHARS || chars - separators[2] > IYAC_WINDIR_CHARS) {
        goto fine;
    }
    for (i = 0; i < separators[2]; i++) {
        Log->SysVolume[i] = IyacLower(path[i]);
    }
    Log->SysVolumeChars = separators[2];
    for (i = separators[2]; i < chars; i++) {
        Log->WinDir[i - separators[2]] = IyacLower(path[i]);
    }
    Log->WinDirChars = chars - separators[2];
    ok = TRUE;
fine:
    ExFreePoolWithTag(path, IYAC_POOL_TAG);
    return ok;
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
    /* Prima delle callback: le leggono senza blocco. */
    if (!NT_SUCCESS(BCryptGenRandom(NULL, (PUCHAR)&log->HashSeed, sizeof(log->HashSeed), BCRYPT_USE_SYSTEM_PREFERRED_RNG))) {
        log->HashSeed = KeQueryInterruptTime() ^ (ULONGLONG)(ULONG_PTR)log;
    }
    if (IyacResolveSystemRoot(log)) {
        log->Flags |= IYAC_LOG_SYSTEM_VOLUME;
    }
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
