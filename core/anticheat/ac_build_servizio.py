"""
core/anticheat/ac_build_servizio.py
===================================
Build di iYokai AC per torneo e per giocatore e chiave del torneo (D172, D197). Registra la build fatta dal costruttore (manifesto
firmato dall'owner), la dà al Desktop di chi è iscritto a un torneo con l'AC (`GET /api/ac/pacchetto`), registra la chiave del torneo
nata nel servizio (`POST /api/ac/sessione`, firmata con il segreto della build), controlla che un rapporto venga da quella chiave e da
quella build, riceve il rapporto finale della pulizia (`POST /api/ac/pulizia`). La build vale solo finché il torneo non è chiuso.
Il driver viene dalla riserva di varianti attestate (lotti mensili dell'owner, scelta a caso a ogni download, ritiro immediato); il
servizio si ricostruisce per ogni download e si ricambia ogni ROTAZIONE_S nella stessa sessione (D187); il server manda domande a
sorpresa ogni pochi minuti, a cui risponde solo la build della sessione, a tempo misurato (`/api/ac/domanda`). Un'impronta sbagliata o una firma non valida è una manomissione (`core/anticheat/ac_controllo.py`).
Con la sessione parte anche l'attivazione della AIK del TPM (D205): credenziale nella risposta, segreto aperto dal TPM con
`POST /api/ac/attiva` (`core/anticheat/ac_tpm_attivazione.py`). «Torneo aperto» e le azioni pericolose nel servizio (riavvio, sonde spente,
pulizia, fine) le autorizza il server con un messaggio firmato (`POST /api/ac/torneo`, D210, `core/tornei/ac_torneo_logic.py`). Segnali per
lo staff (W5): risposta giusta ma oltre RISPOSTA_LENTA_MS, stessa EK attivata da un'altra persona in un torneo aperto.
Funzioni coperte: SPEC D.19 (#179, D172, D197, D205, D210)
Dipende da: core/anticheat/ac_build_logic.py, core/base/rilasci.py, core/repositories/tornei_repo.py
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
from datetime import datetime, timezone

from core.confronto_sicuro import uguali
from core import ac_build_logic as logica
from core import ac_firma_logic as firma
from core import iyokai_ac_logic as ac_logica
from core import ac_controllo as controllo
from core import ac_tpm_attivazione as attivazione
from core import ac_torneo_logic as torneo_logica
from core import tornei_flusso_logic as flusso_logica
from core import rilasci
from core.iyokai_ac_logic import ErroreAC
from core.repositories.tornei_repo import tornei_repo as repo

STATI_TORNEO_VALIDI = ("bozza", "aperto")   # la build si prepara prima dell'inizio; a torneo chiuso non vale più
ROTAZIONE_S = 4 * 3600            # D187: il servizio si ricambia ogni 4 ore (nuovo pacchetto, stessa sessione, stesso driver)
TOLLERANZA_ROTAZIONE_S = 3600     # oltre ROTAZIONE_S + questo, i rapporti della build vecchia non valgono più (ac_build_scaduta)
ATTESA_CONTROLLO_PC_S = 600        # D232: entro questo tempo dalla sessione il PC deve essere passato dal controllo dei ban
DOMANDA_MIN_S, DOMANDA_MAX_S = 120, 360   # una domanda a sorpresa ogni 2-6 minuti, a caso
RISPOSTA_MAX_MS = 20_000          # più lenta di così: un servizio messo in pausa o emulato (la rete normale sta molto sotto)
RISPOSTA_LENTA_MS = 5_000         # W5: giusta ma oltre pochi secondi (servizio fermato un attimo, risposta girata altrove): segnale
TOLLERANZA_SCADUTE = 5            # dati di una build già sostituita: dalla quinta volta (e ogni 5) un avviso allo staff, mai esclusione


def _chiave_firma(ambiente=None):
    """La chiave pubblica dell'owner (la stessa dei rilasci del Desktop). Senza chiave nessuna build si registra."""
    return rilasci.chiave_da_testo((ambiente if ambiente is not None else os.environ).get("RILASCI_CHIAVE_PUBBLICA"))


async def _torneo_con_ac(torneo_id: object, user_id: int):
    """Il torneo, se esiste, chiede l'AC, non è chiuso e la persona è iscritta. Altrimenti `ac_torneo_sconosciuto`/`ac_build_non_ammessa`."""
    if isinstance(torneo_id, bool) or not isinstance(torneo_id, int) or not 0 < torneo_id < 2**63:
        raise ErroreAC("ac_torneo_sconosciuto")
    torneo = await repo.torneo(torneo_id)
    if torneo is None:
        raise ErroreAC("ac_torneo_sconosciuto")
    if not torneo.get("ac_richiesto") or torneo["stato"] not in STATI_TORNEO_VALIDI or not await repo.e_iscritto(torneo_id, user_id):
        raise ErroreAC("ac_build_non_ammessa")
    if await repo.piattaforma_di(torneo_id, user_id) != "pc":
        raise ErroreAC("ac_build_non_ammessa")   # D202: console e mobile non ricevono il pacchetto
    return torneo


# ------------------------------------------------------------------ riserva delle varianti del driver (aggiunta del 13/12/2026)
async def registra_variante_driver(sha_driver: object, lotto: object, attestata_il) -> bool:
    """Una variante attestata da Microsoft entra nella riserva (dallo script dell'owner). False se c'era già."""
    if not logica.sha_valido(sha_driver) or not isinstance(lotto, str) or not logica.lotto_valido(lotto):
        raise ErroreAC("ac_variante_non_valida")
    return await repo.registra_variante_driver(sha_driver, lotto, attestata_il)


async def ritira_variante_driver(sha_driver: object, motivo: str) -> bool:
    """Ritiro immediato: la variante non si sceglie più e le build con quel driver non si scaricano né registrano chiavi."""
    if not logica.sha_valido(sha_driver):
        raise ErroreAC("ac_variante_non_valida")
    return await repo.ritira_variante_driver(sha_driver, str(motivo or "")[:200])


async def riserva_driver() -> list[dict]:
    """Quante varianti per lotto e stato, per l'owner che decide il lotto del mese dopo (dallo script dell'owner)."""
    return [dict(r) for r in await repo.riserva_driver()]


async def coda_richieste_build(limite: int = 100) -> list[dict]:
    """Le build chieste e non ancora fatte (torneo, persona, driver scelto), per lo script del costruttore."""
    return [dict(r) for r in await repo.richieste_build_in_coda(limite)]


async def scegli_driver() -> str:
    """Una variante attiva scelta a caso (con `secrets`: chi studia una build non sa quale driver avrà la prossima)."""
    attive = await repo.varianti_driver_attive()
    if not attive:
        raise ErroreAC("ac_riserva_vuota")
    return secrets.choice(attive)


# ------------------------------------------------------------------ build
async def registra_build(manifesto: object, firma_b64: object, ambiente=None) -> int:
    """
    La build fatta dal costruttore per una richiesta in coda (persona, torneo, driver scelto). Si accetta solo se: il manifesto è
    firmato dall'owner e ha la forma giusta, il torneo chiede l'AC e non è chiuso, la persona è iscritta, il driver è ancora attivo
    nella riserva ed è quello della richiesta.
    """
    chiave = _chiave_firma(ambiente)
    if chiave is None or not isinstance(firma_b64, str) or len(firma_b64) > 200 or not logica.manifesto_valido(manifesto) \
            or not rilasci.firma_valida(manifesto, firma_b64, chiave):
        raise ErroreAC("ac_build_non_valida")
    user_id = int(manifesto["utente"])
    await _torneo_con_ac(manifesto["torneo"], user_id)
    if not await repo.driver_attivo(manifesto["driver"]):
        raise ErroreAC("ac_variante_ritirata")
    if not await repo.chiudi_richiesta_build(manifesto["torneo"], user_id, manifesto["driver"]):
        raise ErroreAC("ac_build_non_richiesta")
    build_id = await repo.registra_build(
        torneo_id=manifesto["torneo"], user_id=user_id, sha_driver=manifesto["driver"], sha_servizio=manifesto["servizio"],
        variante=manifesto["variante"], segreto_impronta=manifesto["segreto"], chiave_build=manifesto["chiave_build"],
        manifesto=manifesto, firma=firma_b64)
    if build_id is None:
        raise ErroreAC("ac_build_doppia")
    return build_id


async def pacchetto(user_id: int, torneo_id: object) -> dict:
    """
    Il pacchetto per il Desktop: il manifesto firmato di una build pronta e mai scaricata della persona per il torneo e un nonce
    nuovo (sfida per registrare la chiave del torneo dopo l'installazione). Serve il consenso all'anticheat. Ogni download usa una
    build nuova: se non ce n'è, si mette in coda una richiesta con un driver scelto a caso e si risponde `ac_build_non_pronta`
    (il Desktop riprova tra poco).
    """
    torneo = await _torneo_con_ac(torneo_id, user_id)
    if await repo.manomissione(torneo["id"], user_id) is not None:
        raise ErroreAC("ac_manomissione")   # D197: dopo una manomissione certa nessuna build nuova, anche se l'esclusione non è riuscita
    consenso = await repo.ultimo_consenso(user_id, torneo["id"], ac_logica.MODULO_ANTICHEAT)
    if not flusso_logica.consenso_ac_valido(consenso, torneo):
        raise ErroreAC("ac_consenso_mancante")   # niente si scarica prima del consenso all'anticheat (D164)
    build = await repo.prendi_build_da_scaricare(torneo["id"], user_id)
    if build is None:
        # Ricambio (D187): stesso driver della sessione finché è attivo (cambiarlo vorrebbe dire riavviare il PC).
        sessione = await repo.sessione_ac(torneo["id"], user_id)
        driver = sessione["sha_driver"] if sessione is not None and await repo.driver_attivo(sessione["sha_driver"]) else await scegli_driver()
        await repo.chiedi_build(torneo["id"], user_id, driver)
        raise ErroreAC("ac_build_non_pronta")
    from core import iyokai_ac_servizio as servizio  # qui: servizio importa questo modulo

    nonce = await servizio.emetti_nonce(user_id)
    manifesto = build["manifesto"] if isinstance(build["manifesto"], dict) else json.loads(build["manifesto"])
    return {"manifesto": manifesto, "firma": build["firma"], "nonce": nonce["nonce"], "scade_tra": nonce["scade_tra"],
            "rinnova_tra": ROTAZIONE_S}


# ------------------------------------------------------------------ chiave del torneo
async def registra_sessione(user_id: int, dati: object) -> dict:
    """
    `{torneo, sfida, chiave, fornitore, build, firma_build, aik?, ek_pub?}`: la sfida è un nonce del server (una volta sola), `build`
    la variante della build installata, `firma_build` la firma del segreto della build su `messaggio_sessione`. La chiave vale solo
    per quel torneo. Con `aik` ed `ek_pub` (D205) la risposta porta `attivazione`: la credenziale da aprire nel TPM (ATTIVA).
    """
    if not isinstance(dati, dict) or not firma.nonce_valido(dati.get("sfida")) or not logica.hex128_valido(dati.get("chiave")) \
            or dati.get("fornitore") not in logica.FORNITORI or not logica.sha_valido(dati.get("build")) \
            or not logica.hex128_valido(dati.get("firma_build")):
        raise ErroreAC("ac_sessione_non_valida")
    torneo = await _torneo_con_ac(dati.get("torneo"), user_id)
    if not await repo.consuma_nonce(user_id, hashlib.sha256(dati["sfida"].encode("ascii")).hexdigest()):
        raise ErroreAC("ac_sessione_non_valida")   # sfida scaduta o già usata: si chiede di nuovo, non è una manomissione
    build = await repo.build_per_variante(torneo["id"], user_id, dati["build"])
    if build is None or build["scaricata_il"] is None:
        causa = await controllo.causa_impronta(torneo["id"], user_id, dati["build"]) if build is None else "file_alterato"
        await controllo.esito_manomissione(torneo["id"], user_id, causa, {"dove": "sessione", "variante": dati["build"]})
        raise ErroreAC("ac_manomissione")
    testo = logica.messaggio_sessione(torneo["id"], dati["sfida"], dati["chiave"], dati["fornitore"], dati["build"])
    if not logica.firma_ecdsa_valida(build["chiave_build"], testo, dati["firma_build"]):
        await controllo.esito_manomissione(torneo["id"], user_id, "firma_non_valida", {"dove": "sessione"})
        raise ErroreAC("ac_manomissione")
    ultima = await repo.ultima_build_scaricata(torneo["id"], user_id)
    if ultima is not None and ultima["id"] != build["id"]:
        await _build_superata(torneo["id"], user_id)   # sua, non alterata, solo già sostituita: si installa quella nuova
        raise ErroreAC("ac_build_scaduta")
    if not await repo.driver_attivo(build["sha_driver"]):
        raise ErroreAC("ac_variante_ritirata")    # il Desktop scarica una build nuova
    await repo.registra_sessione_ac(torneo["id"], user_id, build["id"], dati["chiave"], dati["fornitore"] == "tpm")
    await repo.chiedi_build(torneo["id"], user_id, build["sha_driver"])   # la prossima, pronta per il ricambio (D187)
    esito = {"sessione": "registrata", "rinnova_tra": ROTAZIONE_S}
    credenziale = await attivazione.prepara(torneo["id"], user_id, dati["chiave"], dati, repo._pool)   # AIK da legare all'EK (D205)
    if credenziale is not None:
        esito["attivazione"] = credenziale
    return esito


async def attiva_aik(user_id: int, dati: object) -> dict:
    """
    `{torneo, segreto}`: il segreto che il TPM ha aperto con ActivateCredential (D205). Giusto, non scaduto e una volta sola:
    da qui la quote della sessione può essere «valida». Altrimenti `ac_sessione_non_valida` (si rifà la sessione; mai un ban).
    """
    if not isinstance(dati, dict):
        raise ErroreAC("ac_sessione_non_valida")
    torneo = await _torneo_con_ac(dati.get("torneo"), user_id)
    if not await attivazione.attiva(torneo["id"], user_id, dati.get("segreto"), repo._pool):
        raise ErroreAC("ac_sessione_non_valida")
    await _ek_condivisa(torneo["id"], user_id)
    return {"aik": "attivata"}


async def _ek_condivisa(torneo_id: int, user_id: int) -> None:
    """
    W5: la stessa EK (provata con ActivateCredential) attivata da un'altra persona in un torneo aperto: un PC per due account, o un
    TPM che firma per un altro. Segnale allo staff di ogni torneo coinvolto; agli altri tornei niente nomi di fuori. Mai esclusione.
    """
    altre = await attivazione.stessa_ek(torneo_id, user_id, repo._pool)
    if not altre:
        return
    qui = [f"<@{u}>" for t, u in altre if t == torneo_id]
    await controllo.segnala_staff_una_volta(torneo_id, user_id, "ek_condivisa", {"volte": len(altre), "dettaglio": qui},
                                            ",".join(str(u) for _, u in altre))
    for t, u in altre:
        if t != torneo_id:
            await controllo.segnala_staff_una_volta(t, u, "ek_condivisa", {"volte": 1, "dettaglio": []}, str(user_id))


async def autorizza_torneo(user_id: int, dati: object, ambiente=None) -> dict:
    """
    `{torneo, azione, sfida, build, sessione}`: il messaggio firmato dal server che il servizio vuole per aprire o chiudere il torneo e
    per riavvio, sonde spente, pulizia, fine e gioco 0 (D210). `sfida` è quella monouso del servizio, `build` la sua variante,
    `sessione` l'impronta della sua chiave del torneo (64 zeri se non c'è). Si firma solo se: la build è della persona per quel
    torneo ed è stata scaricata; la sessione, se c'è, è quella registrata; aprire e riavviare a torneo non chiuso, con iscrizione e
    consenso; le azioni che tolgono copertura solo a torneo chiuso o per chi non ne fa più parte. Torna `{messaggio, scadenza}`.
    """
    if not isinstance(dati, dict) or dati.get("azione") not in torneo_logica.AZIONI or not all(
            torneo_logica.sha_valido(dati.get(k)) for k in ("sfida", "build", "sessione")):
        raise ErroreAC("ac_autorizzazione_non_valida")
    chiave = torneo_logica.chiave_da_ambiente(ambiente if ambiente is not None else os.environ)
    if chiave is None:
        raise ErroreAC("ac_torneo_chiave_mancante")
    torneo_id, azione = dati.get("torneo"), dati["azione"]
    if isinstance(torneo_id, bool) or not isinstance(torneo_id, int) or not 0 < torneo_id < 2**63:
        raise ErroreAC("ac_torneo_sconosciuto")
    torneo = await repo.torneo(torneo_id)
    if torneo is None or not torneo.get("ac_richiesto"):
        raise ErroreAC("ac_torneo_sconosciuto")
    build = await repo.build_per_variante(torneo_id, user_id, dati["build"])
    if build is None or build["scaricata_il"] is None:
        raise ErroreAC("ac_autorizzazione_non_valida")   # non è una build sua per questo torneo: niente firma
    if dati["sessione"] != torneo_logica.SESSIONE_VUOTA:
        sessione = await repo.sessione_ac(torneo_id, user_id)
        if sessione is None or not uguali(torneo_logica.impronta_sessione(sessione["chiave"]), dati["sessione"]):
            raise ErroreAC("ac_autorizzazione_non_valida")
    in_corso = torneo["stato"] in STATI_TORNEO_VALIDI and await repo.e_iscritto(torneo_id, user_id)
    if azione in torneo_logica.AZIONI_DI_CHIUSURA:
        if in_corso:
            raise ErroreAC("ac_torneo_in_corso")   # chi gioca non spegne il controllo a metà torneo
    else:
        await _torneo_con_ac(torneo_id, user_id)   # aprire e riavviare: torneo non chiuso, iscrizione, PC
        if await repo.manomissione(torneo_id, user_id) is not None:
            raise ErroreAC("ac_manomissione")
        consenso = await repo.ultimo_consenso(user_id, torneo_id, ac_logica.MODULO_ANTICHEAT)
        if not flusso_logica.consenso_ac_valido(consenso, torneo):
            raise ErroreAC("ac_consenso_mancante")
    scadenza = torneo_logica.scadenza_per(azione, int(datetime.now(timezone.utc).timestamp()))
    messaggio = torneo_logica.firmato(chiave, azione, torneo_id, dati["build"], dati["sessione"], scadenza, dati["sfida"])
    return {"messaggio": messaggio, "scadenza": scadenza}


async def controlla_chiave(user_id: int, torneo_id: int, chiave: str):
    """La sessione se il rapporto è firmato dalla chiave del torneo registrata per la persona; altrimenti `ErroreFirma("chiave")`."""
    sessione = await repo.sessione_ac(torneo_id, user_id)
    if sessione is None or not uguali(sessione["chiave"], chiave):
        raise firma.ErroreFirma("chiave")
    return sessione


async def controlla_impronta(torneo_id: int, user_id: int, sessione, variante_rapporto: object, torneo_chiuso: bool = False) -> None:
    """
    Il rapporto deve venire dalla build che ha registrato la chiave. Un'altra impronta è una manomissione (D197): `ac_manomissione`.
    A torneo chiuso la freschezza della build non conta più (D199): niente ricambio da fare, la pulizia deve potersi registrare.
    """
    if isinstance(variante_rapporto, str) and uguali(sessione["variante"], variante_rapporto):
        if not torneo_chiuso and _build_scaduta(sessione):
            raise ErroreAC("ac_build_scaduta")    # il Desktop non ha ricambiato il servizio (D187): non è una manomissione
        return
    causa = await controllo.causa_impronta(torneo_id, user_id, variante_rapporto)
    if causa == "build_vecchia":   # ricambio in corso o pacchetto scaricato e non installato: non è una manomissione
        await _build_superata(torneo_id, user_id)
        raise ErroreAC("ac_build_scaduta")
    await controllo.esito_manomissione(torneo_id, user_id, causa, {"dove": "rapporto",
                                                                   "variante": variante_rapporto if logica.sha_valido(variante_rapporto) else None})
    raise ErroreAC("ac_manomissione")


async def _build_superata(torneo_id: int, user_id: int) -> None:
    volte = await repo.conta_build_scaduta(torneo_id, user_id)
    if volte and volte % TOLLERANZA_SCADUTE == 0:
        await controllo.segnala_staff(torneo_id, user_id, "build_scaduta", {"volte": volte})


def _build_scaduta(sessione) -> bool:
    scaricata = sessione.get("scaricata_il") if hasattr(sessione, "get") else None
    if scaricata is None:
        return False
    return (datetime.now(timezone.utc) - scaricata).total_seconds() > ROTAZIONE_S + TOLLERANZA_ROTAZIONE_S


# ------------------------------------------------------------------ domande a sorpresa (D187)
async def domanda(user_id: int, torneo_id: object) -> dict:
    """
    Il Desktop chiede ogni minuto; il server decide se è il momento (2-6 minuti a caso dall'ultima). Torna `{domanda: {id, sfida,
    entro_ms}}` o `{domanda: None, tra: secondi}`. Serve una sessione registrata. La domanda non risposta prima della successiva è «mancata».
    """
    torneo = await _torneo_con_ac(torneo_id, user_id)
    sessione = await repo.sessione_ac(torneo["id"], user_id)
    if sessione is None:
        raise ErroreAC("ac_sessione_assente")
    if sessione["pc_controllato_il"] is None and \
            (datetime.now(timezone.utc) - sessione["created_at"]).total_seconds() > ATTESA_CONTROLLO_PC_S:
        # D232: un Desktop modificato può saltare `/api/ac/pc`. Chi lo salta non passa inosservato.
        await controllo.segnala_staff_una_volta(torneo["id"], user_id, "pc_non_controllato", {})
    ultima = await repo.ultima_domanda(torneo["id"], user_id)
    if ultima is not None:
        passati = (datetime.now(timezone.utc) - ultima["emessa_il"]).total_seconds()
        attesa = ultima["prossima_s"]
        if passati < attesa:
            return {"domanda": None, "tra": int(attesa - passati) + 1}
    riga = await repo.nuova_domanda(torneo["id"], user_id, sessione["build_id"], secrets.token_hex(32),
                                    DOMANDA_MIN_S + secrets.randbelow(DOMANDA_MAX_S - DOMANDA_MIN_S + 1))
    return {"domanda": {"id": riga["id"], "sfida": riga["sfida"], "entro_ms": RISPOSTA_MAX_MS}}


async def risposta(user_id: int, dati: object) -> dict:
    """
    `{id, firma}`: firma del segreto della build della sessione su `messaggio_domanda`. Tempo misurato dal server (emissione →
    arrivo). Firma sbagliata: manomissione `firma_non_valida`. Tardiva (rete, PC sospeso, lag): segnale allo staff con quante e quando,
    mai esclusione.
    """
    if not isinstance(dati, dict) or isinstance(dati.get("id"), bool) or not isinstance(dati.get("id"), int) \
            or not 0 < dati["id"] < 2**63 or not logica.hex128_valido(dati.get("firma")):
        raise ErroreAC("ac_domanda_non_valida")
    riga = await repo.domanda(dati["id"], user_id)
    if riga is None or riga["esito"] != "in_attesa":
        raise ErroreAC("ac_domanda_non_valida")
    testo = logica.messaggio_domanda(riga["torneo_id"], riga["sfida"], riga["variante"])
    ricambiata = False
    if not logica.firma_ecdsa_valida(riga["chiave_build"], testo, dati["firma"]):
        # D199: il servizio si è ricambiato durante la domanda: la firma di un'altra build della stessa persona e dello stesso torneo non è manomissione.
        for altra in await repo.build_della_persona(riga["torneo_id"], user_id):
            if altra["id"] != riga["build_id"] and logica.firma_ecdsa_valida(
                    altra["chiave_build"], logica.messaggio_domanda(riga["torneo_id"], riga["sfida"], altra["variante"]), dati["firma"]):
                ricambiata = True
                break
    if ricambiata:
        esito_ricambio = "giusta" if riga["ms_ora"] <= RISPOSTA_MAX_MS else "tardiva"
        chiusa = await repo.chiudi_domanda(riga["id"], user_id, esito_ricambio)
        if chiusa is None:
            raise ErroreAC("ac_domanda_non_valida")
        await _build_superata(riga["torneo_id"], user_id)
        await _se_lenta(riga["torneo_id"], user_id, esito_ricambio, chiusa["ms"])
        return {"esito": esito_ricambio, "ms": chiusa["ms"]}
    if not logica.firma_ecdsa_valida(riga["chiave_build"], testo, dati["firma"]):
        await repo.chiudi_domanda(riga["id"], user_id, "sbagliata")
        await controllo.esito_manomissione(riga["torneo_id"], user_id, "firma_non_valida", {"dove": "domanda"})
        raise ErroreAC("ac_manomissione")
    esito = "giusta" if riga["ms_ora"] <= RISPOSTA_MAX_MS else "tardiva"
    chiusa = await repo.chiudi_domanda(riga["id"], user_id, esito)
    if chiusa is None:
        raise ErroreAC("ac_domanda_non_valida")
    if esito == "tardiva":
        quando = await repo.domande_tardive_quando(riga["torneo_id"], user_id)
        await controllo.segnala_staff(riga["torneo_id"], user_id, "risposte_tardive", {
            "volte": await repo.domande_tardive(riga["torneo_id"], user_id),
            "quando": [{"ora": q["emessa_il"].isoformat(timespec="seconds"), "ms": q["ms"]} for q in quando]})
    await _se_lenta(riga["torneo_id"], user_id, esito, chiusa["ms"])
    return {"esito": esito, "ms": chiusa["ms"]}


async def _se_lenta(torneo_id: int, user_id: int, esito: str, ms: int) -> None:
    """W5: una risposta giusta ma più lenta di RISPOSTA_LENTA_MS è un segnale per lo staff (una volta ogni mezz'ora), mai un'esclusione."""
    if esito == "giusta" and ms > RISPOSTA_LENTA_MS:
        await controllo.segnala_staff_una_volta(torneo_id, user_id, "risposta_lenta", {"dettaglio": [f"{ms} ms"]}, "lenta")


# ------------------------------------------------------------------ pulizia finale
PULIZIA_TARDIVA_GIORNI = 7   # D199: a torneo chiuso il rapporto di pulizia si accetta anche con il nonce scaduto, fino a 7 giorni dalla chiusura


def _pulizia_ancora_ammessa(torneo) -> bool:
    chiuso = torneo["chiuso_il"] if torneo["stato"] == "chiuso" else None
    return chiuso is not None and (datetime.now(timezone.utc) - chiuso).total_seconds() <= PULIZIA_TARDIVA_GIORNI * 86400


async def registra_pulizia(user_id: int, dati: object) -> dict:
    """
    Il rapporto finale della pulizia (`{torneo, risposta}`), firmato con la chiave del torneo prima di cancellarla. Vale anche a torneo
    chiuso (la pulizia si fa proprio alla chiusura). Torna `{torneo, copie_trovate, copie_omesse, file_rimossi, al_riavvio, nuova}`;
    `nuova` è False se il rapporto era già arrivato. Errori: `ac_pulizia_non_valida`, `ac_torneo_sconosciuto`.
    """
    if not isinstance(dati, dict) or isinstance(dati.get("torneo"), bool) or not isinstance(dati.get("torneo"), int):
        raise ErroreAC("ac_pulizia_non_valida")
    torneo = await repo.torneo(dati["torneo"]) if 0 < dati["torneo"] < 2**63 else None
    if torneo is None:
        raise ErroreAC("ac_torneo_sconosciuto")
    try:
        letto = firma.leggi_risposta(dati.get("risposta"))
        sessione = await controlla_chiave(user_id, torneo["id"], letto.chiave)
    except firma.ErroreFirma:
        raise ErroreAC("ac_pulizia_non_valida") from None
    impronta_nonce = hashlib.sha256(letto.rapporto["nonce"].encode("ascii")).hexdigest()
    if _pulizia_ancora_ammessa(torneo):
        consumato = await repo.consuma_nonce_pulizia(user_id, impronta_nonce)   # D199: rete caduta, PC riavviato: il rapporto arriva tardi
    else:
        consumato = await repo.consuma_nonce(user_id, impronta_nonce)
    if not consumato:
        raise ErroreAC("ac_pulizia_non_valida")
    await controlla_impronta(torneo["id"], user_id, sessione, (letto.rapporto.get("driver") or {}).get("variante"), torneo["stato"] == "chiuso")
    sezione = logica.leggi_pulizia(letto.rapporto)
    if sezione is None:
        raise ErroreAC("ac_pulizia_non_valida")
    nuova = await repo.salva_pulizia(torneo["id"], user_id, sezione["copie_trovate"], sezione["file_rimossi"], sezione["al_riavvio"])
    return {"torneo": torneo, "nuova": nuova, "esito": controllo.esito_copie(sezione["copie_trovate"]), **sezione}
