/*
 * ac_driver/include/iyac_ioctl.h
 * ==============================
 * Contratto tra il driver iYokai AC e il suo servizio: nomi del device, codici IOCTL e strutture.
 * Si include sia nel driver (ntifs.h prima) sia nel servizio (windows.h e winioctl.h prima).
 * Funzioni coperte: SPEC D.18 (driver di iYokai AC), D165.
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
#define IYAC_ABI_VERSION 2u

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
/* Nessun ingresso. Uscita: IYAC_BOOTINFO_OUT (quando si è caricato il driver, D188). */
#define IOCTL_IYAC_GET_BOOTINFO     IYAC_CTL(0x907, FILE_READ_ACCESS)
/* Ingresso: IYAC_EVENT_IN. Uscita: IYAC_EVENT_OUT (una pagina del registro dall'avvio, D188). */
#define IOCTL_IYAC_GET_EVENTS       IYAC_CTL(0x908, FILE_READ_ACCESS)
/* Ingresso: IYAC_PCIEXT_IN. Uscita: IYAC_PCIEXT_OUT (4 KB di spazio di configurazione di UNA funzione, D189). */
#define IOCTL_IYAC_PCI_EXT          IYAC_CTL(0x909, FILE_READ_ACCESS)
/* Ingresso: IYAC_PROBE_IN. Uscita: IYAC_PROBE_OUT (sonde su un dispositivo SENZA driver, solo se richieste, D189-D190). */
#define IOCTL_IYAC_PCI_PROBE        IYAC_CTL(0x90A, FILE_READ_ACCESS)
/* Nessun ingresso. Uscita: IYAC_SMM_OUT (conteggio SMI per core e registri di protezione, sola lettura, D187). */
#define IOCTL_IYAC_GET_SMM          IYAC_CTL(0x90B, FILE_READ_ACCESS)
/* Ingresso: IYAC_SMM_SAMPLE_IN. Uscita: IYAC_SMM_SAMPLE_OUT (buchi nel tempo letti con il TSC su tutti i core, D187). */
#define IOCTL_IYAC_SMM_SAMPLE       IYAC_CTL(0x90C, FILE_READ_ACCESS)
/* Nessun ingresso. Uscita: IYAC_IOMMU_OUT (registri di stato e d'errore delle unità IOMMU, sola lettura, D190 7.4). */
#define IOCTL_IYAC_GET_IOMMU        IYAC_CTL(0x90D, FILE_READ_ACCESS)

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
#define IYAC_EVENT_PER_PAGE    8u
#define IYAC_EVENT_PATH_CHARS  128u
#define IYAC_EVENT_HEAD        1024u   /* i primi eventi dall'avvio: non si sovrascrivono mai */
#define IYAC_EVENT_RING        1024u   /* poi un buffer circolare: il più vecchio lascia posto al nuovo */
#define IYAC_EVENT_MAX         (IYAC_EVENT_HEAD + IYAC_EVENT_RING)

#pragma pack(push, 4)

typedef struct _IYAC_HEADER {
    ULONG Size;     /* sizeof della struttura intera */
    ULONG Version;  /* IYAC_ABI_VERSION */
} IYAC_HEADER;

/* Intero a 64 bit in due parole: le strutture contengono solo ULONG, così niente dipende dall'allineamento. */
typedef struct _IYAC_U64 {
    ULONG Low;
    ULONG High;
} IYAC_U64;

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

/* Bit di IYAC_BOOTINFO_OUT.Flags. */
#define IYAC_BOOT_TIME_VALID 0x01u

/* Quando si è caricato il driver, in unità di 100 ns dall'accensione del kernel (KeQueryInterruptTime). */
typedef struct _IYAC_BOOTINFO_OUT {
    IYAC_HEADER Header;
    ULONG Flags;
    IYAC_U64 LoadTime100ns;   /* al momento di DriverEntry */
    IYAC_U64 NowTime100ns;    /* al momento della risposta */
} IYAC_BOOTINFO_OUT;

/* Tipi di evento del registro dall'avvio. */
#define IYAC_EVENT_PROCESS_CREATE   1u
#define IYAC_EVENT_PROCESS_EXIT     2u
#define IYAC_EVENT_IMAGE_LOAD       3u   /* driver (kernel) e DLL/EXE fuori dalle cartelle di Windows, una volta per percorso */
#define IYAC_EVENT_MODULE_AT_START  4u   /* modulo del kernel già caricato quando il driver è partito */

/* Bit di IYAC_EVENT_RECORD.Flags. */
#define IYAC_EVENT_PATH_TRUNCATED   0x01u
#define IYAC_EVENT_PATH_MISSING     0x02u
#define IYAC_EVENT_KERNEL_IMAGE     0x04u

/* Bit di IYAC_EVENT_OUT.Flags: cosa ha potuto registrare il driver. */
#define IYAC_LOG_ACTIVE             0x01u
#define IYAC_LOG_PROCESS_NOTIFY     0x02u
#define IYAC_LOG_IMAGE_NOTIFY       0x04u
#define IYAC_LOG_MODULES_DONE       0x08u
#define IYAC_LOG_SYSTEM_VOLUME      0x10u   /* volume di sistema risolto da \SystemRoot; senza, ogni immagine di utente su un volume si registra */

/* Ingresso: eventi con numero d'ordine >= FromSeq. Reserved deve essere 0. */
typedef struct _IYAC_EVENT_IN {
    IYAC_HEADER Header;
    ULONG FromSeq;
    ULONG Reserved;
} IYAC_EVENT_IN;

typedef struct _IYAC_EVENT_RECORD {
    ULONG Seq;            /* numero d'ordine dall'accensione del driver, senza buchi se non sovrascritti */
    ULONG Kind;           /* IYAC_EVENT_* */
    ULONG Pid;
    ULONG ParentPid;
    IYAC_U64 Time100ns;   /* KeQueryInterruptTime: 100 ns dall'accensione del kernel */
    ULONG ImageSize;
    ULONG Flags;
    WCHAR Path[IYAC_EVENT_PATH_CHARS];  /* percorso NT, sempre terminato da zero */
} IYAC_EVENT_RECORD;

typedef struct _IYAC_EVENT_OUT {
    IYAC_HEADER Header;
    ULONG Flags;          /* IYAC_LOG_* */
    ULONG NextSeq;        /* numero d'ordine del prossimo evento (= eventi registrati finora) */
    ULONG Dropped;        /* eventi sovrascritti nel buffer circolare */
    ULONG Count;          /* record validi in questa pagina */
    LONG ProcessStatus;   /* NTSTATUS della registrazione dei processi */
    LONG ImageStatus;     /* NTSTATUS della registrazione delle immagini */
    ULONG UserImagesSkipped;  /* immagini già viste o di Windows, contate e non registrate */
    ULONG Reserved;
    IYAC_U64 NowTime100ns;
    IYAC_EVENT_RECORD Records[IYAC_EVENT_PER_PAGE];
} IYAC_EVENT_OUT;

/* ---- Spazio di configurazione esteso di una funzione PCI (D189) ---- */

#define IYAC_PCI_EXT_BYTES   4096u
#define IYAC_PCI_BAR_COUNT   6u
#define IYAC_PROBE_WORDS     4u    /* parole da 32 bit lette in testa a un BAR */
#define IYAC_PROBE_BAR_WORDS 24u   /* IYAC_PCI_BAR_COUNT per IYAC_PROBE_WORDS */

/* Bit di IYAC_PCIEXT_OUT.Flags. */
#define IYAC_PCIEXT_HAS_PCIE_CAP 0x01u  /* il dispositivo ha la capacità PCI Express (letta dal driver nei primi 256 byte) */
#define IYAC_PCIEXT_EXT_FULL     0x02u  /* letti tutti i 4096 byte */
#define IYAC_PCIEXT_EXT_PARTIAL  0x04u  /* letto solo un pezzo dello spazio esteso */

/* Ingresso: la funzione si indica con bus e indirizzo, gli stessi di IYAC_PCI_RECORD. Reserved deve essere 0. */
typedef struct _IYAC_PCIEXT_IN {
    IYAC_HEADER Header;
    ULONG BusNumber;
    ULONG Address;
    ULONG Reserved;
} IYAC_PCIEXT_IN;

typedef struct _IYAC_PCIEXT_OUT {
    IYAC_HEADER Header;
    ULONG Flags;
    ULONG BusNumber;
    ULONG Address;
    ULONG Length;     /* byte validi in Config (0, 256 o più, fino a IYAC_PCI_EXT_BYTES) */
    LONG Status;      /* NTSTATUS della lettura dello spazio esteso (0 se non serviva) */
    UCHAR Config[IYAC_PCI_EXT_BYTES];
} IYAC_PCIEXT_OUT;

/* Richieste di IYAC_PROBE_IN.Flags: nessun altro bit è ammesso. */
#define IYAC_PROBE_ALLOW_BAR   0x01u   /* leggere 16 byte in testa a ogni BAR di memoria già attivo */
#define IYAC_PROBE_ALLOW_WRITE 0x02u   /* scrittura di prova con ripristino sul Latency Timer (solo PCI Express) */

/* Bit di IYAC_PROBE_OUT.Flags. */
#define IYAC_PROBE_HAS_DRIVER      0x0001u  /* rifiutato: il dispositivo ha un driver */
#define IYAC_PROBE_NOT_D0          0x0002u  /* rifiutato: il dispositivo non è in D0 */
#define IYAC_PROBE_NOT_ENDPOINT    0x0004u  /* rifiutato: non è un'endpoint (header di tipo 0) */
#define IYAC_PROBE_BAR_DONE        0x0008u
#define IYAC_PROBE_WRITE_DONE      0x0010u
#define IYAC_PROBE_WRITE_ACCEPTED  0x0020u  /* il Latency Timer ha tenuto il valore scritto: in PCI Express deve restare 0 */
#define IYAC_PROBE_RESTORED        0x0040u  /* dopo il ripristino il valore di prima è tornato */
#define IYAC_PROBE_NOT_PCIE        0x0080u  /* niente scrittura: senza capacità PCI Express il campo è scrivibile per norma */
#define IYAC_PROBE_NOT_FOUND       0x0100u
#define IYAC_PROBE_BAR_OUT_OF_RESOURCES 0x0200u  /* un BAR fuori dalle risorse date da Windows a QUESTO dispositivo
                                                  (o dentro quelle di un altro): non letto. Per lo staff: «bar_fuori_risorse» */

typedef struct _IYAC_PROBE_IN {
    IYAC_HEADER Header;
    ULONG BusNumber;
    ULONG Address;
    ULONG Flags;      /* IYAC_PROBE_ALLOW_* */
    ULONG Reserved;
} IYAC_PROBE_IN;

typedef struct _IYAC_PROBE_OUT {
    IYAC_HEADER Header;
    ULONG Flags;                 /* IYAC_PROBE_* */
    ULONG BusNumber;
    ULONG Address;
    ULONG BarValid;              /* un bit per BAR (0-5) letto davvero */
    ULONG LatencyBefore;         /* valore del Latency Timer prima, dopo la scrittura e dopo il ripristino */
    ULONG LatencyAfterWrite;
    ULONG LatencyAfterRestore;
    ULONG BarWords[IYAC_PROBE_BAR_WORDS];
} IYAC_PROBE_OUT;

/* ---- SMM e firmware (D187): solo letture, mai scritture di firmware ---- */

#define IYAC_SMM_CORES_MAX  64u    /* core del gruppo 0 */
#define IYAC_SMM_GAPS_MAX   8u     /* buchi registrati per core in una misura */

/* Bit di IYAC_SMM_OUT.Flags. */
#define IYAC_SMM_INTEL            0x0001u  /* CPUID: GenuineIntel */
#define IYAC_SMM_AMD              0x0002u  /* CPUID: AuthenticAMD */
#define IYAC_SMM_HYPERVISOR       0x0004u  /* CPUID.1:ECX[31]: gira sotto un hypervisor (anche Hyper-V di VBS) */
#define IYAC_SMM_SMI_COUNT_VALID  0x0008u  /* il conteggio SMI è stato letto su tutti i core */
#define IYAC_SMM_SMI_BY_PERFCTR   0x0010u  /* AMD: contato con il contatore di prestazioni, da quando il driver l'ha acceso */
#define IYAC_SMM_PERFCTR_BUSY     0x0020u  /* AMD: contatore già usato da altri, non toccato */
#define IYAC_SMM_PCI_VALID        0x0040u  /* host bridge e LPC letti (Intel) */
#define IYAC_SMM_SMI_EN_VALID     0x0080u  /* SMI_EN letto dallo spazio ACPI */
#define IYAC_SMM_PMT_VALID        0x0200u  /* timer ACPI (base dalla FADT) letto insieme al TSC: seconda sorgente di tempo */
#define IYAC_SMM_APERF_VALID      0x0400u  /* APERF/MPERF letti sul core 0 nella stessa finestra (CPUID.6:ECX[0]) */
#define IYAC_SMM_KBC_VALID        0x0800u  /* stato della porta 0x64 letto (la 0x60 non si legge: toglierebbe un tasto dal buffer) */
#define IYAC_SMM_ACPI_BASE_FADT   0x0100u  /* la base ACPI del chipset coincide con PM1a_EVT_BLK della FADT: solo allora si leggono le porte */

/* Bit di IYAC_SMM_OUT.MsrValid: un bit per MSR letto davvero. */
#define IYAC_SMM_MSR_BOOTGUARD    0x0001u  /* 0x13A */
#define IYAC_SMM_MSR_FEATURECTRL  0x0002u  /* 0x4E0 SMM_FEATURE_CONTROL */
#define IYAC_SMM_MSR_SMRR_BASE    0x0004u  /* 0x1F2 */
#define IYAC_SMM_MSR_SMRR_MASK    0x0008u  /* 0x1F3 */
#define IYAC_SMM_MSR_HWCR         0x0010u  /* C001_0015 (SmmLock è il bit 0) */
#define IYAC_SMM_MSR_SMM_ADDR     0x0020u  /* C001_0112 */
#define IYAC_SMM_MSR_SMM_MASK     0x0040u  /* C001_0113 */

typedef struct _IYAC_SMM_OUT {
    IYAC_HEADER Header;
    ULONG Flags;                   /* IYAC_SMM_* */
    ULONG CoreCount;               /* core letti (al massimo IYAC_SMM_CORES_MAX) */
    ULONG MsrValid;                /* IYAC_SMM_MSR_* */
    ULONG CpuFamily;
    ULONG CpuModel;
    IYAC_U64 SmiCount[IYAC_SMM_CORES_MAX];
    IYAC_U64 BootGuard;
    IYAC_U64 SmmFeatureControl;
    IYAC_U64 SmrrBase;
    IYAC_U64 SmrrMask;
    IYAC_U64 Hwcr;
    IYAC_U64 SmmAddr;
    IYAC_U64 SmmMask;
    ULONG HostSmramc;              /* host bridge 0:0.0, byte 0x88 (D_LCK è il bit 4) */
    ULONG HostTsegmb;              /* host bridge, dword 0xB8 */
    ULONG BiosCntlLpc;             /* 0:1F.0 byte 0xDC, 0xFFFFFFFF se non valido */
    ULONG BiosCntlSpi;             /* 0:1F.5 byte 0xDC, 0xFFFFFFFF se non valido */
    ULONG PmBase;                  /* base I/O dell'ACPI (LPC 0x40), 0 se non letta */
    ULONG SmiEn;                   /* PMBASE+0x30 */
    ULONG SmiSts;                  /* PMBASE+0x34 */
    ULONG PmtBlock;                /* PM_TMR_BLK dalla FADT (porta I/O), 0 se non c'è */
    ULONG PmtTicks;                /* tick del timer ACPI (3,579545 MHz) nella finestra */
    ULONG KbcStatus;               /* byte letto dalla porta 0x64 (0xFF = nessun controller) */
    ULONG WindowUs;                /* durata attesa della finestra in microsecondi */
    IYAC_U64 WindowTsc;            /* tick del TSC nella stessa finestra */
    IYAC_U64 Aperf;                /* differenza APERF nella finestra */
    IYAC_U64 Mperf;                /* differenza MPERF nella finestra */
} IYAC_SMM_OUT;

/* Ingresso della misura: durata e soglia in microsecondi (0 = valori di serie). Reserved deve essere 0. */
#define IYAC_SMM_SAMPLE_US_MIN   500u
#define IYAC_SMM_SAMPLE_US_MAX   5000u
#define IYAC_SMM_SAMPLE_US_DEF   2000u
#define IYAC_SMM_GAP_US_MIN      4u
#define IYAC_SMM_GAP_US_DEF      8u

/* Bit di IYAC_SMM_SAMPLE_OUT.Flags e di IYAC_SMM_CORE_GAPS.Flags. */
#define IYAC_SMM_SAMPLE_OK        0x0001u
#define IYAC_SMM_SAMPLE_PARTIAL   0x0002u  /* qualche core non ha finito in tempo */
#define IYAC_SMM_CORE_MISSED      0x0001u  /* il core è arrivato dopo l'inizio della finestra: misura inutilizzabile */
#define IYAC_SMM_CORE_DONE        0x0002u

typedef struct _IYAC_SMM_SAMPLE_IN {
    IYAC_HEADER Header;
    ULONG DurationUs;
    ULONG ThresholdUs;
    ULONG Reserved;
} IYAC_SMM_SAMPLE_IN;

typedef struct _IYAC_SMM_GAP {
    ULONG OffsetUs;                /* dall'inizio della finestra, uguale su tutti i core */
    ULONG LengthUs;
} IYAC_SMM_GAP;

typedef struct _IYAC_SMM_CORE_GAPS {
    ULONG Flags;                   /* IYAC_SMM_CORE_* */
    ULONG Count;                   /* buchi registrati (al massimo IYAC_SMM_GAPS_MAX) */
    ULONG Lost;                    /* buchi in più, non registrati */
    IYAC_SMM_GAP Gaps[IYAC_SMM_GAPS_MAX];
} IYAC_SMM_CORE_GAPS;

typedef struct _IYAC_SMM_SAMPLE_OUT {
    IYAC_HEADER Header;
    ULONG Flags;
    ULONG CoreCount;
    ULONG DurationUs;
    ULONG ThresholdUs;
    ULONG TscKHz;                  /* tick del TSC per millisecondo, misurati con il contatore di sistema */
    IYAC_SMM_CORE_GAPS Cores[IYAC_SMM_CORES_MAX];
} IYAC_SMM_SAMPLE_OUT;

/* ---- IOMMU (D190 7.4, AC6): registri letti in sola lettura dalle unità dichiarate in DMAR (Intel) o IVRS (AMD) ---- */
#define IYAC_IOMMU_UNITS_MAX   8u
#define IYAC_IOMMU_FAULTS_MAX  16u

/* IYAC_IOMMU_OUT.Flags */
#define IYAC_IOMMU_DMAR          0x0001u   /* tabella DMAR letta */
#define IYAC_IOMMU_IVRS          0x0002u   /* tabella IVRS letta */
#define IYAC_IOMMU_HYPERVISOR    0x0004u   /* c'è un hypervisor: l'IOMMU è suo, i registri non si leggono */
#define IYAC_IOMMU_TRONCATO      0x0008u   /* più unità di IYAC_IOMMU_UNITS_MAX */

/* IYAC_IOMMU_UNIT.Flags */
#define IYAC_IOMMU_U_INTEL       0x0001u
#define IYAC_IOMMU_U_AMD         0x0002u
#define IYAC_IOMMU_U_LETTO       0x0004u   /* registri letti */
#define IYAC_IOMMU_U_TUTTI_UNO   0x0008u   /* letture a 0xFFFFFFFF: unità non raggiungibile */
#define IYAC_IOMMU_U_TRADUZIONE  0x0010u   /* Intel: GSTS.TES, rimappaggio acceso */
#define IYAC_IOMMU_U_BASE_RIFIUTATA 0x0020u /* indirizzo sotto 1 MB, non allineato o nella RAM: non si mappa */

/* Un registro d'errore (Intel: Fault Recording Register, solo la metà alta, mai l'indirizzo). */
typedef struct _IYAC_IOMMU_FAULT {
    ULONG Index;          /* posizione del registro */
    ULONG SourceId;       /* bus << 8 | dispositivo << 3 | funzione */
    ULONG Reason;         /* codice FR */
    ULONG Flags;          /* bit 0 = F (errore presente), bit 1 = T (tipo: lettura) */
} IYAC_IOMMU_FAULT;

typedef struct _IYAC_IOMMU_UNIT {
    ULONG Flags;
    ULONG Segment;
    ULONG Status;         /* Intel: FSTS; AMD: registro di stato 0x2020 */
    ULONG Control;        /* Intel: FECTL; AMD: 0 */
    ULONG Global;         /* Intel: GSTS; AMD: 0 */
    IYAC_U64 Cap;         /* Intel: CAP; AMD: 0 */
    ULONG EventHead;      /* AMD: testa del registro eventi (0x2000) */
    ULONG EventTail;      /* AMD: coda del registro eventi (0x2008) */
    ULONG FaultRecords;   /* Intel: quanti registri d'errore ha l'unità */
    ULONG FaultCount;     /* quanti ne sono stati letti (al massimo IYAC_IOMMU_FAULTS_MAX) */
    IYAC_IOMMU_FAULT Faults[IYAC_IOMMU_FAULTS_MAX];
} IYAC_IOMMU_UNIT;

typedef struct _IYAC_IOMMU_OUT {
    IYAC_HEADER Header;
    ULONG Flags;
    ULONG UnitCount;
    IYAC_IOMMU_UNIT Units[IYAC_IOMMU_UNITS_MAX];
} IYAC_IOMMU_OUT;

#pragma pack(pop)

/* Controlli delle dimensioni: se cambiano, cambia IYAC_ABI_VERSION. */
#define IYAC_STATIC_ASSERT(expr, name) typedef char iyac_assert_##name[(expr) ? 1 : -1]
IYAC_STATIC_ASSERT(sizeof(IYAC_HEADER) == 8, header);
IYAC_STATIC_ASSERT(sizeof(IYAC_PAGE_IN) == 16, page_in);
IYAC_STATIC_ASSERT(sizeof(IYAC_PCI_RECORD) == 20 + 2 * 128 + 2 * 40 + 256, pci_record);
IYAC_STATIC_ASSERT(sizeof(IYAC_ACPI_RECORD) == 44, acpi_record);
IYAC_STATIC_ASSERT(sizeof(IYAC_MODULE_RECORD) == 264, module_record);
IYAC_STATIC_ASSERT(sizeof(IYAC_VERSION_OUT) == 8 + 4 * 4, version_out);
IYAC_STATIC_ASSERT(sizeof(IYAC_SYSTEM_STATE_OUT) == 8 + 7 * 4 + 3 * 4, system_state_out);
IYAC_STATIC_ASSERT(sizeof(IYAC_PCI_OUT) == 8 + 4 * 4 + IYAC_PCI_PER_PAGE * sizeof(IYAC_PCI_RECORD), pci_out);
IYAC_STATIC_ASSERT(sizeof(IYAC_FIRMWARE_OUT) == 8 + 4 + 4 + 32 + 4 * 4 + IYAC_ACPI_MAX * sizeof(IYAC_ACPI_RECORD), firmware_out);
IYAC_STATIC_ASSERT(sizeof(IYAC_MODULE_OUT) == 8 + 4 * 4 + IYAC_MODULE_PER_PAGE * sizeof(IYAC_MODULE_RECORD), module_out);
IYAC_STATIC_ASSERT(sizeof(IYAC_INTEGRITY_OUT) == 8 + 6 * 4, integrity_out);
IYAC_STATIC_ASSERT(sizeof(IYAC_EVENT_IN) == 16, event_in);
IYAC_STATIC_ASSERT(sizeof(IYAC_EVENT_RECORD) == 4 * 4 + 8 + 4 + 4 + 2 * IYAC_EVENT_PATH_CHARS, event_record);
IYAC_STATIC_ASSERT(sizeof(IYAC_EVENT_OUT) == 8 + 8 * 4 + 8 + IYAC_EVENT_PER_PAGE * sizeof(IYAC_EVENT_RECORD), event_out);
IYAC_STATIC_ASSERT(sizeof(IYAC_PCIEXT_IN) == 8 + 3 * 4, pciext_in);
IYAC_STATIC_ASSERT(sizeof(IYAC_PCIEXT_OUT) == 8 + 5 * 4 + IYAC_PCI_EXT_BYTES, pciext_out);
IYAC_STATIC_ASSERT(sizeof(IYAC_PROBE_IN) == 8 + 4 * 4, probe_in);
IYAC_STATIC_ASSERT(sizeof(IYAC_PROBE_OUT) == 8 + 7 * 4 + 4 * IYAC_PROBE_BAR_WORDS, probe_out);
IYAC_STATIC_ASSERT(sizeof(IYAC_SMM_OUT) == 8 + 5 * 4 + 8 * IYAC_SMM_CORES_MAX + 7 * 8 + 7 * 4 + 4 * 4 + 3 * 8, smm_out);
IYAC_STATIC_ASSERT(sizeof(IYAC_SMM_SAMPLE_IN) == 8 + 3 * 4, smm_sample_in);
IYAC_STATIC_ASSERT(sizeof(IYAC_SMM_GAP) == 8, smm_gap);
IYAC_STATIC_ASSERT(sizeof(IYAC_SMM_CORE_GAPS) == 12 + 8 * IYAC_SMM_GAPS_MAX, smm_core_gaps);
IYAC_STATIC_ASSERT(sizeof(IYAC_SMM_SAMPLE_OUT) == 8 + 5 * 4 + IYAC_SMM_CORES_MAX * sizeof(IYAC_SMM_CORE_GAPS), smm_sample_out);
IYAC_STATIC_ASSERT(sizeof(IYAC_U64) == 8, u64);
IYAC_STATIC_ASSERT(sizeof(IYAC_IOMMU_FAULT) == 16, iommu_fault);
IYAC_STATIC_ASSERT(sizeof(IYAC_IOMMU_UNIT) == 5 * 4 + 8 + 4 * 4 + IYAC_IOMMU_FAULTS_MAX * 16, iommu_unit);
IYAC_STATIC_ASSERT(sizeof(IYAC_IOMMU_OUT) == 8 + 2 * 4 + IYAC_IOMMU_UNITS_MAX * sizeof(IYAC_IOMMU_UNIT), iommu_out);
IYAC_STATIC_ASSERT(sizeof(IYAC_BOOTINFO_OUT) == 8 + 4 + 8 + 8, bootinfo);

#endif /* IYAC_IOCTL_H */
