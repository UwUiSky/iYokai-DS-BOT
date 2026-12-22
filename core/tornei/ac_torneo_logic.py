"""
core/tornei/ac_torneo_logic.py
==============================
Messaggio del torneo firmato dal server per il servizio iYokai AC (D210): apertura e chiusura del torneo e autorizzazioni per
riavvio, sonde spente, pulizia, fine e gioco 0. Testo, firma ECDSA P-256 (la verifica il servizio con CNG, che non ha Ed25519)
e confronto di un rapporto con lo stato vero del torneo e con l'ultimo elenco firmato pubblicato (W4: data e impronta dal file
`AC_ELENCO_FILE`; solo se manca vale `AC_ELENCO_ULTIMO` nel .env, «AAAA-MM-GG <sha256>», scritto a mano dall'owner). Funzioni pure (niente database, niente rete), tranne `elenco_pubblicato` che può leggere il file:
si chiama con `asyncio.to_thread`.
Formato uguale a `ac_driver/servizio/torneo_analisi.h`.
Funzioni coperte: SPEC D.19 (#179, D210)
"""

from __future__ import annotations

import hashlib
import re

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature

VARIABILE_CHIAVE = "AC_TORNEO_CHIAVE"   # 64 esadecimali: la parte privata P-256 del server, solo nel .env
INTESTAZIONE = "IYAC-TORNEO 1"
AZIONI = ("apri", "chiudi", "riavvio", "sonde_spegni", "pulizia", "fine", "gioco_0")
AZIONI_DI_CHIUSURA = ("chiudi", "sonde_spegni", "pulizia", "fine", "gioco_0")   # tolgono copertura: mai a torneo in corso
APRI_S = 72 * 3600          # un torneo aperto nel servizio si chiude da solo entro 72 ore
AUTORIZZAZIONE_S = 300      # un'autorizzazione vale 5 minuti (il servizio accetta fino a 10)
SESSIONE_VUOTA = "0" * 64
VARIABILE_ELENCO = "AC_ELENCO_ULTIMO"
_SHA = re.compile(r"[0-9a-f]{64}")
_ELENCO = re.compile(r"(\d{4}-\d{2}-\d{2}) ([0-9a-f]{64})")


def sha_valido(testo_: object) -> bool:
    return isinstance(testo_, str) and _SHA.fullmatch(testo_) is not None


def chiave_da_ambiente(ambiente: dict) -> ec.EllipticCurvePrivateKey | None:
    """La chiave privata del server (`AC_TORNEO_CHIAVE`, 64 esadecimali), o None se manca o è storta."""
    valore_testo = (ambiente.get(VARIABILE_CHIAVE) or "").strip().lower()
    if not sha_valido(valore_testo):
        return None
    valore = int(valore_testo, 16)
    try:
        return ec.derive_private_key(valore, ec.SECP256R1()) if valore else None
    except ValueError:
        return None


def chiave_pubblica_hex(chiave: ec.EllipticCurvePrivateKey) -> str:
    """X || Y come la vuole `IyacTorneoChiave` nel servizio."""
    n = chiave.public_key().public_numbers()
    return (n.x.to_bytes(32, "big") + n.y.to_bytes(32, "big")).hex()


def impronta_sessione(chiave_sessione: str | None) -> str:
    """SHA-256 della chiave del torneo (128 esadecimali, X || Y) come lo calcola il servizio; 64 zeri senza chiave."""
    if not isinstance(chiave_sessione, str) or re.fullmatch(r"[0-9a-f]{128}", chiave_sessione) is None:
        return SESSIONE_VUOTA
    return hashlib.sha256(bytes.fromhex(chiave_sessione)).hexdigest()


def testo(azione: str, torneo: int, build: str, sessione: str, scadenza: int, nonce: str) -> str:
    """Le sette righe firmate. ValueError se un campo è storto: il server non firma mai un testo dubbio."""
    if azione not in AZIONI or isinstance(torneo, bool) or not isinstance(torneo, int) or not 0 < torneo < 2**63:
        raise ValueError("ac_torneo_campo_non_valido")
    if not (sha_valido(build) and sha_valido(sessione) and sha_valido(nonce)):
        raise ValueError("ac_torneo_campo_non_valido")
    if isinstance(scadenza, bool) or not isinstance(scadenza, int) or not 0 < scadenza < 2**63:
        raise ValueError("ac_torneo_campo_non_valido")
    return f"{INTESTAZIONE}\n{azione}\n{torneo}\n{build}\n{sessione}\n{scadenza}\n{nonce}"


def firmato(chiave: ec.EllipticCurvePrivateKey, azione: str, torneo: int, build: str, sessione: str, scadenza: int,
            nonce: str) -> str:
    """Il messaggio intero da dare al servizio: le sette righe e `FIRMA <r||s>` (ECDSA P-256 su SHA-256)."""
    corpo = testo(azione, torneo, build, sessione, scadenza, nonce)
    r, s = decode_dss_signature(chiave.sign(corpo.encode("ascii"), ec.ECDSA(hashes.SHA256())))
    return corpo + "\nFIRMA " + (r.to_bytes(32, "big") + s.to_bytes(32, "big")).hex()


def scadenza_per(azione: str, adesso: int) -> int:
    return adesso + (APRI_S if azione == "apri" else AUTORIZZAZIONE_S)


def differenze_dal_torneo(rapporto: dict, torneo_in_corso: bool) -> list[str]:
    """
    Cosa del rapporto non torna con lo stato vero del torneo (D210): a torneo in corso il servizio deve dirlo aperto e avere le
    sonde accese. Solo segnali per lo staff: un campo assente non è una differenza (rapporto ABI 1, sezione mancante).
    """
    if not torneo_in_corso or not isinstance(rapporto, dict):
        return []
    differenze = []
    copertura = rapporto.get("copertura")
    if isinstance(copertura, dict) and copertura.get("torneo_aperto") is False:
        differenze.append("torneo_chiuso_nel_servizio")
    if rapporto.get("sonde_accese") is False:
        differenze.append("sonde_spente")
    return differenze


def elenco_pubblicato(ambiente: dict) -> tuple[str, str] | None:
    """
    (data, sha256) dell'ultimo elenco firmato pubblicato, o None. Si ricavano dal file firmato che il bot serve (`AC_ELENCO_FILE`);
    `AC_ELENCO_ULTIMO` vale solo se quel file non c'è o non passa i controlli.
    """
    from core import ac_elenco_file
    servito = ac_elenco_file.servito(ambiente)
    if servito is not None:
        return servito.data, servito.sha256
    m = _ELENCO.fullmatch((ambiente.get(VARIABILE_ELENCO) or "").strip())
    return (m.group(1), m.group(2)) if m else None


def differenze_elenco(rapporto: dict, pubblicato: tuple[str, str] | None) -> list[str]:
    """
    W4: l'elenco firmato del rapporto contro l'ultimo pubblicato. Più vecchio (`elenco_vecchio`), della stessa data ma con un'altra
    impronta (`elenco_diverso`), o il servizio che ne ha rifiutato uno più vecchio (`elenco_rimandato_vecchio`). Senza elenco
    pubblicato o senza sezione: niente. Il dettaglio porta le date, mai testo del giocatore.
    """
    sezione = rapporto.get("elenco") if isinstance(rapporto, dict) else None
    if pubblicato is None or not isinstance(sezione, dict):
        return []
    if sezione.get("stato") == "vecchio":
        return ["elenco_rimandato_vecchio"]
    data, sha = sezione.get("data"), sezione.get("sha256")
    if sezione.get("stato") != "ok" or not isinstance(data, str) or re.fullmatch(r"\d{4}-\d{2}-\d{2}", data) is None:
        return []
    if data < pubblicato[0]:
        return [f"elenco_vecchio {data} < {pubblicato[0]}"]
    if data == pubblicato[0] and sha != pubblicato[1]:
        return [f"elenco_diverso {data}"]
    return []
