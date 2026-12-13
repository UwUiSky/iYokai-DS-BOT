/*
 * ac_driver/driver/driver.c
 * =========================
 * Ingresso del driver KMDF di iYokai AC: crea il device di controllo (solo SYSTEM, esclusivo),
 * la coda degli IOCTL e gestisce apertura e chiusura del device da parte del servizio.
 * Funzioni coperte: SPEC D.18, D165.
 *
 * Il driver non è PnP. Di norma lo avvia il servizio iYokaiAC all'inizio di una sessione e lo ferma alla
 * fine (avvio su richiesta). Solo finché un torneo con l'AC è aperto il servizio lo porta ad avvio con
 * Windows (D188): in quel caso DriverEntry gira presto e non deve dipendere da nulla che manchi all'avvio.
 */
#include "iyac.h"
#define IYAC_AVVISO_DEFINISCI
#include "../include/iyac_avviso.h"   /* avviso in chiaro contro il reverse engineering (D197) */
#include "../include/iyac_lotto.h"    /* variante del lotto della riserva (D197) */

IYAC_GLOBALS g_Iyac;

/* Accesso completo solo a SYSTEM; nessun altro gruppo, nemmeno gli amministratori. */
#define IYAC_DEVICE_SDDL L"D:P(A;;GA;;;SY)"

static NTSTATUS IyacCreateControlDevice(_In_ WDFDRIVER Driver);

#ifdef ALLOC_PRAGMA
#pragma alloc_text(INIT, DriverEntry)
#pragma alloc_text(PAGE, IyacCreateControlDevice)
#pragma alloc_text(PAGE, IyacEvtDriverUnload)
#pragma alloc_text(PAGE, IyacSha256)
#endif

_Use_decl_annotations_
NTSTATUS
DriverEntry(PDRIVER_OBJECT DriverObject, PUNICODE_STRING RegistryPath)
{
    WDF_DRIVER_CONFIG config;
    WDFDRIVER driver;
    NTSTATUS status;

    ULONGLONG loadTime = KeQueryInterruptTime();
    volatile char avviso = ((const volatile char *)IyacAvviso)[0];   /* l'avviso resta nel file: il linker non lo toglie (D197) */
    volatile unsigned char lotto = ((const volatile unsigned char *)IyacLottoSale)[0];   /* il sale del lotto resta nel file */

    UNREFERENCED_PARAMETER(avviso);
    UNREFERENCED_PARAMETER(lotto);

    /* Pool non eseguibile e ExAllocatePool2 anche dove servisse il ripiego. */
    ExInitializeDriverRuntime(DrvRtPoolNxOptIn);

    RtlZeroMemory(&g_Iyac, sizeof(g_Iyac));
    g_Iyac.LoadTime100ns = loadTime;
    ExInitializeFastMutex(&g_Iyac.Lock);
    g_Iyac.ObStatus = STATUS_NOT_SUPPORTED;

    status = AuxKlibInitialize();
    if (!NT_SUCCESS(status)) {
        return status;
    }

    /*
     * Se CNG non è ancora pronto (avvio con Windows) il driver parte lo stesso: il provider si apre alla
     * prima impronta che serve (IyacSha256) e, se manca ancora, il firmware dice «non letto».
     */
    status = BCryptOpenAlgorithmProvider(&g_Iyac.Sha256, BCRYPT_SHA256_ALGORITHM, NULL, BCRYPT_PROV_DISPATCH);
    if (!NT_SUCCESS(status)) {
        g_Iyac.Sha256 = NULL;
    }

    WDF_DRIVER_CONFIG_INIT(&config, WDF_NO_EVENT_CALLBACK);
    config.DriverInitFlags |= WdfDriverInitNonPnpDriver;
    config.EvtDriverUnload = IyacEvtDriverUnload;
    config.DriverPoolTag = IYAC_POOL_TAG;

    status = WdfDriverCreate(DriverObject, RegistryPath, WDF_NO_OBJECT_ATTRIBUTES, &config, &driver);
    if (!NT_SUCCESS(status)) {
        if (g_Iyac.Sha256 != NULL) {
            BCryptCloseAlgorithmProvider(g_Iyac.Sha256, 0);
            g_Iyac.Sha256 = NULL;
        }
        return status;
    }

    status = IyacCreateControlDevice(driver);
    if (!NT_SUCCESS(status)) {
        /* EvtDriverUnload non viene chiamata se DriverEntry fallisce: si chiude qui. */
        if (g_Iyac.Sha256 != NULL) {
            BCryptCloseAlgorithmProvider(g_Iyac.Sha256, 0);
            g_Iyac.Sha256 = NULL;
        }
        return status;
    }

    /* Se una registrazione fallisce il driver resta utile: lo stato lo riferisce al servizio. */
    IyacProtectionInit();
    IyacLogInit();
    return STATUS_SUCCESS;
}

static NTSTATUS
IyacCreateControlDevice(_In_ WDFDRIVER Driver)
{
    DECLARE_CONST_UNICODE_STRING(sddl, IYAC_DEVICE_SDDL);
    DECLARE_CONST_UNICODE_STRING(deviceName, IYAC_NT_DEVICE_NAME);
    DECLARE_CONST_UNICODE_STRING(linkName, IYAC_DOS_DEVICE_NAME);
    PWDFDEVICE_INIT init;
    WDF_FILEOBJECT_CONFIG fileConfig;
    WDF_OBJECT_ATTRIBUTES attributes;
    WDF_IO_QUEUE_CONFIG queueConfig;
    WDFDEVICE device;
    NTSTATUS status;

    PAGED_CODE();

    init = WdfControlDeviceInitAllocate(Driver, &sddl);
    if (init == NULL) {
        return STATUS_INSUFFICIENT_RESOURCES;
    }

    WdfDeviceInitSetDeviceType(init, FILE_DEVICE_UNKNOWN);
    WdfDeviceInitSetCharacteristics(init, FILE_DEVICE_SECURE_OPEN, FALSE);
    /* Un solo handle aperto alla volta: quello del servizio. */
    WdfDeviceInitSetExclusive(init, TRUE);
    WdfDeviceInitSetIoType(init, WdfDeviceIoBuffered);

    status = WdfDeviceInitAssignName(init, &deviceName);
    if (!NT_SUCCESS(status)) {
        WdfDeviceInitFree(init);
        return status;
    }

    WDF_FILEOBJECT_CONFIG_INIT(&fileConfig, IyacEvtFileCreate, IyacEvtFileClose, IyacEvtFileCleanup);
    WdfDeviceInitSetFileObjectConfig(init, &fileConfig, WDF_NO_OBJECT_ATTRIBUTES);

    /* Tutte le richieste a PASSIVE_LEVEL: servono per le letture di PnP, firmware e CNG. */
    WDF_OBJECT_ATTRIBUTES_INIT(&attributes);
    attributes.ExecutionLevel = WdfExecutionLevelPassive;

    status = WdfDeviceCreate(&init, &attributes, &device);
    if (!NT_SUCCESS(status)) {
        if (init != NULL) {
            WdfDeviceInitFree(init);
        }
        return status;
    }

    status = WdfDeviceCreateSymbolicLink(device, &linkName);
    if (!NT_SUCCESS(status)) {
        WdfObjectDelete(device);
        return status;
    }

    /* Coda sequenziale: una richiesta alla volta, niente concorrenza tra IOCTL. */
    WDF_IO_QUEUE_CONFIG_INIT_DEFAULT_QUEUE(&queueConfig, WdfIoQueueDispatchSequential);
    queueConfig.EvtIoDeviceControl = IyacEvtIoDeviceControl;

    status = WdfIoQueueCreate(device, &queueConfig, WDF_NO_OBJECT_ATTRIBUTES, WDF_NO_HANDLE);
    if (!NT_SUCCESS(status)) {
        WdfObjectDelete(device);
        return status;
    }

    WdfControlFinishInitializing(device);
    g_Iyac.Device = device;
    return STATUS_SUCCESS;
}

_Use_decl_annotations_
VOID
IyacEvtDriverUnload(WDFDRIVER Driver)
{
    PEPROCESS opener;

    UNREFERENCED_PARAMETER(Driver);
    PAGED_CODE();

    /* Dopo ObUnRegisterCallbacks nessuna callback è più in corso. */
    IyacProtectionShutdown();
    IyacLogShutdown();
    IyacSmmShutdown();

    ExAcquireFastMutex(&g_Iyac.Lock);
    opener = g_Iyac.Opener;
    g_Iyac.Opener = NULL;
    g_Iyac.OpenerPid = 0;
    InterlockedExchangePointer(&g_Iyac.Protected, NULL);
    ExReleaseFastMutex(&g_Iyac.Lock);
    if (opener != NULL) {
        ObDereferenceObject(opener);
    }

    if (g_Iyac.Sha256 != NULL) {
        BCryptCloseAlgorithmProvider(g_Iyac.Sha256, 0);
        g_Iyac.Sha256 = NULL;
    }
    /* Il device di controllo lo cancella il framework allo scaricamento. */
}

_Use_decl_annotations_
VOID
IyacEvtFileCreate(WDFDEVICE Device, WDFREQUEST Request, WDFFILEOBJECT FileObject)
{
    PEPROCESS process;
    NTSTATUS status = STATUS_SUCCESS;

    UNREFERENCED_PARAMETER(Device);
    UNREFERENCED_PARAMETER(FileObject);

    /* Solo aperture dallo spazio utente: l'SDDL vale solo per loro. */
    if (WdfRequestGetRequestorMode(Request) != UserMode) {
        WdfRequestComplete(Request, STATUS_ACCESS_DENIED);
        return;
    }

    process = IoGetRequestorProcess(WdfRequestWdmGetIrp(Request));
    if (process == NULL) {
        WdfRequestComplete(Request, STATUS_ACCESS_DENIED);
        return;
    }

    ExAcquireFastMutex(&g_Iyac.Lock);
    if (g_Iyac.Opener != NULL) {
        status = STATUS_SHARING_VIOLATION;
    } else {
        ObReferenceObject(process);
        g_Iyac.Opener = process;
        g_Iyac.OpenerPid = HandleToULong(PsGetProcessId(process));
    }
    ExReleaseFastMutex(&g_Iyac.Lock);

    WdfRequestComplete(Request, status);
}

_Use_decl_annotations_
VOID
IyacEvtFileCleanup(WDFFILEOBJECT FileObject)
{
    PEPROCESS opener;

    UNREFERENCED_PARAMETER(FileObject);

    /* Fine sessione: la protezione si spegne prima di lasciare il riferimento al processo. */
    ExAcquireFastMutex(&g_Iyac.Lock);
    opener = g_Iyac.Opener;
    InterlockedExchangePointer(&g_Iyac.Protected, NULL);
    g_Iyac.Opener = NULL;
    g_Iyac.OpenerPid = 0;
    ExReleaseFastMutex(&g_Iyac.Lock);

    if (opener != NULL) {
        ObDereferenceObject(opener);
    }
}

_Use_decl_annotations_
VOID
IyacEvtFileClose(WDFFILEOBJECT FileObject)
{
    UNREFERENCED_PARAMETER(FileObject);
}

_Use_decl_annotations_
NTSTATUS
IyacSha256(const VOID *Data, ULONG Length, UCHAR *Digest)
{
    PAGED_CODE();

    RtlZeroMemory(Digest, 32);
    if (g_Iyac.Sha256 == NULL) {
        /* La coda degli IOCTL è sequenziale: nessuno apre il provider in parallelo. */
        NTSTATUS status = BCryptOpenAlgorithmProvider(&g_Iyac.Sha256, BCRYPT_SHA256_ALGORITHM, NULL,
                                                      BCRYPT_PROV_DISPATCH);
        if (!NT_SUCCESS(status)) {
            g_Iyac.Sha256 = NULL;
            return STATUS_DEVICE_NOT_READY;
        }
    }
    return BCryptHash(g_Iyac.Sha256, NULL, 0, (PUCHAR)Data, Length, Digest, 32);
}
