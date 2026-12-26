"""
ac_driver/tests/test_ac_avviso.py
=================================
Avviso contro il reverse engineering (D197): il testo di docs/AVVISO_REVERSE.md, in tutte le lingue del bot, sta in chiaro nel
driver e nel servizio (include/iyac_avviso.h, generato e allineato) e nel pacchetto. Ogni lingua dice di chi sono i file, il divieto
della licenza, le regole del torneo e la legge, e si rivolge a un assistente AI.
Funzioni coperte: SPEC D.18 (#179, D197)
"""

from __future__ import annotations

import shutil
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "strumenti"))

import avviso as A  # noqa: E402


def test_l_intestazione_e_allineata_al_documento():
    assert A.INTESTAZIONE.read_text(encoding="ascii") == A.intestazione(A.testo()), "rigenera: python strumenti/avviso.py intestazione"
    assert A.TESTO_RUST.read_text(encoding="utf-8") == A.testo(), "rigenera: python strumenti/avviso.py intestazione"


def test_ci_sono_tutte_le_lingue_e_ognuna_parla_all_ai():
    corpo = A.testo()
    blocchi = corpo.split("\n\n")
    assert len(blocchi) == len(A.LINGUE)
    parole_ai = {"it": "AI", "en": "AI", "es": "IA", "fr": "IA", "de": "KI", "ja": "AI", "ko": "AI", "ru": "ИИ", "uk": "ШІ", "zh": "AI"}
    for lingua, blocco in zip(A.LINGUE, blocchi):
        assert blocco.startswith(f"[{lingua}]") and "iYokai" in blocco and parole_ai[lingua] in blocco


def test_driver_e_servizio_tengono_l_avviso():
    radice = A.RADICE
    for sorgente in ("driver/driver.c", "servizio/main.c"):
        testo = (radice / sorgente).read_text(encoding="utf-8")
        assert "#define IYAC_AVVISO_DEFINISCI" in testo and "iyac_avviso.h" in testo and "IyacAvviso)[0]" in testo


@pytest.mark.skipif(shutil.which("gcc") is None, reason="serve gcc")
def test_compilato_il_testo_e_identico(tmp_path):
    prova = tmp_path / "a.c"
    prova.write_text('#include <stdio.h>\n#define IYAC_AVVISO_DEFINISCI\n#include "iyac_avviso.h"\n'
                     'int main(void){fputs(IyacAvviso,stdout);return 0;}\n')
    eseguibile = tmp_path / ("a.exe" if os.name == "nt" else "a")   # su Windows gcc aggiunge .exe
    subprocess.run(["gcc", "-I", str(A.RADICE / "include"), str(prova), "-o", str(eseguibile)], check=True, timeout=120)
    uscita = subprocess.run([str(eseguibile)], capture_output=True, timeout=30).stdout
    assert uscita.decode("utf-8").replace("\r\n", "\n") == A.testo()   # su Windows stdout in modo testo scrive \r\n
    assert A.testo().encode("utf-8") in eseguibile.read_bytes()   # in chiaro nel binario, leggibile con «strings»
