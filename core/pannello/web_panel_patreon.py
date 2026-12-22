"""
core/pannello/web_panel_patreon.py
==================================
Pagina personale «Premium» del pannello (`/premium`) con i pulsanti «Collega Patreon» e «Scollega» (CFG-036, #122).
Il collegamento passa da `core/web/patreon_service.py` (stato monouso di 10 minuti, token cifrati); il ritorno da Patreon
lo riceve il piccolo server di `core/web/patreon_server.py`, che rimanda qui con `?patreon=ok`. Ogni POST ha il CSRF.
Senza le chiavi di Patreon le rotte non esistono: stessa 404 di una pagina inventata.
Funzioni coperte: CFG-036
Dipende da: core/web/patreon_service.py, core/comandi/piani.py
"""

from __future__ import annotations

from aiohttp import web

from core import patreon_service, piani, web_panel_logic as regole
from core.i18n import t
from core.web_panel_lingua import lingua_di

# codice nell'URL -> chiave del messaggio (la pagina lo mostra nella lingua di chi guarda)
ESITI = {codice: f"pw_patreon_{codice}" for codice in ("ok", "scollegato", "spostato", "annullato", "scaduto")}


def _nome_livello(livello: str, lingua: str) -> str:
    """Il nome del livello: «gratuito» si traduce, Premium, Ultra e VIP sono nomi propri."""
    nome = piani.ETICHETTE.get(livello, "")
    return t("pw_livello_gratuito", lingua) if livello == piani.GRATUITO else nome


def registra_rotte(app: web.Application, *, pagina, errore, scrittura, chiave_utente, chiave_token) -> None:
    if not patreon_service.acceso():
        return
    limite = regole.LimiteFrequenza(10, 60)  # per persona: ogni collegamento scrive nel database

    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    def spento() -> None:
        if not patreon_service.acceso():  # le chiavi possono sparire dopo l'avvio
            raise web.HTTPNotFound()

    async def mostra(request: web.Request) -> web.StreamResponse:
        spento()
        utente = request.get(chiave_utente)
        if utente is None:
            return vai("/accedi")
        return pagina(
            request, "premium_utente.html", collegato=await patreon_service.collegato(utente),
            livello=_nome_livello(await piani.livello_utente(utente), lingua_di(request)),
            da_confermare=await patreon_service.spostamento_in_attesa(utente),
            esito=t(ESITI[request.query.get("patreon", "")], lingua_di(request)) if request.query.get("patreon", "") in ESITI else "",
        )

    async def collega(request: web.Request) -> web.StreamResponse:
        spento()
        utente = request.get(chiave_utente)
        if utente is None:
            return vai("/accedi")
        _, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        if not limite.consenti(f"patreon:{utente}"):
            return errore(request, 429, "pw_err_troppi_tentativi", "pw_err_aspetta_un_minuto_e_riprova")
        return vai(patreon_service.url_collegamento(await patreon_service.crea_stato(utente, regole.impronta(request[chiave_token]))))

    async def scollega(request: web.Request) -> web.StreamResponse:
        spento()
        utente = request.get(chiave_utente)
        if utente is None:
            return vai("/accedi")
        _, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        await patreon_service.scollega(utente)
        return vai("/premium?patreon=scollegato")

    async def sposta(request: web.Request) -> web.StreamResponse:
        """La conferma (o il rifiuto) dello spostamento di un Patreon già collegato a un'altra persona: solo di chi l'ha chiesto."""
        spento()
        utente = request.get(chiave_utente)
        if utente is None:
            return vai("/accedi")
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        conferma = form.get("azione") == "conferma"
        fatto = await patreon_service.conferma_spostamento(utente, conferma)
        return vai("/premium?patreon=" + (("spostato" if conferma else "annullato") if fatto else "scaduto"))

    app.router.add_get("/premium", mostra)
    app.router.add_post("/premium/patreon/collega", collega)
    app.router.add_post("/premium/patreon/scollega", scollega)
    app.router.add_post("/premium/patreon/sposta", sposta)
