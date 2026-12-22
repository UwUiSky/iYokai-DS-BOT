"""
core/economia/gilda_nome_logic.py
=================================
Pulizia del nome e del tag di una gilda (clan) e limiti di creazione: il nome finisce nel nome della
categoria e nei messaggi pubblici, quindi niente caratteri invisibili o bidirezionali, inviti, menzioni
né nomi che imitano lo staff o il bot.
Funzioni coperte: SPEC §15.14
"""

from __future__ import annotations

import re

from core.nome_filtri_logic import senza_inviti
from core.ruoli_extra_logic import pulisci_nome_ruolo

MAX_GILDE_PER_SERVER = 50
PAUSA_CREAZIONE_ORE = 24
MAX_NOME_CATEGORIA = 100  # limite di Discord per il nome di un canale o di una categoria

ERRORE_NOME_VUOTO = "leveling_gilda_nome_non_valido"
ERRORE_NOME_STAFF = "leveling_gilda_nome_staff"

_PAROLE_STAFF = frozenset({"discord", "iyokai", "staff", "mod", "admin"})
# Lettere di altri alfabeti che si confondono con quelle latine (per riconoscere «mоd» con la o cirillica).
_SOMIGLIANTI = str.maketrans("аеорсхуіјѕԁ", "aeopcxyijsd")


def _parole(testo: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", testo.translate(_SOMIGLIANTI).casefold()))


def imita_lo_staff(testo: str) -> bool:
    """Una delle parole «discord», «iyokai», «staff», «mod», «admin» (parola intera, anche con lettere simili)."""
    return bool(_parole(testo) & _PAROLE_STAFF)


def pulisci_nome_gilda(nome: str, massimo: int = 64) -> str | None:
    """Il nome senza inviti, menzioni, invisibili e bidi; None se non resta niente."""
    pulito = pulisci_nome_ruolo(senza_inviti(nome))
    return pulito[:massimo].strip() if pulito else None


def valida_gilda(tag: str, nome: str, massimo: int = 64) -> tuple[str | None, str | None]:
    """(nome pulito, chiave dell'errore). Uno dei due è None."""
    pulito = pulisci_nome_gilda(nome, massimo)
    if pulito is None:
        return None, ERRORE_NOME_VUOTO
    if imita_lo_staff(pulito) or imita_lo_staff(tag or ""):
        return None, ERRORE_NOME_STAFF
    return pulito, None


def nome_categoria(tag: str, nome_pulito: str) -> str:
    """«[TAG] Nome» entro il limite di Discord."""
    return f"[{tag}] {nome_pulito}"[:MAX_NOME_CATEGORIA]
