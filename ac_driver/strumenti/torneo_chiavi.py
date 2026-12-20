#!/usr/bin/env python3
"""
ac_driver/strumenti/torneo_chiavi.py
====================================
Chiave del server per i messaggi del torneo (D210): una coppia P-256 nuova. La parte privata va SOLO nel .env del server
(`AC_TORNEO_CHIAVE`, 64 esadecimali, si scrive in un file con permessi ristretti, mai a schermo); la parte pubblica si incolla in
`servizio/torneo.c` (`IyacTorneoChiave`). Senza chiave il servizio non apre nessun torneo.
Funzioni coperte: SPEC D.18 (#179, D210)

Uso:
  python torneo_chiavi.py --privata FILE      scrive la riga per il .env in FILE (che non deve esistere) e stampa la riga C
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric import ec


def riga_c(pubblica_xy: bytes) -> str:
    valori = ", ".join(f"0x{b:02x}" for b in pubblica_xy)
    return f"static const BYTE IyacTorneoChiave[64] = {{ {valori} }};"


def nuova() -> tuple[str, bytes]:
    """(64 esadecimali della parte privata, X || Y della pubblica)."""
    chiave = ec.generate_private_key(ec.SECP256R1())
    n = chiave.private_numbers()
    privata = n.private_value.to_bytes(32, "big").hex()
    pubblica = n.public_numbers.x.to_bytes(32, "big") + n.public_numbers.y.to_bytes(32, "big")
    return privata, pubblica


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[3])
    p.add_argument("--privata", required=True, type=Path)
    args = p.parse_args(argv)
    privata, pubblica = nuova()
    # O_EXCL: non si sovrascrive mai una chiave che c'è già; 0o600: solo l'owner la legge.
    fd = os.open(args.privata, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="ascii") as f:
        f.write(f"AC_TORNEO_CHIAVE={privata}\n")
    print(riga_c(pubblica))
    return 0


if __name__ == "__main__":
    sys.exit(main())
