"""
scripts/albero_comandi.py
=========================
Carica l'albero VERO dei comandi (tutti i cog, `/owner` e `/owner-radio` compresi, più gli alberi delle
app separate NSFW e App) per gli script che lavorano sui nomi dei comandi.
Funzioni coperte: SPEC §21
Dipende da: DATABASE_URL e le variabili di tests/conftest.py (token finti); vedi scripts/generate_command_list.py.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for _nome in ("YOKAI_BOT_TOKEN", "YOKAI_CREATOR_TOKEN", "NSFW_TOKEN"):
    os.environ.setdefault(_nome, "test")
for _i in range(1, 6):
    os.environ.setdefault(f"MUSIC_TOKEN_{_i}", "test")
os.environ.setdefault("OWNER_ID", "123")
os.environ.setdefault("MAIN_GUILD_ID", "456")
os.environ.setdefault("ENVIRONMENT", "development")


async def carica_radici() -> tuple[list, list]:
    """(radici dei comandi, bot da chiudere con `chiudi`). Il database globale è connesso qui."""
    from core.command_groups import GRUPPI, GRUPPI_SOLO_OWNER
    from core.database import db
    from tests.support.full_tree import build_full_bot, build_separate_trees

    await db.connect()
    await db.run_migrations()
    bot, falliti = await build_full_bot()
    if falliti:
        raise RuntimeError(f"Cog non caricati: {falliti}")
    radici = list(bot.tree.get_commands())
    for nome in GRUPPI_SOLO_OWNER:
        if GRUPPI[nome].commands:
            radici.append(GRUPPI[nome])
    altri = await build_separate_trees()
    for altro in altri:
        radici.extend(altro.tree.get_commands())
    return radici, [bot, *altri]


async def chiudi(bots: list) -> None:
    from core.database import db
    from tests.support.full_tree import close_full_bot

    await close_full_bot(bots[0])
    for altro in bots[1:]:
        await altro.close()
    await db.close()
