"""
tests/test_deploy_postgres_readme.py
====================================
Il README di PostgreSQL dice la versione supportata (16 su Ubuntu 24.04, D171) e non più «dalla 14 in su» (#161).
Funzioni coperte: deploy/postgres/README.md
"""

from pathlib import Path

TESTO = (Path(__file__).resolve().parent.parent / "deploy/postgres/README.md").read_text(encoding="utf-8")


def test_non_dice_piu_dalla_14_in_su():
    assert "dalla 14 in su" not in TESTO


def test_dice_la_versione_supportata_16_su_ubuntu_24_04():
    assert "PostgreSQL 16" in TESTO and "Ubuntu 24.04" in TESTO
