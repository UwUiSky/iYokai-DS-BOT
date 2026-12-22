"""
core/voce/voice_ticket_logic.py
===============================
Il saluto vocale di Yokai quando si apre un ticket: frase scelta con regole (senza AI), con il nome di chi apre
solo se si può pronunciare; senza nome la frase è fissa e resta in cache. Logica pura, senza Discord.
Funzioni coperte: SPEC §14.19 (passo 2, ticket)
"""

from __future__ import annotations

import random

from core.i18n import t
from core.voice_text_logic import nome_pronunciabile

TONO_TICKET = "scherzosa"  # chi chiede aiuto deve prima di tutto capire la risposta

# Chiavi delle frasi (nei testi delle 10 lingue).
_CON_NOME = ("ticket_voce_con_nome_1", "ticket_voce_con_nome_2")
_SENZA_NOME = ("ticket_voce_senza_nome_1", "ticket_voce_senza_nome_2")


def frase_apertura(nome_grezzo: str | None, rng=random, lingua: str = "it") -> tuple[str, bool]:
    """(frase nella lingua del server, fissa). Fissa quando non c'è un nome da pronunciare."""
    nome = nome_pronunciabile(nome_grezzo)
    if nome:
        return t(rng.choice(_CON_NOME), lingua, nome=nome), False
    return t(rng.choice(_SENZA_NOME), lingua), True
