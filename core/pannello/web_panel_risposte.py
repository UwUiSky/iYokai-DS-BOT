"""
core/pannello/web_panel_risposte.py
===================================
Pagina «Risposte del bot» del pannello (#122, D16): risposte private, cancellate dopo N secondi, colori degli embed (premium), canale dei bot
e comandi che ci restano pubblici. Stessa funzione di `/admin-bot-config risposte` (`core/risposte_server.imposta_risposte`): il pannello non ha
una logica sua, nemmeno per la regola dei colori premium. Solo admin; ogni scrittura con CSRF e Origin (da `scrittura`).
Funzioni coperte: SPEC §24.15 (WP1, #91), catalogo #122 (CFG-011, CFG-013, CFG-014, CFG-033)
Dipende da: core/base/risposte_server.py, core/abbonamenti/premium.py
"""

from __future__ import annotations

from aiohttp import web

from core import risposte_server as rs
from core.premium import guild_has_premium_access

MAX_CANALI = 1000  # la pagina web non ha il tetto dei 25 dei menu di Discord, ma un tetto sì
# Gli esiti che la pagina sa mostrare (mai una chiave scelta da chi scrive nell'indirizzo).
ESITI = {
    "ok": ("risp_ok", False), "niente": ("risp_niente", False),
    "risp_colore_non_valido": ("risp_colore_non_valido", True), "risp_cancella_non_valido": ("risp_cancella_non_valido", True),
    "risp_comando_non_valido": ("risp_comando_non_valido", True), "risp_troppi_comandi": ("risp_troppi_comandi", True),
    "risp_effimere_non_valido": ("risp_effimere_non_valido", True), "risp_canale_non_valido": ("risp_canale_non_valido", True),
    "risp_colori_premium": ("risp_colori_premium", True),
}


def colore_in_testo(valore: int | None) -> str:
    return f"#{valore:06x}" if valore is not None else ""


def registra_rotte(app: web.Application, *, bot, pagina, server, scrittura, chiave_utente) -> None:
    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    async def mostra(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        attuali = await rs.leggi_risposte(guild.id)
        canali = [(c.id, c.name) for c in sorted(guild.text_channels, key=lambda c: c.position)[:MAX_CANALI]]
        return pagina(
            request, "risposte.html", guild=guild, risposte=attuali, canali=canali, esito_risposte=ESITI.get(request.query.get("e", "")),
            colore_ok=colore_in_testo(attuali.colore_successo), colore_err=colore_in_testo(attuali.colore_errore),
            comandi_testo=", ".join(attuali.comandi_canale_bot), premium=await guild_has_premium_access(guild.id, rs.MODULO_COLORI, bot=bot),
        )

    async def salva(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/risposte?e="
        attuali = await rs.leggi_risposte(guild.id)
        if form.get("effimere") not in ("0", "1"):
            return vai(indietro + "risp_effimere_non_valido")
        secondi = str(form.get("cancella_secondi", "")).strip() or "0"
        if not (secondi.isascii() and secondi.isdigit() and len(secondi) <= 4):
            return vai(indietro + "risp_cancella_non_valido")
        canale = str(form.get("canale_bot", "")).strip()
        if canale and not (canale.isascii() and canale.isdigit() and len(canale) <= 20 and int(canale) in {c.id for c in guild.text_channels}):
            return vai(indietro + "risp_canale_non_valido")
        fornite = {
            "effimere": form["effimere"] == "1", "cancella_secondi": int(secondi), "canale_bot": int(canale) if canale else None,
        }
        try:
            fornite["comandi_canale_bot"] = rs.comandi_da_testo(str(form.get("comandi", ""))[:2000])
            colori_nuovi = {}
            for campo, chiave, attuale in (("colore_successo", "colore_ok", attuali.colore_successo), ("colore_errore", "colore_err", attuali.colore_errore)):
                testo = str(form.get(chiave, "")).strip()[:20]
                if testo == colore_in_testo(attuale):
                    continue  # invariato: non si chiede il premium per un colore che c'era già
                colori_nuovi[campo] = testo or None
            fornite.update(colori_nuovi)
            premium = bool(colori_nuovi) and await guild_has_premium_access(guild.id, rs.MODULO_COLORI, bot=bot)
            cambiati = await rs.imposta_risposte(guild.id, changed_by=request[chiave_utente], premium=premium, **fornite)
        except rs.RispostaNonValida as errore:
            chiave = str(errore)
            return vai(indietro + (chiave if chiave in ESITI else "risp_colore_non_valido"))
        return vai(indietro + ("ok" if cambiati else "niente"))

    app.router.add_get(r"/server/{guild_id:\d{1,20}}/risposte", mostra)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/risposte", salva)
