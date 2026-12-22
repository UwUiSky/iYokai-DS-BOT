"""
tests/test_desktop_licenze_owner.py
===================================
SPEC D.16 (#108): `desktop_licenze.applica` (il punto unico di comando e pannello) e il comando `/owner desktop licenza`.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from cogs.utility import desktop_licenze as cog_mod
from core import desktop_licenze as dl
from core.repositories.desktop_repo import DesktopRepository


@pytest.fixture(autouse=True)
def _totp_concesso(monkeypatch):
    """Il codice TOTP ha i suoi test (test_secondo_fattore, test_owner_comandi_totp): qui si prova il resto."""
    from core import owner_totp

    async def _si(*_, **_altro):
        return True

    monkeypatch.setattr(owner_totp, "richiedi", _si)


@pytest.fixture
def repo(clean_db, monkeypatch):
    r = DesktopRepository(pool_provider=lambda: clean_db)
    monkeypatch.setattr(dl, "desktop_repo", r)
    return r


async def test_applica_stato_di_base_e_revoca_toglie_i_dispositivi(repo):
    lic = await dl.applica("stato", 5, 1)
    assert (lic["piano"], lic["stato"], lic["max_dispositivi"], lic["dispositivi"]) == ("gratis", "attiva", 2, 0)
    await repo.imposta_token(5, "a" * 64)
    lic = await dl.applica("revoca", 5, 1, motivo="abuso")
    assert lic["stato"] == "revocata" and lic["motivo"] == "abuso" and not await repo.collegato(5)
    assert await dl.motivo_di_blocco(5) == "licenza_revocata"
    assert (await dl.applica("ripristina", 5, 1))["stato"] == "attiva" and await dl.motivo_di_blocco(5) is None


async def test_applica_limite_e_piano_con_valori_non_validi(repo):
    assert (await dl.applica("limite", 5, 1, numero=7))["max_dispositivi"] == 7
    assert (await dl.applica("piano", 5, 1, piano="premium"))["piano"] == "premium"
    for args, codice in (
        (("limite", 5, 1), "limite_non_valido"), (("piano", 5, 1), "piano_non_valido"), (("boh", 5, 1), "azione_non_valida"),
    ):
        with pytest.raises(dl.ErroreLicenza) as e:
            await dl.applica(*args)
        assert e.value.codice == codice


def _interazione(utente_id):
    i = MagicMock()
    i.user = SimpleNamespace(id=utente_id)
    i.response.send_message = AsyncMock()
    return i


async def test_il_comando_risponde_solo_all_owner(repo, monkeypatch):
    monkeypatch.setattr(cog_mod, "testo_per", AsyncMock(side_effect=lambda i, chiave, **v: chiave))
    monkeypatch.setattr(cog_mod, "config", SimpleNamespace(OWNER_ID=42))
    cog = cog_mod.DesktopLicenzeCog(MagicMock())
    scelta = SimpleNamespace(value="revoca")
    estraneo = _interazione(7)
    await cog.licenza.callback(cog, estraneo, scelta, SimpleNamespace(id=5), "x", None, None)
    assert estraneo.response.send_message.await_args.args[0] == "desktop_licenza_riservato"
    assert (await dl.applica("stato", 5, 1))["stato"] == "attiva"
    owner = _interazione(42)
    await cog.licenza.callback(cog, owner, scelta, SimpleNamespace(id=5), "x", None, None)
    assert owner.response.send_message.await_args.args[0] == "desktop_licenza_revocata"
    assert (await dl.applica("stato", 5, 1))["stato"] == "revocata"
