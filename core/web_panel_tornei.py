"""
core/web_panel_tornei.py
========================
Pagina «Tornei» del pannello (D167, D16): lo spazio S3 per le registrazioni (credenziali cifrate, mai rimostrate: la pagina dice solo
«impostato», con prova di collegamento) e la regola del microfono e i giorni di revisione di ogni torneo. Stesse funzioni di
`/admin-torneo spazio` e `/admin-torneo impostazioni` (`core/ac_spazio_servizio.py`, `core/iyokai_ac_servizio.py`): il pannello non ha
una logica sua. Solo admin; ogni scrittura con CSRF e Origin (da `scrittura`).
Funzioni coperte: SPEC D.17 (#108, D167)
Dipende da: core/ac_spazio_servizio.py, core/iyokai_ac_servizio.py
"""

from __future__ import annotations

import logging

from aiohttp import web

from core import ac_spazio_servizio as spazio
from core import iyokai_ac_servizio as servizio
from core.iyokai_ac_logic import ErroreAC
from core.repositories.tornei_repo import tornei_repo as repo

logger = logging.getLogger("iyokai.web_panel_tornei")

MAX_TORNEI = 25
# Gli esiti che la pagina sa mostrare (mai una chiave scelta da chi scrive nell'indirizzo).
ESITI_OK = {"ok_spazio": "pw_tornei_ok_spazio", "ok_tolto": "ac_spazio_tolto", "ok_regole": "pw_tornei_ok_regole"}
ESITI_ERRORE = frozenset({
    "ac_spazio_endpoint", "ac_spazio_regione", "ac_spazio_bucket", "ac_spazio_credenziali", "ac_spazio_senza_cifratura",
    "ac_spazio_prova_fallita", "ac_spazio_oggetti_presenti", "ac_regola_non_valida", "ac_torneo_sconosciuto", "dati_non_validi",
})


def esito_della_pagina(codice: str) -> tuple[str, bool] | None:
    """`(chiave del testo, è un errore)` o None se il codice non è uno dei nostri."""
    if codice in ESITI_OK:
        return ESITI_OK[codice], False
    if codice in ESITI_ERRORE:
        return ("ac_regola_non_valida" if codice == "dati_non_validi" else codice), True
    return None


def registra_rotte(app: web.Application, *, pagina, errore, server, scrittura, chiave_utente) -> None:
    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    async def mostra(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        esito = esito_della_pagina(request.query.get("e", ""))
        return pagina(request, "tornei.html", guild=guild, spazio_stato=await spazio.stato_spazio(guild.id),
                      tornei=await repo.tornei_server(guild.id, limite=MAX_TORNEI), esito_tornei=esito)

    async def salva(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/tornei?e="
        azione = str(form.get("azione", ""))
        try:
            if azione == "spazio":
                campi = {n: str(form.get(n, ""))[:300] for n in ("endpoint", "regione", "bucket", "chiave", "segreto")}
                await spazio.imposta_spazio(guild.id, request[chiave_utente], **campi)
                return vai(indietro + "ok_spazio")
            if azione == "togli":
                await spazio.togli_spazio(guild.id)
                return vai(indietro + "ok_tolto")
            if azione == "regole":
                giorni = str(form.get("revisione_giorni", "")).strip()
                if giorni and not (giorni.isascii() and giorni.isdigit() and len(giorni) <= 3):
                    return vai(indietro + "ac_regola_non_valida")
                torneo = str(form.get("torneo", ""))
                if not (torneo.isascii() and torneo.isdigit() and len(torneo) <= 18):
                    return vai(indietro + "ac_torneo_sconosciuto")
                await servizio.imposta_regole(int(torneo), guild.id, str(form.get("microfono", "")) or None, int(giorni) if giorni else None)
                return vai(indietro + "ok_regole")
        except ErroreAC as e:
            return vai(indietro + (e.chiave if e.chiave in ESITI_ERRORE else "ac_regola_non_valida"))
        return vai(indietro + "ac_regola_non_valida")

    app.router.add_get(r"/server/{guild_id:\d{1,20}}/tornei", mostra)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/tornei", salva)
