"""
core/anticheat/iyokai_ac_api.py
===============================
Le rotte `/api/ac/` del programma iYokai AC (D164). Usano il token del dispositivo di iYokai Desktop (stesso accoppiamento,
stessi limiti di corpo): chi manda è sempre la persona del token. Tutto passa da `core/anticheat/iyokai_ac_servizio.py` e `core/anticheat/ac_registrazioni_servizio.py`. Il contratto per il client è in
`revisione/02-piano/CONTRATTO_API_AC.md`. `GET /api/ac/elenco` dà l'elenco firmato letto da `core/anticheat/ac_elenco_file.py`.
Funzioni coperte: SPEC D.17 (#108, D167)
Dipende da: core/anticheat/iyokai_ac_servizio.py, core/app/desktop_api.py (le registra)
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from datetime import datetime, timezone

from aiohttp import web

from core import ac_ban
from core import ac_build_servizio as build
from core import ac_controllo as controllo
from core import ac_elenco_file
from core import ac_registrazioni_servizio as registrazioni
from core import tornei_sessione_api as sessione_api
from core import ac_dettagli_servizio as dettagli
from core import ac_rischio_logic as rischio
from core import ac_spazio_servizio as spazio
from core import account_segnali
from core import iyokai_ac_servizio as servizio
from core import tornei_flusso_logic as flusso_logica
from core import tornei_punteggi_servizio as punteggi
from core.i18n import lingua_risposta, t
from core import iyokai_ac_logic as logica
from core.iyokai_ac_logic import ErroreAC
from core.repositories.tornei_repo import tornei_repo as repo
from core.web_panel_logic import LimiteFrequenza, id_nel_percorso

logger = logging.getLogger("iyokai.ac_api")


async def _avviso_nello_storico(bot, esito: dict, utente: int) -> None:
    """D190 §8: il verdetto sospetto o il rischio del rapporto restano come avviso nello storico del giocatore del server del torneo. Non ferma mai la risposta."""
    from core import avvisi_giocatore

    guild_id = esito["torneo"]["guild_id"]
    guild = bot.get_guild(guild_id)
    try:
        lingua = await lingua_risposta(guild_id, pubblica=True)
        val = esito.get("rischio")
        if esito.get("non_firmato"):
            dettaglio = t("avviso_ac_non_firmato", lingua, torneo=esito["torneo"]["nome"][:80], match=esito["match"]["nome"][:80],
                          motivo=t(f"ac_motivo_{esito['non_firmato']}", lingua))
        elif val is not None:
            dettaglio = t("avviso_ac_rischio", lingua, livello=t(f"ac_livello_{val.livello}", lingua), punteggio=val.punteggio,
                          torneo=esito["torneo"]["nome"][:80], match=esito["match"]["nome"][:80],
                          segnali=rischio.segnali_leggibili([{"nome": s.nome, "peso": s.peso} for s in val.segnali],
                                                            testo=lambda nome: t(f"ac_segnale_{nome}", lingua))[:400])
        else:
            dettaglio = t("avviso_ac_dettaglio", lingua, torneo=esito["torneo"]["nome"][:80], match=esito["match"]["nome"][:80])
        await avvisi_giocatore.registra(
            guild_id, utente, avvisi_giocatore.FONTE_AC, dettaglio, bot_id=guild.me.id if guild else bot.user.id, lingua=lingua
        )
        await servizio.avvisa_staff_torneo(bot, esito["torneo"], t("ac_staff_titolo", lingua, utente=utente), dettaglio)
    except Exception as errore:
        logger.warning("Avviso AC non scritto nello storico (%s).", type(errore).__name__)


async def _avvisa_rischio(bot, esito: dict, utente: int) -> None:
    """Rischio sopra la soglia: avviso nello storico per lo staff; se è «alto» anche all'owner, che decide (di norma con `/owner system ban-rete`)."""
    await _avviso_nello_storico(bot, esito, utente)
    if esito["rischio"] is not None and esito["rischio"].livello == "alto":
        lingua = await lingua_risposta(None, utente)
        await servizio.avvisa_sospetto(bot, t("ac_avviso_owner_alto", lingua, punteggio=esito["rischio"].punteggio,
                                              torneo=esito["torneo"]["nome"][:80], match=esito["match"]["nome"][:80], utente=str(utente)))


async def _avvisa_copie(bot, esito: dict, utente: int) -> None:
    """Copie dei file dell'AC trovate dalla pulizia: avviso allo staff del torneo con l'utente e i percorsi (decide lo staff). Non ferma mai la risposta."""
    torneo = esito["torneo"]
    try:
        lingua = await lingua_risposta(torneo["guild_id"], pubblica=True)
        righe = "\n".join(f"`{c['percorso'][:120]}`" + ("" if c.get("tolta", True) else " ⚠") for c in esito["copie_trovate"][:10])
        altre = len(esito["copie_trovate"]) + esito["copie_omesse"] - min(10, len(esito["copie_trovate"]))
        testo = t("ac_copie_trovate_testo", lingua, utente=str(utente), torneo=torneo["nome"][:80], numero=len(esito["copie_trovate"]) + esito["copie_omesse"])
        testo = f"{testo}\n{righe}" + (f"\n+{altre}" if altre > 0 else "")
        await servizio.avvisa_staff_torneo(bot, torneo, t("ac_copie_trovate_titolo", lingua), testo[:4000])
    except Exception as errore:
        logger.warning("Avviso delle copie dell'AC non mandato (%s).", type(errore).__name__)


_bot_tornei = None   # il bot per gli avvisi dell'esclusione (D197); lo mette registra()


async def _escludi_dal_torneo(man) -> None:
    """Gancio di `ac_controllo.al_manomissione`: esclusione di giocatore e squadra dal flusso tornei (TR1), poi gli avvisi."""
    try:
        from core import tornei_flusso_servizio as flusso
    except ImportError:   # il flusso tornei non c'è ancora: la prova resta in ac_manomissioni e lo staff la vede
        return
    if _bot_tornei is not None:   # D232: il ban da tutti i tornei lo decide il proprietario
        await servizio.avvisa_sospetto(_bot_tornei, t("ac_ban_avviso_manomissione", await lingua_risposta(None, None), utente=man.user_id,
                                                      torneo=man.torneo_id, causa=man.causa))
    esito = await flusso.escludi_per_manomissione(man.torneo_id, man.user_id)
    if esito is not None and _bot_tornei is not None:
        await flusso.notifica_esclusioni(_bot_tornei, [esito])


async def _al_ban(torneo_id: int, user_id: int, esito: ac_ban.Esito) -> None:
    """Gancio di `ac_ban.al_ban` (D232): chi è fermato esce dal torneo; il perché lo legge solo il proprietario, senza l'indirizzo di rete."""
    from core import tornei_flusso_servizio as flusso

    if _bot_tornei is None:
        return
    if esito.avviso:
        lingua = await lingua_risposta(None, None)
        pezzi = ", ".join(t(f"ac_ban_pezzo_{p}", lingua) for p in esito.pezzi) or "-"
        testo = t(f"ac_ban_avviso_{esito.avviso}", lingua, utente=user_id, altro=esito.altri[0] if esito.altri else 0, pezzi=pezzi)
        testo += "\n" + t("ac_ban_stessa_rete", lingua) if esito.rete else ""
        testo += "\n" + t("ac_ban_riammesso", lingua, torneo=torneo_id) if esito.riammesso else ""
        await servizio.avvisa_sospetto(_bot_tornei, testo)
    if esito.bloccato and (fuori := await flusso.escludi_per_ban(torneo_id, user_id)) is not None:
        await flusso.notifica_esclusioni(_bot_tornei, [fuori])


async def _segnale_staff(torneo_id: int, user_id: int, tipo: str, dati: dict) -> None:
    """Gancio di `ac_controllo.al_segnale`: avviso allo staff del torneo (`ac_staff_segnale_<tipo>`, tipi in `ac_controllo.SEGNALI`). Mai esclusione."""
    torneo = await repo.torneo(torneo_id)
    if torneo is None or _bot_tornei is None:
        return
    lingua = await lingua_risposta(torneo["guild_id"], pubblica=True)
    quando = ", ".join(f"{q['ora']} ({q['ms']} ms)" for q in dati.get("quando", [])[:5])
    # Il dettaglio è fatto dal server (nomi fissi, numeri, esadecimali corti): niente testo scritto dal giocatore.
    dettaglio = ", ".join(str(x)[:64] for x in (dati.get("differenze") or dati.get("dettaglio") or [])[:8])
    testo = t(f"ac_staff_segnale_{tipo}", lingua, utente=str(user_id), torneo=torneo["nome"][:80], volte=dati.get("volte", 0),
              quando=quando or "-", dettaglio=dettaglio or "-")
    await servizio.avvisa_staff_torneo(_bot_tornei, torneo, t("ac_staff_segnale_titolo", lingua), testo[:4000])


async def _segnala_copie(bot, esito: dict, utente: int) -> None:
    """Copie trovate dalla pulizia: l'avviso del flusso tornei (`avvisa_copia_trovata`), o il nostro con i percorsi se non c'è."""
    try:
        from core import tornei_flusso_servizio as flusso
    except ImportError:
        await _avvisa_copie(bot, esito, utente)
        return
    try:
        await flusso.avvisa_copia_trovata(bot, esito["torneo"]["id"], utente, len(esito["copie_trovate"]) + esito["copie_omesse"])
    except Exception as errore:
        logger.warning("Avviso delle copie dell'AC non mandato (%s).", type(errore).__name__)


def registra(app: web.Application, *, bot, protetta, chiave_utente, corpo_json, json_ris, errore, ip, url_pannello: str = "", chiave_impronta: str = "") -> None:  # noqa: C901 (contiene le rotte: ognuna è una funzione a sé)
    from core.desktop_api import CHIAVE_PIATTAFORMA  # qui dentro: desktop_api registra queste rotte e non può essere importato in cima
    from core.desktop_logic import MODULO_ANDROID

    global _bot_tornei
    _bot_tornei = bot
    controllo.al_manomissione(_escludi_dal_torneo)
    controllo.al_segnale(_segnale_staff)
    ac_ban.al_ban(_al_ban)

    def _modulo_vietato_al_telefono(request: web.Request, modulo) -> bool:
        """Un telefono Android può dare il consenso solo al modulo `tornei` (D193): l'anti-cheat è di Windows."""
        return request.get(CHIAVE_PIATTAFORMA) == "android" and modulo != MODULO_ANDROID

    limite_verdetto = LimiteFrequenza(12, 60)  # il programma manda un verdetto ogni 30 secondi circa
    limite_consenso = LimiteFrequenza(20, 60)
    limite_lettura = LimiteFrequenza(30, 60)

    def _errore_ac(e: ErroreAC) -> web.Response:
        stato = 404 if e.chiave in ("ac_torneo_sconosciuto", "ac_match_sconosciuto") else 409 if e.chiave in (
            "ac_match_non_attivo", "ac_consenso_mancante", "ac_informativa_cambiata", "ac_risultato_gia_chiuso", "ac_niente_da_confermare",
            "ac_niente_da_contestare", "ac_match_stato", "ac_impronta_diversa", "ac_modulo_non_disponibile", "ac_richiesta_chiusa", "ac_richiesta_scaduta", "ac_nessuna_richiesta",
            "ac_destinazione_assente", "ac_variante_sconosciuta", "ac_variante_scaduta", "ac_manomissione", "ac_variante_ritirata",
            "ac_hardware_bannato", "ac_build_non_ammessa", "ac_build_non_pronta", "ac_torneo_in_corso", "ac_riserva_vuota", "ac_build_scaduta", "ac_sessione_assente", "ac_quota_ripiego", "ac_pezzo_gia_verificato", "ac_oggetto_non_trovato") else 400
        if e.chiave in ("ac_verifica_non_riuscita", "ac_torneo_chiave_mancante"):
            stato = 503  # lo spazio non risponde: il client riprova, nessuna decisione
        return errore(stato, e.chiave)

    async def tornei(request: web.Request) -> web.Response:
        utente = request[chiave_utente]
        if not limite_lettura.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        attivi = {m["torneo_id"]: m["id"] for m in await repo.match_attivi_della_persona(utente)}
        elenco = []
        for riga in await repo.tornei_della_persona(utente):
            elenco.append({
                "id": riga["id"], "nome": riga["nome"], "gioco": riga["gioco"], "regole": riga["regole"],
                "consenso": {m: await servizio.stato_consenso(utente, riga, m) for m in logica.MODULI}, "match_attivo": attivi.get(riga["id"]),
                "dichiarazione": servizio.dichiarazione(riga), "microfono": riga["microfono"], "revisione_giorni": riga["revisione_giorni"],
                **flusso_logica.campi_flusso(riga), "piattaforma": riga["piattaforma"],
            })
            if riga["piattaforma"] != "pc":   # D202: senza AC per chi non gioca da PC: il Desktop non chiede consenso né pacchetto
                elenco[-1].update({"ac_richiesto": False, "riavvio_alle": None, "consenso_entro": None})
        esclusi = [{"torneo": r["torneo_id"], "nome": r["nome"], "motivo": r["motivo"], "con_la_squadra": r["squadra_di"] is not None}
                   for r in await repo.esclusioni_persona(utente)]
        chiusi = [{"id": r["id"], "nome": r["nome"], "chiuso_il": r["chiuso_il"].isoformat()} for r in await repo.tornei_chiusi_persona(utente)]
        return json_ris({"tornei": elenco, "esclusi": esclusi, "chiusi": chiusi, "ora_server": datetime.now(timezone.utc).isoformat()})

    async def consenso(request: web.Request) -> web.Response:
        utente = request[chiave_utente]
        if not limite_consenso.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        dati = await corpo_json(request)
        if dati is None or isinstance(dati.get("torneo"), bool) or not isinstance(dati.get("torneo"), int) \
                or not isinstance(dati.get("versione"), str) or not isinstance(dati.get("invio_partner", False), bool):
            return errore(400, "dati_non_validi")
        if _modulo_vietato_al_telefono(request, dati.get("modulo", logica.MODULO_TORNEI)):
            return errore(403, "solo_windows")
        try:
            esito = await servizio.accetta_consenso(
                utente, dati["torneo"], dati["versione"], dati.get("invio_partner", False),
                modulo=dati.get("modulo", logica.MODULO_TORNEI), durata_minuti=dati.get("durata_minuti", logica.DURATA_PREDEFINITA))
        except ErroreAC as e:
            return _errore_ac(e)
        return json_ris({"cosa": esito["cosa"], "scade_il": esito["scade_il"].isoformat()})

    async def revoca(request: web.Request) -> web.Response:
        utente = request[chiave_utente]
        if not limite_consenso.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        torneo_id = id_nel_percorso(request.match_info["torneo"])
        if torneo_id is None:
            return errore(400, "dati_non_validi")
        modulo = request.query.get("modulo", logica.MODULO_TORNEI)
        if modulo not in logica.MODULI:
            return errore(400, "dati_non_validi")
        if _modulo_vietato_al_telefono(request, modulo):
            return errore(403, "solo_windows")
        return json_ris({"revocato": await servizio.revoca_consenso(utente, torneo_id, modulo)})

    async def codice(request: web.Request) -> web.Response:
        """Il codice del torneo dato al briefing: iscrive e restituisce i documenti di quel torneo."""
        utente = request[chiave_utente]
        dati = await corpo_json(request)
        if dati is None:
            return errore(413, "corpo_non_valido")
        try:
            esito = await servizio.entra_con_codice(utente, dati.get("codice"), ip(request))
        except ErroreAC as e:
            return errore(429 if e.chiave == "ac_troppi_tentativi" else 404, e.chiave)
        t_ = esito["torneo"]
        return json_ris({"torneo": {"id": t_["id"], "nome": t_["nome"], "gioco": t_["gioco"], "privato": t_["privato"]},
                         "dichiarazione": esito["dichiarazione"]})

    async def verdetto(request: web.Request) -> web.Response:
        utente = request[chiave_utente]
        if not limite_verdetto.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        dati = await corpo_json(request)
        if dati is None:
            return errore(413, "corpo_non_valido")
        try:
            esito = await servizio.registra_verdetto(utente, dati)
        except ErroreAC as e:
            return _errore_ac(e)
        if esito["esito"] == "sospetto":
            lingua = await lingua_risposta(None, utente)
            await servizio.avvisa_sospetto(bot, t("ac_avviso_owner", lingua, torneo=esito["torneo"]["nome"][:80],
                                                  match=esito["match"]["nome"][:80], utente=str(utente)))
            await _avviso_nello_storico(bot, esito, utente)  # D190 §8
        return json_ris({"esito": esito["esito"], "segnalato": any(r["stato"] == "in_coda" for r in esito["segnalazioni"])})

    limite_nonce = LimiteFrequenza(12, 60)

    async def nonce(request: web.Request) -> web.Response:
        """Un nonce monouso per il prossimo rapporto firmato (vale 10 minuti)."""
        utente = request[chiave_utente]
        if not limite_nonce.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        dati = await servizio.emetti_nonce(utente)
        servito = await asyncio.to_thread(ac_elenco_file.servito, os.environ)
        if servito is not None:
            dati["elenco"] = servito.sha256   # il Desktop manda l'elenco al servizio se non è quello che ha già mandato
        return json_ris(dati)

    limite_elenco = LimiteFrequenza(6, 60)

    async def elenco(request: web.Request) -> web.Response:
        """L'elenco firmato di iYokai AC, testo ASCII così com'è (D165): lo controlla il servizio, che ha la chiave pubblica."""
        utente = request[chiave_utente]
        if not limite_elenco.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        servito = await asyncio.to_thread(ac_elenco_file.servito, os.environ)
        if servito is None:
            return errore(404, "ac_elenco_assente")
        return web.Response(body=servito.testo, content_type="text/plain", headers={"X-Elenco-Sha256": servito.sha256, "Cache-Control": "no-store"})

    limite_pacchetto = LimiteFrequenza(6, 60)   # il Desktop riprova finché la build non è pronta

    async def pacchetto(request: web.Request) -> web.Response:
        """`?torneo=N`: il manifesto firmato della build per questo giocatore e un nonce (D197). Solo per chi è iscritto a un torneo con l'AC."""
        utente = request[chiave_utente]
        if not limite_pacchetto.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        torneo_id = id_nel_percorso(request.query.get("torneo", ""))
        if torneo_id is None:
            return errore(400, "dati_non_validi")
        try:
            return json_ris(await build.pacchetto(utente, torneo_id))
        except ErroreAC as e:  # `ac_build_non_pronta` (409): il costruttore la sta facendo, il Desktop riprova tra 30 secondi
            return _errore_ac(e)

    limite_sessione = LimiteFrequenza(6, 60)

    async def sessione(request: web.Request) -> web.Response:
        """`{torneo, sfida, chiave, fornitore, build, firma_build}`: la chiave del torneo nata nel servizio, firmata col segreto della build."""
        utente = request[chiave_utente]
        if not limite_sessione.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        dati = await corpo_json(request)
        if dati is None:
            return errore(413, "corpo_non_valido")
        try:
            return json_ris(await build.registra_sessione(utente, dati))
        except ErroreAC as e:
            return _errore_ac(e)

    async def controlla_pc(request: web.Request) -> web.Response:
        """`{torneo, risposta}`: il rapporto firmato della sessione appena nata, contro i ban dell'hardware (D232)."""
        utente = request[chiave_utente]
        if not limite_sessione.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        dati = await servizio.leggi_corpo_rapporto(request)
        if dati is None:
            return errore(413, "corpo_non_valido")
        # Cifrato, lo legge solo il proprietario (D67, D183). Prima del controllo, che cerca i bannati sulla stessa rete.
        await account_segnali.registra(utente, ip(request), None, account_segnali.FONTE_DESKTOP, chiave_impronta)
        try:
            return json_ris(await servizio.controlla_pc(utente, dati))
        except ErroreAC as e:
            return _errore_ac(e)

    async def attiva(request: web.Request) -> web.Response:
        """`{torneo, segreto}`: il segreto aperto dal TPM (ActivateCredential) per la AIK della sessione (D205)."""
        utente = request[chiave_utente]
        if not limite_sessione.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        dati = await corpo_json(request)
        if dati is None:
            return errore(413, "corpo_non_valido")
        try:
            return json_ris(await build.attiva_aik(utente, dati))
        except ErroreAC as e:
            return _errore_ac(e)

    limite_torneo = LimiteFrequenza(10, 60)   # apertura, riavvio, pulizia: poche volte per torneo

    async def autorizza_torneo(request: web.Request) -> web.Response:
        """`{torneo, azione, sfida, build, sessione}`: il messaggio firmato per il servizio AC (D210). Mai senza i controlli del server."""
        utente = request[chiave_utente]
        if not limite_torneo.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        dati = await corpo_json(request)
        if dati is None:
            return errore(413, "corpo_non_valido")
        try:
            return json_ris(await build.autorizza_torneo(utente, dati))
        except ErroreAC as e:
            return _errore_ac(e)

    async def pulizia(request: web.Request) -> web.Response:
        """`{torneo, risposta}`: il rapporto finale della pulizia, firmato. Le copie trovate vanno allo staff del torneo (solo un avviso)."""
        utente = request[chiave_utente]
        if not limite_sessione.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        dati = await servizio.leggi_corpo_rapporto(request)
        if dati is None:
            return errore(413, "corpo_non_valido")
        try:
            esito = await build.registra_pulizia(utente, dati)
        except ErroreAC as e:
            return _errore_ac(e)
        if esito["nuova"] and esito["esito"] == controllo.ESITO_COPIA:
            await _segnala_copie(bot, esito, utente)
        return json_ris({"pulizia": "registrata", "copie_trovate": len(esito["copie_trovate"]) + esito["copie_omesse"]})

    limite_domanda = LimiteFrequenza(12, 60)   # il Desktop chiede una volta al minuto e risponde subito

    async def domanda(request: web.Request) -> web.Response:
        """`?torneo=N`: una domanda a sorpresa (D187) se è il momento, altrimenti `{domanda: null, tra}`."""
        utente = request[chiave_utente]
        if not limite_domanda.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        torneo_id = id_nel_percorso(request.query.get("torneo", ""))
        if torneo_id is None:
            return errore(400, "dati_non_validi")
        try:
            return json_ris(await build.domanda(utente, torneo_id))
        except ErroreAC as e:
            return _errore_ac(e)

    async def risposta_domanda(request: web.Request) -> web.Response:
        """`{id, firma}`: la risposta del servizio, a tempo misurato dal server."""
        utente = request[chiave_utente]
        if not limite_domanda.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        dati = await corpo_json(request)
        if dati is None:
            return errore(413, "corpo_non_valido")
        try:
            return json_ris(await build.risposta(utente, dati))
        except ErroreAC as e:
            return _errore_ac(e)

    limite_rapporto = LimiteFrequenza(6, 60)  # il rapporto completo si manda a fine match e a ogni riavvio del controllo: poche volte

    async def rapporto(request: web.Request) -> web.Response:
        """`{"match": id, "versione_client": "...", "risposta": "<le 4 righe di RAPPORTO, tali e quali>"}` fino a 1 MB. Senza firma valida non entra nel punteggio."""
        utente = request[chiave_utente]
        if not limite_rapporto.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        dati = await servizio.leggi_corpo_rapporto(request)
        if dati is None:
            return errore(413, "corpo_non_valido")
        try:
            esito = await servizio.registra_rapporto(utente, dati)
        except ErroreAC as e:
            return _errore_ac(e)
        if esito["da_avvisare"]:
            await _avvisa_rischio(bot, esito, utente)
        if esito["non_firmato"]:  # il programma deve saperlo: nonce nuovo e riprovare; il motivo è un codice, mai un dettaglio interno
            return json_ris({"esito": "non_firmato", "motivo": esito["non_firmato"]})
        return json_ris({"esito": esito["esito"], "abi": esito["verdetto"]["abi"], "mancanti": list(esito["mancanti"]),
                         "scartati": esito["scartati"]})  # il punteggio non esce mai verso il giocatore

    limite_risultato = LimiteFrequenza(10, 60)

    async def _iscritto_al_torneo(utente: int, torneo_id: int) -> bool:
        return await repo.e_iscritto(torneo_id, utente)

    async def risultato(request: web.Request) -> web.Response:
        """Fine partita: `{match, fonte: "ufficiale", nome_fonte, payload, squadre}` oppure `{match, fonte: "capitano", punteggi, screenshot}`."""
        utente = request[chiave_utente]
        if not limite_risultato.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        dati = await corpo_json(request)
        if dati is None or isinstance(dati.get("match"), bool) or not isinstance(dati.get("match"), int):
            return errore(400, "dati_non_validi")
        try:
            if dati.get("fonte") == "ufficiale":
                riga = await punteggi.risultato_ufficiale(utente, dati["match"], str(dati.get("nome_fonte", "")), dati.get("payload"), dati.get("squadre"))
            else:
                riga = await punteggi.dichiara_risultato(utente, dati["match"], dati.get("punteggi"), str(dati.get("fonte", "")), dati.get("screenshot", ""))
        except ErroreAC as e:
            return _errore_ac(e)
        return json_ris({"stato": riga["stato"], "fonte": riga["fonte"]})

    async def risultato_azione(request: web.Request, azione: str) -> web.Response:
        """Conferma o contestazione (con `{motivo}`) di un risultato dichiarato dall'avversario."""
        utente = request[chiave_utente]
        if not limite_risultato.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        match_id = id_nel_percorso(request.match_info["match"])
        if match_id is None:
            return errore(400, "dati_non_validi")
        try:
            if azione == "conferma":
                await punteggi.conferma_risultato(utente, match_id)
            else:
                dati = await corpo_json(request)
                await punteggi.contesta_risultato(utente, match_id, (dati or {}).get("motivo", ""))
        except ErroreAC as e:
            return _errore_ac(e)
        return json_ris({"ok": True})

    async def _torneo_visibile(request: web.Request):
        """Il torneo se la persona è iscritta o lo organizza; per tutti gli altri la stessa 404."""
        utente = request[chiave_utente]
        torneo_id = id_nel_percorso(request.match_info["torneo"])
        if torneo_id is None:
            return None
        torneo = await repo.torneo(torneo_id)
        if torneo is None or not (await _iscritto_al_torneo(utente, torneo_id) or torneo["organizzatore_id"] == utente):
            return None
        return torneo

    async def classifica(request: web.Request) -> web.Response:
        """La classifica con i nomi visibili. `ETag` sul contenuto: con `If-None-Match` uguale risponde 304 senza corpo (polling leggero)."""
        if not limite_lettura.consenti(str(request[chiave_utente])):
            return errore(429, "troppe_richieste")
        torneo = await _torneo_visibile(request)
        if torneo is None:
            return errore(404, "ac_torneo_sconosciuto")
        dati = await dettagli.classifica_con_nomi(bot, torneo)
        etag = f'"{dati["etag"]}"'
        if request.headers.get("If-None-Match") == etag:
            return web.Response(status=304, headers={"ETag": etag})
        risposta = json_ris(dati)
        risposta.headers["ETag"] = etag
        return risposta

    async def match_dettagli(request: web.Request) -> web.Response:
        """Per il giocatore del match (e per chi organizza o modera): avversari, squadre, orario, microfono e fine della revisione."""
        utente = request[chiave_utente]
        if not limite_lettura.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        match_id = id_nel_percorso(request.match_info["match"])
        if match_id is None:
            return errore(400, "dati_non_validi")
        try:
            return json_ris(await dettagli.dettagli_match(bot, utente, match_id))
        except ErroreAC as e:
            return _errore_ac(e)

    async def diretta(request: web.Request) -> web.StreamResponse:
        """
        La classifica in tempo reale (SSE): a ogni risultato valido un evento con `id` (l'impronta del contenuto), un battito ogni 25
        secondi. Chi si ricollega con `Last-Event-ID` uguale all'ultimo non riceve di nuovo la stessa classifica. Al massimo 3
        connessioni per persona.
        """
        utente = request[chiave_utente]
        if not limite_lettura.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        torneo = await _torneo_visibile(request)
        coda = punteggi.diretta.iscriviti(torneo["id"], utente) if torneo else None
        if torneo is None or coda is None:
            return errore(404 if torneo is None else 429, "ac_torneo_sconosciuto" if torneo is None else "troppe_connessioni")
        risposta = web.StreamResponse(headers={"Content-Type": "text/event-stream", "Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
        await risposta.prepare(request)

        async def manda(dati: dict) -> None:
            await risposta.write(f"id: {dati['etag']}\ndata: ".encode() + json.dumps(dati, ensure_ascii=False).encode() + b"\n\n")

        try:
            ultimo = request.headers.get("Last-Event-ID", "")
            attuale = await dettagli.classifica_con_nomi(bot, torneo)
            if ultimo != attuale["etag"]:
                await manda(attuale)
            else:
                await risposta.write(b": uguale\n\n")
            while True:
                try:
                    await asyncio.wait_for(coda.get(), timeout=25)
                    await manda(await dettagli.classifica_con_nomi(bot, torneo))
                except asyncio.TimeoutError:
                    await risposta.write(b": battito\n\n")
        except (ConnectionResetError, asyncio.CancelledError):
            pass
        finally:
            punteggi.diretta.togli(torneo["id"], coda)
        return risposta

    limite_pezzi = LimiteFrequenza(30, 60)  # un pezzo ogni minuto circa, con margine

    async def impronta(request: web.Request) -> web.Response:
        """Durante il match: `{match, numero, sha256}`. Il servizio non riceve mai il video, solo l'impronta del pezzo appena chiuso."""
        utente = request[chiave_utente]
        if not limite_pezzi.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        dati = await corpo_json(request)
        if dati is None:
            return errore(413, "corpo_non_valido")
        try:
            return json_ris({"esito": await registrazioni.registra_impronta(utente, dati)})
        except ErroreAC as e:
            return _errore_ac(e)

    async def richiesta_moderatore(request: web.Request) -> web.Response:
        """Il moderatore chiede la registrazione di un giocatore: `{match, giocatore, motivo}`. Per chi non è moderatore è sempre la stessa 404."""
        utente = request[chiave_utente]
        if not limite_consenso.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        dati = await corpo_json(request)
        if dati is None or any(isinstance(dati.get(k), bool) or not isinstance(dati.get(k), int) for k in ("match", "giocatore")):
            return errore(400, "dati_non_validi")
        try:
            riga = await registrazioni.richiedi_registrazione(bot, utente, dati["match"], dati["giocatore"], dati.get("motivo"))
        except ErroreAC as e:
            return _errore_ac(e)
        return json_ris({"stato": riga["stato"], "scade_il": riga["scade_il"].isoformat()})

    async def regola_registrazione(request: web.Request) -> web.Response:
        """Il moderatore imposta la regola del torneo: `{torneo, da_turno|null, giorni}`."""
        utente = request[chiave_utente]
        if not limite_consenso.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        dati = await corpo_json(request)
        if dati is None or isinstance(dati.get("torneo"), bool) or not isinstance(dati.get("torneo"), int):
            return errore(400, "dati_non_validi")
        try:
            await registrazioni.imposta_regola(bot, utente, dati["torneo"], dati.get("da_turno"), dati.get("giorni", registrazioni.GIORNI_PREDEFINITI))
        except ErroreAC as e:
            return _errore_ac(e)
        return json_ris({"ok": True})

    async def stato_richiesta(request: web.Request) -> web.Response:
        """Il giocatore vede la sua richiesta di registrazione per il match (o 404 se non ce n'è)."""
        utente = request[chiave_utente]
        if not limite_lettura.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        match_id = id_nel_percorso(request.match_info["match"])
        if match_id is None:
            return errore(400, "dati_non_validi")
        stato = await registrazioni.stato_richiesta(match_id, utente)
        return json_ris(stato) if stato else errore(404, "ac_nessuna_richiesta")

    async def caricamento(request: web.Request) -> web.Response:
        """Il giocatore ha caricato un pezzo richiesto: `{match, numero, sha256}`. Se non coincide o è fuori tempo, la richiesta va ai moderatori."""
        utente = request[chiave_utente]
        if not limite_pezzi.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        dati = await corpo_json(request)
        if dati is None:
            return errore(413, "corpo_non_valido")
        try:
            richiesta, esito = await registrazioni.registra_caricamento(utente, dati)
        except ErroreAC as e:
            if e.chiave == "ac_richiesta_scaduta":
                await registrazioni.controlla_scadute(bot)  # il caricamento fuori tempo arriva ai moderatori
            return _errore_ac(e)
        if esito == "diverso":
            await registrazioni.segnala(bot, richiesta, "diverso")
        return json_ris({"esito": esito})

    app.router.add_post("/api/ac/registrazione/impronta", protetta(impronta))
    app.router.add_post("/api/ac/registrazione/richiesta", protetta(richiesta_moderatore))
    app.router.add_post("/api/ac/registrazione/regola", protetta(regola_registrazione))
    app.router.add_get("/api/ac/registrazione/richiesta/{match}", protetta(stato_richiesta))
    app.router.add_post("/api/ac/registrazione/caricamento", protetta(caricamento))

    async def destinazione(request: web.Request) -> web.Response:
        """`{match, pezzi: [{numero, byte, sha256}]}` -> URL firmati (PUT, 15 minuti) per i pezzi richiesti (D167)."""
        utente = request[chiave_utente]
        if not limite_pezzi.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        dati = await corpo_json(request)
        if dati is None:
            return errore(413, "corpo_non_valido")
        try:
            return json_ris(await spazio.destinazioni(utente, dati))
        except ErroreAC as e:
            return _errore_ac(e)

    limite_visione = LimiteFrequenza(20, 60)

    async def visione(request: web.Request) -> web.Response:
        """Per i moderatori: `{match, giocatore}` -> URL firmati in lettura (15 minuti). Per tutti gli altri la stessa 404."""
        utente = request[chiave_utente]
        if not limite_visione.consenti(str(utente)):
            return errore(429, "troppe_richieste")
        dati = await corpo_json(request)
        if dati is None or any(isinstance(dati.get(k), bool) or not isinstance(dati.get(k), int) for k in ("match", "giocatore")):
            return errore(400, "dati_non_validi")
        try:
            return json_ris({"pezzi": await spazio.visione(bot, utente, dati["match"], dati["giocatore"], url_pannello)})
        except ErroreAC as e:
            return _errore_ac(e)

    limite_deposito = LimiteFrequenza(120, 60)  # per indirizzo: l'URL firmato è l'unica credenziale

    async def _riga_deposito(request: web.Request, azione: str):
        if not limite_deposito.consenti(ip(request)):
            return None
        dati = spazio.leggi_token(request.match_info["token"])
        return await spazio.riga_del_token(dati, azione) if dati else None

    async def deposito_scrivi(request: web.Request) -> web.Response:
        """Ripiego sul nostro server: il pezzo arriva in streaming, peso e impronta vincolati. Stessa 404 per token falso o scaduto."""
        riga = await _riga_deposito(request, "put")
        if riga is None:
            return errore(404, "ac_torneo_sconosciuto")
        esito = await spazio.scrivi_ripiego(riga, request.content.iter_chunked(262144), request.content_length)
        if esito == "ok":
            return json_ris({"ok": True})
        return errore(422 if esito == "impronta" else 400, "ac_impronta_diversa" if esito == "impronta" else "ac_peso_non_valido")

    async def deposito_leggi(request: web.Request) -> web.StreamResponse:
        riga = await _riga_deposito(request, "get")
        percorso = spazio.percorso_ripiego(riga["torneo_id"], riga["match_id"], riga["user_id"], riga["numero"]) if riga else None
        if percorso is None or not percorso.is_file():
            return errore(404, "ac_torneo_sconosciuto")
        return web.FileResponse(percorso, headers={"Content-Type": "application/octet-stream", "X-Content-Type-Options": "nosniff",
                                                   "Content-Disposition": f'attachment; filename="pezzo-{riga["numero"]}.bin"'})

    app.router.add_post("/api/ac/registrazione/destinazione", protetta(destinazione))
    app.router.add_post("/api/ac/registrazione/visione", protetta(visione))
    app.router.add_put("/api/ac/registrazione/deposito/{token}", deposito_scrivi)
    app.router.add_get("/api/ac/registrazione/deposito/{token}", deposito_leggi)
    app.router.add_get("/api/ac/tornei", protetta(tornei))
    app.router.add_post("/api/ac/risultato", protetta(risultato))
    async def conferma(request: web.Request) -> web.Response:
        return await risultato_azione(request, "conferma")

    async def contesta(request: web.Request) -> web.Response:
        return await risultato_azione(request, "contesta")

    app.router.add_post("/api/ac/risultato/{match}/conferma", protetta(conferma))
    app.router.add_post("/api/ac/risultato/{match}/contesta", protetta(contesta))
    app.router.add_get("/api/ac/classifica/{torneo}", protetta(classifica))
    app.router.add_get("/api/ac/match/{match}", protetta(match_dettagli))
    app.router.add_get("/api/ac/classifica/{torneo}/diretta", protetta(diretta))
    sessione_api.registra(app, bot=bot, protetta=protetta, chiave_utente=chiave_utente, corpo_json=corpo_json, json_ris=json_ris, errore=errore,
                          ip=ip, limite=LimiteFrequenza, url_pannello=url_pannello)  # registrazione cifrata dell'intera sessione (D197)
    app.router.add_post("/api/ac/consenso", protetta(consenso))
    app.router.add_delete("/api/ac/consenso/{torneo}", protetta(revoca))
    app.router.add_post("/api/ac/verdetto", protetta(verdetto))
    app.router.add_post("/api/ac/rapporto", protetta(rapporto))
    app.router.add_get("/api/ac/nonce", protetta(nonce))
    app.router.add_get("/api/ac/elenco", protetta(elenco))
    app.router.add_get("/api/ac/pacchetto", protetta(pacchetto))
    app.router.add_post("/api/ac/sessione", protetta(sessione))
    app.router.add_post("/api/ac/pc", protetta(controlla_pc))
    app.router.add_post("/api/ac/attiva", protetta(attiva))
    app.router.add_post("/api/ac/torneo", protetta(autorizza_torneo))
    app.router.add_post("/api/ac/pulizia", protetta(pulizia))
    app.router.add_get("/api/ac/domanda", protetta(domanda))
    app.router.add_post("/api/ac/domanda", protetta(risposta_domanda))
    app.router.add_post("/api/ac/codice", protetta(codice))
