"""
core/pannello/web_panel_alias.py
================================
Pagina «Alias e prefisso» del pannello (D16): i nomi brevi dei comandi del server e il prefisso in più. Le stesse funzioni di
`/admin-bot alias aggiungi|togli|prefisso` (`alias_servizio.imposta_alias`, `togli_alias`, `imposta_prefisso`): il pannello non ha una logica sua.
Solo admin; ogni scrittura con CSRF e Origin (da `scrittura`).
Funzioni coperte: SPEC §24.15 (WP1, #91)
Dipende da: core/comandi/alias_servizio.py, core/comandi/alias_comandi.py
"""

from __future__ import annotations

from aiohttp import web

from core import alias_servizio as servizio
from core.alias_comandi import MAX_ALIAS_SERVER, MAX_LUNGHEZZA_PREFISSO, ErroreAlias

ERRORI = (
    "alias_nome_di_tag", "alias_non_esiste", "alias_percorso_non_esiste", "alias_percorso_non_valido", "alias_percorso_owner", "alias_pieno",
    "alias_prefisso_lunghezza", "alias_prefisso_lettere", "alias_prefisso_vietato", "alias_prefisso_slash",
)
ESITI = {"ok": ("pw_alias_ok", False), **{chiave: (chiave, True) for chiave in ERRORI}}


def registra_rotte(app: web.Application, *, bot, pagina, server, scrittura, chiave_utente) -> None:
    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    async def mostra(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        return pagina(
            request, "alias.html", guild=guild, prefisso=await servizio.prefisso_extra(guild.id) or "", righe=await servizio.elenco(guild.id),
            max_prefisso=MAX_LUNGHEZZA_PREFISSO, esito_alias=ESITI.get(request.query.get("e", "")),
        )

    async def esegui(request: web.Request, azione):
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        try:
            await azione(guild, form, request[chiave_utente])
        except ErroreAlias as errore:
            return vai(f"/server/{guild.id}/alias?e=" + (errore.chiave if errore.chiave in ERRORI else "alias_percorso_non_valido"))
        return vai(f"/server/{guild.id}/alias?e=ok")

    async def aggiungi(request: web.Request) -> web.StreamResponse:
        async def fa(guild, form, utente):
            await servizio.imposta_alias(bot.tree, guild.id, str(form.get("alias", ""))[:17], str(form.get("comando", ""))[:101], utente)

        return await esegui(request, fa)

    async def togli(request: web.Request) -> web.StreamResponse:
        async def fa(guild, form, utente):
            await servizio.togli_alias(guild.id, str(form.get("alias", ""))[:17], utente)

        return await esegui(request, fa)

    async def prefisso(request: web.Request) -> web.StreamResponse:
        async def fa(guild, form, utente):
            await servizio.imposta_prefisso(guild.id, str(form.get("simbolo", ""))[: MAX_LUNGHEZZA_PREFISSO + 1])

        return await esegui(request, fa)

    base = r"/server/{guild_id:\d{1,20}}/alias"
    app.router.add_get(base, mostra)
    app.router.add_post(base + "/aggiungi", aggiungi)
    app.router.add_post(base + "/togli", togli)
    app.router.add_post(base + "/prefisso", prefisso)
