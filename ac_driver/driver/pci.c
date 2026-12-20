/*
 * ac_driver/driver/pci.c
 * ======================
 * Elenca i dispositivi PCI/PCIe enumerati dal bus driver di Windows (pci.sys) e ne legge, in sola
 * lettura, proprietà PnP e spazio di configurazione (256 byte) tramite IRP_MN_READ_CONFIG.
 * Il confronto con l'elenco delle schede da DMA lo fa il servizio, non il kernel.
 * Legge anche i 4 KB di una funzione (D189) e cerca un dispositivo per bus e indirizzo.
 * Funzioni coperte: SPEC D.18, D165, D189.
 *
 * Legge anche le risorse PnP (boot config) dei dispositivi, perché la sonda non tocchi mai i registri di altri.
 * Mai MmMapIoSpace, mai accesso diretto alle porte o alle BAR: la lettura passa dal bus driver.
 * Le scritture di prova stanno solo in sonda.c.
 */
#include "iyac.h"
#include <initguid.h>
#include <devpkey.h>

typedef NTSTATUS (NTAPI *IYAC_OB_REFERENCE_BY_NAME)(PUNICODE_STRING, ULONG, PACCESS_STATE, ACCESS_MASK,
                                                    POBJECT_TYPE, KPROCESSOR_MODE, PVOID, PVOID *);

#define IYAC_ENUM_RETRIES 3u
#define IYAC_ENUM_SLACK   32u
#define IYAC_ENUM_HARD_MAX 8192u
#define IYAC_CM_MAX_BYTES  8192u      /* tetto di una lista di risorse PnP */
#define IYAC_CM_MAX_FULL   64u
#define IYAC_CFG_HEADER_TYPE_OFFSET 0x0Eu

#ifdef ALLOC_PRAGMA
#pragma alloc_text(PAGE, IyacPciCollect)
#pragma alloc_text(PAGE, IyacPciOpenDevice)
#pragma alloc_text(PAGE, IyacPciExtCollect)
#pragma alloc_text(PAGE, IyacQueryResources)
#pragma alloc_text(PAGE, IyacPciRangeUsedByOther)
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

/*
 * Passa una richiesta di lettura o scrittura della configurazione alla pila del device.
 * Minor vale IRP_MN_READ_CONFIG; solo sonda.c la chiama con il codice di scrittura (D190).
 */
_Use_decl_annotations_
NTSTATUS
IyacConfigIo(PDEVICE_OBJECT Pdo, UCHAR Minor, ULONG Offset, PVOID Buffer, ULONG Length, ULONG *Done)
{
    PDEVICE_OBJECT top;
    PIRP irp;
    PIO_STACK_LOCATION stack;
    KEVENT event;
    IO_STATUS_BLOCK iosb;
    NTSTATUS status;

    *Done = 0;
    if (Length == 0 || Length > IYAC_PCI_CONFIG_BYTES) {
        return STATUS_INVALID_PARAMETER;
    }

    top = IoGetAttachedDeviceReference(Pdo);
    KeInitializeEvent(&event, NotificationEvent, FALSE);
    RtlZeroMemory(&iosb, sizeof(iosb));

    irp = IoBuildSynchronousFsdRequest(IRP_MJ_PNP, top, NULL, 0, NULL, &event, &iosb);
    if (irp == NULL) {
        ObDereferenceObject(top);
        return STATUS_INSUFFICIENT_RESOURCES;
    }
    irp->IoStatus.Status = STATUS_NOT_SUPPORTED;
    irp->IoStatus.Information = 0;

    stack = IoGetNextIrpStackLocation(irp);
    stack->MinorFunction = Minor;
    stack->Parameters.ReadWriteConfig.WhichSpace = PCI_WHICHSPACE_CONFIG;
    stack->Parameters.ReadWriteConfig.Buffer = Buffer;
    stack->Parameters.ReadWriteConfig.Offset = Offset;
    stack->Parameters.ReadWriteConfig.Length = Length;

    status = IoCallDriver(top, irp);
    if (status == STATUS_PENDING) {
        KeWaitForSingleObject(&event, Executive, KernelMode, FALSE, NULL);
        status = iosb.Status;
    }
    if (NT_SUCCESS(status)) {
        *Done = (iosb.Information > Length) ? Length : (ULONG)iosb.Information;
    }

    ObDereferenceObject(top);
    return status;
}

/* Legge i primi 256 byte dello spazio di configurazione (sola lettura). */
static NTSTATUS
IyacReadConfig(_In_ PDEVICE_OBJECT Pdo, _Out_writes_bytes_(IYAC_PCI_CONFIG_BYTES) UCHAR *Dest, _Out_ ULONG *Read)
{
    PUCHAR buffer;
    NTSTATUS status;

    *Read = 0;
    RtlZeroMemory(Dest, IYAC_PCI_CONFIG_BYTES);

    buffer = (PUCHAR)ExAllocatePool2(POOL_FLAG_NON_PAGED, IYAC_PCI_CONFIG_BYTES, IYAC_POOL_TAG);
    if (buffer == NULL) {
        return STATUS_INSUFFICIENT_RESOURCES;
    }
    status = IyacConfigIo(Pdo, IRP_MN_READ_CONFIG, 0, buffer, IYAC_PCI_CONFIG_BYTES, Read);
    if (NT_SUCCESS(status)) {
        RtlCopyMemory(Dest, buffer, *Read);
    }
    ExFreePoolWithTag(buffer, IYAC_POOL_TAG);
    return status;
}

/*
 * Vero se al device è stato assegnato un driver (esiste la chiave del driver).
 * «Senza driver» SOLO quando Windows risponde che la chiave non c'è (STATUS_OBJECT_NAME_NOT_FOUND):
 * ogni altro errore (dispositivo in rimozione, risorse, ...) vale «ha un driver», cioè non si tocca (SC4-4).
 */
_Use_decl_annotations_
BOOLEAN
IyacPciHasDriver(PDEVICE_OBJECT Pdo)
{
    WCHAR driverKey[8];
    ULONG length = 0;
    NTSTATUS status;

    RtlZeroMemory(driverKey, sizeof(driverKey));
    status = IoGetDeviceProperty(Pdo, DevicePropertyDriverKeyName, sizeof(driverKey), driverKey, &length);
    return (status == STATUS_OBJECT_NAME_NOT_FOUND) ? FALSE : TRUE;
}

static VOID
IyacFillRecord(_In_ PDEVICE_OBJECT Pdo, _Out_ IYAC_PCI_RECORD *Record)
{
    ULONG value = 0;
    ULONG length = 0;
    ULONG read = 0;
    DEVPROPTYPE type = 0;
    BOOLEAN truncated = FALSE;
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
    if (IyacPciHasDriver(Pdo)) {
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

/* Cerca il PDO di una funzione per bus e indirizzo; se lo trova lo restituisce con un riferimento. */
_Use_decl_annotations_
NTSTATUS
IyacPciOpenDevice(ULONG Bus, ULONG Address, PDEVICE_OBJECT *Pdo)
{
    PDRIVER_OBJECT pci = NULL;
    PDEVICE_OBJECT *list = NULL;
    ULONG count = 0;
    ULONG i;
    NTSTATUS status;

    PAGED_CODE();
    *Pdo = NULL;

    status = IyacReferencePciDriver(&pci);
    if (!NT_SUCCESS(status)) {
        return status;
    }
    status = IyacGetDeviceList(pci, &list, &count);
    if (NT_SUCCESS(status) && list == NULL) {
        status = STATUS_NOT_FOUND;      /* elenco vuoto: nessun PDO, quindi nessun successo */
    }
    if (NT_SUCCESS(status) && list != NULL) {
        status = STATUS_NOT_FOUND;
        for (i = 0; i < count; i++) {
            PDEVICE_OBJECT device = list[i];
            ULONG bus = 0, address = 0, length = 0;
            if (device == NULL || (device->Flags & DO_BUS_ENUMERATED_DEVICE) == 0) {
                continue;
            }
            if (!NT_SUCCESS(IoGetDeviceProperty(device, DevicePropertyBusNumber, sizeof(bus), &bus, &length)) ||
                !NT_SUCCESS(IoGetDeviceProperty(device, DevicePropertyAddress, sizeof(address), &address, &length))) {
                continue;
            }
            if (bus == Bus && address == Address) {
                ObReferenceObject(device);
                *Pdo = device;
                status = STATUS_SUCCESS;
                break;
            }
        }
        IyacFreeDeviceList(list, count);
    }
    ObDereferenceObject(pci);
    return status;
}

/* Lista di risorse PnP del device (boot config grezza o tradotta) in memoria del driver, con un tetto. */
_Use_decl_annotations_
NTSTATUS
IyacQueryResources(PDEVICE_OBJECT Pdo, DEVICE_REGISTRY_PROPERTY Property, CM_RESOURCE_LIST **List, ULONG *Bytes)
{
    PVOID buffer;
    ULONG needed = 0;
    ULONG got = 0;
    NTSTATUS status;

    PAGED_CODE();
    *List = NULL;
    *Bytes = 0;

    status = IoGetDeviceProperty(Pdo, Property, 0, NULL, &needed);
    if (status != STATUS_BUFFER_TOO_SMALL) {
        return NT_SUCCESS(status) ? STATUS_NOT_FOUND : status;      /* vuota: nessuna risorsa */
    }
    if (needed < sizeof(ULONG) || needed > IYAC_CM_MAX_BYTES) {
        return STATUS_INVALID_BUFFER_SIZE;
    }
    buffer = ExAllocatePool2(POOL_FLAG_PAGED, needed, IYAC_POOL_TAG);
    if (buffer == NULL) {
        return STATUS_INSUFFICIENT_RESOURCES;
    }
    status = IoGetDeviceProperty(Pdo, Property, needed, buffer, &got);
    if (!NT_SUCCESS(status) || got < sizeof(ULONG) || got > needed) {
        ExFreePoolWithTag(buffer, IYAC_POOL_TAG);
        return NT_SUCCESS(status) ? STATUS_INVALID_BUFFER_SIZE : status;
    }
    *List = (CM_RESOURCE_LIST *)buffer;
    *Bytes = got;
    return STATUS_SUCCESS;
}

/*
 * Il descrittore parziale numero Index, contando in fila quelli di tutti i descrittori completi.
 * Ogni lettura resta dentro Bytes: una lista più corta di quanto dichiara è «rotta» (STATUS_INVALID_PARAMETER).
 * Per la memoria (anche «large») Start e Length sono già decodificati; per gli altri tipi restano 0.
 */
_Use_decl_annotations_
NTSTATUS
IyacCmDescriptor(const CM_RESOURCE_LIST *List, ULONG Bytes, ULONG Index, UCHAR *Type, ULONGLONG *Start, ULONGLONG *Length)
{
    const UCHAR *base = (const UCHAR *)List;
    ULONG offset = (ULONG)FIELD_OFFSET(CM_RESOURCE_LIST, List);
    ULONG headerBytes = (ULONG)FIELD_OFFSET(CM_FULL_RESOURCE_DESCRIPTOR, PartialResourceList.PartialDescriptors);
    ULONG seen = 0;
    ULONG fullCount;
    ULONG full;

    *Type = CmResourceTypeNull;
    *Start = 0;
    *Length = 0;
    if (List == NULL || Bytes < offset) {
        return STATUS_INVALID_PARAMETER;
    }
    fullCount = List->Count;
    if (fullCount > IYAC_CM_MAX_FULL) {
        return STATUS_INVALID_PARAMETER;
    }
    for (full = 0; full < fullCount; full++) {
        const CM_FULL_RESOURCE_DESCRIPTOR *descriptor;
        ULONG partials;

        if (Bytes - offset < headerBytes) {
            return STATUS_INVALID_PARAMETER;
        }
        descriptor = (const CM_FULL_RESOURCE_DESCRIPTOR *)(base + offset);
        partials = descriptor->PartialResourceList.Count;
        offset += headerBytes;
        if (partials > (Bytes - offset) / (ULONG)sizeof(CM_PARTIAL_RESOURCE_DESCRIPTOR)) {
            return STATUS_INVALID_PARAMETER;
        }
        if (Index - seen < partials) {
            const CM_PARTIAL_RESOURCE_DESCRIPTOR *partial =
                (const CM_PARTIAL_RESOURCE_DESCRIPTOR *)(base + offset) + (Index - seen);
            *Type = partial->Type;
            if (partial->Type == CmResourceTypeMemory || partial->Type == CmResourceTypeMemoryLarge) {
                ULONGLONG start = 0;
                *Length = RtlCmDecodeMemIoResource((PCM_PARTIAL_RESOURCE_DESCRIPTOR)partial, &start);
                *Start = start;
            }
            return STATUS_SUCCESS;
        }
        seen += partials;
        offset += partials * (ULONG)sizeof(CM_PARTIAL_RESOURCE_DESCRIPTOR);
    }
    return STATUS_NOT_FOUND;
}

/* Vero se [Base, Base+Length) tocca un descrittore di memoria della lista. Lista rotta o troppo lunga: vero. */
_Use_decl_annotations_
BOOLEAN
IyacCmOverlapsMemory(const CM_RESOURCE_LIST *List, ULONG Bytes, ULONGLONG Base, ULONG Length)
{
    ULONGLONG end = (Base > ~0ull - Length) ? ~0ull : Base + Length;
    ULONG index;

    for (index = 0; index < IYAC_CM_MAX_DESCRIPTORS; index++) {
        UCHAR type = CmResourceTypeNull;
        ULONGLONG start = 0;
        ULONGLONG length = 0;
        ULONGLONG last;
        NTSTATUS status = IyacCmDescriptor(List, Bytes, index, &type, &start, &length);
        if (status == STATUS_NOT_FOUND) {
            return FALSE;
        }
        if (!NT_SUCCESS(status)) {
            return TRUE;
        }
        if ((type != CmResourceTypeMemory && type != CmResourceTypeMemoryLarge) || length == 0) {
            continue;
        }
        last = (start > ~0ull - length) ? ~0ull : start + length;
        if (Base < last && start < end) {
            return TRUE;
        }
    }
    return TRUE;
}

/*
 * Vero se [Base, Base+Length) sta nella boot config di un ALTRO dispositivo PCI (SC4-3: mai registri di altri).
 * I bridge si saltano: nella loro boot config ci sono le finestre del bus, che contengono i BAR dei figli.
 * Elenco non disponibile o risorse illeggibili: vero, cioè non si legge.
 */
_Use_decl_annotations_
BOOLEAN
IyacPciRangeUsedByOther(PDEVICE_OBJECT Self, ULONGLONG Base, ULONG Length)
{
    PDRIVER_OBJECT pci = NULL;
    PDEVICE_OBJECT *list = NULL;
    ULONG count = 0;
    ULONG i;
    BOOLEAN used = TRUE;

    PAGED_CODE();

    if (!NT_SUCCESS(IyacReferencePciDriver(&pci))) {
        return used;
    }
    if (NT_SUCCESS(IyacGetDeviceList(pci, &list, &count)) && list != NULL) {
        used = FALSE;
        for (i = 0; i < count && !used; i++) {
            PDEVICE_OBJECT device = list[i];
            CM_RESOURCE_LIST *resources = NULL;
            ULONG bytes = 0;
            UCHAR header = 0;
            ULONG done = 0;
            NTSTATUS status;

            if (device == NULL || device == Self || (device->Flags & DO_BUS_ENUMERATED_DEVICE) == 0) {
                continue;
            }
            /* Se il tipo di header non si legge, il device si controlla come un endpoint (lato prudente). */
            status = IyacConfigIo(device, IRP_MN_READ_CONFIG, IYAC_CFG_HEADER_TYPE_OFFSET, &header, 1, &done);
            if (NT_SUCCESS(status) && done == 1 && (header & 0x7Fu) != 0) {
                continue;
            }
            status = IyacQueryResources(device, DevicePropertyBootConfiguration, &resources, &bytes);
            if (status == STATUS_OBJECT_NAME_NOT_FOUND || status == STATUS_NOT_FOUND) {
                continue;                       /* nessuna boot config */
            }
            if (!NT_SUCCESS(status) || resources == NULL) {
                used = TRUE;
                break;
            }
            used = IyacCmOverlapsMemory(resources, bytes, Base, Length);
            ExFreePoolWithTag(resources, IYAC_POOL_TAG);
        }
        IyacFreeDeviceList(list, count);
    }
    ObDereferenceObject(pci);
    return used;
}

/* Un byte del buffer, 0 fuori dai limiti: il controllo sta dove si legge (anche per /analyze). */
static UCHAR
IyacByte(_In_reads_bytes_(Length) const UCHAR *Buf, _In_ ULONG Length, _In_ ULONG Off)
{
    return (Off < Length) ? Buf[Off] : (UCHAR)0;
}

/* Cerca la capacità PCI Express nella lista dei primi 256 byte (al più 48 passi, indirizzi allineati). */
_Use_decl_annotations_
BOOLEAN
IyacPciFindExpressCap(const UCHAR *Config, ULONG Length)
{
    ULONG ptr;
    ULONG steps;

    if (Length < 0x40 || (IyacByte(Config, Length, 0x06) & 0x10) == 0) {
        return FALSE;
    }
    ptr = IyacByte(Config, Length, 0x34) & 0xFCu;
    for (steps = 0; steps < 48 && ptr >= 0x40 && ptr < Length && Length - ptr >= 2; steps++) {
        if (IyacByte(Config, Length, ptr) == 0x10) {
            return TRUE;
        }
        ptr = IyacByte(Config, Length, ptr + 1) & 0xFCu;
    }
    return FALSE;
}

/* Legge 4 KB di configurazione di una funzione, a pezzi da 256 byte; lo spazio esteso solo se c'è la capacità PCIe. */
_Use_decl_annotations_
NTSTATUS
IyacPciExtCollect(const IYAC_PCIEXT_IN *In, IYAC_PCIEXT_OUT *Out)
{
    PDEVICE_OBJECT pdo = NULL;
    PUCHAR buffer;
    ULONG done = 0;
    ULONG offset;
    NTSTATUS status;

    PAGED_CODE();
    RtlZeroMemory(Out, sizeof(*Out));
    Out->BusNumber = In->BusNumber;
    Out->Address = In->Address;

    if (In->Reserved != 0) {
        return STATUS_INVALID_PARAMETER;
    }
    status = IyacPciOpenDevice(In->BusNumber, In->Address, &pdo);
    if (!NT_SUCCESS(status)) {
        return status;
    }
    buffer = (PUCHAR)ExAllocatePool2(POOL_FLAG_NON_PAGED, IYAC_PCI_CONFIG_BYTES, IYAC_POOL_TAG);
    if (buffer == NULL) {
        ObDereferenceObject(pdo);
        return STATUS_INSUFFICIENT_RESOURCES;
    }

    status = IyacConfigIo(pdo, IRP_MN_READ_CONFIG, 0, buffer, IYAC_PCI_CONFIG_BYTES, &done);
    if (NT_SUCCESS(status) && done > 0) {
        RtlCopyMemory(Out->Config, buffer, done);
        Out->Length = done;
        if (done == IYAC_PCI_CONFIG_BYTES && IyacPciFindExpressCap(Out->Config, done)) {
            Out->Flags |= IYAC_PCIEXT_HAS_PCIE_CAP;
            for (offset = IYAC_PCI_CONFIG_BYTES; offset < IYAC_PCI_EXT_BYTES; offset += IYAC_PCI_CONFIG_BYTES) {
                NTSTATUS part = IyacConfigIo(pdo, IRP_MN_READ_CONFIG, offset, buffer, IYAC_PCI_CONFIG_BYTES, &done);
                if (!NT_SUCCESS(part) || done != IYAC_PCI_CONFIG_BYTES) {
                    Out->Status = part;
                    break;
                }
                RtlCopyMemory(Out->Config + offset, buffer, done);
                Out->Length = offset + done;
            }
            Out->Flags |= (Out->Length == IYAC_PCI_EXT_BYTES) ? IYAC_PCIEXT_EXT_FULL : IYAC_PCIEXT_EXT_PARTIAL;
        }
        status = STATUS_SUCCESS;
    } else {
        Out->Status = status;
    }

    ExFreePoolWithTag(buffer, IYAC_POOL_TAG);
    ObDereferenceObject(pdo);
    return status;
}
