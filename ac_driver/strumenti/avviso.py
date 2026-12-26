"""
ac_driver/strumenti/avviso.py
=============================
L'avviso contro il reverse engineering (D197) dentro i file di iYokai AC: legge `docs/AVVISO_REVERSE.md` e scrive
`include/iyac_avviso.h` (e `rust/servizio/src/avviso.txt`), un testo UTF-8 in chiaro (tutte le lingue) che driver e servizio
tengono in una sezione propria `.iyavv`, e `AVVISO.txt` per il pacchetto. La costruzione lo chiama sempre; un test controlla che l'intestazione nel repository sia allineata.
Funzioni coperte: SPEC D.18 (#179, D197)

Uso:
    python avviso.py intestazione            (riscrive include/iyac_avviso.h e il testo del servizio in Rust)
    python avviso.py testo --uscita AVVISO.txt
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
SORGENTE = RADICE / "docs" / "AVVISO_REVERSE.md"
INTESTAZIONE = RADICE / "include" / "iyac_avviso.h"
TESTO_RUST = RADICE / "rust" / "servizio" / "src" / "avviso.txt"
LINGUE = ("it", "en", "es", "fr", "de", "ja", "ko", "ru", "uk", "zh")
_BLOCCO = re.compile(r"<!-- avviso:inizio -->\n(.*?)\n<!-- avviso:fine -->", re.S)


def testo(sorgente: Path = SORGENTE) -> str:
    """Il testo dell'avviso, tutte le lingue nell'ordine di LINGUE. Errore se ne manca una."""
    m = _BLOCCO.search(sorgente.read_text(encoding="utf-8"))
    if m is None:
        raise ValueError("blocco dell'avviso assente")
    corpo = m.group(1).strip() + "\n"
    trovate = re.findall(r"^\[([a-z]{2})\]$", corpo, re.M)
    if tuple(trovate) != LINGUE:
        raise ValueError(f"lingue dell'avviso: {trovate}")
    return corpo


def intestazione(corpo: str) -> str:
    """Il file C: righe di stringa con i byte non ASCII in \\x, così il sorgente resta ASCII e il binario ha l'UTF-8 in chiaro."""
    righe = []
    for riga in corpo.encode("utf-8")[:-1].split(b"\n"):   # corpo finisce con un a capo: niente riga vuota in più
        pezzi = []
        for b in riga + b"\n":
            c = chr(b)
            if b in (0x22, 0x5C) or b >= 0x7F or b < 0x20:
                pezzi.append(f"\\x{b:02x}\"\"")   # la stringa si spezza: un \x non mangia la cifra dopo
            else:
                pezzi.append(c)
        righe.append('    "' + "".join(pezzi) + '"')
    return (
        "/*\n * ac_driver/include/iyac_avviso.h\n * ===============================\n"
        " * GENERATO da strumenti/avviso.py da docs/AVVISO_REVERSE.md: non modificare a mano.\n"
        " * Avviso in chiaro contro il reverse engineering (D197), in tutte le lingue del bot. Il driver e il servizio lo includono\n"
        " * una volta sola (IYAC_AVVISO_DEFINISCI) e lo tengono nella sezione `.iyavv`, letta all'avvio cosi' il linker non la toglie.\n"
        " * Funzioni coperte: SPEC D.18 (#179, D197)\n */\n"
        "#ifndef IYAC_AVVISO_H\n#define IYAC_AVVISO_H\n\n"
        "#ifdef IYAC_AVVISO_DEFINISCI\n"
        "#ifdef _MSC_VER\n#pragma section(\".iyavv\", read)\n__declspec(allocate(\".iyavv\"))\n#endif\n"
        "const char IyacAvviso[] =\n" + "\n".join(righe) + ";\n"
        "#else\nextern const char IyacAvviso[];\n#endif\n\n#endif\n"
    )


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Avviso contro il reverse engineering di iYokai AC")
    sotto = p.add_subparsers(dest="cosa", required=True)
    sotto.add_parser("intestazione")
    t = sotto.add_parser("testo")
    t.add_argument("--uscita", required=True)
    a = p.parse_args(argv)
    corpo = testo()
    if a.cosa == "intestazione":
        INTESTAZIONE.write_text(intestazione(corpo), encoding="ascii", newline="\n")
        TESTO_RUST.write_text(corpo, encoding="utf-8", newline="\n")
    else:
        Path(a.uscita).write_text(corpo, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
