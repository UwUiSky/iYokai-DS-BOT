"""
core/pannello/web_panel_ticket_pannelli.py
==========================================
Pagina «Pannelli dei ticket» del pannello (D16, #91): per ogni pannello aspetto, chiusura automatica, voto con questionario, risposte standard e sollecito.
Le stesse funzioni dei comandi (`/admin-ticket-pannelli aspetto`, `/admin-ticket chiusura-auto|voto|standard|sollecito`): `core/ticket/ticket_pannello_opzioni.py`.
Solo admin; ogni scrittura con CSRF e Origin (da `scrittura`).
Funzioni coperte: SPEC §24.15 (WP1, #91), TKT-004, TKT-005, TKT-036, TKT-066
Dipende da: core/ticket/ticket_pannello_opzioni.py
"""

from __future__ import annotations

from aiohttp import web

from core import modmail_servizio, ticket_pannello_opzioni as opzioni
from core.i18n import ErroreTesto
from core.repositories.ai_ticket_repo import ai_ticket_repo
from core.repositories.modmail_repo import modmail_repo
from core.repositories.ticket_form_repo import ticket_form_repo
from core.repositories.ticket_opzioni_repo import ticket_opzioni_repo

MAX_PANNELLI = 100
COLORI = ("blu", "grigio", "verde", "rosso")
ERRORI = (
    "tickets_embed_non_trovato", "ticket_form_colore_bottone", "ticket_form_chiusura_auto", "ticket_risp_sollecito_minuti",
    "risposte_everyone_non_si_puo_chiamare", "tickets_nessun_pannello_chiamato_vedi_admin", "opzioni_il_pannello_ha_gia_regole",
    "modmail_per_accendere_il_modmail_scegli",
)
ESITI = {"ok": ("pw_rmenu_ok", False), "non_valido": ("pw_rmenu_non_valido", True), **{c: (c, True) for c in ERRORI}}


def _numero(testo: object, massimo: int) -> int | None:
    testo = str(testo or "").strip()
    return int(testo) if testo.isascii() and testo.isdigit() and len(testo) <= 20 and int(testo) <= massimo else None


def registra_rotte(app: web.Application, *, pagina, server, scrittura, chiave_utente) -> None:
    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    async def mostra(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        pannelli = (await ticket_form_repo.elenca_pannelli(guild.id))[:MAX_PANNELLI]
        ruoli = sorted((r for r in guild.roles if r.id != guild.id and not r.managed), key=lambda r: -r.position)[:1000]
        ai = {p.id: (await ai_ticket_repo.prima_risposta_attiva(guild.id, p.id), await ai_ticket_repo.riassunto_attivo(guild.id, p.id)) for p in pannelli}
        accesso = {p.id: (await ticket_opzioni_repo.opzioni(p.id), await ticket_opzioni_repo.regole(p.id)) for p in pannelli}
        nomi = {r.id: r.name for r in guild.roles}
        return pagina(
            request, "ticket_pannelli.html", guild=guild, pannelli=pannelli, ruoli=ruoli, accesso=accesso, ai=ai, nomi_ruoli=nomi,
            categorie=[(c.id, c.name) for c in guild.categories[:1000]], modmail=await modmail_repo.categoria(guild.id), esito_tp=ESITI.get(request.query.get("e", "")),
            colori=COLORI,
        )

    async def salva(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/ticket/pannelli?e="
        azione = str(form.get("azione", "opzioni"))
        if azione == "modmail":
            testo = str(form.get("categoria", "")).strip()
            if testo and _numero(testo, 2**63 - 1) is None:
                return vai(indietro + "non_valido")
            try:
                await modmail_servizio.imposta_modmail(guild, int(testo) if testo else None, request[chiave_utente])
            except ErroreTesto as errore:
                return vai(indietro + (errore.chiave if errore.chiave in ERRORI else "non_valido"))
            return vai(indietro + "ok")
        if azione == "accesso":
            panel_id, ruolo = _numero(form.get("pannello_id"), 2**62), _numero(form.get("ruolo"), 2**63 - 1)
            regola = {"permetti": True, "nega": False, "togli": None, "": "niente"}.get(str(form.get("regola", "")), "storta")
            if panel_id is None or regola == "storta" or (regola != "niente" and ruolo is None):
                return vai(indietro + "non_valido")
            try:
                panel = await opzioni.pannello_del_server(guild.id, panel_id)
                await opzioni.imposta_accesso_pannello(panel, solo_admin=form.get("solo_admin") == "1")
                if regola != "niente":
                    await opzioni.imposta_regola_accesso(panel, ruolo, regola)
            except ErroreTesto as errore:
                return vai(indietro + (errore.chiave if errore.chiave in ERRORI else "non_valido"))
            return vai(indietro + "ok")
        panel_id = _numero(form.get("pannello_id"), 2**62)
        chiusura = _numero(form.get("chiusura"), opzioni.form.MAX_MINUTI_CHIUSURA)
        sollecito = _numero(form.get("sollecito"), opzioni.logica.MAX_MINUTI_SOLLECITO)
        ruolo = _numero(form.get("ruolo"), 2**63 - 1) if str(form.get("ruolo", "")).strip() else None
        colore = str(form.get("colore", ""))
        if panel_id is None or chiusura is None or sollecito is None or colore not in ("", *COLORI) or (ruolo and ruolo != guild.id and guild.get_role(ruolo) is None):
            return vai(indietro + "non_valido")
        try:
            panel = await opzioni.pannello_del_server(guild.id, panel_id)
            await opzioni.imposta_aspetto_pannello(
                guild.id, panel, colore=colore or None, segnaposto=str(form.get("segnaposto", "")), embed=str(form.get("embed", "")).strip()[:32] or None,
            )
            await opzioni.imposta_chiusura_pannello(panel, chiusura)
            await opzioni.imposta_voto_pannello(panel, form.get("voto") == "1", str(form.get("questionario", "")).strip() or None)
            await opzioni.imposta_standard_pannello(panel, form.get("standard") == "1")
            await opzioni.imposta_sollecito_pannello(panel, sollecito, ruolo, guild.id)
            await opzioni.imposta_ai_pannello(guild.id, panel, prima_risposta=form.get("ai_prima") == "1", riassunto=form.get("ai_riassunto") == "1")
        except ErroreTesto as errore:
            return vai(indietro + (errore.chiave if errore.chiave in ERRORI else "non_valido"))
        return vai(indietro + "ok")

    app.router.add_get(r"/server/{guild_id:\d{1,20}}/ticket/pannelli", mostra)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/ticket/pannelli", salva)
