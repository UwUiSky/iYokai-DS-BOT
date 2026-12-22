"""
core/moderazione/nome_filtri_logic.py
=====================================
Controlli sui nomi scelti da chi usa il bot (gilde, vocali temporanei): inviti ad altri server.
Funzioni coperte: SPEC §12, §15.14
"""

from __future__ import annotations

import re

INVITO = re.compile(
    r"(?:https?://)?(?:www\.)?(?:discord(?:app)?\s*\.\s*(?:gg|com\s*/\s*invite|me|io|li)|invite\.gg|dsc\.gg)\s*/?\s*\S*",
    re.IGNORECASE,
)


def contiene_invito(testo: str) -> bool:
    return INVITO.search(testo or "") is not None


def senza_inviti(testo: str) -> str:
    return INVITO.sub(" ", testo or "")
