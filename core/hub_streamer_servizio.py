"""
core/hub_streamer_servizio.py
=============================
Hub degli streamer (D158, #108): le operazioni che usano insieme l'interfaccia di iYokai Desktop e il pannello web (un
solo punto, D16): elenco delle dirette con la sezione «iYokai», categorie, ricerca, preferiti, collegamento del canale Kick,
indirizzi dei lettori ufficiali. Ogni risultato è un dizionario pronto per il JSON o per la pagina.
Funzioni coperte: SPEC D.13 (#108)
Dipende da: core/hub_streamer_logic.py, core/hub_streamer_rete.py, core/repositories/hub_streamer_repo.py
"""

from __future__ import annotations

from urllib.parse import quote, urlsplit

from core import hub_streamer_logic as h
from core.hub_streamer_rete import KICK_BASE, HubStreamer
from core.repositories.hub_streamer_repo import GIA, OK, PIENO, hub_streamer_repo
from core.repositories.kick_subscription_repo import kick_subscription_repo
from core.repositories.twitch_subscription_repo import twitch_subscription_repo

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


async def collega_kick(utente: int, testo: str) -> str:
    """Il canale Kick dichiarato si verifica con l'API (deve esistere). «ok», «non_trovato», «non_raggiungibile», «dati_non_validi»."""
    slug = h.canale_valido(h.KICK, (testo or "").strip().lower().rsplit("/", 1)[-1])
    if slug is None:
        return "dati_non_validi"
    payload = await hub().kick_canale(slug)
    if payload is None:
        return "non_raggiungibile"
    if not any(isinstance(v, dict) and str(v.get("slug", "")).lower() == slug for v in payload.get("data", []) or []):
        return "non_trovato"
    await hub_streamer_repo.collega_kick(utente, slug)
    return "ok"


async def imposta_mostra(utente: int, piattaforma: str, mostra: bool) -> bool:
    if piattaforma not in h.PIATTAFORME:
        return False
    await hub_streamer_repo.imposta_mostra(utente, piattaforma, mostra)
    return True


__all__ = ["OK", "GIA", "PIENO", "KICK_BASE"]
