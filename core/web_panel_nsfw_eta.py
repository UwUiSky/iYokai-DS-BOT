"""
core/web_panel_nsfw_eta.py
==========================
La pagina `/nsfw-eta` (D195, #94): dopo l'accesso con Discord la persona scrive la data di nascita e conferma che è vera.
Si fa una volta sola e non si cambia più; chi risulta minorenne è bloccato. Il modulo ha la protezione CSRF e un limite di
richieste per persona e per indirizzo. Le operazioni stanno in `core/nsfw_eta.py` (le usa anche il bot).
Funzioni coperte: SPEC §16.10 (NF-23, D195)
Dipende da: core/nsfw_eta.py
"""

from __future__ import annotations

from aiohttp import web

from core import nsfw_eta as eta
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
CAMPO_DATA = "nascita"
CAMPO_CONFERMA = "conferma_vera"


def registra_rotte(app: web.Application, *, pagina, errore, scrittura, chiave_utente, ip, imposta_ritorno) -> None:
    limite_persona = LimiteFrequenza(10, 3600)
    limite_ip = LimiteFrequenza(30, 3600)

    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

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
        return pagina(request, "nsfw_eta.html", stato=stato, campo_data=CAMPO_DATA, campo_conferma=CAMPO_CONFERMA, **extra)

    async def invia(request: web.Request) -> web.Response:
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        utente = request[chiave_utente]
        if not limite_persona.consenti(f"u:{utente}") or not limite_ip.consenti(f"i:{ip(request)}"):
            return errore(request, 429, "pw_err_troppe_richieste", "pw_err_aspetta_un_minuto_e_riprova")
        esito = await eta.dichiara(utente, str(form.get(CAMPO_DATA, ""))[:20], form.get(CAMPO_CONFERMA) is not None)
        return vai(f"{eta.PERCORSO_PAGINA}?esito={_DA_ESITO[esito]}")

    app.router.add_get(eta.PERCORSO_PAGINA, mostra)
    app.router.add_post(eta.PERCORSO_PAGINA, invia)
