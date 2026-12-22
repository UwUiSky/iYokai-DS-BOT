"""
core/moderazione/nome_filtri_logic.py
=====================================
Controlli su nomi e testi scelti da chi usa il bot: inviti ad altri server, link mascherati, menzioni.
Funzioni coperte: SPEC §12, §15.14, sicurezza B7
"""

from __future__ import annotations

import re

import discord

from core.url_host import codici_invito

INVITO = re.compile(
    r"(?:https?://)?(?:www\.)?(?:discord(?:app)?\s*\.\s*(?:gg|com\s*/\s*invite|me|io|li)|invite\.gg|dsc\.gg)\s*/?\s*\S*",
    re.IGNORECASE,
)

_INVISIBILE = "\u200b"


def contiene_invito(testo: str) -> bool:
    return INVITO.search(testo or "") is not None or bool(codici_invito(testo))


def senza_inviti(testo: str) -> str:
    return INVITO.sub(" ", testo or "")


def link_in_chiaro(testo: str) -> str:
    """`[testo](indirizzo)` si legge com'è scritto: chi guarda vede l'indirizzo vero prima di toccarlo."""
    return (testo or "").replace("](", f"]{_INVISIBILE}(")


def nome_inerte(nome: str) -> str:
    """Il nome di una persona (o di un server) dentro un messaggio del bot: niente menzioni, link né inviti che si aprono."""
    senza_invito = INVITO.sub(lambda m: m.group(0).replace(".", f".{_INVISIBILE}"), nome or "")
    return discord.utils.escape_mentions(link_in_chiaro(senza_invito).replace("://", f":{_INVISIBILE}//"))
