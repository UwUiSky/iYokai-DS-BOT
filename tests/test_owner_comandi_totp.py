"""
tests/test_owner_comandi_totp.py
================================
B2: ogni comando di `/owner` e `/owner-radio` è classificato. Chi distrugge, legge dati di persone o parla a tutti i
server chiede il codice TOTP; un comando nuovo non classificato fa fallire il test.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from discord import app_commands

import cogs.utility.owner_premium as owner_premium
from core import owner_totp
from core.command_groups import GRUPPI
from core.config import config
from tests.support.discord_fakes import fake_interaction
from tests.support.full_tree import build_full_bot, close_full_bot

_VOCE = SimpleNamespace(value="x", name="x")


def _scelta(valore):
    return SimpleNamespace(value=valore, name=valore)


# Comando -> argomenti con cui deve chiedere il codice (per le azioni miste: quella che cambia qualcosa).
CON_CODICE: dict[str, dict] = {
    "owner ai boss-rete": {},
    "owner ai manutenzione": {"acceso": True},
    "owner ai modello": {"fornitore": "x"},
    "owner immagini-trappola": {"azione": _scelta("aggiungi")},
    "owner parole-odio": {"azione": _scelta("aggiungi")},
    "owner system ban-rete": {"utente": _VOCE, "motivo": "motivo"},
    "owner system ban-ac": {"utente": _VOCE, "motivo": "motivo"},
    "owner system storico-vpn": {"utente": _VOCE},
    "owner system segnali-account": {"utente": _VOCE},
    "owner system codice-caso": {"codice": "abc"},
    "owner system eval": {"code": "1"},
    "owner system shell": {"command": "x"},
    "owner system leave-guild": {"guild_id": "1"},
    "owner system announce": {"message": "x"},
    "owner system chiave-soccorso": {"azione": _scelta("crea"), "sostituisci": True},
    "owner system risposte-globali": {"azione": _scelta("aggiungi")},
    "owner rete": {"azione": _scelta("blocca")},
    "owner desktop licenza": {"azione": _scelta("stato"), "utente": _VOCE},
    "owner nsfw": {"azione": _scelta("stato"), "utente": _VOCE},
    "owner premium piano": {"azione": _VOCE},
    "owner premium toggle": {"module_name": "x", "active": False},
    "owner premium whitelist-add": {"guild_id": "1"},
    "owner premium whitelist-remove": {"guild_id": "1"},
    "owner premium grant": {"module_name": "x", "duration": _VOCE},
    "owner premium revoke": {"guild_id": "1", "module_name": "x"},
    "owner premium panel": {},
    "owner blacklist utente-add": {"user_id": "1"},
    "owner blacklist utente-remove": {"user_id": "1"},
    "owner blacklist server-add": {"guild_id": "1"},
    "owner blacklist server-remove": {"guild_id": "1"},
    "owner cog load": {"extension": "x"},
    "owner cog unload": {"extension": "x"},
    "owner cog reload": {"extension": "x"},
    "owner privacy approva": {"richiesta": 1},
    "owner privacy rifiuta": {"richiesta": 1, "motivo": "no"},
    "owner-radio sorgente": {"fonte": "x", "stato": "off"},
    "owner-radio blocca-parola": {"azione": "aggiungi", "parola": "xx"},
    "owner-radio genere": {"azione": "aggiungi"},
    "owner-radio add-track": {"query": "x"},
    "owner-radio add-local": {"filename": "x.mp3"},
    "owner-radio remove-track": {"track_id": 1},
}

# Leggono solo numeri e impostazioni del bot, o toccano solo il server dove l'owner sta scrivendo.
INNOCUI = {
    "owner system richieste-canale", "owner system memory-status", "owner system stats",
    "owner premium list", "owner premium whitelist-list", "owner premium subscriptions", "owner premium status-all",
    "owner blacklist utente-list", "owner blacklist server-list", "owner privacy richieste",
    "owner-radio cartella", "owner-radio nodi", "owner-radio stato", "owner-radio riconnetti", "owner-radio log",
    "owner-radio paese", "owner-radio list-tracks", "owner-radio fonti", "owner-radio start", "owner-radio stop",
}


@pytest.fixture
async def comandi(database_vero):
    bot, falliti = await build_full_bot()
    assert not falliti

    def foglie(nodo):
        if isinstance(nodo, app_commands.Group):
            for figlio in nodo.commands:
                yield from foglie(figlio)
        else:
            yield nodo

    yield {c.qualified_name: c for radice in ("owner", "owner-radio") for c in foglie(GRUPPI[radice])}
    await close_full_bot(bot)


@pytest.fixture
async def database_vero(clean_db, monkeypatch):
    import core.database as database_module

    monkeypatch.setattr(database_module.db, "_pool", clean_db)


async def test_ogni_comando_owner_e_classificato(comandi):
    assert not set(CON_CODICE) & INNOCUI
    assert set(comandi) == set(CON_CODICE) | INNOCUI, "classifica il comando owner nuovo: con TOTP o innocuo"


async def test_chi_e_classificato_con_codice_si_ferma_senza(comandi, monkeypatch):
    richiesta = AsyncMock(return_value=False)
    monkeypatch.setattr(owner_totp, "richiedi", richiesta)
    monkeypatch.setattr(owner_premium, "config", SimpleNamespace(ENABLE_EVAL=True, OWNER_ID=config.OWNER_ID))
    mancanti = []
    for nome, argomenti in CON_CODICE.items():
        comando = comandi[nome]
        assert {"codice", "codice_2fa"} & {p.name for p in comando.parameters}, nome
        richiesta.reset_mock()
        ix = fake_interaction(user=SimpleNamespace(id=config.OWNER_ID))
        ix.client = MagicMock()
        try:
            await comando.callback(comando.binding, ix, **argomenti)
        except Exception as exc:  # noqa: BLE001 - con argomenti finti, chi non si ferma al codice esplode
            mancanti.append(f"{nome}: {type(exc).__name__}: {exc}")
            continue
        if not richiesta.await_count:
            mancanti.append(nome)
        assert not ix.response.defer.await_count, nome
    assert not mancanti


async def test_announce_mostra_l_anteprima_e_invia_solo_alla_conferma(monkeypatch):
    monkeypatch.setattr(owner_totp, "richiedi", AsyncMock(return_value=True))
    bot = SimpleNamespace(guilds=[SimpleNamespace(id=1), SimpleNamespace(id=2)], _send_embed_with_fallback=AsyncMock(return_value=True))
    cog = owner_premium.OwnerPremiumCog(bot)
    ix = fake_interaction(user=SimpleNamespace(id=config.OWNER_ID))
    await cog.announce.callback(cog, ix, "ciao")
    bot._send_embed_with_fallback.assert_not_awaited()
    vista = ix.response.send_message.call_args.kwargs["view"]

    altro = fake_interaction(user=SimpleNamespace(id=config.OWNER_ID + 1))
    await vista.invia.callback(altro)
    bot._send_embed_with_fallback.assert_not_awaited()

    conferma = fake_interaction(user=SimpleNamespace(id=config.OWNER_ID))
    await vista.invia.callback(conferma)
    assert bot._send_embed_with_fallback.await_count == 2
