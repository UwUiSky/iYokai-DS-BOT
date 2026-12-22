"""
tests/test_testo_pubblicato.py
==============================
B7: il bot non firma i link di chi scrive. Un suggerimento, un nome o una citazione con un link mascherato escono con
l'indirizzo in vista; parole vietate, inviti bloccati e link pericolosi non passano dai comandi che ripubblicano un testo.
"""

from __future__ import annotations

from types import SimpleNamespace

import discord
import pytest

import core.database as database_module
from cogs.fun.entertainment import EntertainmentCog
from cogs.fun.fun_extra import FunExtraCog
from cogs.utility import greetings, suggestions
from core import controllo_link
from core import testo_pubblicato as tp  # `testo_…` importato da solo sembrerebbe un test a pytest
from core.citazioni_logic import riga_citazione
from core.custom_command_logic import costruisci_risposta
from core.repositories.automod_repo import automod_repo
from core.testo_pubblicato import link_in_chiaro, nome_inerte
from tests.support.discord_fakes import fake_guild, fake_interaction, fake_member

TRUFFA = "[discord.com/verifica](https://truffa.example/login)"
SERVER = 7730001


@pytest.fixture(autouse=True)
def _ambiente(monkeypatch, clean_db):
    monkeypatch.setattr(database_module.db, "_pool", clean_db)
    database_module.db._modules_cache.clear()

    async def acceso(*_a, **_k):
        return True
    monkeypatch.setattr(database_module.db, "is_module_active_for_guild", acceso)


def _ix(**permessi):
    membro = fake_member(user_id=42, guild_permissions=discord.Permissions(**permessi))
    return fake_interaction(guild=fake_guild(guild_id=SERVER), user=membro)


def _uscito(ix) -> str:
    c = ix.response.send_message.call_args
    embed = c.kwargs.get("embed")
    return f"{c.args[0] if c.args else ''}{embed.description if embed else ''}"


def _senza_mascherati(testo: str) -> bool:
    return "](" not in testo


@pytest.mark.parametrize("testo", [TRUFFA, "[a [b]](http://x.example)", "[x](<https://x.example>)", "![x](https://x.example)"])
def test_link_mascherato_si_vede_per_intero(testo):
    assert _senza_mascherati(link_in_chiaro(testo))
    assert "http" in link_in_chiaro(testo)


def test_un_nome_non_porta_link_inviti_ne_menzioni():
    nome = nome_inerte("[Nitro](https://grabify.link/x1)")
    assert _senza_mascherati(nome) and "://" not in nome
    assert "discord.gg" not in nome_inerte("entra discord.gg/abc")
    assert "@everyone" not in nome_inerte("@everyone")
    assert nome_inerte("Mario_Rossi 🦊") == "Mario_Rossi 🦊"


def test_benvenuto_con_un_nome_trappola():
    membro = fake_member(user_id=5)
    membro.guild = fake_guild(guild_id=SERVER, name="Tana")
    membro.name = "tizio"
    membro.display_name = "[Nitro](https://grabify.link/x1)"
    membro.roles = []
    membro.created_at = discord.utils.utcnow()
    testo = greetings._render_for_member("Ciao {displayname}, [regole](https://tana.example)", membro)
    assert testo.count("](") == 1 and "grabify.link" in testo  # resta solo il link scritto dallo staff
    assert "https://grabify" not in testo


def test_suggerimento_citazione_e_tag_in_chiaro():
    proposta = SimpleNamespace(
        id=1, suggestion_text=TRUFFA, status=suggestions.PENDING, anonimo=True, user_id=5, decided_by=None, decision_reason=None
    )
    assert _senza_mascherati(suggestions._build_embed(proposta).description)
    assert _senza_mascherati(riga_citazione({"testo": TRUFFA, "id": 1, "autore_id": None}))
    assert costruisci_risposta("[sito](https://ok.example) {args}", {"args": TRUFFA}).count("](") == 1


async def test_link_pericolosi_tolti_senza_chiamare_i_servizi(monkeypatch):
    chiamate = []

    async def valuta(link, *, consentiti=(), solo_locale=False):
        chiamate.append(solo_locale)
        return controllo_link.Esito(controllo_link.PERICOLOSO if "truffa" in link else controllo_link.SICURO)
    monkeypatch.setattr(controllo_link, "valuta", valuta)
    uscita = await tp.testo_ripubblicato(f"{TRUFFA} https://ok.example")
    assert "truffa.example" not in uscita and "https://ok.example" in uscita
    assert chiamate and all(chiamate)


async def test_parole_e_inviti_del_server():
    ix = _ix()
    assert await tp.testo_ammesso(ix, "sei un negro") is None
    ix.response.send_message.assert_awaited_once()
    assert await tp.testo_ammesso(_ix(), "venite su discord.gg/abc") is not None  # gli inviti non sono bloccati: passa
    await automod_repo.set_block_invites(SERVER, True)
    assert await tp.testo_ammesso(_ix(), "venite su discord.gg/abc") is None
    assert await tp.testo_ammesso(_ix(manage_guild=True), "venite su discord.gg/abc") is not None


async def test_i_comandi_passano_dal_controllo():
    ix = _ix()
    await EntertainmentCog.eight_ball.callback(EntertainmentCog(SimpleNamespace()), ix, TRUFFA)
    assert "truffa.example" in _uscito(ix) and _senza_mascherati(_uscito(ix))
    extra = FunExtraCog(SimpleNamespace())
    ix = _ix()
    await FunExtraCog.scegli.callback(extra, ix, f"{TRUFFA},{TRUFFA}")
    assert _senza_mascherati(_uscito(ix))
    ix = _ix()
    await FunExtraCog.testo.callback(extra, ix, SimpleNamespace(value="separato"), "[ciao] (https://truffa.example)", "\u2060")
    assert _senza_mascherati(_uscito(ix))
