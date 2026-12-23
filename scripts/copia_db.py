"""
scripts/copia_db.py
===================
Copie del database a mano, e soprattutto il ritorno dopo un disastro. Legge il `.env` (DATABASE_URL, COPIE_DB_CHIAVE, e per
`scarica` anche YOKAI_BOT_TOKEN e COPIE_DB_CANALE_ID). Guida: deploy/postgres/README.md, «Riportare su il bot».
Funzioni coperte: SPEC D.22 (D234)
Uso:
  python scripts/copia_db.py crea                       copia cifrata di adesso, in data/copie_db
  python scripts/copia_db.py controlla FILE             rilegge tutta la copia, senza toccare database
  python scripts/copia_db.py scarica [AAAA-MM-GG]       prende dal canale Discord l'ultima copia (o quella del giorno)
  python scripts/copia_db.py ripristina FILE            riempie il database del .env, che deve essere vuoto
"""

from __future__ import annotations

import asyncio
import datetime as dt
import os
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))

import discord  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

import core  # noqa: E402,F401 - prepara i nomi brevi core.<modulo>
from core import copie_db_logic as logica  # noqa: E402

CARTELLA = RADICE / "data" / "copie_db"


def _env(nome: str) -> str:
    valore = os.environ.get(nome, "").strip()
    if not valore:
        raise logica.CopiaRotta(f"{nome} manca nel .env")
    return valore


async def _scarica(giorno: str | None) -> Path:
    """I pezzi mandati dal bot, letti senza accendere il bot (solo richieste, nessun collegamento al gateway)."""
    async with discord.Client(intents=discord.Intents.none()) as client:
        await client.login(_env("YOKAI_BOT_TOKEN"))
        canale = await client.fetch_channel(int(_env("COPIE_DB_CANALE_ID")))
        scelta = logica.nome_del(dt.date.fromisoformat(giorno)) if giorno else None
        async for m in canale.history(limit=None):  # dal più recente
            pezzo = logica.NOME_PEZZO.match(m.attachments[0].filename) if m.author.id == client.user.id and m.attachments else None
            if not pezzo or (scelta and pezzo.group(1) != scelta):
                if scelta and pezzo and pezzo.group(1) < scelta:
                    break
                continue
            scelta = pezzo.group(1)
            print("  ", pezzo.group(0))
            await m.attachments[0].save(CARTELLA / pezzo.group(0))
    if not scelta:
        raise logica.CopiaRotta("nel canale non c'è nessuna copia")
    intero = logica.unisci(CARTELLA, scelta)
    for f in CARTELLA.glob(scelta + ".p*"):
        f.unlink()
    return intero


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
                file = CARTELLA / logica.nome_del(discord.utils.utcnow().date())
                logica.esporta(_env("DATABASE_URL"), _env("COPIE_DB_CHIAVE"), file)
                print(f"Copia pronta e riletta: {file}")
            case ["controlla", file]:
                logica.controlla(Path(file), _env("COPIE_DB_CHIAVE"))
                print("La copia è intera e si può ripristinare.")
            case ["scarica", *giorno] if len(giorno) < 2:
                print(f"Pronta: {asyncio.run(_scarica(giorno[0] if giorno else None))}")
            case ["ripristina", file]:
                _ripristina(Path(file))
            case _:
                print(__doc__)
                return 64
    except (logica.CopiaRotta, discord.DiscordException, OSError, ValueError) as exc:
        print(f"Errore: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
