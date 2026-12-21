"""
tests/test_alias_servizio.py
============================
Il punto unico degli alias e del prefisso (#167, D146), con database vero e albero dei comandi vero
(cricchetti: ogni alias di base porta a un comando che esiste e non è dell'owner; chi esegue un comando da
testo passa dagli stessi controlli dello slash).
"""

from __future__ import annotations

import ast
import pathlib
from unittest.mock import AsyncMock, MagicMock

import pytest

from core import alias_servizio as servizio
from core.alias_comandi import ALIAS_BASE, MAX_ALIAS_SERVER, ErroreAlias, e_gruppo_owner
from core.comandi_diretti import DIRETTI
from core.database import db
from core.repositories.alias_repo import alias_repo
from core.repositories.custom_command_repo import custom_command_repo
from tests.support.full_tree import build_full_bot, close_full_bot, connect_db_if_needed

RADICE = pathlib.Path(__file__).resolve().parent.parent
G = 8101


@pytest.fixture
async def base(clean_db, monkeypatch):
    monkeypatch.setattr(db, "_pool", clean_db, raising=False)
    servizio.svuota_cache()
    await db.ensure_guild_exists(G)
    return clean_db


@pytest.fixture
async def albero():
    connesso_qui = await connect_db_if_needed()
    bot, falliti = await build_full_bot()
    try:
        assert falliti == []
        yield bot.tree
    finally:
        await close_full_bot(bot)
        if connesso_qui:
            await db.close()


# ---- cricchetti sull'albero vero ----
async def test_ogni_alias_di_base_porta_a_un_comando_che_esiste(albero):
    veri = servizio.percorsi_veri(albero)
    mancanti = {a: p for a, p in ALIAS_BASE.items() if p not in veri}
    assert mancanti == {}, f"Alias di base verso comandi che non esistono: {mancanti}"


async def test_nessun_alias_di_base_porta_a_un_comando_dell_owner(albero):
    assert [a for a, p in ALIAS_BASE.items() if e_gruppo_owner(p)] == []


async def test_i_comandi_dell_owner_non_si_possono_scegliere_e_sono_fuori_dall_elenco(albero):
    assert [p for p in servizio.percorsi_veri(albero) if e_gruppo_owner(p)] == []
    for percorso in ("owner eval", "owner-radio play", "/owner"):
        with pytest.raises(ErroreAlias) as e:
            servizio.percorso_valido(albero, percorso)
        assert e.value.chiave == "alias_percorso_owner"


async def test_i_comandi_diretti_valgono_il_comando_lungo(albero):
    for diretto, lungo in DIRETTI.items():
        assert servizio.percorso_valido(albero, diretto) == lungo


async def test_percorso_inesistente_o_di_un_gruppo_si_rifiuta(albero):
    for percorso in ("music", "non esiste", "music nonesiste", "music play altro"):
        with pytest.raises(ErroreAlias) as e:
            servizio.percorso_valido(albero, percorso)
        assert e.value.chiave == "alias_percorso_non_esiste"


async def test_il_gruppo_alias_resta_leggero(albero):
    from core.command_translator import caratteri_con_traduzioni

    gruppo = albero.get_command("admin-bot")
    assert gruppo.get_command("alias") is not None
    assert caratteri_con_traduzioni(gruppo) < 6800


def test_solo_il_modulo_di_esecuzione_chiama_il_corpo_di_un_comando():
    """Cricchetto: nessun altro file di produzione esegue un comando da testo con `_do_call` (salterebbe i controlli)."""
    fuori = []
    for cartella in ("core", "cogs"):
        for f in (RADICE / cartella).rglob("*.py"):
            if "_do_call" in f.read_text(encoding="utf-8") and f.name != "alias_esecuzione.py":
                fuori.append(str(f.relative_to(RADICE)))
    assert fuori == []


def test_l_esecuzione_passa_da_tutti_i_controlli_nell_ordine():
    """Cricchetto: `_esegui` chiama, in quest'ordine, permessi di Discord, controlli dell'albero, argomenti, controlli del comando."""
    sorgente = (RADICE / "core" / "comandi" / "alias_esecuzione.py").read_text(encoding="utf-8")
    funzione = next(n for n in ast.walk(ast.parse(sorgente)) if isinstance(n, ast.AsyncFunctionDef) and n.name == "_esegui")
    nodi = sorted(
        (n for n in ast.walk(funzione) if isinstance(n, ast.Call) and isinstance(n.func, (ast.Attribute, ast.Name))),
        key=lambda n: (n.lineno, n.col_offset),
    )
    chiamate = [n.func.attr if isinstance(n.func, ast.Attribute) else n.func.id for n in nodi]
    ordine = ["permesso_di_discord", "interaction_check", "interpreta", "_check_can_run", "_transform_arguments", "_do_call"]
    posizioni = [chiamate.index(c) for c in ordine]
    assert posizioni == sorted(posizioni)


def test_l_interazione_del_messaggio_dichiara_il_bot_installato_nel_server():
    """Cricchetto: senza `_integration_owners` la politica del server non verrebbe applicata (is_guild_integration)."""
    sorgente = (RADICE / "core" / "comandi" / "alias_esecuzione.py").read_text(encoding="utf-8")
    assert "self._integration_owners = {0:" in sorgente


def test_l_ascolto_dei_messaggi_e_chiamato_solo_dal_cog_degli_alias():
    chiamanti = [
        str(f.relative_to(RADICE)) for cartella in ("core", "cogs") for f in (RADICE / cartella).rglob("*.py")
        if "esegui_alias(" in f.read_text(encoding="utf-8")
    ]
    assert sorted(chiamanti) == ["cogs/utility/alias_comandi.py", "core/comandi/alias_esecuzione.py"]


# ---- alias del server ----
async def test_alias_di_base_e_risoluzione(base):
    assert await servizio.risolvi(G, "p") == "music play"
    assert await servizio.risolvi(G, "inesistente") is None
    assert (await servizio.alias_efficaci(G))["b"] == "mod-ban ban"


async def test_aggiungi_cambia_e_toglie_un_alias_proprio(base, albero):
    assert await servizio.imposta_alias(albero, G, "Ciao", "fun joke", 1) == "ciao"
    assert await servizio.risolvi(G, "ciao") == "fun joke"
    await servizio.imposta_alias(albero, G, "ciao", "fun fact", 1)  # cambia
    assert await servizio.risolvi(G, "ciao") == "fun fact"
    assert await servizio.togli_alias(G, "ciao", 1) == "tolto"
    assert await servizio.risolvi(G, "ciao") is None
    with pytest.raises(ErroreAlias) as e:
        await servizio.togli_alias(G, "ciao", 1)
    assert e.value.chiave == "alias_non_esiste"


async def test_cambiare_un_alias_di_base_e_ripristinarlo(base, albero):
    await servizio.imposta_alias(albero, G, "p", "fun joke", 1)
    assert await servizio.risolvi(G, "p") == "fun joke"
    await servizio.imposta_alias(albero, G, "p", "music play", 1)  # come quello di base: torna la base
    assert await alias_repo.tutti(G) == {}
    assert await servizio.risolvi(G, "p") == "music play"


async def test_spegnere_e_riaccendere_un_alias_di_base(base):
    assert await servizio.togli_alias(G, "p", 1) == "spento"
    assert await servizio.risolvi(G, "p") is None
    assert "p" not in await servizio.alias_efficaci(G)
    assert ("p", None, "spento") in await servizio.elenco(G)
    assert await servizio.togli_alias(G, "p", 1) == "ripristinato"
    assert await servizio.risolvi(G, "p") == "music play"


async def test_la_cache_non_tiene_un_alias_vecchio(base, albero):
    assert await servizio.risolvi(G, "zz") is None
    await servizio.imposta_alias(albero, G, "zz", "fun joke", 1)
    assert await servizio.risolvi(G, "zz") == "fun joke"


async def test_un_alias_non_puo_avere_il_nome_di_un_comando_personalizzato(base, albero):
    await custom_command_repo.create_tag(G, "regole", response="testo", use_embed=False, role_id=None, role_action="nessuna", cooldown_seconds=0, ping_ruoli=False, created_by=1)
    with pytest.raises(ErroreAlias) as e:
        await servizio.imposta_alias(albero, G, "regole", "fun joke", 1)
    assert e.value.chiave == "alias_nome_di_tag"
    assert await alias_repo.conta(G) == 0


async def test_nome_vuoto_o_non_valido_non_si_scrive(base, albero):
    for nome in ("", "  ", "a b", "x" * 17):
        with pytest.raises(ErroreAlias):
            await servizio.imposta_alias(albero, G, nome, "fun joke", 1)
    assert await alias_repo.conta(G) == 0


async def test_tetto_di_alias_per_server(base, albero, monkeypatch):
    monkeypatch.setattr("core.alias_servizio.MAX_ALIAS_SERVER", 2)
    await servizio.imposta_alias(albero, G, "a1", "fun joke", 1)
    await servizio.imposta_alias(albero, G, "a2", "fun joke", 1)
    with pytest.raises(ErroreAlias) as e:
        await servizio.imposta_alias(albero, G, "a3", "fun joke", 1)
    assert e.value.chiave == "alias_pieno"
    await servizio.imposta_alias(albero, G, "a1", "fun fact", 1)  # cambiarne uno già c'è sempre permesso


def test_il_tetto_per_server_e_200():
    assert MAX_ALIAS_SERVER == 200


async def test_gli_alias_di_un_server_non_si_vedono_negli_altri(base, albero):
    await db.ensure_guild_exists(G + 1)
    await servizio.imposta_alias(albero, G, "mio", "fun joke", 1)
    assert await servizio.risolvi(G + 1, "mio") is None


# ---- prefisso ----
async def test_prefissi_il_punto_esclamativo_resta_sempre_e_l_extra_si_aggiunge(base):
    assert await servizio.prefissi_server(G) == ("!",)
    assert await servizio.imposta_prefisso(G, "//") == "//"
    assert await servizio.prefissi_server(G) == ("!", "//")
    assert await custom_command_repo.get_prefix(G) == "//"
    assert await servizio.imposta_prefisso(G, "?") == "?"  # uno solo extra: sostituisce il precedente
    assert await servizio.prefissi_server(G) == ("!", "?")
    assert await servizio.imposta_prefisso(G, "") is None  # tolto l'extra: resta «!»
    assert await servizio.prefissi_server(G) == ("!",)
    servizio.svuota_cache()
    assert await servizio.prefissi_server(G) == ("!",)  # dal database, non dalla cache
    assert await servizio.imposta_prefisso(G, "!") is None  # «!» come extra = niente extra, nessun doppione
    assert await servizio.prefissi_server(G) == ("!",)


async def test_vecchio_prefisso_spento_o_cambiato_ora_ha_sempre_il_punto_esclamativo(base):
    await custom_command_repo.set_prefix(G, "")  # un tempo = prefisso spento
    assert await servizio.prefissi_server(G) == ("!",)
    servizio.svuota_cache()
    await custom_command_repo.set_prefix(G, "?")  # un tempo = «?» al posto di «!»
    assert await servizio.prefissi_server(G) == ("!", "?")


async def test_prefisso_non_valido_non_si_scrive(base):
    for simbolo in ("a", "abcdef", "/", "1", "a b"):
        with pytest.raises(ErroreAlias):
            await servizio.imposta_prefisso(G, simbolo)
    assert await custom_command_repo.get_prefix(G) is None


# ---- l'ascolto dei messaggi ----
async def test_cog_esegue_solo_con_prefisso_e_alias_e_lascia_il_posto_ai_tag(base, monkeypatch):
    import cogs.utility.alias_comandi as modulo

    chiamate = []
    monkeypatch.setattr(modulo, "esegui_alias", AsyncMock(side_effect=lambda bot, m, percorso, args: chiamate.append((percorso, args))))
    cog = modulo.AliasCog(MagicMock())

    def msg(testo, bot=False):
        from tests.support.discord_fakes import fake_guild, fake_member, fake_message
        import discord

        m = fake_message(1, author=fake_member(5, bot=bot), guild=fake_guild(G), content=testo)
        m.webhook_id = None
        return m

    await cog.on_message(msg("!p ciao mondo"))
    await cog.on_message(msg("ciao"))
    await cog.on_message(msg("!nonesiste x"))
    await cog.on_message(msg("!p x", bot=True))
    assert chiamate == [("music play", "ciao mondo")]
    await custom_command_repo.create_tag(G, "p", response="testo", use_embed=False, role_id=None, role_action="nessuna", cooldown_seconds=0, ping_ruoli=False, created_by=1)  # un comando personalizzato vince
    await cog.on_message(msg("!p ancora"))
    assert len(chiamate) == 1
    await cog.on_message(msg("//b x"))  # senza prefisso extra «//» non è un prefisso
    assert len(chiamate) == 1
    await servizio.imposta_prefisso(G, "//")  # il server aggiunge «//»: «!» resta
    await cog.on_message(msg("//b x"))
    await cog.on_message(msg("!b y"))
    assert chiamate[1:] == [("mod-ban ban", "x"), ("mod-ban ban", "y")]
