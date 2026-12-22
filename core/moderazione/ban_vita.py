"""
core/moderazione/ban_vita.py
============================
Il segno di ban a vita (D183): chi la rete iYokai ha bannato resta segnato anche dopo la cancellazione dei suoi dati e
la scadenza delle copie. Si tengono solo ID Discord, numero del ban, data e motivo. Un solo punto, usato dai comandi
dell'owner, dal controllo dei secondi account e dal pannello (D16).
Funzioni coperte: D183 (#182)
Dipende da: core/repositories/ban_vita_repo.py
"""

from __future__ import annotations

MOTIVO_MAX = 200
MOTIVO_PREDEFINITO = "(nessun motivo scritto)"


def _repo():
    from core.repositories import ban_vita_repo

    return ban_vita_repo.ban_vita_repo


def motivo_pulito(motivo: str | None) -> str:
    """Il motivo senza spazi in eccesso, al massimo 200 caratteri; vuoto = testo predefinito."""
    testo = " ".join((motivo or "").split())[:MOTIVO_MAX].strip()
    return testo or MOTIVO_PREDEFINITO


async def segna(user_id: int, motivo: str | None, collegato_a: int | None = None) -> dict:
    """
    Segna la persona a vita. Se è già segnata resta il segno di prima (stesso numero e motivo). `collegato_a`: l'account
    bannato di prima, per un secondo account (D184).
    """
    return await _repo().segna(user_id, motivo_pulito(motivo), collegato_a)


async def segno_di(user_id: int) -> dict | None:
    """Il segno della persona, o None se non è bannata dalla rete."""
    return await _repo().get(user_id)
