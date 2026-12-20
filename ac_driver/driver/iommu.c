/*
 * ac_driver/driver/iommu.c
 * ========================
 * Registri di stato e d'errore delle unità IOMMU (D190 7.4, AC6 voce 3), in sola lettura. Le unità si trovano nelle
 * tabelle ACPI DMAR (Intel VT-d, strutture DRHD) e IVRS (AMD-Vi, blocchi IVHD). Per ogni unità si mappa la sua pagina di
 * registri in sola lettura e non in cache, si leggono poche parole a 32 bit dentro __try e si smappa subito.
 * Intel: CAP, GSTS, FSTS, FECTL e la metà alta dei registri d'errore (sorgente, motivo, bit F/T: mai l'indirizzo).
 * AMD: stato, testa e coda del registro eventi. Nessuna scrittura: i bit d'errore li cancella solo Windows.
 * Con un hypervisor (VBS) l'IOMMU è dell'hypervisor: non si legge nulla e lo si dice.
 * Funzioni coperte: SPEC D.18, D190 (DMA_COERENZA.md 7.4).
 */
#include "iyac.h"

#define IYAC_ACPI_SIG_DMAR_T     0x52414D44UL    /* "DMAR" */
#define IYAC_ACPI_SIG_IVRS_T     0x53525649UL    /* "IVRS" */
#define IYAC_ACPI_PROVIDER_T     0x41435049UL    /* "ACPI" */
#define IYAC_IOMMU_TABLE_MAX     (64u * 1024u)
#define IYAC_IOMMU_MIN_BASE      0x100000ull
#define IYAC_IOMMU_INTEL_BYTES   0x1000u
#define IYAC_IOMMU_AMD_BYTES     0x3000u
#define IYAC_DMAR_FIRST          48u             /* intestazione ACPI (36) + larghezza, flag, riservati */
#define IYAC_IVRS_FIRST          48u             /* intestazione ACPI (36) + IVinfo (4) + riservati (8) */

#ifdef ALLOC_PRAGMA
#pragma alloc_text(PAGE, IyacIommuCollect)
#endif

/* Un byte del buffer, 0 fuori dai limiti: il controllo sta dove si legge (anche per /analyze). */
static UCHAR
IyacByte(_In_reads_bytes_(Length) const UCHAR *Buf, _In_ ULONG Length, _In_ ULONG Off)
{
    return (Off < Length) ? Buf[Off] : (UCHAR)0;
}

/* Basi dei registri dalle tabelle: DMAR tipo 0 (DRHD) all'offset 8; IVRS blocchi 0x10/0x11/0x40 all'offset 8.
 * Ogni struttura deve stare tutta dentro la tabella; lunghezze sotto il minimo fermano la lettura. */
static ULONG
IyacIommuBasi(_In_reads_bytes_(Length) const UCHAR *Table, _In_ ULONG Length, _In_ BOOLEAN Amd,
              _Out_writes_(Max) ULONGLONG *Bases, _Out_writes_(Max) ULONG *Segments, _In_ ULONG Max, _Out_ BOOLEAN *Truncated)
{
    ULONG off = Amd ? IYAC_IVRS_FIRST : IYAC_DMAR_FIRST, count = 0, steps = 0;

    *Truncated = FALSE;
    if (Table == NULL || Length < off || Length > IYAC_IOMMU_TABLE_MAX) {
        return 0;
    }
    while (off < Length && Length - off >= 4 && steps++ < 512) {
        ULONG type, len;
        if (Amd) {
            type = IyacByte(Table, Length, off);
            len = (ULONG)IyacByte(Table, Length, off + 2) | ((ULONG)IyacByte(Table, Length, off + 3) << 8);
        } else {
            type = (ULONG)IyacByte(Table, Length, off) | ((ULONG)IyacByte(Table, Length, off + 1) << 8);
            len = (ULONG)IyacByte(Table, Length, off + 2) | ((ULONG)IyacByte(Table, Length, off + 3) << 8);
        }
        if (len < 4 || len > Length - off) {
            break;
        }
        if (((!Amd && type == 0) || (Amd && (type == 0x10 || type == 0x11 || type == 0x40))) && len >= 16) {
            ULONGLONG base = 0;
            ULONG k;
            for (k = 0; k < 8; k++) {
                base |= (ULONGLONG)IyacByte(Table, Length, off + 8 + k) << (8 * k);
            }
            if (count < Max) {
                Bases[count] = base;
                Segments[count] = Amd ? 0 : ((ULONG)IyacByte(Table, Length, off + 6) | ((ULONG)IyacByte(Table, Length, off + 7) << 8));
                count++;
            } else {
                *Truncated = TRUE;
            }
        }
        off += len;
    }
    return count;
}

static BOOLEAN
IyacIommuSovrapponeRam(_In_ ULONGLONG Base, _In_ ULONG Length)
{
    PPHYSICAL_MEMORY_RANGE ranges = MmGetPhysicalMemoryRanges();
    ULONG i;
    BOOLEAN overlap = FALSE;

    if (ranges == NULL) {
        return TRUE;                     /* senza l'elenco della RAM non si mappa nulla */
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

static ULONG
IyacIommuReg(_In_ PUCHAR Mapped, _In_ ULONG Offset)
{
    return READ_REGISTER_ULONG((volatile ULONG *)(Mapped + Offset));
}

/* Legge i registri di un'unità. La base è già stata controllata dal chiamante. */
static VOID
IyacIommuLeggiUnita(_In_ ULONGLONG Base, _In_ BOOLEAN Amd, _Inout_ IYAC_IOMMU_UNIT *U)
{
    ULONG bytes = Amd ? IYAC_IOMMU_AMD_BYTES : IYAC_IOMMU_INTEL_BYTES;
    PHYSICAL_ADDRESS physical;
    PUCHAR mapped;
    BOOLEAN ok = TRUE;

    if (Base < IYAC_IOMMU_MIN_BASE || (Base & 0xFFFull) != 0 || IyacIommuSovrapponeRam(Base, bytes)) {
        U->Flags |= IYAC_IOMMU_U_BASE_RIFIUTATA;
        return;
    }
    physical.QuadPart = (LONGLONG)Base;
    mapped = (PUCHAR)MmMapIoSpaceEx(physical, bytes, PAGE_READONLY | PAGE_NOCACHE);
    if (mapped == NULL) {
        return;
    }
    __try {
        if (!Amd) {
            ULONG capLow = IyacIommuReg(mapped, 0x08), capHigh = IyacIommuReg(mapped, 0x0C);
            U->Cap.Low = capLow;
            U->Cap.High = capHigh;
            U->Global = IyacIommuReg(mapped, 0x1C);
            U->Status = IyacIommuReg(mapped, 0x34);
            U->Control = IyacIommuReg(mapped, 0x38);
            if (capLow == 0xFFFFFFFFu && capHigh == 0xFFFFFFFFu) {
                U->Flags |= IYAC_IOMMU_U_TUTTI_UNO;
            } else {
                /* CAP.FRO (bit 33:24) in unità di 16 byte, CAP.NFR (bit 47:40) + 1 registri. */
                ULONGLONG cap = ((ULONGLONG)capHigh << 32) | capLow;
                ULONG fro = (ULONG)((cap >> 24) & 0x3FFu) * 16u;
                ULONG nfr = (ULONG)((cap >> 40) & 0xFFu) + 1u;
                ULONG i;
                if (U->Global & 0x80000000u) {
                    U->Flags |= IYAC_IOMMU_U_TRADUZIONE;
                }
                U->FaultRecords = nfr;
                for (i = 0; i < nfr && U->FaultCount < IYAC_IOMMU_FAULTS_MAX; i++) {
                    ULONG at = fro + i * 16u;
                    ULONG low, high;
                    if (fro == 0 || at + 16u > bytes) {
                        break;
                    }
                    low = IyacIommuReg(mapped, at + 8u);      /* bit 79:64 del registro: SID */
                    high = IyacIommuReg(mapped, at + 12u);    /* bit 127 F, 126 T, 103:96 FR */
                    if ((high & 0x80000000u) == 0) {
                        continue;                              /* registro vuoto: non si riporta */
                    }
                    U->Faults[U->FaultCount].Index = i;
                    U->Faults[U->FaultCount].SourceId = low & 0xFFFFu;
                    U->Faults[U->FaultCount].Reason = high & 0xFFu;
                    U->Faults[U->FaultCount].Flags = 1u | ((high & 0x40000000u) ? 2u : 0u);
                    U->FaultCount++;
                }
            }
        } else {
            U->EventHead = IyacIommuReg(mapped, 0x2010);   /* 0x2000/0x2008 sono testa/coda del buffer dei comandi */
            U->EventTail = IyacIommuReg(mapped, 0x2018);
            U->Status = IyacIommuReg(mapped, 0x2020);
            if (U->Status == 0xFFFFFFFFu && U->EventHead == 0xFFFFFFFFu) {
                U->Flags |= IYAC_IOMMU_U_TUTTI_UNO;
            }
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        ok = FALSE;
    }
    MmUnmapIoSpace(mapped, bytes);
    if (ok) {
        U->Flags |= IYAC_IOMMU_U_LETTO;
    } else {
        U->FaultCount = 0;
    }
}

static UCHAR *
IyacIommuTabella(_In_ ULONG Signature, _Out_ ULONG *Length)
{
    ULONG needed = 0, got = 0;
    UCHAR *buffer;
    NTSTATUS status = AuxKlibGetSystemFirmwareTable(IYAC_ACPI_PROVIDER_T, Signature, NULL, 0, &needed);

    *Length = 0;
    if (status != STATUS_BUFFER_TOO_SMALL || needed == 0 || needed > IYAC_IOMMU_TABLE_MAX) {
        return NULL;
    }
    buffer = (UCHAR *)ExAllocatePool2(POOL_FLAG_PAGED, needed, IYAC_POOL_TAG);
    if (buffer == NULL) {
        return NULL;
    }
    status = AuxKlibGetSystemFirmwareTable(IYAC_ACPI_PROVIDER_T, Signature, buffer, needed, &got);
    if (!NT_SUCCESS(status) || got > needed) {
        ExFreePoolWithTag(buffer, IYAC_POOL_TAG);
        return NULL;
    }
    *Length = got;
    return buffer;
}

_Use_decl_annotations_
NTSTATUS
IyacIommuCollect(IYAC_IOMMU_OUT *Out)
{
    int regs[4] = { 0, 0, 0, 0 };
    ULONG pass;

    PAGED_CODE();
    RtlZeroMemory(Out, sizeof(*Out));
    __cpuid(regs, 1);
    if (((ULONG)regs[2] & 0x80000000u) != 0) {
        Out->Flags |= IYAC_IOMMU_HYPERVISOR;
    }
    for (pass = 0; pass < 2; pass++) {
        BOOLEAN amd = (BOOLEAN)(pass == 1), truncated = FALSE;
        ULONGLONG bases[IYAC_IOMMU_UNITS_MAX];
        ULONG segments[IYAC_IOMMU_UNITS_MAX];
        ULONG length = 0, count, i;
        UCHAR *table = IyacIommuTabella(amd ? IYAC_ACPI_SIG_IVRS_T : IYAC_ACPI_SIG_DMAR_T, &length);
        if (table == NULL) {
            continue;
        }
        Out->Flags |= amd ? IYAC_IOMMU_IVRS : IYAC_IOMMU_DMAR;
        count = IyacIommuBasi(table, length, amd, bases, segments, IYAC_IOMMU_UNITS_MAX - Out->UnitCount, &truncated);
        ExFreePoolWithTag(table, IYAC_POOL_TAG);
        if (truncated) {
            Out->Flags |= IYAC_IOMMU_TRONCATO;
        }
        for (i = 0; i < count && Out->UnitCount < IYAC_IOMMU_UNITS_MAX; i++) {
            IYAC_IOMMU_UNIT *u = &Out->Units[Out->UnitCount++];
            u->Flags = amd ? IYAC_IOMMU_U_AMD : IYAC_IOMMU_U_INTEL;
            u->Segment = segments[i];
            if ((Out->Flags & IYAC_IOMMU_HYPERVISOR) == 0) {
                IyacIommuLeggiUnita(bases[i], amd, u);
            }
        }
    }
    return STATUS_SUCCESS;
}
