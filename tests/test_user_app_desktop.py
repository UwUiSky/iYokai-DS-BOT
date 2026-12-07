"""
tests/test_user_app_desktop.py
==============================
SPEC D.1, D.5 (#108): i comandi dell'app che collegano iYokai Desktop. Il token si mostra una volta e non si salva.
"""

from tests.support import desktop_aiuti as _aiuti
import re
from unittest.mock import AsyncMock, MagicMock

import pytest

import cogs.user_app.desktop as dc
from core import desktop_logic as dl
from core.repositories.desktop_repo import DesktopRepository
from tests.support.discord_fakes import fake_interaction, fake_member


@pytest.fixture(autouse=True)
def _nessuno_in_blacklist(monkeypatch):
    """Le finestre passano da BaseView: qui nessuno è in blacklist (il controllo vero ha i suoi test)."""
    from unittest.mock import AsyncMock

    monkeypatch.setattr("core.ui_base._utente_o_server_in_blacklist", AsyncMock(return_value=False))



@pytest.fixture
def cog(monkeypatch, clean_db):
    repo = DesktopRepository(pool_provider=lambda: clean_db)
    monkeypatch.setattr(dc, "desktop_repo", repo)
    c = dc.DesktopCog(MagicMock())
    c.repo = repo
    return c


def _i(user_id=7):
    return fake_interaction(user=fake_member(user_id=user_id))


def _testo(i):
    return i.response.send_message.await_args.args[0]


async def test_collega_mostra_il_token_in_privato_e_salva_solo_l_impronta(cog, clean_db):
    i = _i()
    await cog.collega.callback(cog, i)
    token = re.search(r"dsk_[A-Za-z0-9_-]{43}", _testo(i)).group(0)
    assert i.response.send_message.await_args.kwargs["ephemeral"] is True
    righe = await clean_db.fetch("SELECT * FROM desktop_tokens")
    assert len(righe) == 1 and righe[0]["token_hash"] == dl.impronta(token) and token not in str(dict(righe[0]))
    assert await _aiuti.utente_del_token(cog.repo, dl.impronta(token)) == 7


async def test_nuovo_codice_sostituisce_il_vecchio_e_scollega_lo_revoca(cog):
    primo, secondo = _i(), _i()
    await cog.collega.callback(cog, primo)
    await cog.collega.callback(cog, secondo)
    vecchio = re.search(r"dsk_\S{43}", _testo(primo)).group(0)
    nuovo = re.search(r"dsk_\S{43}", _testo(secondo)).group(0)
    assert await _aiuti.utente_del_token(cog.repo, dl.impronta(vecchio)) is None
    assert await _aiuti.utente_del_token(cog.repo, dl.impronta(nuovo)) == 7
    i = _i()
    await cog.scollega.callback(cog, i)
    assert "non vale più" in _testo(i)
    i = _i()
    await cog.scollega.callback(cog, i)
    assert "nessun codice" in _testo(i)


async def test_avvisi_e_parole(cog):
    i = _i()
    await cog.avvisi.callback(cog, i, True)
    assert "accesi" in _testo(i) and (await cog.repo.preferenze(7)).menzioni
    i = _i()
    await cog.parole.callback(cog, i, "Torneo, ciao")
    assert "torneo, ciao" in _testo(i) and (await cog.repo.preferenze(7)).parole == ("torneo", "ciao")
    i = _i()
    await cog.parole.callback(cog, i, "x")
    assert "da 2 a 30" in _testo(i)
    i = _i()
    await cog.parole.callback(cog, i, "")
    assert "tolte" in _testo(i) and (await cog.repo.preferenze(7)).parole == ()
    i = _i()
    await cog.avvisi.callback(cog, i, False)
    assert "spenti" in _testo(i) and not (await cog.repo.preferenze(7)).menzioni


async def test_stato(cog):
    i = _i()
    await cog.stato.callback(cog, i)
    assert "non collegato" in _testo(i) and "spenti" in _testo(i)
    await cog.repo.imposta_token(7, "d" * 64)
    await cog.repo.imposta_menzioni(7, True)
    await cog.repo.imposta_parole(7, ["ciao"])
    i = _i()
    await cog.stato.callback(cog, i)
    assert "Programma: collegato" in _testo(i) and "accesi" in _testo(i) and "ciao" in _testo(i)


# ---------------------------------------------------------------- DK0: codice breve, dispositivi, ambito staff
@pytest.fixture(autouse=True)
def _senza_dm_e_con_limite_nuovo(monkeypatch):
    """Nessun DM vero; il limite dei codici scritti ricomincia a ogni prova."""
    from core.web_panel_logic import LimiteFrequenza

    dm = AsyncMock(return_value=True)
    monkeypatch.setattr(dc, "avvisa_nuovo_dispositivo", dm)
    monkeypatch.setattr(dc, "_LIMITE_CODICI", LimiteFrequenza(5, 60))
    return dm


async def _accoppiamento(cog, nome="PC di casa", codice="ABC-DEF", impronta="a" * 64):
    assert await cog.repo.crea_accoppiamento("id-" + codice, dl.impronta_codice(codice.replace("-", "")), impronta, nome)


def _vista(i):
    return i.response.send_message.await_args.kwargs["view"]


async def test_collega_con_codice_chiede_conferma_e_collega_solo_dopo(cog):
    await _accoppiamento(cog)
    i = _i()
    await cog.collega.callback(cog, i, "abc-def")
    assert "PC di casa" in _testo(i) and i.response.send_message.await_args.kwargs["ephemeral"] is True
    assert await cog.repo.dispositivi(7) == []  # finché non conferma non c'è nulla
    i2 = _i()
    await _vista(i)._conferma(i2)
    assert "PC di casa" in i2.response.edit_message.await_args.kwargs["content"]
    assert [d["nome"] for d in await cog.repo.dispositivi(7)] == ["PC di casa"]
    assert await _aiuti.utente_del_token(cog.repo, "a" * 64) == 7


async def test_codice_sbagliato_scaduto_o_gia_usato_dice_sempre_lo_stesso(cog, clean_db):
    await _accoppiamento(cog)
    for codice in ("ZZZ-ZZZ", "abc", "ABC-DE0", "abc def x"):
        i = _i()
        await cog.collega.callback(cog, i, codice)
        assert "non valido" in _testo(i) and "view" not in i.response.send_message.await_args.kwargs
    await clean_db.execute("UPDATE desktop_accoppiamenti SET scade_il = now() - interval '1 second'")
    i = _i()
    await cog.collega.callback(cog, i, "ABC-DEF")
    assert "non valido" in _testo(i)


async def test_i_tentativi_di_codice_sono_limitati_per_persona(cog):
    esiti = []
    for _ in range(7):
        i = _i()
        await cog.collega.callback(cog, i, "ZZZ-ZZZ")
        esiti.append("Troppi tentativi" in _testo(i))
    assert esiti == [False] * 5 + [True] * 2
    i = _i(user_id=8)  # un'altra persona ha il suo limite
    await cog.collega.callback(cog, i, "ZZZ-ZZZ")
    assert "non valido" in _testo(i)


async def test_annulla_e_bottoni_di_un_altro(cog):
    await _accoppiamento(cog)
    i = _i()
    await cog.collega.callback(cog, i, "ABC-DEF")
    vista = _vista(i)
    estraneo = _i(user_id=99)
    assert await vista.interaction_check(estraneo) is False and await vista.interaction_check(_i()) is True
    i2 = _i()
    await vista._annulla(i2)
    assert "Annullato" in i2.response.edit_message.await_args.kwargs["content"]
    assert await cog.repo.dispositivi(7) == []
    # il codice resta valido: si può riprovare
    assert await cog.repo.nome_dell_accoppiamento(dl.impronta_codice("ABCDEF")) == ("PC di casa", "windows")


async def test_conferma_con_troppi_dispositivi_non_collega(cog):
    for n in range(dl.MAX_DISPOSITIVI):
        await _aiuti.aggiungi_dispositivo(cog.repo, 7, f"{n:064x}", f"D{n}")
    await _accoppiamento(cog)
    i = _i()
    await cog.collega.callback(cog, i, "ABC-DEF")
    i2 = _i()
    await _vista(i)._conferma(i2)
    assert f"già {dl.MAX_DISPOSITIVI} dispositivi" in i2.response.edit_message.await_args.kwargs["content"]
    assert len(await cog.repo.dispositivi(7)) == dl.MAX_DISPOSITIVI and await _aiuti.utente_del_token(cog.repo, "a" * 64) is None


async def test_collega_a_mano_con_nome_avvisa_e_rispetta_il_tetto(cog, _senza_dm_e_con_limite_nuovo):
    i = _i()
    await cog.collega.callback(cog, i, "", "Portatile (lavoro)")
    assert "Portatile (lavoro)" in _testo(i) and re.search(r"dsk_\S{43}", _testo(i))
    _senza_dm_e_con_limite_nuovo.assert_awaited_once()
    assert _senza_dm_e_con_limite_nuovo.await_args.args[1:] == (7, "Portatile (lavoro)")
    i = _i()
    await cog.collega.callback(cog, i, "", "*brutto*")
    assert "da 1 a 40" in _testo(i)
    for n in range(dl.MAX_DISPOSITIVI - 1):
        await _aiuti.aggiungi_dispositivo(cog.repo, 7, f"{n:064x}", f"D{n}")
    i = _i()
    await cog.collega.callback(cog, i, "", "Sesto")
    assert f"già {dl.MAX_DISPOSITIVI} dispositivi" in _testo(i) and len(await cog.repo.dispositivi(7)) == dl.MAX_DISPOSITIVI


async def test_elenco_dispositivi_e_revoca_dal_menu(cog):
    i = _i()
    await cog.dispositivi.callback(cog, i)
    assert "Nessun dispositivo" in _testo(i)
    uno = await _aiuti.aggiungi_dispositivo(cog.repo, 7, "a" * 64, "PC di casa")
    due = await _aiuti.aggiungi_dispositivo(cog.repo, 7, "b" * 64, "Portatile", ("base", "staff"))
    await _aiuti.aggiungi_dispositivo(cog.repo, 8, "c" * 64, "Di un altro")
    i = _i()
    await cog.dispositivi.callback(cog, i)
    testo = _testo(i)
    assert "PC di casa" in testo and "Portatile" in testo and "azioni staff" in testo and "mai usato" in testo and "Di un altro" not in testo
    vista = _vista(i)
    menu = vista.children[0]
    assert sorted(o.value for o in menu.options) == sorted([str(uno), str(due)])
    i2 = _i()
    i2.data = {"values": [str(uno)]}
    await vista._revoca(i2)
    contenuto = i2.response.edit_message.await_args.kwargs["content"]
    assert "scollegato" in contenuto and "Portatile" in contenuto
    assert await _aiuti.utente_del_token(cog.repo, "a" * 64) is None and await _aiuti.utente_del_token(cog.repo, "b" * 64) == 7
    # il dispositivo di un altro non si scollega nemmeno forzando il valore
    altro = (await cog.repo.dispositivi(8))[0]["id"]
    i3 = _i()
    i3.data = {"values": [str(altro)]}
    await vista._revoca(i3)
    assert "non trovato" in i3.response.edit_message.await_args.kwargs["content"]
    assert await _aiuti.utente_del_token(cog.repo, "c" * 64) == 8


async def test_staff_si_accende_con_conferma_e_si_spegne_subito(cog):
    uno = await _aiuti.aggiungi_dispositivo(cog.repo, 7, "a" * 64, "PC di casa")
    i = _i()
    await cog.staff.callback(cog, i, str(uno), True)
    assert "PC di casa" in _testo(i) and "agire per te" in _testo(i)
    assert list((await cog.repo.token_valido("a" * 64))["ambiti"]) == ["base"]  # senza conferma non cambia
    i2 = _i()
    await _vista(i)._annulla(i2)
    assert list((await cog.repo.token_valido("a" * 64))["ambiti"]) == ["base"]
    i3 = _i()
    await _vista(i)._conferma(i3)
    assert "Staff acceso" in i3.response.edit_message.await_args.kwargs["content"]
    assert list((await cog.repo.token_valido("a" * 64))["ambiti"]) == ["base", "staff"]
    i4 = _i()
    await cog.staff.callback(cog, i4, str(uno), False)
    assert "Staff spento" in _testo(i4) and list((await cog.repo.token_valido("a" * 64))["ambiti"]) == ["base"]


async def test_staff_su_un_dispositivo_non_tuo_o_inventato(cog):
    altro = await _aiuti.aggiungi_dispositivo(cog.repo, 8, "c" * 64, "Altrui")
    for valore in (str(altro), "999999", "x"):
        i = _i()
        await cog.staff.callback(cog, i, valore, True)
        assert "non trovato" in _testo(i) and "view" not in i.response.send_message.await_args.kwargs
    assert list((await cog.repo.token_valido("c" * 64))["ambiti"]) == ["base"]


async def test_autocompletamento_dei_dispositivi(cog):
    await _aiuti.aggiungi_dispositivo(cog.repo, 7, "a" * 64, "PC di casa")
    await _aiuti.aggiungi_dispositivo(cog.repo, 7, "b" * 64, "Portatile")
    await _aiuti.aggiungi_dispositivo(cog.repo, 8, "c" * 64, "Portale altrui")
    scelte = await cog._scegli_dispositivo(_i(), "port")
    assert [s.name for s in scelte] == ["Portatile"]
    assert len(await cog._scegli_dispositivo(_i(), "")) == 2


async def test_stato_mostra_quanti_dispositivi(cog):
    await _aiuti.aggiungi_dispositivo(cog.repo, 7, "a" * 64, "PC")
    i = _i()
    await cog.stato.callback(cog, i)
    assert "Dispositivi collegati: 1" in _testo(i)
