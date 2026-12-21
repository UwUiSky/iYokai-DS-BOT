"""
ac_driver/tests/test_ac_anti_manomissione_logica.py
===================================================
Anti-manomissione del servizio AC, parte pura (#179, D164, D190, D210, D213): quali segnali nascono da quali indizi, quando una
domanda al sistema NON è un indizio (nessun falso positivo se la risposta manca) e il confronto del codice in memoria con quello
del file (le sole differenze ammesse sono le rilocazioni del caricatore). Il vero `autocontrollo_analisi.c` compilato con gcc.
Funzioni coperte: SPEC D.18 (anti-manomissione del servizio).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import compilatori as cc  # noqa: E402
import contratto as ct  # noqa: E402

ANALISI_C = ct.RADICE / "servizio" / "autocontrollo_analisi.c"

PROVA = r'''
#include <stdio.h>
#include <string.h>
#include "%(analisi)s"

static void segnali(unsigned m)
{
    const char *nomi[IYAC_MANO_SEGNALI_MAX];
    int n = IyacManoSegnali(m, nomi), i;
    printf("segnali %%u n=%%d", m, n);
    for (i = 0; i < n; i++) printf(" %%s", nomi[i]);
    printf("\n");
}

static void confronto(const char *nome, const unsigned char *a, const unsigned char *b, size_t len,
                      const IYAC_MANO_INTERVALLO *r, size_t n)
{
    printf("confronto %%s=%%d\n", nome, (int)IyacManoConfronta(a, b, len, r, n));
}

int main(void)
{
    unsigned char mem[64], file[64];
    IYAC_MANO_INTERVALLO r[3];
    size_t i;

    segnali(0);
    segnali(IYAC_MANO_DEBUGGER);
    segnali(IYAC_MANO_DEBUG_REMOTO | IYAC_MANO_DEBUG_PORTA);
    segnali(IYAC_MANO_INTEGRITA);
    segnali(IYAC_MANO_DEBUG_FLAGS | IYAC_MANO_INTEGRITA);

    printf("porta ok0=%%d ok1=%%d no=%%d\n", IyacManoPortaAgganciata(1, 0), IyacManoPortaAgganciata(1, 0x1234), IyacManoPortaAgganciata(0, 0x1234));
    printf("oggetto ok=%%d nessuno=%%d altro=%%d\n", IyacManoOggettoAgganciato(0), IyacManoOggettoAgganciato((long)0xC0000353),
           IyacManoOggettoAgganciato((long)0xC0000005));
    printf("flags debug=%%d normale=%%d fallita=%%d\n", IyacManoFlagsAgganciati(1, 0), IyacManoFlagsAgganciati(1, 1), IyacManoFlagsAgganciati(0, 0));

    for (i = 0; i < sizeof(mem); i++) mem[i] = file[i] = (unsigned char)(i * 7 + 3);
    confronto("uguali", mem, file, sizeof(mem), NULL, 0);
    mem[10] ^= 0xFF;                                   /* un byte cambiato: patch */
    confronto("un_byte", mem, file, sizeof(mem), NULL, 0);
    r[0].da = 8; r[0].lunghezza = 8;                   /* ma è dentro una rilocazione */
    confronto("riloca", mem, file, sizeof(mem), r, 1);
    mem[40] = 0xE9; mem[41] = 1; mem[42] = 2; mem[43] = 3; mem[44] = 4;   /* un salto messo in testa a una funzione */
    confronto("salto", mem, file, sizeof(mem), r, 1);
    r[1].da = 40; r[1].lunghezza = 5;
    confronto("salto_dentro_intervallo_solo_se_dichiarato", mem, file, sizeof(mem), r, 2);   /* dichiarato: non si vede (è il caricatore) */
    r[0].da = 20; r[0].lunghezza = 4; r[1].da = 8; r[1].lunghezza = 4;
    confronto("fuori_ordine", mem, file, sizeof(mem), r, 2);
    r[0].da = 8; r[0].lunghezza = 8; r[1].da = 12; r[1].lunghezza = 4;
    confronto("sovrapposti", mem, file, sizeof(mem), r, 2);
    r[0].da = 60; r[0].lunghezza = 8;
    confronto("oltre_la_fine", mem, file, sizeof(mem), r, 1);
    confronto("vuoto", mem, file, 0, NULL, 0);
    confronto("senza_memoria", NULL, file, 8, NULL, 0);
    confronto("senza_file", mem, NULL, 8, NULL, 0);
    return 0;
}
'''


pytestmark = pytest.mark.skipif(cc.GCC is None, reason="serve gcc")


def _righe() -> list[str]:
    return cc.esegui_nativo(PROVA % {"analisi": str(ANALISI_C).replace("\\", "/")}).strip().splitlines()


def test_i_segnali_nascono_dagli_indizi_giusti():
    righe = _righe()
    assert righe[0] == "segnali 0 n=0"
    # un debugger agganciato a NOI: il segnale generale e quello preciso
    assert righe[1].endswith("n=2 servizio_manomesso debugger_utente_agganciato")
    assert righe[2].endswith("n=2 servizio_manomesso debugger_utente_agganciato")      # più indizi, sempre due nomi
    assert righe[3].endswith("n=2 servizio_manomesso integrita_servizio_fallita")
    assert righe[4].endswith("n=3 servizio_manomesso debugger_utente_agganciato integrita_servizio_fallita")


def test_una_domanda_senza_risposta_non_e_un_debugger():
    """Nessun falso positivo: se Windows non risponde (o risponde un errore qualunque) non si accusa nessuno."""
    righe = _righe()
    assert "porta ok0=0 ok1=1 no=0" in righe
    assert "oggetto ok=1 nessuno=0 altro=0" in righe
    assert "flags debug=1 normale=0 fallita=0" in righe


def test_il_confronto_vede_una_patch_ma_non_le_rilocazioni_del_caricatore():
    righe = _righe()
    INTEGRA, DIVERSA, NON_VERIFICABILE = 0, 1, 2
    assert f"confronto uguali={INTEGRA}" in righe
    assert f"confronto un_byte={DIVERSA}" in righe
    assert f"confronto riloca={INTEGRA}" in righe                                 # il byte cambiato è dentro l'intervallo del caricatore
    assert f"confronto salto={DIVERSA}" in righe                                  # un salto messo fuori dagli intervalli si vede
    assert f"confronto salto_dentro_intervallo_solo_se_dichiarato={INTEGRA}" in righe
    # intervalli sbagliati o dati mancanti: «non verificabile», mai «manomesso» (niente falsi positivi)
    for nome in ("fuori_ordine", "sovrapposti", "oltre_la_fine", "vuoto", "senza_memoria", "senza_file"):
        assert f"confronto {nome}={NON_VERIFICABILE}" in righe, nome


def test_la_logica_pura_non_chiama_windows_ne_azioni_distruttive():
    testo = ct.senza_commenti(ANALISI_C.read_text(encoding="utf-8") + (ANALISI_C.with_suffix(".h")).read_text(encoding="utf-8"))
    for vietata in ("windows.h", "DeleteFile", "remove(", "ExitWindowsEx", "TerminateProcess", "ExitProcess", "abort(", "Linux", "Wine"):
        assert vietata not in testo, vietata
