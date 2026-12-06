/*
 * ac_driver/driver/protezione.c
 * =============================
 * Integrità propria: con ObRegisterCallbacks toglie i diritti pericolosi (terminare, scrivere o
 * leggere la memoria, creare thread, sospendere) alle aperture del SOLO processo del servizio AC
 * fatte da altri processi, e conta i tentativi per riferirli. Nessun altro processo è toccato.
 * Funzioni coperte: SPEC D.18, D165.
 *
 * Non blocca il PC e non impedisce di chiudere la sessione: il servizio si ferma dal Desktop o da
 * Gestione servizi (SCM), che non passano da un handle al processo.
 */
#include "iyac.h"

/* Altitudine delle callback di Ob: stringa numerica unica nel sistema. */
#define IYAC_OB_ALTITUDE L"385210.5172"

/* Diritti tolti sui processi (valori di winnt.h, scritti qui per non dipendere dagli header). */
#define IYAC_PROCESS_TERMINATE        0x0001u
#define IYAC_PROCESS_CREATE_THREAD    0x0002u
#define IYAC_PROCESS_VM_OPERATION     0x0008u
#define IYAC_PROCESS_VM_READ          0x0010u
#define IYAC_PROCESS_VM_WRITE         0x0020u
#define IYAC_PROCESS_DUP_HANDLE       0x0040u
#define IYAC_PROCESS_SET_QUOTA        0x0100u
#define IYAC_PROCESS_SET_INFORMATION  0x0200u
#define IYAC_PROCESS_SUSPEND_RESUME   0x0800u
#define IYAC_PROCESS_STRIP (IYAC_PROCESS_TERMINATE | IYAC_PROCESS_CREATE_THREAD | IYAC_PROCESS_VM_OPERATION | \
                            IYAC_PROCESS_VM_READ | IYAC_PROCESS_VM_WRITE | IYAC_PROCESS_DUP_HANDLE | \
                            IYAC_PROCESS_SET_QUOTA | IYAC_PROCESS_SET_INFORMATION | IYAC_PROCESS_SUSPEND_RESUME)

/* Diritti tolti sui thread del processo protetto. */
#define IYAC_THREAD_TERMINATE            0x0001u
#define IYAC_THREAD_SUSPEND_RESUME       0x0002u
#define IYAC_THREAD_GET_CONTEXT          0x0008u
#define IYAC_THREAD_SET_CONTEXT          0x0010u
#define IYAC_THREAD_SET_INFORMATION      0x0020u
#define IYAC_THREAD_SET_THREAD_TOKEN     0x0080u
#define IYAC_THREAD_IMPERSONATE          0x0100u
#define IYAC_THREAD_DIRECT_IMPERSONATION 0x0200u
#define IYAC_THREAD_STRIP (IYAC_THREAD_TERMINATE | IYAC_THREAD_SUSPEND_RESUME | IYAC_THREAD_GET_CONTEXT | \
                           IYAC_THREAD_SET_CONTEXT | IYAC_THREAD_SET_INFORMATION | IYAC_THREAD_SET_THREAD_TOKEN | \
                           IYAC_THREAD_IMPERSONATE | IYAC_THREAD_DIRECT_IMPERSONATION)

static OB_PREOP_CALLBACK_STATUS IyacPreOperation(_In_ PVOID Context, _Inout_ POB_PRE_OPERATION_INFORMATION Info);

#ifdef ALLOC_PRAGMA
#pragma alloc_text(PAGE, IyacProtectionInit)
#pragma alloc_text(PAGE, IyacProtectionShutdown)
#endif

/*
 * Callback: non pagina, non alloca, non prende lock. Legge Protected e confronta i puntatori.
 */
static OB_PREOP_CALLBACK_STATUS
IyacPreOperation(_In_ PVOID Context, _Inout_ POB_PRE_OPERATION_INFORMATION Info)
{
    PEPROCESS protectedProcess;
    PEPROCESS target;
    ACCESS_MASK strip;
    ACCESS_MASK *desired;
    volatile LONG *counter;

    UNREFERENCED_PARAMETER(Context);

    protectedProcess = (PEPROCESS)InterlockedCompareExchangePointer(&g_Iyac.Protected, NULL, NULL);
    if (protectedProcess == NULL || Info->KernelHandle) {
        return OB_PREOP_SUCCESS;
    }

    if (Info->ObjectType == *PsProcessType) {
        target = (PEPROCESS)Info->Object;
        strip = IYAC_PROCESS_STRIP;
        counter = &g_Iyac.StrippedProcessOpens;
    } else if (Info->ObjectType == *PsThreadType) {
        target = IoThreadToProcess((PETHREAD)Info->Object);
        strip = IYAC_THREAD_STRIP;
        counter = &g_Iyac.StrippedThreadOpens;
    } else {
        return OB_PREOP_SUCCESS;
    }

    /* Solo il processo del servizio, e mai le aperture che il servizio fa su sé stesso. */
    if (target != protectedProcess || PsGetCurrentProcess() == protectedProcess) {
        return OB_PREOP_SUCCESS;
    }

    if (Info->Operation == OB_OPERATION_HANDLE_CREATE) {
        desired = &Info->Parameters->CreateHandleInformation.DesiredAccess;
    } else if (Info->Operation == OB_OPERATION_HANDLE_DUPLICATE) {
        desired = &Info->Parameters->DuplicateHandleInformation.DesiredAccess;
    } else {
        return OB_PREOP_SUCCESS;
    }

    if ((*desired & strip) != 0) {
        *desired &= ~strip;
        InterlockedIncrement(counter);
        InterlockedExchange(&g_Iyac.LastDeniedPid, (LONG)HandleToULong(PsGetCurrentProcessId()));
    }
    return OB_PREOP_SUCCESS;
}

_Use_decl_annotations_
VOID
IyacProtectionInit(VOID)
{
    OB_OPERATION_REGISTRATION operations[2];
    OB_CALLBACK_REGISTRATION registration;
    UNICODE_STRING altitude = RTL_CONSTANT_STRING(IYAC_OB_ALTITUDE);

    PAGED_CODE();

    RtlZeroMemory(operations, sizeof(operations));
    RtlZeroMemory(&registration, sizeof(registration));

    operations[0].ObjectType = PsProcessType;
    operations[0].Operations = OB_OPERATION_HANDLE_CREATE | OB_OPERATION_HANDLE_DUPLICATE;
    operations[0].PreOperation = IyacPreOperation;
    operations[0].PostOperation = NULL;

    operations[1].ObjectType = PsThreadType;
    operations[1].Operations = OB_OPERATION_HANDLE_CREATE | OB_OPERATION_HANDLE_DUPLICATE;
    operations[1].PreOperation = IyacPreOperation;
    operations[1].PostOperation = NULL;

    registration.Version = OB_FLT_REGISTRATION_VERSION;
    registration.OperationRegistrationCount = 2;
    registration.Altitude = altitude;
    registration.RegistrationContext = NULL;
    registration.OperationRegistration = operations;

    g_Iyac.ObStatus = ObRegisterCallbacks(&registration, &g_Iyac.ObHandle);
    if (!NT_SUCCESS(g_Iyac.ObStatus)) {
        g_Iyac.ObHandle = NULL;
    }
}

_Use_decl_annotations_
VOID
IyacProtectionShutdown(VOID)
{
    PAGED_CODE();

    InterlockedExchangePointer(&g_Iyac.Protected, NULL);
    if (g_Iyac.ObHandle != NULL) {
        ObUnRegisterCallbacks(g_Iyac.ObHandle);
        g_Iyac.ObHandle = NULL;
    }
}

/* Protegge il processo che ha aperto il device (non un PID scelto dal chiamante). */
_Use_decl_annotations_
NTSTATUS
IyacProtectOpener(VOID)
{
    NTSTATUS status;

    if (g_Iyac.ObHandle == NULL) {
        return STATUS_NOT_SUPPORTED;
    }
    ExAcquireFastMutex(&g_Iyac.Lock);
    if (g_Iyac.Opener == NULL) {
        status = STATUS_INVALID_DEVICE_STATE;
    } else {
        InterlockedExchangePointer(&g_Iyac.Protected, g_Iyac.Opener);
        status = STATUS_SUCCESS;
    }
    ExReleaseFastMutex(&g_Iyac.Lock);
    return status;
}

_Use_decl_annotations_
VOID
IyacIntegrityCollect(IYAC_INTEGRITY_OUT *Out)
{
    RtlZeroMemory(Out, sizeof(*Out));
    Out->ObStatus = g_Iyac.ObStatus;
    if (g_Iyac.ObHandle != NULL) {
        Out->Flags |= IYAC_INT_OB_REGISTERED;
    }
    ExAcquireFastMutex(&g_Iyac.Lock);
    if (g_Iyac.Protected != NULL && g_Iyac.Protected == (PVOID)g_Iyac.Opener) {
        Out->Flags |= IYAC_INT_PROTECTION_ACTIVE;
        Out->ProtectedPid = g_Iyac.OpenerPid;
    }
    ExReleaseFastMutex(&g_Iyac.Lock);
    Out->StrippedProcessOpens = (ULONG)InterlockedCompareExchange(&g_Iyac.StrippedProcessOpens, 0, 0);
    Out->StrippedThreadOpens = (ULONG)InterlockedCompareExchange(&g_Iyac.StrippedThreadOpens, 0, 0);
    Out->LastDeniedPid = (ULONG)InterlockedCompareExchange(&g_Iyac.LastDeniedPid, 0, 0);
}
