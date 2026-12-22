"""
core/pannello/web_panel_menu_ruoli.py
=====================================
Pagina «Menu dei ruoli» del pannello (D16): per ogni menu il gruppo (tra i menu del gruppo si tiene un solo ruolo), se è la tavolozza dei colori del nome e la sua immagine.
Le stesse funzioni di `/admin-ruoli-menu gruppo|colori|immagine` (`ruoli_menu_servizio.imposta_gruppo_menu|imposta_colori_menu|imposta_immagine_menu`). Solo admin; CSRF e Origin
(da `scrittura`); il file passa dal caricamento comune `core/pannello/web_panel_immagini.py` (tipo dai byte, tetti di byte e pixel, copia rifatta senza metadati).
Funzioni coperte: SPEC §24.15 (WP1, WP2, #91), RUO-046, RUO-053, RUO-069
Dipende da: core/ruoli/ruoli_menu_servizio.py, core/pannello/web_panel_immagini.py
"""

from __future__ import annotations

from aiohttp import web

from core import ruoli_menu_servizio as servizio
from core import web_panel_immagini as immagini
from core.i18n import ErroreTesto
from core.repositories.role_menu_repo import role_menu_repo
from core.repositories.ruoli_extra_repo import RuoliExtraRepository

MAX_MENU = 100
ERRORI = ("ruoli_extra_menu_non_trovato", "ruoli_extra_gruppo_nome_non_valido", "ruoli_extra_max_gruppo", "ruoli_extra_colori_serve_unique")
ERRORI_IMMAGINE = ("ruoli_extra_img_menu_esterno", "ruoli_extra_img_non_valida", "pw_img_troppo_grande", "pw_img_tipo_non_ammesso", "pw_img_troppi_pixel")
ESITI = {
    "ok": ("pw_rmenu_ok", False), "non_valido": ("pw_rmenu_non_valido", True),
    "pw_rmenu_img_ok": ("pw_rmenu_img_ok", False), "pw_rmenu_img_tolta": ("pw_rmenu_img_tolta", False),
    **{c: (c, True) for c in (*ERRORI, *ERRORI_IMMAGINE)},
}


def _repo_extra() -> RuoliExtraRepository:
    return RuoliExtraRepository(role_menu_repo.pool_provider())


def registra_rotte(app: web.Application, *, bot, pagina, server, scrittura, caricamento, chiave_utente) -> None:
    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    async def mostra(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        menu = (await role_menu_repo.list_menus_for_guild(guild.id))[:MAX_MENU]
        con_immagine = await _repo_extra().menu_con_immagine([m.id for m in menu])  # una query, senza leggere le immagini
        return pagina(request, "menu_ruoli.html", guild=guild, menu=menu, con_immagine=con_immagine, esito_rm=ESITI.get(request.query.get("e", "")), massimo=10)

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

    async def immagine(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        campi, rifiuto = await caricamento(request, ("menu_id", "togli"))
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/menu-ruoli?e="
        testo = str(campi.get("menu_id", ""))
        togli, dati = campi.get("togli") == "1", campi.get("immagine")
        if not (testo.isascii() and testo.isdigit() and len(testo) <= 18) or (not togli and not dati):
            return vai(indietro + "non_valido")
        try:
            if not togli:
                immagini.controlla_byte_immagine(dati)
            await servizio.imposta_immagine_menu(guild.id, int(testo), None if togli else dati)
        except immagini.ImmagineRifiutata as errore:
            return vai(indietro + errore.chiave)
        except ErroreTesto as errore:
            return vai(indietro + (errore.chiave if errore.chiave in (*ERRORI, *ERRORI_IMMAGINE) else "non_valido"))
        await servizio.ripubblica_menu(bot, guild, int(testo))
        return vai(indietro + ("pw_rmenu_img_tolta" if togli else "pw_rmenu_img_ok"))

    app.router.add_get(r"/server/{guild_id:\d{1,20}}/menu-ruoli", mostra)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/menu-ruoli", salva)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/menu-ruoli/immagine", immagine)
