/*
 * ac_driver/tests/stub_kernel/kstub.h
 * ===================================
 * Stub minimo di ntifs.h, wdf.h, aux_klib.h e bcrypt.h: serve ai test per controllare la SINTASSI dei sorgenti
 * del driver con gcc (-fsyntax-only) e per provare la logica pura (anelli, filtri) con un piccolo programma.
 * Non è il WDK: dichiara solo ciò che i sorgenti usano. Quando un sorgente usa una funzione nuova va aggiunta qui.
 * Funzioni coperte: SPEC D.18.
 */
#pragma once
#include <stdint.h>
#include <stdlib.h>
#include <stddef.h>
#include <wchar.h>
typedef unsigned long ULONG_; /* evita il long a 8 byte di Linux */
typedef uint32_t ULONG; typedef int32_t LONG; typedef uint16_t USHORT; typedef int16_t SHORT;
typedef uint8_t UCHAR; typedef char CHAR; typedef uint16_t WCHAR; typedef uint8_t BOOLEAN; typedef int32_t BOOL;
typedef uint64_t ULONGLONG; typedef int64_t LONGLONG; typedef uint64_t ULONG_PTR; typedef uint64_t SIZE_T;
typedef void *PVOID; typedef const void *PCVOID; typedef void VOID; typedef uint8_t *PUCHAR; typedef uint32_t *PULONG;
typedef int32_t NTSTATUS; typedef void *HANDLE; typedef const WCHAR *PCWSTR; typedef WCHAR *PWSTR; typedef uint64_t ULONG64;
typedef uint32_t ACCESS_MASK; typedef uint8_t KIRQL; typedef uint64_t KAFFINITY; typedef int KPROCESSOR_MODE;
#define _In_
#define _In_opt_
#define _In_z_
#define _Out_
#define _Out_opt_
#define _Inout_
#define _Outptr_
#define _Outptr_result_maybenull_
#define _In_reads_bytes_(x)
#define _Out_writes_(x)
#define _Out_writes_to_(x, y)
#define _Out_writes_bytes_(x)
#define _In_reads_(x)
#define _In_reads_opt_(x)
#define _Inout_opt_
#define _Inout_updates_(x)
#define _Inout_updates_bytes_(x)
#define _Out_writes_bytes_opt_(x)
#define _IRQL_requires_(x)
#define _IRQL_requires_max_(x)
#define _Use_decl_annotations_
#define _Must_inspect_result_
#define _Success_(x)
#define PAGED_CODE()
#define PAGE 0
#define INIT 0
#define PASSIVE_LEVEL 0
#define APC_LEVEL 1
#define DISPATCH_LEVEL 2
#define FORCEINLINE static inline
#define NTAPI
#define WINAPI
#define TRUE 1
#define FALSE 0
#define UNREFERENCED_PARAMETER(x) ((void)(x))
#define NT_SUCCESS(s) ((s) >= 0)
#define STATUS_SUCCESS 0
#define STATUS_UNSUCCESSFUL ((NTSTATUS)0xC0000001)
#define STATUS_NOT_IMPLEMENTED ((NTSTATUS)0xC0000002)
#define STATUS_INVALID_PARAMETER ((NTSTATUS)0xC000000D)
#define STATUS_ACCESS_DENIED ((NTSTATUS)0xC0000022)
#define STATUS_BUFFER_TOO_SMALL ((NTSTATUS)0xC0000023)
#define STATUS_NOT_FOUND ((NTSTATUS)0xC0000225)
#define STATUS_OBJECT_NAME_NOT_FOUND ((NTSTATUS)0xC0000034)
#define STATUS_NOT_SUPPORTED ((NTSTATUS)0xC00000BB)
#define STATUS_INSUFFICIENT_RESOURCES ((NTSTATUS)0xC000009A)
#define STATUS_INVALID_DEVICE_REQUEST ((NTSTATUS)0xC0000010)
#define STATUS_INVALID_DEVICE_STATE ((NTSTATUS)0xC0000184)
#define STATUS_SHARING_VIOLATION ((NTSTATUS)0xC0000043)
#define STATUS_DEVICE_NOT_READY ((NTSTATUS)0xC00000A3)
#define STATUS_INVALID_BUFFER_SIZE ((NTSTATUS)0xC0000206)
#define STATUS_PENDING ((NTSTATUS)0x103)
#define STATUS_TIMEOUT ((NTSTATUS)0x102)
#define STATUS_NO_MEMORY ((NTSTATUS)0xC0000017)
#define STATUS_DEVICE_CONFIGURATION_ERROR ((NTSTATUS)0xC0000182)
#define STATUS_ILLEGAL_INSTRUCTION ((NTSTATUS)0xC000001D)
#define STATUS_PRIVILEGED_INSTRUCTION ((NTSTATUS)0xC0000096)
#define STATUS_DATA_ERROR ((NTSTATUS)0xC000003E)
#define STATUS_NOT_SAME_DEVICE ((NTSTATUS)0xC00000D4)
#define STATUS_UNSUCCESSFUL_ ((NTSTATUS)0xC0000001)
#define STATUS_INTERNAL_ERROR ((NTSTATUS)0xC00000E5)
#define STATUS_DEVICE_BUSY ((NTSTATUS)0x80000011)
#define STATUS_CANCELLED ((NTSTATUS)0xC0000120)
#define EXCEPTION_EXECUTE_HANDLER 1
#define __try
#define __except(x) if (0)
#define GetExceptionCode() 0
#define ARRAYSIZE(a) (sizeof(a)/sizeof((a)[0]))
#define RTL_NUMBER_OF(a) ARRAYSIZE(a)
#define UserMode 1
#define KernelMode 0
#define Executive 0
#define POOL_FLAG_PAGED 1
#define POOL_FLAG_NON_PAGED 2
#define OBJ_CASE_INSENSITIVE 0x40
#define RTL_CONSTANT_STRING(s) { sizeof(s)-2, sizeof(s), (PWSTR)(s) }
#define DECLARE_CONST_UNICODE_STRING(n, s) const UNICODE_STRING n = RTL_CONSTANT_STRING(s)
#define LOCALE_NEUTRAL 0
#define DO_BUS_ENUMERATED_DEVICE 0x1000
#define DrvRtPoolNxOptIn 1
#define HandleToULong(h) ((ULONG)(ULONG_PTR)(h))
typedef struct _UNICODE_STRING { USHORT Length; USHORT MaximumLength; PWSTR Buffer; } UNICODE_STRING, *PUNICODE_STRING;
typedef struct _GUID { ULONG Data1; USHORT Data2; USHORT Data3; UCHAR Data4[8]; } GUID;
typedef union _LARGE_INTEGER { struct { ULONG LowPart; LONG HighPart; }; LONGLONG QuadPart; } LARGE_INTEGER;
typedef struct _KEVENT { int x; } KEVENT; typedef struct _FAST_MUTEX { int x; } FAST_MUTEX; typedef struct _KSPIN_LOCK_ { int x; } KSPIN_LOCK_;
typedef ULONG_PTR KSPIN_LOCK;
typedef struct _KGROUP_AFFINITY { KAFFINITY Mask; USHORT Group; USHORT Reserved[3]; } KGROUP_AFFINITY, *PKGROUP_AFFINITY;
typedef struct _PROCESSOR_NUMBER { USHORT Group; UCHAR Number; UCHAR Reserved; } PROCESSOR_NUMBER;
typedef struct _IO_STATUS_BLOCK { NTSTATUS Status; ULONG_PTR Information; } IO_STATUS_BLOCK;
typedef struct _EPROCESS *PEPROCESS; typedef struct _ETHREAD *PETHREAD;
typedef struct _DRIVER_OBJECT *PDRIVER_OBJECT; typedef struct _OBJECT_TYPE *POBJECT_TYPE; typedef struct _ACCESS_STATE *PACCESS_STATE;
typedef struct _DEVICE_OBJECT { ULONG Flags; } DEVICE_OBJECT, *PDEVICE_OBJECT;
typedef struct _IRP { IO_STATUS_BLOCK IoStatus; } IRP, *PIRP;
typedef struct _IO_STACK_LOCATION { UCHAR MinorFunction; union { struct { ULONG WhichSpace; PVOID Buffer; ULONG Offset; ULONG Length; } ReadWriteConfig; } Parameters; } IO_STACK_LOCATION, *PIO_STACK_LOCATION;
typedef enum { NotificationEvent, SynchronizationEvent } EVENT_TYPE;
typedef enum { DevicePropertyBusNumber, DevicePropertyAddress, DevicePropertyHardwareID, DevicePropertyClassGuid, DevicePropertyDriverKeyName, DevicePropertyBusTypeGuid, DevicePropertyLegacyBusType, DevicePropertyEnumeratorName, DevicePropertyUINumber, DevicePropertyPhysicalDeviceObjectName, DevicePropertyInstanceId, DevicePropertyBootConfiguration, DevicePropertyBootConfigurationTranslated } DEVICE_REGISTRY_PROPERTY;
typedef ULONG DEVPROPTYPE; typedef struct { GUID fmtid; ULONG pid; } DEVPROPKEY;
#define DEVPROP_TYPE_UINT32 7
extern const DEVPROPKEY DEVPKEY_Device_ProblemCode;
#define IRP_MJ_PNP 27
#define IRP_MN_READ_CONFIG 15
#define IRP_MN_WRITE_CONFIG 16
#define PCI_WHICHSPACE_CONFIG 0
typedef struct { LARGE_INTEGER BaseAddress; LARGE_INTEGER NumberOfBytes; } PHYSICAL_MEMORY_RANGE, *PPHYSICAL_MEMORY_RANGE;
typedef LARGE_INTEGER PHYSICAL_ADDRESS;
/* Liste di risorse PnP (come nel WDK: impacchettate a 4 byte). */
#define FIELD_OFFSET(t, f) ((LONG)offsetof(t, f))
typedef int INTERFACE_TYPE;
#define CmResourceTypeNull 0
#define CmResourceTypePort 1
#define CmResourceTypeInterrupt 2
#define CmResourceTypeMemory 3
#define CmResourceTypeMemoryLarge 7
#define CM_RESOURCE_MEMORY_LARGE_40 0x0200
#define CM_RESOURCE_MEMORY_LARGE_48 0x0400
#define CM_RESOURCE_MEMORY_LARGE_64 0x0800
#pragma pack(push, 4)
typedef struct _CM_PARTIAL_RESOURCE_DESCRIPTOR {
    UCHAR Type; UCHAR ShareDisposition; USHORT Flags;
    union {
        struct { PHYSICAL_ADDRESS Start; ULONG Length; } Generic;
        struct { PHYSICAL_ADDRESS Start; ULONG Length; } Memory;
        struct { PHYSICAL_ADDRESS Start; ULONG Length40; } Memory40;
        struct { PHYSICAL_ADDRESS Start; ULONG Length48; } Memory48;
        struct { PHYSICAL_ADDRESS Start; ULONG Length64; } Memory64;
    } u;
} CM_PARTIAL_RESOURCE_DESCRIPTOR, *PCM_PARTIAL_RESOURCE_DESCRIPTOR;
typedef struct _CM_PARTIAL_RESOURCE_LIST { USHORT Version; USHORT Revision; ULONG Count; CM_PARTIAL_RESOURCE_DESCRIPTOR PartialDescriptors[1]; } CM_PARTIAL_RESOURCE_LIST;
typedef struct _CM_FULL_RESOURCE_DESCRIPTOR { INTERFACE_TYPE InterfaceType; ULONG BusNumber; CM_PARTIAL_RESOURCE_LIST PartialResourceList; } CM_FULL_RESOURCE_DESCRIPTOR;
typedef struct _CM_RESOURCE_LIST { ULONG Count; CM_FULL_RESOURCE_DESCRIPTOR List[1]; } CM_RESOURCE_LIST, *PCM_RESOURCE_LIST;
#pragma pack(pop)
ULONGLONG RtlCmDecodeMemIoResource(const CM_PARTIAL_RESOURCE_DESCRIPTOR *Descriptor, ULONGLONG *Start);
#define PAGE_READONLY 2
#define PAGE_NOCACHE 0x200
PPHYSICAL_MEMORY_RANGE MmGetPhysicalMemoryRanges(void); void ExFreePool(PVOID);
PVOID MmMapIoSpaceEx(PHYSICAL_ADDRESS, SIZE_T, ULONG); void MmUnmapIoSpace(PVOID, SIZE_T);
ULONG READ_REGISTER_ULONG(volatile ULONG*);
typedef struct _KDPC { UCHAR Pad[64]; } KDPC, *PKDPC;
typedef void (*PKDEFERRED_ROUTINE)(PKDPC, PVOID, PVOID, PVOID);
typedef enum { LowImportance, MediumImportance, HighImportance } KDPC_IMPORTANCE;
typedef enum { PCIConfiguration = 4 } BUS_DATA_TYPE;
#define IO_NO_INCREMENT 0
ULONG HalGetBusDataByOffset(BUS_DATA_TYPE, ULONG, ULONG, PVOID, ULONG, ULONG);
ULONG READ_PORT_ULONG(PULONG); UCHAR READ_PORT_UCHAR(PUCHAR);
KAFFINITY KeSetSystemAffinityThreadEx(KAFFINITY); void KeRevertToUserAffinityThreadEx(KAFFINITY);
void KeInitializeDpc(PKDPC, PKDEFERRED_ROUTINE, PVOID); NTSTATUS KeSetTargetProcessorDpcEx(PKDPC, PROCESSOR_NUMBER*);
void KeSetImportanceDpc(PKDPC, KDPC_IMPORTANCE); BOOLEAN KeInsertQueueDpc(PKDPC, PVOID, PVOID); void KeFlushQueuedDpcs(void);
long InterlockedDecrement(volatile LONG*); LONG KeSetEvent(KEVENT*, LONG, BOOLEAN);
PEPROCESS IoGetRequestorProcess(PIRP); PIRP WdfRequestWdmGetIrp_(void*);
PEPROCESS PsGetCurrentProcess(void); HANDLE PsGetProcessId(PEPROCESS); HANDLE PsGetCurrentProcessId(void); PEPROCESS IoThreadToProcess(PETHREAD);
extern POBJECT_TYPE *PsProcessType, *PsThreadType;
void ObReferenceObject(PVOID); void ObDereferenceObject(PVOID);
PVOID ExAllocatePool2(ULONGLONG flags, SIZE_T size, ULONG tag); void ExFreePoolWithTag(PVOID, ULONG);
void RtlZeroMemory(PVOID, SIZE_T); void RtlCopyMemory(PVOID, const void*, SIZE_T); void RtlFillMemory(PVOID, SIZE_T, UCHAR);
void RtlInitUnicodeString(PUNICODE_STRING, PCWSTR);
void ExInitializeFastMutex(FAST_MUTEX*); void ExAcquireFastMutex(FAST_MUTEX*); void ExReleaseFastMutex(FAST_MUTEX*);
void KeInitializeSpinLock(KSPIN_LOCK*); void KeAcquireSpinLock(KSPIN_LOCK*, KIRQL*); void KeReleaseSpinLock(KSPIN_LOCK*, KIRQL);
void KeInitializeEvent(KEVENT*, EVENT_TYPE, BOOLEAN); NTSTATUS KeWaitForSingleObject(PVOID, int, int, BOOLEAN, LARGE_INTEGER*);
long InterlockedIncrement(volatile LONG*); long InterlockedExchange(volatile LONG*, LONG); long InterlockedCompareExchange(volatile LONG*, LONG, LONG);
PVOID InterlockedExchangePointer(PVOID volatile*, PVOID); PVOID InterlockedCompareExchangePointer(PVOID volatile*, PVOID, PVOID);
ULONGLONG KeQueryInterruptTime(void); LARGE_INTEGER KeQueryPerformanceCounter(LARGE_INTEGER*);
void KeQuerySystemTimePrecise(LARGE_INTEGER*); void KeStallExecutionProcessor(ULONG);
KIRQL KeGetCurrentIrql(void); void KeRaiseIrql(KIRQL, KIRQL*); void KeLowerIrql(KIRQL);
ULONG KeQueryActiveProcessorCountEx(USHORT); ULONG KeGetCurrentProcessorNumberEx(PROCESSOR_NUMBER*); NTSTATUS KeGetProcessorNumberFromIndex(ULONG, PROCESSOR_NUMBER*);
void KeSetSystemGroupAffinityThread(PKGROUP_AFFINITY, PKGROUP_AFFINITY); void KeRevertToUserGroupAffinityThread(PKGROUP_AFFINITY);
NTSTATUS KeDelayExecutionThread(int, BOOLEAN, LARGE_INTEGER*);
#define ALL_PROCESSOR_GROUPS 0xFFFF
PVOID MmGetSystemRoutineAddress(PUNICODE_STRING);
NTSTATUS ExGetFirmwareEnvironmentVariable(PUNICODE_STRING, GUID*, PVOID, ULONG*, ULONG*);
BOOLEAN KdRefreshDebuggerNotPresent(void); extern BOOLEAN KD_DEBUGGER_ENABLED_; 
#define KD_DEBUGGER_ENABLED (KD_DEBUGGER_ENABLED_)
NTSTATUS IoGetDeviceProperty(PDEVICE_OBJECT, DEVICE_REGISTRY_PROPERTY, ULONG, PVOID, ULONG*);
NTSTATUS IoGetDevicePropertyData(PDEVICE_OBJECT, const DEVPROPKEY*, ULONG, ULONG, ULONG, PVOID, ULONG*, DEVPROPTYPE*);
NTSTATUS IoEnumerateDeviceObjectList(PDRIVER_OBJECT, PDEVICE_OBJECT*, ULONG, ULONG*);
PDEVICE_OBJECT IoGetAttachedDeviceReference(PDEVICE_OBJECT);
PIRP IoBuildSynchronousFsdRequest(ULONG, PDEVICE_OBJECT, PVOID, ULONG, LARGE_INTEGER*, KEVENT*, IO_STATUS_BLOCK*);
PIO_STACK_LOCATION IoGetNextIrpStackLocation(PIRP); NTSTATUS IoCallDriver(PDEVICE_OBJECT, PIRP);
void ExInitializeDriverRuntime(ULONG); NTSTATUS AuxKlibInitialize(void);
typedef struct _AUX_MODULE_EXTENDED_INFO { ULONG ImageSize; USHORT FileNameOffset; UCHAR FullPathName[256]; } AUX_MODULE_EXTENDED_INFO;
#define AUX_KLIB_MODULE_PATH_LEN 256
NTSTATUS AuxKlibQueryModuleInformation(ULONG*, ULONG, PVOID);
typedef PVOID BCRYPT_ALG_HANDLE; typedef PVOID BCRYPT_HASH_HANDLE;
#define BCRYPT_SHA256_ALGORITHM L"SHA256"
#define BCRYPT_PROV_DISPATCH 8
NTSTATUS BCryptOpenAlgorithmProvider(BCRYPT_ALG_HANDLE*, PCWSTR, PCWSTR, ULONG); NTSTATUS BCryptCloseAlgorithmProvider(BCRYPT_ALG_HANDLE, ULONG);
NTSTATUS BCryptHash(BCRYPT_ALG_HANDLE, PUCHAR, ULONG, PUCHAR, ULONG, PUCHAR, ULONG);
NTSTATUS BCryptGenRandom(BCRYPT_ALG_HANDLE, PUCHAR, ULONG, ULONG);
/* Collegamenti simbolici del gestore degli oggetti e numeri casuali (registro.c) */
typedef struct _OBJECT_ATTRIBUTES { ULONG Length; HANDLE RootDirectory; PUNICODE_STRING ObjectName; ULONG Attributes; PVOID SecurityDescriptor; PVOID SecurityQualityOfService; } OBJECT_ATTRIBUTES, *POBJECT_ATTRIBUTES;
#define OBJ_KERNEL_HANDLE 0x200
#define SYMBOLIC_LINK_QUERY 0x0001
#define InitializeObjectAttributes(p, n, a, r, s) do { (p)->Length = sizeof(OBJECT_ATTRIBUTES); (p)->RootDirectory = (r); (p)->Attributes = (a); (p)->ObjectName = (n); (p)->SecurityDescriptor = (s); (p)->SecurityQualityOfService = NULL; } while (0)
NTSTATUS ZwOpenSymbolicLinkObject(HANDLE*, ACCESS_MASK, POBJECT_ATTRIBUTES); NTSTATUS ZwQuerySymbolicLinkObject(HANDLE, PUNICODE_STRING, ULONG*); NTSTATUS ZwClose(HANDLE);
#define STATUS_OBJECT_TYPE_MISMATCH ((NTSTATUS)0xC0000024)
#define BCRYPT_USE_SYSTEM_PREFERRED_RNG 0x00000002
/* Ob */
typedef enum { OB_OPERATION_HANDLE_CREATE = 1, OB_OPERATION_HANDLE_DUPLICATE = 2 } OB_OPERATION;
typedef enum { OB_PREOP_SUCCESS } OB_PREOP_CALLBACK_STATUS;
typedef struct _OB_PRE_CREATE_HANDLE_INFORMATION { ACCESS_MASK DesiredAccess; } OB_PRE_CREATE_HANDLE_INFORMATION;
typedef struct _OB_PRE_DUPLICATE_HANDLE_INFORMATION { ACCESS_MASK DesiredAccess; } OB_PRE_DUPLICATE_HANDLE_INFORMATION;
typedef union _OB_PRE_OPERATION_PARAMETERS { OB_PRE_CREATE_HANDLE_INFORMATION CreateHandleInformation; OB_PRE_DUPLICATE_HANDLE_INFORMATION DuplicateHandleInformation; } OB_PRE_OPERATION_PARAMETERS, *POB_PRE_OPERATION_PARAMETERS;
typedef struct _OB_PRE_OPERATION_INFORMATION { OB_OPERATION Operation; BOOLEAN KernelHandle; PVOID Object; POBJECT_TYPE ObjectType; POB_PRE_OPERATION_PARAMETERS Parameters; } OB_PRE_OPERATION_INFORMATION, *POB_PRE_OPERATION_INFORMATION;
typedef OB_PREOP_CALLBACK_STATUS (*POB_PRE_OPERATION_CALLBACK)(PVOID, POB_PRE_OPERATION_INFORMATION);
typedef struct _OB_OPERATION_REGISTRATION { POBJECT_TYPE *ObjectType; ULONG Operations; POB_PRE_OPERATION_CALLBACK PreOperation; PVOID PostOperation; } OB_OPERATION_REGISTRATION;
typedef struct _OB_CALLBACK_REGISTRATION { USHORT Version; USHORT OperationRegistrationCount; UNICODE_STRING Altitude; PVOID RegistrationContext; OB_OPERATION_REGISTRATION *OperationRegistration; } OB_CALLBACK_REGISTRATION;
#define OB_FLT_REGISTRATION_VERSION 0x100
NTSTATUS ObRegisterCallbacks(OB_CALLBACK_REGISTRATION*, PVOID*); void ObUnRegisterCallbacks(PVOID);
NTSTATUS ObReferenceObjectByName(PUNICODE_STRING, ULONG, PACCESS_STATE, ACCESS_MASK, POBJECT_TYPE, KPROCESSOR_MODE, PVOID, PVOID*);
/* WDF */
typedef struct _WDF_OBJECT *WDFOBJECT; typedef WDFOBJECT WDFDRIVER, WDFDEVICE, WDFREQUEST, WDFQUEUE, WDFFILEOBJECT; typedef struct _WDFDEVICE_INIT *PWDFDEVICE_INIT;
#define WDF_NO_OBJECT_ATTRIBUTES NULL
#define WDF_NO_EVENT_CALLBACK NULL
#define WDF_NO_HANDLE NULL
typedef struct { int ExecutionLevel; } WDF_OBJECT_ATTRIBUTES; typedef struct { ULONG DriverInitFlags; PVOID EvtDriverUnload; ULONG DriverPoolTag; } WDF_DRIVER_CONFIG;
typedef struct { PVOID EvtIoDeviceControl; } WDF_IO_QUEUE_CONFIG; typedef struct { int x; } WDF_FILEOBJECT_CONFIG;
typedef void EVT_WDF_DRIVER_UNLOAD_T(WDFDRIVER); typedef void (*PFN_X)(void);
#define WdfDriverInitNonPnpDriver 1
#define WdfExecutionLevelPassive 1
#define WdfIoQueueDispatchSequential 1
#define WdfDeviceIoBuffered 1
#define FILE_DEVICE_UNKNOWN 0x22
#define FILE_DEVICE_SECURE_OPEN 0x100
void WDF_DRIVER_CONFIG_INIT(WDF_DRIVER_CONFIG*, void*); void WDF_OBJECT_ATTRIBUTES_INIT(WDF_OBJECT_ATTRIBUTES*);
void WDF_FILEOBJECT_CONFIG_INIT(WDF_FILEOBJECT_CONFIG*, void*, void*, void*); void WDF_IO_QUEUE_CONFIG_INIT_DEFAULT_QUEUE(WDF_IO_QUEUE_CONFIG*, int);
NTSTATUS WdfDriverCreate(PDRIVER_OBJECT, PUNICODE_STRING, WDF_OBJECT_ATTRIBUTES*, WDF_DRIVER_CONFIG*, WDFDRIVER*);
PWDFDEVICE_INIT WdfControlDeviceInitAllocate(WDFDRIVER, const UNICODE_STRING*);
void WdfDeviceInitSetDeviceType(PWDFDEVICE_INIT, ULONG); void WdfDeviceInitSetCharacteristics(PWDFDEVICE_INIT, ULONG, BOOLEAN);
void WdfDeviceInitSetExclusive(PWDFDEVICE_INIT, BOOLEAN); void WdfDeviceInitSetIoType(PWDFDEVICE_INIT, int);
NTSTATUS WdfDeviceInitAssignName(PWDFDEVICE_INIT, const UNICODE_STRING*); void WdfDeviceInitFree(PWDFDEVICE_INIT);
void WdfDeviceInitSetFileObjectConfig(PWDFDEVICE_INIT, WDF_FILEOBJECT_CONFIG*, WDF_OBJECT_ATTRIBUTES*);
NTSTATUS WdfDeviceCreate(PWDFDEVICE_INIT*, WDF_OBJECT_ATTRIBUTES*, WDFDEVICE*);
NTSTATUS WdfDeviceCreateSymbolicLink(WDFDEVICE, const UNICODE_STRING*); void WdfObjectDelete(WDFOBJECT);
NTSTATUS WdfIoQueueCreate(WDFDEVICE, WDF_IO_QUEUE_CONFIG*, WDF_OBJECT_ATTRIBUTES*, WDFQUEUE*); void WdfControlFinishInitializing(WDFDEVICE);
int WdfRequestGetRequestorMode(WDFREQUEST); PIRP WdfRequestWdmGetIrp(WDFREQUEST); void WdfRequestComplete(WDFREQUEST, NTSTATUS);
void WdfRequestCompleteWithInformation(WDFREQUEST, NTSTATUS, ULONG_PTR);
NTSTATUS WdfRequestRetrieveInputBuffer(WDFREQUEST, size_t, PVOID*, size_t*); NTSTATUS WdfRequestRetrieveOutputBuffer(WDFREQUEST, size_t, PVOID*, size_t*);
/* moduli (nomi usati dai sorgenti nuovi) */
#define __cpuid(a, b) ((void)(a), (void)(b))
#define __cpuidex(a, b, c) ((void)(a), (void)(b), (void)(c))
unsigned long long __readmsr(unsigned long); void __writemsr(unsigned long, unsigned long long); unsigned long long __rdtsc(void);
typedef struct _CM_X { int x; } CM_X;

typedef NTSTATUS DRIVER_INITIALIZE(PDRIVER_OBJECT, PUNICODE_STRING);
typedef void EVT_WDF_DRIVER_UNLOAD(WDFDRIVER);
typedef void EVT_WDF_DEVICE_FILE_CREATE(WDFDEVICE, WDFREQUEST, WDFFILEOBJECT);
typedef void EVT_WDF_FILE_CLEANUP(WDFFILEOBJECT);
typedef void EVT_WDF_FILE_CLOSE(WDFFILEOBJECT);
typedef void EVT_WDF_IO_QUEUE_IO_DEVICE_CONTROL(WDFQUEUE, WDFREQUEST, size_t, size_t, ULONG);
#define METHOD_BUFFERED 0
#define FILE_READ_ACCESS 1
#define FILE_WRITE_ACCESS 2
#define CTL_CODE(t, f, m, a) (((t) << 16) | ((a) << 14) | ((f) << 2) | (m))
NTSTATUS AuxKlibGetSystemFirmwareTable(ULONG, ULONG, PVOID, ULONG, ULONG*);
NTSTATUS AuxKlibEnumerateSystemFirmwareTables(ULONG, PVOID, ULONG, ULONG*);
typedef struct _PS_CREATE_NOTIFY_INFO { SIZE_T Size; HANDLE ParentProcessId; HANDLE CreatingThreadId_; const UNICODE_STRING *ImageFileName; NTSTATUS CreationStatus; } PS_CREATE_NOTIFY_INFO, *PPS_CREATE_NOTIFY_INFO;
typedef struct _IMAGE_INFO { ULONG SystemModeImage; PVOID ImageBase; ULONG ImageSelector; SIZE_T ImageSize; } IMAGE_INFO, *PIMAGE_INFO;
typedef void (*PCREATE_PROCESS_NOTIFY_ROUTINE_EX)(PEPROCESS, HANDLE, PPS_CREATE_NOTIFY_INFO);
typedef void (*PLOAD_IMAGE_NOTIFY_ROUTINE_EX)(PUNICODE_STRING, HANDLE, PIMAGE_INFO);
NTSTATUS PsSetCreateProcessNotifyRoutineEx(PCREATE_PROCESS_NOTIFY_ROUTINE_EX, BOOLEAN);
NTSTATUS PsSetLoadImageNotifyRoutineEx(PLOAD_IMAGE_NOTIFY_ROUTINE_EX, ULONG_PTR);
NTSTATUS PsRemoveLoadImageNotifyRoutine(PLOAD_IMAGE_NOTIFY_ROUTINE_EX);
