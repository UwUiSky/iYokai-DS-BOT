#!/usr/bin/env python3
"""
ac_driver/strumenti/riserva_driver.py
=====================================
La riserva delle varianti attestate del driver (aggiunta D197): un lotto al mese (10, poi 20…). Sul PC di costruzione dell'owner.
  lotto     prepara N copie dei sorgenti del driver, ognuna con un sale diverso (`include/iyac_lotto.h`), e il file .ddf per
            fare il .cab da mandare all'attestazione di Microsoft (Partner Center: lo fa l'owner, non si automatizza qui).
  impronte  dopo l'attestazione: l'SHA-256 di ogni iyac.sys firmato, in JSON, da registrare sul server con
            `scripts/ac_costruttore.py riserva-registra`.
Funzioni coperte: SPEC D.18 (#179, D197)

Uso:
  python riserva_driver.py lotto --lotto 2026-12 --quanti 10 --uscita CARTELLA
  python riserva_driver.py impronte --cartella CARTELLA_CON_I_SYS_ATTESTATI
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import secrets
import shutil
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "strumenti"))
import avviso  # noqa: E402

LOTTO = re.compile(r"^\d{4}-\d{2}(-[a-z0-9]{1,8})?$")   # come core/ac_build_logic.lotto_valido
QUANTI_MAX = 50


def intestazione_lotto(lotto: str, numero: int, sale: bytes) -> str:
    return ("/* ac_driver/include/iyac_lotto.h - GENERATO da strumenti/riserva_driver.py: variante del driver di un lotto. */\n"
            "#pragma once\n"
            f'#define IYAC_LOTTO "{lotto}-{numero:02d}"\n'
            f"static const unsigned char IyacLottoSale[32] = {{ {', '.join(f'0x{b:02x}' for b in sale)} }};\n")


def ddf(lotto: str, varianti: list[str]) -> str:
    """Direttive di makecab: un .cab con una cartella per variante (iyac.sys + iyac.inf), come chiede l'attestazione."""
    righe = [".OPTION EXPLICIT", f".Set CabinetNameTemplate=iyac-{lotto}.cab", ".Set DiskDirectoryTemplate=cab",
             ".Set CompressionType=MSZIP", ".Set Cabinet=on", ".Set Compress=on"]
    for v in varianti:
        righe += [f".Set DestinationDir={v}", f"{v}\\iyac.sys", f"{v}\\iyac.inf"]
    return "\r\n".join(righe) + "\r\n"


def lotto(nome: str, quanti: int, uscita: Path) -> list[str]:
    if not LOTTO.fullmatch(nome) or not 0 < quanti <= QUANTI_MAX:
        raise ValueError("lotto o numero non validi")
    if uscita.exists() and any(uscita.iterdir()):
        raise ValueError("la cartella di uscita deve essere vuota")
    varianti = []
    for n in range(1, quanti + 1):
        v = f"v{n:02d}"
        dest = uscita / v
        for cartella in ("include", "driver"):
            shutil.copytree(RADICE / cartella, dest / cartella, ignore=shutil.ignore_patterns("__pycache__"))
        (dest / "include" / "iyac_avviso.h").write_text(avviso.intestazione(avviso.testo()), encoding="utf-8")
        (dest / "include" / "iyac_lotto.h").write_text(intestazione_lotto(nome, n, secrets.token_bytes(32)), encoding="utf-8")
        varianti.append(v)
    (uscita / f"iyac-{nome}.ddf").write_text(ddf(nome, varianti), encoding="ascii")
    return varianti


def impronte(cartella: Path) -> list[str]:
    return sorted({hashlib.sha256(f.read_bytes()).hexdigest() for f in cartella.rglob("iyac.sys")})


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Riserva delle varianti attestate del driver iYokai AC.")
    sub = p.add_subparsers(dest="comando", required=True)
    a = sub.add_parser("lotto")
    a.add_argument("--lotto", required=True)
    a.add_argument("--quanti", type=int, default=10)
    a.add_argument("--uscita", type=Path, required=True)
    b = sub.add_parser("impronte")
    b.add_argument("--cartella", type=Path, required=True)
    args = p.parse_args(argv)
    if args.comando == "lotto":
        print(json.dumps({"varianti": lotto(args.lotto, args.quanti, args.uscita)}))
    else:
        print(json.dumps({"impronte": impronte(args.cartella)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
