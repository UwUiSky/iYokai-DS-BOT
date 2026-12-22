"""
core/voce/voce_eventi_logic.py
==============================
La voce di Yokai nella vita del server: elenco degli eventi (ognuno con il suo interruttore, spenti di partenza),
frasi nella lingua di chi le sente, pausa per server ed evento, e l'aggancio leggero che i cog chiamano
(una chiamata, mai lavoro pesante nel ciclo del cog chiamante). Logica senza Discord.
Funzioni coperte: SPEC §25.102, §25.105
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import random
import time

from core.ai_testi_logic import LINGUE
from core.i18n import t
from core.voice_text_logic import nome_pronunciabile

logger = logging.getLogger("iyokai.voce_eventi")

EVENTI = ("saluti", "benvenuto", "compleanno", "livello", "giveaway", "promemoria", "buongiorno", "dungeon", "boss", "ticket", "radio", "annunci")
# Eventi con frasi e logica proprie (voice_ticket_logic, voce_radio_logic): non passano da `frase_evento`.
PROPRI = ("ticket", "radio", "annunci")
# Eventi che raccontano un testo della libreria (scritto dall'AI da zero o pronto, mai nato dai messaggi di un server):
# la frase è il testo stesso e l'audio resta in cache senza scadenza, così si riusa in ogni server con la stessa storia.
NARRATI = ("dungeon", "boss")
MAX_NOMI = 3
# Secondi di pausa per (server, evento): dove gli eventi sono frequenti non si riempie il canale di vocali.
PAUSE = {"livello": 120.0, "compleanno": 10.0, "giveaway": 10.0, "benvenuto": 5.0, "promemoria": 0.0, "buongiorno": 0.0, "saluti": 0.0, "dungeon": 15.0, "boss": 15.0, "ticket": 0.0, "radio": 0.0, "annunci": 0.0}


def codice_lingua(locale) -> str:
    """Il codice di due lettere dal locale di Discord (`en-US` -> `en`); se non è una lingua nota, inglese."""
    codice = str(getattr(locale, "value", locale) or "en").split("-")[0].lower()
    return codice if codice in LINGUE else "en"


def nomi_da_dire(nomi_grezzi: list[str]) -> list[str]:
    return [n for n in (nome_pronunciabile(x) for x in nomi_grezzi) if n][:MAX_NOMI]


def elenco_nomi(nomi: list[str], lingua: str) -> str:
    if len(nomi) <= 1:
        return nomi[0] if nomi else ""
    return ", ".join(nomi[:-1]) + " " + t("voce_ev_e", lingua) + " " + nomi[-1]


def frase_evento(evento: str, lingua: str, nomi_grezzi: list[str] | None = None, rng=random, **valori) -> tuple[str, bool]:
    """(frase, fissa). Con nomi pronunciabili usa le frasi `con nome`; senza è una frase fissa che resta in cache."""
    if evento not in EVENTI or evento in PROPRI:
        raise ValueError(evento)  # errore di programmazione, mai mostrato agli utenti
    if evento in NARRATI:
        return str(valori.get("testo", "")), True
    nomi = nomi_da_dire(nomi_grezzi or [])
    if nomi:
        scelta = rng.choice((f"voce_ev_{evento}_nome_1", f"voce_ev_{evento}_nome_2"))
        return t(scelta, lingua, nome=elenco_nomi(nomi, lingua), **valori), False
    return t(f"voce_ev_{evento}_tutti", lingua, **valori), True


class PausaEventi:
    """Una voce ogni tanto per (server, evento): `ammesso` dice se si può parlare adesso."""

    def __init__(self) -> None:
        self._ultima: dict[tuple[int, str], float] = {}

    def ammesso(self, guild_id: int, evento: str, ora: float | None = None) -> bool:
        ora = time.monotonic() if ora is None else ora
        ultima = self._ultima.get((guild_id, evento))
        if ultima is not None and ora - ultima < PAUSE.get(evento, 0.0):
            return False
        self._ultima[(guild_id, evento)] = ora
        return True


_bot = None
_compiti: set = set()


def registra_bot(bot) -> None:
    """Lo chiama il cog della voce: da qui in poi gli agganci degli altri cog funzionano."""
    global _bot
    _bot = bot


def lancia_evento_vocale(guild_id: int, evento: str, canale, nomi: list[str] | None = None, lingua: str | None = None, **valori) -> bool:
    """Aggancio per gli altri cog: programma il vocale e torna subito. False se il cog della voce non c'è."""
    try:
        cog = _bot.get_cog("AiVoceCog") if _bot is not None else None
        if cog is None:
            return False
        coro = cog.evento_vocale(guild_id, evento, canale, nomi or [], lingua, **valori)
        if not inspect.iscoroutine(coro):
            return False
        compito = asyncio.get_running_loop().create_task(coro)
        _compiti.add(compito)
        compito.add_done_callback(_compiti.discard)
        return True
    except Exception:  # noqa: BLE001 - la voce è un di più: mai ferma il cog chiamante
        logger.warning("Aggancio vocale non riuscito.", exc_info=True)
        return False
