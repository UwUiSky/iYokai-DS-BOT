"""
desktop/iyokai_desktop/impronta_pc.py
=====================================
L'impronta di questo PC (D183, #182): un SHA-256 dell'identificativo della macchina messo insieme a un testo fisso, così
l'identificativo vero non lascia mai il computer. Il servizio la salva cifrata e la vede solo il proprietario del bot,
per riconoscere i secondi account di chi è stato bannato dalla rete iYokai.
Funzioni coperte: D183 (#182)
Dipende da: registro.py
"""

from __future__ import annotations

import hashlib
import sys
import uuid
from pathlib import Path

from . import nativo

SALE = "iyokai-desktop-impronta-v1"


def _identificativo() -> str:
    """L'identificativo della macchina (Windows: MachineGuid; Linux: machine-id); se manca, l'indirizzo di rete del PC."""
    try:
        if sys.platform == "win32":
            from .registro import Registro

            return Registro().identificativo_pc()
        for percorso in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
            testo = Path(percorso).read_text(encoding="ascii").strip()
            if testo:
                return testo
    except (OSError, ImportError):
        pass
    return f"mac:{uuid.getnode():012x}"


def impronta_pc() -> str:
    """64 cifre esadecimali; la stessa a ogni avvio sullo stesso PC."""
    return _impronta(_identificativo())


def _impronta(identificativo: str) -> str:
    return hashlib.sha256(f"{SALE}|{identificativo}".encode()).hexdigest()


nativo.usa(globals(), "_impronta")
nativo.usa_su_windows(globals(), "_identificativo")
