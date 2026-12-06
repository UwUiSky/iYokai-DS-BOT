/*
 * ac_driver/driver/sistema.c
 * ==========================
 * Legge, in sola lettura, i segnali di protezione del sistema: integrità del codice
 * (test signing, HVCI), Kernel DMA Protection, Secure Boot e SetupMode UEFI, debugger del kernel.
 * Sono segnali, non prove: un sistema compromesso a livello di firmware o hypervisor può falsarli.
 * Funzioni coperte: SPEC D.18, D165.
 */
#include "iyac.h"

/* Classi di informazione di sistema lette (sola lettura). */
#define IYAC_SYSINFO_CODE_INTEGRITY 103u  /* SystemCodeIntegrityInformation (documentata) */
#define IYAC_SYSINFO_DMA_GUARD      202u  /* SystemDmaGuardPolicyInformation (non documentata) */

typedef NTSTATUS (NTAPI *IYAC_ZW_QUERY_SYSTEM_INFORMATION)(ULONG, PVOID, ULONG, PULONG);

typedef struct _IYAC_CODE_INTEGRITY_INFO {
    ULONG Length;
    ULONG CodeIntegrityOptions;
} IYAC_CODE_INTEGRITY_INFO;

typedef struct _IYAC_DMA_GUARD_INFO {
    BOOLEAN DmaGuardPolicyEnabled;
} IYAC_DMA_GUARD_INFO;

/* EFI_GLOBAL_VARIABLE {8BE4DF61-93CA-11D2-AA0D-00E098032B8C} */
static GUID IyacEfiGlobalVariable = {
    0x8BE4DF61, 0x93CA, 0x11D2, { 0xAA, 0x0D, 0x00, 0xE0, 0x98, 0x03, 0x2B, 0x8C }
};

#ifdef ALLOC_PRAGMA
#pragma alloc_text(PAGE, IyacSystemStateCollect)
#endif

/* La funzione si cerca per nome tra le esportazioni del kernel: nessuna dichiarazione da indovinare. */
static IYAC_ZW_QUERY_SYSTEM_INFORMATION
IyacGetZwQuerySystemInformation(VOID)
{
    UNICODE_STRING name = RTL_CONSTANT_STRING(L"ZwQuerySystemInformation");
    return (IYAC_ZW_QUERY_SYSTEM_INFORMATION)(ULONG_PTR)MmGetSystemRoutineAddress(&name);
}

static NTSTATUS
IyacReadUefiByte(_In_ PCWSTR Name, _Out_ ULONG *Value)
{
    UNICODE_STRING name;
    UCHAR data[4] = { 0 };
    ULONG length = sizeof(data);
    ULONG attributes = 0;
    NTSTATUS status;

    *Value = 0;
    RtlInitUnicodeString(&name, Name);
    status = ExGetFirmwareEnvironmentVariable(&name, &IyacEfiGlobalVariable, data, &length, &attributes);
    if (NT_SUCCESS(status)) {
        if (length < 1) {
            return STATUS_INVALID_BUFFER_SIZE;
        }
        *Value = (data[0] != 0) ? 1u : 0u;
    }
    return status;
}

_Use_decl_annotations_
VOID
IyacSystemStateCollect(IYAC_SYSTEM_STATE_OUT *Out)
{
    IYAC_ZW_QUERY_SYSTEM_INFORMATION query;
    IYAC_CODE_INTEGRITY_INFO ci;
    IYAC_DMA_GUARD_INFO dma;
    ULONG returned = 0;
    ULONG value = 0;
    NTSTATUS status;

    PAGED_CODE();
    RtlZeroMemory(Out, sizeof(*Out));

    query = IyacGetZwQuerySystemInformation();
    if (query != NULL) {
        RtlZeroMemory(&ci, sizeof(ci));
        ci.Length = sizeof(ci);
        status = query(IYAC_SYSINFO_CODE_INTEGRITY, &ci, sizeof(ci), &returned);
        Out->CiStatus = status;
        if (NT_SUCCESS(status)) {
            Out->CodeIntegrityOptions = ci.CodeIntegrityOptions;
            Out->Valid |= IYAC_STATE_CI_VALID;
        }

        RtlZeroMemory(&dma, sizeof(dma));
        returned = 0;
        status = query(IYAC_SYSINFO_DMA_GUARD, &dma, sizeof(dma), &returned);
        Out->DmaGuardStatus = status;
        if (NT_SUCCESS(status)) {
            Out->DmaGuardPolicyEnabled = dma.DmaGuardPolicyEnabled ? 1u : 0u;
            Out->Valid |= IYAC_STATE_DMAGUARD_VALID;
        }
    } else {
        Out->CiStatus = STATUS_NOT_IMPLEMENTED;
        Out->DmaGuardStatus = STATUS_NOT_IMPLEMENTED;
    }

    /* Su un PC con BIOS classico (non UEFI) la lettura fallisce: lo stato lo dice. */
    status = IyacReadUefiByte(L"SecureBoot", &value);
    Out->SecureBootStatus = status;
    if (NT_SUCCESS(status)) {
        Out->SecureBoot = value;
        Out->Valid |= IYAC_STATE_SECUREBOOT_VALID;
    }
    status = IyacReadUefiByte(L"SetupMode", &value);
    if (NT_SUCCESS(status)) {
        Out->SetupMode = value;
        Out->Valid |= IYAC_STATE_SETUPMODE_VALID;
    }

    Out->KernelDebuggerNotPresent = KdRefreshDebuggerNotPresent() ? 1u : 0u;
    Out->KernelDebuggerEnabled = KD_DEBUGGER_ENABLED ? 1u : 0u;
}
