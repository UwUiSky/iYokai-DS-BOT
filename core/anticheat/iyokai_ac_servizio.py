"""
core/anticheat/iyokai_ac_servizio.py
====================================
Il punto unico di iYokai AC (D164, D16): tornei, iscrizioni, consenso, ciclo del match, verdetto e coda verso i partner.
Usato dai comandi, dalle rotte `/api/ac/` e dal giro che svuota la coda. Regole: il verdetto si salva SOLO durante un
match in corso, di un giocatore atteso e con un consenso valido in quel momento; la segnalazione al partner parte SOLO se
la persona ha accettato anche l'invio e il partner è configurato dall'owner nel `.env` (mai nel codice); il payload ha i dati minimi.
Il rapporto si confronta anche con lo stato vero del torneo e con gli identificativi di inizio torneo (D210): solo segnali per lo staff.
Funzioni coperte: SPEC D.17 (#108), D.19 (D210)
Dipende da: core/anticheat/iyokai_ac_logic.py, core/repositories/tornei_repo.py
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import time
from datetime import datetime, timezone

import aiohttp
import discord

from core.json_sicuro import carica_json
from core import ac_ban
from core import ac_confronti as confronti
from core import ac_hwid
from core import ac_tpm_attivazione
from core import ac_build_servizio as build
from core import ac_controllo as controllo
from core import ac_firma_logic as firma
from core import ac_registrazioni_servizio as registrazioni
from core import ac_rischio_logic as rischio
from core import ac_torneo_logic as torneo_logica
from core import ac_varianti_logic as varianti
from core import iyokai_ac_logic as logica
from core import tornei_flusso_logic as flusso_logica
from core import tornei_piattaforme_logic as piattaforme_logica
from core.ac_rapporto_logic import MAX_BYTE_RAPPORTO, leggi_rapporto, variante_del_rapporto
from core.iyokai_ac_logic import ErroreAC
from core.repositories.tornei_repo import tornei_repo as repo
from core.web_panel_logic import LimiteFrequenza, chiave_rete

logger = logging.getLogger("iyokai.ac")

TEMPO_INVIO = 10  # secondi
MAX_RISPOSTA = 4096


def _partner(ambiente=None) -> dict:
    return logica.partner_configurati(os.environ if ambiente is None else ambiente)


# ---------------------------------------------------------------- tornei
async def crea_torneo(guild_id: int, organizzatore_id: int, nome: str, gioco: str, regole: str = "", partner: str | None = None,
                      privato: bool = False, ambiente=None, inizio: str | None = None, fine: str | None = None, anticheat: bool | None = None):
    """`partner`: le chiavi (separate da virgole) scelte fra quelle configurate dall'owner; un torneo privato può non averne.
    `inizio`, `fine`: gli orari previsti (UTC, `2026-12-07 18:30`); `anticheat`: il torneo richiede iYokai AC (D197), serve l'inizio."""
    nome, gioco = logica.pulisci(nome, logica.MAX_NOME), logica.pulisci(gioco, logica.MAX_GIOCO)
    regole = logica.pulisci_documento(regole)
    if not nome or not gioco:
        raise ErroreAC("ac_nome_vuoto")
    chiavi = logica.chiavi_partner_valide(partner)
    if chiavi is None or any(c not in _partner(ambiente) for c in chiavi):
        raise ErroreAC("ac_partner_non_configurato")
    if await repo.conta_tornei_server(guild_id) >= logica.MAX_TORNEI_PER_SERVER:
        raise ErroreAC("ac_troppi_tornei", massimo=logica.MAX_TORNEI_PER_SERVER)
    orari = flusso_logica.risolvi_orari(inizio, fine, anticheat)
    documenti = {"regolamento": regole} if regole else {}
    return await repo.crea_torneo(guild_id=guild_id, organizzatore_id=organizzatore_id, nome=nome, gioco=gioco, regole=regole,
                                  privato=privato, partner=chiavi, documenti=documenti, versione=logica.versione_documenti(documenti), **orari)


async def imposta_documento(torneo_id: int, guild_id: int, tipo: str, testo: str):
    """EULA, contratti, privacy o regolamento DEL SERVER per quel torneo. Cambiare un documento cambia la versione: serve un nuovo consenso."""
    riga = await torneo_del_server(torneo_id, guild_id)
    tipo = (tipo or "").strip().lower()
    if tipo not in logica.DOCUMENTI:
        raise ErroreAC("ac_documento_sconosciuto", elenco=", ".join(logica.DOCUMENTI))
    documenti = dict(json.loads(riga["documenti"]) if isinstance(riga["documenti"], str) else riga["documenti"])
    documenti[tipo] = logica.pulisci_documento(testo)
    await repo.imposta_documenti(torneo_id, documenti, logica.versione_documenti(documenti))
    return await repo.torneo(torneo_id)


# ---------------------------------------------------------------- codice del torneo
_tentativi_codice = LimiteFrequenza(5, 600)  # sbagliati, per persona
_tentativi_codice_ip = LimiteFrequenza(20, 600)  # sbagliati, per indirizzo


def _piena(limite: LimiteFrequenza, chiave: str) -> bool:
    """Il limite è già raggiunto (senza contare un colpo in più)."""
    colpi = limite._colpi.get(chiave_rete(chiave))
    return bool(colpi) and sum(1 for c in colpi if c > time.monotonic() - limite.finestra) >= limite.massimo


async def crea_codice(torneo_id: int, guild_id: int, user_id: int, ore: int = logica.VALIDITA_CODICE_ORE[2]) -> str:
    """Un codice nuovo per il torneo (lo danno gli admin al briefing). Si vede una volta sola: nel database resta l'impronta."""
    await torneo_del_server(torneo_id, guild_id)
    minimo, massimo, _ = logica.VALIDITA_CODICE_ORE
    ore = max(minimo, min(massimo, ore))
    for _ in range(5):
        codice = logica.nuovo_codice()
        if await repo.crea_codice(torneo_id, logica.impronta_codice(logica.normalizza_codice(codice)), user_id, ore):
            return codice
    raise ErroreAC("ac_codice_non_creato")


async def entra_con_codice(user_id: int, codice: object, indirizzo: str = "") -> dict:
    """
    Con il codice la persona si iscrive e riceve i documenti di QUEL torneo. Limiti sui tentativi sbagliati (per persona e per
    indirizzo); la risposta è la stessa per «codice sbagliato», «scaduto» e «torneo chiuso».
    """
    if _piena(_tentativi_codice, str(user_id)) or (indirizzo and _piena(_tentativi_codice_ip, indirizzo)):
        raise ErroreAC("ac_troppi_tentativi")
    normalizzato = logica.normalizza_codice(codice)
    torneo = await repo.torneo_dal_codice(logica.impronta_codice(normalizzato)) if normalizzato else None
    if torneo is None:
        _tentativi_codice.consenti(str(user_id))
        if indirizzo:
            _tentativi_codice_ip.consenti(indirizzo)
        raise ErroreAC("ac_codice_non_valido")
    if await repo.e_escluso(torneo["id"], user_id):
        raise ErroreAC("ac_escluso")
    if await repo.conta_iscritti(torneo["id"]) >= logica.MAX_ISCRITTI and not await repo.e_iscritto(torneo["id"], user_id):
        raise ErroreAC("ac_torneo_pieno")
    scelta = piattaforme_logica.scegli(piattaforme_logica.PC, list(torneo["piattaforme_ammesse"]))   # D202: il Desktop gira su Windows, dichiara sempre «pc»
    await _controlla_iscrizione_ac(torneo, user_id, None, scelta)
    await repo.iscrivi(torneo["id"], user_id, scelta)
    return {"torneo": torneo, "dichiarazione": dichiarazione(torneo)}


async def torneo_del_server(torneo_id: int, guild_id: int):
    """Il torneo, o ErroreAC `ac_torneo_sconosciuto` (uguale per «non esiste» e «è di un altro server»)."""
    riga = await repo.torneo(torneo_id)
    if riga is None or riga["guild_id"] != guild_id:
        raise ErroreAC("ac_torneo_sconosciuto")
    return riga


_PASSAGGI = {("bozza", "aperto"), ("aperto", "chiuso"), ("bozza", "chiuso")}


async def imposta_stato(torneo_id: int, guild_id: int, stato: str):
    riga = await torneo_del_server(torneo_id, guild_id)
    if (riga["stato"], stato) not in _PASSAGGI:
        raise ErroreAC("ac_stato_non_valido")
    await repo.imposta_stato_torneo(torneo_id, stato)
    return await repo.torneo(torneo_id)


async def iscrivi(torneo_id: int, guild_id: int, user_id: int, ora=None, piattaforma: str | None = None) -> bool:
    """`piattaforma`: quella dichiarata (D202); se il torneo ne ammette una sola si può non dirla. Solo chi gioca da PC passa dai controlli dell'AC."""
    riga = await torneo_del_server(torneo_id, guild_id)
    scelta = piattaforme_logica.scegli(piattaforma, list(riga["piattaforme_ammesse"]))
    if riga["stato"] != "aperto":
        raise ErroreAC("ac_torneo_non_aperto")
    if await repo.e_escluso(torneo_id, user_id):
        raise ErroreAC("ac_escluso")
    if await repo.conta_iscritti(torneo_id) >= logica.MAX_ISCRITTI:
        raise ErroreAC("ac_torneo_pieno")
    if riga["ac_richiesto"] and not piattaforme_logica.usa_anticheat(scelta) and await ac_ban.e_bannato(user_id, repo._pool, guild_id):
        raise ErroreAC("ac_hardware_bannato")   # D232: chi gioca da PC lo ferma il controllo del PC, che vede anche l'hardware nuovo
    await _controlla_iscrizione_ac(riga, user_id, ora, scelta)
    return await repo.iscrivi(torneo_id, user_id, scelta)


async def _controlla_iscrizione_ac(torneo, user_id: int, ora=None, piattaforma: str = "pc") -> None:
    """
    Tornei con l'AC (D199): dopo il giro T-10 si entra solo con il consenso all'anticheat già dato (`ac_iscrizione_senza_consenso`); un PC ha un
    solo servizio, quindi niente due tornei con l'AC sovrapposti (`ac_torneo_sovrapposto`). Chi è già iscritto non cambia nulla.
    D202: chi non gioca da PC non ha l'AC, quindi nessuno di questi controlli.
    """
    if not piattaforme_logica.usa_anticheat(piattaforma) or not torneo["ac_richiesto"] or torneo["inizio_previsto"] is None or await repo.e_iscritto(torneo["id"], user_id):
        return
    ora = ora or datetime.now(timezone.utc)
    if torneo["consenso_controllato_il"] is not None or ora >= flusso_logica.scadenza_consenso(torneo["inizio_previsto"]):
        ultimo = await repo.ultimo_consenso(user_id, torneo["id"], logica.MODULO_ANTICHEAT)
        if not flusso_logica.consenso_ac_valido(ultimo, torneo, ora):
            raise ErroreAC("ac_iscrizione_senza_consenso")
    await _controlla_sovrapposti(torneo, user_id)


async def _controlla_sovrapposti(torneo, user_id: int) -> None:
    """Un PC ha un solo servizio: niente due tornei con l'AC negli stessi orari (D199). Vale anche per chi è ammesso a mano (D201)."""
    finestra = flusso_logica.finestra_ac(torneo)
    if finestra is None:
        return
    altri = await repo.tornei_ac_sovrapposti(user_id, torneo["id"], *finestra)
    if altri:
        raise ErroreAC("ac_torneo_sovrapposto", torneo=str(altri[0]["nome"])[:80])


async def ammetti_ritardatario(torneo_id: int, guild_id: int, user_id: int, staff_id: int, *, e_staff: bool, piattaforma: str | None = None) -> dict:
    """
    D201: lo staff del torneo iscrive a mano chi è arrivato dopo il giro T-10 (comando e pannello usano questa, D16). Salta il consenso già dato, ma
    non i tornei sovrapposti. Solo a torneo aperto con l'AC. La persona non esce da sola: deve comunque accettare l'anticheat e scaricarlo; lo staff
    la vede «AC non pronto» finché non lo fa. Chi e quando resta nello storico. `e_staff` lo dice chi chiama (permesso Gestisci server o admin del pannello).
    `piattaforma` (D202): quella della persona, fra le ammesse dal torneo; un ammesso non-PC non ha l'AC e non ha il controllo dei tornei sovrapposti.
    Errori: `ac_non_staff`, `ac_torneo_sconosciuto`, `ac_torneo_non_aperto`, `ac_ammissione_senza_ac`, `ac_ammissione_escluso`, `ac_gia_iscritto`, `ac_torneo_pieno`, `ac_torneo_sovrapposto`.
    """
    if not e_staff:
        raise ErroreAC("ac_non_staff")
    torneo = await torneo_del_server(torneo_id, guild_id)
    if torneo["stato"] != "aperto":
        raise ErroreAC("ac_torneo_non_aperto")
    if not torneo["ac_richiesto"]:
        raise ErroreAC("ac_ammissione_senza_ac")
    if await repo.e_escluso(torneo["id"], user_id):
        raise ErroreAC("ac_ammissione_escluso")
    if await repo.e_iscritto(torneo["id"], user_id):
        raise ErroreAC("ac_gia_iscritto")
    if await repo.conta_iscritti(torneo["id"]) >= logica.MAX_ISCRITTI:
        raise ErroreAC("ac_torneo_pieno")
    scelta = piattaforme_logica.scegli(piattaforma, list(torneo["piattaforme_ammesse"]))
    if piattaforme_logica.usa_anticheat(scelta):
        await _controlla_sovrapposti(torneo, user_id)
    if not await repo.ammetti(torneo["id"], user_id, staff_id, scelta):
        raise ErroreAC("ac_gia_iscritto")
    return {"torneo": torneo, "user_id": user_id}


async def imposta_piattaforme(torneo_id: int, guild_id: int, piattaforme: object) -> list[str]:
    """D202: chi organizza sceglie le piattaforme ammesse dal torneo (comando e pannello, D16). Chi è già iscritto con una piattaforma tolta resta com'è: lo staff la corregge a mano."""
    elenco = piattaforme_logica.normalizza_elenco(piattaforme)
    torneo = await torneo_del_server(torneo_id, guild_id)
    await repo.imposta_piattaforme_ammesse(torneo["id"], elenco)
    return elenco


async def imposta_regola_controlli(torneo_id: int, guild_id: int, testo: object) -> str | None:
    """D202: la regola scritta dei controlli dello staff al posto dell'anticheat (screen o registrazione). È solo un testo: nessun controllo automatico. Vuoto la toglie."""
    torneo = await torneo_del_server(torneo_id, guild_id)
    pulito = piattaforme_logica.pulisci_regola(testo)
    await repo.imposta_regola_controlli(torneo["id"], pulito)
    return pulito


async def correggi_piattaforma(torneo_id: int, guild_id: int, user_id: int, nuova: object, staff_id: int, *, e_staff: bool) -> dict:
    """
    D202: lo staff corregge a mano la piattaforma di chi è iscritto (comando e pannello, D16); chi e quando restano nello storico. Può anche scegliere una
    piattaforma che il torneo non ammette. Se diventa PC vale l'anticheat come per un ritardatario (D201): «AC non pronto» finché non accetta, e nessuna
    esclusione automatica: il giro T-10 salta chi è stato corretto a PC (anche se la correzione viene prima del giro). Solo a torneo aperto. Torna `{torneo, vecchia, nuova}`. Errori: `ac_non_staff`, `ac_piattaforma_non_valida`, `ac_torneo_non_aperto`, `ac_non_iscritto`.
    """
    if not e_staff:
        raise ErroreAC("ac_non_staff")
    piattaforma = piattaforme_logica.normalizza(nuova)
    if piattaforma is None:
        raise ErroreAC("ac_piattaforma_non_valida")
    torneo = await torneo_del_server(torneo_id, guild_id)
    if torneo["stato"] != "aperto":
        raise ErroreAC("ac_torneo_non_aperto")
    if piattaforma == piattaforme_logica.PC and torneo["ac_richiesto"] and await repo.piattaforma_di(torneo["id"], user_id) != piattaforma:
        await _controlla_sovrapposti(torneo, user_id)
    vecchia = await repo.cambia_piattaforma(torneo["id"], user_id, piattaforma, staff_id)
    if vecchia is None:
        raise ErroreAC("ac_non_iscritto")
    return {"torneo": torneo, "vecchia": vecchia, "nuova": piattaforma}


async def ritira(torneo_id: int, guild_id: int, user_id: int) -> bool:
    await torneo_del_server(torneo_id, guild_id)
    return await repo.ritira(torneo_id, user_id)


# ---------------------------------------------------------------- consenso (per modulo e per sessione, con scadenza)
def _documenti(torneo) -> dict:
    return json.loads(torneo["documenti"]) if isinstance(torneo["documenti"], str) else dict(torneo["documenti"])


def _ambiente(ambiente=None):
    return os.environ if ambiente is None else ambiente


def dichiarazione(torneo, ambiente=None, modulo: str = logica.MODULO_TORNEI) -> dict:
    """
    Tutto ciò che la persona legge PRIMA di accettare: i documenti di quel server/torneo, cosa si raccoglie (`raccolta`: i dati del `modulo`;
    `raccolta_moduli`: quelli di ogni modulo), cosa NON si prende, chi riceve i dati e quali moduli sono disponibili.
    """
    configurati = _partner(ambiente)
    return {
        "versione": torneo["versione_informativa"], "raccolta": list(logica.DATI_PER_MODULO[modulo]),
        "raccolta_moduli": {m: list(d) for m, d in logica.DATI_PER_MODULO.items()},
        "moduli_disponibili": [m for m in logica.MODULI if logica.modulo_disponibile(m, _ambiente(ambiente))], "non_rileva": list(logica.NON_RILEVA),
        "partner": [configurati[c].nome for c in torneo["partner"] if c in configurati], "privato": torneo["privato"],
        "giorni": logica.GIORNI_CONSERVAZIONE, "documenti": _documenti(torneo), "moduli": list(logica.MODULI),
        "durata": {"minima": logica.DURATA_MIN, "massima": logica.DURATA_MAX, "predefinita": logica.DURATA_PREDEFINITA},
    }


async def accetta_consenso(user_id: int, torneo_id: int, versione: str, invio_partner: bool, guild_id: int | None = None,
                           modulo: str = logica.MODULO_TORNEI, durata_minuti: int = logica.DURATA_PREDEFINITA, ambiente=None):
    """
    La persona ha letto i documenti di quella `versione` e accende il `modulo` per `durata_minuti`. Serve essere iscritti a un torneo
    aperto e la versione deve essere quella attuale (altrimenti ha visto un testo vecchio). Registra versione di ogni documento,
    cosa si raccoglie, durata e scadenza. `invio_partner` conta solo se il torneo ha partner configurati.
    """
    if modulo not in logica.MODULI:
        raise ErroreAC("ac_modulo_sconosciuto")
    if not logica.modulo_disponibile(modulo, _ambiente(ambiente)):
        raise ErroreAC("ac_modulo_non_disponibile")
    durata_minuti = logica.durata_valida(durata_minuti)
    torneo = await repo.torneo(torneo_id)
    if torneo is None or (guild_id is not None and torneo["guild_id"] != guild_id):
        raise ErroreAC("ac_torneo_sconosciuto")
    if torneo["stato"] != "aperto":
        raise ErroreAC("ac_torneo_non_aperto")
    if not await repo.e_iscritto(torneo_id, user_id):
        raise ErroreAC("ac_non_iscritto")
    if versione != torneo["versione_informativa"]:
        raise ErroreAC("ac_informativa_cambiata")
    durata_minuti = flusso_logica.durata_fino_alla_fine(torneo, durata_minuti)
    cosa = [logica.COSA_RACCOLTA]
    if invio_partner and any(c in _partner(ambiente) for c in torneo["partner"]):
        cosa.append(logica.COSA_INVIO_PARTNER)
    riga = await repo.aggiungi_consenso(user_id, torneo_id, modulo, versione, logica.impronte_documenti(_documenti(torneo)), "accetta",
                                        cosa + [f"modulo:{modulo}"] + [f"raccolta:{d}" for d in logica.DATI_PER_MODULO[modulo]], durata_minuti)
    return {"cosa": cosa, "scade_il": riga["scade_il"]}


async def revoca_consenso(user_id: int, torneo_id: int, modulo: str = logica.MODULO_TORNEI) -> bool:
    """Revoca (una riga in più): il modulo si spegne subito. False se non c'era un consenso da revocare."""
    torneo = await repo.torneo(torneo_id)
    ultimo = await repo.ultimo_consenso(user_id, torneo_id, modulo)
    if torneo is None or ultimo is None or ultimo["azione"] != "accetta":
        return False
    await repo.aggiungi_consenso(user_id, torneo_id, modulo, ultimo["versione"], {}, "revoca", [], 0)
    return True


async def stato_consenso(user_id: int, torneo, modulo: str = logica.MODULO_TORNEI) -> dict:
    """`valido` (con la scadenza) o `da_dare` (mai dato, revocato, scaduto o testo cambiato)."""
    ultimo = await repo.ultimo_consenso(user_id, torneo["id"], modulo)
    valido = logica.consenso_valido(ultimo, torneo["versione_informativa"])
    return {"stato": "valido" if valido else "da_dare", "scade_il": ultimo["scade_il"].isoformat() if valido else None}


# ---------------------------------------------------------------- match
async def imposta_regole(torneo_id: int, guild_id: int, microfono: str | None, revisione_giorni: int | None):
    """Regola del microfono (`richiesto`, `vietato`, `facoltativo`) e giorni della finestra di revisione: comando e pannello usano questa."""
    torneo = await torneo_del_server(torneo_id, guild_id)
    if microfono is not None and microfono not in logica.MICROFONI:
        raise ErroreAC("ac_regola_non_valida")
    if revisione_giorni is not None and (isinstance(revisione_giorni, bool) or not isinstance(revisione_giorni, int)
                                         or not 1 <= revisione_giorni <= logica.MAX_REVISIONE_GIORNI):
        raise ErroreAC("ac_regola_non_valida")
    await repo.imposta_regole_match(torneo["id"], microfono, revisione_giorni)
    return await repo.torneo(torneo["id"])


async def imposta_orari(torneo_id: int, guild_id: int, inizio: str | None = None, fine: str | None = None, anticheat: bool | None = None, ora=None):
    """
    Inizio e fine PREVISTI del torneo e se richiede l'AC (D197): comando e pannello usano questa. `None` lascia com'è, «-» toglie l'orario.
    Dopo il giro del consenso (T-10) inizio e AC non si cambiano più: `ac_flusso_gia_partito`. La fine vera è `/admin-torneo chiudi`.
    """
    torneo = await torneo_del_server(torneo_id, guild_id)
    if torneo["stato"] == "chiuso":
        raise ErroreAC("ac_torneo_non_aperto")
    nuovi = flusso_logica.risolvi_orari(inizio, fine, anticheat, dict(torneo), ora)
    if torneo["consenso_controllato_il"] is not None and (nuovi["inizio_previsto"] != torneo["inizio_previsto"] or nuovi["ac_richiesto"] != torneo["ac_richiesto"]):
        raise ErroreAC("ac_flusso_gia_partito")
    await repo.imposta_orari(torneo["id"], nuovi["inizio_previsto"], nuovi["fine_prevista"], nuovi["ac_richiesto"])
    return await repo.torneo(torneo["id"])


async def crea_match(torneo_id: int, guild_id: int, nome: str, giocatori: list[int], squadre: dict[int, int] | None = None, previsto_il=None):
    torneo = await torneo_del_server(torneo_id, guild_id)
    if torneo["stato"] != "aperto":
        raise ErroreAC("ac_torneo_non_aperto")
    nome = logica.pulisci(nome, logica.MAX_NOME)
    giocatori = list(dict.fromkeys(giocatori))[: logica.MAX_GIOCATORI_MATCH]
    if not nome or len(giocatori) < 2:
        raise ErroreAC("ac_match_dati")
    if await repo.conta_match(torneo_id) >= logica.MAX_MATCH_PER_TORNEO:
        raise ErroreAC("ac_troppi_match", massimo=logica.MAX_MATCH_PER_TORNEO)
    for g in giocatori:
        if not await repo.e_iscritto(torneo_id, g):
            raise ErroreAC("ac_giocatore_non_iscritto", utente=str(g))
    return await repo.crea_match(torneo_id, nome, giocatori, squadre, previsto_il)


async def _match_del_server(match_id: int, guild_id: int):
    match = await repo.match(match_id)
    torneo = await repo.torneo(match["torneo_id"]) if match else None
    if match is None or torneo["guild_id"] != guild_id:
        raise ErroreAC("ac_match_sconosciuto")
    return match, torneo


async def inizia_match(match_id: int, guild_id: int):
    """Il match parte solo se OGNI giocatore atteso ha un consenso valido adesso del modulo `tornei` (l'anti-cheat è un altro modulo); altrimenti non parte e si dice chi manca."""
    match, torneo = await _match_del_server(match_id, guild_id)
    if torneo["stato"] != "aperto" or match["stato"] != "programmato":
        raise ErroreAC("ac_match_stato")
    mancanti = [str(g) for g in await repo.giocatori_match(match_id)
                if not logica.consenso_valido(await repo.ultimo_consenso(g, torneo["id"], logica.MODULO_TORNEI), torneo["versione_informativa"])]
    if mancanti:
        raise ErroreAC("ac_consensi_mancanti", elenco=", ".join(f"<@{m}>" for m in mancanti[:10]), n=len(mancanti))
    if not await repo.cambia_stato_match(match_id, "programmato", "in_corso"):
        raise ErroreAC("ac_match_stato")
    return await repo.match(match_id)


async def chiudi_match(match_id: int, guild_id: int):
    match, torneo = await _match_del_server(match_id, guild_id)
    if not await repo.cambia_stato_match(match_id, "in_corso", "chiuso"):
        raise ErroreAC("ac_match_stato")
    await registrazioni.richieste_del_regolamento(match, torneo)  # se il regolamento chiede la registrazione per questo turno
    return await repo.match(match_id)


# ---------------------------------------------------------------- verdetto
async def registra_verdetto(user_id: int, dati: object, ambiente=None, *, controlla_varianti: bool = True) -> dict:
    """
    Il verdetto dal programma. Rifiutato (e NIENTE si salva) se: il match non è in corso, la persona non è tra i giocatori,
    il consenso non c'è o è stato revocato o ha una versione vecchia. Se sospetto e c'è il consenso all'invio, mette in coda la segnalazione.
    """
    verdetto = logica.leggi_verdetto(dati)
    match = await repo.match(verdetto.match_id)
    if match is None or match["stato"] != "in_corso" or user_id not in await repo.giocatori_match(match["id"]):
        raise ErroreAC("ac_match_non_attivo")
    torneo = await repo.torneo(match["torneo_id"])
    if torneo is None or torneo["stato"] != "aperto":
        raise ErroreAC("ac_match_non_attivo")
    consenso = await repo.ultimo_consenso(user_id, torneo["id"], logica.MODULO_ANTICHEAT)
    if not logica.consenso_valido(consenso, torneo["versione_informativa"]):
        raise ErroreAC("ac_consenso_mancante")
    if controlla_varianti:
        varianti.controlla(variante_del_rapporto(verdetto.rapporto), await repo.varianti_torneo(torneo["id"]))  # D172
    riga = await repo.salva_verdetto(match_id=match["id"], user_id=user_id, segnali=list(verdetto.segnali), esito=verdetto.esito,
                                     versione_client=verdetto.versione_client,
                                     rapporto=None if verdetto.rapporto is None else verdetto.rapporto.dati,
                                     abi=None if verdetto.rapporto is None else verdetto.rapporto.abi)
    segnalazioni = []
    if verdetto.esito == "sospetto" and torneo["partner"] and logica.consenso_invio(consenso, torneo["versione_informativa"]):
        payload = logica.payload_partner(torneo_id=torneo["id"], match_id=match["id"], user_id=user_id, verdetto=verdetto,
                                         versione_informativa=torneo["versione_informativa"])
        configurati = _partner(ambiente)
        for chiave in torneo["partner"]:  # solo i partner di QUESTO torneo
            if chiave not in configurati:
                logger.warning("Segnalazione non inviata: il partner %s del torneo %s non è configurato nel .env.", chiave, torneo["id"])
            segnalazioni.append(await repo.accoda_segnalazione(riga["id"], user_id, chiave, payload,
                                                               "in_coda" if chiave in configurati else "non_configurato"))
    rap = verdetto.rapporto
    return {"verdetto": riga, "torneo": torneo, "match": match, "segnalazioni": segnalazioni, "esito": verdetto.esito,
            "mancanti": () if rap is None else rap.mancanti, "scartati": 0 if rap is None else rap.scartati, "rapporto": rap}


async def aggiungi_variante(torneo_id: int, guild_id: int, sha256: object, ore: object = varianti.DURATA_PREDEFINITA_ORE) -> None:
    """Registra (o rinnova) una variante del programma valida per il torneo. Chi chiama ha già controllato il permesso sul server."""
    await torneo_del_server(torneo_id, guild_id)
    impronta, durata = varianti.impronta_valida(sha256), varianti.durata_valida(ore)
    if not await repo.aggiungi_variante(torneo_id, impronta, durata, varianti.MAX_VARIANTI_PER_TORNEO):
        raise ErroreAC("ac_troppe_varianti", max=varianti.MAX_VARIANTI_PER_TORNEO)


async def elenco_varianti(torneo_id: int, guild_id: int) -> list:
    """Le varianti del torneo (al massimo 12) con la finestra di validità. Un'altra persona di un altro server non le vede."""
    await torneo_del_server(torneo_id, guild_id)
    return list(await repo.varianti_torneo(torneo_id))


async def togli_variante(torneo_id: int, guild_id: int, sha256: object) -> None:
    """Toglie una variante dal torneo. `ac_variante_inesistente` se non c'era."""
    await torneo_del_server(torneo_id, guild_id)
    if not await repo.togli_variante(torneo_id, varianti.impronta_valida(sha256)):
        raise ErroreAC("ac_variante_inesistente")


async def imposta_canale_staff(torneo_id: int, guild_id: int, canale_id: int | None) -> None:
    """Imposta (o toglie, con None) il canale dello staff del torneo dove arrivano anche gli avvisi AC. Chi chiama ha già controllato il permesso."""
    await torneo_del_server(torneo_id, guild_id)
    await repo.imposta_canale_staff(torneo_id, canale_id)


async def avvisa_staff_torneo(bot, torneo, titolo: str, testo: str) -> bool:
    """Manda l'avviso nel canale dello staff del torneo, se c'è: embed troncato, nessuna menzione. True se è partito. Non alza mai errori."""
    import discord

    canale_id = torneo["canale_staff_id"] if "canale_staff_id" in torneo.keys() else None
    if not canale_id:
        return False
    canale = bot.get_channel(canale_id)
    if canale is None:
        return False
    try:
        await canale.send(embed=discord.Embed(title=titolo[:250], description=testo[:1500]), allowed_mentions=discord.AllowedMentions.none())
        return True
    except Exception as errore:
        logger.warning("Avviso AC non mandato al canale dello staff (%s).", type(errore).__name__)
        return False


async def leggi_corpo_rapporto(request) -> dict | None:
    """Il JSON di una richiesta di rapporto (oggetto), letto a pezzi con il tetto del rapporto più un margine. None se troppo grande o storto."""
    tetto = MAX_BYTE_RAPPORTO + 4096
    if request.content_length is not None and request.content_length > tetto:
        return None
    pezzi: list[bytes] = []
    letti = 0
    async for pezzo in request.content.iter_any():
        letti += len(pezzo)
        if letti > tetto:
            return None
        pezzi.append(pezzo)
    try:
        dati = carica_json(b"".join(pezzi) or b"{}")
    except ValueError:
        return None
    return dati if isinstance(dati, dict) else None


async def emetti_nonce(user_id: int) -> dict:
    """Un nonce nuovo per il prossimo rapporto: 64 esadecimali, monouso, scade in 10 minuti. Se ne tengono al massimo 10 aperti per persona."""
    nonce = firma.nuovo_nonce()
    await repo.emetti_nonce(user_id, hashlib.sha256(nonce.encode("ascii")).hexdigest(), firma.NONCE_SCADE_SECONDI, firma.MAX_NONCE_APERTI)
    return {"nonce": nonce, "scade_tra": firma.NONCE_SCADE_SECONDI}


async def _controlla_firma(user_id: int, risposta: object, match_id: object, torneo_id: int | None = None):
    """
    Il rapporto dentro la risposta firmata e la sessione del torneo, oppure `ErroreFirma`: firma sul testo grezzo, nonce monouso,
    chiave del torneo registrata per la persona (D197: niente chiave fissa del PC). Ordine: dal più economico.
    Prima dei match (D232) il torneo lo dice chi chiama, con `torneo_id`.
    """
    letto = firma.leggi_risposta(risposta)
    impronta = hashlib.sha256(letto.rapporto["nonce"].encode("ascii")).hexdigest()
    if not await repo.consuma_nonce(user_id, impronta):
        raise firma.ErroreFirma("nonce")
    if torneo_id is None:
        match = await repo.match(match_id) if isinstance(match_id, int) and not isinstance(match_id, bool) and 0 < match_id < 2**63 else None
        if match is None:
            raise firma.ErroreFirma("chiave")
        torneo_id = match["torneo_id"]
    sessione = await build.controlla_chiave(user_id, torneo_id, letto.chiave)
    return letto.rapporto, dict(sessione) | {"corpo_sha256": letto.corpo_sha256}   # W1: il corpo che la quote deve coprire


async def controlla_pc(user_id: int, dati: object) -> dict:
    """
    D232: `{torneo, risposta}`, il rapporto firmato appena nasce la sessione, prima dei match. Il PC si confronta con i ban
    dell'hardware: `ac_hardware_bannato` se non può giocare. Nessun punteggio qui: quello arriva con il rapporto del match.
    """
    if not isinstance(dati, dict):
        raise ErroreAC("ac_rapporto_non_valido")
    torneo = await build._torneo_con_ac(dati.get("torneo"), user_id)
    try:
        rapporto, sessione = await _controlla_firma(user_id, dati.get("risposta"), None, torneo["id"])
    except firma.ErroreFirma as errore:
        if errore.motivo == "firma":
            await controllo.esito_manomissione(torneo["id"], user_id, "firma_non_valida", {"dove": "pc"})
        raise ErroreAC("ac_rapporto_non_valido") from None
    await build.controlla_impronta(torneo["id"], user_id, sessione, (rapporto.get("driver") or {}).get("variante"))
    await ac_ban.ferma_se_bannato(torneo["id"], user_id, leggi_rapporto(rapporto).dati, repo._pool)
    await repo.segna_pc_controllato(torneo["id"], user_id)
    return {"pc": "ammesso"}


async def registra_rapporto(user_id: int, dati: dict, ambiente=None) -> dict:
    """
    Il rapporto dal programma: `risposta` è la risposta `RAPPORTO` del servizio, a 4 righe, tale e quale (la firma vale sul testo grezzo).
    Stesse regole del verdetto (match in corso, persona tra i giocatori, consenso valido). Un rapporto senza firma valida, con nonce
    scaduto o già usato o con una chiave diversa da quella del torneo NON entra nel punteggio: si salva il verdetto vuoto con il segnale
    `rapporto_non_firmato` (e il motivo) per lo staff. I segnali e l'esito li decide il server dal rapporto. Nessun ban automatico (D164).
    `da_avvisare`: il livello di rischio è salito rispetto ai rapporti già ricevuti per quel match.
    L'esito porta anche `mancanti` (sezioni ABI 2 assenti) e `scartati` (campi sconosciuti tolti).
    """
    if not isinstance(dati, dict):
        raise ErroreAC("ac_rapporto_non_valido")
    motivo, rapporto, sessione = None, None, None
    if dati.get("risposta") is not None:
        try:
            rapporto, sessione = await _controlla_firma(user_id, dati["risposta"], dati.get("match"))
        except firma.ErroreFirma as errore:
            motivo = errore.motivo
    elif dati.get("rapporto") is not None:
        motivo = "formato"  # il vecchio invio del JSON già letto: niente testo grezzo, niente firma
    else:
        raise ErroreAC("ac_rapporto_non_valido")
    base = {"match": dati.get("match"), "segnali": [], "versione_client": dati.get("versione_client", "")}
    if motivo is not None:
        esito = await registra_verdetto(user_id, base, ambiente, controlla_varianti=False)
        if motivo == "firma":  # testo cambiato dopo la firma del servizio: manomissione (D197), oltre al segnale per lo staff
            await controllo.esito_manomissione(esito["torneo"]["id"], user_id, "firma_non_valida", {"dove": "rapporto"})
        await repo.salva_non_firmato(esito["verdetto"]["id"], motivo)
        prima_volta = await repo.non_firmati_precedenti(esito["match"]["id"], user_id, esito["verdetto"]["id"]) == 0
        esito.update(rischio=None, da_avvisare=prima_volta, non_firmato=motivo, esito="non_firmato")
        return esito
    match = await repo.match(dati.get("match"))
    if match is not None:  # solo la build di quel torneo e giocatore: un'altra impronta è una manomissione (D197)
        await build.controlla_impronta(match["torneo_id"], user_id, sessione, (rapporto.get("driver") or {}).get("variante"))
        await _confronta_col_torneo(match["torneo_id"], user_id, match["id"], rapporto)
        await ac_ban.ferma_se_bannato(match["torneo_id"], user_id, leggi_rapporto(rapporto).dati, repo._pool)   # D232
    esito = await registra_verdetto(user_id, base | {"rapporto": rapporto}, ambiente)
    verdetto_id = esito["verdetto"]["id"]
    precedente = await repo.rischio_precedente(esito["match"]["id"], user_id, verdetto_id)
    legata = await ac_tpm_attivazione.legame(match["torneo_id"], user_id, sessione["chiave"], repo._pool,
                                             sessione.get("corpo_sha256", "")) if match is not None else None
    if match is not None:   # prima di _valuta_rischio, che salva le impronte nuove
        await _cambi_in_torneo(match["torneo_id"], user_id, esito["rapporto"].dati)
    esito["rischio"] = await _valuta_rischio(verdetto_id, esito["rapporto"], user_id, legata)
    esito["da_avvisare"] = rischio.da_avvisare(esito["rischio"].livello, precedente)  # mai un ban: solo un avviso a chi decide
    esito["non_firmato"] = None
    return esito


async def _confronta_col_torneo(torneo_id: int, user_id: int, match_id: int, rapporto: dict) -> None:
    """
    D210: il rapporto contro lo stato vero del torneo. A torneo in corso il servizio deve dirlo aperto e avere le sonde accese;
    l'elenco firmato deve essere l'ultimo pubblicato (W4). Se no un segnale allo staff con il dettaglio (mai un'esclusione: può
    essere un PC non riavviato, un Desktop non aggiornato o un guasto).
    """
    torneo = await repo.torneo(torneo_id)
    in_corso = torneo is not None and bool(torneo.get("ac_richiesto")) and torneo["stato"] == "aperto"
    differenze = torneo_logica.differenze_dal_torneo(rapporto, in_corso)
    pubblicato = await asyncio.to_thread(torneo_logica.elenco_pubblicato, os.environ)   # può leggere il file dell'elenco
    differenze += torneo_logica.differenze_elenco(rapporto, pubblicato)   # W4
    if differenze:
        await controllo.segnala_staff_una_volta(torneo_id, user_id, "stato_torneo_diverso",
                                                {"differenze": differenze, "match": match_id}, ",".join(differenze))


async def _cambi_in_torneo(torneo_id: int, user_id: int, dati: dict) -> None:
    """W5: EK o HWID cambiati da quando la persona ha la build del torneo. Un segnale allo staff (può essere un pezzo cambiato davvero)."""
    cambi = await ac_hwid.cambi_in_torneo(dati, user_id, await repo.prima_build_scaricata(torneo_id, user_id), repo._pool)
    if cambi:
        await controllo.segnala_staff_una_volta(torneo_id, user_id, "hwid_cambiati_in_torneo", {"dettaglio": cambi}, ",".join(cambi))


async def _valuta_rischio(verdetto_id: int, rapporto, user_id: int, legata=None) -> rischio.Valutazione:
    """
    Punteggio del rapporto contro il profilo della sua scheda (se maturo); un rapporto pulito insegna al profilo. Non banna nessuno.
    `legata`: la AIK attivata nella sessione (D205); senza, la quote del TPM non è mai «valida».
    """
    chiave = rischio.chiave_profilo(rapporto.dati)
    riferimento = rischio.profilo_di_riferimento(await repo.varianti_profilo(chiave)) if chiave else None
    tra_pc = await confronti.segnali(rapporto.dati, user_id, repo._pool)   # cloni e maggioranze tra PC diversi (AC6)
    tra_pc += await ac_hwid.segnali(rapporto.dati, user_id, repo._pool, legata)   # quote, EK, tipo di TPM e HWID cambiati (D205)
    valutazione = rischio.valuta(rapporto, riferimento, tra_pc)
    await repo.salva_rischio(verdetto_id, valutazione.punteggio, valutazione.livello,
                             [{"nome": s.nome, "peso": s.peso, "categoria": s.categoria} for s in valutazione.segnali])
    if chiave and rischio.rapporto_pulito_per_profilo(rapporto, valutazione):
        contenuto, variante = rischio.variante_profilo(rapporto.dati)
        await repo.impara_profilo(chiave, variante, contenuto, user_id, rischio.PROFILO_MAX_VARIANTI, rischio.PROFILO_MAX_RIGHE)
    await confronti.impara(rapporto.dati, user_id, pulito=valutazione.livello == "ok", pool=repo._pool)
    return valutazione


# ---------------------------------------------------------------- coda verso i partner
async def invia_http(partner: logica.Partner, corpo: bytes, firma: str) -> None:
    """Un POST all'indirizzo configurato dall'owner. Niente redirect, tempo e risposta limitati. Solleva se non è 2xx."""
    intestazioni = {"Content-Type": "application/json", "X-iYokai-Firma": f"sha256={firma}", "User-Agent": "iYokai-AC"}
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=TEMPO_INVIO)) as sessione:
        async with sessione.post(partner.url, data=corpo, headers=intestazioni, allow_redirects=False) as risposta:
            await risposta.content.read(MAX_RISPOSTA)
            if not 200 <= risposta.status < 300:
                raise RuntimeError(f"stato {risposta.status}")


async def svuota_coda(invia=invia_http, ambiente=None) -> dict[str, int]:
    """Un giro della coda. Prima di ogni invio si ricontrolla il consenso: se è stato revocato la segnalazione si annulla e il payload si svuota."""
    partner = _partner(ambiente)
    conto = {"inviate": 0, "errori": 0, "annullate": 0, "non_configurate": 0}
    for riga in await repo.segnalazioni_da_inviare():
        verdetto_torneo = await _torneo_della_segnalazione(riga)
        consenso = await repo.ultimo_consenso(riga["user_id"], verdetto_torneo["id"], logica.MODULO_ANTICHEAT) if verdetto_torneo else None
        if verdetto_torneo is None or riga["partner"] not in verdetto_torneo["partner"] \
                or not logica.consenso_invio(consenso, verdetto_torneo["versione_informativa"]):
            await repo.esito_segnalazione(riga["id"], "annullata", "consenso revocato")
            conto["annullate"] += 1
            continue
        destinazione = partner.get(riga["partner"])
        if destinazione is None:
            logger.warning("Segnalazione %s: partner non configurato, non invio.", riga["id"])
            await repo.esito_segnalazione(riga["id"], "non_configurato", "partner non configurato")
            conto["non_configurate"] += 1
            continue
        payload = riga["payload"] if isinstance(riga["payload"], dict) else json.loads(riga["payload"])
        corpo, firma = logica.corpo_firmato(payload, destinazione.segreto)
        try:
            await invia(destinazione, corpo, firma)
        except Exception as errore:  # noqa: BLE001 - rete del partner: si riprova con una pausa
            tentativi = riga["tentativi"] + 1
            finale = tentativi >= logica.MAX_TENTATIVI
            await repo.esito_segnalazione(riga["id"], "errore" if finale else "in_coda", type(errore).__name__,
                                          logica.attesa_secondi(tentativi))
            conto["errori"] += 1
            logger.info("Invio al partner %s fallito (%s).", riga["partner"], type(errore).__name__)
            continue
        await repo.esito_segnalazione(riga["id"], "inviata")
        conto["inviate"] += 1
    return conto


async def _torneo_della_segnalazione(riga):
    ver = await repo._pool.fetchrow(
        "SELECT t.* FROM ac_verdetti v JOIN tornei_match m ON m.id = v.match_id JOIN tornei t ON t.id = m.torneo_id WHERE v.id = $1",
        riga["verdetto_id"])
    return ver


# ---------------------------------------------------------------- avviso all'owner e diritti della persona
async def avvisa_sospetto(bot, testo: str) -> bool:
    """Il verdetto sospetto all'owner: nel canale `AC_ALERT_CHANNEL_ID` se c'è, altrimenti in privato. Nessuna menzione."""
    try:
        canale_id = int(os.environ.get("AC_ALERT_CHANNEL_ID", "0") or 0)
    except ValueError:
        canale_id = 0
    canale = bot.get_channel(canale_id) if canale_id else None
    if canale is not None:
        try:
            await canale.send(testo[:2000], allowed_mentions=discord.AllowedMentions.none())
            return True
        except discord.HTTPException:
            logger.warning("Avviso AC non inviato nel canale.", exc_info=True)
    from core.avvisi_owner import manda_dm_owner

    return await manda_dm_owner(bot, testo)


async def cancella_miei_dati(user_id: int) -> int:
    """Il diritto di cancellare: toglie verdetti e segnalazioni e revoca ogni consenso ancora valido."""
    for c in await repo.consensi_persona(user_id, 200):
        await revoca_consenso(user_id, c["torneo_id"], c["modulo"])
    return await repo.cancella_dati_ac_persona(user_id)
