"""
core/pannello/web_panel_nsfw_eta.py
===================================
La pagina `/nsfw-eta` (D195, #94): dopo l'accesso con Discord la persona scrive la data di nascita e conferma che è vera.
Si fa una volta sola e non si cambia più; chi risulta minorenne è bloccato. Il modulo ha la protezione CSRF e un limite di
richieste per persona e per indirizzo. Le operazioni stanno in `core/nsfw/nsfw_eta.py` (le usa anche il bot).
Con un fornitore attivo (D204) la pagina offre anche la verifica con selfie: `POST /nsfw-eta/verifica` apre la sessione e manda
la persona al fornitore, `GET /nsfw-eta/ritorno` è dove torna, `POST /api/nsfw-eta/webhook/{fornitore}` è il webhook firmato.
L'invito di iYokai NSFW si vede solo qui e solo a chi ha superato la verifica (NF-20): un link per ogni server che gestisce.
Funzioni coperte: SPEC §16.10 (NF-20, NF-23, D195, D204)
Dipende da: core/nsfw/nsfw_eta.py, core/nsfw/nsfw_bot.py, core/verifica/verifica_eta.py
"""

from __future__ import annotations

import asyncio

from aiohttp import web

from core import bot_info, nsfw_bot
from core import nsfw_eta as eta
from core import verifica_eta as ve
from core.i18n import t
from core.web_panel_lingua import lingua_di
from core.web_panel_logic import LimiteFrequenza

# codice dell'esito -> (chiave del testo, è un errore)
ESITI = {
    "ok": ("pw_nsfw_eta_ok", False),
    "minorenne": ("pw_nsfw_eta_minorenne", True),
    "gia": ("pw_nsfw_eta_gia", True),
    "data": ("pw_nsfw_eta_data_non_valida", True),
    "conferma": ("pw_nsfw_eta_senza_conferma", True),
}
_DA_ESITO = {
    eta.MAGGIORENNE: "ok", eta.MINORENNE: "minorenne", eta.GIA_DICHIARATA: "gia",
    eta.DATA_NON_VALIDA: "data", eta.SENZA_CONFERMA: "conferma",
}
# esito della verifica col selfie -> (chiave del testo, è un errore)
ESITI.update({
    "v_verificata": ("pw_nsfw_eta_v_verificata", False),
    "v_minorenne": ("pw_nsfw_eta_v_minorenne", True),
    "v_attesa": ("pw_nsfw_eta_v_attesa", False),
    "v_non_conclusa": ("pw_nsfw_eta_v_non_conclusa", True),
    "v_scaduta": ("pw_nsfw_eta_v_scaduta", True),
    "v_bloccato": ("pw_nsfw_eta_v_bloccato", True),
    "v_gia": ("pw_nsfw_eta_v_gia", False),
    "v_troppe": ("pw_nsfw_eta_v_troppe", True),
    "v_errore": ("pw_nsfw_eta_v_errore", True),
    "v_spenta": ("pw_nsfw_eta_v_spenta", True),
})
_DA_VERIFICA = {
    ve.VERIFICATA: "v_verificata", ve.MINORENNE: "v_minorenne", ve.ATTESA: "v_attesa", ve.NON_CONCLUSA: "v_non_conclusa",
    ve.SCADUTA: "v_scaduta", ve.BLOCCATO: "v_bloccato", ve.GIA: "v_gia", ve.TROPPE: "v_troppe", ve.ERRORE: "v_errore",
    ve.SPENTA: "v_spenta", ve.SENZA_INDIRIZZO: "v_spenta",
}
CAMPO_DATA = "nascita"
CAMPO_CONFERMA = "conferma_vera"
MAX_SERVER_INVITO = 100  # righe nella pagina


def registra_rotte(app: web.Application, *, pagina, errore, scrittura, chiave_utente, ip, imposta_ritorno, server_gestibili) -> None:
    limite_persona = LimiteFrequenza(10, 3600)
    limite_ip = LimiteFrequenza(30, 3600)

    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    async def inviti(utente: int, stato: str) -> list[tuple[str, str | None]]:
        """(nome del server, link; None = il bot c'è già). Vuoto finché l'età non è verificata o se il bot è spento."""
        client = nsfw_bot.client_nsfw() if stato == eta.OK else None
        if client is None or not client.application_id:
            return []
        presenti = {g.id for g in client.guilds}
        return [
            (g.name, None if g.id in presenti else bot_info.url_invito_nsfw(client.application_id, g.id))
            for g in (await server_gestibili(utente))[:MAX_SERVER_INVITO]
        ]

    async def mostra(request: web.Request) -> web.Response:
        utente = request.get(chiave_utente)
        if utente is None:  # dopo l'accesso si torna qui
            risposta = vai("/accedi")
            imposta_ritorno(risposta, eta.PERCORSO_PAGINA)
            return risposta
        stato = await eta.stato_di(utente)
        extra = {}
        voce = ESITI.get(request.query.get("esito", ""))
        if voce:
            extra = {"messaggio": t(voce[0], lingua_di(request)), "errore": voce[1]}
        return pagina(request, "nsfw_eta.html", stato=stato, puo_verificare=await ve.puo_verificare(utente, stato),
                      campo_data=CAMPO_DATA, campo_conferma=CAMPO_CONFERMA,
                      inviti=await inviti(utente, stato), **extra)

    async def invia(request: web.Request) -> web.Response:
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        utente = request[chiave_utente]
        if not limite_persona.consenti(f"u:{utente}") or not limite_ip.consenti(f"i:{ip(request)}"):
            return errore(request, 429, "pw_err_troppe_richieste", "pw_err_aspetta_un_minuto_e_riprova")
        esito = await eta.dichiara(utente, str(form.get(CAMPO_DATA, ""))[:20], form.get(CAMPO_CONFERMA) is not None)
        return vai(f"{eta.PERCORSO_PAGINA}?esito={_DA_ESITO[esito]}")

    limite_verifica = LimiteFrequenza(10, 3600)
    limite_webhook = LimiteFrequenza(120, 60)

    async def avvia_verifica(request: web.Request) -> web.Response:
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        utente = request[chiave_utente]
        if not limite_verifica.consenti(f"u:{utente}") or not limite_ip.consenti(f"i:{ip(request)}"):
            return errore(request, 429, "pw_err_troppe_richieste", "pw_err_aspetta_un_minuto_e_riprova")
        codice, indirizzo = await ve.avvia(utente, lingua_di(request))
        if indirizzo:
            return vai(indirizzo)  # sempre un indirizzo del fornitore (controllato dall'adattatore)
        return vai(f"{eta.PERCORSO_PAGINA}?esito={_DA_VERIFICA.get(codice, 'v_errore')}")

    async def ritorno(request: web.Request) -> web.Response:
        utente = request[chiave_utente]
        if not limite_verifica.consenti(f"r:{utente}"):
            return errore(request, 429, "pw_err_troppe_richieste", "pw_err_aspetta_un_minuto_e_riprova")
        codice = await ve.chiudi_da_ritorno(utente, request.query.get("s", ""))
        return vai(f"{eta.PERCORSO_PAGINA}?esito={_DA_VERIFICA.get(codice, 'v_errore')}")

    async def webhook(request: web.Request) -> web.Response:
        if not limite_webhook.consenti(f"i:{ip(request)}"):
            return web.Response(status=429)
        if (request.content_length or 0) > ve.LUNGHEZZA_MASSIMA_CORPO:
            return web.Response(status=413)
        corpo = await ve.leggi_con_tetto(request.content, ve.LUNGHEZZA_MASSIMA_CORPO)
        if corpo is None:
            return web.Response(status=413)
        try:
            stato = await asyncio.wait_for(
                ve.chiudi_da_webhook(request.match_info["fornitore"], corpo, request.headers), timeout=20,
            )
        except asyncio.TimeoutError:
            stato = 503  # il fornitore ritenta
        return web.Response(status=stato)

    app.router.add_get(eta.PERCORSO_PAGINA, mostra)
    app.router.add_post(eta.PERCORSO_PAGINA + "/verifica", avvia_verifica)
    app.router.add_get(ve.PERCORSO_RITORNO, ritorno)
    app.router.add_post(ve.PERCORSO_WEBHOOK, webhook)
    app.router.add_post(eta.PERCORSO_PAGINA, invia)
