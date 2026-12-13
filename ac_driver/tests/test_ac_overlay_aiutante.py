"""
ac_driver/tests/test_ac_overlay_aiutante.py
===========================================
Il servizio sta nella sessione 0 e non vede il desktop dell'utente: finestre, affinità, cattura e impostazioni dell'utente le
guarda un aiutante lanciato nella sessione dell'utente attivo (WTSQueryUserToken + CreateProcessAsUser). Il servizio ne controlla
la forma. Funzioni coperte: SPEC D.18, D188.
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
AIUTANTE = ct.sorgente("servizio/aiutante/aiutante_overlay.c")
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


def test_il_servizio_lancia_l_aiutante_con_il_token_dell_utente_attivo():
    corpo = ct.corpo_funzione(OV, "IyacOvLanciaAiutante")
    assert corpo.index("WTSGetActiveConsoleSessionId") < corpo.index("WTSQueryUserToken") < corpo.index("CreateProcessAsUserW")
    assert "TerminateProcess" in corpo and "IYAC_OV_AIUTANTE_ATTESA_MS" in corpo        # mai attese senza fine
    assert "IyacAiutanteConvalida(" in corpo                                           # la forma si controlla sempre
    assert "HANDLE_FLAG_INHERIT" in corpo                                              # il lato di lettura non si eredita
    assert "iyac_aiutante.exe" in corpo and "GetFileAttributesW(exe)" in corpo         # accanto al servizio, non da un percorso a scelta


def test_l_aiutante_legge_solo_le_impostazioni_dell_utente_che_lo_esegue():
    testo = ct.senza_commenti(AIUTANTE)
    assert "SHGetKnownFolderPath(&FOLDERID_RoamingAppData" in testo
    assert "\\\\Users" not in testo and "FindFirstFile" not in testo and "SystemDrive" not in testo   # nessuna scansione dei profili
    assert "OpenProcess" in testo and "PROCESS_QUERY_LIMITED_INFORMATION" in testo and "PROCESS_VM_" not in testo


def test_l_aiutante_scrive_solo_la_struttura_fissa_senza_immagini_ne_titoli():
    testo = ct.senza_commenti(AIUTANTE)
    assert "GetWindowTextW" not in testo and "GetWindowTextA" not in testo
    assert "GetDIBits" not in testo and "BitBlt" not in testo and "SaveBitmap" not in testo
    assert "WriteFile(out, &g_ris, sizeof(g_ris)" in testo


def test_l_aiutante_e_nel_progetto_e_ha_il_suo_file():
    proj = (SERVIZIO / "aiutante" / "iyac_aiutante.vcxproj").read_text(encoding="utf-8")
    assert "aiutante_overlay.c" in proj and "overlay_analisi.c" in proj and "shell32.lib" in proj
    assert "TargetName>iyac_aiutante<" in proj


@pytest.mark.skipif(cc.MINGW is None, reason="mingw non installato")
def test_l_aiutante_ha_la_sintassi_giusta():
    with tempfile.TemporaryDirectory() as tmp:
        radice = Path(tmp)
        (radice / "servizio" / "aiutante").mkdir(parents=True)
        for f in SERVIZIO.glob("overlay_analisi.[ch]"):
            (radice / "servizio" / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
        sorgente = radice / "servizio" / "aiutante" / "aiutante_overlay.c"
        sorgente.write_text(AIUTANTE, encoding="utf-8")
        r = subprocess.run(
            [cc.MINGW, "-fsyntax-only", "-Wall", "-Wextra", "-Wno-unused-parameter", "-Wno-cast-function-type", "-D_WIN32_WINNT=0x0A00",
             "-DUNICODE", "-D_UNICODE", str(sorgente)], capture_output=True, text=True, check=False)
        errori = [riga for riga in r.stderr.splitlines() if re.search(r"error|warning", riga)]
        assert not errori, "\n".join(errori)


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
