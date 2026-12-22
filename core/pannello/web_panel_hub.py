"""
core/pannello/web_panel_hub.py
==============================
Le pagine dell'hub degli streamer nel pannello (D158, #108): `/hub` (dirette di Twitch e Kick, sezione iYokai, ricerca,
preferiti, il proprio canale e il consenso), `/hub/guarda/<piattaforma>/<canale>` (lettore ufficiale e chat, Twitch con
`parent` = dominio del pannello) e `/hub/griglia` (4 canali, mai più di 6, audio su uno). Serve aver fatto l'accesso.
Solo queste pagine hanno una CSP con `frame-src` (`web_panel_logic.CSP_HUB`). Le operazioni stanno in `hub_streamer_servizio`.
Funzioni coperte: SPEC D.13 (#108, D158)
Dipende da: core/app/hub_streamer_servizio.py, core/pannello/web_panel_logic.py
"""

from __future__ import annotations

from urllib.parse import urlencode

from aiohttp import web

from core import hub_streamer_logic as h
from core import hub_streamer_servizio as servizio
from core.i18n import t
from core.repositories.hub_streamer_repo import hub_streamer_repo
from core.web_panel_lingua import lingua_di
from core.web_panel_logic import LimiteFrequenza

# codice dell'esito -> (chiave del testo, è un errore)
ESITI = {
    "preferito": ("pw_hub_ok_preferito", False),
    "tolto": ("pw_hub_ok_tolto", False),
    "pieno": ("pw_hub_err_preferiti_pieni", True),
    "dati": ("pw_hub_err_dati", True),
    "collegato": ("pw_hub_ok_collegato", False),
    "scollegato": ("pw_hub_ok_scollegato", False),
    "non_trovato": ("pw_hub_err_non_trovato", True),
    "non_raggiungibile": ("pw_hub_err_non_raggiungibile", True),
    "salvato": ("pw_hub_ok_salvato", False),
    "prova": ("pw_hub_ok_prova", False),
    "codice_assente": ("pw_hub_err_codice_assente", True),
    "kick_scaduto": ("pw_hub_err_kick_scaduto", True),
    "kick_nessuna": ("pw_hub_err_kick_nessuna", True),
    "troppi_tentativi": ("pw_hub_err_troppi_tentativi_kick", True),
    "ricerca_lenta": ("pw_hub_err_ricerca_lenta", True),
}


def _coppie_griglia(valori: list[str]) -> list[tuple[str, str]]:
    coppie = []
    for v in valori[: h.MAX_GRIGLIA * 3]:
        piattaforma, _, canale = v.partition(":")
        coppie.append((piattaforma, canale))
    return h.griglia_valida(coppie)


def registra_rotte(app: web.Application, *, pagina, errore, scrittura, chiave_utente, url_pannello: str) -> None:  # noqa: C901 (contiene le rotte: ognuna è una funzione a sé)
    """`pagina`, `errore`, `scrittura`: gli aiuti di `build_app`. `url_pannello`: l'indirizzo pubblico del pannello."""
    dominio = servizio.dominio_pannello(url_pannello)
    limite_cerca = LimiteFrequenza(1, 2)

    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    def _msg(codice: str, lingua: str, **valori) -> dict:
        if codice in ESITI:
            chiave, errore_ = ESITI[codice]
            return {"messaggio": t(chiave, lingua, **valori), "errore": errore_}
        return {}

    async def hub(request: web.Request) -> web.Response:
        utente = request[chiave_utente]
        lingua = lingua_di(request)
        piattaforma = request.query.get("p", h.TWITCH)
        if piattaforma not in h.PIATTAFORME:
            piattaforma = h.TWITCH
        categoria = request.query.get("categoria", "")
        categoria = categoria if servizio._id_categoria(categoria) else ""
        try:
            numero = max(1, min(5, int(request.query.get("pagina", "1"))))
        except ValueError:
            numero = 1
        testo_cerca = request.query.get("q", "")
        extra = _msg(request.query.get("esito", ""), lingua)
        risultati = None
        if testo_cerca:
            if not limite_cerca.consenti(str(utente)):
                extra = _msg("ricerca_lenta", lingua)
            else:
                dati = await servizio.cerca(testo_cerca)
                if dati is not None and "errore" in dati:
                    extra = _msg("dati", lingua)
                else:
                    risultati = [] if dati is None else dati["risultati"]
        elenco = None if risultati is not None else await servizio.elenco(piattaforma, categoria, numero)
        non_disponibile = risultati is None and (elenco is None or "errore" in elenco)
        if non_disponibile and not extra:
            extra = {"messaggio": t("pw_hub_non_disponibile", lingua, s_piattaforma=piattaforma.capitalize()), "errore": True}
        categorie = await servizio.categorie(piattaforma)
        preferiti = (await servizio.preferiti(utente))["preferiti"]
        mio = await hub_streamer_repo.canali_della_persona(utente)
        kick_attesa = None if "kick" in mio else await servizio.richiesta_kick(utente)
        return pagina(
            request, "hub.html", piattaforma=piattaforma, categoria=categoria, numero=numero, testo_cerca=testo_cerca,
            elenco=None if non_disponibile or elenco is None else elenco, risultati=risultati,
            categorie=(categorie or {}).get("categorie", []), preferiti=preferiti,
            ids_preferiti={(p["piattaforma"], p["canale"]) for p in preferiti}, mio=mio, kick_attesa=kick_attesa, **extra,
        )

    async def preferiti(request: web.Request) -> web.Response:
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        utente = request[chiave_utente]
        piattaforma, canale = str(form.get("piattaforma", "")), str(form.get("canale", ""))
        if form.get("azione") == "togli":
            esito = "tolto" if await servizio.togli_preferito(utente, piattaforma, canale) else "dati"
        else:
            esito = {"ok": "preferito", "gia": "preferito", "pieno": "pieno"}.get(
                await servizio.aggiungi_preferito(utente, piattaforma, canale), "dati"
            )
        ritorno = piattaforma if piattaforma in h.PIATTAFORME else h.TWITCH
        return vai(f"/hub?{urlencode({'p': ritorno, 'esito': esito})}")

    async def canale(request: web.Request) -> web.Response:
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        utente = request[chiave_utente]
        azione = str(form.get("azione", ""))
        if azione == "kick_collega":
            esito = {"prova": "prova", "non_trovato": "non_trovato", "non_raggiungibile": "non_raggiungibile", "troppi_tentativi": "troppi_tentativi"}.get(
                await servizio.collega_kick(utente, str(form.get("canale", ""))[:100]), "dati"
            )
        elif azione == "kick_verifica":
            esito = {"ok": "collegato", "codice_assente": "codice_assente", "scaduto": "kick_scaduto", "nessuna_richiesta": "kick_nessuna",
                     "non_raggiungibile": "non_raggiungibile", "troppi_tentativi": "troppi_tentativi"}.get(await servizio.verifica_kick(utente), "dati")
        elif azione == "kick_scollega":
            await hub_streamer_repo.scollega_kick(utente)
            esito = "scollegato"
        elif azione in ("mostra_si", "mostra_no"):
            piattaforma = str(form.get("piattaforma", ""))
            esito = "salvato" if await servizio.imposta_mostra(utente, piattaforma, azione == "mostra_si") else "dati"
        else:
            esito = "dati"
        return vai(f"/hub?{urlencode({'p': 'kick' if azione.startswith('kick') else 'twitch', 'esito': esito})}")

    async def guarda(request: web.Request) -> web.Response:
        piattaforma = request.match_info["piattaforma"]
        valido = h.canale_valido(piattaforma, request.match_info["canale"])
        if valido is None:
            return errore(request, 404, "pw_hub_titolo", "pw_hub_err_dati")
        return pagina(
            request, "hub_guarda.html", piattaforma=piattaforma, canale=valido,
            **servizio.indirizzi_lettore(piattaforma, valido, dominio),
            griglia=f"/hub/griglia?{urlencode({'c': f'{piattaforma}:{valido}'})}",
        )

    async def griglia(request: web.Request) -> web.Response:
        coppie = _coppie_griglia(request.query.getall("c", []))
        try:
            audio = int(request.query.get("audio", "0"))
        except ValueError:
            audio = 0
        audio = audio if 0 <= audio < len(coppie) else 0
        nuovo = request.query.get("n", "").strip()
        aggiungi = f"{request.query.get('p', '')}:{nuovo}" if nuovo else ""
        if aggiungi:
            coppie = _coppie_griglia(request.query.getall("c", []) + [aggiungi])
        pieno = len(coppie) >= h.MAX_GRIGLIA
        celle = []
        for i, (p, c) in enumerate(coppie):
            indirizzi = servizio.indirizzi_lettore(p, c, dominio)
            lettore = indirizzi["lettore"].replace("muted=false", "muted=" + ("false" if i == audio else "true"))
            if p == h.KICK:
                lettore += "" if i == audio else "?muted=true"
            altri = [f"{pp}:{cc}" for j, (pp, cc) in enumerate(coppie) if j != i]
            celle.append({
                "piattaforma": p, "canale": c, "lettore": lettore, "apri": indirizzi["apri"], "audio": i == audio,
                "con_audio": "/hub/griglia?" + urlencode([("c", f"{pp}:{cc}") for pp, cc in coppie] + [("audio", i)]),
                "senza": "/hub/griglia?" + urlencode([("c", x) for x in altri]),
            })
        return pagina(request, "hub_griglia.html", celle=celle, colonne=2 if len(celle) <= 4 else 3, pieno=pieno, massimo=h.MAX_GRIGLIA)

    app.router.add_get("/hub", hub)
    app.router.add_post("/hub/preferiti", preferiti)
    app.router.add_post("/hub/canale", canale)
    app.router.add_get(r"/hub/guarda/{piattaforma:twitch|kick}/{canale:[A-Za-z0-9_\-]{1,50}}", guarda)
    app.router.add_get("/hub/griglia", griglia)


__all__ = ["registra_rotte"]
