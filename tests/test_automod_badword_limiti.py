"""
tests/test_automod_badword_limiti.py
====================================
Limite di lunghezza delle parole vietate (LIM-29): Discord accetta al
massimo 60 caratteri per parola in una regola AutoMod. Il limite sta
nell'opzione del comando, così Discord rifiuta la parola prima che
venga salvata.
"""

import discord
import pytest
from discord.ext import commands
from tests.support.area import area

modulo_automod = area("cogs.automod.automod")


async def _opzione_word(nome_comando: str) -> dict:
    # Un bot vero, non collegato: serve il suo albero per avere il
    # comando nella forma che viene mandata a Discord.
    bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
    await bot.add_cog(modulo_automod.AutomodCog(bot))
    comando = bot.tree.get_command("admin-automod").get_command("parole").get_command(nome_comando)
    dati = comando.to_dict(bot.tree)
    await bot.remove_cog("AutomodCog")
    return next(o for o in dati["options"] if o["name"] == "word")


@pytest.mark.parametrize("nome_comando", ["add", "remove"])
async def test_word_accetta_da_1_a_60_caratteri(nome_comando):
    opzione = await _opzione_word(nome_comando)

    assert opzione["min_length"] == 1
    assert opzione["max_length"] == 60
