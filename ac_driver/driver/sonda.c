/*
 * ac_driver/driver/sonda.c
 * ========================
 * Sonde di coerenza su UN dispositivo PCI SENZA driver, solo se il servizio le chiede (D189, D190):
 * lettura di 16 byte in testa a ogni BAR di memoria già attivo e una scrittura di prova sul Latency
 * Timer, sempre ripristinata. In PCI Express quel campo non esiste e resta 0: una scheda che tiene il
 * valore scritto è un dispositivo emulato (DMA_COERENZA.md 2.5 e 7.3).
 * Funzioni coperte: SPEC D.18, D189, D190.
 *
 * Mai su un dispositivo con driver, mai fuori dalla D0, mai sulla RAM, mai su registri di controllo
 * (Command, Status, BAR, capacità): si tocca un solo byte, 0x0D, e lo si rimette com'era.
 * Un BAR si legge solo se sta tutto dentro le risorse che Windows ha dato a QUEL dispositivo (boot config),
 * fuori dalla finestra della piattaforma e da quelle degli altri dispositivi PCI: mai registri di altri (SC4-3).
 */
#include "iyac.h"

#define IYAC_CFG_COMMAND        0x04u
#define IYAC_CFG_HEADER_TYPE    0x0Eu
#define IYAC_CFG_LATENCY        0x0Du
#define IYAC_CFG_BAR0           0x10u
#define IYAC_CMD_MEMORY_ENABLE  0x0002u
#define IYAC_BAR_MIN_ADDRESS    0x100000ull      /* sotto 1 MB non si tocca nulla */
#define IYAC_PROBE_BYTES        (IYAC_PROBE_WORDS * 4u)
#define IYAC_LATENCY_TEST_A     0x5Au
#define IYAC_LATENCY_TEST_B     0xA5u
/* Finestra della piattaforma (IOAPIC, HPET, TPM 0xFED40000, LAPIC, flash del BIOS): mai, neanche se «sua». */
#define IYAC_PLATFORM_WINDOW_START 0x0FEC00000ull
#define IYAC_PLATFORM_WINDOW_END   0x100000000ull

static volatile LONG g_ProbeBusy = 0;

#ifdef ALLOC_PRAGMA
#pragma alloc_text(PAGE, IyacPciProbe)
#endif

/* Vero se [Base, Base+Length) tocca la RAM (o se l'elenco non si può avere: si rifiuta per prudenza). */
static BOOLEAN
IyacOverlapsRam(_In_ ULONGLONG Base, _In_ ULONG Length)
{
    PPHYSICAL_MEMORY_RANGE ranges = MmGetPhysicalMemoryRanges();
    ULONG i;
    BOOLEAN overlap = FALSE;

    if (ranges == NULL) {
        return TRUE;
    }
    for (i = 0; ranges[i].BaseAddress.QuadPart != 0 || ranges[i].NumberOfBytes.QuadPart != 0; i++) {
        ULONGLONG start = (ULONGLONG)ranges[i].BaseAddress.QuadPart;
        ULONGLONG end = start + (ULONGLONG)ranges[i].NumberOfBytes.QuadPart;
        if (Base < end && Base + Length > start) {
            overlap = TRUE;
            break;
        }
    }
    ExFreePool(ranges);
    return overlap;
}

/* Legge 16 byte in testa a un BAR di memoria; false se la lettura non è sicura. */
static BOOLEAN
IyacReadBarHead(_In_ ULONGLONG Base, _Out_writes_(IYAC_PROBE_WORDS) ULONG *Words)
{
    PVOID mapped;
    BOOLEAN ok = TRUE;
    ULONG i;

    RtlZeroMemory(Words, IYAC_PROBE_WORDS * sizeof(ULONG));   /* _Out_: scritto anche quando la lettura si rifiuta */
    if (IyacOverlapsRam(Base, IYAC_PROBE_BYTES)) {
        return FALSE;
    }
    {
        PHYSICAL_ADDRESS physical;
        physical.QuadPart = (LONGLONG)Base;
        mapped = MmMapIoSpaceEx(physical, IYAC_PROBE_BYTES, PAGE_READONLY | PAGE_NOCACHE);
    }
    if (mapped == NULL) {
        return FALSE;
    }
    __try {
        for (i = 0; i < IYAC_PROBE_WORDS; i++) {
            Words[i] = READ_REGISTER_ULONG((volatile ULONG *)((PUCHAR)mapped + i * 4u));
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        ok = FALSE;
    }
    MmUnmapIoSpace(mapped, IYAC_PROBE_BYTES);
    return ok;
}

/* Vero se [Physical, Physical+Length) tocca la finestra della piattaforma. */
static BOOLEAN
IyacInPlatformWindow(_In_ ULONGLONG Physical, _In_ ULONG Length)
{
    return (Physical < IYAC_PLATFORM_WINDOW_END && Physical + Length > IYAC_PLATFORM_WINDOW_START) ? TRUE : FALSE;
}

/*
 * Dove leggere i 16 byte in testa al BAR che sta a Base (indirizzo del bus): solo se [Base, Base+16) è tutto
 * dentro UN descrittore di memoria della boot config grezza di QUESTO dispositivo. L'indirizzo fisico viene dal
 * descrittore tradotto nello stesso posto. Fuori, o nel dubbio (liste mancanti, diverse o rotte): falso.
 */
static BOOLEAN
IyacBarPhysical(_In_ PDEVICE_OBJECT Pdo, _In_ ULONGLONG Base, _Out_ ULONGLONG *Physical)
{
    CM_RESOURCE_LIST *raw = NULL;
    CM_RESOURCE_LIST *translated = NULL;
    ULONG rawBytes = 0;
    ULONG translatedBytes = 0;
    ULONG index;
    BOOLEAN found = FALSE;

    *Physical = 0;
    if (!NT_SUCCESS(IyacQueryResources(Pdo, DevicePropertyBootConfiguration, &raw, &rawBytes)) || raw == NULL ||
        !NT_SUCCESS(IyacQueryResources(Pdo, DevicePropertyBootConfigurationTranslated, &translated, &translatedBytes)) ||
        translated == NULL) {
        goto fine;
    }
    for (index = 0; index < IYAC_CM_MAX_DESCRIPTORS; index++) {
        UCHAR rawType = CmResourceTypeNull;
        UCHAR translatedType = CmResourceTypeNull;
        ULONGLONG rawStart = 0, rawLength = 0, translatedStart = 0, translatedLength = 0, offset;

        if (!NT_SUCCESS(IyacCmDescriptor(raw, rawBytes, index, &rawType, &rawStart, &rawLength))) {
            break;
        }
        if (rawType != CmResourceTypeMemory && rawType != CmResourceTypeMemoryLarge) {
            continue;
        }
        if (Base < rawStart || Base - rawStart > rawLength || rawLength - (Base - rawStart) < IYAC_PROBE_BYTES) {
            continue;
        }
        offset = Base - rawStart;
        /* Il tradotto deve corrispondere: stesso posto, memoria, abbastanza lungo. Se no, nessuna lettura. */
        if (!NT_SUCCESS(IyacCmDescriptor(translated, translatedBytes, index, &translatedType, &translatedStart, &translatedLength)) ||
            (translatedType != CmResourceTypeMemory && translatedType != CmResourceTypeMemoryLarge) ||
            offset > translatedLength || translatedLength - offset < IYAC_PROBE_BYTES ||
            translatedStart > ~0ull - offset ||
            IyacInPlatformWindow(translatedStart + offset, IYAC_PROBE_BYTES)) {
            break;
        }
        *Physical = translatedStart + offset;
        found = TRUE;
        break;
    }
fine:
    if (raw != NULL) {
        ExFreePoolWithTag(raw, IYAC_POOL_TAG);
    }
    if (translated != NULL) {
        ExFreePoolWithTag(translated, IYAC_POOL_TAG);
    }
    return found;
}

static ULONG
IyacLe32(_In_reads_bytes_(4) const UCHAR *P)
{
    return (ULONG)P[0] | ((ULONG)P[1] << 8) | ((ULONG)P[2] << 16) | ((ULONG)P[3] << 24);
}

/* Legge il Latency Timer (un byte a 0x0D). */
static NTSTATUS
IyacReadLatency(_In_ PDEVICE_OBJECT Pdo, _Out_ ULONG *Value)
{
    UCHAR byte = 0;
    ULONG done = 0;
    NTSTATUS status = IyacConfigIo(Pdo, IRP_MN_READ_CONFIG, IYAC_CFG_LATENCY, &byte, 1, &done);
    *Value = (NT_SUCCESS(status) && done == 1) ? byte : 0;
    return (NT_SUCCESS(status) && done != 1) ? STATUS_UNSUCCESSFUL : status;
}

/* Scrive il solo byte del Latency Timer (l'unica scrittura del driver in tutta la configurazione PCI). */
static NTSTATUS
IyacWriteLatency(_In_ PDEVICE_OBJECT Pdo, _In_ UCHAR Value)
{
    ULONG done = 0;
    return IyacConfigIo(Pdo, IRP_MN_WRITE_CONFIG, IYAC_CFG_LATENCY, &Value, 1, &done);
}

/* Prova della scrittura: scrive, rilegge, ripristina SEMPRE e controlla il ripristino. */
static VOID
IyacWriteProbe(_In_ PDEVICE_OBJECT Pdo, _Inout_ IYAC_PROBE_OUT *Out)
{
    ULONG before = 0, after = 0, restored = 0;
    UCHAR test;

    if (!NT_SUCCESS(IyacReadLatency(Pdo, &before))) {
        return;
    }
    Out->LatencyBefore = before;
    test = (before == IYAC_LATENCY_TEST_A) ? IYAC_LATENCY_TEST_B : IYAC_LATENCY_TEST_A;

    if (NT_SUCCESS(IyacWriteLatency(Pdo, test))) {
        Out->Flags |= IYAC_PROBE_WRITE_DONE;
        if (NT_SUCCESS(IyacReadLatency(Pdo, &after))) {
            Out->LatencyAfterWrite = after;
            if (after == test) {
                Out->Flags |= IYAC_PROBE_WRITE_ACCEPTED;
            }
        }
    }

    /* Il ripristino si tenta comunque: anche se la scrittura è fallita a metà, il valore torna com'era. */
    (VOID)IyacWriteLatency(Pdo, (UCHAR)before);
    if (NT_SUCCESS(IyacReadLatency(Pdo, &restored))) {
        Out->LatencyAfterRestore = restored;
        if (restored == before) {
            Out->Flags |= IYAC_PROBE_RESTORED;
        }
    }
}

_Use_decl_annotations_
NTSTATUS
IyacPciProbe(const IYAC_PROBE_IN *In, IYAC_PROBE_OUT *Out)
{
    PDEVICE_OBJECT pdo = NULL;
    UCHAR config[IYAC_PCI_CONFIG_BYTES];
    ULONG done = 0;
    ULONG bar;
    ULONG command;
    NTSTATUS status;

    PAGED_CODE();
    RtlZeroMemory(Out, sizeof(*Out));
    Out->BusNumber = In->BusNumber;
    Out->Address = In->Address;

    if ((In->Flags & ~(IYAC_PROBE_ALLOW_BAR | IYAC_PROBE_ALLOW_WRITE)) != 0 || In->Reserved != 0) {
        return STATUS_INVALID_PARAMETER;
    }
    if (InterlockedCompareExchange(&g_ProbeBusy, 1, 0) != 0) {
        return STATUS_DEVICE_BUSY;
    }

    status = IyacPciOpenDevice(In->BusNumber, In->Address, &pdo);
    if (!NT_SUCCESS(status)) {
        Out->Flags |= IYAC_PROBE_NOT_FOUND;
        status = STATUS_SUCCESS;
        goto fine;
    }

    /* Regola 1: mai su un dispositivo che ha un driver. */
    if (IyacPciHasDriver(pdo)) {
        Out->Flags |= IYAC_PROBE_HAS_DRIVER;
        goto release;
    }

    RtlZeroMemory(config, sizeof(config));
    status = IyacConfigIo(pdo, IRP_MN_READ_CONFIG, 0, config, IYAC_PCI_CONFIG_BYTES, &done);
    if (!NT_SUCCESS(status) || done < 0x40) {
        status = NT_SUCCESS(status) ? STATUS_UNSUCCESSFUL : status;
        goto release;
    }

    /* Regola 2: solo endpoint (header di tipo 0). */
    if ((config[IYAC_CFG_HEADER_TYPE] & 0x7Fu) != 0) {
        Out->Flags |= IYAC_PROBE_NOT_ENDPOINT;
        goto release;
    }

    /* Regola 3: solo in D0. Il registro di gestione energia è nella capacità 0x01, PMCSR a +4, bit 1:0 = stato. */
    {
        ULONG ptr = (config[0x06] & 0x10u) ? (config[0x34] & 0xFCu) : 0;
        ULONG steps;
        BOOLEAN powered = TRUE;
        for (steps = 0; steps < 48 && ptr >= 0x40 && ptr + 6 <= done; steps++) {
            if (config[ptr] == 0x01) {
                powered = ((config[ptr + 4] & 0x03u) == 0);
                break;
            }
            ptr = config[ptr + 1] & 0xFCu;
        }
        if (!powered) {
            Out->Flags |= IYAC_PROBE_NOT_D0;
            goto release;
        }
    }

    command = (ULONG)config[IYAC_CFG_COMMAND] | ((ULONG)config[IYAC_CFG_COMMAND + 1] << 8);

    if ((In->Flags & IYAC_PROBE_ALLOW_BAR) != 0 && (command & IYAC_CMD_MEMORY_ENABLE) != 0) {
        for (bar = 0; bar < IYAC_PCI_BAR_COUNT; bar++) {
            ULONG raw = IyacLe32(config + IYAC_CFG_BAR0 + bar * 4u);
            ULONGLONG base;
            ULONGLONG physical = 0;
            BOOLEAN wide;
            if ((raw & 1u) != 0) {
                continue;                       /* BAR di porte: mai */
            }
            wide = ((raw & 0x06u) == 0x04u);
            if (((raw & 0x06u) != 0) && !wide) {
                continue;                       /* tipo riservato o sotto 1 MB */
            }
            base = raw & 0xFFFFFFF0ull;
            if (wide) {
                if (bar + 1 >= IYAC_PCI_BAR_COUNT) {
                    continue;
                }
                base |= (ULONGLONG)IyacLe32(config + IYAC_CFG_BAR0 + (bar + 1) * 4u) << 32;
            }
            if (base < IYAC_BAR_MIN_ADDRESS) {
                /* sotto 1 MB: mai */
            } else if (!IyacBarPhysical(pdo, base, &physical) || IyacPciRangeUsedByOther(pdo, base, IYAC_PROBE_BYTES)) {
                Out->Flags |= IYAC_PROBE_BAR_OUT_OF_RESOURCES;  /* non è suo (o non si sa): nessuna lettura */
            } else if (IyacReadBarHead(physical, &Out->BarWords[bar * IYAC_PROBE_WORDS])) {
                Out->BarValid |= (1ul << bar);
            }
            if (wide) {
                bar++;
            }
        }
        Out->Flags |= IYAC_PROBE_BAR_DONE;
    }

    if ((In->Flags & IYAC_PROBE_ALLOW_WRITE) != 0) {
        if (IyacPciFindExpressCap(config, done)) {
            IyacWriteProbe(pdo, Out);
        } else {
            Out->Flags |= IYAC_PROBE_NOT_PCIE;
        }
    }
    status = STATUS_SUCCESS;

release:
    ObDereferenceObject(pdo);
fine:
    InterlockedExchange(&g_ProbeBusy, 0);
    return status;
}
