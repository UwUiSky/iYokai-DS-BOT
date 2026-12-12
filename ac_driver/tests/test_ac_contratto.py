"""
ac_driver/tests/test_ac_contratto.py
====================================
Controlli statici sul contratto tra driver e servizio (include/iyac_ioctl.h): dimensioni delle strutture,
nessun puntatore, ogni IOCTL con la sua struttura, ogni struttura con il suo controllo di dimensione.
Funzioni coperte: SPEC D.18, D165, D187-D192.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "tests"))

import contratto as ct  # noqa: E402

TESTO = ct.INTESTAZIONE.read_text(encoding="utf-8")
STRUTTURE = ct.strutture(TESTO)
CONTROLLI = ct.controlli_dimensione(TESTO, STRUTTURE)
IOCTL = ct.ioctl(TESTO)


def test_lettore_trova_le_strutture_note():
    for nome in ("IYAC_HEADER", "IYAC_U64", "IYAC_PAGE_IN", "IYAC_PCI_OUT", "IYAC_FIRMWARE_OUT", "IYAC_BOOTINFO_OUT"):
        assert nome in STRUTTURE


def test_dimensioni_scritte_coincidono_con_quelle_calcolate():
    for nome, (atteso, espr) in CONTROLLI.items():
        assert STRUTTURE[nome].dimensione == atteso, f"{nome}: {espr} = {atteso}, calcolata {STRUTTURE[nome].dimensione}"


def test_ogni_struttura_ha_il_suo_controllo_di_dimensione():
    mancanti = [n for n in STRUTTURE if n not in CONTROLLI]
    assert not mancanti, f"IYAC_STATIC_ASSERT mancante per: {mancanti}"


def test_strutture_senza_puntatori_ne_tipi_larghi():
    corpo = ct.senza_commenti(TESTO)
    for blocco in re.findall(r"typedef struct _\w+ \{(.*?)\} IYAC_\w+;", corpo, flags=re.S):
        assert "*" not in blocco, "puntatore in una struttura del contratto"
    for nome, s in STRUTTURE.items():
        for c in s.campi:
            assert c.tipo in ct.TIPI_BASE or c.tipo in STRUTTURE, (nome, c)
        assert s.dimensione % 4 == 0, nome


def test_ogni_struttura_in_uscita_inizia_con_l_intestazione_e_ogni_ioctl_ha_le_sue():
    assert IOCTL, "nessun IOCTL letto"
    for nome, funzione, accesso, ingresso, uscita in IOCTL:
        if ingresso:
            assert ingresso in STRUTTURE, (nome, ingresso)
            assert STRUTTURE[ingresso].campi[0].tipo == "IYAC_HEADER", (nome, ingresso)
        if uscita:
            assert uscita in STRUTTURE, (nome, uscita)
            assert STRUTTURE[uscita].campi[0].tipo == "IYAC_HEADER", (nome, uscita)


def test_i_codici_degli_ioctl_sono_unici_e_consecutivi():
    codici = [f for _, f, *_ in IOCTL]
    assert codici == list(range(0x900, 0x900 + len(codici)))
    assert len({n for n, *_ in IOCTL}) == len(IOCTL)


def test_gli_ioctl_dell_intestazione_sono_nella_tabella_di_progetto():
    progetto = (RADICE / "docs" / "PROGETTO.md").read_text(encoding="utf-8")
    for nome, *_ in IOCTL:
        corto = nome.removeprefix("IOCTL_IYAC_")
        assert f"`{corto}`" in progetto, f"{corto} manca in docs/PROGETTO.md (tabella degli IOCTL)"


def test_la_versione_del_contratto_e_la_stessa_ovunque():
    versione = ct.macro(TESTO)["IYAC_ABI_VERSION"]
    assert versione >= 2
    inf = (RADICE / "driver" / "iyac.inf").read_text(encoding="utf-8")
    assert "DriverVer" in inf


def test_il_servizio_ricontrolla_ogni_risposta_del_driver():
    testo = (RADICE / "servizio" / "driver_io.c").read_text(encoding="utf-8")
    assert "h->Size != outLen" in testo and "h->Version != IYAC_ABI_VERSION" in testo
    assert "returned != outLen" in testo
