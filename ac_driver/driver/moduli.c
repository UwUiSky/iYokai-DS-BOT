/*
 * ac_driver/driver/moduli.c
 * =========================
 * Elenca i moduli del kernel caricati (percorso e dimensione) con AuxKlibQueryModuleInformation.
 * L'indirizzo di caricamento NON esce: non serve al controllo e rivelerebbe la disposizione del kernel.
 * Il confronto con l'elenco dei driver vulnerabili lo fa il servizio (impronta del file su disco).
 * Funzioni coperte: SPEC D.18, D165.
 */
#include "iyac.h"

#define IYAC_MODULE_RETRIES 3u
#define IYAC_MODULE_SLACK   16u

#ifdef ALLOC_PRAGMA
#pragma alloc_text(PAGE, IyacQueryModules)
#pragma alloc_text(PAGE, IyacModulesCollect)
#endif

_Use_decl_annotations_
NTSTATUS
IyacQueryModules(AUX_MODULE_EXTENDED_INFO **Modules, ULONG *Count)
{
    AUX_MODULE_EXTENDED_INFO *modules = NULL;
    ULONG size = 0;
    ULONG attempt;
    NTSTATUS status;

    PAGED_CODE();
    *Modules = NULL;
    *Count = 0;

    status = AuxKlibQueryModuleInformation(&size, sizeof(AUX_MODULE_EXTENDED_INFO), NULL);
    if (!NT_SUCCESS(status) && status != STATUS_BUFFER_TOO_SMALL) {
        return status;
    }

    for (attempt = 0; attempt < IYAC_MODULE_RETRIES; attempt++) {
        ULONG capacity;
        if (size == 0) {
            return STATUS_NOT_FOUND;
        }
        capacity = size / (ULONG)sizeof(AUX_MODULE_EXTENDED_INFO) + IYAC_MODULE_SLACK;
        if (capacity > IYAC_MODULE_MAX + IYAC_MODULE_SLACK) {
            capacity = IYAC_MODULE_MAX + IYAC_MODULE_SLACK;
        }
        size = capacity * (ULONG)sizeof(AUX_MODULE_EXTENDED_INFO);
        modules = (AUX_MODULE_EXTENDED_INFO *)ExAllocatePool2(POOL_FLAG_PAGED, size, IYAC_POOL_TAG);
        if (modules == NULL) {
            return STATUS_INSUFFICIENT_RESOURCES;
        }
        status = AuxKlibQueryModuleInformation(&size, sizeof(AUX_MODULE_EXTENDED_INFO), modules);
        if (NT_SUCCESS(status)) {
            ULONG got = size / (ULONG)sizeof(AUX_MODULE_EXTENDED_INFO);
            *Modules = modules;
            *Count = (got <= capacity) ? got : capacity;
            return STATUS_SUCCESS;
        }
        ExFreePoolWithTag(modules, IYAC_POOL_TAG);
        modules = NULL;
        if (status != STATUS_BUFFER_TOO_SMALL) {
            return status;
        }
    }
    return STATUS_INSUFFICIENT_RESOURCES;
}

static VOID
IyacFillModule(_In_ const AUX_MODULE_EXTENDED_INFO *Source, _Out_ IYAC_MODULE_RECORD *Record)
{
    ULONG i;

    RtlZeroMemory(Record, sizeof(*Record));
    Record->ImageSize = Source->ImageSize;
    /* Copia limitata e sempre terminata da zero, anche se il nome nel kernel non lo fosse. */
    for (i = 0; i + 1 < IYAC_MODULE_PATH_CHARS && i < AUX_KLIB_MODULE_PATH_LEN; i++) {
        CHAR c = (CHAR)Source->FullPathName[i];
        if (c == '\0') {
            break;
        }
        Record->FullPath[i] = c;
    }
    Record->FileNameOffset = (Source->FileNameOffset < i) ? Source->FileNameOffset : 0;
}

_Use_decl_annotations_
NTSTATUS
IyacModulesCollect(ULONG StartIndex, IYAC_MODULE_OUT *Out)
{
    AUX_MODULE_EXTENDED_INFO *modules = NULL;
    ULONG count = 0;
    ULONG i;
    NTSTATUS status;

    PAGED_CODE();

    Out->StartIndex = StartIndex;
    Out->Count = 0;
    Out->Total = 0;
    Out->Truncated = 0;

    status = IyacQueryModules(&modules, &count);
    if (!NT_SUCCESS(status)) {
        return status;
    }
    if (modules == NULL) {
        return STATUS_NOT_FOUND;
    }
    if (count > IYAC_MODULE_MAX) {
        count = IYAC_MODULE_MAX;
        Out->Truncated = 1;
    }
    Out->Total = count;

    for (i = StartIndex; i < count && Out->Count < IYAC_MODULE_PER_PAGE; i++) {
        IyacFillModule(&modules[i], &Out->Records[Out->Count]);
        Out->Count++;
    }

    ExFreePoolWithTag(modules, IYAC_POOL_TAG);
    return STATUS_SUCCESS;
}
