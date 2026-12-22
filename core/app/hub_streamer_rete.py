"""
core/app/hub_streamer_rete.py
=============================
Hub degli streamer (D158, #108): le richieste a Twitch e a Kick per l'elenco delle dirette, le categorie, la ricerca e lo
stato dei canali preferiti. Riusa i token e le pause dei watcher degli avvisi (`twitch_watcher`, `kick_watcher`: dopo un 429
si aspetta, verso Kick 1 richiesta al secondo) e una cache condivisa in memoria (mai oltre 24 ore). Ogni funzione dà
`None` se la piattaforma non risponde (nessuna eccezione verso chi chiama). Nessuna copia dei video, nessuno scraping.
Funzioni coperte: SPEC D.13 (#108, D158)
Dipende da: core/app/hub_streamer_logic.py, core/alert/twitch_watcher.py, core/alert/kick_watcher.py
"""

from __future__ import annotations

from core import hub_streamer_logic as h

KICK_BASE = "https://api.kick.com/public"
MAX_RISULTATI = 100

cache_hub = h.CacheHub()


def registra_dirette_twitch(payload) -> None:
    """Il giro degli avvisi ha già scaricato questi stream: si tengono in cache per l'hub (nessuna richiesta in più)."""
    for d in h.parse_twitch_dirette(payload):
        cache_hub.metti(("canale", h.TWITCH, d.canale), d, h.CACHE_DIRETTE_SECONDI)


class HubStreamer:
    def __init__(self, twitch, kick, cache: h.CacheHub = cache_hub) -> None:
        self._twitch, self._kick, self._cache = twitch, kick, cache

    async def dirette(self, piattaforma: str, categoria_id: str = "") -> list[h.DirettaHub] | None:
        """Le dirette per spettatori (le prime 100), eventualmente di una sola categoria."""
        chiave = ("dirette", piattaforma, categoria_id)
        if (nota := self._cache.prendi(chiave)) is not None:
            return nota
        if piattaforma == h.TWITCH:
            parametri = [("first", str(MAX_RISULTATI))] + ([("game_id", categoria_id)] if categoria_id else [])
            payload = await self._twitch.richiesta("streams", parametri)
            elenco = h.parse_twitch_dirette(payload) if payload is not None else None
        else:
            parametri = [("limit", str(MAX_RISULTATI))] + ([("category_id", categoria_id)] if categoria_id else [])
            payload = await self._kick.richiesta(f"{KICK_BASE}/v2/livestreams", parametri)
            elenco = h.parse_kick_dirette(payload) if payload is not None else None
        if elenco is None:
            return None
        elenco = h.ordina(elenco)
        self._cache.metti(chiave, elenco, h.CACHE_DIRETTE_SECONDI)
        return elenco

    async def kick_canale(self, slug: str) -> dict | None:
        """La risposta grezza di Kick per un canale (serve solo a verificare che esista). None se Kick non risponde."""
        return await self._kick.richiesta(f"{KICK_BASE}/v1/channels", [("slug", slug)])

    async def categorie(self, piattaforma: str) -> list[h.CategoriaHub] | None:
        chiave = ("categorie", piattaforma)
        if (nota := self._cache.prendi(chiave)) is not None:
            return nota
        if piattaforma == h.TWITCH:
            payload = await self._twitch.richiesta("games/top", [("first", str(h.MAX_CATEGORIE))])
            elenco = h.parse_twitch_categorie(payload) if payload is not None else None
        else:
            payload = await self._kick.richiesta(f"{KICK_BASE}/v1/categories", [("limit", str(h.MAX_CATEGORIE))])
            elenco = h.parse_kick_categorie(payload) if payload is not None else None
        if elenco is not None:
            self._cache.metti(chiave, elenco, h.CACHE_CATEGORIE_SECONDI)
        return elenco

    async def cerca(self, testo: str) -> list[h.DirettaHub] | None:
        """
        Twitch: `Search Channels`. Kick non ha ricerca per nome: si cerca fra le dirette già note (nessuno scraping).
        `testo` deve essere già valido (`testo_ricerca_valido`).
        """
        chiave = ("cerca", testo.lower())
        if (nota := self._cache.prendi(chiave)) is not None:
            return nota
        payload = await self._twitch.richiesta("search/channels", [("query", testo), ("first", "25")])
        risultato = h.parse_twitch_ricerca(payload) if payload is not None else []
        kick = await self.dirette(h.KICK) or []
        piccolo = testo.lower()
        risultato += [d for d in kick if piccolo in d.canale or piccolo in d.titolo.lower()][:25]
        if payload is None and not risultato:
            return None
        self._cache.metti(chiave, risultato, h.CACHE_RICERCA_SECONDI)
        return risultato

    async def canali(self, coppie: list[tuple[str, str]]) -> dict[tuple[str, str], h.DirettaHub | None] | None:
        """
        Chi fra questi canali è in diretta ora (preferiti, sezione iYokai): una voce per canale, None se non è in onda.
        Una richiesta ogni 100 login Twitch e ogni 50 slug Kick; ciò che è in cache non si richiede.
        """
        esito: dict[tuple[str, str], h.DirettaHub | None] = {}
        da_chiedere: dict[str, list[str]] = {h.TWITCH: [], h.KICK: []}
        for p, c in dict.fromkeys(coppie):
            voce = self._cache.prendi(("canale", p, c))
            if voce is None:
                da_chiedere[p].append(c)
            else:
                esito[(p, c)] = voce or None  # False = «non in onda» ricordato
        guasto = False
        for blocco in _blocchi(da_chiedere[h.TWITCH], 100):
            payload = await self._twitch.richiesta("streams", [("user_login", c) for c in blocco] + [("first", "100")])
            if payload is None:
                guasto = True
                continue
            self._ricorda(h.TWITCH, blocco, h.parse_twitch_dirette(payload), esito)
        for blocco in _blocchi(da_chiedere[h.KICK], 50):
            payload = await self._kick.richiesta(f"{KICK_BASE}/v1/channels", [("slug", c) for c in blocco])
            if payload is None:
                guasto = True
                continue
            self._ricorda(h.KICK, blocco, h.parse_kick_canali(payload), esito)
        return None if guasto and not esito else esito

    def _ricorda(self, piattaforma, chiesti, dirette, esito) -> None:
        in_onda = {d.canale: d for d in dirette}
        for c in chiesti:
            d = in_onda.get(c)
            esito[(piattaforma, c)] = d
            self._cache.metti(("canale", piattaforma, c), d if d is not None else False, h.CACHE_DIRETTE_SECONDI)


def _blocchi(elenco: list[str], misura: int):
    for i in range(0, len(elenco), misura):
        yield elenco[i : i + misura]
