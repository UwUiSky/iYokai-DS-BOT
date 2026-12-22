"""
core/anticheat/ac_tpm_certificati.py
====================================
Catena del certificato EK del TPM verso le radici dei costruttori (D205). Molti certificati EK veri hanno seriali negativi o
nomi non in ordine, che i lettori severi rifiutano: qui c'è un lettore DER tollerante che prende solo ciò che serve (parte
firmata, algoritmo, firma, emittente, soggetto, chiave pubblica). Le date di validità e le estensioni non si controllano:
i certificati EK si usano anche oltre la scadenza (TCG EK Credential Profile 2.0, §2.1.5) e il nostro scopo è solo dire
«questo TPM viene da quel costruttore».
Le radici e gli intermedi stanno in `data/tpm_radici/<costruttore>.crt` (fonte e aggiornamento in `data/tpm_radici/FONTI.md`).
Funzioni coperte: SPEC D.19 (#179, D205)
Dipende da: `cryptography` (solo per le chiavi pubbliche e la verifica delle firme)
"""

from __future__ import annotations

import base64
import functools
import re
from dataclasses import dataclass, field
from pathlib import Path

from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa
from cryptography.hazmat.primitives.serialization import load_der_public_key

CARTELLA_RADICI = Path(__file__).resolve().parents[2] / "data" / "tpm_radici"
MAX_ANELLI = 6               # foglia, al più 4 intermedi, radice
MAX_BYTE_CERTIFICATO = 8192
MAX_BYTE_OID = 64            # gli OID veri dei certificati EK stanno sotto i 20 byte
MAX_BYTE_NUMERO_OID = 9      # un numero dell'OID fino a 63 bit

ESITI = ("valida", "firma_non_valida", "radice_sconosciuta", "non_leggibile", "non_configurata")

# OID dei nomi che servono a riconoscere il costruttore.
OID_CN, OID_O, OID_OU = "2.5.4.3", "2.5.4.10", "2.5.4.11"

# Algoritmo di firma -> (famiglia, hash). Quelli non qui (es. SM2) danno «non so» (None), mai «falso».
_FIRME = {
    "1.2.840.113549.1.1.5": ("rsa", hashes.SHA1), "1.2.840.113549.1.1.11": ("rsa", hashes.SHA256),
    "1.2.840.113549.1.1.12": ("rsa", hashes.SHA384), "1.2.840.113549.1.1.13": ("rsa", hashes.SHA512),
    "1.2.840.113549.1.1.10": ("pss", None),
    "1.2.840.10045.4.1": ("ecdsa", hashes.SHA1), "1.2.840.10045.4.3.2": ("ecdsa", hashes.SHA256),
    "1.2.840.10045.4.3.3": ("ecdsa", hashes.SHA384), "1.2.840.10045.4.3.4": ("ecdsa", hashes.SHA512),
}
_HASH_OID = {"1.3.14.3.2.26": hashes.SHA1, "2.16.840.1.101.3.4.2.1": hashes.SHA256,
             "2.16.840.1.101.3.4.2.2": hashes.SHA384, "2.16.840.1.101.3.4.2.3": hashes.SHA512}
_PEM = re.compile(rb"-----BEGIN CERTIFICATE-----(.+?)-----END CERTIFICATE-----", re.S)


class ErroreCertificato(ValueError):
    pass


# ---------------------------------------------------------------- DER tollerante
def _tlv(b: bytes, pos: int, fine: int) -> tuple[int, int, int]:
    """(tag, inizio del contenuto, fine del contenuto) dell'elemento in `pos`. Mai oltre `fine`."""
    if pos + 2 > fine:
        raise ErroreCertificato("corto")
    tag, n = b[pos], b[pos + 1]
    pos += 2
    if n & 0x80:
        k = n & 0x7F
        if k == 0 or k > 4 or pos + k > fine:
            raise ErroreCertificato("lunghezza")
        n = int.from_bytes(b[pos:pos + k], "big")
        pos += k
    if pos + n > fine:
        raise ErroreCertificato("lunghezza")
    return tag, pos, pos + n


def _figli(b: bytes, inizio: int, fine: int) -> list[tuple[int, int, int, int]]:
    """Gli elementi tra `inizio` e `fine`: (tag, inizio del contenuto, fine, inizio dell'elemento intero)."""
    uscita, pos = [], inizio
    while pos < fine:
        tag, s, e = _tlv(b, pos, fine)
        uscita.append((tag, s, e, pos))
        pos = e
        if len(uscita) > 64:
            raise ErroreCertificato("troppi")
    return uscita


def _oid(dati: bytes) -> str:
    """Un OID in DER come testo, con tetto alla lunghezza e a ogni numero (un numero enorme non arriva mai a `str`)."""
    if not dati or len(dati) > MAX_BYTE_OID or dati[-1] & 0x80:
        raise ErroreCertificato("oid")
    parti = [min(dati[0] // 40, 2), dati[0] - 40 * min(dati[0] // 40, 2)]
    valore, cifre = 0, 0
    for c in dati[1:]:
        valore = (valore << 7) | (c & 0x7F)
        cifre += 1
        if cifre > MAX_BYTE_NUMERO_OID:
            raise ErroreCertificato("oid")
        if not c & 0x80:
            parti.append(valore)
            valore, cifre = 0, 0
    return ".".join(str(p) for p in parti)


def _testo(tag: int, dati: bytes) -> str:
    if tag == 0x1E:
        return dati.decode("utf-16-be", "replace")
    return dati.decode("utf-8" if tag == 0x0C else "latin-1", "replace")


def _nome(b: bytes, s: int, e: int) -> tuple[tuple[str, str], ...]:
    """Un Name X.501 come coppie (OID, testo) nell'ordine del certificato."""
    coppie = []
    for tag_set, s1, e1, _ in _figli(b, s, e):
        for tag_seq, s2, e2, _ in _figli(b, s1, e1):
            parti = _figli(b, s2, e2)
            if len(parti) >= 2 and parti[0][0] == 0x06:
                coppie.append((_oid(b[parti[0][1]:parti[0][2]]), _testo(parti[1][0], b[parti[1][1]:parti[1][2]])))
    return tuple(coppie)


@dataclass(frozen=True)
class Certificato:
    der: bytes
    tbs: bytes
    algoritmo: str
    parametri: bytes
    firma: bytes
    emittente: tuple[tuple[str, str], ...]
    soggetto: tuple[tuple[str, str], ...]
    spki: bytes = field(repr=False)

    def testo(self, nome: tuple, oid: str) -> str:
        return " ".join(v for o, v in nome if o == oid)

    @property
    def emittente_testo(self) -> str:
        """Organizzazione, unità e nome comune dell'emittente, minuscoli: per riconoscere il costruttore."""
        return " ".join(v for o, v in self.emittente if o in (OID_O, OID_OU, OID_CN)).lower()


def chiave_nome(nome: tuple) -> tuple:
    """Confronto dei nomi indipendente dal tipo di stringa usato: OID e testo ripulito."""
    return tuple((o, " ".join(v.split()).lower()) for o, v in nome)


def leggi_certificato(der: bytes) -> Certificato:
    """
    Il certificato X.509 in DER, letto senza le regole severe. Solleva solo `ErroreCertificato` se la forma non regge:
    qualsiasi altro errore della lettura (indici, decodifica, numeri) diventa `ErroreCertificato`.
    """
    if not isinstance(der, (bytes, bytearray)) or not 16 <= len(der) <= MAX_BYTE_CERTIFICATO:
        raise ErroreCertificato("dimensione")
    try:
        return _leggi(bytes(der))
    except ErroreCertificato:
        raise
    except Exception as errore:   # noqa: BLE001 - dati del PC: ogni guasto del parsing è un certificato non leggibile
        raise ErroreCertificato("forma") from errore


def _leggi(der: bytes) -> Certificato:
    tag, s, e = _tlv(der, 0, len(der))
    if tag != 0x30:
        raise ErroreCertificato("forma")
    parti = _figli(der, s, e)
    if len(parti) != 3 or parti[0][0] != 0x30 or parti[1][0] != 0x30 or parti[2][0] != 0x03:
        raise ErroreCertificato("forma")
    tbs = der[parti[0][3]:parti[0][2]]
    alg = _figli(der, parti[1][1], parti[1][2])
    if not alg or alg[0][0] != 0x06:
        raise ErroreCertificato("algoritmo")
    algoritmo = _oid(der[alg[0][1]:alg[0][2]])
    parametri = der[alg[1][3]:alg[1][2]] if len(alg) > 1 else b""
    firma_grezza = der[parti[2][1]:parti[2][2]]
    if not firma_grezza or firma_grezza[0] != 0:
        raise ErroreCertificato("firma")
    campi = _figli(der, parti[0][1], parti[0][2])
    if campi and campi[0][0] == 0xA0:              # versione esplicita
        campi = campi[1:]
    if len(campi) < 6:
        raise ErroreCertificato("campi")
    # seriale, algoritmo, emittente, validità, soggetto, chiave pubblica
    if campi[2][0] != 0x30 or campi[4][0] != 0x30 or campi[5][0] != 0x30:
        raise ErroreCertificato("campi")
    return Certificato(der=der, tbs=tbs, algoritmo=algoritmo, parametri=parametri, firma=firma_grezza[1:],
                       emittente=_nome(der, campi[2][1], campi[2][2]), soggetto=_nome(der, campi[4][1], campi[4][2]),
                       spki=der[campi[5][3]:campi[5][2]])


def chiave_pubblica(cert: Certificato):
    """La chiave pubblica del certificato, o None se `cryptography` non la sa leggere."""
    try:
        return load_der_public_key(cert.spki)
    except (ValueError, UnsupportedAlgorithm):
        return None


def _hash_pss(parametri: bytes):
    """L'hash dei parametri RSASSA-PSS (di base SHA-1, RFC 4055)."""
    try:
        if not parametri:
            return hashes.SHA1
        _, s, e = _tlv(parametri, 0, len(parametri))
        for tag, s1, e1, _ in _figli(parametri, s, e):
            if tag == 0xA0:
                _, s2, e2 = _tlv(parametri, s1, e1)
                interno = _figli(parametri, s2, e2)
                if interno and interno[0][0] == 0x06:
                    return _HASH_OID.get(_oid(parametri[interno[0][1]:interno[0][2]]))
        return hashes.SHA1
    except Exception:   # noqa: BLE001 - parametri storti: algoritmo non gestito
        return None


def firmato_da(figlio: Certificato, padre: Certificato) -> bool | None:
    """True se la firma di `figlio` si verifica con la chiave di `padre`; False se non si verifica; None se l'algoritmo non è gestito."""
    famiglia, hash_cls = _FIRME.get(figlio.algoritmo, (None, None))
    if famiglia is None:
        return None
    pubblica = chiave_pubblica(padre)
    if pubblica is None:
        return None
    try:
        if famiglia in ("rsa", "pss"):
            if not isinstance(pubblica, rsa.RSAPublicKey):
                return False
            if famiglia == "pss":
                hash_cls = _hash_pss(figlio.parametri)
                if hash_cls is None:
                    return None
                schema = padding.PSS(mgf=padding.MGF1(hash_cls()), salt_length=padding.PSS.AUTO)
            else:
                schema = padding.PKCS1v15()
            pubblica.verify(figlio.firma, figlio.tbs, schema, hash_cls())
        else:
            if not isinstance(pubblica, ec.EllipticCurvePublicKey):
                return False
            pubblica.verify(figlio.firma, figlio.tbs, ec.ECDSA(hash_cls()))
    except (InvalidSignature, ValueError):
        return False
    return True


# ---------------------------------------------------------------- radici e intermedi dei costruttori
def certificati_da_testo(dati: bytes) -> list[bytes]:
    """I DER di un file: PEM (anche più blocchi) o un solo DER."""
    blocchi = _PEM.findall(dati)
    if blocchi:
        return [base64.b64decode(b"".join(b.split())) for b in blocchi]
    return [dati] if dati[:1] == b"\x30" else []


@dataclass
class Archivio:
    """Radici (autofirmate) e intermedi, indicizzati per soggetto."""
    per_soggetto: dict = field(default_factory=dict)
    radici: set = field(default_factory=set)      # DER delle radici

    def aggiungi(self, cert: Certificato) -> None:
        self.per_soggetto.setdefault(chiave_nome(cert.soggetto), []).append(cert)
        if chiave_nome(cert.soggetto) == chiave_nome(cert.emittente) and firmato_da(cert, cert):
            self.radici.add(cert.der)

    @property
    def vuoto(self) -> bool:
        return not self.radici


def carica_archivio(cartella: Path) -> Archivio:
    archivio = Archivio()
    if not cartella.is_dir():
        return archivio
    for file in sorted(cartella.glob("*.crt")):
        for der in certificati_da_testo(file.read_bytes()):
            try:
                archivio.aggiungi(leggi_certificato(der))
            except ErroreCertificato:
                continue
    return archivio


@functools.lru_cache(maxsize=1)
def archivio_dei_costruttori() -> Archivio:
    """Le radici e gli intermedi del repository, letti una volta."""
    return carica_archivio(CARTELLA_RADICI)


def verifica_catena(foglia: Certificato, archivio: Archivio) -> str:
    """
    Uno di `ESITI`. Si risale per soggetto ed emittente: ogni anello deve essere firmato dal successivo, fino a una radice
    dell'archivio. `firma_non_valida`: c'è un emittente noto ma la firma non torna. `radice_sconosciuta`: l'emittente non è
    nell'archivio (costruttore nuovo o intermedio mancante).
    """
    if archivio.vuoto:
        return "non_configurata"
    attuale, visti = foglia, set()
    for _ in range(MAX_ANELLI):
        if attuale.der in archivio.radici:
            return "valida"
        candidati = archivio.per_soggetto.get(chiave_nome(attuale.emittente), [])
        if not candidati:
            return "radice_sconosciuta"
        prossimo, dubbio = None, False
        for padre in candidati:
            esito = firmato_da(attuale, padre)
            if esito:
                prossimo = padre
                break
            dubbio = dubbio or esito is None
        if prossimo is None:
            return "radice_sconosciuta" if dubbio else "firma_non_valida"
        if prossimo.der in visti:
            return "radice_sconosciuta"
        visti.add(prossimo.der)
        attuale = prossimo
    return "radice_sconosciuta"
