"""
core/pannello/web_panel_ticket_impostazioni.py
==============================================
Pagina «Ticket: impostazioni» del pannello (D16, #91): categoria dei ticket, ruolo di supporto, profilo Roblox, ruoli di supporto con il livello,
chiave Bloxlink (mai rimostrata: la pagina dice solo «impostata»), canale dell'archivio dei transcript e collegamento a Google Drive (le rotte stanno in `core/pannello/web_panel_ticket_drive.py`). Stesse funzioni dei comandi
(`/admin-ticket setup|ruolo|bloxlink|archivio`): `core/ticket/ticket_setup.py`, `core/ticket/ticket_integrazioni_servizio.py`, `core/ticket/ticket_archivio_canale.py`, `core/ticket/ticket_archivio_drive.py`.
Solo admin; ogni scrittura con CSRF e Origin (da `scrittura`).
Funzioni coperte: SPEC §24.15 (WP1, #91), TKT-073, TKT-088, §13.13
Dipende da: core/ticket/ticket_setup.py, core/ticket/ticket_integrazioni_servizio.py, core/ticket/ticket_archivio_canale.py, core/ticket/ticket_archivio_drive.py
"""

from __future__ import annotations

from aiohttp import web

from core.role_safety import ruolo_non_dabile
from core import ticket_archivio_canale as archivio
from core import ticket_archivio_drive as drive
from core import ticket_integrazioni_servizio as integrazioni
from core import ticket_roblox, ticket_setup
from core.database import db
from core.ticket_logic import merge_support_role_ids

MAX_VOCI = 1000  # la pagina web non ha il tetto dei 25 dei menu di Discord, ma un tetto sì
# Gli esiti che la pagina sa mostrare (mai una chiave scelta da chi scrive nell'indirizzo): codice -> (testo, è un errore).
ESITI = {
    "ok_base": ("pw_tkimp_ok_base", False), "ok_ruolo": ("pw_tkimp_ok_ruolo", False), "ok_ruolo_tolto": ("pw_tkimp_ok_ruolo_tolto", False),
    "ok_archivio": ("pw_tkimp_ok_archivio", False), "ok_archivio_tolto": ("ticket_archivio_tolto", False),
    "ok_bloxlink": ("tickets_bloxlink_salvata", False), "ok_bloxlink_tolta": ("tickets_bloxlink_tolta", False),
    "categoria_non_valida": ("pw_tkimp_err_categoria", True), "ruolo_non_valido": ("pw_tkimp_err_ruolo", True),
    "livello_non_valido": ("pw_tkimp_err_livello", True), "troppi_ruoli": ("pw_tkimp_err_troppi", True),
    "non_c_era": ("pw_tkimp_err_non_c_era", True), "senza_chiave": ("tickets_roblox_senza_chiave", True),
    "archivio_non_valido": ("pw_tkimp_err_archivio", True), "archivio_permessi": ("pw_tkimp_err_archivio_permessi", True),
    "bloxlink_non_valida": ("tickets_bloxlink_non_valida", True), "bloxlink_niente": ("tickets_bloxlink_niente_da_togliere", True),
    "bloxlink_senza_cifratura": ("tickets_bloxlink_senza_cifratura", True), "dati_non_validi": ("pw_tkimp_err_ruolo", True),
    "ok_drive": ("pw_tkdrive_ok", False), "ok_drive_tolto": ("pw_tkdrive_tolto", False), "drive_spento": ("pw_tkdrive_err_spento", True),
    "drive_senza_cifratura": ("pw_tkdrive_err_senza_cifratura", True), "drive_fallito": ("pw_tkdrive_err_fallito", True),
    "drive_annullato": ("pw_tkdrive_err_annullato", True), "drive_niente": ("pw_tkdrive_err_niente", True),
}
ESITI_BLOXLINK = {
    integrazioni.Esito.SALVATA: "ok_bloxlink", integrazioni.Esito.TOLTA: "ok_bloxlink_tolta", integrazioni.Esito.NON_VALIDA: "bloxlink_non_valida",
    integrazioni.Esito.SENZA_CIFRATURA: "bloxlink_senza_cifratura", integrazioni.Esito.NIENTE_DA_TOGLIERE: "bloxlink_niente",
}


def _id(testo: object) -> int | None:
    testo = str(testo or "").strip()
    return int(testo) if testo.isascii() and testo.isdigit() and 0 < int(testo) < 2**63 and len(testo) <= 20 else None


def registra_rotte(app: web.Application, *, pagina, server, scrittura, chiave_utente) -> None:
    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    async def mostra(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        legacy = await db.get_guild_setting(guild.id, ticket_setup.SETTING_RUOLO)
        extra = await db.get_guild_setting(guild.id, ticket_setup.SETTING_RUOLI, default=[])
        ruoli_server = sorted((r for r in guild.roles if r.id != guild.id and not r.managed), key=lambda r: -r.position)[:MAX_VOCI]
        nomi = {r.id: r.name for r in guild.roles}
        impostata, _ = await integrazioni.stato(guild.id)
        return pagina(
            request, "ticket_impostazioni.html", guild=guild, esito_tk=ESITI.get(request.query.get("e", "")),
            categorie=[(c.id, c.name) for c in guild.categories[:MAX_VOCI]], categoria_scelta=await db.get_guild_setting(guild.id, ticket_setup.SETTING_CATEGORIA),
            ruoli=[(r.id, r.name) for r in ruoli_server], ruolo_scelto=legacy,
            ruoli_supporto=[(rid, nomi.get(rid, str(rid))) for rid in merge_support_role_ids(legacy, extra)],
            livelli=ticket_setup.LIVELLI, roblox=bool(await db.get_guild_setting(guild.id, ticket_roblox.SETTING_ACCESO, False)),
            bloxlink=impostata, canali=[(c.id, c.name) for c in sorted(guild.text_channels, key=lambda c: c.position)[:MAX_VOCI]],
            archivio_scelto=await archivio.canale_scelto(guild.id), drive=await drive.stato(guild.id),
        )

    async def salva(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/ticket/impostazioni?e="
        utente = request[chiave_utente]
        azione = str(form.get("azione", ""))
        if azione == "base":
            categoria, ruolo = _id(form.get("categoria")), _id(form.get("ruolo"))
            if categoria is None or (str(form.get("ruolo", "")).strip() and ruolo is None) or form.get("roblox") not in ("0", "1"):
                return vai(indietro + "dati_non_validi")
            if ticket_setup.categoria_del_server(guild, categoria) is None:
                return vai(indietro + "categoria_non_valida")
            nuovo = ticket_setup.ruolo_del_server(guild, ruolo)
            if ruolo is not None and nuovo is None:
                return vai(indietro + "ruolo_non_valido")
            cambia = nuovo is not None and ruolo != await db.get_guild_setting(guild.id, ticket_setup.SETTING_RUOLO)
            if cambia and ruolo_non_dabile(guild, nuovo, guild.get_member(utente)):
                return vai(indietro + "ruolo_non_valido")
            esito = await ticket_setup.imposta_configurazione(
                guild, ticket_setup.categoria_del_server(guild, categoria), ticket_setup.ruolo_del_server(guild, ruolo), form["roblox"] == "1", utente
            )
            return vai(indietro + ("ok_base" if esito is ticket_setup.Esito.OK else esito.value))
        if azione in ("ruolo_aggiungi", "ruolo_togli"):
            ruolo = _id(form.get("ruolo"))
            if ruolo is None:
                return vai(indietro + "ruolo_non_valido")
            if azione == "ruolo_togli":
                esito = await ticket_setup.togli_ruolo_supporto(guild.id, ruolo, utente)
                return vai(indietro + ("ok_ruolo_tolto" if esito is ticket_setup.Esito.OK else esito.value))
            oggetto = ticket_setup.ruolo_del_server(guild, ruolo)
            if oggetto is None or ruolo_non_dabile(guild, oggetto, guild.get_member(utente)):
                return vai(indietro + "ruolo_non_valido")
            esito = await ticket_setup.aggiungi_ruolo_supporto(guild, oggetto, str(form.get("livello", "")) or None, utente)
            return vai(indietro + ("ok_ruolo" if esito is ticket_setup.Esito.OK else esito.value))
        if azione == "bloxlink":  # il campo vuoto toglie la chiave, come la finestra del comando
            return vai(indietro + ESITI_BLOXLINK[await integrazioni.imposta(guild.id, str(form.get("chiave", ""))[:300], utente)])
        if azione == "archivio":
            testo = str(form.get("canale", "")).strip()
            if not testo:
                await archivio.imposta(guild.id, None)
                return vai(indietro + "ok_archivio_tolto")
            canale_id = _id(testo)
            canale = guild.get_channel_or_thread(canale_id) if canale_id is not None else None
            if canale is None or not archivio.canale_valido(canale):
                return vai(indietro + "archivio_non_valido")
            if guild.me is None or archivio.permessi_mancanti(canale, guild.me):
                return vai(indietro + "archivio_permessi")
            await archivio.imposta(guild.id, canale.id)
            return vai(indietro + "ok_archivio")
        return vai(indietro + "dati_non_validi")

    app.router.add_get(r"/server/{guild_id:\d{1,20}}/ticket/impostazioni", mostra)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/ticket/impostazioni", salva)
