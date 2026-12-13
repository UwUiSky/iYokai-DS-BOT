"""
core/web_panel_ticket_pannelli.py
=================================
Pagina «Pannelli dei ticket» del pannello (D16, #91): per ogni pannello aspetto, chiusura automatica, voto con questionario, risposte standard e sollecito.
Le stesse funzioni dei comandi (`/admin-ticket-pannelli aspetto`, `/admin-ticket chiusura-auto|voto|standard|sollecito`): `core/ticket_pannello_opzioni.py`.
Solo admin; ogni scrittura con CSRF e Origin (da `scrittura`).
Funzioni coperte: SPEC §24.15 (WP1, #91), TKT-004, TKT-005, TKT-036, TKT-066
Dipende da: core/ticket_pannello_opzioni.py
"""

from __future__ import annotations

from aiohttp import web

from core import ticket_pannello_opzioni as opzioni
from core.i18n import ErroreTesto
from core.repositories.ticket_form_repo import ticket_form_repo

MAX_PANNELLI = 100
COLORI = ("blu", "grigio", "verde", "rosso")
ERRORI = (
    "tickets_embed_non_trovato", "ticket_form_colore_bottone", "ticket_form_chiusura_auto", "ticket_risp_sollecito_minuti",
    "risposte_everyone_non_si_puo_chiamare", "tickets_nessun_pannello_chiamato_vedi_admin",
)
ESITI = {"ok": ("pw_rmenu_ok", False), "non_valido": ("pw_rmenu_non_valido", True), **{c: (c, True) for c in ERRORI}}


def _numero(testo: object, massimo: int) -> int | None:
    testo = str(testo or "").strip()
    return int(testo) if testo.isascii() and testo.isdigit() and len(testo) <= 6 and int(testo) <= massimo else None


def registra_rotte(app: web.Application, *, pagina, server, scrittura, chiave_utente) -> None:
    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    async def mostra(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        pannelli = (await ticket_form_repo.elenca_pannelli(guild.id))[:MAX_PANNELLI]
        ruoli = sorted((r for r in guild.roles if r.id != guild.id and not r.managed), key=lambda r: -r.position)[:1000]
        return pagina(
            request, "ticket_pannelli.html", guild=guild, pannelli=pannelli, ruoli=ruoli, esito_tp=ESITI.get(request.query.get("e", "")),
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
        panel_id = _numero(form.get("pannello_id"), 2**62)
        chiusura = _numero(form.get("chiusura"), opzioni.form.MAX_MINUTI_CHIUSURA)
        sollecito = _numero(form.get("sollecito"), opzioni.logica.MAX_MINUTI_SOLLECITO)
        ruolo = _numero(form.get("ruolo"), 2**63 - 1) if str(form.get("ruolo", "")).strip() else None
        colore = str(form.get("colore", ""))
        if panel_id is None or chiusura is None or sollecito is None or colore not in ("", *COLORI):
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
        except ErroreTesto as errore:
            return vai(indietro + (errore.chiave if errore.chiave in ERRORI else "non_valido"))
        return vai(indietro + "ok")

    app.router.add_get(r"/server/{guild_id:\d{1,20}}/ticket/pannelli", mostra)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/ticket/pannelli", salva)
