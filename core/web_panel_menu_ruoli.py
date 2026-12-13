"""
core/web_panel_menu_ruoli.py
============================
Pagina «Menu dei ruoli» del pannello (D16): per ogni menu il gruppo (tra i menu del gruppo si tiene un solo ruolo) e se è la tavolozza dei colori del nome.
Le stesse funzioni di `/admin-ruoli-menu gruppo|colori` (`ruoli_menu_servizio.imposta_gruppo_menu|imposta_colori_menu`). Solo admin; CSRF e Origin (da `scrittura`).
Funzioni coperte: SPEC §24.15 (WP1, #91), RUO-046, RUO-069
Dipende da: core/ruoli_menu_servizio.py
"""

from __future__ import annotations

from aiohttp import web

from core import ruoli_menu_servizio as servizio
from core.i18n import ErroreTesto
from core.repositories.role_menu_repo import role_menu_repo

MAX_MENU = 100
ERRORI = ("ruoli_extra_menu_non_trovato", "ruoli_extra_gruppo_nome_non_valido", "ruoli_extra_max_gruppo", "ruoli_extra_colori_serve_unique")
ESITI = {"ok": ("pw_rmenu_ok", False), "non_valido": ("pw_rmenu_non_valido", True), **{c: (c, True) for c in ERRORI}}


def registra_rotte(app: web.Application, *, bot, pagina, server, scrittura, chiave_utente) -> None:
    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    async def mostra(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        menu = (await role_menu_repo.list_menus_for_guild(guild.id))[:MAX_MENU]
        return pagina(request, "menu_ruoli.html", guild=guild, menu=menu, esito_rm=ESITI.get(request.query.get("e", "")), massimo=10)

    async def salva(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/menu-ruoli?e="
        testo = str(form.get("menu_id", ""))
        if not (testo.isascii() and testo.isdigit() and len(testo) <= 18):
            return vai(indietro + "non_valido")
        menu_id = int(testo)
        try:
            await servizio.imposta_gruppo_menu(guild.id, menu_id, str(form.get("gruppo", ""))[:41])
            await servizio.imposta_colori_menu(guild.id, menu_id, form.get("colori") == "1")
        except ErroreTesto as errore:
            return vai(indietro + (errore.chiave if errore.chiave in ERRORI else "non_valido"))
        return vai(indietro + "ok")

    app.router.add_get(r"/server/{guild_id:\d{1,20}}/menu-ruoli", mostra)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/menu-ruoli", salva)
