/*
 * ac_driver/driver/smm.c
 * ======================
 * Tracce della System Management Mode (D187), solo letture: conteggio delle SMI per core, registri di
 * protezione del firmware (MSR e chipset), registro delle sorgenti di SMI (SMI_EN) e una misura del tempo
 * rubato con il TSC su tutti i core nello stesso istante. Il driver riferisce i numeri; il servizio li
 * confronta e li manda nel rapporto, il server decide.
 * Funzioni coperte: SPEC D.18, D187 (FIRMWARE_SMM.md 2.1, 2.2, 2.3, 7.1).
 *
 * Regole: CPUID prima di ogni MSR, ogni lettura di MSR dentro __try/__except (un MSR che non c'è vale
 * «sconosciuto», mai una schermata blu), mai una scrittura di firmware o di registri del chipset.
 * L'unica scrittura di MSR è il contatore di prestazioni AMD per contare le SMI, solo se libero, e si rimette a 0.
 */
#include "iyac.h"

#define IYAC_MSR_SMI_COUNT        0x34ul        /* Intel */
#define IYAC_MSR_BOOTGUARD        0x13Aul       /* Intel */
#define IYAC_MSR_SMRR_BASE        0x1F2ul       /* Intel */
#define IYAC_MSR_SMRR_MASK        0x1F3ul       /* Intel */
#define IYAC_MSR_FEATURECTRL      0x4E0ul       /* Intel: MSR_SMM_FEATURE_CONTROL */
#define IYAC_MSR_AMD_HWCR         0xC0010015ul  /* AMD: SmmLock = bit 0 */
#define IYAC_MSR_AMD_SMM_ADDR     0xC0010112ul
#define IYAC_MSR_AMD_SMM_MASK     0xC0010113ul
#define IYAC_MSR_AMD_PERF_CTL0    0xC0010200ul
#define IYAC_MSR_AMD_PERF_CTR0    0xC0010201ul
#define IYAC_AMD_PERF_SMI         0x0043002Bull /* evento LsSmiRx (0x2B), USR|OS|EN: da confermare per ogni famiglia */

#define IYAC_PCI_VENDOR_INTEL     0x8086u
#define IYAC_PCI_NONE             0xFFFFFFFFul
#define IYAC_SMI_EN_OFFSET        0x30u
#define IYAC_SMI_STS_OFFSET       0x34u
#define IYAC_ACPI_SIG_FACP        0x50434146ul  /* "FACP" (FADT) in ordine di byte del firmware */
#define IYAC_FADT_PM1A_EVT_BLK    56u           /* ULONG: porta I/O del blocco PM1a */
#define IYAC_FADT_PM_TMR_BLK      76u           /* ULONG: porta I/O del timer ACPI */
#define IYAC_FADT_FLAGS           112u          /* ULONG: bit 8 = TMR_VAL_EXT (timer a 32 bit) */
#define IYAC_FADT_MIN_BYTES       60u
#define IYAC_FADT_MAX_BYTES       4096u
#define IYAC_CPUID_VENDOR_INTEL   0x756E6547ul  /* "Genu" */
#define IYAC_CPUID_VENDOR_AMD     0x68747541ul  /* "Auth" */

#define IYAC_MSR_MPERF            0xE7ul
#define IYAC_MSR_APERF            0xE8ul
#define IYAC_SECOND_WINDOW_US     2000u
#define IYAC_SAMPLE_SPIN_CAP      20000000ul    /* tetto di giri: se il TSC torna indietro non si resta qui */
#define IYAC_SAMPLE_AHEAD_US      3000u         /* la finestra parte dopo che tutti i DPC sono in coda */
#define IYAC_SAMPLE_WAIT_100NS    5000000ll     /* 500 ms di attesa massima */

typedef struct _IYAC_SMM_RUN IYAC_SMM_RUN;

typedef struct _IYAC_SMM_CORE_CTX {
    KDPC Dpc;
    IYAC_SMM_RUN *Run;
    ULONG Flags;
    ULONG Count;
    ULONG Lost;
    ULONGLONG GapOffsetTsc[IYAC_SMM_GAPS_MAX];
    ULONGLONG GapLengthTsc[IYAC_SMM_GAPS_MAX];
} IYAC_SMM_CORE_CTX;

struct _IYAC_SMM_RUN {
    ULONGLONG StartTsc;
    ULONGLONG WindowTsc;
    ULONGLONG ThresholdTsc;
    volatile LONG Remaining;
    KEVENT Done;
    IYAC_SMM_CORE_CTX Core[IYAC_SMM_CORES_MAX];
};

static volatile LONG g_SmmBusy = 0;
static ULONGLONG g_AmdProgrammed = 0;       /* core dove il contatore di prestazioni l'ha acceso il driver */

#ifdef ALLOC_PRAGMA
#pragma alloc_text(PAGE, IyacSmmCollect)
#pragma alloc_text(PAGE, IyacSmmSample)
#pragma alloc_text(PAGE, IyacSmmShutdown)
#endif

static BOOLEAN
IyacReadMsr(_In_ ULONG Msr, _Out_ ULONGLONG *Value)
{
    BOOLEAN ok = TRUE;
    *Value = 0;
    __try {
        *Value = __readmsr(Msr);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        ok = FALSE;
    }
    return ok;
}

static BOOLEAN
IyacWriteAmdPerfCtl(_In_ ULONG Msr, _In_ ULONGLONG Value)
{
    BOOLEAN ok = TRUE;
    __try {
        __writemsr(Msr, Value);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        ok = FALSE;
    }
    return ok;
}

/* CPUID: produttore, famiglia e modello. Prima di ogni MSR. */
static VOID
IyacCpuInfo(_Inout_ IYAC_SMM_OUT *Out)
{
    int regs[4] = { 0, 0, 0, 0 };
    ULONG family, model;

    __cpuid(regs, 0);
    if ((ULONG)regs[1] == IYAC_CPUID_VENDOR_INTEL) {
        Out->Flags |= IYAC_SMM_INTEL;
    } else if ((ULONG)regs[1] == IYAC_CPUID_VENDOR_AMD) {
        Out->Flags |= IYAC_SMM_AMD;
    }
    regs[0] = regs[1] = regs[2] = regs[3] = 0;
    __cpuid(regs, 1);
    family = ((ULONG)regs[0] >> 8) & 0xFu;
    model = ((ULONG)regs[0] >> 4) & 0xFu;
    if (family == 0xF) {
        family += ((ULONG)regs[0] >> 20) & 0xFFu;
    }
    if (family == 0x6 || family >= 0xF) {
        model += (((ULONG)regs[0] >> 16) & 0xFu) << 4;
    }
    Out->CpuFamily = family;
    Out->CpuModel = model;
    if (((ULONG)regs[2] & 0x80000000ul) != 0) {
        Out->Flags |= IYAC_SMM_HYPERVISOR;
    }
}

/* Lettura di configurazione PCI del bus 0 tramite l'HAL (sola lettura); false se manca la risposta. */
static BOOLEAN
IyacPciRead(_In_ ULONG Device, _In_ ULONG Function, _In_ ULONG Offset, _Out_writes_bytes_(Length) PVOID Buffer, _In_ ULONG Length)
{
    ULONG got = HalGetBusDataByOffset(PCIConfiguration, 0, Device | (Function << 5), Buffer, Offset, Length);
    return got == Length;
}

static BOOLEAN
IyacIsIntelFunction(_In_ ULONG Device, _In_ ULONG Function)
{
    USHORT vendor = 0xFFFF;
    return IyacPciRead(Device, Function, 0, &vendor, sizeof(vendor)) && vendor == IYAC_PCI_VENDOR_INTEL;
}

/* Campi della FADT (tabella ACPI «FACP»): PM1a_EVT_BLK, PM_TMR_BLK e i flag. Falso se la tabella manca o non è sensata:
 * allora le porte non si toccano. */
static BOOLEAN
IyacFadtLeggi(_Out_ ULONG *Pm1aEvt, _Out_ ULONG *PmTmr, _Out_ ULONG *Flags)
{
    PVOID buffer;
    ULONG needed = 0;
    ULONG got = 0;
    NTSTATUS status;
    BOOLEAN ok = FALSE;

    *Pm1aEvt = 0;
    *PmTmr = 0;
    *Flags = 0;
    status = AuxKlibGetSystemFirmwareTable(0x41435049UL, IYAC_ACPI_SIG_FACP, NULL, 0, &needed);
    if (status != STATUS_BUFFER_TOO_SMALL || needed < IYAC_FADT_MIN_BYTES || needed > IYAC_FADT_MAX_BYTES) {
        return FALSE;
    }
    buffer = ExAllocatePool2(POOL_FLAG_PAGED, needed, IYAC_POOL_TAG);
    if (buffer == NULL) {
        return FALSE;
    }
    status = AuxKlibGetSystemFirmwareTable(0x41435049UL, IYAC_ACPI_SIG_FACP, buffer, needed, &got);
    if (NT_SUCCESS(status) && got >= IYAC_FADT_MIN_BYTES && got <= needed) {
        RtlCopyMemory(Pm1aEvt, (PUCHAR)buffer + IYAC_FADT_PM1A_EVT_BLK, sizeof(ULONG));
        if (got >= IYAC_FADT_PM_TMR_BLK + 4) {
            RtlCopyMemory(PmTmr, (PUCHAR)buffer + IYAC_FADT_PM_TMR_BLK, sizeof(ULONG));
        }
        if (got >= IYAC_FADT_FLAGS + 4) {
            RtlCopyMemory(Flags, (PUCHAR)buffer + IYAC_FADT_FLAGS, sizeof(ULONG));
        }
        ok = TRUE;
    }
    ExFreePoolWithTag(buffer, IYAC_POOL_TAG);
    return ok;
}

/* Registri del chipset Intel: SMRAMC e TSEG del host bridge, BIOS_CNTL, base ACPI e SMI_EN. */
static VOID
IyacReadIntelChipset(_Inout_ IYAC_SMM_OUT *Out)
{
    UCHAR byte;
    ULONG dword;

    Out->HostSmramc = IYAC_PCI_NONE;
    Out->HostTsegmb = IYAC_PCI_NONE;
    Out->BiosCntlLpc = IYAC_PCI_NONE;
    Out->BiosCntlSpi = IYAC_PCI_NONE;

    if (IyacIsIntelFunction(0, 0)) {
        if (IyacPciRead(0, 0, 0x88, &byte, 1)) {
            Out->HostSmramc = byte;
            Out->Flags |= IYAC_SMM_PCI_VALID;
        }
        if (IyacPciRead(0, 0, 0xB8, &dword, 4)) {
            Out->HostTsegmb = dword;
        }
    }
    if (IyacIsIntelFunction(31, 0)) {
        /* BIOS_CNTL: BIOSWE bit 0, BLE bit 1, SMM_BWP bit 5. Dopo Skylake sta nel controller SPI (0:1F.5). */
        if (IyacPciRead(31, 0, 0xDC, &byte, 1) && byte != 0xFF) {
            Out->BiosCntlLpc = byte;
        }
        if (IyacPciRead(31, 0, 0x40, &dword, 4) && (dword & 1u) != 0 && IyacPciRead(31, 0, 0x44, &byte, 1) && (byte & 0x80u) != 0) {
            ULONG base = dword & 0xFF80u;
            ULONG fadt = 0, fadtTmr = 0, fadtFlags = 0;
            /* Le porte si leggono solo se la FADT conferma la base: mai su porte a caso. */
            if (base >= 0x100u && base <= 0xFF00u && IyacFadtLeggi(&fadt, &fadtTmr, &fadtFlags) && fadt == base) {
                Out->PmBase = base;
                Out->Flags |= IYAC_SMM_ACPI_BASE_FADT;
                /* Lettura di due registri dello spazio ACPI: SMI_EN e SMI_STS. Nessuna scrittura. */
                Out->SmiEn = READ_PORT_ULONG((PULONG)(ULONG_PTR)(base + IYAC_SMI_EN_OFFSET));
                Out->SmiSts = READ_PORT_ULONG((PULONG)(ULONG_PTR)(base + IYAC_SMI_STS_OFFSET));
                Out->Flags |= IYAC_SMM_SMI_EN_VALID;
            }
        }
    }
    if (IyacIsIntelFunction(31, 5) && IyacPciRead(31, 5, 0xDC, &byte, 1) && byte != 0xFF) {
        Out->BiosCntlSpi = byte;
    }
}

/* AMD: conta le SMI con il contatore 0, solo se libero (PERF_CTL0 a 0) o già acceso da noi. */
static BOOLEAN
IyacAmdSmiCount(_In_ ULONG Core, _Out_ ULONGLONG *Count, _Inout_ ULONG *Flags)
{
    ULONGLONG ctl = 0;
    ULONGLONG ctr = 0;
    ULONGLONG mine = 1ull << Core;

    *Count = 0;
    if (!IyacReadMsr(IYAC_MSR_AMD_PERF_CTL0, &ctl)) {
        return FALSE;
    }
    if ((g_AmdProgrammed & mine) == 0) {
        if (ctl != 0) {
            *Flags |= IYAC_SMM_PERFCTR_BUSY;       /* usato da altri: non si tocca */
            return FALSE;
        }
        if (!IyacWriteAmdPerfCtl(IYAC_MSR_AMD_PERF_CTR0, 0) || !IyacWriteAmdPerfCtl(IYAC_MSR_AMD_PERF_CTL0, IYAC_AMD_PERF_SMI)) {
            return FALSE;
        }
        g_AmdProgrammed |= mine;
    } else if (ctl != IYAC_AMD_PERF_SMI) {
        g_AmdProgrammed &= ~mine;                  /* qualcuno l'ha cambiato: non è più nostro */
        *Flags |= IYAC_SMM_PERFCTR_BUSY;
        return FALSE;
    }
    if (!IyacReadMsr(IYAC_MSR_AMD_PERF_CTR0, &ctr)) {
        return FALSE;
    }
    *Count = ctr & 0x0000FFFFFFFFFFFFull;
    return TRUE;
}

static VOID
IyacSetU64Value(_Out_ IYAC_U64 *Dest, _In_ ULONGLONG Value)
{
    Dest->Low = (ULONG)(Value & 0xFFFFFFFFull);
    Dest->High = (ULONG)(Value >> 32);
}

/* Seconda sorgente di tempo (FIRMWARE_SMM.md 2.2): in una finestra di 2 ms sul core 0 si leggono insieme il timer ACPI
 * (porta dalla FADT, chipset), il TSC e, se la CPU li ha, APERF e MPERF. Un TSC che non va d'accordo con il timer del
 * chipset è stato toccato (SMM, hypervisor). Solo letture; la porta 0x64 si legge una volta (la 0x60 mai). */
static VOID
IyacSecondTimeSource(_Inout_ IYAC_SMM_OUT *Out)
{
    ULONG evt = 0, tmr = 0, flags = 0;
    KAFFINITY previous;
    KIRQL irql;
    ULONG t0 = 0, t1 = 0;
    ULONGLONG tsc0, tsc1, a0 = 0, a1 = 0, m0 = 0, m1 = 0;
    BOOLEAN aperf = FALSE;
    int regs[4] = { 0, 0, 0, 0 };

    __cpuid(regs, 0);
    if ((ULONG)regs[0] >= 6) {
        regs[0] = regs[1] = regs[2] = regs[3] = 0;
        __cpuid(regs, 6);
        aperf = ((ULONG)regs[2] & 1u) != 0;     /* CPUID.6:ECX[0]: APERF/MPERF presenti */
    }
    /* Controller della tastiera: solo lo stato (porta 0x64); 0xFF = nessun controller (o emulazione che non risponde). */
    Out->KbcStatus = READ_PORT_UCHAR((PUCHAR)(ULONG_PTR)0x64);
    Out->Flags |= IYAC_SMM_KBC_VALID;

    if (!IyacFadtLeggi(&evt, &tmr, &flags) || tmr < 0x100u || tmr > 0xFFFCu) {
        return;
    }
    Out->PmtBlock = tmr;
    previous = KeSetSystemAffinityThreadEx((KAFFINITY)1);
    KeRaiseIrql(DISPATCH_LEVEL, &irql);
    t0 = READ_PORT_ULONG((PULONG)(ULONG_PTR)tmr);
    tsc0 = __rdtsc();
    if (aperf) {
        aperf = IyacReadMsr(IYAC_MSR_MPERF, &m0) && IyacReadMsr(IYAC_MSR_APERF, &a0);
    }
    KeStallExecutionProcessor(IYAC_SECOND_WINDOW_US);
    if (aperf) {
        aperf = IyacReadMsr(IYAC_MSR_MPERF, &m1) && IyacReadMsr(IYAC_MSR_APERF, &a1);
    }
    tsc1 = __rdtsc();
    t1 = READ_PORT_ULONG((PULONG)(ULONG_PTR)tmr);
    KeLowerIrql(irql);
    KeRevertToUserAffinityThreadEx(previous);

    Out->PmtTicks = (t1 - t0) & (((flags >> 8) & 1u) != 0 ? 0xFFFFFFFFul : 0x00FFFFFFul);
    Out->WindowUs = IYAC_SECOND_WINDOW_US;
    if (tsc1 > tsc0) {
        IyacSetU64Value(&Out->WindowTsc, tsc1 - tsc0);
        Out->Flags |= IYAC_SMM_PMT_VALID;
    }
    if (aperf && a1 >= a0 && m1 >= m0) {
        IyacSetU64Value(&Out->Aperf, a1 - a0);
        IyacSetU64Value(&Out->Mperf, m1 - m0);
        Out->Flags |= IYAC_SMM_APERF_VALID;
    }
}

_Use_decl_annotations_
NTSTATUS
IyacSmmCollect(IYAC_SMM_OUT *Out)
{
    ULONG cores;
    ULONG i;
    ULONG counted = 0;
    ULONGLONG value;
    BOOLEAN intel, amd;

    PAGED_CODE();
    RtlZeroMemory(Out, sizeof(*Out));
    IyacCpuInfo(Out);
    intel = (Out->Flags & IYAC_SMM_INTEL) != 0;
    amd = (Out->Flags & IYAC_SMM_AMD) != 0;

    cores = KeQueryActiveProcessorCountEx(0);
    if (cores > IYAC_SMM_CORES_MAX) {
        cores = IYAC_SMM_CORES_MAX;
    }
    Out->CoreCount = cores;

    for (i = 0; i < cores; i++) {
        KAFFINITY previous = KeSetSystemAffinityThreadEx((KAFFINITY)1 << i);
        BOOLEAN ok = FALSE;

        if (intel) {
            ok = IyacReadMsr(IYAC_MSR_SMI_COUNT, &value);
            if (ok) {
                IyacSetU64Value(&Out->SmiCount[i], value & 0xFFFFFFFFull);
            }
        } else if (amd) {
            ok = IyacAmdSmiCount(i, &value, &Out->Flags);
            if (ok) {
                IyacSetU64Value(&Out->SmiCount[i], value);
            }
        }
        if (ok) {
            counted++;
        }
        if (i == 0) {
            /* Registri uguali per tutto il pacchetto: bastano sul primo core. */
            if (intel) {
                if (IyacReadMsr(IYAC_MSR_BOOTGUARD, &value)) { IyacSetU64Value(&Out->BootGuard, value); Out->MsrValid |= IYAC_SMM_MSR_BOOTGUARD; }
                if (IyacReadMsr(IYAC_MSR_FEATURECTRL, &value)) { IyacSetU64Value(&Out->SmmFeatureControl, value); Out->MsrValid |= IYAC_SMM_MSR_FEATURECTRL; }
                if (IyacReadMsr(IYAC_MSR_SMRR_BASE, &value)) { IyacSetU64Value(&Out->SmrrBase, value); Out->MsrValid |= IYAC_SMM_MSR_SMRR_BASE; }
                if (IyacReadMsr(IYAC_MSR_SMRR_MASK, &value)) { IyacSetU64Value(&Out->SmrrMask, value); Out->MsrValid |= IYAC_SMM_MSR_SMRR_MASK; }
            } else if (amd) {
                if (IyacReadMsr(IYAC_MSR_AMD_HWCR, &value)) { IyacSetU64Value(&Out->Hwcr, value); Out->MsrValid |= IYAC_SMM_MSR_HWCR; }
                if (IyacReadMsr(IYAC_MSR_AMD_SMM_ADDR, &value)) { IyacSetU64Value(&Out->SmmAddr, value); Out->MsrValid |= IYAC_SMM_MSR_SMM_ADDR; }
                if (IyacReadMsr(IYAC_MSR_AMD_SMM_MASK, &value)) { IyacSetU64Value(&Out->SmmMask, value); Out->MsrValid |= IYAC_SMM_MSR_SMM_MASK; }
            }
        }
        KeRevertToUserAffinityThreadEx(previous);
    }

    if (counted == cores && cores != 0) {
        Out->Flags |= IYAC_SMM_SMI_COUNT_VALID;
        if (amd) {
            Out->Flags |= IYAC_SMM_SMI_BY_PERFCTR;
        }
    }
    if (intel) {
        IyacReadIntelChipset(Out);
    }
    IyacSecondTimeSource(Out);
    return STATUS_SUCCESS;
}

/* Rimette a 0 il contatore di prestazioni dei core dove l'ha acceso il driver. */
_Use_decl_annotations_
VOID
IyacSmmShutdown(VOID)
{
    ULONG i;

    PAGED_CODE();
    for (i = 0; i < IYAC_SMM_CORES_MAX && g_AmdProgrammed != 0; i++) {
        if ((g_AmdProgrammed & (1ull << i)) != 0) {
            KAFFINITY previous = KeSetSystemAffinityThreadEx((KAFFINITY)1 << i);
            (VOID)IyacWriteAmdPerfCtl(IYAC_MSR_AMD_PERF_CTL0, 0);
            KeRevertToUserAffinityThreadEx(previous);
        }
    }
    g_AmdProgrammed = 0;
}

/* ---- tempo rubato: tutti i core leggono il TSC nella stessa finestra ---- */

static VOID
IyacSmmDpc(_In_ PKDPC Dpc, _In_opt_ PVOID Context, _In_opt_ PVOID Arg1, _In_opt_ PVOID Arg2)
{
    IYAC_SMM_CORE_CTX *core = (IYAC_SMM_CORE_CTX *)Context;
    IYAC_SMM_RUN *run;
    ULONGLONG now, previous, end;
    ULONG spins = 0;

    UNREFERENCED_PARAMETER(Dpc);
    UNREFERENCED_PARAMETER(Arg1);
    UNREFERENCED_PARAMETER(Arg2);
    if (core == NULL || core->Run == NULL) {
        return;
    }
    run = core->Run;
    end = run->StartTsc + run->WindowTsc;

    now = __rdtsc();
    if (now > run->StartTsc + run->WindowTsc / 8) {
        core->Flags |= IYAC_SMM_CORE_MISSED;        /* arrivato tardi: la finestra non è la stessa degli altri */
    } else {
        while (now < run->StartTsc && spins++ < IYAC_SAMPLE_SPIN_CAP) {
            now = __rdtsc();
        }
        previous = __rdtsc();
        for (spins = 0; spins < IYAC_SAMPLE_SPIN_CAP; spins++) {
            now = __rdtsc();
            if (now - previous > run->ThresholdTsc) {
                if (core->Count < IYAC_SMM_GAPS_MAX) {
                    core->GapOffsetTsc[core->Count] = previous - run->StartTsc;
                    core->GapLengthTsc[core->Count] = now - previous;
                    core->Count++;
                } else {
                    core->Lost++;
                }
            }
            previous = now;
            if (now >= end) {
                break;
            }
        }
        core->Flags |= IYAC_SMM_CORE_DONE;
    }
    if (InterlockedDecrement(&run->Remaining) == 0) {
        KeSetEvent(&run->Done, IO_NO_INCREMENT, FALSE);
    }
}

/* Misura i tick del TSC per microsecondo contro il contatore di sistema (circa 5 ms). */
static ULONGLONG
IyacTscPerUs(VOID)
{
    LARGE_INTEGER q0, q1, frequency, delay;
    ULONGLONG t0, t1, dq;

    q0 = KeQueryPerformanceCounter(&frequency);
    t0 = __rdtsc();
    delay.QuadPart = -50000;                        /* 5 ms */
    KeDelayExecutionThread(KernelMode, FALSE, &delay);
    q1 = KeQueryPerformanceCounter(NULL);
    t1 = __rdtsc();

    dq = (ULONGLONG)(q1.QuadPart - q0.QuadPart);
    if (dq == 0 || frequency.QuadPart <= 0 || t1 <= t0) {
        return 0;
    }
    /* tick = (t1-t0) / (dq / frequency secondi) / 1e6 */
    return ((t1 - t0) * (ULONGLONG)frequency.QuadPart) / (dq * 1000000ull);
}

_Use_decl_annotations_
NTSTATUS
IyacSmmSample(const IYAC_SMM_SAMPLE_IN *In, IYAC_SMM_SAMPLE_OUT *Out)
{
    IYAC_SMM_RUN *run;
    ULONGLONG perUs;
    ULONG duration, threshold, cores, i;
    LARGE_INTEGER timeout;
    NTSTATUS status = STATUS_SUCCESS;
    BOOLEAN timedOut = FALSE;

    PAGED_CODE();
    RtlZeroMemory(Out, sizeof(*Out));

    if (In->Reserved != 0) {
        return STATUS_INVALID_PARAMETER;
    }
    duration = (In->DurationUs == 0) ? IYAC_SMM_SAMPLE_US_DEF : In->DurationUs;
    threshold = (In->ThresholdUs == 0) ? IYAC_SMM_GAP_US_DEF : In->ThresholdUs;
    if (duration < IYAC_SMM_SAMPLE_US_MIN || duration > IYAC_SMM_SAMPLE_US_MAX || threshold < IYAC_SMM_GAP_US_MIN || threshold >= duration) {
        return STATUS_INVALID_PARAMETER;
    }
    if (InterlockedCompareExchange(&g_SmmBusy, 1, 0) != 0) {
        return STATUS_DEVICE_BUSY;
    }

    perUs = IyacTscPerUs();
    cores = KeQueryActiveProcessorCountEx(0);
    if (cores > IYAC_SMM_CORES_MAX) {
        cores = IYAC_SMM_CORES_MAX;
    }
    if (perUs == 0 || perUs > 100000ull || cores == 0) {
        status = STATUS_NOT_SUPPORTED;               /* TSC non misurabile: «sconosciuto», non un errore grave */
        goto fine;
    }

    run = (IYAC_SMM_RUN *)ExAllocatePool2(POOL_FLAG_NON_PAGED, sizeof(IYAC_SMM_RUN), IYAC_POOL_TAG);
    if (run == NULL) {
        status = STATUS_INSUFFICIENT_RESOURCES;
        goto fine;
    }
    KeInitializeEvent(&run->Done, NotificationEvent, FALSE);
    run->WindowTsc = (ULONGLONG)duration * perUs;
    run->ThresholdTsc = (ULONGLONG)threshold * perUs;
    run->Remaining = (LONG)cores;

    for (i = 0; i < cores; i++) {
        PROCESSOR_NUMBER number;
        run->Core[i].Run = run;
        KeInitializeDpc(&run->Core[i].Dpc, IyacSmmDpc, &run->Core[i]);
        if (!NT_SUCCESS(KeGetProcessorNumberFromIndex(i, &number)) ||
            !NT_SUCCESS(KeSetTargetProcessorDpcEx(&run->Core[i].Dpc, &number))) {
            /* Un core non raggiungibile: la sua parte si conta come già finita e il campione resta parziale. */
            run->Core[i].Run = NULL;
            InterlockedDecrement(&run->Remaining);
            continue;
        }
        KeSetImportanceDpc(&run->Core[i].Dpc, HighImportance);
    }

    run->StartTsc = __rdtsc() + (ULONGLONG)IYAC_SAMPLE_AHEAD_US * perUs;
    for (i = 0; i < cores; i++) {
        if (run->Core[i].Run != NULL) {
            KeInsertQueueDpc(&run->Core[i].Dpc, NULL, NULL);
        }
    }

    if (run->Remaining > 0) {
        timeout.QuadPart = -IYAC_SAMPLE_WAIT_100NS;
        if (KeWaitForSingleObject(&run->Done, Executive, KernelMode, FALSE, &timeout) == STATUS_TIMEOUT) {
            timedOut = TRUE;
            KeFlushQueuedDpcs();                    /* nessun DPC può girare dopo questo punto: la memoria si libera */
        }
    }

    Out->CoreCount = cores;
    Out->DurationUs = duration;
    Out->ThresholdUs = threshold;
    Out->TscKHz = (ULONG)(perUs * 1000ull);
    Out->Flags = IYAC_SMM_SAMPLE_OK;
    for (i = 0; i < cores; i++) {
        IYAC_SMM_CORE_CTX *core = &run->Core[i];
        ULONG g;
        Out->Cores[i].Flags = core->Flags;
        Out->Cores[i].Count = core->Count;
        Out->Cores[i].Lost = core->Lost;
        for (g = 0; g < core->Count && g < IYAC_SMM_GAPS_MAX; g++) {
            Out->Cores[i].Gaps[g].OffsetUs = (ULONG)(core->GapOffsetTsc[g] / perUs);
            Out->Cores[i].Gaps[g].LengthUs = (ULONG)(core->GapLengthTsc[g] / perUs);
        }
        if ((core->Flags & IYAC_SMM_CORE_DONE) == 0) {
            Out->Flags |= IYAC_SMM_SAMPLE_PARTIAL;
        }
    }
    if (timedOut) {
        Out->Flags |= IYAC_SMM_SAMPLE_PARTIAL;
    }
    ExFreePoolWithTag(run, IYAC_POOL_TAG);

fine:
    InterlockedExchange(&g_SmmBusy, 0);
    return status;
}
