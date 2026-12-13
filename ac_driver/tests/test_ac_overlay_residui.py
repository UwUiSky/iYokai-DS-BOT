"""
ac_driver/tests/test_ac_overlay_residui.py
==========================================
AC4 voce 3: impostazioni locali del client dell'overlay (solo le voci «overlay» di un file, in sola lettura) e cattura di
prova delle finestre escluse (PrintWindow: si contano i pixel, l'immagine si butta). Funzioni coperte: SPEC D.18, D188.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import compilatori as cc  # noqa: E402
import contratto as ct  # noqa: E402

ANALISI = ct.RADICE / "servizio" / "overlay_analisi.c"
OV = ct.sorgente("servizio/aiutante/aiutante_overlay.c")

PROVA = r'''
#include <stdio.h>
#include <string.h>
#include "%(analisi)s"

int main(void) {
    IYAC_OV_IMPOSTAZIONI i;
    IYAC_OV_DATI d;
    const char *a = "{\"OPEN_ON_STARTUP\": true, \"overlayEnabled\" : false, \"x\": \"overlay\", \"OVERLAY_KEYBIND\": \"shift+`\", \"Overlay_Conta\": 12, \"altro\": {\"a\": \"b\"}}";
    IyacOverlayImpostazioni(a, (unsigned)strlen(a), &i);
    printf("1 %%u %%s %%s %%d %%s %%s %%d\n", i.n, i.voci[0].chiave, i.voci[0].valore, i.voci[0].tipo, i.voci[1].valore, i.voci[2].valore, IyacOverlaySpentoNelleImpostazioni(&i));
    { const char *b = "{\"overlay_on\": true, \"overlay_x\": false}"; IyacOverlayImpostazioni(b, (unsigned)strlen(b), &i);
      printf("2 %%d\n", IyacOverlaySpentoNelleImpostazioni(&i)); }
    { const char *c = "{\"nulla\": 1}"; IyacOverlayImpostazioni(c, (unsigned)strlen(c), &i);
      printf("3 %%u %%d\n", i.n, IyacOverlaySpentoNelleImpostazioni(&i)); }
    { const char *e = "{\"overlay_a\": \"tronco"; IyacOverlayImpostazioni(e, (unsigned)strlen(e), &i); printf("4 %%u\n", i.n); }
    { char gran[2000]; unsigned k, n = 0; gran[n++] = '{';
      for (k = 0; k < 20; k++) n += (unsigned)sprintf(gran + n, "\"overlay%%u\": true,", k);
      gran[n++] = '}'; IyacOverlayImpostazioni(gran, n, &i); printf("5 %%u %%u\n", i.n, i.scartate); }
    { const char *t = "programma|cli|cli.exe\nimpostazioni|cli|cli,cliptb,..\\x,a/b\nimpostazioni|manca|zzz\n";
      IyacOverlayCarica(t, (unsigned)strlen(t), &d);
      printf("6 %%u %%s %%u\n", d.programmi[0].nCartelle, d.programmi[0].cartelle[1], d.righeScartate); }
    printf("7 %%d %%d %%d %%d\n", IyacOverlayCatturaEsito(0, 100, 50), IyacOverlayCatturaEsito(1, 0, 0), IyacOverlayCatturaEsito(1, 384, 0), IyacOverlayCatturaEsito(1, 384, 5));
    return 0;
}
'''


@pytest.fixture(scope="module")
def esito() -> dict[str, list[str]]:
    if cc.GCC is None:
        pytest.skip("gcc non installato")
    righe = cc.esegui_nativo(PROVA % {"analisi": str(ANALISI)}).splitlines()
    return {r.split()[0]: r.split()[1:] for r in righe}


def test_le_voci_overlay_si_leggono_e_il_resto_no(esito):
    assert esito["1"] == ["3", "overlayEnabled", "false", "1", "shift+`", "12", "1"]


def test_spento_solo_se_tutte_le_voci_booleane_dicono_false(esito):
    assert esito["2"] == ["0"]
    assert esito["3"] == ["0", "-1"]


def test_file_troncato_e_troppe_voci_hanno_tetti(esito):
    assert esito["4"] == ["1"]
    assert esito["5"] == ["8", "12"]


def test_le_cartelle_delle_impostazioni_sono_nomi_semplici(esito):
    assert esito["6"][0] == "2" and esito["6"][1] == "cliptb"


def test_esito_della_cattura(esito):
    assert esito["7"] == ["0", "0", "2", "1"]


def test_la_cattura_di_prova_non_legge_la_memoria_altrui_e_non_tiene_l_immagine():
    corpo = ct.corpo_funzione(OV, "IyacAiProvaCattura")
    assert "PrintWindow" in corpo and "IsHungAppWindow" in corpo and "DeleteObject(bmp)" in corpo
    for vietata in ("ReadProcessMemory", "OpenProcess", "SetWindowDisplayAffinity", "GetDIBits"):
        assert vietata not in corpo, vietata
    assert "IYAC_AIU_CATTURE_MAX" in ct.senza_commenti(OV)


def test_il_file_delle_impostazioni_si_legge_solo_in_lettura_con_tetto():
    corpo = ct.corpo_funzione(OV, "IyacAiImpostazioni")
    assert "GENERIC_READ" in corpo and "GENERIC_WRITE" not in corpo
    assert "IYAC_OV_FILE_IMPOSTAZIONI_MAX" in corpo
