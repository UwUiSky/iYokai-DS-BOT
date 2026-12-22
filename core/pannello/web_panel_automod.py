"""
core/pannello/web_panel_automod.py
==================================
Pagina «AutoMod» del pannello (D16): difese di emergenza (blocco per menzioni, panico) e parole vietate (lista di base, nomi, parole proprie e lecite).
Le stesse funzioni di `/admin-automod-filtri emergenza`, `base`, `nomi` e `parola` (`automod_emergenza.imposta_config`, `automod_parole_opzioni.imposta_*`,
`aggiungi_voce`, `rimuovi_voce`): il pannello non ha una logica sua. Solo admin; ogni scrittura con CSRF e Origin (da `scrittura`).
Funzioni coperte: SPEC §24.15 (WP1, #91), AMD-057, AMD-071
Dipende da: core/automod/automod_emergenza.py, core/automod/automod_parole_opzioni.py
"""

from __future__ import annotations

from aiohttp import web

from core import automod_emergenza as emergenza
from core import automod_parole_opzioni as parole
from core.i18n import ErroreTesto

ESITI = {
    "ok": ("pw_am_ok", False), "niente": ("pw_am_niente", False), "aggiunta": ("amparole_aggiunta", False),
    "gia": ("amparole_gia_c_era", False), "rimossa": ("amparole_rimossa", False), "non_c_era": ("amparole_non_in_lista", False),
    "numero": ("pw_am_numero", True),
    "automod_emergenza_soglia_minima": ("automod_emergenza_soglia_minima", True),
    "automod_emergenza_serve_gestire": ("automod_emergenza_serve_gestire", True),
    "errval_base_conferma": ("errval_base_conferma", True), "errval_voce_lunghezza": ("errval_voce_lunghezza", True, parole.MAX_LUNGHEZZA_VOCE),
    "errval_voce_di_base": ("errval_voce_di_base", True), "errval_lista_piena": ("errval_lista_piena", True, parole.MAX_VOCI),
}
CAMPI_NUMERO = ("menzioni_soglia", "menzioni_secondi", "menzioni_minuti", "panico_utenti")


def registra_rotte(app: web.Application, *, pagina, server, scrittura, chiave_utente) -> None:
    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    def puo_gestire(guild, utente_id: int) -> bool:
        membro = guild.get_member(utente_id)
        return utente_id == guild.owner_id or bool(membro and membro.guild_permissions.manage_guild)

    async def mostra(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        return pagina(
            request, "automod.html", guild=guild, em=await emergenza.leggi_config(guild.id), pa=await parole.leggi(guild.id),
            max_voci=parole.MAX_VOCI, max_voce=parole.MAX_LUNGHEZZA_VOCE, esito_am=ESITI.get(request.query.get("e", "")),
        )

    async def salva_emergenza(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/automod?e="
        nuovi = {}
        for campo in CAMPI_NUMERO:
            testo = str(form.get(campo, "")).strip()
            if not (testo.isascii() and testo.isdigit() and len(testo) <= 5):
                return vai(indietro + "numero")
            nuovi[campo] = int(testo)
        nuovi["panico"] = form.get("panico") == "1"
        attuale = await emergenza.leggi_config(guild.id)
        if all(attuale[k] == v for k, v in nuovi.items()):
            return vai(indietro + "niente")
        try:
            await emergenza.imposta_config(guild.id, request[chiave_utente], puo_gestire_server=puo_gestire(guild, request[chiave_utente]), **nuovi)
        except ErroreTesto as errore:
            return vai(indietro + (errore.chiave if errore.chiave in ESITI else "numero"))
        return vai(indietro + "ok")

    async def salva_parole(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/automod?e="
        autore = request[chiave_utente]
        attuali = await parole.leggi(guild.id)
        try:
            base = form.get("base") == "1"
            if base != attuali.base:
                await parole.imposta_base(guild.id, base, form.get("conferma") == "1", autore)
            if (form.get("nick") == "1") != attuali.nick:
                await parole.imposta_nick(guild.id, form.get("nick") == "1", autore)
            dehoist, simboli = form.get("dehoist") == "1", form.get("simboli") == "1"
            if (dehoist, simboli) != (attuali.dehoist, attuali.simboli):
                await parole.imposta_pulizia_nomi(guild.id, dehoist, simboli, autore)
        except ErroreTesto as errore:
            return vai(indietro + (errore.chiave if errore.chiave in ESITI else "numero"))
        return vai(indietro + "ok")

    async def voce(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/automod?e="
        lista, azione = form.get("lista"), form.get("azione")
        if lista not in (parole.LISTA_PROPRIE, parole.LISTA_LECITE) or azione not in ("aggiungi", "rimuovi"):
            return vai(indietro + "numero")
        testo = str(form.get("testo", ""))[: parole.MAX_LUNGHEZZA_VOCE + 1]
        try:
            if azione == "aggiungi":
                fatto = await parole.aggiungi_voce(guild.id, lista, testo, request[chiave_utente])
                return vai(indietro + ("aggiunta" if fatto else "gia"))
            fatto = await parole.rimuovi_voce(guild.id, lista, testo, request[chiave_utente])
        except ErroreTesto as errore:
            return vai(indietro + (errore.chiave if errore.chiave in ESITI else "numero"))
        return vai(indietro + ("rimossa" if fatto else "non_c_era"))

    base = r"/server/{guild_id:\d{1,20}}/automod"
    app.router.add_get(base, mostra)
    app.router.add_post(base + "/emergenza", salva_emergenza)
    app.router.add_post(base + "/parole", salva_parole)
    app.router.add_post(base + "/voce", voce)
