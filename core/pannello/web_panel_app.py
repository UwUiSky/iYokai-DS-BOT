"""
core/pannello/web_panel_app.py
==============================
L'app web di iYokai: si apre dal browser e si aggiunge alla schermata Home (iPhone, Android, PC), senza negozi di app. Pagine `/app`
(inizio e come installarla), `/app/avvisi` (gli avvisi personali e le notifiche del dispositivo), `/app/clip` e `/app/tornei`; le
dirette sono in `/hub`. Stesse funzioni dell'app Android, dagli stessi punti (D16). Solo queste pagine hanno lo script `app.js`.
Funzioni coperte: SPEC D.21 (D230)
Dipende da: core/app/web_push.py, core/anticheat/iyokai_ac_servizio.py, core/anticheat/ac_dettagli_servizio.py
"""

from __future__ import annotations

import json

from aiohttp import web

from core import ac_dettagli_servizio as dettagli
from core import iyokai_ac_servizio as tornei_servizio
from core import web_push, web_push_logic
from core.desktop_eventi import evento_visibile
from core.desktop_logic import link_messaggio
from core.i18n import t
from core.iyokai_ac_logic import ErroreAC
from core.repositories.clip_repo import clip_repo
from core.repositories.desktop_repo import desktop_repo
from core.repositories.tornei_repo import tornei_repo
from core.repositories.web_push_repo import MAX_ISCRIZIONI, web_push_repo
from core.web_panel_lingua import lingua_di

MAX_AVVISI = 50
MAX_CLIP = 50

MANIFESTO = json.dumps({
    "id": "/app", "name": "iYokai", "short_name": "iYokai", "start_url": "/app", "scope": "/", "display": "standalone",
    "background_color": "#07070b", "theme_color": "#07070b",
    "icons": [
        {"src": f"/static/icona-{lato}.png", "sizes": f"{lato}x{lato}", "type": "image/png", "purpose": scopo}
        for lato in (192, 512) for scopo in ("any", "maskable")
    ],
}).encode()

# codice nell'indirizzo -> (chiave del testo, è un errore): mai un testo scelto da chi scrive l'indirizzo
ESITI = {
    "iscritto": ("ac_iscritto", False), "consenso": ("pw_app_tornei_ok_consenso", False), "revocato": ("ac_revocato", False),
    "menzioni": ("pw_app_ok_salvato", False), "errore": ("pw_app_err", True),
    "ac_torneo_sovrapposto": ("pw_tornei_err_sovrapposto", True),
    **{c: (c, True) for c in (
        "ac_troppi_tentativi", "ac_codice_non_valido", "ac_escluso", "ac_hardware_bannato", "ac_torneo_pieno", "ac_torneo_non_aperto", "ac_non_iscritto",
        "ac_informativa_cambiata", "ac_nessun_consenso", "ac_piattaforma_non_ammessa",
    )},
}


def registra_rotte(app: web.Application, *, bot, pagina, errore, scrittura, chiave_utente, impronta_sessione, ip, script_sw: bytes) -> None:  # noqa: C901 (contiene le rotte: ognuna è una funzione a sé)
    """`pagina`, `errore`, `scrittura`, `ip`: gli aiuti di `build_app`. `impronta_sessione(request)`: la sessione che usa il dispositivo."""

    def vai(percorso: str, esito: str) -> web.Response:
        return web.Response(status=302, headers={"Location": f"{percorso}?esito={esito if esito in ESITI else 'errore'}"})

    def mostra(request: web.Request, modello: str, **dati) -> web.Response:
        chiave, sbagliato = ESITI.get(request.query.get("esito", ""), (None, False))
        messaggio = {"messaggio": t(chiave, lingua_di(request)), "errore": sbagliato} if chiave else {}
        return pagina(request, modello, **messaggio, **dati)

    async def manifesto(_request: web.Request) -> web.Response:
        return web.Response(body=MANIFESTO, content_type="application/manifest+json", headers={"Cache-Control": "max-age=3600"})

    async def lavoratore(_request: web.Request) -> web.Response:
        """Lo script che riceve le notifiche: sta alla radice perché vale per tutto il sito."""
        return web.Response(body=script_sw, content_type="text/javascript", headers={"Cache-Control": "no-cache"})

    async def inizio(request: web.Request) -> web.Response:
        return mostra(request, "app_inizio.html")

    # ------------------------------------------------------------ avvisi e notifiche
    async def avvisi(request: web.Request) -> web.Response:
        utente = request[chiave_utente]
        righe = [r for r in await desktop_repo.eventi(utente, limite=MAX_AVVISI) if evento_visibile(bot, utente, r)]
        elenco = [
            {**dict(r), "link": link_messaggio(r["guild_id"], r["channel_id"], r["message_id"]) if r["message_id"] else None}
            for r in reversed(righe)
        ]
        return mostra(
            request, "app_avvisi.html", avvisi=elenco, menzioni=(await desktop_repo.preferenze(utente)).menzioni,
            chiave_push=web_push.chiave_pubblica() if web_push.acceso() else "", massimo=MAX_ISCRIZIONI,
        )

    async def menzioni(request: web.Request) -> web.Response:
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        await desktop_repo.imposta_menzioni(request[chiave_utente], form.get("acceso") == "1")
        return vai("/app/avvisi", "menzioni")

    async def notifiche(request: web.Request) -> web.Response:
        """La chiama `app.js`: salva, rinnova o toglie questo dispositivo. Risponde senza corpo."""
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return web.Response(status=rifiuto.status)
        utente, indirizzo = request[chiave_utente], form.get("indirizzo")
        if not web_push_logic.indirizzo_valido(indirizzo):
            return web.Response(status=400)
        if form.get("azione") == "togli":
            await web_push_repo.togli(utente, indirizzo)
            return web.Response(status=204)
        chiave, segreto = form.get("chiave"), form.get("segreto")
        if not web_push.acceso() or not web_push_logic.iscrizione_valida(indirizzo, chiave, segreto):
            return web.Response(status=400)
        await web_push_repo.salva(utente, indirizzo, chiave, segreto, impronta_sessione(request))
        return web.Response(status=204)

    # ------------------------------------------------------------ clip
    async def clip(request: web.Request) -> web.Response:
        return mostra(request, "app_clip.html", clip=await clip_repo.elenco_utente(request[chiave_utente], MAX_CLIP))

    # ------------------------------------------------------------ tornei (il solo modulo `tornei`, come sull'app Android: D193)
    async def _torneo(utente: int, riga, match_id: int | None) -> dict:
        partita = None
        if match_id is not None:
            try:
                partita = await dettagli.dettagli_match(bot, utente, match_id)
            except ErroreAC:
                partita = None  # chiusa nel frattempo
        return {"riga": riga, "consenso": await tornei_servizio.stato_consenso(utente, riga),
                "dichiarazione": tornei_servizio.dichiarazione(riga), "partita": partita}

    async def tornei(request: web.Request) -> web.Response:
        utente = request[chiave_utente]
        attivi = {m["torneo_id"]: m["id"] for m in await tornei_repo.match_attivi_della_persona(utente)}
        elenco = [await _torneo(utente, r, attivi.get(r["id"])) for r in await tornei_repo.tornei_della_persona(utente)]
        return mostra(request, "app_tornei.html", tornei=elenco, esclusi=await tornei_repo.esclusioni_persona(utente))

    async def codice(request: web.Request) -> web.Response:
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        try:
            await tornei_servizio.entra_con_codice(request[chiave_utente], str(form.get("codice", ""))[:40], ip(request))
        except ErroreAC as e:
            return vai("/app/tornei", e.chiave)
        return vai("/app/tornei", "iscritto")

    def _id_torneo(request: web.Request) -> int:
        return int(request.match_info["torneo"])  # la rotta ammette solo cifre

    async def consenso(request: web.Request) -> web.Response:
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        utente, torneo_id = request[chiave_utente], _id_torneo(request)
        if form.get("azione") == "revoca":
            tolto = await tornei_servizio.revoca_consenso(utente, torneo_id)
            return vai("/app/tornei", "revocato" if tolto else "ac_nessun_consenso")
        try:
            await tornei_servizio.accetta_consenso(utente, torneo_id, str(form.get("versione", ""))[:80], False)
        except ErroreAC as e:
            return vai("/app/tornei", e.chiave)
        return vai("/app/tornei", "consenso")

    async def classifica(request: web.Request) -> web.Response:
        utente, torneo_id = request[chiave_utente], _id_torneo(request)
        torneo = await tornei_repo.torneo(torneo_id)
        if torneo is None or not (await tornei_repo.e_iscritto(torneo_id, utente) or torneo["organizzatore_id"] == utente):
            return errore(request, 404, "pw_err_accesso_negato", "pw_err_questa_pagina_non_e_disponibile")
        dati = await dettagli.classifica_con_nomi(bot, torneo)
        return mostra(request, "app_classifica.html", torneo=torneo, righe=dati["righe"])

    app.router.add_get("/manifest.webmanifest", manifesto)
    app.router.add_get("/sw.js", lavoratore)
    app.router.add_get("/app", inizio)
    app.router.add_get("/app/avvisi", avvisi)
    app.router.add_post("/app/avvisi/menzioni", menzioni)
    app.router.add_post("/app/notifiche", notifiche)
    app.router.add_get("/app/clip", clip)
    app.router.add_get("/app/tornei", tornei)
    app.router.add_post("/app/tornei/codice", codice)
    app.router.add_post(r"/app/tornei/{torneo:\d{1,9}}/consenso", consenso)
    app.router.add_get(r"/app/tornei/{torneo:\d{1,9}}/classifica", classifica)
