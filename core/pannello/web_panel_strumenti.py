"""
core/pannello/web_panel_strumenti.py
====================================
Pagina «Strumenti» del pannello (D16, #91): gruppo di canali del lockdown, pesi dei ruoli nei sondaggi e colore predefinito degli embed.
Le stesse funzioni dei comandi: `core/utilita/strumenti_servizio.py`. Solo admin; ogni scrittura con CSRF e Origin (da `scrittura`).
Funzioni coperte: SPEC §24.15 (WP1, #91), MOD-092
Dipende da: core/utilita/strumenti_servizio.py
"""

from __future__ import annotations

from aiohttp import web

from core import strumenti_servizio as servizio
from core.i18n import ErroreTesto
from core.repositories.lockdown_repo import lockdown_repo
from core.repositories.saved_embed_repo import saved_embed_repo
from core.repositories.sondaggi_repo import sondaggi_repo

ERRORI = ("lockdown_scegli_almeno_un_canale", "sb_pesi_pieno", "sb_pesi_manca", "sb_peso_assente", "embedbuilder_colore_non_valido")
ESITI = {"ok": ("pw_rmenu_ok", False), "non_valido": ("pw_rmenu_non_valido", True), **{c: (c, True) for c in ERRORI}}


def _id(testo: object) -> int | None:
    testo = str(testo or "").strip()
    return int(testo) if testo.isascii() and testo.isdigit() and len(testo) <= 19 and 0 < int(testo) < 2**63 else None


def registra_rotte(app: web.Application, *, pagina, server, scrittura, chiave_utente) -> None:
    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    async def mostra(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        canali = sorted(guild.text_channels, key=lambda c: c.position)[:1000]
        ruoli = sorted((r for r in guild.roles if r.id != guild.id and not r.managed), key=lambda r: -r.position)[:1000]
        nomi = {r.id: r.name for r in guild.roles}
        gruppo = (await lockdown_repo.get_config(guild.id)).gruppo_canali
        pesi = sorted((await sondaggi_repo.pesi(guild.id)).items(), key=lambda x: -x[1])
        return pagina(
            request, "strumenti.html", guild=guild, canali=[(c.id, c.name) for c in canali], gruppo=set(gruppo), ruoli=[(r.id, r.name) for r in ruoli],
            pesi=[(nomi.get(r, str(r)), r, p) for r, p in pesi], colore=await saved_embed_repo.colore_predefinito(guild.id),
            esito_st=ESITI.get(request.query.get("e", "")), massimo=servizio.MAX_CANALI_GRUPPO, peso_massimo=servizio.sond.PESO_MASSIMO,
            pesi_massimo=servizio.sond.MAX_PESI,
        )

    async def salva(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/strumenti?e="
        azione = str(form.get("azione", ""))
        try:
            if azione == "blocco":
                scelti = [_id(v) for v in form.getall("canale", [])][: servizio.MAX_CANALI_GRUPPO]
                if None in scelti:
                    return vai(indietro + "non_valido")
                await servizio.imposta_gruppo_blocco(guild, scelti)
            elif azione in ("peso", "peso_togli"):
                ruolo = _id(form.get("ruolo"))
                if ruolo is None or guild.get_role(ruolo) is None:
                    return vai(indietro + "non_valido")
                if azione == "peso_togli":
                    await servizio.togli_peso_sondaggio(guild.id, ruolo)
                else:
                    peso = str(form.get("peso", "")).strip()
                    await servizio.imposta_peso_sondaggio(guild.id, ruolo, int(peso) if peso.isascii() and peso.isdigit() and len(peso) <= 4 else 0)
            elif azione == "colore":
                await servizio.imposta_colore_embed(guild.id, str(form.get("colore", ""))[:7])
            else:
                return vai(indietro + "non_valido")
        except ErroreTesto as errore:
            return vai(indietro + (errore.chiave if errore.chiave in ERRORI else "non_valido"))
        return vai(indietro + "ok")

    app.router.add_get(r"/server/{guild_id:\d{1,20}}/strumenti", mostra)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/strumenti", salva)
