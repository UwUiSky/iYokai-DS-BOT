"""
core/pannello/web_panel_clip.py
===============================
La pagina pubblica di una clip: `/clip/<codice>` (CL2, D159, #108). A ogni apertura legge il messaggio d'archivio e usa il
link fresco dell'allegato (quello di cdn.discordapp.com scade), mostra il video con il tag `video` (nessuno script,
nessuna risorsa esterna oltre alla CDN di Discord: `web_panel_logic.CSP_CLIP`), titolo, autore e gioco, e i meta tag per
l'anteprima su Discord. L'autore, se ha fatto l'accesso, può rimuovere la clip (`POST /clip/<codice>/rimuovi`, con CSRF).
Funzioni coperte: SPEC D.14 (#108, D159)
Dipende da: core/app/clip_servizio.py, core/app/clip_logic.py
"""

from __future__ import annotations

from aiohttp import web

from core import clip_logic
from core import clip_servizio as servizio
from core.repositories.clip_repo import clip_repo
from core.web_panel_logic import LimiteFrequenza


def registra_rotte(app: web.Application, *, bot, pagina, errore, scrittura, chiave_utente, ip) -> None:
    limite_ip = LimiteFrequenza(30, 60)  # aperture: ognuna chiede un link a Discord
    limite_clip = LimiteFrequenza(120, 60)

    def _non_trovata(request: web.Request) -> web.Response:
        return errore(request, 404, "pw_clip_non_trovata_titolo", "pw_clip_non_trovata")

    async def _riga(request: web.Request):
        codice = request.match_info["codice"]
        return await clip_repo.per_codice(codice) if clip_logic.codice_valido(codice) else None

    def _autore(riga) -> str | None:
        utente = bot.get_user(riga["user_id"])
        return (getattr(utente, "display_name", None) or getattr(utente, "name", None)) if utente else None

    async def clip(request: web.Request) -> web.Response:
        if not limite_ip.consenti(ip(request)):
            return errore(request, 429, "pw_err_troppe_richieste", "pw_err_aspetta_un_minuto_e_riprova")
        riga = await _riga(request)
        if riga is None:
            return _non_trovata(request)
        if not limite_clip.consenti(riga["codice"]):
            return errore(request, 429, "pw_err_troppe_richieste", "pw_err_aspetta_un_minuto_e_riprova")
        return pagina(
            request, "clip.html", clip=riga, autore=_autore(riga), video=await servizio.link_fresco(bot, riga),
            e_autore=request.get(chiave_utente) == riga["user_id"], rimossa=False, tipo_mime=f"video/{riga['tipo']}",
        )

    async def rimuovi(request: web.Request) -> web.Response:
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        riga = await _riga(request)
        if riga is None or riga["user_id"] != request[chiave_utente]:
            return _non_trovata(request)  # di un'altra persona: come se non ci fosse
        if not await servizio.rimuovi(bot, riga):
            return errore(request, 502, "pw_clip_non_trovata_titolo", "pw_clip_err_rimozione")
        return pagina(request, "clip.html", clip=riga, autore=None, video=None, e_autore=False, rimossa=True, tipo_mime="")

    app.router.add_get("/clip/{codice}", clip)
    app.router.add_post("/clip/{codice}/rimuovi", rimuovi)
