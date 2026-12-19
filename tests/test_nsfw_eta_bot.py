"""
tests/test_nsfw_eta_bot.py
==========================
D195 (#94), bot NSFW: ogni comando e la pubblicazione automatica chiedono una dichiarazione maggiorenne e non bloccata di
chi chiede; altrimenti risposta con il link alla pagina (o il solo blocco, senza link). Il bottone «Segnala» non cambia.
"""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from core import nsfw_autopost_worker as worker
from core import nsfw_eta as eta
from core import nsfw_servizio as servizio
from core.command_access import AccessoNegato
from core.nsfw_bot import NsfwBot
from core.repositories.nsfw_eta_repo import NsfwEtaRepository
from core.repositories.nsfw_eta_verifica_repo import NsfwEtaVerificaRepository
from core.repositories.nsfw_repo import NsfwRepository
from tests.support.discord_fakes import fake_interaction

pytestmark = pytest.mark.asyncio

GUILD = 701
OGGI = datetime(2026, 12, 12, tzinfo=timezone.utc)


@pytest.fixture
async def dich(clean_db, monkeypatch):
    r = NsfwEtaRepository(pool_provider=lambda: clean_db)
    monkeypatch.setattr(eta, "nsfw_eta_repo", r)
    monkeypatch.setattr(eta, "nsfw_eta_verifica_repo", NsfwEtaVerificaRepository(pool_provider=lambda: clean_db))
    monkeypatch.setattr(eta, "config", SimpleNamespace(OWNER_ID=5, WEB_PANEL_PUBLIC_URL="https://p.test"))
    return r


def _interazione(user_id):
    i = fake_interaction()
    i.user.id = user_id
    i.guild.id = GUILD
    i.created_at = datetime.now(timezone.utc)  # lo legge il tempo di attesa di /nsfw cerca
    return i


async def _foglie(bot):
    cog = bot.get_cog("NsfwCog")
    out = []
    for radice in bot.tree.get_commands():
        out.extend(radice.commands)
    return cog, out


async def test_ogni_comando_chiede_la_dichiarazione(dich):
    bot = NsfwBot()
    await bot.carica_cog()
    try:
        cog, comandi = await _foglie(bot)
        assert len(comandi) >= 8
        for comando in comandi:
            i = _interazione(10)
            i.command = comando
            if comando.name == "segnala-minorenne":
                assert await comando._check_can_run(i)  # proteggere un minorenne non chiede l'età
                continue
            with pytest.raises(AccessoNegato) as errore:
                await comando._check_can_run(i)
            assert "https://p.test/nsfw-eta" in str(errore.value), comando.qualified_name
        await eta.dichiara(10, "1990-05-01", True, OGGI)
        for comando in comandi:
            i = _interazione(10)
            i.command = comando
            assert await comando._check_can_run(i), comando.qualified_name
    finally:
        await bot.close()


async def test_il_minorenne_riceve_il_blocco_senza_link(dich):
    from cogs.nsfw.ricerca import NsfwCog

    cog = NsfwCog(MagicMock())
    await eta.dichiara(11, "2015-01-01", True, OGGI)
    with pytest.raises(AccessoNegato) as errore:
        await cog.interaction_check(_interazione(11))
    assert "nsfw-eta" not in str(errore.value) and "non può usare" in str(errore.value)
    await eta.segnala_minorenne(12, 99, GUILD, "x")
    await eta.dichiara(13, "1990-05-01", True, OGGI)
    await eta.segnala_minorenne(13, 99, GUILD, "x")
    for utente in (12, 13):
        with pytest.raises(AccessoNegato):
            await cog.interaction_check(_interazione(utente))


async def test_senza_indirizzo_del_pannello_niente_link_rotto(dich, monkeypatch):
    from cogs.nsfw.ricerca import NsfwCog

    monkeypatch.setattr(eta, "config", SimpleNamespace(OWNER_ID=5, WEB_PANEL_PUBLIC_URL=""))
    with pytest.raises(AccessoNegato) as errore:
        await NsfwCog(MagicMock()).interaction_check(_interazione(10))
    assert "http" not in str(errore.value) and "{link}" not in str(errore.value)


async def test_se_il_database_non_risponde_si_rifiuta(dich, monkeypatch):
    from cogs.nsfw.ricerca import NsfwCog

    monkeypatch.setattr(eta, "nsfw_eta_repo", SimpleNamespace(per_utente=AsyncMock(side_effect=OSError("db"))))
    with pytest.raises(OSError):
        await NsfwCog(MagicMock()).interaction_check(_interazione(10))  # niente True per sbaglio


# ---------------------------------------------------------------- pubblicazione automatica
@pytest.fixture
async def repo(clean_db, monkeypatch, dich):
    r = NsfwRepository(pool_provider=lambda: clean_db)
    monkeypatch.setattr(servizio, "nsfw_repo", r)
    monkeypatch.setattr(worker, "nsfw_repo", r)
    return r


def _canale():
    canale = MagicMock(spec=discord.TextChannel)
    canale.id = 55
    canale.is_nsfw.return_value = True
    canale.guild = SimpleNamespace(id=GUILD)
    canale.send = AsyncMock()
    return canale


async def test_autopost_di_chi_non_ha_dichiarato_non_pubblica_e_si_toglie(repo, dich):
    canale = _canale()
    await repo.salva_autopost(GUILD, canale.id, "amateur", 60, 42)  # impostata da 42, senza dichiarazione
    bot = MagicMock()
    bot.get_channel.return_value = canale
    adesso = datetime.now(timezone.utc)
    [voce] = await repo.autopost_scaduti(10)
    assert voce.creato_da == 42
    assert await worker.esegui_uno(bot, voce, lambda _l: None, adesso) == "dichiarazione_mancante"
    canale.send.assert_not_awaited()
    await repo.rimanda_autopost(GUILD, canale.id, adesso - timedelta(minutes=1), worker.MAX_ERRORI - 1)
    [voce] = await repo.autopost_scaduti(10)
    assert await worker.esegui_uno(bot, voce, lambda _l: None, adesso) == "tolto"
    assert await repo.elenco_autopost(GUILD) == []


async def test_autopost_di_chi_e_bloccato_si_toglie_subito(repo, dich):
    canale = _canale()
    await repo.salva_autopost(GUILD, canale.id, "amateur", 60, 43)
    await eta.segnala_minorenne(43, 99, GUILD, "x")
    bot = MagicMock()
    bot.get_channel.return_value = canale
    [voce] = await repo.autopost_scaduti(10)
    assert await worker.esegui_uno(bot, voce, lambda _l: None, datetime.now(timezone.utc)) == "tolto"
    assert await repo.elenco_autopost(GUILD) == [] and canale.send.await_count == 0


# ---------------------------------------------------------------- segnalazione di un minorenne
def _staff(user_id=77, gestisci=True):
    i = _interazione(user_id)
    i.user.guild_permissions = discord.Permissions(manage_guild=gestisci)
    i.command = SimpleNamespace(name="segnala-minorenne")
    return i


def _membro(user_id, bot=False):
    return SimpleNamespace(id=user_id, bot=bot, display_name="Ann `x` *y*")


async def test_segnala_minorenne_blocca_subito_chi_lo_segnala_non_ha_bisogno_dell_eta(dich, clean_db):
    from cogs.nsfw.ricerca import NsfwCog

    cog = NsfwCog(MagicMock())
    i = _staff()
    assert await cog.interaction_check(i)  # lo staff non ha dichiarato nulla e può segnalare
    await cog.segnala_minorenne.callback(cog, i, _membro(300), "scrive di avere 15 anni")
    assert await eta.stato_di(300) == eta.BLOCCATO
    riga = await clean_db.fetchrow("SELECT * FROM nsfw_eta_registro WHERE user_id = 300")
    assert (riga["staff_id"], riga["guild_id"], riga["azione"]) == (77, GUILD, "segnala_minorenne")
    assert i.response.send_message.await_args.kwargs["allowed_mentions"].everyone is False
    assert "Ann" in i.response.send_message.await_args.args[0]


async def test_segnala_minorenne_serve_il_permesso_e_non_vale_per_i_bot(dich):
    from cogs.nsfw.ricerca import NsfwCog

    cog = NsfwCog(MagicMock())
    await cog.segnala_minorenne.callback(cog, _staff(gestisci=False), _membro(301), "motivo")
    assert await eta.stato_di(301) == eta.MANCA
    await cog.segnala_minorenne.callback(cog, _staff(), _membro(302, bot=True), "motivo")
    assert await eta.stato_di(302) == eta.MANCA
    await cog.segnala_minorenne.callback(cog, _staff(user_id=5, gestisci=False), _membro(303), "motivo")  # staff iYokai
    assert await eta.stato_di(303) == eta.BLOCCATO


async def test_segnala_minorenne_ha_i_limiti_di_discord():
    bot = NsfwBot()
    await bot.carica_cog()
    try:
        comando = next(c for r in bot.tree.get_commands() for c in r.commands if c.name == "segnala-minorenne")
        motivo = next(p for p in comando.parameters if p.name == "motivo")
        assert motivo.max_value == eta.MOTIVO_MAX == 512 and motivo.min_value == 3
        assert next(p for p in comando.parameters if p.name == "utente").type is discord.AppCommandOptionType.user
    finally:
        await bot.close()
