"""
core/tornei/tornei_flusso_servizio.py
=====================================
Il flusso di un torneo con l'AC (D197): consenso entro 10 minuti dall'inizio, uscita automatica di chi non ha accettato (con la sua
squadra), avvisi del Desktop a 5 minuti e fine del torneo. Una sola funzione per ogni passo: la usano il giro del bot, i comandi e l'API.
Funzioni coperte: SPEC D.17 (#179, D197)
Dipende da: core/anticheat/iyokai_ac_servizio.py, core/tornei/tornei_flusso_logic.py, core/repositories/tornei_repo.py
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

import discord

from core import iyokai_ac_logic as logica
from core import iyokai_ac_servizio as servizio
from core import tornei_flusso_logic as flusso
from core import tornei_piattaforme_logic as piattaforme
from core.i18n import lingua_risposta, t
from core.iyokai_ac_logic import ErroreAC
from core.repositories.ac_ban_repo import AcBanRepository
from core.repositories.tornei_repo import tornei_repo as repo

logger = logging.getLogger(__name__)
MAX_ELENCO_STAFF = 20  # nomi nell'avviso dello staff: oltre, «e altri N»


async def accetta_per_torneo(user_id: int, torneo_id: int, versione: str, invio_partner: bool, guild_id: int | None = None, ambiente=None) -> dict:
    """
    Il consenso dato dal comando `/torneo consenso`: il modulo `tornei` e, se il torneo richiede l'AC, anche il modulo `anticheat` per
    tutta la durata massima (vale fino alla chiusura del torneo, D172). Se l'AC non è disponibile su questo bot l'errore è chiaro e
    nessun consenso viene scritto.
    """
    torneo = await servizio.torneo_del_server(torneo_id, guild_id) if guild_id is not None else await repo.torneo(torneo_id)
    if torneo is None:
        raise ErroreAC("ac_torneo_sconosciuto")
    if torneo["ac_richiesto"] and not logica.modulo_disponibile(logica.MODULO_ANTICHEAT, servizio._ambiente(ambiente)):
        raise ErroreAC("ac_modulo_non_disponibile")
    esito = await servizio.accetta_consenso(user_id, torneo_id, versione, invio_partner, guild_id, ambiente=ambiente)
    if torneo["ac_richiesto"] and await _gioca_da_pc(torneo_id, user_id):
        await servizio.accetta_consenso(user_id, torneo_id, versione, invio_partner, guild_id, modulo=logica.MODULO_ANTICHEAT,
                                        durata_minuti=logica.DURATA_MAX, ambiente=ambiente)
    return esito


async def _gioca_da_pc(torneo_id: int, user_id: int) -> bool:
    """D202: l'anticheat vale solo per chi dichiara PC. Chi non è ancora iscritto conta come PC (il consenso si può dare prima di iscriversi)."""
    piattaforma = await repo.piattaforma_di(torneo_id, user_id)
    return piattaforma is None or piattaforme.usa_anticheat(piattaforma)


async def ha_accettato_ac(user_id: int, torneo, ora: datetime) -> bool:
    """Ultimo consenso al modulo anticheat: «accetta», della versione attuale, non scaduto e non revocato."""
    ultimo = await repo.ultimo_consenso(user_id, torneo["id"], logica.MODULO_ANTICHEAT)
    return flusso.consenso_ac_valido(ultimo, torneo, ora)


async def giro_consenso(ora: datetime | None = None) -> list[dict]:
    """
    Il giro del bot a T-10 (una volta sola per torneo): chi è iscritto e non ha accettato l'anticheat, o ha rifiutato, esce dal torneo
    insieme alla sua squadra. Non è un ban. Torna un esito per torneo: `{torneo, esclusi: [{user_id, squadra_di}]}`.
    """
    ora = ora or datetime.now(timezone.utc)
    esiti = []
    for torneo in await repo.tornei_da_controllare():
        if ora < flusso.scadenza_consenso(torneo["inizio_previsto"]):
            continue
        esiti += await _escludi_bannati(torneo)   # D232: prima di tutto e senza eccezioni, nemmeno per gli ammessi a mano o le console
        ammessi = await repo.ammessi_a_mano(torneo["id"], logica.MAX_ISCRITTI)   # D201: chi lo staff ha ammesso a mano il giro non lo tocca
        ammessi = ammessi.keys() | await repo.corretti_a_pc(torneo["id"])   # D202: chi lo staff ha corretto a PC non esce da solo, come un ammesso (D201)
        piattaforme_iscritti = await repo.piattaforme_iscritti(torneo["id"], logica.MAX_ISCRITTI)   # D202: console e mobile non hanno l'AC, il giro non le tocca mai
        senza = [u for u in await repo.iscritti(torneo["id"], logica.MAX_ISCRITTI)
                 if piattaforme.usa_anticheat(piattaforme_iscritti.get(u, piattaforme.PC)) and u not in ammessi and not await ha_accettato_ac(u, torneo, ora)]
        fuori: dict[int, int | None] = {u: None for u in senza}
        for u in senza:
            for compagno in await repo.compagni_di_squadra(torneo["id"], u):
                if piattaforme.usa_anticheat(piattaforme_iscritti.get(compagno, piattaforme.PC)) and compagno not in ammessi:   # D201: nemmeno come compagno
                    fuori.setdefault(compagno, u)
        esclusi = await _escludi_tutti(torneo, fuori, flusso.MOTIVO_ESCLUSIONE)
        # D199: il torneo si segna controllato solo alla fine; un errore a metà lascia il giro da riprendere (le esclusioni già fatte non si ripetono)
        await repo.reclama_controllo_consenso(torneo["id"])   # `escludi` agisce una volta sola per persona: due giri insieme non raddoppiano nulla
        if esclusi:
            esiti.append({"torneo": torneo, "esclusi": esclusi, "motivo": flusso.MOTIVO_ESCLUSIONE})
    return esiti


async def _escludi_bannati(torneo) -> list[dict]:
    """I bannati dall'anticheat tra gli iscritti escono, da qualunque piattaforma. I compagni restano: non c'entrano."""
    bannati = await AcBanRepository(pool_provider=lambda: repo._pool).bannati_tra(await repo.iscritti(torneo["id"], logica.MAX_ISCRITTI), torneo["guild_id"])
    esclusi = await _escludi_tutti(torneo, dict.fromkeys(sorted(bannati)), flusso.MOTIVO_BAN)
    return [{"torneo": torneo, "esclusi": esclusi, "motivo": flusso.MOTIVO_BAN}] if esclusi else []


async def escludi_per_ban(torneo_id: int, user_id: int) -> dict | None:
    """D232: esce solo la persona con l'hardware bannato. L'esito da avvisare, o None se era già fuori."""
    torneo = await repo.torneo(torneo_id)
    if torneo is None or await repo.e_escluso(torneo_id, user_id):
        return None
    esclusi = await _escludi_tutti(torneo, {user_id: None}, flusso.MOTIVO_BAN)
    return {"torneo": torneo, "esclusi": esclusi, "motivo": flusso.MOTIVO_BAN} if esclusi else None


async def stato_iscritti(torneo_id: int, guild_id: int, limite: int = MAX_ELENCO_STAFF * 5) -> list[dict]:
    """
    Per lo staff (comando e pannello, D16): chi è iscritto e se l'AC è pronto (consenso valido e pacchetto scaricato; in un torneo senza AC sempre sì) e chi
    ha ammesso a mano. D202: la piattaforma di ognuno e, per chi non gioca da PC, `senza_ac` (nessun AC da aspettare); `tipi_account` sono i tipi di
    account di gioco collegati (solo se la persona ha dato il permesso OAuth), un indizio e mai una decisione.
    `[{user_id, ac_pronto, ammesso_da, piattaforma, senza_ac, tipi_account}]`, al massimo `limite`.
    """
    torneo = await servizio.torneo_del_server(torneo_id, guild_id)
    ora = datetime.now(timezone.utc)
    ammessi = await repo.ammessi_a_mano(torneo["id"], logica.MAX_ISCRITTI)
    righe = []
    elenco = await repo.iscritti(torneo["id"], limite)
    dichiarate = await repo.piattaforme_iscritti(torneo["id"], logica.MAX_ISCRITTI)
    tipi = await repo.tipi_account(elenco)
    for u in elenco:
        piattaforma = dichiarate.get(u, piattaforme.PC)
        senza_ac = not piattaforme.usa_anticheat(piattaforma)
        pronto = True
        if torneo["ac_richiesto"] and not senza_ac:
            pronto = await ha_accettato_ac(u, torneo, ora) and await repo.ultima_build_scaricata(torneo["id"], u) is not None
        righe.append({"user_id": u, "ac_pronto": pronto, "ammesso_da": ammessi[u]["staff_id"] if u in ammessi else None,
                      "piattaforma": piattaforma, "senza_ac": senza_ac, "tipi_account": tipi.get(u, [])})
    return righe


async def avvisa_ammesso(bot, torneo, user_id: int) -> bool:
    """Il messaggio privato all'ammesso a mano: deve accettare l'anticheat (comando o iYokai Desktop). False se non parte (lo staff lo legge nella risposta).
    D202: a chi non gioca da PC non si scrive: non ha l'AC da accettare."""
    try:
        if not piattaforme.usa_anticheat(await repo.piattaforma_di(torneo["id"], user_id)):
            return False
        lingua = await lingua_risposta(torneo["guild_id"], user_id)
        utente = await bot.fetch_user(user_id)
        await utente.send(t("ac_ammissione_dm", lingua, torneo=torneo["nome"][:80])[:1900], allowed_mentions=discord.AllowedMentions.none())
        return True
    except Exception as errore:  # messaggi privati chiusi o utente sparito
        logger.info("Messaggio di ammissione al torneo non consegnato (%s).", type(errore).__name__)
        return False


async def _escludi_tutti(torneo, fuori: dict[int, int | None], motivo: str) -> list[dict]:
    esclusi = []
    for utente, causa in fuori.items():
        if await repo.escludi(torneo["id"], utente, motivo, causa):
            esclusi.append({"user_id": utente, "squadra_di": causa})
    return esclusi


async def escludi_per_manomissione(torneo_id: int, user_id: int) -> dict | None:
    """
    Manomissione dell'AC (build vecchia, di un altro torneo o giocatore, file alterato): il giocatore e la sua squadra escono dal torneo,
    motivo fisso «tentata manomissione dell'anticheat». Non è un ban. Torna l'esito da avvisare (come `giro_consenso`) o None se non c'è
    niente da fare (torneo non trovato, non con l'AC o già fuori).
    """
    torneo = await repo.torneo(torneo_id)
    if torneo is None or not torneo["ac_richiesto"] or await repo.e_escluso(torneo_id, user_id):
        return None
    piattaforme_iscritti = await repo.piattaforme_iscritti(torneo_id, logica.MAX_ISCRITTI)
    if not piattaforme.usa_anticheat(piattaforme_iscritti.get(user_id, piattaforme.PC)):
        return None   # D202: chi non gioca da PC non ha l'AC, nessuna esclusione per manomissione
    fuori: dict[int, int | None] = {user_id: None}
    for compagno in await repo.compagni_di_squadra(torneo_id, user_id):
        if piattaforme.usa_anticheat(piattaforme_iscritti.get(compagno, piattaforme.PC)):
            fuori.setdefault(compagno, user_id)
    esclusi = await _escludi_tutti(torneo, fuori, flusso.MOTIVO_MANOMISSIONE)
    return {"torneo": torneo, "esclusi": esclusi, "motivo": flusso.MOTIVO_MANOMISSIONE} if esclusi else None


async def avvisa_copia_trovata(bot, torneo_id: int, user_id: int, percorsi: int) -> bool:
    """Copia dei file dell'AC trovata sul PC dopo il torneo: solo un avviso allo staff, decide lo staff (nessuna esclusione)."""
    torneo = await repo.torneo(torneo_id)
    if torneo is None:
        return False
    lingua = await lingua_risposta(torneo["guild_id"], None)
    return await servizio.avvisa_staff_torneo(bot, torneo, t("ac_copia_staff_titolo", lingua, torneo=torneo["nome"][:80]),
                                              t("ac_copia_staff_corpo", lingua, utente=user_id, n=max(0, int(percorsi))))


async def notifica_esclusioni(bot, esiti: list[dict]) -> None:
    """Un messaggio privato a ogni giocatore uscito e un avviso nel canale dello staff del torneo. Non alza mai errori."""
    for esito in esiti:
        torneo = esito["torneo"]
        bannato = esito.get("motivo") == flusso.MOTIVO_BAN
        chiave_motivo = {flusso.MOTIVO_MANOMISSIONE: "ac_esclusione_motivo_manomissione",
                         flusso.MOTIVO_BAN: "ac_esclusione_motivo_ban"}.get(esito.get("motivo"), "ac_esclusione_motivo")
        for escluso in esito["esclusi"]:
            try:
                lingua = await lingua_risposta(torneo["guild_id"], escluso["user_id"])
                chiave = "ac_hardware_bannato" if bannato else "ac_esclusione_dm" if escluso["squadra_di"] is None else "ac_esclusione_dm_squadra"
                testo = t(chiave, lingua, torneo=torneo["nome"][:80], motivo=t(chiave_motivo, lingua))
                utente = await bot.fetch_user(escluso["user_id"])
                await utente.send(testo[:1900], allowed_mentions=discord.AllowedMentions.none())
            except Exception as errore:  # messaggi privati chiusi o utente sparito: lo staff lo vede lo stesso nell'avviso
                logger.info("Messaggio di uscita dal torneo non consegnato (%s).", type(errore).__name__)
        lingua = await lingua_risposta(torneo["guild_id"], None)
        righe = [t("ac_esclusione_staff_riga" if e["squadra_di"] is None else "ac_esclusione_staff_riga_squadra", lingua,
                   utente=e["user_id"], causa=e["squadra_di"] or 0) for e in esito["esclusi"][:MAX_ELENCO_STAFF]]
        resto = len(esito["esclusi"]) - len(righe)
        if resto > 0:
            righe.append(t("ac_esclusione_staff_altri", lingua, n=resto))
        await servizio.avvisa_staff_torneo(bot, torneo, t("ac_esclusione_staff_titolo", lingua, torneo=torneo["nome"][:80]),
                                           t("ac_esclusione_staff_corpo_ban" if bannato else "ac_esclusione_staff_corpo", lingua, motivo=t(chiave_motivo, lingua)) + "\n" + "\n".join(righe))
