"""
ac_driver/tests/test_ac_overlay_desktop.py
==========================================
Il servizio sta nella sessione 0 e non vede il desktop dell'utente: finestre, affinità, cattura di prova e impostazioni le
guarda iYokai Desktop nella sessione dell'utente e le manda col comando OVERLAY (D197, niente aiutante). Il servizio ne controlla
la forma: è un segnale debole (D164). Funzioni coperte: SPEC D.18, D188, D197.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import compilatori as cc  # noqa: E402
import contratto as ct  # noqa: E402

SERVIZIO = ct.RADICE / "servizio"
OV = ct.sorgente("servizio/overlay.c")
ANALISI = SERVIZIO / "overlay_analisi.c"


def test_nessun_sorgente_del_servizio_guarda_il_desktop():
    """Tornano in servizio/*.c = nella sessione 0, dove vedono solo una station vuota: inventario e cattura restano muti."""
    vietate = ("EnumWindows", "PrintWindow", "GetDC(", "GetWindowDisplayAffinity", "GetDesktopWindow", "EnumDesktopWindows",
               "GetForegroundWindow", "FindWindow", "GetWindowRect", "GetClassName")
    for sorgente in sorted(SERVIZIO.glob("*.c")):
        testo = ct.senza_commenti(sorgente.read_text(encoding="utf-8"))
        for nome in vietate:
            assert nome not in testo, f"{sorgente.name}: {nome}"


def test_l_aiutante_non_c_e_piu():
    """D197: niente iyac_aiutante.exe. Inventario e cattura di prova li fa iYokai Desktop nella sessione dell'utente."""
    assert not (SERVIZIO / "aiutante").exists()
    for f in ("servizio/iyac_servizio.vcxproj", "strumenti/installa.ps1", "servizio/overlay.c"):
        testo = ct.sorgente(f)
        assert "iyac_aiutante" not in testo and "CreateProcessAsUser" not in testo and "WTSQueryUserToken" not in testo, f


def test_il_servizio_controlla_la_forma_di_quello_che_manda_il_desktop():
    corpo = ct.corpo_funzione(OV, "IyacOverlayDalDesktop")
    assert "len != sizeof(IYAC_AIU_RISULTATO)" in corpo and "IyacAvvioTorneoAperto()" in corpo
    assert corpo.index("CopyMemory(ris, dati, len)") < corpo.index("IyacAiutanteConvalida(") < corpo.index("IyacOvIncorpora(")
    pipe = ct.sorgente("servizio/pipe.c")
    assert 'len == 8 + sizeof(IYAC_AIU_RISULTATO) && memcmp(req, "OVERLAY ", 8) == 0' in pipe


PROVA = r'''
#include <stdio.h>
#include <string.h>
#include "%(analisi)s"

static IYAC_AIU_RISULTATO r;

static void base(void) {
    memset(&r, 0, sizeof(r));
    r.magic = IYAC_AIU_MAGIC; r.dimensione = sizeof(r); r.impProgramma = -1;
    r.nFinestre = 1; r.finestre[0].pid = 4; r.finestre[0].flags = 3; r.finestre[0].copre = 60; r.finestre[0].cattura = -1;
    strcpy(r.finestre[0].exe, "a.exe"); strcpy(r.finestre[0].classe, "K");
}

int main(void) {
    unsigned b = sizeof(r);
    base(); printf("1 %%d\n", IyacAiutanteConvalida(&r, b, 3));
    printf("2 %%d\n", IyacAiutanteConvalida(&r, b - 1, 3));
    base(); r.magic = 1; printf("3 %%d\n", IyacAiutanteConvalida(&r, b, 3));
    base(); r.nFinestre = IYAC_AIU_FINESTRE_MAX + 1; printf("4 %%d\n", IyacAiutanteConvalida(&r, b, 3));
    base(); memset(r.finestre[0].exe, 'a', sizeof(r.finestre[0].exe)); printf("5 %%d\n", IyacAiutanteConvalida(&r, b, 3));
    base(); r.finestre[0].classe[0] = 7; printf("6 %%d\n", IyacAiutanteConvalida(&r, b, 3));
    base(); r.finestre[0].copre = 101; printf("7 %%d\n", IyacAiutanteConvalida(&r, b, 3));
    base(); r.finestre[0].cattura = 3; printf("8 %%d\n", IyacAiutanteConvalida(&r, b, 3));
    base(); r.finestre[0].flags = 0x20; printf("9 %%d\n", IyacAiutanteConvalida(&r, b, 3));
    base(); r.impProgramma = 3; printf("10 %%d\n", IyacAiutanteConvalida(&r, b, 3));
    base(); r.impProgramma = 2; printf("11 %%d\n", IyacAiutanteConvalida(&r, b, 3));
    base(); r.imp.n = IYAC_OV_IMPOSTAZIONI_MAX + 1; printf("12 %%d\n", IyacAiutanteConvalida(&r, b, 3));
    base(); r.imp.n = 1; strcpy(r.imp.voci[0].chiave, "overlay"); strcpy(r.imp.voci[0].valore, "true"); r.imp.voci[0].tipo = 1;
    printf("13 %%d\n", IyacAiutanteConvalida(&r, b, 3));
    r.imp.voci[0].tipo = 9; printf("14 %%d\n", IyacAiutanteConvalida(&r, b, 3));
    base(); r.giocoVisto = 2; printf("15 %%d\n", IyacAiutanteConvalida(&r, b, 3));
    printf("16 %%d\n", IyacAiutanteConvalida(NULL, b, 3));
    printf("17 %%d\n", sizeof(IYAC_AIU_RISULTATO) < 32768);
    return 0;
}
'''


@pytest.mark.skipif(cc.GCC is None, reason="gcc non installato")
def test_la_forma_del_risultato_si_controlla_davvero():
    uscita = cc.esegui_nativo(PROVA % {"analisi": str(ANALISI)}).split("\n")
    esito = {r.split()[0]: r.split()[1] for r in uscita if r.strip()}
    assert esito["1"] == "1" and esito["11"] == "1" and esito["13"] == "1" and esito["17"] == "1"
    for n in ("2", "3", "4", "5", "6", "7", "8", "9", "10", "12", "14", "15", "16"):
        assert esito[n] == "0", n
