"""
core/voce_radio_logic.py
========================
La voce di Yokai nella radio (canali vocali via Lavalink): frasi della sigla e dell'annuncio del brano, nome sicuro
del file audio, ogni quanti brani va la sigla, quali file vecchi togliere. Logica pura, senza Discord né disco.
Funzioni coperte: SPEC §14.19 (passo 5)
"""

from __future__ import annotations

import hashlib
import random
import re

from core.i18n import t
from core.voice_text_logic import prepara

OGNI_SIGLA = 4        # una sigla ogni 4 brani
MAX_TITOLO = 60       # caratteri del titolo che si dicono a voce
MAX_CLIP = 300        # file di voce tenuti nella cartella della radio
_SIGLE = ("voce_radio_sigla_1", "voce_radio_sigla_2")


def nome_clip(testo: str, lingua: str, tono: str) -> str:
    """Il nome del file: solo cifre esadecimali, mai pezzi del testo (niente cartelle o caratteri strani)."""
    impronta = hashlib.sha256(f"{lingua}|{tono}|{testo}".encode("utf-8")).hexdigest()[:24]
    return f"voce-{impronta}.ogg"


def frase_sigla(lingua: str, rng=random) -> str:
    return t(rng.choice(_SIGLE), lingua)


def frase_annuncio(titolo: str | None, lingua: str) -> str | None:
    """«Ora in onda: <titolo>». Il titolo si ripulisce come ogni testo a voce; senza niente da dire non c'è annuncio."""
    pulito = re.sub(r"[.!?…\s]+$", "", prepara(titolo or ""))[:MAX_TITOLO].rstrip(" ,;:-")
    return t("voce_radio_ora_in_onda", lingua, titolo=pulito) if pulito else None


def serve_sigla(numero_brano: int) -> bool:
    return numero_brano > 0 and numero_brano % OGNI_SIGLA == 0


def da_potare(file: list[tuple[str, float]], massimo: int = MAX_CLIP) -> list[str]:
    """Dei file (nome, data di modifica) quelli da togliere: i più vecchi oltre il tetto."""
    if len(file) <= massimo:
        return []
    return [nome for nome, _ in sorted(file, key=lambda x: x[1])[: len(file) - massimo]]
