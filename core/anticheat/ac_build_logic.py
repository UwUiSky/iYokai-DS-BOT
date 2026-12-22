"""
core/anticheat/ac_build_logic.py
================================
Build di iYokai AC per torneo e per giocatore (D172, D197): forma del manifesto firmato della build (stesso schema di
`core/base/rilasci.py`: JSON canonico firmato Ed25519 dall'owner), variante (SHA-256 di driver e servizio), testo della sfida che il
servizio firma con il segreto della build per registrare la chiave del torneo, e lettura della sezione `pulizia` del rapporto
finale. Funzioni pure: niente database, niente rete.
Funzioni coperte: SPEC D.19 (#179, D172, D197)
Dipende da: core/base/rilasci.py (canonico, firma, voci dei file), cryptography
"""

from __future__ import annotations

import hashlib
import re
from datetime import date

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

from core import rilasci

TIPO_MANIFESTO = "iyac-build"
SCHEMA = 1
FORNITORI = ("tpm", "software")
MAX_COPIE = 200            # copie trovate tenute nel rapporto della pulizia: il resto si conta
MAX_PERCORSO = 260
_SHA = re.compile(r"[0-9a-f]{64}")
_HEX128 = re.compile(r"[0-9a-f]{128}")
_UTENTE = re.compile(r"[1-9][0-9]{0,19}")
_DATA = re.compile(r"\d{4}-\d{2}-\d{2}")
# Un percorso di Windows come lo scrive il servizio: lettera, due punti, barre inverse; niente caratteri di controllo.
_PERCORSO = re.compile(r"[A-Za-z]:\\[^\x00-\x1f<>\"|?]{0,256}")   # «*» al posto del nome utente (\Users\*\)


def sha_valido(testo: object) -> bool:
    return isinstance(testo, str) and _SHA.fullmatch(testo) is not None


def hex128_valido(testo: object) -> bool:
    return isinstance(testo, str) and _HEX128.fullmatch(testo) is not None


def lotto_valido(lotto: str) -> bool:
    """Il nome del lotto mensile: `AAAA-MM`, con un suffisso breve facoltativo (`2027-01-b`)."""
    return re.fullmatch(r"[0-9]{4}-[0-9]{2}(-[a-z0-9]{1,8})?", lotto) is not None


def variante(sha_driver: str, sha_servizio: str) -> str:
    """Come la calcola il servizio (`IyacVariante`): SHA-256 dei due SHA-256 in byte, prima il driver."""
    return hashlib.sha256(bytes.fromhex(sha_driver) + bytes.fromhex(sha_servizio)).hexdigest()


def manifesto_valido(m: object) -> bool:
    """
    La forma del manifesto della build. Oltre allo schema dei rilasci (file scaricabili e file installati con i loro SHA): torneo,
    utente, SHA di driver e servizio (installati entrambi), variante coerente, `build` = impronta dei file installati, chiave pubblica
    della build e impronta del segreto (il segreto non arriva mai al server). Una forma storta si rifiuta tutta.
    """
    if not isinstance(m, dict) or m.get("tipo") != TIPO_MANIFESTO or m.get("schema") != SCHEMA:
        return False
    if isinstance(m.get("torneo"), bool) or not isinstance(m.get("torneo"), int) or not 0 < m["torneo"] < 2**63:
        return False
    if not isinstance(m.get("utente"), str) or not _UTENTE.fullmatch(m["utente"]) or int(m["utente"]) >= 2**63:
        return False
    if not isinstance(m.get("data"), str) or not _DATA.fullmatch(m["data"]):
        return False
    try:
        date.fromisoformat(m["data"])
    except ValueError:
        return False
    if not all(sha_valido(m.get(k)) for k in ("driver", "servizio", "variante", "build", "segreto")):
        return False
    if not hex128_valido(m.get("chiave_build")) or m["variante"] != variante(m["driver"], m["servizio"]):
        return False
    file = m.get("file")
    if not isinstance(file, list) or not 1 <= len(file) <= rilasci.MAX_FILE_PER_MANIFESTO or not all(rilasci._voce_file_valida(v) for v in file):
        return False
    installati = m.get("installati")
    if not isinstance(installati, dict) or not 2 <= len(installati) <= 100:
        return False
    if not all(isinstance(p, str) and 0 < len(p) <= 300 and not p.startswith(("/", "\\")) and ".." not in p and sha_valido(s)
               for p, s in installati.items()):
        return False
    if m["driver"] not in installati.values() or m["servizio"] not in installati.values():
        return False
    contenuto = m.get("contenuto")  # SHA-256 di ogni file dello zip (D197): il Desktop elevato li ricontrolla dopo l'estrazione
    if not isinstance(contenuto, dict) or not 2 <= len(contenuto) <= 100 or not all(
            isinstance(p, str) and 0 < len(p) <= 300 and not p.startswith(("/", "\\")) and ".." not in p and sha_valido(s) for p, s in contenuto.items()):
        return False
    if any(contenuto.get(p) != s for p, s in installati.items()) or "installa.ps1" not in contenuto:
        return False
    return m["build"] == rilasci.build_dei_file_installati(installati)


def messaggio_sessione(torneo: int, sfida: str, chiave: str, fornitore: str, variante_build: str) -> bytes:
    """Il testo che il servizio firma con il segreto della build (ECDSA P-256 su SHA-256). Uguale in `servizio/sessione.c`."""
    return f"IYAC-SESSIONE 1\n{torneo}\n{sfida}\n{chiave}\n{fornitore}\n{variante_build}".encode("ascii")


def messaggio_domanda(torneo: int, sfida: str, variante_build: str) -> bytes:
    """La domanda a sorpresa (D187): la firma il servizio col segreto della build. Uguale in `servizio/sessione.c`."""
    return f"IYAC-DOMANDA 1\n{torneo}\n{sfida}\n{variante_build}".encode("ascii")


def firma_ecdsa_valida(chiave_hex: str, testo: bytes, firma_hex: str) -> bool:
    """Chiave pubblica X||Y (128 hex) e firma r||s (128 hex), come le scrive il servizio."""
    if not hex128_valido(chiave_hex) or not hex128_valido(firma_hex):
        return False
    try:
        pubblica = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), b"\x04" + bytes.fromhex(chiave_hex))
        firma = bytes.fromhex(firma_hex)
        der = encode_dss_signature(int.from_bytes(firma[:32], "big"), int.from_bytes(firma[32:], "big"))
        pubblica.verify(der, testo, ec.ECDSA(hashes.SHA256()))
    except (InvalidSignature, ValueError):
        return False
    return True


def leggi_pulizia(rapporto: dict) -> dict | None:
    """
    La sezione `pulizia` del rapporto finale, ripulita: `copie_trovate` (percorso, SHA-256 e `tolta`: le `copie_non_tolte` del servizio,
    in uso fuori dalle cartelle dell'AC, hanno `tolta` falso e lo staff le vede), al massimo MAX_COPIE, le altre contate in `copie_omesse`;
    `file_rimossi`, `al_riavvio`. None se manca o ha la forma storta.
    """
    sezione = rapporto.get("pulizia") if isinstance(rapporto, dict) else None
    if not isinstance(sezione, dict):
        return None
    numeri = {}
    for campo in ("file_rimossi", "al_riavvio"):
        valore = sezione.get(campo)
        if isinstance(valore, bool) or not isinstance(valore, int) or not 0 <= valore < 2**31:
            return None
        numeri[campo] = valore
    omesse = sezione.get("copie_omesse", 0)
    if isinstance(omesse, bool) or not isinstance(omesse, int) or not 0 <= omesse < 2**31:
        return None
    copie, non_tolte = sezione.get("copie_trovate"), sezione.get("copie_non_tolte", [])
    if not isinstance(copie, list) or not isinstance(non_tolte, list):
        return None
    pulite = []
    for elenco, tolta in ((copie, True), (non_tolte, False)):
        for c in elenco:
            if not isinstance(c, dict) or not sha_valido(c.get("sha256")) or not isinstance(c.get("percorso"), str) \
                    or len(c["percorso"]) > MAX_PERCORSO or not _PERCORSO.fullmatch(c["percorso"]):
                return None
            pulite.append({"percorso": c["percorso"], "sha256": c["sha256"], "tolta": tolta})
    return {"copie_trovate": pulite[:MAX_COPIE], "copie_omesse": omesse + max(0, len(pulite) - MAX_COPIE),
            "copie_non_tolte": sum(1 for c in pulite if not c["tolta"]), **numeri}
