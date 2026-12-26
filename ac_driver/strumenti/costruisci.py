#!/usr/bin/env python3
"""
ac_driver/strumenti/costruisci.py
=================================
La costruzione del servizio per un torneo e un giocatore (D197), sul PC di costruzione dell'owner, mai sul server.
  prepara   copia i sorgenti del servizio (in C e, D237, in Rust), li rimescola (nomi, ordine dei file nel progetto, sale) e scrive
            `servizio/iyac_build.h` e `rust/servizio/src/segreto.rs` con il torneo e un segreto nuovo (chiave ECDSA P-256) mascherato; rigenera l'avviso.
  pacchetto dopo MSBuild: zip con il driver scelto dalla riserva, il servizio, i dati, AVVISO.txt; manifesto firmato dall'owner
            (Ed25519, stesso schema di core/base/rilasci.py) da registrare con scripts/ac_costruttore.py.
Il driver non si ricostruisce: è una variante attestata della riserva (strumenti/riserva_driver.py).
Il segreto vive solo nella cartella di lavoro (da cancellare dopo): al server vanno la chiave pubblica e l'impronta.
Funzioni coperte: SPEC D.18 (#179, D197)

Uso:
  python costruisci.py prepara --torneo T --utente U --uscita CARTELLA [--seme N]
  python costruisci.py pacchetto --lavoro CARTELLA --driver iyac.sys --servizio iyac_servizio.exe --percorso ac/T-U --uscita OUT
         (chiave privata dell'owner da --privata FILE o IYOKAI_CHIAVE_PRIVATA, come scripts/firma_rilascio.py)
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import random
import re
import secrets
import shutil
import string
import sys
import zipfile
from datetime import date
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "strumenti"))
import avviso  # noqa: E402

_STATIC = re.compile(r"^static\s+(?:inline\s+)?(?:const\s+)?[A-Za-z_][\w ]*?[\s\*]+(Iyac\w+)\s*\(", re.M)
_COMPILA = re.compile(r'    <ClCompile Include="[^"]+\.c" />\n')
_MODULI = re.compile(r"^((?:pub )?)mod (?!win;)(\w+);\n", re.M)
NOME_ZIP = "iyac-ac.zip"


def _hex_c(dati: bytes) -> str:
    return ", ".join(f"0x{b:02x}" for b in dati)


def intestazione_build(torneo: int, segreto: ec.EllipticCurvePrivateKey, maschera: bytes, sale: bytes) -> str:
    """`iyac_build.h`: X||Y||d mascherato (XOR) con una maschera casuale, come lo smaschera IyacBuildFirma."""
    n = segreto.private_numbers()
    grezzo = n.public_numbers.x.to_bytes(32, "big") + n.public_numbers.y.to_bytes(32, "big") + n.private_value.to_bytes(32, "big")
    mascherato = bytes(a ^ b for a, b in zip(grezzo, maschera))
    return ("/* ac_driver/servizio/iyac_build.h - GENERATO da strumenti/costruisci.py per una build: non va nel repository. */\n"
            "#pragma once\n\n"
            f"#define IYAC_BUILD_TORNEO {torneo}ull\n\n"
            f"static const unsigned char IyacBuildSegreto[96] = {{ {_hex_c(mascherato)} }};\n"
            f"static const unsigned char IyacBuildMaschera[96] = {{ {_hex_c(maschera)} }};\n"
            f"static const unsigned char IyacBuildSale[32] = {{ {_hex_c(sale)} }};\n")


def segreto_rust(torneo: int, segreto: ec.EllipticCurvePrivateKey, maschera: bytes, sale: bytes) -> str:
    """Il `segreto.rs` del servizio in Rust: gli stessi dati di `intestazione_build`."""
    n = segreto.private_numbers()
    grezzo = n.public_numbers.x.to_bytes(32, "big") + n.public_numbers.y.to_bytes(32, "big") + n.private_value.to_bytes(32, "big")
    mascherato = bytes(a ^ b for a, b in zip(grezzo, maschera))
    return ("//! ac_driver/rust/servizio/src/segreto.rs - GENERATO da strumenti/costruisci.py per una build: non va nel repository.\n"
            f"pub const TORNEO: u64 = {torneo};\n"
            f"pub static SEGRETO: [u8; 96] = [{_hex_c(mascherato)}];\n"
            f"pub static MASCHERA: [u8; 96] = [{_hex_c(maschera)}];\n"
            f"#[used]\npub static SALE: [u8; 32] = [{_hex_c(sale)}];\n")


def rimescola(testi: dict[str, str], caso: random.Random) -> dict[str, str]:
    """Nomi nuovi alle funzioni `static Iyac…(` di ogni file (valgono solo lì dentro); il resto del codice non cambia."""
    nuovi = {}
    for nome, testo in testi.items():
        for funzione in sorted(set(_STATIC.findall(testo))):
            testo = re.sub(rf"\b{funzione}\b", f"{funzione}_{caso.getrandbits(32):08x}", testo)
        nuovi[nome] = testo
    return nuovi


def rimescola_progetto(progetto: str, caso: random.Random) -> str:
    """Ordine dei .c nel progetto (e quindi degli oggetti nel link) a caso."""
    righe = _COMPILA.findall(progetto)
    if not righe:
        return progetto
    mescolate = righe[:]
    caso.shuffle(mescolate)
    inizio = progetto.index(righe[0])
    fine = progetto.index(righe[-1]) + len(righe[-1])
    return progetto[:inizio] + "".join(mescolate) + progetto[fine:]


def rimescola_rust(testo: str, caso: random.Random) -> str:
    """
    Nomi a caso ai moduli dichiarati in `main.rs` o `win/mod.rs`. Il compilatore mette le funzioni nell'eseguibile in ordine di nome:
    così cambiano posto a ogni build. Il nome vero resta come alias, il resto del codice non cambia.
    """
    def nuovo(m: re.Match) -> str:
        nome = "".join(caso.choices(string.ascii_lowercase, k=caso.randrange(3, 20))) + "_"   # «_»: mai una parola di Rust
        return f'#[path = "{m[2]}.rs"]\n{m[1]}mod {nome};\n#[allow(unused_imports)]\n{m[1]}use {nome} as {m[2]};\n'
    return _MODULI.sub(nuovo, testo)


def impronta_segreto(segreto: ec.EllipticCurvePrivateKey, torneo: int, utente: int) -> str:
    """Quella che tiene il server (`manifesto.segreto`): il segreto non esce mai."""
    d = segreto.private_numbers().private_value.to_bytes(32, "big")
    return hashlib.sha256(d + str(torneo).encode() + str(utente).encode()).hexdigest()


def chiave_pubblica(segreto: ec.EllipticCurvePrivateKey) -> str:
    n = segreto.public_key().public_numbers()
    return (n.x.to_bytes(32, "big") + n.y.to_bytes(32, "big")).hex()


def prepara(torneo: int, utente: int, uscita: Path, seme: int | None = None) -> dict:
    if not 0 < torneo < 2**63 or not 0 < utente < 2**63:
        raise ValueError("torneo o utente non validi")
    if uscita.exists() and any(uscita.iterdir()):
        raise ValueError("la cartella di uscita deve essere vuota")
    caso = random.Random(seme if seme is not None else secrets.randbits(64))
    for cartella in ("include", "servizio"):
        shutil.copytree(RADICE / cartella, uscita / cartella, ignore=shutil.ignore_patterns("aiutante", "__pycache__"))
    servizio = uscita / "servizio"
    testi = {f.name: f.read_text(encoding="utf-8") for f in servizio.glob("*.c")}
    for nome, testo in rimescola(testi, caso).items():
        (servizio / nome).write_text(testo, encoding="utf-8")
    progetto = servizio / "iyac_servizio.vcxproj"
    progetto.write_text(rimescola_progetto(progetto.read_text(encoding="utf-8"), caso), encoding="utf-8")
    (uscita / "include" / "iyac_avviso.h").write_text(avviso.intestazione(avviso.testo()), encoding="utf-8")
    segreto = ec.generate_private_key(ec.SECP256R1())
    maschera, sale = secrets.token_bytes(96), secrets.token_bytes(32)
    (servizio / "iyac_build.h").write_text(intestazione_build(torneo, segreto, maschera, sale), encoding="utf-8")
    shutil.copytree(RADICE / "rust", uscita / "rust", ignore=shutil.ignore_patterns("target"))
    rust = uscita / "rust" / "servizio" / "src"
    (rust / "segreto.rs").write_text(segreto_rust(torneo, segreto, maschera, sale), encoding="utf-8")
    for f in (rust / "main.rs", rust / "win" / "mod.rs"):
        f.write_text(rimescola_rust(f.read_text(encoding="utf-8"), caso), encoding="utf-8")
    dati = {"torneo": torneo, "utente": str(utente), "chiave_build": chiave_pubblica(segreto),
            "segreto": impronta_segreto(segreto, torneo, utente)}
    (uscita / "build.json").write_text(json.dumps(dati, indent=2), encoding="utf-8")
    return dati


def _sha_file(percorso: Path) -> str:
    return hashlib.sha256(percorso.read_bytes()).hexdigest()


def _chiave_owner(privata: Path | None) -> Ed25519PrivateKey:
    testo = privata.read_text(encoding="ascii").strip() if privata else os.environ.get("IYOKAI_CHIAVE_PRIVATA", "")
    if not testo:
        raise ValueError("chiave privata dell'owner assente (--privata o IYOKAI_CHIAVE_PRIVATA)")
    return Ed25519PrivateKey.from_private_bytes(base64.b64decode(testo, validate=True))


def pacchetto(lavoro: Path, driver: Path, servizio: Path, percorso: str, uscita: Path, privata: Path | None = None) -> dict:
    sys.path.insert(0, str(RADICE.parent))
    from core import ac_build_logic as logica  # noqa: E402  (stesso schema del server)
    from core import rilasci  # noqa: E402

    build = json.loads((lavoro / "build.json").read_text(encoding="utf-8"))
    uscita.mkdir(parents=True, exist_ok=True)
    installati = {"iyac.sys": _sha_file(driver), "iyac_servizio.exe": _sha_file(servizio)}
    zip_path = uscita / NOME_ZIP
    contenuto: dict[str, str] = {}   # SHA-256 di OGNI file dello zip, nel manifesto firmato: il Desktop elevato li ricontrolla dopo l'estrazione
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for nome, dati in (("iyac.sys", driver.read_bytes()), ("iyac_servizio.exe", servizio.read_bytes()),
                           ("dati/overlay_noti.txt", (RADICE / "servizio" / "dati" / "overlay_noti.txt").read_bytes()),
                           ("AVVISO.txt", avviso.testo().encode("utf-8")),
                           ("installa.ps1", (RADICE / "strumenti" / "installa.ps1").read_bytes())):   # installa.ps1: lo lancia il Desktop elevato
            z.writestr(nome, dati)
            contenuto[nome] = hashlib.sha256(dati).hexdigest()
    percorso = percorso.rstrip("/") + "/" + NOME_ZIP
    m = {"tipo": logica.TIPO_MANIFESTO, "schema": logica.SCHEMA, "torneo": build["torneo"], "utente": build["utente"],
         "data": date.today().isoformat(), "driver": installati["iyac.sys"], "servizio": installati["iyac_servizio.exe"],
         "variante": logica.variante(installati["iyac.sys"], installati["iyac_servizio.exe"]),
         "build": rilasci.build_dei_file_installati(installati), "segreto": build["segreto"], "chiave_build": build["chiave_build"],
         "installati": installati, "contenuto": contenuto,
         "file": [{"nome": NOME_ZIP, "percorso": percorso, "sha256": _sha_file(zip_path), "dimensione": zip_path.stat().st_size}]}
    if not logica.manifesto_valido(m):
        raise ValueError("manifesto non valido")
    firma = base64.b64encode(_chiave_owner(privata).sign(rilasci.canonico(m))).decode()
    (uscita / "manifesto.json").write_text(json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")
    (uscita / "manifesto.sig").write_text(firma + "\n", encoding="ascii")
    return m


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Costruzione del servizio iYokai AC per un torneo e un giocatore (D197).")
    sub = p.add_subparsers(dest="comando", required=True)
    a = sub.add_parser("prepara")
    a.add_argument("--torneo", type=int, required=True)
    a.add_argument("--utente", type=int, required=True)
    a.add_argument("--uscita", type=Path, required=True)
    a.add_argument("--seme", type=int)
    b = sub.add_parser("pacchetto")
    b.add_argument("--lavoro", type=Path, required=True)
    b.add_argument("--driver", type=Path, required=True)
    b.add_argument("--servizio", type=Path, required=True)
    b.add_argument("--percorso", required=True)
    b.add_argument("--uscita", type=Path, required=True)
    b.add_argument("--privata", type=Path)
    args = p.parse_args(argv)
    if args.comando == "prepara":
        dati = prepara(args.torneo, args.utente, args.uscita, args.seme)
        print(json.dumps({"chiave_build": dati["chiave_build"]}))
    else:
        m = pacchetto(args.lavoro, args.driver, args.servizio, args.percorso, args.uscita, args.privata)
        print(json.dumps({"variante": m["variante"], "file": m["file"][0]["percorso"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
