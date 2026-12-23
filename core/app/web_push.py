"""
core/app/web_push.py
====================
Manda gli avvisi personali ai dispositivi con l'app web (iPhone, Android, PC). Lavora in sottofondo, con un tetto: chi produce
l'avviso non aspetta e un servizio lento non ferma il bot. Un dispositivo che non c'è più si toglie da solo.
Funzioni coperte: SPEC D.21 (D230)
Dipende da: core/app/web_push_logic.py, core/repositories/web_push_repo.py
"""

from __future__ import annotations

import asyncio
import logging
from functools import lru_cache

import aiohttp

from core import web_push_logic as logica
from core.config import config
from core.repositories.web_push_repo import web_push_repo

logger = logging.getLogger("iyokai.web_push")

MAX_IN_CORSO = 200  # oltre, gli avvisi nuovi restano solo nella pagina «Avvisi»
INSIEME = 10
SECONDI_RETE = 10
SECONDI_VALIDITA = 24 * 3600  # telefono spento: il servizio tiene la notifica per un giorno
# 401 e 403: la chiave del bot è cambiata; 404 e 410: il dispositivo non c'è più. In tutti i casi l'app si iscrive di nuovo da sola.
RISPOSTE_MORTE = frozenset({401, 403, 404, 410})

_in_corso: set[asyncio.Task] = set()
_porta = asyncio.Semaphore(INSIEME)


def acceso() -> bool:
    return len(config.WEB_PANEL_SECRET_KEY or "") >= 32 and (config.WEB_PANEL_PUBLIC_URL or "").startswith("https://")


@lru_cache(maxsize=1)
def _chiave(segreto: str):
    return logica.chiave_del_bot(segreto)


def chiave_pubblica() -> str:
    """Quella che il browser vuole per iscriversi."""
    return logica.b64(logica.punto_pubblico(_chiave(config.WEB_PANEL_SECRET_KEY)))


def manda(user_id: int, *, autore: str | None = None, canale: str | None = None, testo: str | None = None) -> bool:
    """Mette in moto l'invio a tutti i dispositivi della persona. Non aspetta e non solleva mai."""
    if not acceso() or len(_in_corso) >= MAX_IN_CORSO:
        return False
    compito = asyncio.create_task(_manda_a_tutti(user_id, logica.messaggio(autore, canale, testo)))
    _in_corso.add(compito)
    compito.add_done_callback(_in_corso.discard)
    return True


async def _manda_a_tutti(user_id: int, corpo: bytes) -> None:
    try:
        async with _porta:
            iscrizioni = await web_push_repo.della_persona(user_id)
            if not iscrizioni:
                return
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=SECONDI_RETE)) as rete:
                for riga in iscrizioni:
                    await _manda_a_uno(rete, riga, corpo)
    except Exception:  # noqa: BLE001 - una notifica persa non ferma niente: l'avviso resta nella pagina
        logger.warning("Notifica dell'app web non mandata (utente %s).", user_id, exc_info=True)


async def _manda_a_uno(rete: aiohttp.ClientSession, riga, corpo: bytes) -> None:
    indirizzo = riga["indirizzo"]
    if not logica.indirizzo_valido(indirizzo):
        return
    intestazioni = {
        "Authorization": logica.intestazione_firma(_chiave(config.WEB_PANEL_SECRET_KEY), indirizzo, config.WEB_PANEL_PUBLIC_URL),
        "Content-Encoding": "aes128gcm", "Content-Type": "application/octet-stream", "TTL": str(SECONDI_VALIDITA), "Urgency": "normal",
    }
    try:
        dati = logica.cifra(corpo, riga["chiave"], riga["segreto"])
        async with rete.post(indirizzo, data=dati, headers=intestazioni, allow_redirects=False) as risposta:
            stato = risposta.status
    except (aiohttp.ClientError, TimeoutError) as errore:  # mai l'indirizzo nei log: chi lo ha può scrivere a quel telefono
        logger.info("Notifica dell'app web non mandata: %s.", type(errore).__name__)
        return
    if stato in RISPOSTE_MORTE:
        await web_push_repo.togli_scaduta(riga["id"])
    elif stato >= 400:
        logger.warning("Il servizio delle notifiche ha risposto %s.", stato)
