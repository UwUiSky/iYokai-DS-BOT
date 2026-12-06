"""
tests/test_security_esiti_tradotti_168.py
=========================================
#168: gli esiti dell'anti-nuke per lo staff (ruolo, membro, link personalizzato, bot, prune) e il riepilogo
del blocco/panico escono nella lingua del server, non in italiano fisso.
Funzioni coperte: SPEC 21.1 (lingue), SIC-005..010, SIC-025, MOD-091
"""

import re
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest
from discord import app_commands

import cogs.security.anti_nuke as modulo
from core import lockdown_logic as logica
from core.repositories.security_repo import security_repo
from tests.support.discord_fakes import fake_guild, fake_member, fake_role
from tests.test_anti_nuke_f1 import AUTORE_ID, GUILD_ID, _interazione, _server, cog, db_finto, attese  # noqa: F401
from tests.test_anti_nuke_guardie_117 import (
    ADMIN,
    NIENTE,
    _guardie,
    _ruolo,
    _server_con_registro,
    _voce_prune,
)

ITALIANO = re.compile(
    r"\b(permessi|ruolo|ruoli|aggiunti|aggiunto|tolto|ripristin\w*|riportati|espulso|pulizia|membri|membro|"
    r"personalizzato|ricevuto|tentativo|fallito|cambiato|rimettilo|canali|bloccati|ingressi|riapre|riaprire|"
    r"verifica|inviti|massimo|chiusi|invariato|sono|riuscito|controlla)\b",
    re.IGNORECASE,
)


@pytest.fixture
def inglese(monkeypatch):
    monkeypatch.setattr(modulo, "lingua_risposta", AsyncMock(return_value="en-US"))


async def _caso():
    caso = await security_repo.get_nuke_case(GUILD_ID, 1)
    assert caso is not None
    return caso


def _senza_italiano(caso):
    testo = f"{caso.detail} | {caso.punishment}"
    assert ITALIANO.search(testo) is None, testo
    assert caso.punishment


async def test_ruolo_riportato_in_inglese(cog, inglese):
    await _guardie(cog, permessi_ruoli="all")
    server = _server_con_registro(fake_member(user_id=AUTORE_ID), discord.AuditLogAction.role_update, 70)
    prima, dopo = _ruolo(server, permessi=NIENTE), _ruolo(server, permessi=ADMIN)
    await cog.on_guild_role_update(prima, dopo)
    _senza_italiano(await _caso())


async def test_ruolo_non_riportato_in_inglese(cog, inglese):
    await _guardie(cog, permessi_ruoli="all")
    server = _server_con_registro(fake_member(user_id=AUTORE_ID), discord.AuditLogAction.role_update, 70)
    prima, dopo = _ruolo(server, permessi=NIENTE), _ruolo(server, permessi=ADMIN)
    dopo.edit = AsyncMock(side_effect=discord.HTTPException(MagicMock(status=403), "no"))
    await cog.on_guild_role_update(prima, dopo)
    _senza_italiano(await _caso())


async def test_ruolo_pericoloso_al_membro_in_inglese(cog, inglese):
    await _guardie(cog, ruoli_ai_membri=True)
    server = _server_con_registro(fake_member(user_id=AUTORE_ID), discord.AuditLogAction.member_role_update, 31)
    admin = fake_role(role_id=70, name="Admin", permissions=ADMIN)
    prima, dopo = fake_member(user_id=31, roles=[]), fake_member(user_id=31, roles=[admin])
    dopo.guild = server
    await cog.on_member_update(prima, dopo)
    _senza_italiano(await _caso())


async def test_ruolo_pericoloso_al_membro_non_tolto_in_inglese(cog, inglese):
    await _guardie(cog, ruoli_ai_membri=True)
    server = _server_con_registro(fake_member(user_id=AUTORE_ID), discord.AuditLogAction.member_role_update, 31)
    admin = fake_role(role_id=70, name="Admin", permissions=ADMIN)
    prima, dopo = fake_member(user_id=31, roles=[]), fake_member(user_id=31, roles=[admin])
    dopo.guild = server
    dopo.remove_roles = AsyncMock(side_effect=discord.HTTPException(MagicMock(status=403), "no"))
    await cog.on_member_update(prima, dopo)
    _senza_italiano(await _caso())


@pytest.mark.parametrize("fallisce", [False, True])
async def test_link_personalizzato_in_inglese(cog, inglese, fallisce):
    await _guardie(cog, link_personalizzato=True)
    server = _server_con_registro(fake_member(user_id=AUTORE_ID), discord.AuditLogAction.guild_update, GUILD_ID)
    server.id = GUILD_ID
    prima = fake_guild(guild_id=GUILD_ID)
    prima.vanity_url_code, server.vanity_url_code = "yokai", "rubato"
    cog.bot.http = MagicMock()
    cog.bot.http.request = AsyncMock(
        side_effect=discord.HTTPException(MagicMock(status=403), "no") if fallisce else None
    )
    await cog.on_guild_update(prima, server)
    _senza_italiano(await _caso())


async def test_link_personalizzato_senza_precedente_in_inglese(cog, inglese):
    await _guardie(cog, link_personalizzato=True)
    server = _server_con_registro(fake_member(user_id=AUTORE_ID), discord.AuditLogAction.guild_update, GUILD_ID)
    server.id = GUILD_ID
    prima = fake_guild(guild_id=GUILD_ID)
    prima.vanity_url_code, server.vanity_url_code = None, "rubato"
    await cog.on_guild_update(prima, server)
    _senza_italiano(await _caso())


@pytest.mark.parametrize("fallisce", [False, True])
async def test_bot_aggiunto_in_inglese(cog, inglese, fallisce):
    await _guardie(cog, aggiunta_bot=True)
    server = _server_con_registro(fake_member(user_id=AUTORE_ID), discord.AuditLogAction.bot_add, 800)
    bot_nuovo = fake_member(user_id=800, bot=True)
    bot_nuovo.guild = server
    if fallisce:
        bot_nuovo.kick = AsyncMock(side_effect=discord.HTTPException(MagicMock(status=403), "no"))
    await cog.on_member_join(bot_nuovo)
    _senza_italiano(await _caso())


async def test_prune_in_inglese(cog, inglese):
    await cog.punish_action.callback(cog, _interazione(), app_commands.Choice(name="strip_roles", value="strip_roles"))
    autore = fake_member(user_id=AUTORE_ID, roles=[fake_role(role_id=52, position=5)])
    server = _server(autore, [[_voce_prune(40)]])
    uscito = fake_member(user_id=31)
    uscito.guild = server
    await cog.on_member_remove(uscito)
    caso = await _caso()
    assert ITALIANO.search(caso.detail) is None, caso.detail


def test_riepilogo_del_blocco_in_italiano_com_era():
    testo = logica.testo_riepilogo(
        tipo=logica.TIPO_BLOCCO, bloccati=3, saltati=1, falliti=2, verifica=True, inviti=True,
        finisce_il=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    assert "**Blocco totale attivo.** Canali bloccati: 3." in testo
    assert "Per riaprire: stesso comando con «togli»." in testo


@pytest.mark.parametrize("tipo", [logica.TIPO_BLOCCO, logica.TIPO_PANICO])
def test_riepilogo_del_blocco_in_inglese(tipo):
    testo = logica.testo_riepilogo(
        tipo=tipo, bloccati=3, saltati=1, falliti=2, verifica=True, inviti=True,
        finisce_il=datetime(2026, 1, 1, tzinfo=timezone.utc), lingua="en-US",
    )
    assert ITALIANO.search(testo) is None, testo
    assert "3" in testo and "<t:" in testo


def test_riepilogo_con_canali_scelti_dice_ingressi_invariati():
    testo = logica.testo_riepilogo(
        tipo=logica.TIPO_BLOCCO, bloccati=2, saltati=0, falliti=0, verifica=False, inviti=False,
        canali_scelti=True,
    )
    assert "Ingressi: invariati." in testo


async def test_togli_senza_blocco_risponde_nella_lingua_del_server(monkeypatch):
    """#172: l'errore «nessun blocco da togliere» segue la lingua del server."""
    from unittest.mock import MagicMock

    from core import lockdown_service as servizio

    monkeypatch.setattr(servizio, "lingua_risposta", AsyncMock(return_value="en-US"))
    monkeypatch.setattr(servizio.lockdown_repo, "get_stato", AsyncMock(return_value=None))
    esito = await servizio.togli(MagicMock(id=4242))
    assert esito.ok is False and esito.messaggio == "There is no lock to remove."
