"""
scripts/tpm_radici.py
=====================
Prepara `data/tpm_radici/<costruttore>.crt` (radici e intermedi dei certificati EK, in PEM) dalla cartella estratta di
TrustedTpm.cab di Microsoft (https://go.microsoft.com/fwlink/?linkid=2097925, estrarre con `cabextract`).
Gli intermedi della cartella Microsoft (migliaia, per i TPM virtuali di Azure) si saltano, salvo `--con-microsoft`.
Uso: python scripts/tpm_radici.py <cartella estratta> [--con-microsoft]
Funzioni coperte: SPEC D.19 (#179, D205)
"""

from __future__ import annotations

import argparse
import base64
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.ac_tpm_certificati import CARTELLA_RADICI, ErroreCertificato, certificati_da_testo, leggi_certificato  # noqa: E402


def _pem(der: bytes) -> str:
    testo = base64.b64encode(der).decode("ascii")
    return "-----BEGIN CERTIFICATE-----\n" + "\n".join(testo[i:i + 64] for i in range(0, len(testo), 64)) + \
        "\n-----END CERTIFICATE-----\n"


def prepara(origine: Path, destinazione: Path, con_microsoft: bool) -> dict[str, int]:
    conti: dict[str, int] = {}
    destinazione.mkdir(parents=True, exist_ok=True)
    for cartella in sorted(p for p in origine.iterdir() if p.is_dir()):
        visti, blocchi = set(), []
        for sotto in ("RootCA", "IntermediateCA"):
            if cartella.name == "Microsoft" and sotto == "IntermediateCA" and not con_microsoft:
                continue
            for file in sorted((cartella / sotto).glob("*")):
                if not file.is_file():
                    continue
                for der in certificati_da_testo(file.read_bytes()):
                    try:
                        leggi_certificato(der)
                    except ErroreCertificato:
                        continue
                    if der not in visti:
                        visti.add(der)
                        blocchi.append(_pem(der))
        if blocchi:
            (destinazione / f"{cartella.name}.crt").write_text("".join(blocchi), encoding="ascii")
            conti[cartella.name] = len(blocchi)
    return conti


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[3])
    parser.add_argument("origine", type=Path)
    parser.add_argument("--con-microsoft", action="store_true")
    argomenti = parser.parse_args()
    for nome, quanti in prepara(argomenti.origine, CARTELLA_RADICI, argomenti.con_microsoft).items():
        print(f"{nome}: {quanti}")


if __name__ == "__main__":
    main()
