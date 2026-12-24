"""
ac_driver/tests/test_ac_rinforzi_costruzione.py
===============================================
Le protezioni chieste al collegatore di Windows restano accese (D236): l'eseguibile vero lo fa il workflow, qui si legge il progetto.
Funzioni coperte: SPEC D.18, D236
"""

from __future__ import annotations

from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]


def _progetto(cartella: str) -> str:
    [progetto] = (RADICE / cartella).glob("*.vcxproj")
    return progetto.read_text(encoding="utf-8-sig")


def test_il_servizio_si_costruisce_con_tutte_le_protezioni():
    testo = _progetto("servizio")
    for opzione in ("/DYNAMICBASE", "/NXCOMPAT", "/HIGHENTROPYVA", "/CETCOMPAT", "<ControlFlowGuard>Guard<", "<BufferSecurityCheck>true<"):
        assert opzione in testo, opzione
    assert "/DEPENDENTLOADFLAG:0x800" in testo  # le DLL collegate si cercano solo in System32, già prima di wmain


def test_i_file_finiti_non_dicono_in_che_cartella_sono_nati():
    for cartella in ("servizio", "driver"):
        assert "/PDBALTPATH:%_PDB%" in _progetto(cartella), cartella
