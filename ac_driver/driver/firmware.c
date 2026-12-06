/*
 * ac_driver/driver/firmware.c
 * ===========================
 * Legge in sola lettura le tabelle del firmware che Windows conserva (SMBIOS e ACPI) e ne calcola
 * l'impronta SHA-256. Il confronto con i valori noti del modello di scheda madre lo fa il server.
 * Dalla DMAR (Intel VT-d) e dalla IVRS (AMD-Vi) legge solo il campo dei flag, con controllo dei limiti.
 * Funzioni coperte: SPEC D.18, D165.
 *
 * Mai scrittura sul firmware, mai variabili UEFI scritte, mai accesso alla flash.
 */
#include "iyac.h"

/* Provider delle tabelle firmware ('ACPI' e 'RSMB' come in GetSystemFirmwareTable). */
#define IYAC_FW_PROVIDER_ACPI 0x41435049UL
#define IYAC_FW_PROVIDER_RSMB 0x52534D42UL
/* Firme ACPI in ordine di byte del firmware: "DMAR" e "IVRS". */
#define IYAC_ACPI_SIG_DMAR 0x52414D44UL
#define IYAC_ACPI_SIG_IVRS 0x53525649UL

/* Intestazione ACPI: 36 byte. DMAR: larghezza indirizzi a 36, flag a 37. IVRS: IVinfo (4 byte) a 36. */
#define IYAC_ACPI_HEADER_BYTES 36u

#ifdef ALLOC_PRAGMA
#pragma alloc_text(PAGE, IyacFirmwareCollect)
#endif

/*
 * Legge una tabella e ne calcola l'impronta. Se Extra non è NULL copia anche i byte da 36 a 39
 * (quando la tabella è abbastanza lunga), per i flag di DMAR e IVRS.
 */
static NTSTATUS
IyacHashFirmwareTable(_In_ ULONG Provider, _In_ ULONG TableId, _Out_ ULONG *Length,
                      _Out_writes_bytes_(32) UCHAR *Digest, _Out_opt_ ULONG *Extra, _Out_ BOOLEAN *TooBig)
{
    PVOID buffer;
    ULONG needed = 0;
    ULONG got = 0;
    NTSTATUS status;

    *Length = 0;
    *TooBig = FALSE;
    RtlZeroMemory(Digest, 32);
    if (Extra != NULL) {
        *Extra = 0;
    }

    status = AuxKlibGetSystemFirmwareTable(Provider, TableId, NULL, 0, &needed);
    if (status != STATUS_BUFFER_TOO_SMALL) {
        return NT_SUCCESS(status) ? STATUS_NOT_FOUND : status;
    }
    if (needed == 0) {
        return STATUS_NOT_FOUND;
    }
    if (needed > IYAC_FW_TABLE_MAX_BYTES) {
        *Length = needed;
        *TooBig = TRUE;
        return STATUS_INSUFFICIENT_RESOURCES;
    }

    buffer = ExAllocatePool2(POOL_FLAG_PAGED, needed, IYAC_POOL_TAG);
    if (buffer == NULL) {
        return STATUS_INSUFFICIENT_RESOURCES;
    }
    status = AuxKlibGetSystemFirmwareTable(Provider, TableId, buffer, needed, &got);
    if (NT_SUCCESS(status)) {
        if (got > needed) {
            got = needed;
        }
        *Length = got;
        status = IyacSha256(buffer, got, Digest);
        if (NT_SUCCESS(status) && Extra != NULL && got >= IYAC_ACPI_HEADER_BYTES + 4) {
            RtlCopyMemory(Extra, (PUCHAR)buffer + IYAC_ACPI_HEADER_BYTES, sizeof(ULONG));
        }
    }
    ExFreePoolWithTag(buffer, IYAC_POOL_TAG);
    return status;
}

/* Elenco delle firme ACPI (ULONG ciascuna), con tetto. */
static NTSTATUS
IyacListAcpiTables(_Outptr_result_maybenull_ ULONG **Ids, _Out_ ULONG *Count)
{
    ULONG needed = 0;
    ULONG got = 0;
    ULONG *ids;
    NTSTATUS status;

    *Ids = NULL;
    *Count = 0;
    status = AuxKlibEnumerateSystemFirmwareTables(IYAC_FW_PROVIDER_ACPI, NULL, 0, &needed);
    if (status != STATUS_BUFFER_TOO_SMALL) {
        return NT_SUCCESS(status) ? STATUS_NOT_FOUND : status;
    }
    if (needed == 0 || needed > IYAC_FW_LIST_MAX_BYTES || (needed % sizeof(ULONG)) != 0) {
        return STATUS_INVALID_BUFFER_SIZE;
    }
    ids = (ULONG *)ExAllocatePool2(POOL_FLAG_PAGED, needed, IYAC_POOL_TAG);
    if (ids == NULL) {
        return STATUS_INSUFFICIENT_RESOURCES;
    }
    status = AuxKlibEnumerateSystemFirmwareTables(IYAC_FW_PROVIDER_ACPI, ids, needed, &got);
    if (!NT_SUCCESS(status)) {
        ExFreePoolWithTag(ids, IYAC_POOL_TAG);
        return status;
    }
    if (got > needed) {
        got = needed;
    }
    *Ids = ids;
    *Count = got / (ULONG)sizeof(ULONG);
    return STATUS_SUCCESS;
}

_Use_decl_annotations_
NTSTATUS
IyacFirmwareCollect(IYAC_FIRMWARE_OUT *Out)
{
    ULONG *ids = NULL;
    ULONG count = 0;
    ULONG length = 0;
    ULONG extra = 0;
    ULONG i;
    ULONG j;
    BOOLEAN tooBig = FALSE;
    NTSTATUS status;

    PAGED_CODE();

    status = IyacHashFirmwareTable(IYAC_FW_PROVIDER_RSMB, 0, &length, Out->SmbiosSha256, NULL, &tooBig);
    if (NT_SUCCESS(status)) {
        Out->SmbiosLength = length;
        Out->Flags |= IYAC_FW_SMBIOS_VALID;
    }

    status = IyacListAcpiTables(&ids, &count);
    if (!NT_SUCCESS(status) || ids == NULL) {
        /* Senza elenco ACPI il resto del rapporto vale comunque: non è un errore della richiesta. */
        return STATUS_SUCCESS;
    }

    Out->Flags |= IYAC_FW_ACPI_LIST_VALID;
    Out->AcpiTotal = count;
    if (count > IYAC_ACPI_MAX) {
        Out->Flags |= IYAC_FW_ACPI_TRUNCATED;
        count = IYAC_ACPI_MAX;
    }

    for (i = 0; i < count; i++) {
        IYAC_ACPI_RECORD *record = &Out->Tables[i];
        ULONG signature = ids[i];
        BOOLEAN wantExtra = (BOOLEAN)(signature == IYAC_ACPI_SIG_DMAR || signature == IYAC_ACPI_SIG_IVRS);

        record->Signature = signature;
        for (j = 0; j < i; j++) {
            if (ids[j] == signature) {
                record->Flags |= IYAC_ACPI_DUPLICATE;
                break;
            }
        }

        status = IyacHashFirmwareTable(IYAC_FW_PROVIDER_ACPI, signature, &length, record->Sha256,
                                       wantExtra ? &extra : NULL, &tooBig);
        record->Length = length;
        if (NT_SUCCESS(status)) {
            record->Flags |= IYAC_ACPI_HASHED;
            if (signature == IYAC_ACPI_SIG_DMAR && (record->Flags & IYAC_ACPI_DUPLICATE) == 0) {
                Out->Flags |= IYAC_FW_DMAR_PRESENT;
                Out->DmarFlags = (extra >> 8) & 0xFFu; /* secondo byte dopo l'intestazione */
            } else if (signature == IYAC_ACPI_SIG_IVRS && (record->Flags & IYAC_ACPI_DUPLICATE) == 0) {
                Out->Flags |= IYAC_FW_IVRS_PRESENT;
                Out->IvrsInfo = extra;
            }
        } else if (tooBig) {
            record->Flags |= IYAC_ACPI_TOO_BIG;
        } else {
            record->Flags |= IYAC_ACPI_READ_FAILED;
        }
    }
    Out->AcpiCount = count;

    ExFreePoolWithTag(ids, IYAC_POOL_TAG);
    return STATUS_SUCCESS;
}
