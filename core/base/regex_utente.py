"""
core/base/regex_utente.py
=========================
Un solo punto per compilare le espressioni regolari scritte da chi amministra un server (RE2: tempo lineare, mai
backtracking), con un tetto di memoria: un'espressione enorme viene rifiutata invece di riempire la RAM del bot.
Funzioni coperte: SPEC §4 (sicurezza, #150)
Dipende da: google-re2
"""

from __future__ import annotations

import re2

MAX_MEM_REGEX = 1 << 19  # mezzo MiB per espressione


def compila(modello: str, *, case_sensitive: bool = True):
    """L'espressione compilata con RE2 e il tetto di memoria. Solleva re2.error (o simili) se non va."""
    opzioni = re2.Options()
    opzioni.max_mem = MAX_MEM_REGEX
    opzioni.case_sensitive = case_sensitive
    opzioni.log_errors = False  # altrimenti RE2 scrive nel log del bot, a capo compresi, il testo scritto da un utente
    return re2.compile(modello, opzioni)
