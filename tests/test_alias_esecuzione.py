"""
tests/test_alias_esecuzione.py
==============================
Un alias esegue il comando vero con gli STESSI controlli dello slash (#167, D146): permesso predefinito,
regole delle Integrazioni, lista nera, politica del server (comando spento, ruolo richiesto), livello, controlli
del comando, cooldown. Albero vero di discord.py, database vero, oggetti finti fedeli per il resto.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest
from discord import app_commands
from discord.ext import commands

from core import alias_esecuzione, alias_servizio, command_policy as pol
from core.alias_esecuzione import esegui_alias
from core.blacklist_tree import BlacklistAwareCommandTree
from core.command_access import Livello, richiedi
from core.database import db
from core.premium import handle_app_command_error
from core.repositories.blacklist_repo import blacklist_repo
from tests.support.discord_fakes import fake_guild, fake_member, fake_message, fake_text_channel

GUILD_ID = 7001
UTENTE_ID = 5
BERSAGLIO_ID = 123456789012345678


@pytest.fixture
async def ambiente(clean_db, monkeypatch):
    monkeypatch.setattr(db, "_pool", clean_db, raising=False)
    alias_servizio.svuota_cache()
    alias_esecuzione.svuota_cache()
    blacklist_repo._user_cache.clear()  # la lista nera ha una copia in memoria: non deve passare da un test all'altro
    blacklist_repo._guild_cache.clear()
    chiamate: list[tuple] = []
    bot = commands.Bot(command_prefix="!", intents=discord.Intents.default(), tree_cls=BlacklistAwareCommandTree)
    bot._connection.application_id = 4242
    bot.tree.error(handle_app_command_error)
    bot.http = SimpleNamespace(get_guild_application_command_permissions=AsyncMock(return_value=[]))
    bot.tree.fetch_commands = AsyncMock(return_value=[SimpleNamespace(name="prova", id=77)])

    gruppo = app_commands.Group(name="prova", description="gruppo", guild_only=True, default_permissions=discord.Permissions(ban_members=True))

    @gruppo.command(name="ban", description="x")
    async def ban(interaction: discord.Interaction, member: discord.Member, reason: app_commands.Range[str, 0, 50] = "", giorni: app_commands.Range[int, 0, 7] = 0, dm: bool = True):
        chiamate.append(("ban", member, reason, giorni, dm))
        await interaction.response.send_message("fatto")

    @gruppo.command(name="finestra", description="x")
    async def finestra(interaction: discord.Interaction):
        chiamate.append(("finestra",))
        await interaction.response.send_modal(discord.ui.Modal(title="t"))

    @gruppo.command(name="privato", description="x")
    async def privato(interaction: discord.Interaction):
        await interaction.response.send_message("segreto", ephemeral=True)

    @gruppo.command(name="admin", description="x")
    @richiedi(Livello.ADMIN)
    async def admin(interaction: discord.Interaction):
        chiamate.append(("admin",))

    @gruppo.command(name="negato", description="x")
    @app_commands.check(lambda i: False)
    async def negato(interaction: discord.Interaction):
        chiamate.append(("negato",))

    @gruppo.command(name="attesa", description="x")
    @app_commands.checks.cooldown(1, 60)
    async def attesa(interaction: discord.Interaction):
        chiamate.append(("attesa",))
        await interaction.response.send_message("ok")

    @gruppo.command(name="allegato", description="x")
    async def allegato(interaction: discord.Interaction, file: discord.Attachment):
        chiamate.append(("allegato",))

    bot.tree.add_command(gruppo)
    return SimpleNamespace(bot=bot, chiamate=chiamate)


def _messaggio(bot, *, permessi=None, ruoli=None):
    guild = fake_guild(GUILD_ID, owner_id=1)
    guild.filesize_limit = 10_000_000
    guild.preferred_locale = discord.Locale.italian
    guild.fetch_member = AsyncMock(side_effect=discord.NotFound(MagicMock(status=404, reason="x"), "x"))
    bersaglio = fake_member(BERSAGLIO_ID, "bersaglio")
    guild.get_member = MagicMock(side_effect=lambda i: bersaglio if i == BERSAGLIO_ID else None)
    autore = fake_member(UTENTE_ID, "mario", roles=ruoli or [], guild_permissions=permessi or discord.Permissions.none())
    autore.send = AsyncMock()
    canale = fake_text_channel(10)
    canale.permissions_for = MagicMock(return_value=permessi or discord.Permissions.none())
    risposta = MagicMock()
    risposta.edit = AsyncMock(return_value=risposta)
    risposta.delete = AsyncMock()
    canale.send = AsyncMock(return_value=risposta)
    m = fake_message(900, author=autore, channel=canale, guild=guild)
    m._state = MagicMock()
    m._state._get_client.return_value = bot
    m._state._get_guild.return_value = guild
    m.to_reference = MagicMock(return_value=None)
    return m, bersaglio, autore, canale


def _testi_inviati(canale):
    return [c.kwargs.get("content") or (c.args[0] if c.args else None) for c in canale.send.await_args_list]


BAN_PERMESSO = discord.Permissions(ban_members=True)


async def test_esegue_il_comando_con_argomenti_convertiti(ambiente):
    m, bersaglio, _, canale = _messaggio(ambiente.bot, permessi=BAN_PERMESSO)
    await esegui_alias(ambiente.bot, m, "prova ban", f"<@{BERSAGLIO_ID}> troppo spam giorni=3 dm=no")
    assert ambiente.chiamate == [("ban", bersaglio, "troppo spam", 3, False)]
    assert _testi_inviati(canale) == ["fatto"]


async def test_senza_il_permesso_predefinito_del_gruppo_non_esegue(ambiente):
    m, _, _, canale = _messaggio(ambiente.bot, permessi=discord.Permissions.none())
    await esegui_alias(ambiente.bot, m, "prova ban", f"<@{BERSAGLIO_ID}>")
    assert ambiente.chiamate == []
    assert "permessi" in _testi_inviati(canale)[0]


async def test_un_divieto_nelle_integrazioni_di_discord_vale_anche_per_l_alias(ambiente):
    ambiente.bot.http.get_guild_application_command_permissions.return_value = [
        {"id": "77", "application_id": "4242", "guild_id": str(GUILD_ID), "permissions": [{"id": str(UTENTE_ID), "type": 2, "permission": False}]}
    ]
    m, _, _, canale = _messaggio(ambiente.bot, permessi=BAN_PERMESSO)
    await esegui_alias(ambiente.bot, m, "prova ban", f"<@{BERSAGLIO_ID}>")
    assert ambiente.chiamate == []
    assert canale.send.await_count == 1


async def test_regole_delle_integrazioni_non_lette_l_alias_si_rifiuta(ambiente):
    """Se Discord non dà le regole delle Integrazioni non si sa se l'admin lo vieta: niente comando, si riprova dopo."""
    errore = discord.HTTPException(SimpleNamespace(status=503, reason="giù"), "giù")
    ambiente.bot.http.get_guild_application_command_permissions.side_effect = errore
    m, _, _, canale = _messaggio(ambiente.bot, permessi=BAN_PERMESSO)
    await esegui_alias(ambiente.bot, m, "prova ban", f"<@{BERSAGLIO_ID}>")
    assert ambiente.chiamate == []
    assert canale.send.await_count == 1
    ambiente.bot.http.get_guild_application_command_permissions.side_effect = None  # Discord torna: non era in cache
    m, _, _, _ = _messaggio(ambiente.bot, permessi=BAN_PERMESSO)
    await esegui_alias(ambiente.bot, m, "prova ban", f"<@{BERSAGLIO_ID}>")
    assert [c[0] for c in ambiente.chiamate] == ["ban"]


async def test_regole_presenti_ma_id_del_comando_sconosciuto_l_alias_si_rifiuta(ambiente):
    ambiente.bot.http.get_guild_application_command_permissions.return_value = [
        {"id": "4242", "application_id": "4242", "guild_id": str(GUILD_ID), "permissions": []}
    ]
    ambiente.bot.tree.fetch_commands.side_effect = discord.HTTPException(SimpleNamespace(status=503, reason="giù"), "giù")
    m, _, _, _ = _messaggio(ambiente.bot, permessi=BAN_PERMESSO)
    await esegui_alias(ambiente.bot, m, "prova ban", f"<@{BERSAGLIO_ID}>")
    assert ambiente.chiamate == []


async def test_utente_in_lista_nera_non_esegue(ambiente):
    await blacklist_repo.add_user(UTENTE_ID, "prova", 1)
    m, _, _, canale = _messaggio(ambiente.bot, permessi=BAN_PERMESSO)
    await esegui_alias(ambiente.bot, m, "prova ban", f"<@{BERSAGLIO_ID}>")
    assert ambiente.chiamate == []
    assert canale.send.await_count == 1


async def test_comando_spento_dalla_politica_del_server_non_esegue(ambiente):
    await db.ensure_guild_exists(GUILD_ID)
    await pol.modifica_elenco(GUILD_ID, pol.CHIAVE_COMANDI_OFF, "prova ban", aggiungi=True, changed_by=1)
    m, _, _, canale = _messaggio(ambiente.bot, permessi=BAN_PERMESSO)
    await esegui_alias(ambiente.bot, m, "prova ban", f"<@{BERSAGLIO_ID}>")
    assert ambiente.chiamate == []
    assert canale.send.await_count == 1


async def test_ruolo_richiesto_dalla_politica_vale_per_l_alias(ambiente):
    await db.ensure_guild_exists(GUILD_ID)
    await pol.modifica_ruolo_richiesto(GUILD_ID, "prova ban", 8888, aggiungi=True, changed_by=1)
    m, _, _, canale = _messaggio(ambiente.bot, permessi=BAN_PERMESSO)
    await esegui_alias(ambiente.bot, m, "prova ban", f"<@{BERSAGLIO_ID}>")
    assert ambiente.chiamate == []
    assert canale.send.await_count == 1


async def test_livello_admin_del_comando_vale_per_l_alias(ambiente):
    m, _, _, canale = _messaggio(ambiente.bot, permessi=BAN_PERMESSO)
    await esegui_alias(ambiente.bot, m, "prova admin", "")
    assert ambiente.chiamate == []
    assert canale.send.await_count == 1
    m2, *_ = _messaggio(ambiente.bot, permessi=discord.Permissions(ban_members=True, manage_guild=True))
    await esegui_alias(ambiente.bot, m2, "prova admin", "")
    assert ambiente.chiamate == [("admin",)]


async def test_un_controllo_del_comando_che_fallisce_ferma_l_alias(ambiente):
    m, _, _, canale = _messaggio(ambiente.bot, permessi=BAN_PERMESSO)
    await esegui_alias(ambiente.bot, m, "prova negato", "")
    assert ambiente.chiamate == []
    assert canale.send.await_count == 1


async def test_il_cooldown_del_comando_vale_per_l_alias(ambiente):
    m, *_ = _messaggio(ambiente.bot, permessi=BAN_PERMESSO)
    await esegui_alias(ambiente.bot, m, "prova attesa", "")
    m2, _, _, canale2 = _messaggio(ambiente.bot, permessi=BAN_PERMESSO)
    await esegui_alias(ambiente.bot, m2, "prova attesa", "")
    assert ambiente.chiamate == [("attesa",)]
    assert canale2.send.await_count == 1  # il rifiuto del cooldown


async def test_argomento_mancante_non_esegue_e_dice_come_si_scrive(ambiente):
    m, _, _, canale = _messaggio(ambiente.bot, permessi=BAN_PERMESSO)
    await esegui_alias(ambiente.bot, m, "prova ban", "")
    assert ambiente.chiamate == []
    assert "member" in _testi_inviati(canale)[0]


async def test_utente_che_non_c_e_nel_server_non_esegue(ambiente):
    m, _, _, canale = _messaggio(ambiente.bot, permessi=BAN_PERMESSO)
    await esegui_alias(ambiente.bot, m, "prova ban", "<@999999999999999999>")
    assert ambiente.chiamate == []
    assert canale.send.await_count == 1


async def test_valore_fuori_dai_limiti_dell_opzione_non_esegue(ambiente):
    m, *_ = _messaggio(ambiente.bot, permessi=BAN_PERMESSO)
    await esegui_alias(ambiente.bot, m, "prova ban", f"<@{BERSAGLIO_ID}> giorni=99")
    assert ambiente.chiamate == []


async def test_comando_con_finestra_rimanda_allo_slash(ambiente):
    m, _, _, canale = _messaggio(ambiente.bot, permessi=BAN_PERMESSO)
    await esegui_alias(ambiente.bot, m, "prova finestra", "")
    assert "slash" in _testi_inviati(canale)[-1]
    assert "/prova" in _testi_inviati(canale)[-1]


async def test_allegato_obbligatorio_rimanda_allo_slash(ambiente):
    m, _, _, canale = _messaggio(ambiente.bot, permessi=BAN_PERMESSO)
    await esegui_alias(ambiente.bot, m, "prova allegato", "")
    assert ambiente.chiamate == []
    assert "slash" in _testi_inviati(canale)[0]


async def test_risposta_privata_del_comando_va_in_messaggio_privato(ambiente):
    m, _, autore, canale = _messaggio(ambiente.bot, permessi=BAN_PERMESSO)
    await esegui_alias(ambiente.bot, m, "prova privato", "")
    autore.send.assert_awaited_once()
    assert autore.send.await_args.kwargs["content"] == "segreto"
    canale.send.assert_not_awaited()


async def test_messaggio_privato_non_consegnato_avvisa_nel_canale_senza_il_segreto(ambiente):
    m, _, autore, canale = _messaggio(ambiente.bot, permessi=BAN_PERMESSO)
    autore.send.side_effect = discord.Forbidden(MagicMock(status=403, reason="x"), "x")
    await esegui_alias(ambiente.bot, m, "prova privato", "")
    assert all("segreto" not in (t or "") for t in _testi_inviati(canale))
    assert canale.send.await_count == 1


async def test_i_rifiuti_nel_canale_si_cancellano_da_soli(ambiente):
    m, _, _, canale = _messaggio(ambiente.bot, permessi=discord.Permissions.none())
    await esegui_alias(ambiente.bot, m, "prova ban", f"<@{BERSAGLIO_ID}>")
    assert canale.send.await_args.kwargs["delete_after"] > 0


async def test_percorso_che_non_c_e_piu_non_fa_niente(ambiente):
    m, _, _, canale = _messaggio(ambiente.bot, permessi=BAN_PERMESSO)
    await esegui_alias(ambiente.bot, m, "prova sparito", "")
    canale.send.assert_not_awaited()
