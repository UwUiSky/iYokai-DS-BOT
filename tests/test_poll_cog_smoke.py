"""
tests/test_poll_cog_smoke.py
================================
Smoke test del cog Poll e dei limiti dichiarati sulle sue opzioni.
"""

from unittest.mock import create_autospec

import discord
from discord.ext import commands

from core.database import Database
from core.premium import registry
from tests.support.percorsi import comando_nel_gruppo, percorsi_del_gruppo
from tests.support.discord_fakes import fake_interaction
from cogs.utility.poll import MODULE_POLL, setup as poll_setup
from tests.support.testi_liberi import testi_liberi  # noqa: F401  (autouse)


async def test_poll_cog_si_carica_correttamente():
    bot = commands.Bot(command_prefix="!", intents=discord.Intents.default())
    await poll_setup(bot)

    assert bot.get_cog("PollCog") is not None

    module = registry.get(MODULE_POLL)
    assert module is not None
    assert module.premium_capable is False

    assert "crea" in percorsi_del_gruppo("sondaggi")


async def test_poll_dichiara_i_limiti_di_discord_su_domanda_e_risposte():
    """
    LIM-2: Discord accetta al massimo 300 caratteri per la domanda e 55
    per ogni risposta. Il limite va dichiarato sull'opzione del comando,
    così è Discord stesso a rifiutare un testo troppo lungo (una
    risposta di 56 caratteri non arriva nemmeno al bot).
    """
    bot = commands.Bot(command_prefix="!", intents=discord.Intents.default())
    await poll_setup(bot)

    opzioni = {o["name"]: o for o in comando_nel_gruppo("sondaggi", "crea").to_dict(bot.tree)["options"]}

    assert opzioni["question"]["max_length"] == 300
    risposte = [nome for nome in opzioni if nome.startswith("option")]
    assert len(risposte) == 10
    for nome in risposte:
        assert opzioni[nome]["max_length"] == 55, nome
        assert opzioni[nome]["min_length"] == 1, nome
    # Senza opzioni il sondaggio è un sì/no (UTL-087): nessuna è obbligatoria.
    assert opzioni["option1"].get("required", False) is False
    assert opzioni["option2"].get("required", False) is False
    assert opzioni["option3"].get("required", False) is False


# UTL-086: sondaggio fino a 10 opzioni
async def test_poll_con_dieci_opzioni_crea_dieci_risposte(monkeypatch):
    """Le dieci opzioni del comando arrivano tutte nel sondaggio."""
    import cogs.utility.poll as modulo

    db_finto = create_autospec(Database, instance=True)
    db_finto.is_module_active_for_guild.return_value = True
    monkeypatch.setattr(modulo, "db", db_finto)

    cog = modulo.PollCog(bot=None)
    interazione = fake_interaction()
    testi = [f"Risposta {numero}" for numero in range(1, 11)]

    await cog.poll.callback(cog, interazione, "x" * 300, *testi)

    sondaggio = interazione.response.send_message.call_args.kwargs["poll"]
    assert [risposta.text for risposta in sondaggio.answers] == testi
    assert sondaggio.question == "x" * 300


# ------------------------------------------------- catalogo #128 (UTL-087, UTL-095)
async def test_sondaggio_senza_opzioni_e_un_si_no_con_thread(monkeypatch):
    from unittest.mock import AsyncMock, MagicMock

    import cogs.utility.poll as modulo_poll

    monkeypatch.setattr(modulo_poll.db, "is_module_active_for_guild", AsyncMock(return_value=True))
    cog = modulo_poll.PollCog(MagicMock())
    it = fake_interaction()
    messaggio = MagicMock(create_thread=AsyncMock())
    it.original_response = AsyncMock(return_value=messaggio)
    await cog.poll.callback(cog, it, "Pizza stasera?", discussione=True)
    sondaggio = it.response.send_message.await_args.kwargs["poll"]
    assert [a.text for a in sondaggio.answers] == ["Sì", "No"]
    assert messaggio.create_thread.await_args.kwargs["name"] == "Pizza stasera?"


async def test_sondaggio_con_una_sola_opzione_rifiutato(monkeypatch):
    from unittest.mock import AsyncMock, MagicMock

    import cogs.utility.poll as modulo_poll

    monkeypatch.setattr(modulo_poll.db, "is_module_active_for_guild", AsyncMock(return_value=True))
    cog = modulo_poll.PollCog(MagicMock())
    it = fake_interaction()
    await cog.poll.callback(cog, it, "Domanda", "solo una")
    assert "almeno due" in it.response.send_message.await_args.args[0]


async def test_sondaggio_thread_solo_se_l_autore_puo_creare_thread(monkeypatch):
    """Il bot non apre il thread per chi nel canale non potrebbe aprirlo da solo."""
    from unittest.mock import AsyncMock, MagicMock

    import cogs.utility.poll as modulo_poll

    monkeypatch.setattr(modulo_poll.db, "is_module_active_for_guild", AsyncMock(return_value=True))
    cog = modulo_poll.PollCog(MagicMock())
    it = fake_interaction()
    it.channel.permissions_for.return_value = discord.Permissions(send_messages=True)
    messaggio = MagicMock(create_thread=AsyncMock())
    it.original_response = AsyncMock(return_value=messaggio)
    await cog.poll.callback(cog, it, "Pizza stasera?", discussione=True)
    assert it.response.send_message.await_args.kwargs["poll"] is not None
    messaggio.create_thread.assert_not_awaited()
    assert "thread pubblici" in it.followup.send.await_args.args[0]
