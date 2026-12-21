/*
 * ac_driver/servizio/autocontrollo_analisi.c
 * ==========================================
 * Parte pura dell'auto-controllo del servizio: segnali per gli indizi, lettura delle risposte sul debugger, confronto del codice in
 * memoria con quello del file. Nessuna chiamata a Windows (provato con gcc in ac_driver/tests/test_ac_anti_manomissione_logica.py).
 * Funzioni coperte: SPEC D.18 (anti-manomissione del servizio).
 */
#include "autocontrollo_analisi.h"

#define IYAC_STATUS_SUCCESS 0L

int IyacManoSegnali(unsigned maschera, const char **nomi)
{
    int n = 0;

    if (maschera == 0) return 0;
    nomi[n++] = "servizio_manomesso";
    if ((maschera & IYAC_MANO_DEBUG_TUTTI) != 0) nomi[n++] = "debugger_utente_agganciato";
    if ((maschera & IYAC_MANO_INTEGRITA) != 0) nomi[n++] = "integrita_servizio_fallita";
    return n;
}

int IyacManoPortaAgganciata(int riuscita, unsigned long long porta)
{
    return riuscita != 0 && porta != 0;
}

int IyacManoOggettoAgganciato(long stato)
{
    /* STATUS_PORT_NOT_SET (nessun oggetto di debug) e ogni altro errore: nessun indizio. */
    return stato == IYAC_STATUS_SUCCESS;
}

int IyacManoFlagsAgganciati(int riuscita, unsigned long flags)
{
    return riuscita != 0 && flags == 0;
}

IYAC_MANO_ESITO IyacManoConfronta(const unsigned char *memoria, const unsigned char *file, size_t len,
                                  const IYAC_MANO_INTERVALLO *saltare, size_t quanti)
{
    size_t i;
    size_t k = 0;
    size_t fine_precedente = 0;

    if (memoria == 0 || file == 0 || len == 0) return IYAC_MANO_NON_VERIFICABILE;
    if (quanti != 0 && saltare == 0) return IYAC_MANO_NON_VERIFICABILE;
    for (i = 0; i < quanti; i++) {
        size_t da = (size_t)saltare[i].da;
        size_t l = (size_t)saltare[i].lunghezza;
        if (l == 0 || da < fine_precedente || da > len || l > len - da) return IYAC_MANO_NON_VERIFICABILE;
        fine_precedente = da + l;
    }
    for (i = 0; i < len; i++) {
        if (k < quanti && i >= (size_t)saltare[k].da) {
            i = (size_t)saltare[k].da + (size_t)saltare[k].lunghezza - 1u;   /* il ciclo aggiunge uno */
            k++;
            continue;
        }
        if (memoria[i] != file[i]) return IYAC_MANO_DIVERSA;
    }
    return IYAC_MANO_INTEGRA;
}
