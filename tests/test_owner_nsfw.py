"""
tests/test_owner_nsfw.py
========================
D195 (#94): `/owner nsfw azione:stato|sblocca|correggi`. Solo OWNER_ID; sblocco e correzione scrivono nel registro con il motivo;
il motivo vuoto non passa; un minorenne con data vera non si sblocca, si corregge; nessuna data in chiaro nella risposta.
"""

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from discord import app_commands

from cogs.utility import owner_nsfw
from core import nsfw_eta as eta
from core.repositories.nsfw_eta_repo import NsfwEtaRepository
from core.repositories.nsfw_eta_verifica_repo import NsfwEtaVerificaRepository
from tests.support.discord_fakes import fake_interaction, fake_member


@pytest.fixture(autouse=True)
def _totp_concesso(monkeypatch):
    """Il codice TOTP ha i suoi test (test_secondo_fattore, test_owner_comandi_totp): qui si prova il resto."""
    from core import owner_totp

    async def _si(*_, **_altro):
        return True

    monkeypatch.setattr(owner_totp, "richiedi", _si)

STAFF, UTENTE = 5, 111
ADESSO = datetime(2026, 12, 12, 10, 0, tzinfo=timezone.utc)


@pytest.fixture
async def ambiente(clean_db, monkeypatch):
    r = NsfwEtaRepository(pool_provider=lambda: clean_db)
    monkeypatch.setattr(eta, "nsfw_eta_repo", r)
    monkeypatch.setattr(eta, "nsfw_eta_verifica_repo", NsfwEtaVerificaRepository(pool_provider=lambda: clean_db))
    cfg = SimpleNamespace(OWNER_ID=STAFF, WEB_PANEL_PUBLIC_URL="")
    monkeypatch.setattr(eta, "config", cfg)
    monkeypatch.setattr(owner_nsfw, "config", cfg)
    return r, owner_nsfw.OwnerNsfwCog(MagicMock())


def _chi(user_id):
    return fake_interaction(user=fake_member(user_id=user_id))


async def _vai(cog, i, azione, utente, motivo=None, data=None):
    await cog.nsfw_cmd.callback(cog, i, app_commands.Choice(name=azione, value=azione), utente, motivo, data)


def _testo(interazione) -> str:
    return interazione.response.send_message.await_args.args[0]


def _utente(user_id=UTENTE):
    return SimpleNamespace(id=user_id, bot=False)


async def _registro(repo, user_id):
    return [dict(r) for r in await repo._pool.fetch("SELECT azione, staff_id, motivo FROM nsfw_eta_registro WHERE user_id = $1", user_id)]


@pytest.mark.asyncio
async def test_chi_non_e_staff_viene_rifiutato(ambiente):
    repo, cog = ambiente
    await eta.dichiara(UTENTE, "2015-01-01", True, ADESSO)
    for azione, motivo, data in (("stato", None, None), ("sblocca", "motivo valido", None), ("correggi", "motivo valido", "1990-01-01")):
        i = _chi(999)
        await _vai(cog, i, azione, _utente(), motivo, data)
        assert i.response.send_message.await_args.kwargs["ephemeral"] is True
    assert await _registro(repo, UTENTE) == []
    assert await eta.stato_di(UTENTE) == eta.BLOCCATO


@pytest.mark.asyncio
async def test_stato_senza_data_in_chiaro(ambiente):
    repo, cog = ambiente
    i = _chi(STAFF)
    await _vai(cog, i, "stato", _utente())
    assert str(UTENTE) in _testo(i)
    await eta.dichiara(UTENTE, "1990-05-01", True, ADESSO)
    i = _chi(STAFF)
    await _vai(cog, i, "stato", _utente())
    assert "1990" not in _testo(i) and "owner_nsfw_" not in _testo(i)
    assert i.response.send_message.await_args.kwargs["allowed_mentions"].users is False


@pytest.mark.asyncio
async def test_sblocco_registrato_e_minorenne_vero_non_si_sblocca(ambiente):
    repo, cog = ambiente
    await eta.segnala_minorenne(UTENTE, 77, 1, "segnalato da un moderatore")  # senza data: bloccato
    i = _chi(STAFF)
    await _vai(cog, i, "sblocca", _utente(), "ha scritto, prova allegata")
    assert "owner_nsfw_" not in _testo(i)
    assert await eta.stato_di(UTENTE) == eta.MANCA  # la riga e tolta: dichiara di nuovo
    assert [r["azione"] for r in await _registro(repo, UTENTE)] == ["segnala_minorenne", "sblocca"]
    # data vera da minorenne: sbloccare non basta
    await eta.dichiara(222, "2015-01-01", True, ADESSO)
    i = _chi(STAFF)
    await _vai(cog, i, "sblocca", _utente(222), "tentativo")
    assert "correggi" in _testo(i).lower() and await eta.stato_di(222) == eta.BLOCCATO


@pytest.mark.asyncio
async def test_correzione_con_motivo_e_nel_registro(ambiente):
    repo, cog = ambiente
    await eta.dichiara(UTENTE, "2015-01-01", True, ADESSO)
    i = _chi(STAFF)
    await _vai(cog, i, "correggi", _utente(), "documento verificato", "1990-05-01")
    assert await eta.stato_di(UTENTE) == eta.OK
    assert (await _registro(repo, UTENTE))[-1] == {"azione": "correggi", "staff_id": STAFF, "motivo": "documento verificato"}
    for cattiva in ("2099-01-01", "ieri", "1990-5-1 "):
        i = _chi(STAFF)
        await _vai(cog, i, "correggi", _utente(), "motivo valido", cattiva)
        assert "AAAA" in _testo(i)
    i = _chi(STAFF)
    await _vai(cog, i, "correggi", _utente(404), "motivo valido", "1990-05-01")
    assert await repo.per_utente(404) is None


@pytest.mark.asyncio
async def test_motivo_vuoto_non_passa(ambiente):
    repo, cog = ambiente
    await eta.dichiara(UTENTE, "2015-01-01", True, ADESSO)
    i = _chi(STAFF)
    await _vai(cog, i, "sblocca", _utente(), "   ")
    assert await eta.stato_di(UTENTE) == eta.BLOCCATO and await _registro(repo, UTENTE) == []


@pytest.mark.asyncio
async def test_manca_il_motivo_o_la_data_messaggio_chiaro_e_niente_scritto(ambiente):
    repo, cog = ambiente
    await eta.dichiara(UTENTE, "2015-01-01", True, ADESSO)
    for azione, data in (("sblocca", None), ("correggi", "1990-05-01")):
        i = _chi(STAFF)
        await _vai(cog, i, azione, _utente(), None, data)
        assert "motivo" in _testo(i) and "owner_nsfw_" not in _testo(i)
    i = _chi(STAFF)
    await _vai(cog, i, "correggi", _utente(), "motivo valido", None)  # data mancante
    assert "AAAA" in _testo(i)
    assert await _registro(repo, UTENTE) == [] and await eta.stato_di(UTENTE) == eta.BLOCCATO


def test_un_solo_comando_con_le_tre_azioni(ambiente):
    _, cog = ambiente
    scelte = {c.value for c in owner_nsfw.AZIONI}
    assert scelte == {"stato", "sblocca", "correggi"}
    assert not hasattr(cog, "stato_cmd") and not hasattr(cog, "sblocca_cmd") and not hasattr(cog, "correggi_cmd")
