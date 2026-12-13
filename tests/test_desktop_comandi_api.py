"""
tests/test_desktop_comandi_api.py
=================================
Indice dei comandi di iYokai Desktop (#108, D160): `/api/desktop/comandi` e `/api/desktop/wiki`. Matrice dei permessi con
l'albero vero: persona senza permesso, ruolo richiesto, modulo spento, premium, canale vietato, divieto delle
Integrazioni, livello della funzione, alias del server, lingua, cache ed ETag.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord
import pytest
from discord import app_commands
from discord.ext import commands

import core.desktop_comandi as dc
from core import command_policy as pol
from core import livelli_funzione
from core.command_access import GruppoYokai, Livello
from core import premium as premium_mod
from core.premium import PremiumModule, registry
from tests.support.discord_fakes import fake_member, fake_text_channel
from tests.test_desktop_api import G, ME, _auth, mondo  # noqa: F401 - `mondo` è una fixture

MODULE_PROVA = "prova_desktop_comandi"  # letto da `moduli_del_comando`: il modulo del file che definisce i comandi
CANALE = 7


def _albero() -> app_commands.CommandTree:
    bot = commands.Bot(command_prefix="!", intents=discord.Intents.default())
    giochi = app_commands.Group(name="giochi", description="Giochi")

    @giochi.command(name="dado", description="Tira un dado")
    @app_commands.describe(facce="Quante facce", tipo="Che dado")
    @app_commands.choices(tipo=[app_commands.Choice(name="classico", value="d6"), app_commands.Choice(name="grande", value="d20")])
    async def dado(interaction, facce: app_commands.Range[int, 2, 100], tipo: str = "d6"):  # pragma: no cover
        ...

    mod = GruppoYokai(name="mod-ban", description="Ban", livello=Livello.MODBAN, default_permissions=discord.Permissions(ban_members=True))

    @mod.command(name="ban", description="Banna")
    @app_commands.describe(utente="Chi")
    async def ban(interaction, utente: discord.Member):  # pragma: no cover
        ...

    musica = app_commands.Group(name="musica", description="Musica")

    @musica.command(name="play", description="Suona")
    async def play(interaction):  # pragma: no cover
        ...

    for gruppo in (giochi, mod, musica):
        for comando in gruppo.commands:
            comando.module = "builtins"  # nessun modulo da accendere (la fixture ne dà uno solo a `musica play`)
        bot.tree.add_command(gruppo)
    return bot.tree


@pytest.fixture
async def indice(mondo, clean_db, monkeypatch):
    import core.database as database_module
    from core.bounded_cache import BoundedCache

    monkeypatch.setattr(database_module.db, "_pool", clean_db)
    monkeypatch.setattr(database_module.db, "_modules_cache", BoundedCache(max_size=100))
    await database_module.db.ensure_guild_exists(G)
    mondo.bot.tree = _albero()
    mondo.bot.application_id = 1
    mondo.bot.http.get_guild_application_command_permissions = AsyncMock(return_value=[])
    monkeypatch.setattr("core.blacklist_tree.blacklist_repo.is_user_blacklisted", AsyncMock(return_value=False), raising=False)
    monkeypatch.setattr(dc.blacklist_repo, "is_user_blacklisted", AsyncMock(return_value=False))
    monkeypatch.setattr("core.premium.guild_has_premium_access", AsyncMock(return_value=True))
    # `musica play` dipende da un modulo del server, come i comandi veri (`MODULE_*` del file che li definisce).
    comando = mondo.bot.tree.get_command("musica").get_command("play")
    comando.module = __name__
    registry.register(PremiumModule(name=MODULE_PROVA, display_name="Prova", description="x", category="utility"))
    persona = SimpleNamespace(membro=fake_member(ME, roles=[]), canale=fake_text_channel(CANALE))
    persona.membro.guild_permissions = discord.Permissions.none()
    persona.canale.permissions_for = lambda m: discord.Permissions(view_channel=True, send_messages=True)
    persona.canale.parent_id = None
    persona.canale.category_id = None
    mondo.guild.owner_id = 999
    mondo.guild.get_member = lambda u: persona.membro if u == ME else None
    mondo.guild.get_channel_or_thread = lambda c: persona.canale if c == CANALE else None
    yield SimpleNamespace(m=mondo, p=persona, db=database_module.db)
    registry._modules.pop(MODULE_PROVA, None)


async def _leggi(i, query="server=500", **kw):
    r = await i.m.client.get(f"/api/desktop/comandi?{query}", headers=_auth(i.m))
    return r.status, (await r.json() if r.status != 304 else None), r


def _cmd(dati, percorso):
    return next(c for f in dati["famiglie"] for c in f["comandi"] if c["percorso"] == percorso)


async def test_elenco_per_famiglia_con_opzioni_scelte_e_motivi(indice):
    stato, dati, _ = await _leggi(indice)
    assert stato == 200 and [f["nome"] for f in dati["famiglie"]] == ["giochi", "mod-ban", "musica"]
    dado = _cmd(dati, "giochi dado")
    assert dado["puoi"] is True and dado["motivi"] == [] and dado["descrizione"] == "Tira un dado"
    facce, tipo = dado["opzioni"]
    assert (facce["nome"], facce["tipo"], facce["obbligatoria"], facce["minimo"], facce["massimo"]) == ("facce", "integer", True, 2, 100)
    assert tipo["obbligatoria"] is False and tipo["scelte"] == [{"nome": "classico", "valore": "d6"}, {"nome": "grande", "valore": "d20"}]
    assert "scelte" not in facce and "ricerca" not in facce and "aiuto" not in dado  # niente che sia come di solito: ~1000 comandi
    assert dati["prefissi"] == ["!"] and dati["canale"] is None and dati["lingua"] == "it"


async def test_senza_permesso_motivi_livello_e_permesso_discord(indice):
    _, dati, _ = await _leggi(indice)
    ban = _cmd(dati, "mod-ban ban")
    assert ban["puoi"] is False
    assert {"codice": "livello", "dettaglio": "modban"} in ban["motivi"]
    assert {"codice": "permesso_discord", "dettaglio": ["ban_members"]} in ban["motivi"]
    # con il permesso vero di Discord il comando si può usare
    indice.p.membro.guild_permissions = discord.Permissions(ban_members=True)
    indice.p.canale.permissions_for = lambda m: discord.Permissions(view_channel=True, ban_members=True)
    _, dati, _ = await _leggi(indice, "server=500&canale=7")
    assert _cmd(dati, "mod-ban ban")["puoi"] is True


async def test_ruolo_del_bot_basta_come_il_permesso(indice):
    ruolo = SimpleNamespace(id=77)
    indice.p.membro.roles = [ruolo]
    indice.m.guild.get_role = lambda r: ruolo if r == 77 else None
    await indice.db.set_guild_setting(G, "modban_role_id", 77, None)
    indice.p.canale.permissions_for = lambda m: discord.Permissions(view_channel=True, ban_members=True)
    _, dati, _ = await _leggi(indice, "server=500&canale=7")
    ban = _cmd(dati, "mod-ban ban")
    assert [m["codice"] for m in ban["motivi"]] == [] and ban["puoi"] is True


async def test_modulo_spento_e_premium(indice):
    _, dati, _ = await _leggi(indice)
    assert {"codice": "modulo_spento", "dettaglio": MODULE_PROVA} in _cmd(dati, "musica play")["motivi"]
    await indice.db.set_module_active_for_guild(G, MODULE_PROVA, True)
    premium_mod.guild_has_premium_access.return_value = False
    registry.set_module_premium(MODULE_PROVA, True)
    # la cache dell'indice dura 30 secondi: ogni lettura con un altro canale o un'altra lingua ha la sua
    _, dati, _ = await _leggi(indice, "server=500&canale=7")
    assert [m["codice"] for m in _cmd(dati, "musica play")["motivi"]] == ["premium"]
    premium_mod.guild_has_premium_access.return_value = True
    registry.set_module_premium(MODULE_PROVA, False)
    _, dati, _ = await _leggi(indice, "server=500&lingua=en")
    assert _cmd(dati, "musica play")["puoi"] is True


async def test_politica_del_server_con_il_canale(indice):
    await indice.db.set_module_active_for_guild(G, MODULE_PROVA, True)
    await pol.modifica_elenco(G, pol.CHIAVE_CANALI_NO, CANALE, aggiungi=True, changed_by=1)
    await pol.modifica_elenco(G, pol.CHIAVE_COMANDI_OFF, "giochi dado", aggiungi=True, changed_by=1)
    # senza canale le regole sui canali non si possono valutare; il comando spento vale ovunque
    _, dati, _ = await _leggi(indice)
    assert [m["codice"] for m in _cmd(dati, "giochi dado")["motivi"]] == ["comando_spento"]
    assert _cmd(dati, "musica play")["puoi"] is True
    _, dati, _ = await _leggi(indice, "server=500&canale=7")
    assert [m["codice"] for m in _cmd(dati, "musica play")["motivi"]] == ["canale_vietato"]
    assert [m["codice"] for m in _cmd(dati, "giochi dado")["motivi"]] == ["comando_spento"]  # la politica dà un solo motivo, il primo
    # chi gestisce il server resta fuori dalle regole sui canali
    indice.p.membro.guild_permissions = discord.Permissions(manage_guild=True)
    _, dati, _ = await _leggi(indice, "server=500&canale=7&lingua=fr")
    assert [m["codice"] for m in _cmd(dati, "musica play")["motivi"]] == []


async def test_ruolo_richiesto_dalla_politica(indice):
    await indice.db.set_module_active_for_guild(G, MODULE_PROVA, True)
    ruolo = SimpleNamespace(id=88)
    indice.m.guild.get_role = lambda r: ruolo if r == 88 else None
    await pol.modifica_ruolo_richiesto(G, "musica", 88, aggiungi=True, changed_by=1)
    _, dati, _ = await _leggi(indice)
    assert [m["codice"] for m in _cmd(dati, "musica play")["motivi"]] == ["ruolo_richiesto"]
    indice.p.membro.roles = [ruolo]
    _, dati, _ = await _leggi(indice, "server=500&lingua=de")
    assert _cmd(dati, "musica play")["puoi"] is True


async def test_divieto_delle_integrazioni_di_discord(indice, monkeypatch):
    await indice.db.set_module_active_for_guild(G, MODULE_PROVA, True)
    monkeypatch.setattr("core.alias_esecuzione._integrazioni", type("C", (), {"get": lambda s, k: None, "set": lambda s, k, v: None})())
    monkeypatch.setattr("core.alias_esecuzione._id_comandi", ({"musica": 31}, 10**12))
    indice.m.bot.http.get_guild_application_command_permissions.return_value = [
        {"id": "31", "permissions": [{"id": str(ME), "type": 2, "permission": False}]}
    ]
    _, dati, _ = await _leggi(indice)
    assert [m["codice"] for m in _cmd(dati, "musica play")["motivi"]] == ["integrazioni"]


async def test_integrazioni_non_lette_non_nascondono_il_comando(indice):
    await indice.db.set_module_active_for_guild(G, MODULE_PROVA, True)
    indice.m.bot.http.get_guild_application_command_permissions.side_effect = discord.HTTPException(
        SimpleNamespace(status=500, reason="x"), "x"
    )
    _, dati, _ = await _leggi(indice)
    assert _cmd(dati, "musica play")["puoi"] is True  # l'elenco informa soltanto: decide Discord quando lo si usa


async def test_livello_della_funzione_e_blacklist(indice, monkeypatch):
    await indice.db.set_module_active_for_guild(G, MODULE_PROVA, True)
    monkeypatch.setattr(livelli_funzione, "funzione_del_comando", lambda p, f=None: "prova" if p == "musica play" else None)
    monkeypatch.setattr(livelli_funzione, "livello_di", lambda c, f=None: "premium")
    monkeypatch.setattr(livelli_funzione, "ha_livello", AsyncMock(return_value=False))
    _, dati, _ = await _leggi(indice)
    assert _cmd(dati, "musica play")["motivi"] == [{"codice": "livello_funzione", "dettaglio": "premium"}]
    dc.blacklist_repo.is_user_blacklisted.return_value = True
    _, dati, _ = await _leggi(indice, "server=500&lingua=es-ES")
    assert all(c["motivi"] == [{"codice": "bloccato", "dettaglio": None}] for f in dati["famiglie"] for c in f["comandi"])


async def test_alias_del_server_e_prefissi(indice):
    await indice.db.set_module_active_for_guild(G, MODULE_PROVA, True)
    from core import alias_servizio

    await alias_servizio.imposta_alias(indice.m.bot.tree, G, "tira", "giochi dado", ME)
    await alias_servizio.imposta_prefisso(G, "?")
    alias_servizio._cache_alias.delete(G)
    _, dati, _ = await _leggi(indice, "server=500&lingua=ja")
    assert "tira" in _cmd(dati, "giochi dado")["alias"] and dati["prefissi"] == ["!", "?"]


async def test_etag_e_304_senza_corpo(indice):
    stato, _, r = await _leggi(indice)
    etag = r.headers["ETag"]
    r2 = await indice.m.client.get("/api/desktop/comandi?server=500", headers={**_auth(indice.m), "If-None-Match": etag})
    assert stato == 200 and r2.status == 304 and await r2.read() == b""


async def test_server_o_canale_sconosciuti_e_dati_storti(indice):
    for query, atteso in (
        ("server=2", 404), ("server=999", 404), ("server=abc", 400), ("", 400), ("server=500&canale=xx", 400), ("server=500&canale=99", 404),
    ):
        assert (await _leggi(indice, query))[0] == atteso, query
    indice.p.canale.permissions_for = lambda m: discord.Permissions(view_channel=False)  # un canale che non vedi è come uno che non c'è
    assert (await _leggi(indice, "server=500&canale=7"))[0] == 404


async def test_senza_token_401_e_limite_per_persona(indice):
    assert (await indice.m.client.get("/api/desktop/comandi?server=500")).status == 401
    stati = [(await _leggi(indice, f"server=500&canale=7&lingua={l}"))[0] for l in ["it", "en", "de", "fr", "es", "ja", "ko", "ru", "uk", "zh-CN"] * 2 + ["it"]]
    assert 429 in stati and stati.index(429) == 20


async def test_i_gruppi_dell_owner_non_si_vedono_agli_altri(indice):
    owner = GruppoYokai(name="owner", description="Owner", livello=Livello.OWNER)

    @owner.command(name="stato", description="Stato")
    async def stato(interaction):  # pragma: no cover
        ...

    indice.m.bot.tree.add_command(owner)
    _, dati, _ = await _leggi(indice)
    assert "owner" not in [f["nome"] for f in dati["famiglie"]]
    indice.m.ponte.e_proprietario = lambda u: True
    _, dati, _ = await _leggi(indice, "server=500&lingua=ko")
    assert _cmd(dati, "owner stato")["puoi"] is False  # nell'indice dell'owner c'è, con il suo livello vero


async def test_wiki_pagine_nella_lingua_senza_permessi(indice):
    r = await indice.m.client.get("/api/desktop/wiki?lingua=it", headers=_auth(indice.m))
    dati = await r.json()
    assert r.status == 200 and dati["lingua"] == "it"
    dado = next(c for f in dati["famiglie"] for c in f["comandi"] if c["percorso"] == "giochi dado")
    assert dado["pagina"] == "https://pannello.test/wiki/giochi/dado" and "puoi" not in dado and "motivi" not in dado
    assert dado["opzioni"][0]["nome"] == "facce"
    r2 = await indice.m.client.get("/api/desktop/wiki?lingua=it", headers={**_auth(indice.m), "If-None-Match": r.headers["ETag"]})
    assert r2.status == 304


async def test_l_albero_vero_sta_dentro_il_limite_del_programma_in_ogni_lingua():
    """~1000 comandi: il programma accetta fino a `MAX_RISPOSTA`; qui si tiene un margine del 40 per cento."""
    import json

    from core.i18n import LINGUE
    from tests.support.full_tree import build_full_bot, close_full_bot, connect_db_if_needed

    creato = await connect_db_if_needed()
    bot, falliti = await build_full_bot()
    try:
        assert falliti == []
        for lingua in LINGUE:
            dati = dc.wiki(bot, lingua, "https://pannello.example")
            byte = len(json.dumps(dati, ensure_ascii=False, separators=(",", ":")).encode())
            assert byte < dc.MAX_RISPOSTA * 0.6, (lingua, byte)
    finally:
        await close_full_bot(bot)
        if creato:
            from core.database import db

            await db.close()
