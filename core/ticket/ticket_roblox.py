"""
core/ticket/ticket_roblox.py
============================
Il profilo Roblox di chi apre un ticket (TKT-088, D66, D121). Il collegamento tra l'account Discord e quello Roblox lo dà
Bloxlink, con la chiave che ogni server inserisce da una finestra (salvata cifrata, `core/ticket/ticket_integrazioni_servizio.py`);
senza chiave o spenta la funzione non fa niente. Il profilo (nome, nome visto, data di creazione, sospensione) viene dall'API
pubblica di Roblox, senza chiave. Le chiamate passano da `core/web/safe_http.py` con un tempo massimo complessivo, la chiave va
solo a Bloxlink e non finisce mai in un log o in un errore, i valori letti si controllano (cifre, lunghezze) e il risultato
resta in memoria 24 ore, anche quando la persona non è collegata. Se Bloxlink rifiuta la chiave (401/403) l'integrazione si
spegne e chi chiama avvisa lo staff una volta sola. Nessun dato personale va nel database.
Funzioni coperte: TKT-088
Dipende da: core/web/safe_http.py, core/base/bounded_cache.py, core/ticket/ticket_integrazioni_servizio.py
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import re
import time
from dataclasses import dataclass

import discord

from core.json_sicuro import carica_json
from core.i18n import t

from core import safe_http
from core.bounded_cache import BoundedCache
from core import ticket_integrazioni_servizio as integrazioni

logger = logging.getLogger("iyokai.ticket_roblox")

URL_BLOXLINK = "https://api.blox.link/v4/public/guilds/{guild}/discord-to-roblox/{utente}"
URL_ROBLOX = "https://users.roblox.com/v1/users/{id}"
URL_PROFILO = "https://www.roblox.com/users/{id}/profile"
SECONDI_DI_CACHE = 24 * 3600
TEMPO_MASSIMO = 10  # secondi per tutto il giro (Bloxlink e Roblox)
MAX_BYTE = 64 * 1024
_NOME = re.compile(r"[A-Za-z0-9_]{3,20}")
_DATA = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")
SETTING_ACCESO = "ticket_roblox"

# (server, utente, impronta della chiave): una chiave nuova non rilegge risposte avute con la vecchia
_cache: BoundedCache[tuple[int, int, str], tuple[float, "Profilo | None"]] = BoundedCache(2000)


@dataclass(frozen=True)
class Profilo:
    id: int
    nome: str
    nome_visto: str
    creato: str
    bannato: bool


class ChiaveRifiutata(Exception):
    """Bloxlink ha rifiutato la chiave del server (401/403): l'integrazione è stata spenta ora, va avvisato lo staff."""


async def disponibile(guild_id: int) -> bool:
    """Vero se il server ha inserito la chiave di Bloxlink e l'integrazione è accesa."""
    return (await integrazioni.stato(guild_id))[1]


def _impronta(chiave: str) -> str:
    return hashlib.sha256(chiave.encode("utf-8")).hexdigest()[:16]


async def profilo(guild_id: int, user_id: int) -> Profilo | None:
    """
    Il profilo Roblox collegato all'utente, o None (spento, non collegato, errore, tempo scaduto).
    Solleva solo `ChiaveRifiutata`, una volta, quando la chiave appena rifiutata ha spento l'integrazione.
    """
    chiave = await integrazioni.chiave_attiva(guild_id)
    if not chiave:
        return None
    voce_chiave = (guild_id, user_id, _impronta(chiave))
    voce = _cache.get(voce_chiave)
    if voce is not None and time.monotonic() - voce[0] < SECONDI_DI_CACHE:
        return voce[1]
    try:
        trovato = await asyncio.wait_for(_scarica(guild_id, user_id, chiave), TEMPO_MASSIMO)
    except asyncio.TimeoutError:
        logger.info("Profilo Roblox: tempo scaduto.")
        return None  # un tempo scaduto non si ricorda: la prossima volta si riprova
    except _Rifiutata:
        if await integrazioni.spegni(guild_id):
            raise ChiaveRifiutata from None
        return None
    _cache.set(voce_chiave, (time.monotonic(), trovato))
    return trovato


class _Rifiutata(Exception):
    pass


async def _scarica(guild_id: int, user_id: int, chiave: str) -> Profilo | None:
    try:
        risposta = await safe_http.safe_richiesta_con_stato(
            URL_BLOXLINK.format(guild=int(guild_id), utente=int(user_id)),
            headers={"Authorization": chiave}, max_bytes=MAX_BYTE, timeout_s=TEMPO_MASSIMO,
        )
        if risposta is None:
            return None
        stato, grezzo = risposta
        if stato in (401, 403):
            raise _Rifiutata
        roblox_id = str((carica_json(grezzo) if grezzo else {}).get("robloxID") or "")
        if not roblox_id.isdigit() or len(roblox_id) > 15:
            return None
        grezzo = await safe_http.safe_richiesta(URL_ROBLOX.format(id=int(roblox_id)), max_bytes=MAX_BYTE)
        dati = carica_json(grezzo) if grezzo else {}
        nome, visto, creato = str(dati.get("name", "")), str(dati.get("displayName", "")), str(dati.get("created", ""))
        if not _NOME.fullmatch(nome) or not _DATA.match(creato) or not 1 <= len(visto) <= 40:
            return None
        return Profilo(int(roblox_id), nome, visto, creato[:10], bool(dati.get("isBanned")))
    except _Rifiutata:
        raise
    except (ValueError, TypeError, AttributeError):
        logger.info("Risposta di Bloxlink o Roblox non leggibile.")
        return None
    except asyncio.CancelledError:
        raise
    except Exception as exc:  # noqa: BLE001 - solo il tipo nel log: niente traceback con intestazioni
        logger.warning("Profilo Roblox non letto: %s", type(exc).__name__)
        return None


def come_testo(p: Profilo, lingua: str = "it") -> str:
    """Il campo per l'embed del ticket: nome, nome visto (senza menzioni né markdown), data e collegamento."""
    visto = discord.utils.escape_mentions(discord.utils.escape_markdown(p.nome_visto))
    righe = [
        f"**{p.nome}** ({visto})",
        t("ticket_roblox_creato", lingua, data=p.creato) + (f" · **{t('ticket_roblox_sospeso', lingua)}**" if p.bannato else ""),
        URL_PROFILO.format(id=p.id),
    ]
    return "\n".join(righe)[:1000]
