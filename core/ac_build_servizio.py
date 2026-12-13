"""
core/ac_build_servizio.py
=========================
Build di iYokai AC per torneo e per giocatore e chiave del torneo (D172, D197). Registra la build fatta dal costruttore (manifesto
firmato dall'owner), la dà al Desktop di chi è iscritto a un torneo con l'AC (`GET /api/ac/pacchetto`), registra la chiave del torneo
nata nel servizio (`POST /api/ac/sessione`, firmata con il segreto della build), controlla che un rapporto venga da quella chiave e da
quella build, riceve il rapporto finale della pulizia (`POST /api/ac/pulizia`). La build vale solo finché il torneo non è chiuso.
Il driver viene dalla riserva di varianti attestate (lotti mensili dell'owner, scelta a caso a ogni download, ritiro immediato); il
servizio si ricostruisce per ogni download. Un'impronta sbagliata o una firma non valida è una manomissione (`core/ac_controllo.py`).
Funzioni coperte: SPEC D.19 (#179, D172, D197)
Dipende da: core/ac_build_logic.py, core/rilasci.py, core/repositories/tornei_repo.py
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets

from core import ac_build_logic as logica
from core import ac_firma_logic as firma
from core import iyokai_ac_logic as ac_logica
from core import ac_controllo as controllo
from core import rilasci
from core.iyokai_ac_logic import ErroreAC
from core.repositories.tornei_repo import tornei_repo as repo

STATI_TORNEO_VALIDI = ("bozza", "aperto")   # la build si prepara prima dell'inizio; a torneo chiuso non vale più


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
    consenso = await repo.ultimo_consenso(user_id, torneo["id"], ac_logica.MODULO_ANTICHEAT)
    if not ac_logica.consenso_valido(consenso, torneo["versione_informativa"]):
        raise ErroreAC("ac_consenso_mancante")   # niente si scarica prima del consenso all'anticheat (D164)
    build = await repo.prendi_build_da_scaricare(torneo["id"], user_id)
    if build is None:
        await repo.chiedi_build(torneo["id"], user_id, await scegli_driver())
        raise ErroreAC("ac_build_non_pronta")
    from core import iyokai_ac_servizio as servizio  # qui: servizio importa questo modulo

    nonce = await servizio.emetti_nonce(user_id)
    manifesto = build["manifesto"] if isinstance(build["manifesto"], dict) else json.loads(build["manifesto"])
    return {"manifesto": manifesto, "firma": build["firma"], "nonce": nonce["nonce"], "scade_tra": nonce["scade_tra"]}


# ------------------------------------------------------------------ chiave del torneo
async def registra_sessione(user_id: int, dati: object) -> dict:
    """
    `{torneo, sfida, chiave, fornitore, build, firma_build}`: la sfida è un nonce del server (una volta sola), `build` la variante
    della build installata, `firma_build` la firma del segreto della build su `messaggio_sessione`. La chiave vale solo per quel torneo.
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
        await controllo.esito_manomissione(torneo["id"], user_id, "build_vecchia", {"dove": "sessione", "variante": dati["build"]})
        raise ErroreAC("ac_manomissione")
    if not await repo.driver_attivo(build["sha_driver"]):
        raise ErroreAC("ac_variante_ritirata")    # il Desktop scarica una build nuova
    await repo.registra_sessione_ac(torneo["id"], user_id, build["id"], dati["chiave"], dati["fornitore"] == "tpm")
    return {"sessione": "registrata"}


async def controlla_chiave(user_id: int, torneo_id: int, chiave: str):
    """La sessione se il rapporto è firmato dalla chiave del torneo registrata per la persona; altrimenti `ErroreFirma("chiave")`."""
    sessione = await repo.sessione_ac(torneo_id, user_id)
    if sessione is None or not hmac.compare_digest(sessione["chiave"], chiave):
        raise firma.ErroreFirma("chiave")
    return sessione


async def controlla_impronta(torneo_id: int, user_id: int, sessione, variante_rapporto: object) -> None:
    """Il rapporto deve venire dalla build che ha registrato la chiave. Un'altra impronta è una manomissione (D197): `ac_manomissione`."""
    if isinstance(variante_rapporto, str) and hmac.compare_digest(sessione["variante"], variante_rapporto):
        return
    causa = await controllo.causa_impronta(torneo_id, user_id, variante_rapporto)
    await controllo.esito_manomissione(torneo_id, user_id, causa, {"dove": "rapporto",
                                                                   "variante": variante_rapporto if logica.sha_valido(variante_rapporto) else None})
    raise ErroreAC("ac_manomissione")


# ------------------------------------------------------------------ pulizia finale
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
    if not await repo.consuma_nonce(user_id, hashlib.sha256(letto.rapporto["nonce"].encode("ascii")).hexdigest()):
        raise ErroreAC("ac_pulizia_non_valida")
    await controlla_impronta(torneo["id"], user_id, sessione, (letto.rapporto.get("driver") or {}).get("variante"))
    sezione = logica.leggi_pulizia(letto.rapporto)
    if sezione is None:
        raise ErroreAC("ac_pulizia_non_valida")
    nuova = await repo.salva_pulizia(torneo["id"], user_id, sezione["copie_trovate"], sezione["file_rimossi"], sezione["al_riavvio"])
    return {"torneo": torneo, "nuova": nuova, "esito": controllo.esito_copie(sezione["copie_trovate"]), **sezione}
