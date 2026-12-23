"""
scripts/copia_db.py
===================
Copie del database a mano, e soprattutto il ritorno dopo un disastro. Legge il `.env` (DATABASE_URL e
COPIE_DB_CHIAVE). Guida: deploy/postgres/README.md, «Riportare su il bot».
Funzioni coperte: SPEC D.22 (D234)
Uso:
  python scripts/copia_db.py crea                       copia cifrata di adesso, in data/copie_db
  python scripts/copia_db.py controlla FILE             rilegge tutta la copia, senza toccare database
  python scripts/copia_db.py ripristina FILE            riempie il database del .env, che deve essere vuoto
"""

from __future__ import annotations

import datetime as dt
import os
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))

from dotenv import load_dotenv  # noqa: E402

import core  # noqa: E402,F401 - prepara i nomi brevi core.<modulo>
from core import copie_db_logic as logica  # noqa: E402

CARTELLA = RADICE / "data" / "copie_db"


def _env(nome: str) -> str:
    valore = os.environ.get(nome, "").strip()
    if not valore:
        raise logica.CopiaRotta(f"{nome} manca nel .env")
    return valore


def _ripristina(file: Path) -> None:
    dsn = _env("DATABASE_URL")
    nome = logica.nome_database(dsn)
    print(f"Controllo {file.name}...")
    logica.controlla(file, _env("COPIE_DB_CHIAVE"))
    if input(f"Il bot deve essere spento. Per riempire il database scrivi il suo nome ({nome}): ").strip() != nome:
        raise logica.CopiaRotta("nome diverso: non ho toccato niente")
    logica.ripristina(file, _env("COPIE_DB_CHIAVE"), dsn)
    print("Fatto. Ora puoi accendere il bot.")


def main(argomenti: list[str]) -> int:
    load_dotenv(RADICE / ".env")
    CARTELLA.mkdir(parents=True, exist_ok=True)
    try:
        match argomenti:
            case ["crea"]:
                file = CARTELLA / logica.nome_del(dt.datetime.now(dt.timezone.utc).date())
                logica.esporta(_env("DATABASE_URL"), _env("COPIE_DB_CHIAVE"), file)
                print(f"Copia pronta e riletta: {file}")
            case ["controlla", file]:
                logica.controlla(Path(file), _env("COPIE_DB_CHIAVE"))
                print("La copia è intera e si può ripristinare.")
            case ["ripristina", file]:
                _ripristina(Path(file))
            case _:
                print(__doc__)
                return 64
    except (logica.CopiaRotta, OSError, ValueError) as exc:
        print(f"Errore: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
