"""
core/pannello/web_panel_tag.py
==============================
Pagina «Gruppi di tag» del pannello (D16): per ogni gruppo un solo canale e/o un ruolo richiesto. Le stesse funzioni di `/admin-messaggi-tag gruppi`
(`tag_gruppi_servizio.imposta_gruppo_tag` e `togli_gruppo_tag`). Solo admin; ogni scrittura con CSRF e Origin (da `scrittura`).
Funzioni coperte: SPEC §24.15 (WP1, #91)
Dipende da: core/utilita/tag_gruppi_servizio.py
"""

from __future__ import annotations

from aiohttp import web

from core import tag_gruppi_servizio as servizio
from core.i18n import ErroreTesto
from core.repositories.custom_command_repo import custom_command_repo

ESITI = {
    "ok": ("pw_tag_ok", False), "tolto": ("tag_gruppo_tolto", False), "inesistente": ("tag_gruppo_inesistente", True),
    "tag_gruppo_nome": ("tag_gruppo_nome", True), "non_valido": ("pw_tag_non_valido", True),
}


def registra_rotte(app: web.Application, *, bot, pagina, server, scrittura, chiave_utente) -> None:
    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    async def mostra(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        canali = [(c.id, c.name) for c in sorted(guild.text_channels, key=lambda c: c.position)][:1000]
        ruoli = [(r.id, r.name) for r in sorted(guild.roles, key=lambda r: -r.position) if r.id != guild.id][:500]
        gruppi = [(g["gruppo"], g["tag"], g["canale_id"], g["ruolo_id"]) for g in await custom_command_repo.elenco_gruppi(guild.id)]
        return pagina(request, "tag_gruppi.html", guild=guild, gruppi=gruppi, canali=canali, ruoli=ruoli, esito_tag=ESITI.get(request.query.get("e", "")))

    async def salva(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/tag-gruppi?e="
        nome = str(form.get("gruppo", ""))[:33]

        def id_scelto(chiave: str, validi: set[int]) -> tuple[bool, int | None]:
            testo = str(form.get(chiave, "")).strip()
            if not testo:
                return True, None
            if not (testo.isascii() and testo.isdigit() and len(testo) <= 20 and int(testo) in validi):
                return False, None
            return True, int(testo)

        try:
            if form.get("azione") == "togli":
                return vai(indietro + ("tolto" if await servizio.togli_gruppo_tag(guild.id, nome) else "inesistente"))
            ok_canale, canale = id_scelto("canale", {c.id for c in guild.text_channels})
            ok_ruolo, ruolo = id_scelto("ruolo", {r.id for r in guild.roles if r.id != guild.id})
            if not (ok_canale and ok_ruolo):
                return vai(indietro + "non_valido")
            await servizio.imposta_gruppo_tag(guild.id, nome, canale, ruolo)
        except ErroreTesto as errore:
            return vai(indietro + (errore.chiave if errore.chiave in ESITI else "non_valido"))
        return vai(indietro + "ok")

    app.router.add_get(r"/server/{guild_id:\d{1,20}}/tag-gruppi", mostra)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/tag-gruppi", salva)
