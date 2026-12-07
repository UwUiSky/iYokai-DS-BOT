/*
 * ac_driver/servizio/smm_analisi.h
 * ================================
 * Analisi pura (nessuna chiamata a Windows) dei numeri della SMM: conteggio delle SMI nel tempo, buchi del
 * TSC visti su tutti i core, registri di protezione. Le soglie sono PROVVISORIE finché non ci sono prove su
 * schede vere (FIRMWARE_SMM.md 6): il rapporto manda i numeri, il server confronta con PC uguali.
 * Funzioni coperte: SPEC D.18, D187.
 */
#ifndef IYAC_SMM_ANALISI_H
#define IYAC_SMM_ANALISI_H

/* ---- SMI al secondo ---- */
#define IYAC_SMI_FINESTRA        60u     /* ultimi 60 intervalli per la regolarità */
#define IYAC_SMI_REGOLARI_MIN    20u     /* intervalli minimi per dire «regolare» */

typedef struct _IYAC_SMI_STATS {
    int haUltimo;
    unsigned long long ultimoTotale;
    unsigned long long ultimoMs;
    unsigned intervalli;                 /* intervalli validi dall'inizio */
    unsigned azzerati;                   /* il contatore è tornato indietro */
    unsigned long long somma;            /* SMI totali viste */
    unsigned long long durataMs;         /* tempo coperto */
    unsigned massimo;                    /* massimo per intervallo */
    unsigned anello[IYAC_SMI_FINESTRA];  /* SMI per intervallo (ultimi) */
    unsigned n;                          /* elementi nell'anello */
    unsigned testa;
} IYAC_SMI_STATS;

typedef struct _IYAC_SMI_RIASSUNTO {
    double mediaAlSecondo;
    double massimoAlSecondo;
    double deviazione;                   /* sugli ultimi intervalli */
    double coefficiente;                 /* deviazione / media, 0 se la media è 0 */
    unsigned intervalli;
    unsigned attivi;                     /* intervalli con almeno una SMI, negli ultimi */
    unsigned azzerati;
    int regolare;                        /* cadenza regolare e continua (soglie provvisorie) */
} IYAC_SMI_RIASSUNTO;

void IyacSmiInizia(IYAC_SMI_STATS *s);
void IyacSmiAggiungi(IYAC_SMI_STATS *s, unsigned long long totale, unsigned long long ms);
void IyacSmiRiassumi(const IYAC_SMI_STATS *s, IYAC_SMI_RIASSUNTO *r);

/* ---- buchi del TSC ---- */
#define IYAC_BUCHI_PER_CORE   8u
#define IYAC_BUCHI_CORE_MAX   64u

typedef struct _IYAC_BUCO { unsigned offsetUs, lengthUs; } IYAC_BUCO;
typedef struct _IYAC_BUCHI_CORE {
    int valido;                          /* il core ha misurato tutta la finestra */
    unsigned n;
    IYAC_BUCO g[IYAC_BUCHI_PER_CORE];
} IYAC_BUCHI_CORE;

typedef struct _IYAC_BUCHI_RIASSUNTO {
    unsigned coreValidi;
    unsigned buchiTotali;                /* su tutti i core */
    unsigned globali;                    /* buchi sullo stesso istante di quasi tutti i core: sono SMI (o l'hypervisor) */
    unsigned soloUnCore;                 /* buchi di un solo core: interruzioni normali */
    unsigned lunghezzaMax;               /* il più lungo dei globali, µs */
    unsigned lunghezzaTot;               /* somma dei globali, µs */
} IYAC_BUCHI_RIASSUNTO;

void IyacBuchiAnalizza(const IYAC_BUCHI_CORE *core, unsigned n, IYAC_BUCHI_RIASSUNTO *r);

/* ---- registri di protezione ---- */
#define IYAC_SMM_P_BIOS_SCRIVIBILE      0x00000001u  /* BIOS_CNTL.BIOSWE acceso */
#define IYAC_SMM_P_BIOS_SENZA_BLE       0x00000002u  /* BIOS_CNTL.BLE spento: la scrittura non passa dalla SMM */
#define IYAC_SMM_P_BIOS_SENZA_SMM_BWP   0x00000004u  /* BIOS_CNTL.SMM_BWP spento */
#define IYAC_SMM_P_SMRAM_APERTA         0x00000008u  /* SMRAMC.D_OPEN */
#define IYAC_SMM_P_SMRAM_NON_BLOCCATA   0x00000010u  /* SMRAMC.D_LCK spento */
#define IYAC_SMM_P_SMRAM_NON_ATTIVA     0x00000020u  /* SMRAMC.G_SMRAME spento */
#define IYAC_SMM_P_FEATURE_NON_BLOCCATA 0x00000040u  /* SMM_FEATURE_CONTROL.Lock spento */
#define IYAC_SMM_P_CODE_CHECK_SPENTO    0x00000080u  /* SMM_Code_Chk_En spento */
#define IYAC_SMM_P_SMRR_NON_ATTIVO      0x00000100u  /* IA32_SMRR_PHYSMASK.Valid spento */
#define IYAC_SMM_P_BOOT_GUARD_SPENTO    0x00000200u  /* il processore lo supporta ma non verifica l'avvio */
#define IYAC_SMM_P_AMD_NON_BLOCCATA     0x00000400u  /* HWCR.SmmLock spento */
#define IYAC_SMM_P_SMI_TIMER_SW         0x00000800u  /* SMI_EN: timer SMI software acceso */
#define IYAC_SMM_P_SMI_PERIODICHE       0x00001000u  /* SMI_EN: SMI periodiche accese */
#define IYAC_SMM_P_SMI_APM              0x00002000u  /* SMI_EN: SMI dalla porta 0xB2 accese (normale sulle schede con programmi del produttore) */
#define IYAC_SMM_P_SMI_USB_LEGACY       0x00004000u  /* SMI_EN: emulazione USB legacy */

typedef struct _IYAC_SMM_REGISTRI {
    int intel, amd;
    int bootGuardLetto, featureLetto, smrrLetto, hwcrLetto, smramcLetto, biosCntlLetto, smiEnLetto;
    unsigned long long bootGuard, featureControl, smrrMask, hwcr;
    unsigned smramc, biosCntl, smiEn;
} IYAC_SMM_REGISTRI;

unsigned IyacSmmProtezioni(const IYAC_SMM_REGISTRI *r);
const char *IyacSmmNomeProtezione(unsigned bit);

#endif
