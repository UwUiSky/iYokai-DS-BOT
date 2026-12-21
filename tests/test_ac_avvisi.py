"""
tests/test_ac_avvisi.py
=======================
Avvisi del rischio di iYokai AC (D164, D190 §8): un rapporto sopra la soglia crea un avviso nello storico del giocatore con i
segnali leggibili, uno solo per salto di livello; «alto» avvisa anche l'owner, che decide; MAI un ban automatico e il punteggio
non esce mai verso il giocatore.
"""

import re
from pathlib import Path

import pytest

from core import ac_rischio_logic as K
from core import avvisi_giocatore
from core import iyokai_ac_api as api_ac
from core import iyokai_ac_servizio as S
from tests.support.ac_firma_finta import firmato
from tests.test_desktop_api import ME
from tests.test_ac_rapporto import _abi2
from tests.test_ac_rischio import _pulito
from tests.test_iyokai_ac_api import G, _consenso, _match_in_corso, _post, ac, mondo  # noqa: F401


def test_da_avvisare_solo_quando_il_livello_sale():
    assert not K.da_avvisare("ok", None) and not K.da_avvisare("ok", "avviso")
    assert K.da_avvisare("avviso", None) and K.da_avvisare("avviso", "ok")
    assert not K.da_avvisare("avviso", "avviso") and not K.da_avvisare("avviso", "alto")
    assert K.da_avvisare("alto", "avviso") and not K.da_avvisare("alto", "alto")


def test_i_segnali_leggibili_hanno_un_tetto():
    s = [{"nome": f"segnale_{i}", "peso": 9} for i in range(10)]
    testo = K.segnali_leggibili(s, 3)
    assert testo == "segnale 0 (9), segnale 1 (9), segnale 2 (9), +7"
    assert K.segnali_leggibili([]) == ""


def test_nessun_modulo_ac_del_server_banna():
    radice = Path(__file__).resolve().parents[1] / "core" / "anticheat"
    for nome in ("ac_rischio_logic.py", "ac_rapporto_logic.py", "iyokai_ac_servizio.py", "iyokai_ac_api.py"):
        sorgente = (radice / nome).read_text(encoding="utf-8")
        assert not re.search(r"\.ban\(|propagate_ban|applica_ban|ban_rete\.conferma|timeout\(", sorgente), nome


@pytest.fixture
def storico(monkeypatch):
    scritte = []

    async def registra(guild_id, user_id, fonte, dettaglio, *, bot_id, lingua="it"):
        scritte.append((guild_id, user_id, fonte, dettaglio))
        return len(scritte)

    monkeypatch.setattr(avvisi_giocatore, "registra", registra)
    return scritte


async def _pronto_ac(ac):  # noqa: F811
    await _consenso(ac)
    m = await _match_in_corso(ac)
    await S.inizia_match(m["id"], G)
    return m


async def test_un_rapporto_pulito_non_avvisa_nessuno(ac, storico):  # noqa: F811
    m = await _pronto_ac(ac)
    r = await _post(ac, "/api/ac/rapporto", await firmato(m["id"], _pulito(), utente=ME))
    assert r.status == 200 and storico == [] and ac.avvisi == []


async def test_il_livello_avviso_scrive_nello_storico_e_non_disturba_l_owner(ac, storico):  # noqa: F811
    m = await _pronto_ac(ac)
    rapp = _pulito()
    rapp["segnali"] = ["tentativi_sul_processo_ac", "test_signing_attivo"]  # 60: da controllare
    r = await _post(ac, "/api/ac/rapporto", await firmato(m["id"], rapp, utente=ME))
    corpo = await r.json()
    assert r.status == 200 and "rischio" not in corpo and "punteggio" not in str(corpo)  # il giocatore non vede il punteggio
    assert len(storico) == 1 and storico[0][2] == avvisi_giocatore.FONTE_AC and storico[0][0] == G
    assert "60/100" in storico[0][3] and "Tentativi di aprire il programma AC" in storico[0][3] and "nessuna sanzione automatica" in storico[0][3]
    assert ac.avvisi == []
    r = await _post(ac, "/api/ac/rapporto", await firmato(m["id"], rapp, utente=ME))  # lo stesso livello: niente avviso doppio
    assert r.status == 200 and len(storico) == 1


async def test_il_livello_alto_avvisa_anche_l_owner_senza_nessun_ban(ac, storico):  # noqa: F811
    m = await _pronto_ac(ac)
    rapp = _pulito()
    rapp["segnali"] = ["sonda_scrittura_accettata", "dispositivo_dma_noto"]  # 100
    await _post(ac, "/api/ac/rapporto", await firmato(m["id"], rapp, utente=ME))
    assert len(storico) == 1 and len(ac.avvisi) == 1
    assert "100/100" in ac.avvisi[0] and "Nessun ban automatico" in ac.avvisi[0] and "/owner system ban-rete" in ac.avvisi[0]
    await _post(ac, "/api/ac/rapporto", await firmato(m["id"], rapp, utente=ME))
    assert len(storico) == 1 and len(ac.avvisi) == 1  # già «alto»: una volta sola


async def test_la_salita_da_avviso_ad_alto_avvisa_di_nuovo(ac, storico):  # noqa: F811
    m = await _pronto_ac(ac)
    rapp = _pulito()
    rapp["segnali"] = ["tentativi_sul_processo_ac", "test_signing_attivo"]
    await _post(ac, "/api/ac/rapporto", await firmato(m["id"], rapp, utente=ME))
    rapp["segnali"] += ["dispositivo_dma_noto"]
    await _post(ac, "/api/ac/rapporto", await firmato(m["id"], rapp, utente=ME))
    assert len(storico) == 2 and len(ac.avvisi) == 1


async def test_un_errore_nello_storico_non_ferma_la_risposta(ac, monkeypatch):  # noqa: F811
    async def rotto(*a, **k):
        raise RuntimeError("database giù")

    monkeypatch.setattr(avvisi_giocatore, "registra", rotto)
    m = await _pronto_ac(ac)
    rapp = _pulito()
    rapp["segnali"] = ["dispositivo_dma_noto", "sonda_scrittura_accettata"]
    r = await _post(ac, "/api/ac/rapporto", await firmato(m["id"], rapp, utente=ME))
    assert r.status == 200 and len(ac.avvisi) == 1


# ------------------------------------------------------------------ testi dei segnali per lo staff (chiavi ac_segnale_*)
def test_ogni_segnale_ha_un_testo_breve_in_tutte_le_lingue():
    import json

    radice = Path(__file__).resolve().parents[1] / "locales"
    nomi = set(K.SEGNALI) | {"rapporto_non_firmato"}
    for lingua in sorted(p.name for p in radice.iterdir() if (p / "testi.json").exists()):
        testi = json.loads((radice / lingua / "testi.json").read_text(encoding="utf-8"))
        for nome in nomi:
            frase = testi.get(f"ac_segnale_{nome}")
            assert isinstance(frase, str) and 3 <= len(frase) <= 80, (lingua, nome)
            assert "{" not in frase and "`" not in frase and "ac_segnale" not in frase, (lingua, nome)
        extra = {k for k in testi if k.startswith("ac_segnale_")} - {f"ac_segnale_{n}" for n in nomi}
        assert not extra, (lingua, sorted(extra))  # un testo senza segnale è un residuo


def test_i_segnali_leggibili_usano_la_frase_della_lingua():
    s = [{"nome": "tpm_assente", "peso": 5}, {"nome": "smram_aperta", "peso": 45}]
    assert K.segnali_leggibili(s, testo=lambda n: n.upper()) == "TPM_ASSENTE (5), SMRAM_APERTA (45)"
    assert K.segnali_leggibili(s) == "tpm assente (5), smram aperta (45)"


async def test_l_avviso_dello_staff_nomina_i_segnali_nella_sua_lingua(ac, storico):  # noqa: F811
    m = await _pronto_ac(ac)
    rapp = _abi2()
    rapp["segnali"] = ["dispositivo_dma_noto"]
    await _post(ac, "/api/ac/rapporto", await firmato(m["id"], rapp, utente=ME))
    assert storico and "Dispositivo DMA noto" in storico[0][3] and "dispositivo dma noto" not in storico[0][3]


async def test_l_avviso_va_anche_al_canale_dello_staff_del_torneo(ac, storico, monkeypatch):  # noqa: F811
    arrivati = []

    async def staff(bot, torneo, titolo, testo):
        arrivati.append((torneo["id"], torneo["canale_staff_id"], titolo, testo))
        return True

    monkeypatch.setattr(S, "avvisa_staff_torneo", staff)
    await S.imposta_canale_staff(ac.t["id"], G, 777)
    m = await _pronto_ac(ac)
    rapp = _pulito()
    rapp["segnali"] = ["tentativi_sul_processo_ac", "test_signing_attivo"]
    rapp["sonde_accese"] = True                        # il PC è nel torneo come si deve (D210): nessun avviso sullo stato
    rapp.setdefault("copertura", {})["torneo_aperto"] = True
    await _post(ac, "/api/ac/rapporto", await firmato(m["id"], rapp, utente=ME))
    assert len(arrivati) == 1 and arrivati[0][:2] == (ac.t["id"], 777) and "60/100" in arrivati[0][3] and str(ME) in arrivati[0][2]


async def test_il_canale_dello_staff_riceve_un_embed_troncato_senza_menzioni():
    from unittest.mock import AsyncMock, MagicMock

    canale = MagicMock()
    canale.send = AsyncMock()
    bot = MagicMock()
    bot.get_channel.return_value = canale
    assert await S.avvisa_staff_torneo(bot, {"canale_staff_id": 5}, "T" * 999, "x" * 5000) is True
    kw = canale.send.await_args.kwargs
    assert len(kw["embed"].title) <= 256 and len(kw["embed"].description) <= 1500
    assert kw["allowed_mentions"].everyone is False and kw["allowed_mentions"].users is False and kw["allowed_mentions"].roles is False
    # senza canale, canale sparito o invio fallito: nessun errore
    assert await S.avvisa_staff_torneo(bot, {"canale_staff_id": None}, "t", "x") is False
    bot.get_channel.return_value = None
    assert await S.avvisa_staff_torneo(bot, {"canale_staff_id": 5}, "t", "x") is False
    bot.get_channel.return_value = canale
    canale.send.side_effect = RuntimeError("no")
    assert await S.avvisa_staff_torneo(bot, {"canale_staff_id": 5}, "t", "x") is False
