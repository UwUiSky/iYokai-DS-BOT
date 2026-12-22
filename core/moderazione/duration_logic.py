"""
core/moderazione/duration_logic.py
==================================
Parsing e formattazione di durate testuali ("30m", "12h", "7d", "2w")
— logica pura, nessuna dipendenza da Discord o dal database.

Vissuta originariamente dentro cogs/moderation/_shared.py (per
tempban/timeout); spostata qui quando è arrivato un secondo
consumatore reale che non ha nulla a che fare con la moderazione
(cogs/utility/reminders.py) — non ha senso che un modulo di utilità
debba importare da dentro il modulo di moderazione per una funzione
di parsing generica. cogs/moderation/_shared.py ora la re-esporta
(stessa funzione, non una copia), così i chiamanti esistenti che
importavano da lì non hanno dovuto cambiare nulla.
"""

from __future__ import annotations

from core.i18n import ErroreTesto, t


def format_duration(seconds: int, lingua: str = "it") -> str:
    """Converte un numero di secondi in una stringa leggibile nella `lingua` (di base l'italiano)."""
    if seconds < 60:
        return t("durata_secondi", lingua, n=seconds)
    minutes = seconds // 60
    if minutes < 60:
        return t("durata_minuti", lingua, n=minutes)
    hours = minutes // 60
    if hours < 24:
        return t("durata_ore", lingua, n=hours)
    return t("durata_giorni", lingua, n=hours // 24)


_DURATION_UNITS = {
    "s": 1,
    "m": 60,
    "h": 3600,
    "d": 86400,
    "w": 604800,
}


# Tetto massimo di una durata: 5 anni. Oltre, il calcolo della data di
# scadenza può andare fuori scala e una punizione "a tempo" non ha senso.
MAX_DURATION_SECONDS = 5 * 365 * 86400


class ErroreDurata(ErroreTesto):
    """Durata scritta male. Chi non sa tradurre vede ancora il testo italiano (`str`); chi usa
    `testo_errore(errore, lingua)` lo vede nella lingua giusta."""

    def __str__(self) -> str:
        return self.testo("it")


def parse_duration(text: str) -> int:
    """
    Converte una durata scritta come "30m", "12h", "7d", "2w" in
    secondi. Solleva ValueError con un messaggio comprensibile se il
    formato non è valido — il chiamante lo intercetta e lo mostra
    all'utente così com'è, non serve tradurlo di nuovo.

    Formato accettato: un numero intero positivo seguito da UNA
    lettera tra s/m/h/d/w (secondi/minuti/ore/giorni/settimane).
    Niente numeri decimali, niente combinazioni tipo "1h30m": tenerlo
    semplice riduce gli errori di parsing e copre comunque il 99%
    dei casi d'uso reali. Durata massima: MAX_DURATION_SECONDS.
    """
    text = text.strip().lower()
    if len(text) < 2:
        raise ErroreDurata("durata_formato")

    unit = text[-1]
    number_part = text[:-1]

    if unit not in _DURATION_UNITS:
        raise ErroreDurata("durata_unita", unita=unit)

    if not number_part.isdigit():
        raise ErroreDurata("durata_numero")

    value = int(number_part)
    if value <= 0:
        raise ErroreDurata("durata_zero")

    seconds = value * _DURATION_UNITS[unit]
    if seconds > MAX_DURATION_SECONDS:
        raise ErroreDurata("durata_massima")
    return seconds
