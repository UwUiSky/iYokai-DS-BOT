/*
 * ac_driver/driver/ioctl.c
 * ========================
 * Smistamento degli IOCTL del driver di iYokai AC con i controlli su ogni ingresso:
 * chiamante (solo il processo che ha aperto il device), lunghezze esatte, intestazione, valori.
 * Funzioni coperte: SPEC D.18, D165.
 *
 * Attenzione METHOD_BUFFERED: ingresso e uscita usano lo STESSO buffer di sistema.
 * Per questo l'ingresso si copia in una variabile locale PRIMA di toccare l'uscita.
 */
#include "iyac.h"

#ifdef ALLOC_PRAGMA
#pragma alloc_text(PAGE, IyacEvtIoDeviceControl)
#endif

/* La richiesta arriva dal processo che ha aperto il device (e dallo spazio utente)? */
static BOOLEAN
IyacRequestFromOpener(_In_ WDFREQUEST Request)
{
    PEPROCESS requestor;
    BOOLEAN ok;

    if (WdfRequestGetRequestorMode(Request) != UserMode) {
        return FALSE;
    }
    requestor = IoGetRequestorProcess(WdfRequestWdmGetIrp(Request));
    if (requestor == NULL) {
        return FALSE;
    }
    ExAcquireFastMutex(&g_Iyac.Lock);
    ok = (BOOLEAN)(g_Iyac.Opener != NULL && requestor == g_Iyac.Opener);
    ExReleaseFastMutex(&g_Iyac.Lock);
    return ok;
}

static NTSTATUS
IyacRequireNoInput(_In_ size_t InputLength)
{
    return (InputLength == 0) ? STATUS_SUCCESS : STATUS_INVALID_PARAMETER;
}

static NTSTATUS
IyacRequireNoOutput(_In_ size_t OutputLength)
{
    return (OutputLength == 0) ? STATUS_SUCCESS : STATUS_INVALID_PARAMETER;
}

/* Legge e controlla l'ingresso delle richieste a pagine. Lunghezza esatta, intestazione esatta. */
static NTSTATUS
IyacReadPageInput(_In_ WDFREQUEST Request, _In_ size_t InputLength, _Out_ ULONG *StartIndex)
{
    IYAC_PAGE_IN *buffer = NULL;
    IYAC_PAGE_IN local;
    NTSTATUS status;

    *StartIndex = 0;
    if (InputLength != sizeof(IYAC_PAGE_IN)) {
        return STATUS_INVALID_PARAMETER;
    }
    status = WdfRequestRetrieveInputBuffer(Request, sizeof(IYAC_PAGE_IN), (PVOID *)&buffer, NULL);
    if (!NT_SUCCESS(status)) {
        return status;
    }
    RtlCopyMemory(&local, buffer, sizeof(local));

    if (local.Header.Size != sizeof(IYAC_PAGE_IN) ||
        local.Header.Version != IYAC_ABI_VERSION ||
        local.Reserved != 0 ||
        local.StartIndex > IYAC_MAX_START_INDEX) {
        return STATUS_INVALID_PARAMETER;
    }
    *StartIndex = local.StartIndex;
    return STATUS_SUCCESS;
}

/* Ingresso del registro: lunghezza e intestazione esatte, nessun limite sul numero d'ordine. */
static NTSTATUS
IyacReadEventInput(_In_ WDFREQUEST Request, _In_ size_t InputLength, _Out_ ULONG *FromSeq)
{
    IYAC_EVENT_IN *buffer = NULL;
    IYAC_EVENT_IN local;
    NTSTATUS status;

    *FromSeq = 0;
    if (InputLength != sizeof(IYAC_EVENT_IN)) {
        return STATUS_INVALID_PARAMETER;
    }
    status = WdfRequestRetrieveInputBuffer(Request, sizeof(IYAC_EVENT_IN), (PVOID *)&buffer, NULL);
    if (!NT_SUCCESS(status)) {
        return status;
    }
    RtlCopyMemory(&local, buffer, sizeof(local));

    if (local.Header.Size != sizeof(IYAC_EVENT_IN) ||
        local.Header.Version != IYAC_ABI_VERSION ||
        local.Reserved != 0) {
        return STATUS_INVALID_PARAMETER;
    }
    *FromSeq = local.FromSeq;
    return STATUS_SUCCESS;
}

/* Ingresso a struttura fissa con intestazione IYAC_HEADER: lo copia in locale e controlla taglia e versione. */
static NTSTATUS
IyacReadFixedInput(_In_ WDFREQUEST Request, _In_ size_t InputLength, _Out_writes_bytes_(Size) PVOID Local, _In_ ULONG Size)
{
    PVOID buffer = NULL;
    NTSTATUS status;

    if (InputLength != Size) {
        return STATUS_INVALID_PARAMETER;
    }
    status = WdfRequestRetrieveInputBuffer(Request, Size, &buffer, NULL);
    if (!NT_SUCCESS(status)) {
        return status;
    }
    RtlCopyMemory(Local, buffer, Size);
    if (((IYAC_HEADER *)Local)->Size != Size || ((IYAC_HEADER *)Local)->Version != IYAC_ABI_VERSION) {
        return STATUS_INVALID_PARAMETER;
    }
    return STATUS_SUCCESS;
}

/* Prende il buffer di uscita di dimensione esatta `Needed` e lo azzera (niente dati vecchi che escono). */
static NTSTATUS
IyacGetOutput(_In_ WDFREQUEST Request, _In_ size_t OutputLength, _In_ size_t Needed, _Outptr_ PVOID *Buffer)
{
    NTSTATUS status;

    *Buffer = NULL;
    if (OutputLength < Needed) {
        return STATUS_BUFFER_TOO_SMALL;
    }
    status = WdfRequestRetrieveOutputBuffer(Request, Needed, Buffer, NULL);
    if (!NT_SUCCESS(status)) {
        *Buffer = NULL;
        return status;
    }
    RtlZeroMemory(*Buffer, Needed);
    return STATUS_SUCCESS;
}

static VOID
IyacSetHeader(_Out_ IYAC_HEADER *Header, _In_ ULONG Size)
{
    Header->Size = Size;
    Header->Version = IYAC_ABI_VERSION;
}

/*
 * Le strutture grandi si preparano in memoria del driver e si copiano alla fine:
 * così l'uscita non contiene mai risultati a metà se qualcosa fallisce.
 */
static PVOID
IyacAllocWork(_In_ SIZE_T Size)
{
    return ExAllocatePool2(POOL_FLAG_PAGED, Size, IYAC_POOL_TAG);
}

_Use_decl_annotations_
VOID
IyacEvtIoDeviceControl(WDFQUEUE Queue, WDFREQUEST Request, size_t OutputBufferLength,
                       size_t InputBufferLength, ULONG IoControlCode)
{
    NTSTATUS status;
    size_t information = 0;
    PVOID out = NULL;
    PVOID work = NULL;
    ULONG start = 0;

    UNREFERENCED_PARAMETER(Queue);
    PAGED_CODE();

    if (!IyacRequestFromOpener(Request)) {
        WdfRequestComplete(Request, STATUS_ACCESS_DENIED);
        return;
    }

    switch (IoControlCode) {

    case IOCTL_IYAC_GET_VERSION: {
        IYAC_VERSION_OUT *v;
        status = IyacRequireNoInput(InputBufferLength);
        if (!NT_SUCCESS(status)) break;
        status = IyacGetOutput(Request, OutputBufferLength, sizeof(IYAC_VERSION_OUT), &out);
        if (!NT_SUCCESS(status)) break;
        v = (IYAC_VERSION_OUT *)out;
        IyacSetHeader(&v->Header, sizeof(*v));
        v->Major = IYAC_DRIVER_MAJOR;
        v->Minor = IYAC_DRIVER_MINOR;
        v->Patch = IYAC_DRIVER_PATCH;
        v->AbiVersion = IYAC_ABI_VERSION;
        information = sizeof(*v);
        break;
    }

    case IOCTL_IYAC_GET_SYSTEM_STATE: {
        IYAC_SYSTEM_STATE_OUT local;
        status = IyacRequireNoInput(InputBufferLength);
        if (!NT_SUCCESS(status)) break;
        if (OutputBufferLength < sizeof(local)) { status = STATUS_BUFFER_TOO_SMALL; break; }
        IyacSystemStateCollect(&local);
        IyacSetHeader(&local.Header, sizeof(local));
        status = IyacGetOutput(Request, OutputBufferLength, sizeof(local), &out);
        if (!NT_SUCCESS(status)) break;
        RtlCopyMemory(out, &local, sizeof(local));
        information = sizeof(local);
        break;
    }

    case IOCTL_IYAC_ENUM_PCI: {
        status = IyacReadPageInput(Request, InputBufferLength, &start);
        if (!NT_SUCCESS(status)) break;
        if (OutputBufferLength < sizeof(IYAC_PCI_OUT)) { status = STATUS_BUFFER_TOO_SMALL; break; }
        work = IyacAllocWork(sizeof(IYAC_PCI_OUT));
        if (work == NULL) { status = STATUS_INSUFFICIENT_RESOURCES; break; }
        status = IyacPciCollect(start, (IYAC_PCI_OUT *)work);
        if (!NT_SUCCESS(status)) break;
        IyacSetHeader(&((IYAC_PCI_OUT *)work)->Header, sizeof(IYAC_PCI_OUT));
        status = IyacGetOutput(Request, OutputBufferLength, sizeof(IYAC_PCI_OUT), &out);
        if (!NT_SUCCESS(status)) break;
        RtlCopyMemory(out, work, sizeof(IYAC_PCI_OUT));
        information = sizeof(IYAC_PCI_OUT);
        break;
    }

    case IOCTL_IYAC_GET_FIRMWARE: {
        status = IyacRequireNoInput(InputBufferLength);
        if (!NT_SUCCESS(status)) break;
        if (OutputBufferLength < sizeof(IYAC_FIRMWARE_OUT)) { status = STATUS_BUFFER_TOO_SMALL; break; }
        work = IyacAllocWork(sizeof(IYAC_FIRMWARE_OUT));
        if (work == NULL) { status = STATUS_INSUFFICIENT_RESOURCES; break; }
        status = IyacFirmwareCollect((IYAC_FIRMWARE_OUT *)work);
        if (!NT_SUCCESS(status)) break;
        IyacSetHeader(&((IYAC_FIRMWARE_OUT *)work)->Header, sizeof(IYAC_FIRMWARE_OUT));
        status = IyacGetOutput(Request, OutputBufferLength, sizeof(IYAC_FIRMWARE_OUT), &out);
        if (!NT_SUCCESS(status)) break;
        RtlCopyMemory(out, work, sizeof(IYAC_FIRMWARE_OUT));
        information = sizeof(IYAC_FIRMWARE_OUT);
        break;
    }

    case IOCTL_IYAC_ENUM_MODULES: {
        status = IyacReadPageInput(Request, InputBufferLength, &start);
        if (!NT_SUCCESS(status)) break;
        if (OutputBufferLength < sizeof(IYAC_MODULE_OUT)) { status = STATUS_BUFFER_TOO_SMALL; break; }
        work = IyacAllocWork(sizeof(IYAC_MODULE_OUT));
        if (work == NULL) { status = STATUS_INSUFFICIENT_RESOURCES; break; }
        status = IyacModulesCollect(start, (IYAC_MODULE_OUT *)work);
        if (!NT_SUCCESS(status)) break;
        IyacSetHeader(&((IYAC_MODULE_OUT *)work)->Header, sizeof(IYAC_MODULE_OUT));
        status = IyacGetOutput(Request, OutputBufferLength, sizeof(IYAC_MODULE_OUT), &out);
        if (!NT_SUCCESS(status)) break;
        RtlCopyMemory(out, work, sizeof(IYAC_MODULE_OUT));
        information = sizeof(IYAC_MODULE_OUT);
        break;
    }

    case IOCTL_IYAC_PROTECT_SELF:
        status = IyacRequireNoInput(InputBufferLength);
        if (!NT_SUCCESS(status)) break;
        status = IyacRequireNoOutput(OutputBufferLength);
        if (!NT_SUCCESS(status)) break;
        status = IyacProtectOpener();
        break;

    case IOCTL_IYAC_GET_INTEGRITY: {
        IYAC_INTEGRITY_OUT local;
        status = IyacRequireNoInput(InputBufferLength);
        if (!NT_SUCCESS(status)) break;
        if (OutputBufferLength < sizeof(local)) { status = STATUS_BUFFER_TOO_SMALL; break; }
        IyacIntegrityCollect(&local);
        IyacSetHeader(&local.Header, sizeof(local));
        status = IyacGetOutput(Request, OutputBufferLength, sizeof(local), &out);
        if (!NT_SUCCESS(status)) break;
        RtlCopyMemory(out, &local, sizeof(local));
        information = sizeof(local);
        break;
    }

    case IOCTL_IYAC_GET_BOOTINFO: {
        IYAC_BOOTINFO_OUT local;
        status = IyacRequireNoInput(InputBufferLength);
        if (!NT_SUCCESS(status)) break;
        if (OutputBufferLength < sizeof(local)) { status = STATUS_BUFFER_TOO_SMALL; break; }
        RtlZeroMemory(&local, sizeof(local));
        IyacSetHeader(&local.Header, sizeof(local));
        local.Flags = IYAC_BOOT_TIME_VALID;
        IyacSetU64(&local.LoadTime100ns, g_Iyac.LoadTime100ns);
        IyacSetU64(&local.NowTime100ns, KeQueryInterruptTime());
        status = IyacGetOutput(Request, OutputBufferLength, sizeof(local), &out);
        if (!NT_SUCCESS(status)) break;
        RtlCopyMemory(out, &local, sizeof(local));
        information = sizeof(local);
        break;
    }

    case IOCTL_IYAC_GET_EVENTS: {
        status = IyacReadEventInput(Request, InputBufferLength, &start);
        if (!NT_SUCCESS(status)) break;
        if (OutputBufferLength < sizeof(IYAC_EVENT_OUT)) { status = STATUS_BUFFER_TOO_SMALL; break; }
        work = IyacAllocWork(sizeof(IYAC_EVENT_OUT));
        if (work == NULL) { status = STATUS_INSUFFICIENT_RESOURCES; break; }
        RtlZeroMemory(work, sizeof(IYAC_EVENT_OUT));
        IyacLogCollect(start, (IYAC_EVENT_OUT *)work);
        IyacSetHeader(&((IYAC_EVENT_OUT *)work)->Header, sizeof(IYAC_EVENT_OUT));
        status = IyacGetOutput(Request, OutputBufferLength, sizeof(IYAC_EVENT_OUT), &out);
        if (!NT_SUCCESS(status)) break;
        RtlCopyMemory(out, work, sizeof(IYAC_EVENT_OUT));
        information = sizeof(IYAC_EVENT_OUT);
        break;
    }

    case IOCTL_IYAC_PCI_EXT: {
        IYAC_PCIEXT_IN input;
        status = IyacReadFixedInput(Request, InputBufferLength, &input, sizeof(input));
        if (!NT_SUCCESS(status)) break;
        if (OutputBufferLength < sizeof(IYAC_PCIEXT_OUT)) { status = STATUS_BUFFER_TOO_SMALL; break; }
        work = IyacAllocWork(sizeof(IYAC_PCIEXT_OUT));
        if (work == NULL) { status = STATUS_INSUFFICIENT_RESOURCES; break; }
        status = IyacPciExtCollect(&input, (IYAC_PCIEXT_OUT *)work);
        if (!NT_SUCCESS(status)) break;
        IyacSetHeader(&((IYAC_PCIEXT_OUT *)work)->Header, sizeof(IYAC_PCIEXT_OUT));
        status = IyacGetOutput(Request, OutputBufferLength, sizeof(IYAC_PCIEXT_OUT), &out);
        if (!NT_SUCCESS(status)) break;
        RtlCopyMemory(out, work, sizeof(IYAC_PCIEXT_OUT));
        information = sizeof(IYAC_PCIEXT_OUT);
        break;
    }

    case IOCTL_IYAC_PCI_PROBE: {
        IYAC_PROBE_IN input;
        status = IyacReadFixedInput(Request, InputBufferLength, &input, sizeof(input));
        if (!NT_SUCCESS(status)) break;
        if (OutputBufferLength < sizeof(IYAC_PROBE_OUT)) { status = STATUS_BUFFER_TOO_SMALL; break; }
        work = IyacAllocWork(sizeof(IYAC_PROBE_OUT));
        if (work == NULL) { status = STATUS_INSUFFICIENT_RESOURCES; break; }
        status = IyacPciProbe(&input, (IYAC_PROBE_OUT *)work);
        if (!NT_SUCCESS(status)) break;
        IyacSetHeader(&((IYAC_PROBE_OUT *)work)->Header, sizeof(IYAC_PROBE_OUT));
        status = IyacGetOutput(Request, OutputBufferLength, sizeof(IYAC_PROBE_OUT), &out);
        if (!NT_SUCCESS(status)) break;
        RtlCopyMemory(out, work, sizeof(IYAC_PROBE_OUT));
        information = sizeof(IYAC_PROBE_OUT);
        break;
    }

    case IOCTL_IYAC_GET_SMM: {
        status = IyacRequireNoInput(InputBufferLength);
        if (!NT_SUCCESS(status)) break;
        if (OutputBufferLength < sizeof(IYAC_SMM_OUT)) { status = STATUS_BUFFER_TOO_SMALL; break; }
        work = IyacAllocWork(sizeof(IYAC_SMM_OUT));
        if (work == NULL) { status = STATUS_INSUFFICIENT_RESOURCES; break; }
        status = IyacSmmCollect((IYAC_SMM_OUT *)work);
        if (!NT_SUCCESS(status)) break;
        IyacSetHeader(&((IYAC_SMM_OUT *)work)->Header, sizeof(IYAC_SMM_OUT));
        status = IyacGetOutput(Request, OutputBufferLength, sizeof(IYAC_SMM_OUT), &out);
        if (!NT_SUCCESS(status)) break;
        RtlCopyMemory(out, work, sizeof(IYAC_SMM_OUT));
        information = sizeof(IYAC_SMM_OUT);
        break;
    }

    case IOCTL_IYAC_GET_IOMMU: {
        status = IyacRequireNoInput(InputBufferLength);
        if (!NT_SUCCESS(status)) break;
        if (OutputBufferLength < sizeof(IYAC_IOMMU_OUT)) { status = STATUS_BUFFER_TOO_SMALL; break; }
        work = IyacAllocWork(sizeof(IYAC_IOMMU_OUT));
        if (work == NULL) { status = STATUS_INSUFFICIENT_RESOURCES; break; }
        status = IyacIommuCollect((IYAC_IOMMU_OUT *)work);
        if (!NT_SUCCESS(status)) break;
        IyacSetHeader(&((IYAC_IOMMU_OUT *)work)->Header, sizeof(IYAC_IOMMU_OUT));
        status = IyacGetOutput(Request, OutputBufferLength, sizeof(IYAC_IOMMU_OUT), &out);
        if (!NT_SUCCESS(status)) break;
        RtlCopyMemory(out, work, sizeof(IYAC_IOMMU_OUT));
        information = sizeof(IYAC_IOMMU_OUT);
        break;
    }

    case IOCTL_IYAC_SMM_SAMPLE: {
        IYAC_SMM_SAMPLE_IN input;
        status = IyacReadFixedInput(Request, InputBufferLength, &input, sizeof(input));
        if (!NT_SUCCESS(status)) break;
        if (OutputBufferLength < sizeof(IYAC_SMM_SAMPLE_OUT)) { status = STATUS_BUFFER_TOO_SMALL; break; }
        work = IyacAllocWork(sizeof(IYAC_SMM_SAMPLE_OUT));
        if (work == NULL) { status = STATUS_INSUFFICIENT_RESOURCES; break; }
        status = IyacSmmSample(&input, (IYAC_SMM_SAMPLE_OUT *)work);
        if (!NT_SUCCESS(status)) break;
        IyacSetHeader(&((IYAC_SMM_SAMPLE_OUT *)work)->Header, sizeof(IYAC_SMM_SAMPLE_OUT));
        status = IyacGetOutput(Request, OutputBufferLength, sizeof(IYAC_SMM_SAMPLE_OUT), &out);
        if (!NT_SUCCESS(status)) break;
        RtlCopyMemory(out, work, sizeof(IYAC_SMM_SAMPLE_OUT));
        information = sizeof(IYAC_SMM_SAMPLE_OUT);
        break;
    }

    default:
        status = STATUS_INVALID_DEVICE_REQUEST;
        break;
    }

    if (work != NULL) {
        ExFreePoolWithTag(work, IYAC_POOL_TAG);
    }
    WdfRequestCompleteWithInformation(Request, status, NT_SUCCESS(status) ? information : 0);
}
