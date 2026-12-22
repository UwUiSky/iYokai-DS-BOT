"""
core/app/hub_streamer_servizio.py
=================================
Hub degli streamer (D158, #108): le operazioni che usano insieme l'interfaccia di iYokai Desktop e il pannello web (un
solo punto, D16): elenco delle dirette con la sezione «iYokai», categorie, ricerca, preferiti, collegamento del canale Kick (provato con un codice nella descrizione del canale),
indirizzi dei lettori ufficiali. Ogni risultato è un dizionario pronto per il JSON o per la pagina.
Funzioni coperte: SPEC D.13 (#108)
Dipende da: core/app/hub_streamer_logic.py, core/app/hub_streamer_rete.py, core/repositories/hub_streamer_repo.py
"""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import quote, urlsplit

from core import hub_streamer_logic as h
from core.hub_streamer_rete import KICK_BASE, HubStreamer
from core.repositories.hub_streamer_repo import GIA, OK, PIENO, hub_streamer_repo
from core.repositories.kick_subscription_repo import kick_subscription_repo
from core.repositories.twitch_subscription_repo import twitch_subscription_repo
from core.web_panel_logic import LimiteFrequenza

_hub: HubStreamer | None = None


def hub() -> HubStreamer:
    """L'unico `HubStreamer` del bot (ha la cache condivisa e i token dei watcher)."""
    global _hub
    if _hub is None:
        from core.kick_watcher import kick_watcher
        from core.twitch_watcher import twitch_watcher

        _hub = HubStreamer(twitch_watcher, kick_watcher)
    return _hub


def dominio_pannello(url_pannello: str) -> str:
    """Il dominio (senza porta) che Twitch vuole in `parent`."""
    return urlsplit(url_pannello).hostname or ""


def indirizzi_lettore(piattaforma: str, canale: str, dominio: str) -> dict:
    """Lettore e chat ufficiali (solo iframe di Twitch e Kick) più il bottone «Apri su ...», che c'è sempre."""
    if piattaforma == h.TWITCH:
        parent = quote(dominio, safe="")
        return {
            "lettore": f"https://player.twitch.tv/?channel={canale}&parent={parent}&muted=false",
            "chat": f"https://www.twitch.tv/embed/{canale}/chat?parent={parent}&darkpopout",
            "apri": h.link_canale(piattaforma, canale),
        }
    return {"lettore": f"https://player.kick.com/{canale}", "chat": "", "apri": h.link_canale(piattaforma, canale)}


async def canali_iyokai() -> list[tuple[str, str]]:
    """La sezione «iYokai»: solo con consenso (D158)."""
    seguiti = [("twitch", s.twitch_login.lower()) for s in await twitch_subscription_repo.get_all_subscriptions()]
    seguiti += [("kick", s.kick_slug.lower()) for s in await kick_subscription_repo.get_all_subscriptions()]
    return h.sezione_iyokai(await hub_streamer_repo.collegati(), seguiti)


async def elenco(piattaforma: str, categoria: str = "", numero: int = 1) -> dict | None:
    """Le dirette di una piattaforma (a pagine da 24); alla prima pagina anche chi di iYokai è in onda. None se non risponde."""
    if piattaforma not in h.PIATTAFORME or not _id_categoria(categoria):
        return {"errore": "dati_non_validi"}
    dirette = await hub().dirette(piattaforma, categoria)
    if dirette is None:
        return None
    pagina, altre = h.pagina(dirette, numero)
    risposta = {"piattaforma": piattaforma, "dirette": [d.come_dizionario() for d in pagina], "altre": altre, "pagina": max(1, numero)}
    if numero <= 1 and not categoria:
        risposta["iyokai"] = [d.come_dizionario() for d in await _in_onda(await canali_iyokai())]
    return risposta


def _id_categoria(testo: str) -> bool:
    return testo == "" or (testo.isalnum() and len(testo) <= 30)


async def _in_onda(coppie: list[tuple[str, str]]) -> list[h.DirettaHub]:
    stato = await hub().canali(coppie[:100]) or {}
    return h.ordina([d for d in stato.values() if d is not None])


async def categorie(piattaforma: str) -> dict | None:
    if piattaforma not in h.PIATTAFORME:
        return {"errore": "dati_non_validi"}
    voci = await hub().categorie(piattaforma)
    return None if voci is None else {"categorie": [c.come_dizionario() for c in voci]}


async def cerca(testo: str) -> dict | None:
    valido = h.testo_ricerca_valido(testo)
    if valido is None:
        return {"errore": "dati_non_validi"}
    voci = await hub().cerca(valido)
    return None if voci is None else {"risultati": [d.come_dizionario() for d in voci[:50]]}


async def preferiti(utente: int) -> dict:
    coppie = await hub_streamer_repo.preferiti(utente)
    stato = await hub().canali(coppie) or {}
    return {"preferiti": [
        {"piattaforma": p, "canale": c, "link": h.link_canale(p, c), "in_diretta": stato.get((p, c)) is not None,
         "diretta": stato[(p, c)].come_dizionario() if stato.get((p, c)) else None}
        for p, c in coppie
    ]}


async def aggiungi_preferito(utente: int, piattaforma: str, canale: str) -> str:
    """«ok», «gia», «pieno» o «dati_non_validi»."""
    valido = h.canale_valido(piattaforma, canale) if piattaforma in h.PIATTAFORME else None
    return await hub_streamer_repo.aggiungi_preferito(utente, piattaforma, valido) if valido else "dati_non_validi"


async def togli_preferito(utente: int, piattaforma: str, canale: str) -> bool:
    valido = h.canale_valido(piattaforma, canale) if piattaforma in h.PIATTAFORME else None
    return bool(valido) and await hub_streamer_repo.togli_preferito(utente, piattaforma, valido)


def guarda(piattaforma: str, canale: str, url_pannello: str) -> dict | None:
    """Per il programma: la pagina NOSTRA da aprire (mai il lettore diretto: Twitch accetta solo il nostro dominio)."""
    valido = h.canale_valido(piattaforma, canale) if piattaforma in h.PIATTAFORME else None
    if valido is None:
        return None
    return {
        "piattaforma": piattaforma, "canale": valido, "pagina": f"{url_pannello.rstrip('/')}/hub/guarda/{piattaforma}/{quote(valido)}",
        "apri": h.link_canale(piattaforma, valido),
    }


DURATA_CODICE_KICK = timedelta(hours=24)
_dichiarazioni_kick = LimiteFrequenza(10, 3600)  # richieste di un nuovo codice, per persona
_tentativi_kick = LimiteFrequenza(6, 600)  # prove di un codice, per persona (ogni prova chiama Kick)


def _codice_kick() -> str:
    return "iyokai-" + secrets.token_hex(6)


async def collega_kick(utente: int, testo: str) -> str:
    """
    Dichiara il canale Kick (deve esistere) e dà un codice da scrivere nella descrizione del canale (D207): finché non
    si prova con `verifica_kick` il canale NON compare nella sezione «iYokai». «prova», «non_trovato», «non_raggiungibile»,
    «dati_non_validi» o «troppi_tentativi».
    """
    slug = h.canale_valido(h.KICK, (testo or "").strip().lower().rsplit("/", 1)[-1])
    if slug is None:
        return "dati_non_validi"
    if not _dichiarazioni_kick.consenti(str(utente)):
        return "troppi_tentativi"
    payload = await hub().kick_canale(slug)
    if payload is None:
        return "non_raggiungibile"
    if not any(isinstance(v, dict) and str(v.get("slug", "")).lower() == slug for v in payload.get("data", []) or []):
        return "non_trovato"
    await hub_streamer_repo.collega_kick(utente, slug, _codice_kick(), datetime.now(timezone.utc) + DURATA_CODICE_KICK)
    return "prova"


async def richiesta_kick(utente: int) -> dict | None:
    """Per la pagina: la dichiarazione ancora da provare (canale e codice), o None."""
    r = await hub_streamer_repo.richiesta_kick(utente)
    return None if r is None or r["provato"] else r


async def verifica_kick(utente: int) -> str:
    """
    Legge la descrizione del canale su Kick e cerca il codice. «ok» (provato: ora compare), «codice_assente», «scaduto»,
    «nessuna_richiesta», «non_raggiungibile» o «troppi_tentativi». Un provato resta tale.
    """
    r = await hub_streamer_repo.richiesta_kick(utente)
    if r is None or r["provato"] or not r["codice"]:
        return "nessuna_richiesta"
    if not _tentativi_kick.consenti(str(utente)):
        return "troppi_tentativi"
    if r["scade_il"] is None or r["scade_il"] < datetime.now(timezone.utc):
        return "scaduto"
    payload = await hub().kick_canale(r["canale"])
    if payload is None:
        return "non_raggiungibile"
    for canale in payload.get("data", []) or []:
        if isinstance(canale, dict) and str(canale.get("slug", "")).lower() == r["canale"]:
            if r["codice"] in str(canale.get("channel_description") or ""):
                await hub_streamer_repo.prova_kick(utente, r["canale"])
                return "ok"
    return "codice_assente"


async def imposta_mostra(utente: int, piattaforma: str, mostra: bool) -> bool:
    if piattaforma not in h.PIATTAFORME:
        return False
    await hub_streamer_repo.imposta_mostra(utente, piattaforma, mostra)
    return True


__all__ = ["OK", "GIA", "PIENO", "KICK_BASE"]
