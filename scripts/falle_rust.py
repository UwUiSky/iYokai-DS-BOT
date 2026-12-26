"""
scripts/falle_rust.py
=====================
Le librerie Rust di iYokai AC e di iYokai Desktop (`Cargo.lock`): si chiede a OSV se hanno falle note, comprese quelle ritirate o
abbandonate segnalate da RustSec. È il pip-audit del Rust.
Uso: python scripts/falle_rust.py   (esce con 1 se c'è una falla non ancora valutata)
Funzioni coperte: D237 (#188, #189)
"""

from __future__ import annotations

import json
import sys
import tomllib
import urllib.request
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
ELENCHI = ("ac_driver/rust/Cargo.lock", "desktop/rust/Cargo.lock")
OSV = "https://api.osv.dev/v1/querybatch"

# Falle già valutate: identificativo → perché non ci tocca. Si toglie la riga quando esce la correzione.
VALUTATE: dict[str, str] = {}


def librerie(testi: list[str]) -> list[tuple[str, str]]:
    """Nome e versione di ogni libreria scaricata; i nostri pacchetti non hanno una fonte."""
    tutte = {(p["name"], p["version"]) for t in testi for p in tomllib.loads(t).get("package", []) if "source" in p}
    return sorted(tutte)


def chiedi(elenco: list[tuple[str, str]]) -> list[dict]:
    domande = [{"package": {"ecosystem": "crates.io", "name": n}, "version": v} for n, v in elenco]
    richiesta = urllib.request.Request(OSV, json.dumps({"queries": domande}).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(richiesta, timeout=60) as risposta:  # noqa: S310  # nosec B310 — indirizzo fisso
        return json.load(risposta)["results"]


def main(chiede=chiedi) -> int:
    elenco = librerie([(RADICE / e).read_text(encoding="utf-8") for e in ELENCHI])
    risposte = chiede(elenco)
    if not elenco or len(risposte) != len(elenco):
        print("OSV non ha risposto per tutte le librerie")
        return 1
    nuove = [(n, v, f["id"]) for (n, v), r in zip(elenco, risposte, strict=True) for f in r.get("vulns", []) if f["id"] not in VALUTATE]
    for nome, versione, falla in nuove:
        print(f"{nome} {versione}: {falla}  https://osv.dev/vulnerability/{falla}")
    print(f"{len(elenco)} librerie Rust, {len(nuove)} falle da valutare")
    return 1 if nuove else 0


if __name__ == "__main__":
    sys.exit(main())
