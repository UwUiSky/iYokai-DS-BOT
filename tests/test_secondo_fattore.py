"""
tests/test_secondo_fattore.py
=============================
Blocco A, voce 12: eval, shell, cog load e aggiornamento a caldo vogliono un codice TOTP (core/base/secondo_fattore.py).
Senza segreto si rifiutano (solo da console); un codice vale una volta sola.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

import cogs.utility.owner_premium as owner
import core.database as database_module
from core import owner_totp
from core import secondo_fattore as sf
from tests.support.discord_fakes import fake_interaction

SEGRETO = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"  # "12345678901234567890" in base32: il segreto di prova della RFC 6238


@pytest.fixture(autouse=True)
def _pool(monkeypatch, clean_db):
    monkeypatch.setattr(database_module.db, "_pool", clean_db)
    monkeypatch.setattr(owner_totp, "_aperto_fino", 0.0)


def _dall_owner():
    return fake_interaction(user=SimpleNamespace(id=5))


def _prova(codice, adesso, stato=None, segreto=SEGRETO) -> bool:
    return sf.valuta(segreto, codice, adesso, stato if stato is not None else sf.Stato()).ok


def test_vettore_della_rfc_6238():
    # RFC 6238, appendice B (SHA-1): a 59 secondi il codice a 8 cifre è 94287082, quindi a 6 cifre 287082.
    assert sf.codice_al_passo(SEGRETO, 59 // 30) == "287082"
    assert sf.codice_al_passo(SEGRETO, 1111111109 // 30) == "081804"


def test_un_codice_giusto_vale_una_volta_sola():
    stato = sf.Stato()
    assert _prova("287082", 59, stato) is True
    assert _prova("287082", 59, stato) is False  # replay
    assert _prova("287082", 70, stato) is False  # stesso passo, ancora no


def test_codici_storti_segreti_storti():
    for codice in (None, "", "12345", "1234567", "abcdef", "２８７０８２", " 28708 "):
        assert _prova(codice, 59) is False
    assert _prova("287082", 59, segreto="") is False
    assert _prova("287082", 59, segreto="corto") is False
    assert _prova("287082", 59, segreto="!!!!!!!!!!!!!!!!!!!!") is False
    assert _prova("000000", 59) is False


def test_si_accetta_il_passo_accanto_ma_non_uno_lontano():
    assert _prova(sf.codice_al_passo(SEGRETO, 100), 100 * 30 + 31) is True  # un passo dopo
    assert _prova(sf.codice_al_passo(SEGRETO, 200), 205 * 30) is False


async def test_codice_usato_e_blocco_restano_dopo_un_riavvio():
    adesso = 1_800_000_000.0
    giusto = sf.codice_al_passo(SEGRETO, int(adesso // 30))
    assert (await sf.verifica(SEGRETO, giusto, adesso=adesso)).ok
    # «riavvio»: non c'è stato in memoria, si rilegge dal database
    assert not (await sf.verifica(SEGRETO, giusto, adesso=adesso)).ok
    esiti = [await sf.verifica(SEGRETO, "000000", adesso=adesso) for _ in range(sf.MAX_ERRORI - 1)]
    assert not any(e.ok for e in esiti) and esiti[-1].appena_bloccato  # il replay contava come errore
    dopo = adesso + 60
    assert not (await sf.verifica(SEGRETO, sf.codice_al_passo(SEGRETO, int(dopo // 30)), adesso=dopo)).ok


async def test_al_blocco_parte_il_dm_all_owner(monkeypatch):
    monkeypatch.setattr(owner_totp, "config", SimpleNamespace(OWNER_TOTP_SECRET=SEGRETO, OWNER_ID=5))
    avviso = AsyncMock()
    monkeypatch.setattr(owner_totp, "avvisa_owner_chiave", avviso)
    for _ in range(sf.MAX_ERRORI + 2):
        await owner_totp.richiedi(_dall_owner(), "000000")
    avviso.assert_awaited_once()


async def test_senza_database_si_rifiuta(monkeypatch):
    monkeypatch.setattr(owner_totp, "config", SimpleNamespace(OWNER_TOTP_SECRET=SEGRETO, OWNER_ID=5))
    monkeypatch.setattr(owner_totp.secondo_fattore, "verifica", AsyncMock(side_effect=OSError("db giù")))
    i = _dall_owner()
    assert await owner_totp.richiedi(i, "287082") is False
    i.response.send_message.assert_awaited_once()


def _cog():
    return owner.OwnerPremiumCog(SimpleNamespace(user=SimpleNamespace(id=1)))


async def test_senza_segreto_i_comandi_pericolosi_si_rifiutano(monkeypatch):
    monkeypatch.setattr(owner_totp, "config", SimpleNamespace(OWNER_TOTP_SECRET="", OWNER_ID=5))
    i = _dall_owner()
    assert await owner._richiedi_secondo_fattore(i, "287082") is False
    assert "console" in i.response.send_message.call_args.args[0]


async def test_il_codice_sbagliato_si_rifiuta_e_quello_giusto_passa(monkeypatch):
    monkeypatch.setattr(owner_totp, "config", SimpleNamespace(OWNER_TOTP_SECRET=SEGRETO, OWNER_ID=5))
    monkeypatch.setattr(sf.time, "time", lambda: 59)
    i = _dall_owner()
    assert await owner._richiedi_secondo_fattore(i, None) is False
    assert await owner._richiedi_secondo_fattore(i, "000000") is False
    assert await owner._richiedi_secondo_fattore(_dall_owner(), "287082") is True
    assert await owner._richiedi_secondo_fattore(_dall_owner(), "287082") is False  # già usato


@pytest.mark.parametrize("comando,argomenti", [
    ("eval_code", ("1+1",)), ("shell_command", ("echo ciao",)), ("owner_cog_load", ("cogs.qualcosa",)),
])
async def test_eval_shell_e_load_non_partono_senza_il_codice(monkeypatch, comando, argomenti):
    monkeypatch.setattr(owner_totp, "config", SimpleNamespace(OWNER_TOTP_SECRET=SEGRETO, OWNER_ID=5))
    monkeypatch.setattr(owner, "config", SimpleNamespace(OWNER_ID=5, ENABLE_EVAL=True))
    monkeypatch.setattr(owner, "_is_owner", lambda i: True)
    cog = _cog()
    cog.bot.load_extension = AsyncMock()
    i = _dall_owner()
    await getattr(cog, comando).callback(cog, i, *argomenti)  # nessun codice
    cog.bot.load_extension.assert_not_awaited()
    assert "view" not in i.response.send_message.call_args.kwargs  # nessuna conferma di esecuzione


async def test_il_hot_patch_non_parte_senza_il_codice(monkeypatch):
    monkeypatch.setattr(owner_totp, "config", SimpleNamespace(OWNER_TOTP_SECRET=SEGRETO, OWNER_ID=5))
    monkeypatch.setattr(owner, "config", SimpleNamespace(OWNER_ID=5, ENABLE_HOT_PATCH=True))
    cog = _cog()
    i = fake_interaction(user=SimpleNamespace(id=5))
    i.response.defer = AsyncMock()
    await cog._aggiorna_a_caldo(i, None, "main", None, None)
    i.response.defer.assert_not_awaited()  # si è fermato prima di scaricare qualsiasi cosa
    assert i.response.send_message.await_count == 1


def test_dopo_cinque_codici_sbagliati_si_blocca_anche_quello_giusto():
    adesso = 1_800_000_000.0
    stato = sf.Stato()
    giusto = sf.codice_al_passo(SEGRETO, int(adesso // 30))
    sbagliato = "000000" if giusto != "000000" else "111111"
    for _ in range(sf.MAX_ERRORI):
        assert not _prova(sbagliato, adesso, stato)
    assert stato.bloccato_fino > adesso
    assert not _prova(giusto, adesso, stato)  # bloccato: anche il giusto no
    dopo = adesso + sf.BLOCCO_SECONDI + 1
    assert _prova(sf.codice_al_passo(SEGRETO, int(dopo // 30)), dopo, stato)


def test_un_codice_giusto_azzera_gli_errori():
    adesso = 1_800_000_000.0
    stato = sf.Stato()
    for _ in range(sf.MAX_ERRORI - 1):
        _prova("000001", adesso, stato)
    assert _prova(sf.codice_al_passo(SEGRETO, int(adesso // 30)), adesso, stato)
    assert stato.errori == 0 and stato.bloccato_fino == 0


async def test_un_estraneo_e_respinto_prima_del_codice(monkeypatch):
    """Altrimenti cinque codici a caso di chiunque bloccherebbero l'owner."""
    verifica = AsyncMock()
    monkeypatch.setattr(sf, "verifica", verifica)
    monkeypatch.setattr(owner_totp, "config", SimpleNamespace(OWNER_TOTP_SECRET=SEGRETO, OWNER_ID=1))
    ix = fake_interaction(user=SimpleNamespace(id=2))
    assert await owner_totp.richiedi(ix, "123456") is False
    assert await owner_totp.richiedi(ix, None, leggero=True) is False
    verifica.assert_not_awaited()


async def test_un_codice_apre_per_dieci_minuti_solo_i_comandi_leggeri(monkeypatch):
    ora = [1000.0]
    monkeypatch.setattr(owner_totp.time, "monotonic", lambda: ora[0])
    monkeypatch.setattr(owner_totp, "config", SimpleNamespace(OWNER_TOTP_SECRET=SEGRETO, OWNER_ID=1))
    monkeypatch.setattr(sf, "verifica", AsyncMock(side_effect=lambda _s, codice: sf.Esito(codice == "111111")))

    async def chiede(codice, **extra):
        return await owner_totp.richiedi(fake_interaction(user=SimpleNamespace(id=1)), codice, **extra)

    assert await chiede(None, leggero=True) is False  # mai aperto da solo
    assert await chiede("111111") is True
    assert await chiede(None, leggero=True) is True
    assert await chiede(None) is False  # i comandi pesanti vogliono sempre il loro codice
    assert await chiede("222222", leggero=True) is False  # un codice scritto si controlla sempre
    ora[0] += owner_totp.SECONDI_APERTO + 1
    assert await chiede(None, leggero=True) is False


async def test_il_pannello_usa_lo_stesso_codice_dei_comandi(monkeypatch):
    """Un codice usato sul pannello non vale più nei comandi, e senza segreto il pannello non apre mai."""
    import time

    from core import panel_bridge

    finto = SimpleNamespace(OWNER_TOTP_SECRET=SEGRETO, OWNER_ID=5)
    monkeypatch.setattr(owner_totp, "config", finto)
    monkeypatch.setattr(panel_bridge, "config", finto)
    giusto = sf.codice_al_passo(SEGRETO, int(time.time() // 30))
    assert not await panel_bridge.codice_owner_giusto(None, "")
    assert await panel_bridge.codice_owner_giusto(None, giusto)
    assert not await owner_totp.richiedi(_dall_owner(), giusto)
    finto.OWNER_TOTP_SECRET = ""
    assert not panel_bridge.codice_owner_configurato() and not await panel_bridge.codice_owner_giusto(None, giusto)
