/*
 * ac_driver/servizio/torneo_analisi.c
 * ===================================
 * Lettura stretta del messaggio del torneo firmato dal server e controlli dopo la firma (D210). Un solo carattere fuori posto
 * e il messaggio è rifiutato. Nessuna chiamata a Windows (provato con gcc in ac_driver/tests/test_ac_torneo.py).
 * Funzioni coperte: SPEC D.18, D210.
 */
#include "torneo_analisi.h"

#include <string.h>

static const char *const g_azioni[] = { "", "apri", "chiudi", "riavvio", "sonde_spegni", "pulizia", "fine", "gioco_0" };

const char *IyacTorneoAzioneTesto(int azione)
{
    if (azione <= IYAC_AZ_NESSUNA || azione > IYAC_AZ_GIOCO_0) return "";
    return g_azioni[azione];
}

/* La riga che parte da `*pos` (fino a \n o alla fine). Avanza `*pos` dopo l'a capo. */
static int IyacRiga(const char *t, size_t len, size_t *pos, const char **inizio, size_t *lun)
{
    size_t i = *pos;
    if (i >= len) return 0;
    *inizio = t + i;
    while (i < len && t[i] != '\n') i++;
    *lun = i - *pos;
    *pos = (i < len) ? i + 1 : i;
    return 1;
}

static int IyacEsa(char c)
{
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    return -1;
}

static int IyacEsaFisso(const char *s, size_t lun, unsigned char *out, size_t byte)
{
    size_t i;
    if (lun != 2 * byte) return 0;
    for (i = 0; i < byte; i++) {
        int hi = IyacEsa(s[2 * i]);
        int lo = IyacEsa(s[2 * i + 1]);
        if (hi < 0 || lo < 0) return 0;
        out[i] = (unsigned char)((hi << 4) | lo);
    }
    return 1;
}

/* Decimale da 1 a 19 cifre, senza zeri davanti, diverso da zero. */
static int IyacDecimale(const char *s, size_t lun, unsigned long long *out)
{
    unsigned long long v = 0;
    size_t i;
    if (lun == 0 || lun > 19 || s[0] == '0') return 0;
    for (i = 0; i < lun; i++) {
        if (s[i] < '0' || s[i] > '9') return 0;
        v = v * 10ull + (unsigned long long)(s[i] - '0');
    }
    *out = v;
    return 1;
}

int IyacTorneoLeggi(const char *testo, size_t len, IYAC_TORNEO_MSG *m)
{
    const char *r;
    size_t n = 0, pos = 0, firmata;
    int a;

    memset(m, 0, sizeof(*m));
    if (testo == NULL || len == 0 || len > IYAC_TORNEO_TESTO_MAX || testo[len - 1] == '\n') return 0;
    if (!IyacRiga(testo, len, &pos, &r, &n) || n != sizeof(IYAC_TORNEO_INTESTAZIONE) - 1 ||
        memcmp(r, IYAC_TORNEO_INTESTAZIONE, n) != 0) return 0;
    if (!IyacRiga(testo, len, &pos, &r, &n)) return 0;
    for (a = IYAC_AZ_APRI; a <= IYAC_AZ_GIOCO_0; a++) {
        if (n == strlen(g_azioni[a]) && memcmp(r, g_azioni[a], n) == 0) m->azione = a;
    }
    if (m->azione == IYAC_AZ_NESSUNA) return 0;
    if (!IyacRiga(testo, len, &pos, &r, &n) || !IyacDecimale(r, n, &m->torneo)) return 0;
    if (!IyacRiga(testo, len, &pos, &r, &n) || !IyacEsaFisso(r, n, m->build, 32)) return 0;
    if (!IyacRiga(testo, len, &pos, &r, &n) || !IyacEsaFisso(r, n, m->sessione, 32)) return 0;
    if (!IyacRiga(testo, len, &pos, &r, &n) || !IyacDecimale(r, n, &m->scadenza)) return 0;
    if (!IyacRiga(testo, len, &pos, &r, &n) || !IyacEsaFisso(r, n, m->nonce, 32)) return 0;
    if (pos == 0 || testo[pos - 1] != '\n') return 0;   /* dopo il nonce deve venire la riga della firma */
    firmata = pos - 1;
    if (!IyacRiga(testo, len, &pos, &r, &n) || n != 6 + 128 || memcmp(r, "FIRMA ", 6) != 0 ||
        !IyacEsaFisso(r + 6, 128, m->firma, 64)) return 0;
    if (pos != len) return 0;   /* niente dopo la firma, nemmeno un a capo */
    m->lunghezzaFirmata = firmata;
    return 1;
}

static int IyacUguali(const unsigned char *a, const unsigned char *b, size_t n)
{
    unsigned char d = 0;
    size_t i;
    for (i = 0; i < n; i++) d |= (unsigned char)(a[i] ^ b[i]);
    return d == 0;
}

int IyacTorneoControlla(const IYAC_TORNEO_MSG *m, int azioneAttesa, unsigned long long torneoBuild,
                        const unsigned char build[32], const unsigned char sessione[32],
                        const unsigned char *nonceAtteso, unsigned long long oraUnix)
{
    unsigned long long massimo;

    if (m->azione != azioneAttesa) return IYAC_TORNEO_AZIONE;
    if (torneoBuild == 0ull || m->torneo != torneoBuild) return IYAC_TORNEO_ALTRO_TORNEO;
    if (!IyacUguali(m->build, build, 32)) return IYAC_TORNEO_ALTRA_BUILD;
    if (!IyacUguali(m->sessione, sessione, 32)) return IYAC_TORNEO_ALTRA_SESSIONE;
    if (nonceAtteso != NULL && !IyacUguali(m->nonce, nonceAtteso, 32)) return IYAC_TORNEO_NONCE;
    if (m->scadenza <= oraUnix) return IYAC_TORNEO_SCADUTO;
    massimo = (m->azione == IYAC_AZ_APRI) ? IYAC_TORNEO_APRI_MAX_S : IYAC_TORNEO_AUT_MAX_S;
    if (m->scadenza - oraUnix > massimo + IYAC_TORNEO_ANTICIPO_S) return IYAC_TORNEO_TROPPO_LUNGO;
    return IYAC_TORNEO_OK;
}
