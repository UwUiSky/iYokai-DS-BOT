"""
core/pannello/web_panel_tornei.py
=================================
Pagina «Tornei» del pannello (D167, D16): lo spazio S3 per le registrazioni (credenziali cifrate, mai rimostrate: la pagina dice solo
«impostato», con prova di collegamento) la regola del microfono, i giorni di revisione, il canale dello staff e le varianti del programma di ogni torneo. Stesse funzioni di
`/admin-torneo spazio`, `/admin-torneo impostazioni`, `/admin-torneo staff` e `/admin-torneo variante` (`core/anticheat/ac_spazio_servizio.py`, `core/anticheat/iyokai_ac_servizio.py`): il pannello non ha
una logica sua. Solo admin; ogni scrittura con CSRF e Origin (da `scrittura`).
Funzioni coperte: SPEC D.17 (#108, D167)
Dipende da: core/anticheat/ac_spazio_servizio.py, core/anticheat/iyokai_ac_servizio.py
"""

from __future__ import annotations

import logging

import discord
from aiohttp import web

from core import ac_spazio_servizio as spazio
from core import ac_varianti_logic as varianti_logic
from core import iyokai_ac_servizio as servizio
from core import iyokai_ac_logic as ac_logica
from core import tornei_flusso_servizio as flusso
from core import tornei_piattaforme_logic as piattaforme
from core.iyokai_ac_logic import ErroreAC
from core.repositories.tornei_repo import tornei_repo as repo

logger = logging.getLogger("iyokai.web_panel_tornei")

MAX_TORNEI = 25
MAX_ISCRITTI_PAGINA = 100  # per torneo: la pagina non cresce senza tetto
MAX_CANALI = 1000  # la pagina web non ha il tetto dei 25 dei menu di Discord, ma un tetto sì
# Gli esiti che la pagina sa mostrare (mai una chiave scelta da chi scrive nell'indirizzo).
ESITI_OK = {"ok_spazio": "pw_tornei_ok_spazio", "ok_tolto": "ac_spazio_tolto", "ok_regole": "pw_tornei_ok_regole",
            "ok_variante": "pw_tornei_ok_variante", "ok_variante_tolta": "ac_variante_tolta",
            "ok_staff": "pw_tornei_ok_staff", "ok_staff_tolto": "pw_tornei_ok_staff_tolto", "ok_documento": "pw_tornei_ok_documento", "ok_orari": "pw_tornei_ok_orari",
            "ok_ammesso": "pw_tornei_ok_ammesso", "ok_ammesso_senza_dm": "pw_tornei_ok_ammesso_senza_dm",
            "ok_piattaforme": "pw_tornei_ok_piattaforme", "ok_regola": "pw_tornei_ok_regola", "ok_regola_tolta": "pw_tornei_ok_regola_tolta",
            "ok_piattaforma": "pw_tornei_ok_piattaforma", "ok_piattaforma_pc": "pw_tornei_ok_piattaforma_pc"}
# Errori delle varianti: i testi dei comandi hanno segnaposto ({max}), qui servono frasi senza.
ESITI_VARIANTI = {"ac_variante_non_valida": "ac_variante_non_valida", "ac_variante_inesistente": "ac_variante_inesistente",
                  "ac_troppe_varianti": "pw_tornei_err_troppe_varianti", "ac_durata_non_valida": "pw_tornei_err_durata",
                  "ac_orario_troppo_vicino": "pw_tornei_err_vicino"}
# D201: gli errori dell'ammissione a mano (testi senza segnaposto)
ESITI_AMMISSIONE = {"ac_torneo_non_aperto": "ac_torneo_non_aperto", "ac_ammissione_senza_ac": "ac_ammissione_senza_ac", "ac_ammissione_escluso": "ac_ammissione_escluso",
                    "ac_gia_iscritto": "ac_gia_iscritto", "ac_ammissione_non_membro": "ac_ammissione_non_membro", "ac_torneo_pieno": "ac_torneo_pieno", "ac_torneo_sovrapposto": "pw_tornei_err_sovrapposto",
                    "ac_non_staff": "ac_non_staff", "ac_piattaforma_non_valida": "ac_piattaforma_non_valida", "ac_piattaforma_non_ammessa": "ac_piattaforma_non_ammessa",
                    "ac_piattaforma_richiesta": "ac_piattaforma_richiesta", "ac_non_iscritto": "ac_non_iscritto"}
ESITI_ERRORE = frozenset({
    "ac_spazio_endpoint", "ac_spazio_regione", "ac_spazio_bucket", "ac_spazio_credenziali", "ac_spazio_senza_cifratura",
    "ac_spazio_prova_fallita", "ac_spazio_oggetti_presenti", "ac_regola_non_valida", "ac_torneo_sconosciuto", "dati_non_validi",
    "impval_canale_ruolo", "ac_orario_non_valido", "ac_orari_incoerenti", "ac_orario_inizio_mancante", "ac_flusso_gia_partito",
})


async def _e_membro(guild, user_id: int) -> bool:
    """True se la persona è nel server (cache, poi una richiesta a Discord)."""
    if guild.get_member(user_id) is not None:
        return True
    try:
        return await guild.fetch_member(user_id) is not None
    except discord.NotFound:
        return False
    except discord.HTTPException:
        return False


def esito_della_pagina(codice: str) -> tuple[str, bool] | None:
    """`(chiave del testo, è un errore)` o None se il codice non è uno dei nostri."""
    if codice in ESITI_OK:
        return ESITI_OK[codice], False
    if codice in ESITI_VARIANTI:
        return ESITI_VARIANTI[codice], True
    if codice in ESITI_AMMISSIONE:
        return ESITI_AMMISSIONE[codice], True
    if codice in ESITI_ERRORE:
        return ("ac_regola_non_valida" if codice == "dati_non_validi" else codice), True
    return None


def _numero(form, campo: str, minimo: int, massimo: int) -> int | None:
    """Il campo come numero, se ha solo cifre e da `minimo` a `massimo` cifre."""
    testo = str(form.get(campo, "")).strip()
    return int(testo) if testo.isascii() and testo.isdigit() and minimo <= len(testo) <= massimo else None


# Ogni azione della pagina chiama la stessa funzione del comando `/admin-torneo` (D16) e dice l'esito con un codice.
async def _salva_spazio(azione: str, form, guild, utente_id: int) -> str:
    if azione == "togli":
        await spazio.togli_spazio(guild.id)
        return "ok_tolto"
    campi = {n: str(form.get(n, ""))[:300] for n in ("endpoint", "regione", "bucket", "chiave", "segreto")}
    await spazio.imposta_spazio(guild.id, utente_id, **campi)
    return "ok_spazio"


async def _variante_aggiungi(form, guild, torneo: int, utente_id: int, bot) -> str:
    ore = _numero(form, "ore", 1, 5) if str(form.get("ore", "")).strip() else varianti_logic.DURATA_PREDEFINITA_ORE
    if ore is None:
        return "ac_durata_non_valida"
    await servizio.aggiungi_variante(torneo, guild.id, str(form.get("impronta", ""))[:80], ore)
    return "ok_variante"


async def _variante_togli(form, guild, torneo: int, utente_id: int, bot) -> str:
    await servizio.togli_variante(torneo, guild.id, str(form.get("impronta", ""))[:80])
    return "ok_variante_tolta"


async def _canale_staff(form, guild, torneo: int, utente_id: int, bot) -> str:
    if not str(form.get("canale", "")).strip():
        await servizio.imposta_canale_staff(torneo, guild.id, None)
        return "ok_staff_tolto"
    canale = _numero(form, "canale", 1, 20)
    if canale not in {c.id for c in guild.text_channels}:  # un canale di testo di questo server, come nel comando
        return "impval_canale_ruolo"
    await servizio.imposta_canale_staff(torneo, guild.id, canale)
    return "ok_staff"


async def _documento(form, guild, torneo: int, utente_id: int, bot) -> str:
    testo = str(form.get("testo", ""))
    if not testo.strip() or len(testo) > 1000:
        return "ac_regola_non_valida"
    await servizio.imposta_documento(torneo, guild.id, str(form.get("tipo", ""))[:20], testo)
    return "ok_documento"


async def _ammetti(form, guild, torneo: int, utente_id: int, bot) -> str:  # D201: la pagina è solo per admin, quindi staff
    utente = _numero(form, "utente", 15, 20)
    if utente is None:
        return "ac_regola_non_valida"
    if not await _e_membro(guild, utente):  # solo chi è nel server: un ID qualunque non si iscrive
        return "ac_ammissione_non_membro"
    esito = await servizio.ammetti_ritardatario(
        torneo, guild.id, utente, utente_id, e_staff=True, piattaforma=str(form.get("piattaforma", "")) or None
    )
    consegnato = await flusso.avvisa_ammesso(bot, esito["torneo"], utente) if bot is not None else False
    return "ok_ammesso" if consegnato else "ok_ammesso_senza_dm"


async def _piattaforme(form, guild, torneo: int, utente_id: int, bot) -> str:  # D202, come le due sotto
    await servizio.imposta_piattaforme(torneo, guild.id, [str(v)[:20] for v in form.getall("piattaforma", [])[:10]])
    return "ok_piattaforme"


async def _regola(form, guild, torneo: int, utente_id: int, bot) -> str:
    testo = str(form.get("regola", ""))
    if len(testo) > 2000:
        return "ac_regola_non_valida"
    return "ok_regola" if await servizio.imposta_regola_controlli(torneo, guild.id, testo) else "ok_regola_tolta"


async def _piattaforma(form, guild, torneo: int, utente_id: int, bot) -> str:
    utente = _numero(form, "utente", 15, 20)
    if utente is None:
        return "ac_regola_non_valida"
    esito = await servizio.correggi_piattaforma(
        torneo, guild.id, utente, str(form.get("piattaforma", ""))[:20], utente_id, e_staff=True
    )
    return "ok_piattaforma_pc" if esito["nuova"] == "pc" and esito["vecchia"] != "pc" else "ok_piattaforma"


async def _orari(form, guild, torneo: int, utente_id: int, bot) -> str:  # D197
    inizio, fine = str(form.get("inizio", "")).strip(), str(form.get("fine", "")).strip()
    ac = str(form.get("anticheat", ""))
    if len(inizio) > 40 or len(fine) > 40 or ac not in ("", "si", "no"):
        return "ac_regola_non_valida"
    await servizio.imposta_orari(torneo, guild.id, inizio or None, fine or None, ac == "si" if ac else None)
    return "ok_orari"


async def _regole(form, guild, torneo: int, utente_id: int, bot) -> str:
    giorni = _numero(form, "revisione_giorni", 1, 3)
    if giorni is None and str(form.get("revisione_giorni", "")).strip():
        return "ac_regola_non_valida"
    await servizio.imposta_regole(torneo, guild.id, str(form.get("microfono", "")) or None, giorni)
    return "ok_regole"


AZIONI_TORNEO = {
    "variante_aggiungi": _variante_aggiungi, "variante_togli": _variante_togli, "staff": _canale_staff,
    "documento": _documento, "ammetti": _ammetti, "piattaforme": _piattaforme, "regola": _regola,
    "piattaforma": _piattaforma, "orari": _orari, "regole": _regole,
}


def registra_rotte(app: web.Application, *, pagina, errore, server, scrittura, chiave_utente, bot=None) -> None:
    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    async def mostra(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        esito = esito_della_pagina(request.query.get("e", ""))
        tornei = await repo.tornei_server(guild.id, limite=MAX_TORNEI)
        varianti = {r["id"]: await servizio.elenco_varianti(r["id"], guild.id) for r in tornei}
        iscritti = {r["id"]: await flusso.stato_iscritti(r["id"], guild.id, MAX_ISCRITTI_PAGINA) for r in tornei if r["stato"] == "aperto"}  # D201: chi è iscritto e se l'AC è pronto
        for righe in iscritti.values():   # D202: i tipi di account collegati in chiaro per lo staff (solo i tipi)
            for riga in righe:
                riga["tipi_testo"] = ", ".join(piattaforme.ETICHETTE_ACCOUNT[x] for x in riga["tipi_account"])
        return pagina(request, "tornei.html", guild=guild, piattaforme_etichette=list(piattaforme.ETICHETTE.items()), piattaforme_nomi=piattaforme.ETICHETTE, spazio_stato=await spazio.stato_spazio(guild.id), tornei=tornei, iscritti_torneo=iscritti,
                      varianti_torneo=varianti, tipi_documento=ac_logica.DOCUMENTI, esito_tornei=esito,
                      canali_staff=[(c.id, c.name) for c in sorted(guild.text_channels, key=lambda c: c.position)[:MAX_CANALI]])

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
            if azione in ("spazio", "togli"):
                return vai(indietro + await _salva_spazio(azione, form, guild, request[chiave_utente]))
            funzione = AZIONI_TORNEO.get(azione)
            if funzione is not None:
                torneo = _numero(form, "torneo", 1, 18)
                if torneo is None:
                    return vai(indietro + "ac_torneo_sconosciuto")
                return vai(indietro + await funzione(form, guild, torneo, request[chiave_utente], bot))
        except ErroreAC as e:
            return vai(indietro + (e.chiave if e.chiave in ESITI_ERRORE or e.chiave in ESITI_VARIANTI or e.chiave in ESITI_AMMISSIONE else "ac_regola_non_valida"))
        return vai(indietro + "ac_regola_non_valida")

    app.router.add_get(r"/server/{guild_id:\d{1,20}}/tornei", mostra)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/tornei", salva)
