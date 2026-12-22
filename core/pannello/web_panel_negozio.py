"""
core/pannello/web_panel_negozio.py
==================================
Pagina «Negozio» del pannello (D16, #91): quanti oggetti ruotano in vetrina, quali ruotano e cosa fa ogni oggetto quando lo si usa.
Le stesse funzioni dei comandi (`/admin-economia-negozio rotazione quanti|rotazione oggetto|oggetto-azione`): `core/economia/negozio_servizio.py`. Solo admin; CSRF e Origin (da `scrittura`).
Funzioni coperte: SPEC §24.15 (WP1, #91), ECO-060, ECO-075, ECO-101
Dipende da: core/economia/negozio_servizio.py
"""

from __future__ import annotations

from aiohttp import web

from core import negozio_servizio as servizio
from core.i18n import ErroreTesto
from core.negozio_logic import MAX_ROTAZIONE
from core.repositories.negozio_repo import negozio_repo
from core.repositories.shop_repo import shop_repo

MAX_OGGETTI = 100
AZIONI = ("nessuna", "monete", "ruolo_dai", "ruolo_togli", "creatura")
ERRORI = (
    "neg_rotazione_range", "neg_oggetto_no", "inv_oggetto_inesistente", "shop_azione_sconosciuta", "shop_monete_range", "shop_serve_creatura",
    "shop_serve_ruolo", "impval_testo_pronto",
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
        oggetti = (await shop_repo.list_items(guild.id))[:MAX_OGGETTI]
        ruoli = sorted((r for r in guild.roles if r.id != guild.id and not r.managed), key=lambda r: -r.position)[:1000]
        return pagina(
            request, "negozio.html", guild=guild, oggetti=oggetti, ruoli=[(r.id, r.name) for r in ruoli], massimo=MAX_ROTAZIONE,
            quanti=await negozio_repo.rotazione_quanti(guild.id), esito_ng=ESITI.get(request.query.get("e", "")),
        )

    async def salva(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/negozio?e="
        azione = str(form.get("azione", ""))
        try:
            if azione == "rotazione":
                quanti = _numero(form.get("quanti"), 10**6)
                if quanti is None:
                    return vai(indietro + "non_valido")
                await servizio.imposta_rotazione_negozio(guild.id, quanti)
            elif azione == "oggetto":
                item = _numero(form.get("item_id"), 2_147_483_647)
                cosa = str(form.get("cosa", ""))
                autore = guild.get_member(request[chiave_utente])
                monete, specie = _numero(form.get("monete"), 100_000) or None, _numero(form.get("specie"), 8) or None
                ruolo_id = _numero(form.get("ruolo"), 2**63 - 1)
                ruolo = guild.get_role(ruolo_id) if ruolo_id else None
                if item is None or cosa not in AZIONI or autore is None or (ruolo_id and ruolo is None):
                    return vai(indietro + "non_valido")
                await servizio.imposta_oggetto_a_rotazione(guild.id, item, form.get("ruota") == "1")
                await servizio.imposta_azione_oggetto(guild, autore, item, cosa, monete=monete, ruolo=ruolo, specie=specie)
            else:
                return vai(indietro + "non_valido")
        except ErroreTesto as errore:
            return vai(indietro + (errore.chiave if errore.chiave in ERRORI else "non_valido"))
        return vai(indietro + "ok")

    app.router.add_get(r"/server/{guild_id:\d{1,20}}/negozio", mostra)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/negozio", salva)
