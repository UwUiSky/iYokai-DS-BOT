"""
core/iyokai_ac_api.py
=====================
Le rotte `/api/ac/` del programma iYokai AC (D164). Usano il token del dispositivo di iYokai Desktop (stesso accoppiamento,
stessi limiti di corpo): chi manda è sempre la persona del token. Tutto passa da `core/iyokai_ac_servizio.py`.
Funzioni coperte: SPEC D.16 (#108)
Dipende da: core/iyokai_ac_servizio.py, core/desktop_api.py (le registra)
"""

from __future__ import annotations

import asyncio
import json

from aiohttp import web

from core import iyokai_ac_servizio as servizio
from core import tornei_punteggi_servizio as punteggi
from core.i18n import lingua_risposta, t
from core import iyokai_ac_logic as logica
from core.iyokai_ac_logic import ErroreAC
from core.repositories.tornei_repo import tornei_repo as repo
from core.web_panel_logic import LimiteFrequenza


def registra(app: web.Application, *, bot, protetta, chiave_utente, corpo_json, json_ris, errore, ip) -> None:
    limite_verdetto = LimiteFrequenza(12, 60)  # il programma manda un verdetto ogni 30 secondi circa
    limite_consenso = LimiteFrequenza(20, 60)
    limite_lettura = LimiteFrequenza(30, 60)

    def _errore_ac(e: ErroreAC) -> web.Response:
        stato = 404 if e.chiave in ("ac_torneo_sconosciuto", "ac_match_sconosciuto") else 409 if e.chiave in (
            "ac_match_non_attivo", "ac_consenso_mancante", "ac_informativa_cambiata", "ac_risultato_gia_chiuso", "ac_niente_da_confermare",
            "ac_niente_da_contestare", "ac_match_stato") else 400
        return errore(stato, e.chiave)

    async def tornei(request: web.Request) -> web.Response:
        utente = request[chiave_utente]
        if not limite_lettura.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        attivi = {m["torneo_id"]: m["id"] for m in await repo.match_attivi_della_persona(utente)}
        elenco = []
        for riga in await repo.tornei_della_persona(utente):
            elenco.append({
                "id": riga["id"], "nome": riga["nome"], "gioco": riga["gioco"], "regole": riga["regole"],
                "consenso": {m: await servizio.stato_consenso(utente, riga, m) for m in logica.MODULI}, "match_attivo": attivi.get(riga["id"]),
                "dichiarazione": servizio.dichiarazione(riga),
            })
        return json_ris({"tornei": elenco})

    async def consenso(request: web.Request) -> web.Response:
        utente = request[chiave_utente]
        if not limite_consenso.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        dati = await corpo_json(request)
        if dati is None or isinstance(dati.get("torneo"), bool) or not isinstance(dati.get("torneo"), int) \
                or not isinstance(dati.get("versione"), str) or not isinstance(dati.get("invio_partner", False), bool):
            return errore(400, "dati_non_validi")
        try:
            esito = await servizio.accetta_consenso(
                utente, dati["torneo"], dati["versione"], dati.get("invio_partner", False),
                modulo=dati.get("modulo", logica.MODULO_ANTICHEAT), durata_minuti=dati.get("durata_minuti", logica.DURATA_PREDEFINITA))
        except ErroreAC as e:
            return _errore_ac(e)
        return json_ris({"cosa": esito["cosa"], "scade_il": esito["scade_il"].isoformat()})

    async def revoca(request: web.Request) -> web.Response:
        utente = request[chiave_utente]
        if not limite_consenso.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        try:
            torneo_id = int(request.match_info["torneo"])
        except ValueError:
            return errore(400, "dati_non_validi")
        modulo = request.query.get("modulo", logica.MODULO_ANTICHEAT)
        if modulo not in logica.MODULI:
            return errore(400, "dati_non_validi")
        return json_ris({"revocato": await servizio.revoca_consenso(utente, torneo_id, modulo)})

    async def codice(request: web.Request) -> web.Response:
        """Il codice del torneo dato al briefing: iscrive e restituisce i documenti di quel torneo."""
        utente = request[chiave_utente]
        dati = await corpo_json(request)
        if dati is None:
            return errore(413, "corpo_non_valido")
        try:
            esito = await servizio.entra_con_codice(utente, dati.get("codice"), ip(request))
        except ErroreAC as e:
            return errore(429 if e.chiave == "ac_troppi_tentativi" else 404, e.chiave)
        t_ = esito["torneo"]
        return json_ris({"torneo": {"id": t_["id"], "nome": t_["nome"], "gioco": t_["gioco"], "privato": t_["privato"]},
                         "dichiarazione": esito["dichiarazione"]})

    async def verdetto(request: web.Request) -> web.Response:
        utente = request[chiave_utente]
        if not limite_verdetto.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        dati = await corpo_json(request)
        if dati is None:
            return errore(413, "corpo_non_valido")
        try:
            esito = await servizio.registra_verdetto(utente, dati)
        except ErroreAC as e:
            return _errore_ac(e)
        if esito["esito"] == "sospetto":
            lingua = await lingua_risposta(None, utente)
            await servizio.avvisa_sospetto(bot, t("ac_avviso_owner", lingua, torneo=esito["torneo"]["nome"][:80],
                                                  match=esito["match"]["nome"][:80], utente=str(utente)))
        return json_ris({"esito": esito["esito"], "segnalato": any(r["stato"] == "in_coda" for r in esito["segnalazioni"])})

    limite_risultato = LimiteFrequenza(10, 60)

    async def _iscritto_al_torneo(utente: int, torneo_id: int) -> bool:
        return await repo.e_iscritto(torneo_id, utente)

    async def risultato(request: web.Request) -> web.Response:
        """Fine partita: `{match, fonte: "ufficiale", nome_fonte, payload, squadre}` oppure `{match, fonte: "capitano", punteggi, screenshot}`."""
        utente = request[chiave_utente]
        if not limite_risultato.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        dati = await corpo_json(request)
        if dati is None or isinstance(dati.get("match"), bool) or not isinstance(dati.get("match"), int):
            return errore(400, "dati_non_validi")
        try:
            if dati.get("fonte") == "ufficiale":
                riga = await punteggi.risultato_ufficiale(utente, dati["match"], str(dati.get("nome_fonte", "")), dati.get("payload"), dati.get("squadre"))
            else:
                riga = await punteggi.dichiara_risultato(utente, dati["match"], dati.get("punteggi"), str(dati.get("fonte", "")), dati.get("screenshot", ""))
        except ErroreAC as e:
            return _errore_ac(e)
        return json_ris({"stato": riga["stato"], "fonte": riga["fonte"]})

    async def risultato_azione(request: web.Request, azione: str) -> web.Response:
        """Conferma o contestazione (con `{motivo}`) di un risultato dichiarato dall'avversario."""
        utente = request[chiave_utente]
        if not limite_risultato.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        try:
            match_id = int(request.match_info["match"])
        except ValueError:
            return errore(400, "dati_non_validi")
        try:
            if azione == "conferma":
                await punteggi.conferma_risultato(utente, match_id)
            else:
                dati = await corpo_json(request)
                await punteggi.contesta_risultato(utente, match_id, (dati or {}).get("motivo", ""))
        except ErroreAC as e:
            return _errore_ac(e)
        return json_ris({"ok": True})

    async def _torneo_visibile(request: web.Request):
        """Il torneo se la persona è iscritta o lo organizza; per tutti gli altri la stessa 404."""
        utente = request[chiave_utente]
        try:
            torneo_id = int(request.match_info["torneo"])
        except ValueError:
            return None
        torneo = await repo.torneo(torneo_id)
        if torneo is None or not (await _iscritto_al_torneo(utente, torneo_id) or torneo["organizzatore_id"] == utente):
            return None
        return torneo

    async def classifica(request: web.Request) -> web.Response:
        if not limite_lettura.consenti(str(request[chiave_utente])):
            return errore(429, "troppe_richieste")
        torneo = await _torneo_visibile(request)
        if torneo is None:
            return errore(404, "ac_torneo_sconosciuto")
        return json_ris(await punteggi.classifica_torneo(torneo["id"]))

    async def diretta(request: web.Request) -> web.StreamResponse:
        """La classifica in tempo reale (SSE): un evento a ogni risultato valido, un battito ogni 25 secondi."""
        if not limite_lettura.consenti(str(request[chiave_utente])):
            return errore(429, "troppe_richieste")
        torneo = await _torneo_visibile(request)
        coda = punteggi.diretta.iscriviti(torneo["id"]) if torneo else None
        if torneo is None or coda is None:
            return errore(404 if torneo is None else 503, "ac_torneo_sconosciuto" if torneo is None else "troppe_connessioni")
        risposta = web.StreamResponse(headers={"Content-Type": "text/event-stream", "Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
        await risposta.prepare(request)
        try:
            await risposta.write(b"data: " + json.dumps(await punteggi.classifica_torneo(torneo["id"]), ensure_ascii=False).encode() + b"\n\n")
            while True:
                try:
                    dati = await asyncio.wait_for(coda.get(), timeout=25)
                    await risposta.write(b"data: " + json.dumps(dati, ensure_ascii=False).encode() + b"\n\n")
                except asyncio.TimeoutError:
                    await risposta.write(b": battito\n\n")
        except (ConnectionResetError, asyncio.CancelledError):
            pass
        finally:
            punteggi.diretta.togli(torneo["id"], coda)
        return risposta

    app.router.add_get("/api/ac/tornei", protetta(tornei))
    app.router.add_post("/api/ac/risultato", protetta(risultato))
    async def conferma(request: web.Request) -> web.Response:
        return await risultato_azione(request, "conferma")

    async def contesta(request: web.Request) -> web.Response:
        return await risultato_azione(request, "contesta")

    app.router.add_post("/api/ac/risultato/{match}/conferma", protetta(conferma))
    app.router.add_post("/api/ac/risultato/{match}/contesta", protetta(contesta))
    app.router.add_get("/api/ac/classifica/{torneo}", protetta(classifica))
    app.router.add_get("/api/ac/classifica/{torneo}/diretta", protetta(diretta))
    app.router.add_post("/api/ac/consenso", protetta(consenso))
    app.router.add_delete("/api/ac/consenso/{torneo}", protetta(revoca))
    app.router.add_post("/api/ac/verdetto", protetta(verdetto))
    app.router.add_post("/api/ac/codice", protetta(codice))
