#!/usr/bin/env python3
"""
scripts/firma_rilascio.py
=========================
Lo strumento dell'owner per firmare i rilasci di iYokai Desktop (AG, D163, #108). Va usato sul PC dell'owner o della
costruzione, MAI sul server: la chiave privata non sta nel repository né sul server.
  genera-chiavi --privata FILE [--scrivi-pubblica FILE.py]   crea la coppia (una volta); stampa solo la chiave pubblica
  integrita CARTELLA --versione X.Y.Z                         firma l'elenco dei file installati (prima dell'installatore)
  rilascio --versione X.Y.Z --canale stabile --installatore FILE --integrita FILE --uscita CARTELLA [--minima X.Y.Z] [--nota it=testo] [--authenticode]
La chiave privata si legge da `--privata FILE` o dalla variabile `IYOKAI_CHIAVE_PRIVATA` (base64): mai dalla riga di comando,
mai stampata. Il file della chiave si crea con permessi solo del proprietario e si rifiuta dentro un repository git.
Funzioni coperte: SPEC D.16 (#108)
Dipende da: cryptography
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import sys
import time
from datetime import date
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat

NOME_INSTALLATORE = "iyokai-desktop-setup.exe"
SALTA = {"integrita.json", "integrita.sig"}
_VERSIONE = re.compile(r"^\d{1,4}\.\d{1,4}\.\d{1,4}$")


def canonico(dati) -> bytes:
    """Uguale a `core/rilasci.canonico` e a `aggiornamenti.canonico` del programma (un test li confronta)."""
    return json.dumps(dati, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_file(percorso: Path) -> str:
    h = hashlib.sha256()
    with open(percorso, "rb") as f:
        for pezzo in iter(lambda: f.read(1024 * 1024), b""):
            h.update(pezzo)
    return h.hexdigest()


def elenco_installati(cartella: Path) -> dict[str, str]:
    """`percorso relativo (con /) -> SHA-256` di ogni file installato, senza i file di integrità e senza il disinstallatore."""
    risultato: dict[str, str] = {}
    for p in sorted(cartella.rglob("*")):
        rel = p.relative_to(cartella).as_posix()
        if p.is_file() and rel not in SALTA and not p.name.lower().startswith("unins"):
            risultato[rel] = sha256_file(p)
    return risultato


def build_id(installati: dict[str, str]) -> str:
    return hashlib.sha256(canonico(installati)).hexdigest()


def _dentro_git(percorso: Path) -> bool:
    return any((p / ".git").exists() for p in [percorso.resolve(), *percorso.resolve().parents])


def carica_privata(file: str | None) -> Ed25519PrivateKey:
    testo = Path(file).read_text(encoding="ascii").strip() if file else os.environ.get("IYOKAI_CHIAVE_PRIVATA", "").strip()
    if not testo:
        sys.exit("Manca la chiave privata: usa --privata FILE oppure la variabile IYOKAI_CHIAVE_PRIVATA.")
    try:
        return Ed25519PrivateKey.from_private_bytes(base64.b64decode(testo, validate=True))
    except ValueError:
        sys.exit("La chiave privata non è valida (serve base64 di 32 byte).")


def pubblica_di(privata: Ed25519PrivateKey) -> str:
    return base64.b64encode(privata.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)).decode()


def firma(privata: Ed25519PrivateKey, dati: dict) -> str:
    return base64.b64encode(privata.sign(canonico(dati))).decode()


def scrivi_firmato(cartella: Path, nome: str, dati: dict, privata: Ed25519PrivateKey) -> None:
    cartella.mkdir(parents=True, exist_ok=True)
    (cartella / f"{nome}.json").write_bytes(canonico(dati))
    (cartella / f"{nome}.sig").write_text(firma(privata, dati), encoding="ascii")


def cmd_genera(args) -> None:
    file = Path(args.privata)
    if file.exists():
        sys.exit(f"{file} esiste già: non lo sovrascrivo (perderesti la chiave).")
    if _dentro_git(file.parent):
        sys.exit("Il file della chiave privata non può stare dentro un repository git: scegli una cartella fuori.")
    privata = Ed25519PrivateKey.generate()
    grezza = privata.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    descrittore = os.open(file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descrittore, "w", encoding="ascii") as f:
        f.write(base64.b64encode(grezza).decode())
    pubblica = pubblica_di(privata)
    if args.scrivi_pubblica:
        percorso = Path(args.scrivi_pubblica)
        testo = percorso.read_text(encoding="utf-8")
        nuovo = re.sub(r'^CHIAVE_PUBBLICA = ".*"', f'CHIAVE_PUBBLICA = "{pubblica}"', testo, count=1, flags=re.M)
        percorso.write_text(nuovo, encoding="utf-8")
    print("Chiave pubblica (da mettere in RILASCI_CHIAVE_PUBBLICA nel .env del bot e nel programma):")
    print(pubblica)
    print(f"La chiave privata è in {file}: fanne una copia al sicuro, non metterla mai nel repository né sul server.")


def cmd_integrita(args) -> None:
    cartella = Path(args.cartella)
    if not cartella.is_dir() or not _VERSIONE.match(args.versione):
        sys.exit("Cartella o versione non valide.")
    installati = elenco_installati(cartella)
    if not installati:
        sys.exit("La cartella è vuota.")
    dati = {"versione": args.versione, "build": build_id(installati), "installati": installati}
    scrivi_firmato(cartella, "integrita", dati, carica_privata(args.privata))
    print(f"Build {dati['build']} ({len(installati)} file): integrita.json e integrita.sig scritti in {cartella}.")


def cmd_rilascio(args) -> None:
    if not _VERSIONE.match(args.versione) or not _VERSIONE.match(args.minima or args.versione) or args.canale not in ("stabile", "prova"):
        sys.exit("Versione, minima o canale non validi.")
    integrita = json.loads(Path(args.integrita).read_text(encoding="utf-8"))
    if integrita.get("versione") != args.versione or integrita.get("build") != build_id(integrita.get("installati", {})):
        sys.exit("Il file di integrità non è di questa versione o non è coerente.")
    note = {}
    for voce in args.nota or []:
        lingua, _, testo = voce.partition("=")
        if not re.fullmatch(r"[a-z]{2}(-[A-Z]{2})?", lingua) or not testo or len(testo) > 600:
            sys.exit("--nota vuole lingua=testo (massimo 600 caratteri).")
        note[lingua] = testo
    uscita = Path(args.uscita)
    destinazione = uscita / "desktop" / args.versione
    destinazione.mkdir(parents=True, exist_ok=True)
    copia = destinazione / NOME_INSTALLATORE
    shutil.copyfile(args.installatore, copia)
    manifesto = {
        "versione": args.versione, "data": date.today().isoformat(), "firmato_il": int(time.time()), "canale": args.canale, "minima": args.minima or args.versione,
        "build": integrita["build"], "installati": integrita["installati"], "note": note,
        "file": [{
            "nome": NOME_INSTALLATORE, "percorso": f"desktop/{args.versione}/{NOME_INSTALLATORE}",
            "sha256": sha256_file(copia), "dimensione": copia.stat().st_size,
        }],
    }
    if args.authenticode:  # l'installatore è firmato con Authenticode: il programma lo controlla prima di lanciarlo
        manifesto["authenticode"] = True
    privata = carica_privata(args.privata)
    scrivi_firmato(uscita / args.canale, "manifesto", manifesto, privata)
    scrivi_firmato(uscita / "storico", f"{args.versione}-{args.canale}", manifesto, privata)
    print(f"Rilascio {args.versione} ({args.canale}) pronto in {uscita}: copialo in data/rilasci/ del server.")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sotto = ap.add_subparsers(dest="comando", required=True)
    g = sotto.add_parser("genera-chiavi")
    g.add_argument("--privata", required=True)
    g.add_argument("--scrivi-pubblica")
    g.set_defaults(f=cmd_genera)
    i = sotto.add_parser("integrita")
    i.add_argument("cartella")
    i.add_argument("--versione", required=True)
    i.add_argument("--privata")
    i.set_defaults(f=cmd_integrita)
    r = sotto.add_parser("rilascio")
    r.add_argument("--versione", required=True)
    r.add_argument("--canale", default="stabile")
    r.add_argument("--minima")
    r.add_argument("--installatore", required=True)
    r.add_argument("--integrita", required=True)
    r.add_argument("--uscita", required=True)
    r.add_argument("--nota", action="append")
    r.add_argument("--authenticode", action="store_true")
    r.add_argument("--privata")
    r.set_defaults(f=cmd_rilascio)
    args = ap.parse_args(argv)
    args.f(args)


if __name__ == "__main__":
    main()
