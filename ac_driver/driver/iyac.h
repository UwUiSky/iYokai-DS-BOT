/*
 * ac_driver/driver/iyac.h
 * =======================
 * Dichiarazioni interne del driver KMDF di iYokai AC: stato globale e funzioni dei singoli moduli.
 * Funzioni coperte: SPEC D.18, D165.
 */
#pragma once

#include <ntifs.h>   /* include ntddk.h; serve per IoGetRequestorProcess, IoThreadToProcess, IoEnumerateDeviceObjectList */
#include <wdf.h>
#include <aux_klib.h>
#include <bcrypt.h>

#include "..\include\iyac_ioctl.h"

#define IYAC_POOL_TAG 'caYi'

/* Tetti interni. */
#define IYAC_FW_TABLE_MAX_BYTES (8u * 1024u * 1024u)
#define IYAC_FW_LIST_MAX_BYTES  (64u * 1024u)
#define IYAC_HWID_QUERY_MAX     (8u * 1024u)

/*
 * Stato globale. Opener e Protected cambiano solo sotto Lock.
 * Protected si legge anche senza Lock (callback di Ob) ma solo per confronto di puntatore:
 * il riferimento a Opener tenuto dal driver impedisce che l'indirizzo venga riusato.
 */
typedef struct _IYAC_GLOBALS {
    WDFDEVICE Device;
    BCRYPT_ALG_HANDLE Sha256;
    FAST_MUTEX Lock;
    PEPROCESS Opener;            /* processo che ha aperto il device (con riferimento) */
    ULONG OpenerPid;
    PVOID volatile Protected;    /* PEPROCESS protetto, oppure NULL */
    PVOID ObHandle;
    NTSTATUS ObStatus;
    volatile LONG StrippedProcessOpens;
    volatile LONG StrippedThreadOpens;
    volatile LONG LastDeniedPid;
    ULONGLONG LoadTime100ns;     /* KeQueryInterruptTime() all'ingresso di DriverEntry */
} IYAC_GLOBALS;

extern IYAC_GLOBALS g_Iyac;

/* driver.c */
DRIVER_INITIALIZE DriverEntry;
EVT_WDF_DRIVER_UNLOAD IyacEvtDriverUnload;
EVT_WDF_DEVICE_FILE_CREATE IyacEvtFileCreate;
EVT_WDF_FILE_CLEANUP IyacEvtFileCleanup;
EVT_WDF_FILE_CLOSE IyacEvtFileClose;

/* ioctl.c */
EVT_WDF_IO_QUEUE_IO_DEVICE_CONTROL IyacEvtIoDeviceControl;

/* sistema.c */
_IRQL_requires_(PASSIVE_LEVEL)
VOID IyacSystemStateCollect(_Out_ IYAC_SYSTEM_STATE_OUT *Out);

/* pci.c */
_IRQL_requires_(PASSIVE_LEVEL)
NTSTATUS IyacPciCollect(_In_ ULONG StartIndex, _Inout_ IYAC_PCI_OUT *Out);

/* Accesso alla configurazione PCI (D189, D190). Minor è IRP_MN_READ_CONFIG; la scrittura la passa solo sonda.c. */
_IRQL_requires_(PASSIVE_LEVEL)
NTSTATUS IyacConfigIo(_In_ PDEVICE_OBJECT Pdo, _In_ UCHAR Minor, _In_ ULONG Offset,
                      _Inout_updates_bytes_(Length) PVOID Buffer, _In_ ULONG Length, _Out_ ULONG *Done);
_IRQL_requires_(PASSIVE_LEVEL)
BOOLEAN IyacPciHasDriver(_In_ PDEVICE_OBJECT Pdo);
#define IYAC_CM_MAX_DESCRIPTORS 64u   /* descrittori parziali guardati al massimo in una lista */
/* Liste di risorse PnP (D190, SC4-3): boot config grezza o tradotta, con un tetto; da liberare con ExFreePoolWithTag. */
_IRQL_requires_(PASSIVE_LEVEL)
NTSTATUS IyacQueryResources(_In_ PDEVICE_OBJECT Pdo, _In_ DEVICE_REGISTRY_PROPERTY Property,
                            _Outptr_result_maybenull_ CM_RESOURCE_LIST **List, _Out_ ULONG *Bytes);
/* Descrittore numero Index (contando in fila tutti i descrittori parziali); ogni lettura resta dentro Bytes. */
NTSTATUS IyacCmDescriptor(_In_reads_bytes_(Bytes) const CM_RESOURCE_LIST *List, _In_ ULONG Bytes, _In_ ULONG Index,
                          _Out_ UCHAR *Type, _Out_ ULONGLONG *Start, _Out_ ULONGLONG *Length);
/* Vero se [Base, Base+Length) tocca un descrittore di memoria della lista (o se la lista è rotta). */
BOOLEAN IyacCmOverlapsMemory(_In_reads_bytes_(Bytes) const CM_RESOURCE_LIST *List, _In_ ULONG Bytes,
                             _In_ ULONGLONG Base, _In_ ULONG Length);
/* Vero se [Base, Base+Length) sta nella boot config di un ALTRO dispositivo PCI, o se non si può sapere. */
_IRQL_requires_(PASSIVE_LEVEL)
BOOLEAN IyacPciRangeUsedByOther(_In_ PDEVICE_OBJECT Self, _In_ ULONGLONG Base, _In_ ULONG Length);
_IRQL_requires_(PASSIVE_LEVEL)
NTSTATUS IyacPciOpenDevice(_In_ ULONG Bus, _In_ ULONG Address, _Outptr_ PDEVICE_OBJECT *Pdo);
BOOLEAN IyacPciFindExpressCap(_In_reads_bytes_(Length) const UCHAR *Config, _In_ ULONG Length);
_IRQL_requires_(PASSIVE_LEVEL)
NTSTATUS IyacPciExtCollect(_In_ const IYAC_PCIEXT_IN *In, _Out_ IYAC_PCIEXT_OUT *Out);

/* sonda.c: letture di BAR e scrittura di prova solo su dispositivi senza driver (D190) */
_IRQL_requires_(PASSIVE_LEVEL)
NTSTATUS IyacPciProbe(_In_ const IYAC_PROBE_IN *In, _Out_ IYAC_PROBE_OUT *Out);

/* smm.c: tracce della SMM (D187), solo letture */
_IRQL_requires_(PASSIVE_LEVEL)
NTSTATUS IyacSmmCollect(_Out_ IYAC_SMM_OUT *Out);
_IRQL_requires_(PASSIVE_LEVEL)
NTSTATUS IyacSmmSample(_In_ const IYAC_SMM_SAMPLE_IN *In, _Out_ IYAC_SMM_SAMPLE_OUT *Out);
_IRQL_requires_(PASSIVE_LEVEL)
VOID IyacSmmShutdown(VOID);

/* iommu.c: registri di stato e d'errore delle unità IOMMU (D190 7.4), solo letture */
_IRQL_requires_(PASSIVE_LEVEL)
NTSTATUS IyacIommuCollect(_Out_ IYAC_IOMMU_OUT *Out);

/* firmware.c */
_IRQL_requires_(PASSIVE_LEVEL)
NTSTATUS IyacFirmwareCollect(_Inout_ IYAC_FIRMWARE_OUT *Out);

/* moduli.c */
/* Elenco dei moduli del kernel in memoria del driver (da liberare con ExFreePoolWithTag e IYAC_POOL_TAG). */
_IRQL_requires_(PASSIVE_LEVEL)
NTSTATUS IyacQueryModules(_Outptr_result_maybenull_ AUX_MODULE_EXTENDED_INFO **Modules, _Out_ ULONG *Count);
_IRQL_requires_(PASSIVE_LEVEL)
NTSTATUS IyacModulesCollect(_In_ ULONG StartIndex, _Inout_ IYAC_MODULE_OUT *Out);

/* registro.c: registro dall'avvio di processi, immagini e moduli già caricati (D188) */
_IRQL_requires_(PASSIVE_LEVEL)
VOID IyacLogInit(VOID);
_IRQL_requires_(PASSIVE_LEVEL)
VOID IyacLogShutdown(VOID);
_IRQL_requires_(PASSIVE_LEVEL)
VOID IyacLogCollect(_In_ ULONG FromSeq, _Inout_ IYAC_EVENT_OUT *Out);

/* protezione.c */
_IRQL_requires_(PASSIVE_LEVEL)
VOID IyacProtectionInit(VOID);
_IRQL_requires_(PASSIVE_LEVEL)
VOID IyacProtectionShutdown(VOID);
_IRQL_requires_max_(APC_LEVEL)
NTSTATUS IyacProtectOpener(VOID);
_IRQL_requires_max_(APC_LEVEL)
VOID IyacIntegrityCollect(_Out_ IYAC_INTEGRITY_OUT *Out);

/* Scrive un intero a 64 bit nelle due parole del contratto. */
FORCEINLINE VOID
IyacSetU64(_Out_ IYAC_U64 *Dest, _In_ ULONGLONG Value)
{
    Dest->Low = (ULONG)(Value & 0xFFFFFFFFull);
    Dest->High = (ULONG)(Value >> 32);
}

/* Utilità comune: SHA-256 con il provider aperto in DriverEntry. */
_IRQL_requires_(PASSIVE_LEVEL)
NTSTATUS IyacSha256(_In_reads_bytes_(Length) const VOID *Data, _In_ ULONG Length, _Out_writes_bytes_(32) UCHAR *Digest);
