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
            if azione == "spazio":
                campi = {n: str(form.get(n, ""))[:300] for n in ("endpoint", "regione", "bucket", "chiave", "segreto")}
                await spazio.imposta_spazio(guild.id, request[chiave_utente], **campi)
                return vai(indietro + "ok_spazio")
            if azione == "togli":
                await spazio.togli_spazio(guild.id)
                return vai(indietro + "ok_tolto")
            if azione in ("variante_aggiungi", "variante_togli"):  # le stesse funzioni di `/admin-torneo variante`
                torneo = str(form.get("torneo", ""))
                if not (torneo.isascii() and torneo.isdigit() and len(torneo) <= 18):
                    return vai(indietro + "ac_torneo_sconosciuto")
                if azione == "variante_togli":
                    await servizio.togli_variante(int(torneo), guild.id, str(form.get("impronta", ""))[:80])
                    return vai(indietro + "ok_variante_tolta")
                ore = str(form.get("ore", "")).strip() or str(varianti_logic.DURATA_PREDEFINITA_ORE)
                if not (ore.isascii() and ore.isdigit() and len(ore) <= 5):
                    return vai(indietro + "ac_durata_non_valida")
                await servizio.aggiungi_variante(int(torneo), guild.id, str(form.get("impronta", ""))[:80], int(ore))
                return vai(indietro + "ok_variante")
            if azione == "staff":  # la stessa funzione di `/admin-torneo staff` (D16); il canale è uno di testo di questo server, come nel comando
                torneo = str(form.get("torneo", ""))
                if not (torneo.isascii() and torneo.isdigit() and len(torneo) <= 18):
                    return vai(indietro + "ac_torneo_sconosciuto")
                canale = str(form.get("canale", "")).strip()
                if canale and not (canale.isascii() and canale.isdigit() and len(canale) <= 20 and int(canale) in {c.id for c in guild.text_channels}):
                    return vai(indietro + "impval_canale_ruolo")
                await servizio.imposta_canale_staff(int(torneo), guild.id, int(canale) if canale else None)
                return vai(indietro + ("ok_staff" if canale else "ok_staff_tolto"))
            if azione == "documento":  # la stessa funzione di `/admin-torneo documento` (D16): il tipo è uno dei quattro, il testo fino a 1000 caratteri
                torneo = str(form.get("torneo", ""))
                if not (torneo.isascii() and torneo.isdigit() and len(torneo) <= 18):
                    return vai(indietro + "ac_torneo_sconosciuto")
                testo = str(form.get("testo", ""))
                if not testo.strip() or len(testo) > 1000:
                    return vai(indietro + "ac_regola_non_valida")
                await servizio.imposta_documento(int(torneo), guild.id, str(form.get("tipo", ""))[:20], testo)
                return vai(indietro + "ok_documento")
            if azione == "ammetti":  # la stessa funzione di `/admin-torneo ammetti` (D16, D201): la pagina è solo per admin, quindi staff
                torneo, utente = str(form.get("torneo", "")), str(form.get("utente", "")).strip()
                if not (torneo.isascii() and torneo.isdigit() and len(torneo) <= 18):
                    return vai(indietro + "ac_torneo_sconosciuto")
                if not (utente.isascii() and utente.isdigit() and 15 <= len(utente) <= 20):
                    return vai(indietro + "ac_regola_non_valida")
                if not await _e_membro(guild, int(utente)):   # solo chi è nel server: un ID qualunque non si iscrive
                    return vai(indietro + "ac_ammissione_non_membro")
                esito = await servizio.ammetti_ritardatario(int(torneo), guild.id, int(utente), request[chiave_utente], e_staff=True,
                                                            piattaforma=str(form.get("piattaforma", "")) or None)
                consegnato = await flusso.avvisa_ammesso(bot, esito["torneo"], int(utente)) if bot is not None else False
                return vai(indietro + ("ok_ammesso" if consegnato else "ok_ammesso_senza_dm"))
            if azione in ("piattaforme", "regola", "piattaforma"):  # le stesse funzioni di `/admin-torneo piattaforme`, `regola`, `piattaforma` (D16, D202)
                torneo = str(form.get("torneo", ""))
                if not (torneo.isascii() and torneo.isdigit() and len(torneo) <= 18):
                    return vai(indietro + "ac_torneo_sconosciuto")
                if azione == "piattaforme":
                    await servizio.imposta_piattaforme(int(torneo), guild.id, [str(v)[:20] for v in form.getall("piattaforma", [])[:10]])
                    return vai(indietro + "ok_piattaforme")
                if azione == "regola":
                    testo = str(form.get("regola", ""))
                    if len(testo) > 2000:
                        return vai(indietro + "ac_regola_non_valida")
                    return vai(indietro + ("ok_regola" if await servizio.imposta_regola_controlli(int(torneo), guild.id, testo) else "ok_regola_tolta"))
                utente = str(form.get("utente", "")).strip()
                if not (utente.isascii() and utente.isdigit() and 15 <= len(utente) <= 20):
                    return vai(indietro + "ac_regola_non_valida")
                esito = await servizio.correggi_piattaforma(int(torneo), guild.id, int(utente), str(form.get("piattaforma", ""))[:20], request[chiave_utente], e_staff=True)
                return vai(indietro + ("ok_piattaforma_pc" if esito["nuova"] == "pc" and esito["vecchia"] != "pc" else "ok_piattaforma"))
            if azione == "orari":  # la stessa funzione di `/admin-torneo impostazioni` per inizio, fine e AC (D16, D197)
                torneo = str(form.get("torneo", ""))
                if not (torneo.isascii() and torneo.isdigit() and len(torneo) <= 18):
                    return vai(indietro + "ac_torneo_sconosciuto")
                inizio, fine = str(form.get("inizio", "")).strip(), str(form.get("fine", "")).strip()
                ac = str(form.get("anticheat", ""))
                if len(inizio) > 40 or len(fine) > 40 or ac not in ("", "si", "no"):
                    return vai(indietro + "ac_regola_non_valida")
                await servizio.imposta_orari(int(torneo), guild.id, inizio or None, fine or None, None if not ac else ac == "si")
                return vai(indietro + "ok_orari")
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
            return vai(indietro + (e.chiave if e.chiave in ESITI_ERRORE or e.chiave in ESITI_VARIANTI or e.chiave in ESITI_AMMISSIONE else "ac_regola_non_valida"))
        return vai(indietro + "ac_regola_non_valida")

    app.router.add_get(r"/server/{guild_id:\d{1,20}}/tornei", mostra)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/tornei", salva)
