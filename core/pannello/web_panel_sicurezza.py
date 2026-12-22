"""
core/pannello/web_panel_sicurezza.py
====================================
Pagina «Sicurezza» del pannello (D16): i ruoli extra della verifica, la modalità cieca (verifica sospesa per qualche ora), i ruoli staff esentati
dalla Spam Trap e i canali trappola in più. Le stesse funzioni dei comandi (`verify_opzioni.imposta_ruoli_extra` e `imposta_sospensione`,
`security_access.modifica_ruoli_staff`, `SpamTrapCog.imposta_canali_extra`): il pannello non ha una logica sua. Gli elenchi sono selezioni
multiple con tetto; la pagina confronta la scelta con l'elenco salvato. Solo admin; CSRF e Origin (da `scrittura`).
Funzioni coperte: SPEC §24.15 (WP1, #91), VER-020, SEC-8b, SIC-039
Dipende da: core/verifica/verify_opzioni.py, core/sicurezza/security_access.py, cogs/security/spam_trap.py (a richiesta)
"""

from __future__ import annotations

import time

from aiohttp import web

from core.role_safety import ruolo_non_dabile
from core import security_access, spam_trap_logic, verify_opzioni
from core.config_schema import ImpostazioneNonValida
from core.repositories.spam_trap_repo import spam_trap_repo
from core.web_panel_politica import differenze, ids_dal_modulo

MAX_RUOLI_STAFF = 25
ESITI = {
    "ok": ("pw_sic_ok", False), "niente": ("pw_sic_niente", False), "non_valido": ("pw_sic_non_valido", True),
    "troppi": ("pw_sic_troppi", True), "trappola_manca": ("pw_sic_trappola_manca", True), "non_tutti": ("pw_sic_non_tutti", True),
    "impval_verifica_extra_massimo": ("impval_verifica_extra_massimo", True), "impval_testo_pronto": ("pw_sic_ruolo_no", True), "sopra_tuo": ("rolesafety_sopra_tuo", True),
    "impval_numero_intero": ("impval_numero_intero", True), "impval_membro_assente": ("impval_membro_assente", True),
}


def registra_rotte(app: web.Application, *, bot, pagina, server, scrittura, chiave_utente) -> None:  # noqa: C901 (contiene le rotte: ognuna è una funzione a sé)
    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    async def mostra(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        ruoli = [(r.id, r.name) for r in sorted(guild.roles, key=lambda r: -r.position) if r.id != guild.id and not r.managed][:500]
        canali = [(c.id, c.name) for c in sorted(guild.text_channels, key=lambda c: c.position)][:1000]
        config = await spam_trap_repo.get_config(guild.id)
        extra = await _extra_salvati(guild.id)
        fino = await verify_opzioni.leggi_sospensione(guild.id)
        return pagina(
            request, "sicurezza.html", guild=guild, ruoli=ruoli, canali=canali, max_extra_verifica=verify_opzioni.MAX_RUOLI_EXTRA,
            ruoli_extra=await verify_opzioni.leggi_ruoli_extra(guild.id), cieca_attiva=fino > time.time(), cieca_fino=fino,
            ruoli_staff=await security_access_staff(guild.id), canali_extra=extra, trappola_pronta=config.trap_channel_id is not None and config.log_channel_id is not None,
            max_canali=spam_trap_logic.MAX_CANALI_TRAPPOLA - 1, max_staff=MAX_RUOLI_STAFF, esito_sic=ESITI.get(request.query.get("e", "")),
        )

    async def security_access_staff(guild_id: int) -> list[int]:
        return await security_access.modifica_ruoli_staff(guild_id)

    async def _extra_salvati(guild_id: int) -> list[int]:
        from core.database import db

        valore = await db.get_guild_setting(guild_id, spam_trap_logic.SETTING_CANALI_EXTRA)
        return [c for c in valore if isinstance(c, int) and not isinstance(c, bool)] if isinstance(valore, list) else []

    async def salva_verifica(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/sicurezza?e="
        autore = request[chiave_utente]
        validi = {r.id for r in guild.roles if r.id != guild.id}
        scelti = ids_dal_modulo([str(v) for v in form.getall("ruoli_extra", [])][: verify_opzioni.MAX_RUOLI_EXTRA + 1], validi)
        ore = str(form.get("sospendi_ore", "")).strip()
        if scelti is None or not (ore.isascii() and ore.isdigit() and len(ore) <= 4):
            return vai(indietro + "non_valido")
        cambiato = False
        try:
            if scelti != set(await verify_opzioni.leggi_ruoli_extra(guild.id)):
                ruoli = [r for r in guild.roles if r.id in scelti]
                await verify_opzioni.imposta_ruoli_extra(guild, ruoli, guild.get_member(autore), autore)
                cambiato = True
            attiva = await verify_opzioni.leggi_sospensione(guild.id) > time.time()
            if form.get("cambia_cieca") == "1" and (int(ore) > 0 or attiva):
                await verify_opzioni.imposta_sospensione(guild.id, int(ore), autore)
                cambiato = True
        except ImpostazioneNonValida as errore:
            return vai(indietro + (errore.chiave if errore.chiave in ESITI else "non_valido"))
        return vai(indietro + ("ok" if cambiato else "niente"))

    async def salva_trappola(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/sicurezza?e="
        autore = request[chiave_utente]
        staff_attuali = set(await security_access_staff(guild.id))
        staff = ids_dal_modulo([str(v) for v in form.getall("ruoli_staff", [])][: MAX_RUOLI_STAFF + 1], {r.id for r in guild.roles if r.id != guild.id} | staff_attuali)
        canali_attuali = set(await _extra_salvati(guild.id))
        canali = ids_dal_modulo([str(v) for v in form.getall("canali_extra", [])][: spam_trap_logic.MAX_CANALI_TRAPPOLA + 1], {c.id for c in guild.text_channels} | canali_attuali)
        if staff is None or canali is None:
            return vai(indietro + "non_valido")
        if len(staff) > MAX_RUOLI_STAFF or len(canali) > spam_trap_logic.MAX_CANALI_TRAPPOLA - 1:
            return vai(indietro + "troppi")
        da_aggiungere, da_togliere = differenze(canali_attuali, canali)
        config = await spam_trap_repo.get_config(guild.id)
        if (da_aggiungere or da_togliere) and (config.trap_channel_id is None or config.log_channel_id is None):
            return vai(indietro + "trappola_manca")
        cambiato = False
        aggiungi_staff, togli_staff = differenze(staff_attuali, staff)
        if any(ruolo_non_dabile(guild, guild.get_role(r), guild.get_member(autore)) for r in aggiungi_staff if guild.get_role(r)):
            return vai(indietro + "sopra_tuo")  # E2: un ruolo di staff pari o sopra il proprio
        for ruolo_id in togli_staff:
            await security_access.modifica_ruoli_staff(guild.id, togli=ruolo_id, changed_by=autore)
            cambiato = True
        for ruolo_id in aggiungi_staff:
            await security_access.modifica_ruoli_staff(guild.id, aggiungi=ruolo_id, changed_by=autore)
            cambiato = True
        if da_aggiungere or da_togliere:
            cog = bot.get_cog("SpamTrapCog")
            trappola, registro = guild.get_channel(config.trap_channel_id), guild.get_channel(config.log_channel_id)
            if cog is None or trappola is None or registro is None:
                return vai(indietro + "trappola_manca")
            for canale_id in da_togliere:
                await cog.imposta_canali_extra(guild, trappola, registro, None, guild.get_channel(canale_id) or _Segnaposto(canale_id), autore)
            for canale_id in da_aggiungere:
                canale = guild.get_channel(canale_id)
                if canale is not None:
                    await cog.imposta_canali_extra(guild, trappola, registro, canale, None, autore)
            cambiato = True
            if set(await _extra_salvati(guild.id)) != canali:
                return vai(indietro + "non_tutti")  # il comando ne ha rifiutato qualcuno (già trappola, canale dei log, tetto)
        return vai(indietro + ("ok" if cambiato else "niente"))

    base = r"/server/{guild_id:\d{1,20}}/sicurezza"
    app.router.add_get(base, mostra)
    app.router.add_post(base + "/verifica", salva_verifica)
    app.router.add_post(base + "/trappola", salva_trappola)


class _Segnaposto:
    """Un canale che non c'è più: serve solo il suo id per toglierlo dall'elenco."""

    def __init__(self, id: int) -> None:
        self.id = id
