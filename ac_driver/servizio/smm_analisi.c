/*
 * ac_driver/servizio/smm_analisi.c
 * ================================
 * Statistiche delle SMI nel tempo, correlazione dei buchi del TSC tra i core e lettura dei registri di
 * protezione del firmware. Funzioni pure, provate con un compilatore normale.
 * Funzioni coperte: SPEC D.18, D187 (FIRMWARE_SMM.md 2.1, 2.2, 2.3, 7.1).
 */
#include <string.h>
#include "smm_analisi.h"

/* Radice quadrata con il metodo di Newton (senza dipendere dalla libreria matematica). */
static double Radice(double x)
{
    double y = x;
    int i;
    if (x <= 0.0) return 0.0;
    if (y < 1.0) y = 1.0;
    for (i = 0; i < 60; i++) {
        y = 0.5 * (y + x / y);
    }
    return y;
}

void IyacSmiInizia(IYAC_SMI_STATS *s)
{
    memset(s, 0, sizeof(*s));
}

void IyacSmiAggiungi(IYAC_SMI_STATS *s, unsigned long long totale, unsigned long long ms)
{
    unsigned long long delta;
    unsigned d;

    if (!s->haUltimo) {
        s->haUltimo = 1;
        s->ultimoTotale = totale;
        s->ultimoMs = ms;
        return;
    }
    if (ms <= s->ultimoMs) {
        return;                                  /* l'orologio non è andato avanti: campione ignorato */
    }
    if (totale < s->ultimoTotale) {
        s->azzerati++;                           /* contatore ripartito (riavvio del contatore o altro) */
        s->ultimoTotale = totale;
        s->ultimoMs = ms;
        return;
    }
    delta = totale - s->ultimoTotale;
    d = (delta > 0xFFFFFFFFull) ? 0xFFFFFFFFu : (unsigned)delta;
    s->intervalli++;
    s->somma += delta;
    s->durataMs += ms - s->ultimoMs;
    if (d > s->massimo) {
        s->massimo = d;
    }
    s->anello[s->testa] = d;
    s->testa = (s->testa + 1) % IYAC_SMI_FINESTRA;
    if (s->n < IYAC_SMI_FINESTRA) {
        s->n++;
    }
    s->ultimoTotale = totale;
    s->ultimoMs = ms;
}

void IyacSmiRiassumi(const IYAC_SMI_STATS *s, IYAC_SMI_RIASSUNTO *r)
{
    double media = 0.0, somma2 = 0.0;
    unsigned i;

    memset(r, 0, sizeof(*r));
    r->intervalli = s->intervalli;
    r->azzerati = s->azzerati;
    if (s->durataMs > 0) {
        r->mediaAlSecondo = (double)s->somma * 1000.0 / (double)s->durataMs;
    }
    if (s->intervalli > 0 && s->durataMs > 0) {
        /* Gli intervalli durano circa uguale: il massimo per intervallo diviso la durata media dell'intervallo. */
        r->massimoAlSecondo = (double)s->massimo * 1000.0 / ((double)s->durataMs / (double)s->intervalli);
    }
    if (s->n == 0) {
        return;
    }
    for (i = 0; i < s->n; i++) {
        media += (double)s->anello[i];
        if (s->anello[i] > 0) {
            r->attivi++;
        }
    }
    media /= (double)s->n;
    for (i = 0; i < s->n; i++) {
        double x = (double)s->anello[i] - media;
        somma2 += x * x;
    }
    r->deviazione = Radice(somma2 / (double)s->n);
    r->coefficiente = (media > 0.0) ? r->deviazione / media : 0.0;

    /* Soglie provvisorie: quasi ogni intervallo ha SMI, in numero simile. Le SMI normali sono poche e irregolari. */
    r->regolare = (s->n >= IYAC_SMI_REGOLARI_MIN && r->attivi * 10u >= s->n * 8u && media >= 1.0 && r->coefficiente <= 0.35);
}

static int Si_sovrappongono(const IYAC_BUCO *a, const IYAC_BUCO *b)
{
    const unsigned tolleranza = 2;               /* µs: i core non leggono nello stesso nanosecondo */
    unsigned long long a0 = a->offsetUs, a1 = (unsigned long long)a->offsetUs + a->lengthUs + tolleranza;
    unsigned long long b0 = b->offsetUs, b1 = (unsigned long long)b->offsetUs + b->lengthUs + tolleranza;
    return a0 < b1 && b0 < a1;
}

void IyacBuchiAnalizza(const IYAC_BUCHI_CORE *core, unsigned n, IYAC_BUCHI_RIASSUNTO *r)
{
    unsigned i, j, k, ancora = n, necessari;

    memset(r, 0, sizeof(*r));
    if (n > IYAC_BUCHI_CORE_MAX) n = IYAC_BUCHI_CORE_MAX;
    for (i = 0; i < n; i++) {
        if (core[i].valido) {
            r->coreValidi++;
            r->buchiTotali += core[i].n;
            if (ancora == n) ancora = i;         /* il primo core valido è il punto di riferimento */
        }
    }
    if (r->coreValidi < 2) {
        return;                                  /* con un solo core non si distingue una SMI da una interruzione */
    }
    necessari = (r->coreValidi * 9u + 9u) / 10u; /* almeno il 90% dei core validi (arrotondato in su) */
    for (k = 0; k < core[ancora].n && k < IYAC_BUCHI_PER_CORE; k++) {
        unsigned vedono = 0;
        for (j = 0; j < n; j++) {
            unsigned h;
            if (!core[j].valido) continue;
            for (h = 0; h < core[j].n && h < IYAC_BUCHI_PER_CORE; h++) {
                if (Si_sovrappongono(&core[ancora].g[k], &core[j].g[h])) { vedono++; break; }
            }
        }
        if (vedono >= necessari) {
            r->globali++;
            r->lunghezzaTot += core[ancora].g[k].lengthUs;
            if (core[ancora].g[k].lengthUs > r->lunghezzaMax) r->lunghezzaMax = core[ancora].g[k].lengthUs;
        }
    }
    r->soloUnCore = (r->buchiTotali > r->globali * r->coreValidi) ? r->buchiTotali - r->globali * r->coreValidi : 0;
}

unsigned IyacSmmProtezioni(const IYAC_SMM_REGISTRI *r)
{
    unsigned p = 0;

    if (r->intel) {
        if (r->biosCntlLetto) {
            if (r->biosCntl & 0x01u) p |= IYAC_SMM_P_BIOS_SCRIVIBILE;
            if ((r->biosCntl & 0x02u) == 0) p |= IYAC_SMM_P_BIOS_SENZA_BLE;
            if ((r->biosCntl & 0x20u) == 0) p |= IYAC_SMM_P_BIOS_SENZA_SMM_BWP;
        }
        if (r->smramcLetto) {
            if (r->smramc & 0x40u) p |= IYAC_SMM_P_SMRAM_APERTA;
            if ((r->smramc & 0x10u) == 0) p |= IYAC_SMM_P_SMRAM_NON_BLOCCATA;
            if ((r->smramc & 0x08u) == 0) p |= IYAC_SMM_P_SMRAM_NON_ATTIVA;
        }
        if (r->featureLetto) {
            if ((r->featureControl & 0x1ull) == 0) p |= IYAC_SMM_P_FEATURE_NON_BLOCCATA;
            if ((r->featureControl & 0x4ull) == 0) p |= IYAC_SMM_P_CODE_CHECK_SPENTO;
        }
        if (r->smrrLetto && (r->smrrMask & 0x800ull) == 0) p |= IYAC_SMM_P_SMRR_NON_ATTIVO;
        /* MSR 0x13A: bit 32 = il processore supporta Boot Guard, bit 5 = avvio verificato. */
        if (r->bootGuardLetto && (r->bootGuard & (1ull << 32)) != 0 && (r->bootGuard & 0x20ull) == 0) {
            p |= IYAC_SMM_P_BOOT_GUARD_SPENTO;
        }
    }
    if (r->amd && r->hwcrLetto && (r->hwcr & 1ull) == 0) p |= IYAC_SMM_P_AMD_NON_BLOCCATA;

    if (r->smiEnLetto) {
        if (r->smiEn & (1u << 6)) p |= IYAC_SMM_P_SMI_TIMER_SW;
        if (r->smiEn & (1u << 14)) p |= IYAC_SMM_P_SMI_PERIODICHE;
        if (r->smiEn & (1u << 5)) p |= IYAC_SMM_P_SMI_APM;
        if (r->smiEn & ((1u << 3) | (1u << 17))) p |= IYAC_SMM_P_SMI_USB_LEGACY;
    }
    return p;
}

const char *IyacSmmNomeProtezione(unsigned bit)
{
    switch (bit) {
    case IYAC_SMM_P_BIOS_SCRIVIBILE:      return "bios_scrivibile";
    case IYAC_SMM_P_BIOS_SENZA_BLE:       return "bios_senza_blocco_scrittura";
    case IYAC_SMM_P_BIOS_SENZA_SMM_BWP:   return "bios_senza_smm_bwp";
    case IYAC_SMM_P_SMRAM_APERTA:         return "smram_aperta";
    case IYAC_SMM_P_SMRAM_NON_BLOCCATA:   return "smram_non_bloccata";
    case IYAC_SMM_P_SMRAM_NON_ATTIVA:     return "smram_non_attiva";
    case IYAC_SMM_P_FEATURE_NON_BLOCCATA: return "smm_feature_non_bloccata";
    case IYAC_SMM_P_CODE_CHECK_SPENTO:    return "smm_code_check_spento";
    case IYAC_SMM_P_SMRR_NON_ATTIVO:      return "smrr_non_attivo";
    case IYAC_SMM_P_BOOT_GUARD_SPENTO:    return "boot_guard_spento";
    case IYAC_SMM_P_AMD_NON_BLOCCATA:     return "smm_non_bloccata_amd";
    case IYAC_SMM_P_SMI_TIMER_SW:         return "smi_timer_software";
    case IYAC_SMM_P_SMI_PERIODICHE:       return "smi_periodiche";
    case IYAC_SMM_P_SMI_APM:              return "smi_da_porta_b2";
    case IYAC_SMM_P_SMI_USB_LEGACY:       return "smi_usb_legacy";
    default:                              return "sconosciuto";
    }
}
