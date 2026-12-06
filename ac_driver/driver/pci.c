/*
 * ac_driver/driver/pci.c
 * ======================
 * Elenca i dispositivi PCI/PCIe enumerati dal bus driver di Windows (pci.sys) e ne legge, in sola
 * lettura, proprietà PnP e spazio di configurazione (256 byte) tramite IRP_MN_READ_CONFIG.
 * Il confronto con l'elenco delle schede da DMA lo fa il servizio, non il kernel.
 * Funzioni coperte: SPEC D.18, D165.
 *
 * Mai MmMapIoSpace, mai accesso diretto alle porte o alle BAR: la lettura passa dal bus driver.
 */
#include "iyac.h"
#include <initguid.h>
#include <devpkey.h>

typedef NTSTATUS (NTAPI *IYAC_OB_REFERENCE_BY_NAME)(PUNICODE_STRING, ULONG, PACCESS_STATE, ACCESS_MASK,
                                                    POBJECT_TYPE, KPROCESSOR_MODE, PVOID, PVOID *);

#define IYAC_ENUM_RETRIES 3u
#define IYAC_ENUM_SLACK   32u
#define IYAC_ENUM_HARD_MAX 8192u

#ifdef ALLOC_PRAGMA
#pragma alloc_text(PAGE, IyacPciCollect)
#endif

/* Riferimento all'oggetto driver di pci.sys, cercato per nome. */
static NTSTATUS
IyacReferencePciDriver(_Outptr_ PDRIVER_OBJECT *Driver)
{
    UNICODE_STRING routine = RTL_CONSTANT_STRING(L"ObReferenceObjectByName");
    UNICODE_STRING typeName = RTL_CONSTANT_STRING(L"IoDriverObjectType");
    UNICODE_STRING driverName = RTL_CONSTANT_STRING(L"\\Driver\\pci");
    IYAC_OB_REFERENCE_BY_NAME reference;
    POBJECT_TYPE *driverType;
    PVOID object = NULL;
    NTSTATUS status;

    *Driver = NULL;
    reference = (IYAC_OB_REFERENCE_BY_NAME)(ULONG_PTR)MmGetSystemRoutineAddress(&routine);
    driverType = (POBJECT_TYPE *)MmGetSystemRoutineAddress(&typeName);
    if (reference == NULL || driverType == NULL || *driverType == NULL) {
        return STATUS_NOT_SUPPORTED;
    }
    status = reference(&driverName, OBJ_CASE_INSENSITIVE, NULL, 0, *driverType, KernelMode, NULL, &object);
    if (NT_SUCCESS(status)) {
        *Driver = (PDRIVER_OBJECT)object;
    }
    return status;
}

/* Elenco dei device object di pci.sys, ognuno con un riferimento da lasciare con IyacFreeDeviceList. */
static NTSTATUS
IyacGetDeviceList(_In_ PDRIVER_OBJECT Driver, _Outptr_result_maybenull_ PDEVICE_OBJECT **List, _Out_ ULONG *Count)
{
    PDEVICE_OBJECT *list = NULL;
    ULONG needed = 0;
    ULONG attempt;
    NTSTATUS status;

    *List = NULL;
    *Count = 0;

    status = IoEnumerateDeviceObjectList(Driver, NULL, 0, &needed);
    if (status != STATUS_BUFFER_TOO_SMALL) {
        return NT_SUCCESS(status) ? STATUS_SUCCESS : status;
    }

    for (attempt = 0; attempt < IYAC_ENUM_RETRIES; attempt++) {
        ULONG capacity;
        if (needed == 0) {
            return STATUS_SUCCESS;
        }
        if (needed > IYAC_ENUM_HARD_MAX) {
            return STATUS_INSUFFICIENT_RESOURCES;
        }
        capacity = needed + IYAC_ENUM_SLACK;
        list = (PDEVICE_OBJECT *)ExAllocatePool2(POOL_FLAG_NON_PAGED, (SIZE_T)capacity * sizeof(PDEVICE_OBJECT), IYAC_POOL_TAG);
        if (list == NULL) {
            return STATUS_INSUFFICIENT_RESOURCES;
        }
        status = IoEnumerateDeviceObjectList(Driver, list, capacity * (ULONG)sizeof(PDEVICE_OBJECT), &needed);
        if (NT_SUCCESS(status)) {
            *List = list;
            *Count = (needed <= capacity) ? needed : capacity;
            return STATUS_SUCCESS;
        }
        ExFreePoolWithTag(list, IYAC_POOL_TAG);
        list = NULL;
        if (status != STATUS_BUFFER_TOO_SMALL) {
            return status;
        }
    }
    return STATUS_INSUFFICIENT_RESOURCES;
}

static VOID
IyacFreeDeviceList(_In_opt_ PDEVICE_OBJECT *List, _In_ ULONG Count)
{
    ULONG i;
    if (List == NULL) {
        return;
    }
    for (i = 0; i < Count; i++) {
        if (List[i] != NULL) {
            ObDereferenceObject(List[i]);
        }
    }
    ExFreePoolWithTag(List, IYAC_POOL_TAG);
}

/* Copia la prima stringa di una MULTI_SZ dentro Dest, sempre terminata da zero. */
static BOOLEAN
IyacCopyFirstString(_Out_writes_(DestChars) WCHAR *Dest, _In_ ULONG DestChars,
                    _In_reads_bytes_(SourceBytes) const WCHAR *Source, _In_ ULONG SourceBytes)
{
    ULONG sourceChars = SourceBytes / sizeof(WCHAR);
    ULONG i;
    BOOLEAN truncated = FALSE;

    RtlZeroMemory(Dest, (SIZE_T)DestChars * sizeof(WCHAR));
    for (i = 0; i < sourceChars && Source[i] != L'\0'; i++) {
        if (i + 1 >= DestChars) {
            truncated = TRUE;
            break;
        }
        Dest[i] = Source[i];
    }
    return truncated;
}

/* Proprietà stringa del device (ID hardware o GUID di classe), con buffer su misura e un tetto. */
static NTSTATUS
IyacQueryStringProperty(_In_ PDEVICE_OBJECT Pdo, _In_ DEVICE_REGISTRY_PROPERTY Property,
                        _Out_writes_(DestChars) WCHAR *Dest, _In_ ULONG DestChars, _Out_ BOOLEAN *Truncated)
{
    PVOID buffer;
    ULONG length = 0;
    NTSTATUS status;

    *Truncated = FALSE;
    RtlZeroMemory(Dest, (SIZE_T)DestChars * sizeof(WCHAR));

    status = IoGetDeviceProperty(Pdo, Property, 0, NULL, &length);
    if (status != STATUS_BUFFER_TOO_SMALL) {
        return NT_SUCCESS(status) ? STATUS_NOT_FOUND : status;
    }
    if (length == 0 || length > IYAC_HWID_QUERY_MAX) {
        return STATUS_INVALID_BUFFER_SIZE;
    }
    buffer = ExAllocatePool2(POOL_FLAG_PAGED, length, IYAC_POOL_TAG);
    if (buffer == NULL) {
        return STATUS_INSUFFICIENT_RESOURCES;
    }
    status = IoGetDeviceProperty(Pdo, Property, length, buffer, &length);
    if (NT_SUCCESS(status)) {
        *Truncated = IyacCopyFirstString(Dest, DestChars, (const WCHAR *)buffer, length);
    }
    ExFreePoolWithTag(buffer, IYAC_POOL_TAG);
    return status;
}

/* Legge lo spazio di configurazione chiedendolo alla pila del device (sola lettura). */
static NTSTATUS
IyacReadConfig(_In_ PDEVICE_OBJECT Pdo, _Out_writes_bytes_(IYAC_PCI_CONFIG_BYTES) UCHAR *Dest, _Out_ ULONG *Read)
{
    PDEVICE_OBJECT top;
    PUCHAR buffer;
    PIRP irp;
    PIO_STACK_LOCATION stack;
    KEVENT event;
    IO_STATUS_BLOCK iosb;
    NTSTATUS status;

    *Read = 0;
    RtlZeroMemory(Dest, IYAC_PCI_CONFIG_BYTES);

    buffer = (PUCHAR)ExAllocatePool2(POOL_FLAG_NON_PAGED, IYAC_PCI_CONFIG_BYTES, IYAC_POOL_TAG);
    if (buffer == NULL) {
        return STATUS_INSUFFICIENT_RESOURCES;
    }

    top = IoGetAttachedDeviceReference(Pdo);
    KeInitializeEvent(&event, NotificationEvent, FALSE);
    RtlZeroMemory(&iosb, sizeof(iosb));

    irp = IoBuildSynchronousFsdRequest(IRP_MJ_PNP, top, NULL, 0, NULL, &event, &iosb);
    if (irp == NULL) {
        ObDereferenceObject(top);
        ExFreePoolWithTag(buffer, IYAC_POOL_TAG);
        return STATUS_INSUFFICIENT_RESOURCES;
    }
    irp->IoStatus.Status = STATUS_NOT_SUPPORTED;
    irp->IoStatus.Information = 0;

    stack = IoGetNextIrpStackLocation(irp);
    stack->MinorFunction = IRP_MN_READ_CONFIG;
    stack->Parameters.ReadWriteConfig.WhichSpace = PCI_WHICHSPACE_CONFIG;
    stack->Parameters.ReadWriteConfig.Buffer = buffer;
    stack->Parameters.ReadWriteConfig.Offset = 0;
    stack->Parameters.ReadWriteConfig.Length = IYAC_PCI_CONFIG_BYTES;

    status = IoCallDriver(top, irp);
    if (status == STATUS_PENDING) {
        KeWaitForSingleObject(&event, Executive, KernelMode, FALSE, NULL);
        status = iosb.Status;
    }
    if (NT_SUCCESS(status)) {
        ULONG got = (iosb.Information > IYAC_PCI_CONFIG_BYTES) ? IYAC_PCI_CONFIG_BYTES : (ULONG)iosb.Information;
        RtlCopyMemory(Dest, buffer, got);
        *Read = got;
    }

    ObDereferenceObject(top);
    ExFreePoolWithTag(buffer, IYAC_POOL_TAG);
    return status;
}

static VOID
IyacFillRecord(_In_ PDEVICE_OBJECT Pdo, _Out_ IYAC_PCI_RECORD *Record)
{
    ULONG value = 0;
    ULONG length = 0;
    ULONG read = 0;
    DEVPROPTYPE type = 0;
    BOOLEAN truncated = FALSE;
    WCHAR driverKey[8];
    NTSTATUS status;

    RtlZeroMemory(Record, sizeof(*Record));

    if (NT_SUCCESS(IoGetDeviceProperty(Pdo, DevicePropertyBusNumber, sizeof(value), &value, &length))) {
        Record->BusNumber = value;
        Record->Flags |= IYAC_PCI_BUS_VALID;
    }
    if (NT_SUCCESS(IoGetDeviceProperty(Pdo, DevicePropertyAddress, sizeof(value), &value, &length))) {
        Record->Address = value;
        Record->Flags |= IYAC_PCI_ADDRESS_VALID;
    }

    status = IyacQueryStringProperty(Pdo, DevicePropertyHardwareID, Record->HardwareId, IYAC_HWID_CHARS, &truncated);
    if (NT_SUCCESS(status)) {
        Record->Flags |= IYAC_PCI_HWID_VALID;
        if (truncated) {
            Record->Flags |= IYAC_PCI_HWID_TRUNCATED;
        }
    }
    status = IyacQueryStringProperty(Pdo, DevicePropertyClassGuid, Record->ClassGuid, IYAC_GUID_CHARS, &truncated);
    if (NT_SUCCESS(status)) {
        Record->Flags |= IYAC_PCI_CLASSGUID_VALID;
    }

    /* La chiave del driver esiste solo se al device è stato assegnato un driver. */
    status = IoGetDeviceProperty(Pdo, DevicePropertyDriverKeyName, sizeof(driverKey), driverKey, &length);
    if (NT_SUCCESS(status) || status == STATUS_BUFFER_TOO_SMALL) {
        Record->Flags |= IYAC_PCI_HAS_DRIVER;
    }

    value = 0;
    status = IoGetDevicePropertyData(Pdo, &DEVPKEY_Device_ProblemCode, LOCALE_NEUTRAL, 0,
                                     sizeof(value), &value, &length, &type);
    if (NT_SUCCESS(status) && type == DEVPROP_TYPE_UINT32 && length == sizeof(value)) {
        Record->ProblemCode = value;
        Record->Flags |= IYAC_PCI_PROBLEM_VALID;
    }

    if (NT_SUCCESS(IyacReadConfig(Pdo, Record->Config, &read)) && read >= 64) {
        Record->ConfigLength = read;
        Record->Flags |= IYAC_PCI_CONFIG_VALID;
    }
}

_Use_decl_annotations_
NTSTATUS
IyacPciCollect(ULONG StartIndex, IYAC_PCI_OUT *Out)
{
    PDRIVER_OBJECT pci = NULL;
    PDEVICE_OBJECT *list = NULL;
    ULONG count = 0;
    ULONG index = 0;
    ULONG i;
    NTSTATUS status;

    PAGED_CODE();

    Out->StartIndex = StartIndex;
    Out->Count = 0;
    Out->Total = 0;
    Out->Truncated = 0;

    status = IyacReferencePciDriver(&pci);
    if (!NT_SUCCESS(status)) {
        return status;
    }

    status = IyacGetDeviceList(pci, &list, &count);
    if (NT_SUCCESS(status) && list != NULL) {
        for (i = 0; i < count; i++) {
            PDEVICE_OBJECT device = list[i];
            /* Solo i PDO creati da pci.sys per i dispositivi sul bus, non i device dei bridge radice. */
            if (device == NULL || (device->Flags & DO_BUS_ENUMERATED_DEVICE) == 0) {
                continue;
            }
            if (index >= IYAC_PCI_MAX) {
                Out->Truncated = 1;
                break;
            }
            if (index >= StartIndex && Out->Count < IYAC_PCI_PER_PAGE) {
                IyacFillRecord(device, &Out->Records[Out->Count]);
                Out->Count++;
            }
            index++;
        }
        Out->Total = index;
        IyacFreeDeviceList(list, count);
    }

    ObDereferenceObject(pci);
    return status;
}
