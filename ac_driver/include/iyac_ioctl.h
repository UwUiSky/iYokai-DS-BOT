/*
 * ac_driver/include/iyac_ioctl.h
 * ==============================
 * Contratto tra il driver iYokai AC e il suo servizio: nomi del device, codici IOCTL e strutture.
 * Si include sia nel driver (ntddk.h prima) sia nel servizio (windows.h e winioctl.h prima).
 * Funzioni coperte: SPEC D.16 (driver di iYokai AC), D165.
 *
 * Regole del contratto (vincolanti, vedi docs/PROGETTO.md e docs/MINACCE.md):
 * - tutti gli IOCTL sono METHOD_BUFFERED: nessun puntatore passa dallo spazio utente;
 * - ogni struttura ha dimensione fissa e un'intestazione con Size e Version controllate dal driver;
 * - nessun IOCTL legge o scrive memoria scelta dal chiamante, nessuno mappa memoria, nessuno carica codice;
 * - le strutture contengono solo ULONG, LONG, UCHAR, CHAR e WCHAR: niente puntatori, niente indirizzi del kernel.
 */
#ifndef IYAC_IOCTL_H
#define IYAC_IOCTL_H

/* Versione del contratto: cambia a ogni modifica delle strutture. Il driver rifiuta le altre. */
#define IYAC_ABI_VERSION 1u

/* Versione del driver (anche nel file INF). */
#define IYAC_DRIVER_MAJOR 0u
#define IYAC_DRIVER_MINOR 1u
#define IYAC_DRIVER_PATCH 0u

/* Nomi del device. L'accesso è solo per SYSTEM (SDDL nel driver). */
#define IYAC_NT_DEVICE_NAME  L"\\Device\\iYokaiAc"
#define IYAC_DOS_DEVICE_NAME L"\\DosDevices\\Global\\iYokaiAc"
#define IYAC_USER_DEVICE_PATH L"\\\\.\\iYokaiAc"

/* Tipo di device nella fascia riservata ai produttori (0x8000-0xFFFF). */
#define IYAC_DEVICE_TYPE 0x8A1Cu

#define IYAC_CTL(fn, access) CTL_CODE(IYAC_DEVICE_TYPE, (fn), METHOD_BUFFERED, (access))

/* Nessun ingresso. Uscita: IYAC_VERSION_OUT. */
#define IOCTL_IYAC_GET_VERSION      IYAC_CTL(0x900, FILE_READ_ACCESS)
/* Nessun ingresso. Uscita: IYAC_SYSTEM_STATE_OUT. */
#define IOCTL_IYAC_GET_SYSTEM_STATE IYAC_CTL(0x901, FILE_READ_ACCESS)
/* Ingresso: IYAC_PAGE_IN. Uscita: IYAC_PCI_OUT (una pagina). */
#define IOCTL_IYAC_ENUM_PCI         IYAC_CTL(0x902, FILE_READ_ACCESS)
/* Nessun ingresso. Uscita: IYAC_FIRMWARE_OUT. */
#define IOCTL_IYAC_GET_FIRMWARE     IYAC_CTL(0x903, FILE_READ_ACCESS)
/* Ingresso: IYAC_PAGE_IN. Uscita: IYAC_MODULE_OUT (una pagina). */
#define IOCTL_IYAC_ENUM_MODULES     IYAC_CTL(0x904, FILE_READ_ACCESS)
/* Nessun ingresso, nessuna uscita. Protegge il processo che ha aperto il device. */
#define IOCTL_IYAC_PROTECT_SELF     IYAC_CTL(0x905, FILE_WRITE_ACCESS)
/* Nessun ingresso. Uscita: IYAC_INTEGRITY_OUT. */
#define IOCTL_IYAC_GET_INTEGRITY    IYAC_CTL(0x906, FILE_READ_ACCESS)

/* Tetti fissi. */
#define IYAC_PCI_PER_PAGE      8u
#define IYAC_PCI_MAX           1024u
#define IYAC_PCI_CONFIG_BYTES  256u
#define IYAC_HWID_CHARS        128u
#define IYAC_GUID_CHARS        40u
#define IYAC_ACPI_MAX          64u
#define IYAC_MODULE_PER_PAGE   16u
#define IYAC_MODULE_MAX        2048u
#define IYAC_MODULE_PATH_CHARS 256u
#define IYAC_MAX_START_INDEX   4096u

#pragma pack(push, 4)

typedef struct _IYAC_HEADER {
    ULONG Size;     /* sizeof della struttura intera */
    ULONG Version;  /* IYAC_ABI_VERSION */
} IYAC_HEADER;

/* Ingresso delle richieste a pagine. Reserved deve essere 0. */
typedef struct _IYAC_PAGE_IN {
    IYAC_HEADER Header;
    ULONG StartIndex;
    ULONG Reserved;
} IYAC_PAGE_IN;

typedef struct _IYAC_VERSION_OUT {
    IYAC_HEADER Header;
    ULONG Major;
    ULONG Minor;
    ULONG Patch;
    ULONG AbiVersion;
} IYAC_VERSION_OUT;

/* Bit di IYAC_SYSTEM_STATE_OUT.Valid: dice quali campi sono stati letti davvero. */
#define IYAC_STATE_CI_VALID         0x01u
#define IYAC_STATE_DMAGUARD_VALID   0x02u
#define IYAC_STATE_SECUREBOOT_VALID 0x04u
#define IYAC_STATE_SETUPMODE_VALID  0x08u

typedef struct _IYAC_SYSTEM_STATE_OUT {
    IYAC_HEADER Header;
    ULONG Valid;
    ULONG CodeIntegrityOptions;   /* opzioni CODEINTEGRITY_OPTION_* così come le dà Windows */
    ULONG DmaGuardPolicyEnabled;  /* Kernel DMA Protection: 1 accesa, 0 spenta */
    ULONG SecureBoot;             /* variabile UEFI SecureBoot: 1 accesa */
    ULONG SetupMode;              /* variabile UEFI SetupMode: 1 = chiavi non bloccate */
    ULONG KernelDebuggerEnabled;  /* KD_DEBUGGER_ENABLED */
    ULONG KernelDebuggerNotPresent; /* KdRefreshDebuggerNotPresent */
    LONG CiStatus;                /* NTSTATUS delle letture, per la diagnosi */
    LONG DmaGuardStatus;
    LONG SecureBootStatus;
} IYAC_SYSTEM_STATE_OUT;

/* Bit di IYAC_PCI_RECORD.Flags. */
#define IYAC_PCI_BUS_VALID       0x0001u
#define IYAC_PCI_ADDRESS_VALID   0x0002u
#define IYAC_PCI_HWID_VALID      0x0004u
#define IYAC_PCI_HWID_TRUNCATED  0x0008u
#define IYAC_PCI_CLASSGUID_VALID 0x0010u
#define IYAC_PCI_HAS_DRIVER      0x0020u
#define IYAC_PCI_PROBLEM_VALID   0x0040u
#define IYAC_PCI_CONFIG_VALID    0x0080u

typedef struct _IYAC_PCI_RECORD {
    ULONG Flags;
    ULONG BusNumber;
    ULONG Address;        /* (dispositivo << 16) | funzione */
    ULONG ProblemCode;    /* CM_PROB_* , 0 = nessun problema */
    ULONG ConfigLength;   /* byte validi in Config */
    WCHAR HardwareId[IYAC_HWID_CHARS];  /* primo ID hardware, sempre terminato da zero */
    WCHAR ClassGuid[IYAC_GUID_CHARS];   /* sempre terminato da zero */
    UCHAR Config[IYAC_PCI_CONFIG_BYTES]; /* spazio di configurazione PCI, letto dal bus driver */
} IYAC_PCI_RECORD;

typedef struct _IYAC_PCI_OUT {
    IYAC_HEADER Header;
    ULONG Total;       /* dispositivi PCI trovati (al massimo IYAC_PCI_MAX) */
    ULONG StartIndex;
    ULONG Count;       /* record validi in questa pagina */
    ULONG Truncated;   /* 1 se i dispositivi erano più di IYAC_PCI_MAX */
    IYAC_PCI_RECORD Records[IYAC_PCI_PER_PAGE];
} IYAC_PCI_OUT;

/* Bit di IYAC_ACPI_RECORD.Flags. */
#define IYAC_ACPI_HASHED      0x01u
#define IYAC_ACPI_TOO_BIG     0x02u
#define IYAC_ACPI_READ_FAILED 0x04u
#define IYAC_ACPI_DUPLICATE   0x08u  /* stessa firma già vista: Windows dà solo la prima */

typedef struct _IYAC_ACPI_RECORD {
    ULONG Signature;   /* firma ACPI in ordine di byte del firmware (es. "DSDT") */
    ULONG Length;
    ULONG Flags;
    UCHAR Sha256[32];
} IYAC_ACPI_RECORD;

/* Bit di IYAC_FIRMWARE_OUT.Flags. */
#define IYAC_FW_SMBIOS_VALID    0x01u
#define IYAC_FW_ACPI_LIST_VALID 0x02u
#define IYAC_FW_DMAR_PRESENT    0x04u
#define IYAC_FW_IVRS_PRESENT    0x08u
#define IYAC_FW_ACPI_TRUNCATED  0x10u

typedef struct _IYAC_FIRMWARE_OUT {
    IYAC_HEADER Header;
    ULONG Flags;
    ULONG SmbiosLength;
    UCHAR SmbiosSha256[32];
    ULONG AcpiTotal;     /* tabelle ACPI elencate da Windows */
    ULONG AcpiCount;     /* record validi in Tables */
    ULONG DmarFlags;     /* byte Flags della tabella DMAR (Intel VT-d), se presente */
    ULONG IvrsInfo;      /* campo IVinfo della tabella IVRS (AMD-Vi), se presente */
    IYAC_ACPI_RECORD Tables[IYAC_ACPI_MAX];
} IYAC_FIRMWARE_OUT;

typedef struct _IYAC_MODULE_RECORD {
    ULONG ImageSize;
    ULONG FileNameOffset;                 /* sempre < IYAC_MODULE_PATH_CHARS */
    CHAR FullPath[IYAC_MODULE_PATH_CHARS]; /* sempre terminato da zero */
} IYAC_MODULE_RECORD;

typedef struct _IYAC_MODULE_OUT {
    IYAC_HEADER Header;
    ULONG Total;
    ULONG StartIndex;
    ULONG Count;
    ULONG Truncated;
    IYAC_MODULE_RECORD Records[IYAC_MODULE_PER_PAGE];
} IYAC_MODULE_OUT;

/* Bit di IYAC_INTEGRITY_OUT.Flags. */
#define IYAC_INT_OB_REGISTERED     0x01u
#define IYAC_INT_PROTECTION_ACTIVE 0x02u

typedef struct _IYAC_INTEGRITY_OUT {
    IYAC_HEADER Header;
    ULONG Flags;
    LONG ObStatus;               /* NTSTATUS di ObRegisterCallbacks */
    ULONG ProtectedPid;
    ULONG StrippedProcessOpens;  /* aperture del processo del servizio a cui sono stati tolti diritti */
    ULONG StrippedThreadOpens;
    ULONG LastDeniedPid;         /* ultimo processo che ci ha provato */
} IYAC_INTEGRITY_OUT;

#pragma pack(pop)

/* Controlli delle dimensioni: se cambiano, cambia IYAC_ABI_VERSION. */
#define IYAC_STATIC_ASSERT(expr, name) typedef char iyac_assert_##name[(expr) ? 1 : -1]
IYAC_STATIC_ASSERT(sizeof(IYAC_HEADER) == 8, header);
IYAC_STATIC_ASSERT(sizeof(IYAC_PAGE_IN) == 16, page_in);
IYAC_STATIC_ASSERT(sizeof(IYAC_PCI_RECORD) == 20 + 2 * 128 + 2 * 40 + 256, pci_record);
IYAC_STATIC_ASSERT(sizeof(IYAC_ACPI_RECORD) == 44, acpi_record);
IYAC_STATIC_ASSERT(sizeof(IYAC_MODULE_RECORD) == 264, module_record);

#endif /* IYAC_IOCTL_H */
