"""
ac_driver/strumenti/elenco.py
=============================
Costruisce, firma e verifica l'elenco dei dispositivi da DMA, dei produttori di FPGA e dei driver
vulnerabili usato dal servizio iYokaiAC. Le regole sono le stesse di servizio/elenco.c.
Funzioni coperte: SPEC D.18, D165.

Uso (la chiave privata resta FUORI dal repository, su una macchina dell'owner):
    python elenco.py chiavi --privata C:\\chiavi\\elenco.pem
    python elenco.py firma --privata C:\\chiavi\\elenco.pem --corpo corpo.txt --uscita elenco.txt
    python elenco.py verifica --pubblica <128 hex> --elenco elenco.txt
"""

from __future__ import annotations

import argparse
import getpass
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature, encode_dss_signature

INTESTAZIONE = "IYAC-ELENCO 1"
MAX_BYTE = 64 * 1024
MAX_RIGA = 200
MAX_DEV = 2048
MAX_VEN = 256
MAX_DRV = 4096
MAX_INP = 1024  # dispositivi di input noti (VID:PID USB), AC6
MAX_INC = 128   # chip programmabili che possono fingere un mouse (VID USB), AC6
_ETICHETTA = re.compile(r"[a-z0-9_-]{1,32}")
_HEX4 = re.compile(r"[0-9A-Fa-f]{4}")
_HEX64 = re.compile(r"[0-9A-Fa-f]{64}")
_DATA = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


@dataclass
class Elenco:
    data: str = ""
    dev: list[tuple[int, int, str]] = field(default_factory=list)
    ven: list[tuple[int, str]] = field(default_factory=list)
    drv: list[tuple[bytes, str]] = field(default_factory=list)
    inp: list[tuple[int, int, str]] = field(default_factory=list)
    inc: list[tuple[int, str]] = field(default_factory=list)


def _controlla_riga(riga: str, elenco: Elenco) -> None:
    """Una riga del corpo; ValueError se non rispetta il formato (stesse regole del servizio)."""
    if not riga or len(riga) > MAX_RIGA:
        raise ValueError("riga vuota o troppo lunga")
    campi = riga.split(" ")
    if any(c == "" for c in campi) or len(campi) > 4:
        raise ValueError("spazi non validi")
    tipo = campi[0]
    if tipo == "data":
        if len(campi) != 2 or elenco.data or not _DATA.fullmatch(campi[1]):
            raise ValueError("data non valida")
        elenco.data = campi[1]
    elif tipo == "dev":
        if len(campi) != 4 or len(elenco.dev) >= MAX_DEV:
            raise ValueError("dev non valido")
        if not (_HEX4.fullmatch(campi[1]) and _HEX4.fullmatch(campi[2]) and _ETICHETTA.fullmatch(campi[3])):
            raise ValueError("dev non valido")
        elenco.dev.append((int(campi[1], 16), int(campi[2], 16), campi[3]))
    elif tipo == "ven":
        if len(campi) != 3 or len(elenco.ven) >= MAX_VEN:
            raise ValueError("ven non valido")
        if not (_HEX4.fullmatch(campi[1]) and _ETICHETTA.fullmatch(campi[2])):
            raise ValueError("ven non valido")
        elenco.ven.append((int(campi[1], 16), campi[2]))
    elif tipo == "drv":
        if len(campi) != 3 or len(elenco.drv) >= MAX_DRV:
            raise ValueError("drv non valido")
        if not (_HEX64.fullmatch(campi[1]) and _ETICHETTA.fullmatch(campi[2])):
            raise ValueError("drv non valido")
        elenco.drv.append((bytes.fromhex(campi[1]), campi[2]))
    elif tipo == "inp":
        if len(campi) != 4 or len(elenco.inp) >= MAX_INP:
            raise ValueError("inp non valido")
        if not (_HEX4.fullmatch(campi[1]) and _HEX4.fullmatch(campi[2]) and _ETICHETTA.fullmatch(campi[3])):
            raise ValueError("inp non valido")
        elenco.inp.append((int(campi[1], 16), int(campi[2], 16), campi[3]))
    elif tipo == "inc":
        if len(campi) != 3 or len(elenco.inc) >= MAX_INC:
            raise ValueError("inc non valido")
        if not (_HEX4.fullmatch(campi[1]) and _ETICHETTA.fullmatch(campi[2])):
            raise ValueError("inc non valido")
        elenco.inc.append((int(campi[1], 16), campi[2]))
    else:
        raise ValueError("tipo di riga sconosciuto")


def leggi_corpo(testo: bytes) -> Elenco:
    """Controlla il corpo firmato (intestazione compresa, firma esclusa)."""
    for b in testo:
        if b != 0x0A and not 0x20 <= b <= 0x7E:
            raise ValueError("carattere non ammesso")
    if not testo.endswith(b"\n"):
        raise ValueError("manca l'a capo finale")
    righe = testo.decode("ascii").split("\n")[:-1]
    if not righe or righe[0] != INTESTAZIONE:
        raise ValueError("intestazione mancante")
    elenco = Elenco()
    for riga in righe[1:]:
        _controlla_riga(riga, elenco)
    if not elenco.data:
        raise ValueError("data mancante")
    return elenco


def chiave_pubblica_xy(chiave: ec.EllipticCurvePublicKey) -> bytes:
    numeri = chiave.public_numbers()
    return numeri.x.to_bytes(32, "big") + numeri.y.to_bytes(32, "big")


def chiave_da_xy(xy: bytes) -> ec.EllipticCurvePublicKey:
    if len(xy) != 64:
        raise ValueError("la chiave pubblica deve essere di 64 byte")
    return ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), b"\x04" + xy)


def firma_grezza(chiave: ec.EllipticCurvePrivateKey, dati: bytes) -> bytes:
    """Firma ECDSA P-256/SHA-256 nel formato r||s (64 byte) che usa CNG."""
    r, s = decode_dss_signature(chiave.sign(dati, ec.ECDSA(hashes.SHA256())))
    return r.to_bytes(32, "big") + s.to_bytes(32, "big")


def verifica_grezza(pubblica: ec.EllipticCurvePublicKey, dati: bytes, firma: bytes) -> bool:
    if len(firma) != 64:
        return False
    der = encode_dss_signature(int.from_bytes(firma[:32], "big"), int.from_bytes(firma[32:], "big"))
    try:
        pubblica.verify(der, dati, ec.ECDSA(hashes.SHA256()))
    except InvalidSignature:
        return False
    return True


def costruisci(corpo: bytes, chiave: ec.EllipticCurvePrivateKey) -> bytes:
    """Controlla il corpo e aggiunge la riga `firma`. Il risultato va al servizio così com'è."""
    leggi_corpo(corpo)
    completo = corpo + b"firma " + firma_grezza(chiave, corpo).hex().encode("ascii") + b"\n"
    if len(completo) > MAX_BYTE:
        raise ValueError("elenco troppo grande")
    return completo


def verifica(dati: bytes, pubblica_xy: bytes) -> Elenco:
    """Verifica firma e formato; ValueError al primo problema (come il servizio, che scarta tutto)."""
    if not dati or len(dati) > MAX_BYTE or not dati.endswith(b"\n"):
        raise ValueError("dimensione o fine non valida")
    inizio_firma = dati.rstrip(b"\n").rfind(b"\n") + 1
    if inizio_firma <= 0:
        raise ValueError("manca la firma")
    riga_firma = dati[inizio_firma:-1]
    if not re.fullmatch(rb"firma [0-9a-fA-F]{128}", riga_firma):
        raise ValueError("riga della firma non valida")
    corpo = dati[:inizio_firma]
    if not verifica_grezza(chiave_da_xy(pubblica_xy), corpo, bytes.fromhex(riga_firma[6:].decode("ascii"))):
        raise ValueError("firma non valida")
    return leggi_corpo(corpo)


def _comando_chiavi(args: argparse.Namespace) -> int:
    percorso = Path(args.privata)
    if percorso.exists():
        print("Il file esiste già: non lo sovrascrivo.", file=sys.stderr)
        return 1
    parola = getpass.getpass("Parola d'ordine per la chiave privata: ")
    if len(parola) < 12:
        print("Servono almeno 12 caratteri.", file=sys.stderr)
        return 1
    chiave = ec.generate_private_key(ec.SECP256R1())
    pem = chiave.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.BestAvailableEncryption(parola.encode("utf-8")),
    )
    percorso.write_bytes(pem)
    xy = chiave_pubblica_xy(chiave.public_key())
    print("Chiave pubblica (da incollare in servizio/elenco.c, IyacElencoChiave):")
    print(", ".join(f"0x{b:02X}" for b in xy))
    print("In esadecimale:", xy.hex())
    return 0


def _comando_firma(args: argparse.Namespace) -> int:
    parola = getpass.getpass("Parola d'ordine della chiave privata: ")
    chiave = serialization.load_pem_private_key(Path(args.privata).read_bytes(), parola.encode("utf-8"))
    if not isinstance(chiave, ec.EllipticCurvePrivateKey) or chiave.curve.name != "secp256r1":
        print("Serve una chiave P-256.", file=sys.stderr)
        return 1
    Path(args.uscita).write_bytes(costruisci(Path(args.corpo).read_bytes(), chiave))
    return 0


def _comando_verifica(args: argparse.Namespace) -> int:
    elenco = verifica(Path(args.elenco).read_bytes(), bytes.fromhex(args.pubblica))
    print(f"ok: data {elenco.data}, dev {len(elenco.dev)}, ven {len(elenco.ven)}, drv {len(elenco.drv)}, inp {len(elenco.inp)}, inc {len(elenco.inc)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Elenco firmato di iYokai AC")
    sotto = parser.add_subparsers(dest="comando", required=True)
    p = sotto.add_parser("chiavi")
    p.add_argument("--privata", required=True)
    p = sotto.add_parser("firma")
    p.add_argument("--privata", required=True)
    p.add_argument("--corpo", required=True)
    p.add_argument("--uscita", required=True)
    p = sotto.add_parser("verifica")
    p.add_argument("--pubblica", required=True)
    p.add_argument("--elenco", required=True)
    args = parser.parse_args(argv)
    return {"chiavi": _comando_chiavi, "firma": _comando_firma, "verifica": _comando_verifica}[args.comando](args)


if __name__ == "__main__":
    raise SystemExit(main())
