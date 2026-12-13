"""
tests/test_tornei_flusso_consenso.py
====================================
Consenso all'AC entro T-10 (D197, voce 2 di TR1): il giro del bot esclude chi non ha accettato o ha rifiutato, con la sua squadra;
una volta sola; non è un ban; avviso al giocatore e allo staff.
"""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from core import iyokai_ac_servizio as S
from core import tornei_flusso_servizio as F
from core.iyokai_ac_logic import MODULO_ANTICHEAT, MODULO_TORNEI, ErroreAC
from tests.test_ac_registrazioni import G, ORG
from tests.test_ac_spazio import repo  # noqa: F401 - fixture

A, B, C, D, E = 501, 502, 503, 504, 505
INIZIO = datetime(2026, 12, 20, 18, 0, tzinfo=timezone.utc)


@pytest.fixture
def flusso(repo, monkeypatch):  # noqa: F811
    monkeypatch.setattr(F, "repo", repo)
    monkeypatch.setenv("AC_MODULO_DISPONIBILE", "1")
    return repo


async def _torneo(repo_, ac=True, giocatori=(A, B, C, D, E)):
    t = await S.crea_torneo(G, ORG, "Coppa", "CS2")
    await S.imposta_stato(t["id"], G, "aperto")
    for g in giocatori:
        await S.iscrivi(t["id"], G, g)
    await repo_._pool.execute("UPDATE tornei SET ac_richiesto = $2, inizio_previsto = $3 WHERE id = $1", t["id"], ac, INIZIO)
    return await repo_.torneo(t["id"])


async def _accetta(repo_, t, utente, modulo=MODULO_ANTICHEAT):
    """Il consenso come lo dà il Desktop (stessa funzione): in un torneo con l'AC vale fino alla fine."""
    await S.accetta_consenso(utente, t["id"], t["versione_informativa"], False, G, modulo=modulo, durata_minuti=180)


async def test_prima_di_t_meno_10_non_succede_niente(flusso):
    t = await _torneo(flusso)
    assert await F.giro_consenso(INIZIO - timedelta(minutes=10, seconds=1)) == []
    assert (await flusso.torneo(t["id"]))["consenso_controllato_il"] is None
    assert await flusso.conta_iscritti(t["id"]) == 5


async def test_esce_chi_non_ha_accettato_o_ha_rifiutato_e_una_volta_sola(flusso):
    t = await _torneo(flusso)
    await _accetta(flusso, t, A)
    await _accetta(flusso, t, B)
    assert await S.revoca_consenso(B, t["id"], MODULO_ANTICHEAT)  # B ha rifiutato
    await _accetta(flusso, t, D)
    await _accetta(flusso, t, E, MODULO_TORNEI)  # il solo modulo «tornei» non è l'AC
    esiti = await F.giro_consenso(INIZIO - timedelta(minutes=10))
    assert len(esiti) == 1 and esiti[0]["torneo"]["id"] == t["id"]
    assert {e["user_id"] for e in esiti[0]["esclusi"]} == {B, C, E}
    assert sorted(await flusso.iscritti(t["id"])) == [A, D]
    assert {r["user_id"]: r["motivo"] for r in await flusso.esclusi(t["id"])} == {B: "rifiuto_ac", C: "rifiuto_ac", E: "rifiuto_ac"}
    assert (await flusso.torneo(t["id"]))["consenso_controllato_il"] is not None
    assert await F.giro_consenso(INIZIO) == []  # una volta sola


async def test_esce_anche_la_squadra(flusso):
    t = await _torneo(flusso)
    for u in (A, B, D, E):
        await _accetta(flusso, t, u)
    m = await S.crea_match(t["id"], G, "Duo", [A, B, C, D], {A: 1, B: 1, C: 2, D: 2})
    esiti = await F.giro_consenso(INIZIO)
    per = {e["user_id"]: e["squadra_di"] for e in esiti[0]["esclusi"]}
    assert per == {C: None, D: C}  # D esce per la squadra di C
    assert await flusso.giocatori_match(m["id"]) == [A, B]
    assert sorted(await flusso.iscritti(t["id"])) == [A, B, E]


async def test_i_match_finiti_non_si_toccano(flusso):
    t = await _torneo(flusso, giocatori=(A, B))
    await _accetta(flusso, t, A)
    m = await S.crea_match(t["id"], G, "Vecchio", [A, B], {A: 1, B: 2})
    await flusso.cambia_stato_match(m["id"], "programmato", "annullato")
    await F.giro_consenso(INIZIO)
    assert await flusso.giocatori_match(m["id"]) == [A, B]


async def test_torneo_senza_ac_o_non_aperto_o_senza_inizio_non_si_controlla(flusso):
    senza = await _torneo(flusso, ac=False)
    chiuso = await _torneo(flusso)
    await flusso.imposta_stato_torneo(chiuso["id"], "chiuso")
    senza_inizio = await _torneo(flusso)
    await flusso._pool.execute("UPDATE tornei SET inizio_previsto = NULL WHERE id = $1", senza_inizio["id"])
    assert await F.giro_consenso(INIZIO) == []
    assert await flusso.conta_iscritti(senza["id"]) == 5 and await flusso.conta_iscritti(chiuso["id"]) == 5


async def test_il_consenso_di_un_torneo_con_l_ac_dura_fino_alla_fine(flusso):
    t = await _torneo(flusso, giocatori=(A,))
    await _accetta(flusso, t, A)
    scade = (await flusso.ultimo_consenso(A, t["id"], MODULO_ANTICHEAT))["scade_il"]
    assert scade >= INIZIO + timedelta(hours=12)  # data una settimana prima, con «180 minuti» scelti dalla persona
    senza = await _torneo(flusso, ac=False, giocatori=(B,))
    await _accetta(flusso, senza, B, MODULO_TORNEI)
    assert (await flusso.ultimo_consenso(B, senza["id"], MODULO_TORNEI))["durata_minuti"] == 180


async def test_un_consenso_scaduto_non_vale(flusso):
    t = await _torneo(flusso, giocatori=(A, B))
    await _accetta(flusso, t, A)
    await flusso._pool.execute("UPDATE ac_consensi SET scade_il = $1 WHERE user_id = $2", INIZIO - timedelta(hours=1), A)
    await _accetta(flusso, t, B)
    esiti = await F.giro_consenso(INIZIO)
    assert [e["user_id"] for e in esiti[0]["esclusi"]] == [A]


async def test_chi_e_uscito_non_si_iscrive_di_nuovo_ma_non_e_bannato(flusso):
    t = await _torneo(flusso, giocatori=(A, B))
    await _accetta(flusso, t, A)
    await F.giro_consenso(INIZIO)
    with pytest.raises(ErroreAC) as e:
        await S.iscrivi(t["id"], G, B)
    assert e.value.chiave == "ac_escluso"
    altro = await S.crea_torneo(G, ORG, "Altra", "CS2")  # un altro torneo è libero: nessun ban
    await S.imposta_stato(altro["id"], G, "aperto")
    assert await S.iscrivi(altro["id"], G, B) is True


async def test_consenso_dal_comando_da_anche_il_modulo_anticheat(flusso):
    t = await _torneo(flusso, giocatori=(A,))
    await F.accetta_per_torneo(A, t["id"], t["versione_informativa"], False, G)
    assert (await flusso.ultimo_consenso(A, t["id"], MODULO_ANTICHEAT))["azione"] == "accetta"
    assert (await flusso.ultimo_consenso(A, t["id"], MODULO_TORNEI))["azione"] == "accetta"
    senza = await _torneo(flusso, ac=False, giocatori=(B,))
    await F.accetta_per_torneo(B, senza["id"], senza["versione_informativa"], False, G)
    assert await flusso.ultimo_consenso(B, senza["id"], MODULO_ANTICHEAT) is None


async def test_senza_il_modulo_disponibile_nessun_consenso_scritto(flusso, monkeypatch):
    monkeypatch.setenv("AC_MODULO_DISPONIBILE", "0")
    t = await _torneo(flusso, giocatori=(A,))
    with pytest.raises(ErroreAC) as e:
        await F.accetta_per_torneo(A, t["id"], t["versione_informativa"], False, G)
    assert e.value.chiave == "ac_modulo_non_disponibile"
    assert await flusso.ultimo_consenso(A, t["id"], MODULO_TORNEI) is None


async def test_avvisi_al_giocatore_e_allo_staff(flusso):
    t = await _torneo(flusso, giocatori=(A, B))
    await flusso.imposta_canale_staff(t["id"], 777)
    t = await flusso.torneo(t["id"])
    await _accetta(flusso, t, A)
    esiti = await F.giro_consenso(INIZIO)
    utente = SimpleNamespace(send=AsyncMock())
    canale = SimpleNamespace(send=AsyncMock())
    bot = SimpleNamespace(fetch_user=AsyncMock(return_value=utente), get_channel=lambda c: canale if c == 777 else None)
    await F.notifica_esclusioni(bot, esiti)
    bot.fetch_user.assert_awaited_once_with(B)
    assert "anticheat" in utente.send.await_args.args[0].lower() and "Coppa" in utente.send.await_args.args[0]
    embed = canale.send.await_args.kwargs["embed"]
    assert str(B) in embed.description and "anticheat" in embed.description.lower()


async def test_un_dm_chiuso_non_ferma_gli_altri_avvisi(flusso):
    t = await _torneo(flusso, giocatori=(A, B))
    await flusso.imposta_canale_staff(t["id"], 777)
    esiti = await F.giro_consenso(INIZIO)
    canale = SimpleNamespace(send=AsyncMock())
    bot = SimpleNamespace(fetch_user=AsyncMock(side_effect=RuntimeError("dm chiusi")), get_channel=lambda c: canale)
    await F.notifica_esclusioni(bot, esiti)
    canale.send.assert_awaited_once()


async def test_manomissione_esclude_giocatore_e_squadra_con_il_suo_motivo(flusso):
    t = await _torneo(flusso)
    await S.crea_match(t["id"], G, "Duo", [A, B, C, D], {A: 1, B: 1, C: 2, D: 2})
    esito = await F.escludi_per_manomissione(t["id"], A)
    assert esito["motivo"] == "manomissione_ac" and {e["user_id"]: e["squadra_di"] for e in esito["esclusi"]} == {A: None, B: A}
    assert {r["user_id"]: r["motivo"] for r in await flusso.esclusi(t["id"])} == {A: "manomissione_ac", B: "manomissione_ac"}
    assert sorted(await flusso.iscritti(t["id"])) == [C, D, E]
    assert await F.escludi_per_manomissione(t["id"], A) is None  # già fuori
    senza = await _torneo(flusso, ac=False)
    assert await F.escludi_per_manomissione(senza["id"], A) is None  # il torneo non ha l'AC


async def test_avviso_di_manomissione_allo_staff_con_utente_e_squadra(flusso):
    t = await _torneo(flusso, giocatori=(A, B))
    await flusso.imposta_canale_staff(t["id"], 777)
    await S.crea_match(t["id"], G, "Duo", [A, B], {A: 1, B: 1})
    esito = await F.escludi_per_manomissione(t["id"], A)
    utente, canale = SimpleNamespace(send=AsyncMock()), SimpleNamespace(send=AsyncMock())
    bot = SimpleNamespace(fetch_user=AsyncMock(return_value=utente), get_channel=lambda c: canale)
    await F.notifica_esclusioni(bot, [esito])
    assert utente.send.await_count == 2 and "manomissione" in utente.send.await_args.args[0].lower()
    corpo = canale.send.await_args.kwargs["embed"].description
    assert str(A) in corpo and str(B) in corpo and "manomissione" in corpo.lower()


async def test_aggancio_al_controllo_di_ac5(flusso, monkeypatch):
    import sys
    t = await _torneo(flusso, giocatori=(A, B))
    bot = SimpleNamespace(fetch_user=AsyncMock(return_value=SimpleNamespace(send=AsyncMock())), get_channel=lambda c: None)
    monkeypatch.setitem(sys.modules, "core.ac_controllo", None)  # il modulo di AC5 non c'è: niente da fare
    assert await F.controlla_manomissione(bot, t["id"], A, {}) is False
    finto = SimpleNamespace(esito_manomissione=lambda rapporto: rapporto.get("alterato", False))
    monkeypatch.setitem(sys.modules, "core.ac_controllo", finto)
    import core
    monkeypatch.setattr(core, "ac_controllo", finto, raising=False)
    assert await F.controlla_manomissione(bot, t["id"], A, {"alterato": False}) is False
    assert await flusso.esclusi(t["id"]) == []
    assert await F.controlla_manomissione(bot, t["id"], A, {"alterato": True}) is True
    assert [r["user_id"] for r in await flusso.esclusi(t["id"])] == [A]


async def test_copia_trovata_solo_avviso_nessuna_esclusione(flusso):
    t = await _torneo(flusso, giocatori=(A,))
    await flusso.imposta_canale_staff(t["id"], 777)
    canale = SimpleNamespace(send=AsyncMock())
    assert await F.avvisa_copia_trovata(SimpleNamespace(get_channel=lambda c: canale), t["id"], A, 3) is True
    assert str(A) in canale.send.await_args.kwargs["embed"].description
    assert await flusso.esclusi(t["id"]) == [] and await flusso.conta_iscritti(t["id"]) == 1
