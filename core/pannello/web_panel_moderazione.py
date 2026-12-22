"""
core/pannello/web_panel_moderazione.py
======================================
Pagina «Moderazione» del pannello (D16): quali azioni mandano il DM a chi le riceve e colore e icona di ogni tipo di caso nel log. Le stesse
funzioni di `/mod-sanzioni opzioni dm` e `/mod-sanzioni opzioni aspetto` (`moderation_opzioni.imposta_dm`, `moderation_aspetto.imposta_aspetto`): il pannello non ha
una logica sua. Solo admin; ogni scrittura con CSRF e Origin (da `scrittura`).
Funzioni coperte: SPEC §24.15 (WP1, #91), MOD-053
Dipende da: core/moderazione/moderation_opzioni.py, core/moderazione/moderation_aspetto.py
"""

from __future__ import annotations

from aiohttp import web

from core import moderation_aspetto as aspetto
from core import moderation_opzioni as opzioni
from core.config_schema import ImpostazioneNonValida
from core.database import db

ESITI = {
    "ok": ("pw_mod_ok", False), "niente": ("pw_mod_niente", False),
    "opzioni_aspetto_colore_no": ("opzioni_aspetto_colore_no", True), "opzioni_aspetto_icona_no": ("opzioni_aspetto_icona_no", True),
}


def colore_in_testo(valore) -> str:
    return f"#{valore:06x}" if isinstance(valore, int) else ""


def registra_rotte(app: web.Application, *, pagina, server, scrittura, chiave_utente) -> None:
    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    async def mostra(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        attuali = await opzioni.leggi(guild.id)
        scelte = aspetto.pulita(await db.get_guild_setting(guild.id, aspetto.SETTING_ASPETTO))
        righe = [(tipo, colore_in_testo(scelte.get(tipo, {}).get("colore")), scelte.get(tipo, {}).get("icona", "")) for tipo in aspetto.TIPI]
        azioni = [(azione, azione not in attuali.dm_spenti) for azione in opzioni.AZIONI_CON_DM]
        return pagina(request, "moderazione.html", guild=guild, azioni=azioni, righe=righe, esito_mod=ESITI.get(request.query.get("e", "")))

    async def salva(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/moderazione?e="
        autore = request[chiave_utente]
        cambiato = False
        attuali = await opzioni.leggi(guild.id)
        for azione in opzioni.AZIONI_CON_DM:
            acceso = form.get(f"dm_{azione}") == "1"
            if acceso != (azione not in attuali.dm_spenti):
                await opzioni.imposta_dm(guild.id, azione, acceso, autore)
                cambiato = True
        scelte = aspetto.pulita(await db.get_guild_setting(guild.id, aspetto.SETTING_ASPETTO))
        try:
            for tipo in aspetto.TIPI:
                voce = scelte.get(tipo, {})
                for campo, chiave, attuale in (
                    ("colore", f"colore_{tipo}", colore_in_testo(voce.get("colore"))), ("icona", f"icona_{tipo}", voce.get("icona", "")),
                ):
                    testo = str(form.get(chiave, "")).strip()[:60]
                    if testo.lower() == attuale.lower():
                        continue
                    nuovi = {"colore": None, "icona": None}
                    nuovi[campo] = testo or aspetto.NESSUNO
                    await aspetto.imposta_aspetto(guild.id, tipo, nuovi["colore"], nuovi["icona"], autore)
                    cambiato = True
        except ImpostazioneNonValida as errore:
            chiave = errore.chiave
            return vai(indietro + (chiave if chiave in ESITI else "opzioni_aspetto_colore_no"))
        return vai(indietro + ("ok" if cambiato else "niente"))

    app.router.add_get(r"/server/{guild_id:\d{1,20}}/moderazione", mostra)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/moderazione", salva)
