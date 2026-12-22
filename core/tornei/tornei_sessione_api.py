"""
core/tornei/tornei_sessione_api.py
==================================
Rotte `/api/ac/sessione-reg/...` della registrazione cifrata dell'intera sessione (D197, TR1): avvio e ripresa, pezzi in catena, indirizzi di
caricamento, deposito sul nostro server, chiusura, stato e visione dei moderatori. Stessi limiti di corpo e di frequenza delle altre rotte AC.
Funzioni coperte: SPEC D.20 (TR1, #179)
Dipende da: core/tornei/tornei_sessione_servizio.py
"""

from __future__ import annotations

from aiohttp import web

from core import tornei_sessione_servizio as servizio
from core.iyokai_ac_logic import ErroreAC
from core.web_panel_logic import id_nel_percorso

STATI = {"ac_torneo_sconosciuto": 404, "ac_sessione_assente": 404, "ac_sessione_non_valida": 400, "ac_sessione_chiusa": 409,
         "ac_sessione_ordine": 409, "ac_sessione_catena": 409, "ac_sessione_firma": 403, "ac_sessione_tetto": 409,
         "ac_consenso_mancante": 409, "ac_destinazione_assente": 409}


def registra(app: web.Application, *, bot, protetta, chiave_utente, corpo_json, json_ris, errore, ip, limite, url_pannello: str = "") -> None:
    """`limite(n, secondi)` crea un limitatore di frequenza (lo stesso delle altre rotte AC)."""
    limite_pezzi, limite_visione, limite_deposito = limite(90, 60), limite(20, 60), limite(240, 60)

    def _ko(e: ErroreAC) -> web.Response:
        return errore(STATI.get(e.chiave, 400), e.chiave)

    def _post(funzione, nome: str):
        async def gestore(request: web.Request) -> web.Response:
            utente = request[chiave_utente]
            if not limite_pezzi.consenti(str(utente)):
                return errore(429, "troppe_richieste")
            dati = await corpo_json(request)
            if dati is None:
                return errore(413, "corpo_non_valido")
            try:
                return json_ris(await funzione(utente, dati))
            except ErroreAC as e:
                return _ko(e)

        return protetta(gestore)

    async def stato(request: web.Request) -> web.Response:
        utente = request[chiave_utente]
        if not limite_pezzi.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        torneo = id_nel_percorso(request.match_info["torneo"])
        if torneo is None:
            return errore(400, "dati_non_validi")
        riga = await servizio.stato(utente, torneo)
        return json_ris(riga) if riga else errore(404, "ac_sessione_assente")

    async def visione(request: web.Request) -> web.Response:
        utente = request[chiave_utente]
        if not limite_visione.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        dati = await corpo_json(request)
        if dati is None or any(isinstance(dati.get(k), bool) or not isinstance(dati.get(k), int) for k in ("torneo", "giocatore")):
            return errore(400, "dati_non_validi")
        try:
            return json_ris(await servizio.visione(bot, utente, dati["torneo"], dati["giocatore"], url_pannello))
        except ErroreAC as e:
            return _ko(e)

    async def _deposito(request: web.Request, azione: str):
        return await servizio.pezzo_del_token(request.match_info["token"], azione) if limite_deposito.consenti(ip(request)) else None

    async def deposito_scrivi(request: web.Request) -> web.Response:
        trovato = await _deposito(request, "put")
        if trovato is None:
            return errore(404, "ac_torneo_sconosciuto")  # la stessa 404 per token falso o scaduto
        esito = await servizio.scrivi_pezzo(*trovato, request.content.iter_chunked(262144), request.content_length)
        if esito == "ok":
            return json_ris({"ok": True})
        return errore(422 if esito == "impronta" else 400, "ac_impronta_diversa" if esito == "impronta" else "ac_peso_non_valido")

    async def deposito_leggi(request: web.Request) -> web.StreamResponse:
        trovato = await _deposito(request, "get")
        percorso = servizio.percorso_pezzo(trovato[0]["torneo_id"], trovato[0]["user_id"], trovato[1]["numero"]) if trovato else None
        if percorso is None or not percorso.is_file():
            return errore(404, "ac_torneo_sconosciuto")
        return web.FileResponse(percorso, headers={"Content-Type": "application/octet-stream", "X-Content-Type-Options": "nosniff",
                                                   "Content-Disposition": f'attachment; filename="sessione-{trovato[1]["numero"]}.bin"'})

    app.router.add_post("/api/ac/sessione-reg/avvia", _post(servizio.avvia, "avvia"))
    app.router.add_post("/api/ac/sessione-reg/pezzo", _post(servizio.registra_pezzo, "pezzo"))
    app.router.add_post("/api/ac/sessione-reg/destinazione", _post(servizio.destinazione, "destinazione"))
    app.router.add_post("/api/ac/sessione-reg/chiudi", _post(servizio.chiudi, "chiudi"))
    app.router.add_post("/api/ac/sessione-reg/visione", protetta(visione))
    app.router.add_get("/api/ac/sessione-reg/stato/{torneo}", protetta(stato))
    app.router.add_put("/api/ac/sessione-reg/deposito/{token}", deposito_scrivi)
    app.router.add_get("/api/ac/sessione-reg/deposito/{token}", deposito_leggi)
