"""
tests/test_config_porte_distinte.py
===================================
Le porte locali di base dei servizi web del bot sono tutte diverse: due servizi sulla stessa porta non partono insieme.
Funzioni coperte: configurazione (porte di base in core/base/config.py e .env.example)
"""

import re
from dataclasses import fields
from pathlib import Path

from core.config import Config

RADICE = Path(__file__).resolve().parent.parent


def test_le_porte_di_base_sono_tutte_diverse():
    porte = {f.name: f.default for f in fields(Config) if f.name.endswith("_PORT") and isinstance(f.default, int) and f.default}
    assert len(porte) >= 5, porte
    assert len(set(porte.values())) == len(porte), porte


def test_le_porte_del_modello_env_sono_tutte_diverse():
    testo = (RADICE / ".env.example").read_text(encoding="utf-8")
    porte = dict(re.findall(r"^([A-Z_]+_PORT)=(\d+)$", testo, flags=re.M))
    assert len(set(porte.values())) == len(porte), porte
