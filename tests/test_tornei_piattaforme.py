"""
tests/test_tornei_piattaforme.py
================================
Piattaforma del giocatore nei tornei (D202): dichiarata all'iscrizione fra quelle ammesse; l'anticheat (consenso, pacchetto, giro T-10, manomissione)
vale solo per chi dichiara PC; lo staff vede «senza AC · piattaforma» e i tipi di account collegati; correzione a mano con storico.
Funzioni coperte: SPEC D.17 (#179, D202)
"""

import json
from datetime import timedelta
from pathlib import Path

import pytest

from core import ac_build_servizio as B_
from core import iyokai_ac_servizio as S
from core import tornei_flusso_servizio as F
from core import tornei_piattaforme_logic as P
from core.iyokai_ac_logic import ErroreAC
from tests.test_ac_registrazioni import G, ORG
from tests.test_tornei_flusso_consenso import A, B, C, INIZIO, _accetta, _torneo
from tests.test_tornei_flusso_consenso import flusso  # noqa: F401 - fixture
from tests.test_ac_spazio import repo  # noqa: F401 - fixture

STAFF = 900
TUTTE = ["pc", "playstation", "xbox", "switch", "mobile"]


async def _crossplay(flusso, giocatori=()):  # noqa: F811
    t = await _torneo(flusso, giocatori=())
    await S.imposta_piattaforme(t["id"], G, TUTTE)
    for utente, piattaforma in giocatori:
        await S.iscrivi(t["id"], G, utente, piattaforma=piattaforma)
    return await flusso.torneo(t["id"])


def test_la_logica_delle_piattaforme():
    assert P.normalizza(" PC ") == "pc" and P.normalizza("ps5") is None and P.normalizza(3) is None
    assert P.normalizza_elenco(["xbox", "pc", "xbox"]) == ["pc", "xbox"]
    for male in ([], ["pc", "ps5"], "pc", None):
        with pytest.raises(ErroreAC):
            P.normalizza_elenco(male)
    assert P.scegli(None, ["xbox"]) == "xbox" and P.scegli("xbox", ["pc", "xbox"]) == "xbox"
    with pytest.raises(ErroreAC) as e:
        P.scegli(None, ["pc", "xbox"])
    assert e.value.chiave == "ac_piattaforma_richiesta"
    with pytest.raises(ErroreAC) as e:
        P.scegli("switch", ["pc"])
    assert e.value.chiave == "ac_piattaforma_non_ammessa"
    with pytest.raises(ErroreAC) as e:
        P.scegli("ps5", ["pc"])
    assert e.value.chiave == "ac_piattaforma_non_valida"
    assert P.usa_anticheat("pc") and not P.usa_anticheat("xbox") and not P.usa_anticheat(None)
    assert P.tipi_gioco(["Steam", "twitch", "xbox", "spotify", "steam", 5]) == ["steam", "xbox"] and P.tipi_gioco(None) == []
    assert P.pulisci_regola("  ") is None and len(P.pulisci_regola("x" * 900)) == P.MAX_REGOLA_CONTROLLI


async def test_di_base_il_torneo_ammette_solo_pc_e_chi_non_dice_nulla_e_pc(flusso):  # noqa: F811
    t = await _torneo(flusso, giocatori=(A,))
    assert list(t["piattaforme_ammesse"]) == ["pc"] and await flusso.piattaforma_di(t["id"], A) == "pc"
    with pytest.raises(ErroreAC) as e:
        await S.iscrivi(t["id"], G, B, piattaforma="xbox")
    assert e.value.chiave == "ac_piattaforma_non_ammessa"


async def test_con_piu_piattaforme_la_persona_deve_dichiarare_e_resta_salvata(flusso):  # noqa: F811
    t = await _crossplay(flusso)
    with pytest.raises(ErroreAC) as e:
        await S.iscrivi(t["id"], G, A)
    assert e.value.chiave == "ac_piattaforma_richiesta"
    await S.iscrivi(t["id"], G, A, piattaforma="xbox")
    await S.iscrivi(t["id"], G, B, piattaforma="pc")
    assert await flusso.piattaforme_iscritti(t["id"]) == {A: "xbox", B: "pc"}


async def test_il_giro_t_meno_10_non_esclude_console_e_mobile_ma_esclude_il_pc_senza_consenso(flusso):  # noqa: F811
    t = await _crossplay(flusso, [(A, "xbox"), (B, "pc"), (C, "mobile")])
    esiti = await F.giro_consenso(INIZIO)
    assert [e["user_id"] for e in esiti[0]["esclusi"]] == [B]
    assert sorted(await flusso.iscritti(t["id"])) == [A, C]


async def test_la_squadra_di_un_pc_escluso_non_trascina_chi_gioca_da_console(flusso):  # noqa: F811
    t = await _crossplay(flusso, [(A, "pc"), (B, "xbox"), (C, "pc")])
    await _accetta(flusso, t, C)
    await flusso.crea_match(t["id"], "Finale", [A, B, C], {A: 1, B: 1, C: 2})
    await F.giro_consenso(INIZIO)
    assert sorted(await flusso.iscritti(t["id"])) == [B, C] and await flusso.e_escluso(t["id"], A)


async def test_la_manomissione_non_esclude_chi_non_gioca_da_pc(flusso):  # noqa: F811
    t = await _crossplay(flusso, [(A, "playstation"), (B, "pc")])
    assert await F.escludi_per_manomissione(t["id"], A) is None and await flusso.e_iscritto(t["id"], A)
    esito = await F.escludi_per_manomissione(t["id"], B)
    assert esito is not None and not await flusso.e_iscritto(t["id"], B)


async def test_console_e_mobile_non_ricevono_il_pacchetto_ne_la_richiesta_di_consenso(flusso, monkeypatch):  # noqa: F811
    monkeypatch.setattr(B_, "repo", flusso)
    t = await _crossplay(flusso, [(A, "switch"), (B, "pc")])
    with pytest.raises(ErroreAC) as e:
        await B_.pacchetto(A, t["id"])
    assert e.value.chiave == "ac_build_non_ammessa"
    versione = t["versione_informativa"]
    await F.accetta_per_torneo(A, t["id"], versione, False, G)
    await F.accetta_per_torneo(B, t["id"], versione, False, G)
    assert await flusso.ultimo_consenso(A, t["id"], "anticheat") is None
    assert await flusso.ultimo_consenso(B, t["id"], "anticheat") is not None


async def test_dopo_t_meno_10_chi_non_gioca_da_pc_si_iscrive_da_se_e_il_pc_no(flusso):  # noqa: F811
    t = await _crossplay(flusso, [])
    await F.giro_consenso(INIZIO - timedelta(minutes=10))
    ora = INIZIO - timedelta(minutes=5)
    assert await S.iscrivi(t["id"], G, A, ora, piattaforma="mobile") is True
    with pytest.raises(ErroreAC) as e:
        await S.iscrivi(t["id"], G, B, ora, piattaforma="pc")
    assert e.value.chiave == "ac_iscrizione_senza_consenso"


async def test_i_tornei_sovrapposti_contano_solo_per_chi_gioca_da_pc(flusso):  # noqa: F811
    primo = await _crossplay(flusso, [(A, "xbox"), (B, "pc")])
    secondo = await S.crea_torneo(G, ORG, "Altra", "CS2")
    await S.imposta_stato(secondo["id"], G, "aperto")
    await S.imposta_piattaforme(secondo["id"], G, TUTTE)
    await flusso._pool.execute("UPDATE tornei SET ac_richiesto = TRUE, inizio_previsto = $2 WHERE id = $1", secondo["id"], INIZIO + timedelta(hours=2))
    assert await S.iscrivi(secondo["id"], G, A, piattaforma="xbox") is True
    with pytest.raises(ErroreAC) as e:
        await S.iscrivi(secondo["id"], G, B, piattaforma="pc")
    assert e.value.chiave == "ac_torneo_sovrapposto" and primo["id"] != secondo["id"]


async def test_lo_staff_vede_senza_ac_e_la_piattaforma_e_i_tipi_di_account(flusso):  # noqa: F811
    t = await _crossplay(flusso, [(A, "xbox"), (B, "pc")])
    await flusso.salva_tipi_account(A, ["xbox", "steam"])
    righe = {r["user_id"]: r for r in await F.stato_iscritti(t["id"], G)}
    assert righe[A]["senza_ac"] is True and righe[A]["ac_pronto"] is True and righe[A]["piattaforma"] == "xbox" and righe[A]["tipi_account"] == ["xbox", "steam"]
    assert righe[B]["senza_ac"] is False and righe[B]["ac_pronto"] is False and righe[B]["tipi_account"] == []


async def test_i_tipi_di_account_sono_solo_tipi_e_si_cancellano(flusso):  # noqa: F811
    await flusso.salva_tipi_account(A, P.tipi_gioco(["steam", "twitch", "spotify"]))
    assert await flusso.tipi_account([A, B]) == {A: ["steam"]}
    assert await flusso.elimina_tipi_account(A) is True and await flusso.tipi_account([A]) == {}


async def test_la_correzione_dello_staff_ha_lo_storico_e_se_diventa_pc_non_esclude_nessuno(flusso):  # noqa: F811
    t = await _crossplay(flusso, [(A, "xbox")])
    await F.giro_consenso(INIZIO)
    with pytest.raises(ErroreAC) as e:
        await S.correggi_piattaforma(t["id"], G, A, "pc", STAFF, e_staff=False)
    assert e.value.chiave == "ac_non_staff"
    with pytest.raises(ErroreAC) as e:
        await S.correggi_piattaforma(t["id"], G, A, "ps5", STAFF, e_staff=True)
    assert e.value.chiave == "ac_piattaforma_non_valida"
    with pytest.raises(ErroreAC) as e:
        await S.correggi_piattaforma(t["id"], G, B, "pc", STAFF, e_staff=True)
    assert e.value.chiave == "ac_non_iscritto"
    esito = await S.correggi_piattaforma(t["id"], G, A, "pc", STAFF, e_staff=True)
    assert (esito["vecchia"], esito["nuova"]) == ("xbox", "pc")
    assert await flusso.e_iscritto(t["id"], A) and not await flusso.e_escluso(t["id"], A)
    righe = {r["user_id"]: r for r in await F.stato_iscritti(t["id"], G)}
    assert righe[A]["senza_ac"] is False and righe[A]["ac_pronto"] is False   # «AC non pronto» finché non accetta
    assert await F.giro_consenso(INIZIO) == [] and await flusso.e_iscritto(t["id"], A)   # il giro non si ripete: niente esclusione
    storico = await flusso._pool.fetch("SELECT da, a, staff_id FROM tornei_piattaforme_storico WHERE torneo_id = $1 ORDER BY id DESC", t["id"])
    assert len(storico) == 1 and (storico[0]["da"], storico[0]["a"], storico[0]["staff_id"]) == ("xbox", "pc", STAFF)
    await S.correggi_piattaforma(t["id"], G, A, "pc", STAFF, e_staff=True)   # stessa piattaforma: niente riga nuova
    assert len(await flusso._pool.fetch("SELECT da, a, staff_id FROM tornei_piattaforme_storico WHERE torneo_id = $1 ORDER BY id DESC", t["id"])) == 1


async def test_chi_diventa_pc_non_puo_stare_in_due_tornei_con_l_ac_insieme(flusso):  # noqa: F811
    await _crossplay(flusso, [(B, "pc")])
    secondo = await S.crea_torneo(G, ORG, "Altra", "CS2")
    await S.imposta_stato(secondo["id"], G, "aperto")
    await S.imposta_piattaforme(secondo["id"], G, TUTTE)
    await flusso._pool.execute("UPDATE tornei SET ac_richiesto = TRUE, inizio_previsto = $2 WHERE id = $1", secondo["id"], INIZIO + timedelta(hours=2))
    await S.iscrivi(secondo["id"], G, B, piattaforma="xbox")
    with pytest.raises(ErroreAC) as e:
        await S.correggi_piattaforma(secondo["id"], G, B, "pc", STAFF, e_staff=True)
    assert e.value.chiave == "ac_torneo_sovrapposto"


async def test_le_piattaforme_e_la_regola_si_impostano_con_un_solo_punto(flusso):  # noqa: F811
    t = await _torneo(flusso, giocatori=())
    assert await S.imposta_piattaforme(t["id"], G, ["mobile", "pc"]) == ["pc", "mobile"]
    with pytest.raises(ErroreAC):
        await S.imposta_piattaforme(t["id"], G, [])
    with pytest.raises(ErroreAC) as e:
        await S.imposta_piattaforme(t["id"], G + 1, ["pc"])
    assert e.value.chiave == "ac_torneo_sconosciuto"
    assert await S.imposta_regola_controlli(t["id"], G, "Screen  a fine partita") == "Screen a fine partita"
    assert (await flusso.torneo(t["id"]))["regola_controlli"] == "Screen a fine partita"
    assert await S.imposta_regola_controlli(t["id"], G, "") is None and (await flusso.torneo(t["id"]))["regola_controlli"] is None


async def test_l_ammissione_a_mano_di_chi_non_gioca_da_pc_salta_i_sovrapposti_e_non_scrive_all_ammesso(flusso):  # noqa: F811
    t = await _crossplay(flusso, [])
    esito = await S.ammetti_ritardatario(t["id"], G, A, STAFF, e_staff=True, piattaforma="switch")
    assert esito["user_id"] == A and await flusso.piattaforma_di(t["id"], A) == "switch"

    class Bot:
        async def fetch_user(self, _):
            raise AssertionError("a chi non gioca da PC non si scrive")

    assert await F.avvisa_ammesso(Bot(), t, A) is False


def test_i_testi_nuovi_sono_nelle_10_lingue_e_hanno_gli_stessi_segnaposto():
    import re

    chiavi = ["ac_piattaforma_non_valida", "ac_piattaforma_richiesta", "ac_piattaforma_non_ammessa", "ac_iscritto_senza_ac", "ac_regola_controlli",
              "ac_iscritto_senza_ac_staff", "ac_iscritto_tipi_account", "ac_piattaforme_impostate", "ac_regola_impostata", "ac_regola_tolta",
              "ac_piattaforma_corretta", "ac_piattaforma_corretta_pc", "pw_tornei_piattaforme", "pw_tornei_regola", "pw_tornei_ok_piattaforma_pc",
              "pw_ruoli_collegati_tornei_tipi"]
    base = Path(__file__).resolve().parent.parent / "locales"
    it = json.loads((base / "it" / "testi.json").read_text(encoding="utf-8"))
    for lingua in ("en-US", "de", "es-ES", "fr", "ja", "ko", "ru", "uk", "zh-CN"):
        dati = json.loads((base / lingua / "testi.json").read_text(encoding="utf-8"))
        for chiave in chiavi:
            assert dati.get(chiave), (lingua, chiave)
            assert set(re.findall(r"\{(\w+)\}", dati[chiave])) == set(re.findall(r"\{(\w+)\}", it[chiave])), (lingua, chiave)


async def test_correzione_a_pc_prima_di_t_meno_10_il_giro_non_esclude_e_un_pc_normale_si(flusso):  # noqa: F811
    t = await _crossplay(flusso, [(A, "xbox"), (B, "pc")])
    await S.correggi_piattaforma(t["id"], G, A, "pc", STAFF, e_staff=True)
    esiti = await F.giro_consenso(INIZIO)
    assert [e["user_id"] for e in esiti[0]["esclusi"]] == [B]   # il PC normale senza consenso esce ancora
    assert await flusso.e_iscritto(t["id"], A) and not await flusso.e_escluso(t["id"], A)
    righe = {r["user_id"]: r for r in await F.stato_iscritti(t["id"], G)}
    assert righe[A]["ac_pronto"] is False and righe[A]["senza_ac"] is False


async def test_chi_torna_console_dopo_la_correzione_a_pc_rientra_nei_giri_normali(flusso):  # noqa: F811
    t = await _crossplay(flusso, [(A, "xbox")])
    await S.correggi_piattaforma(t["id"], G, A, "pc", STAFF, e_staff=True)
    await S.correggi_piattaforma(t["id"], G, A, "mobile", STAFF, e_staff=True)
    assert await flusso.corretti_a_pc(t["id"]) == set()


async def test_la_correzione_vale_solo_a_torneo_aperto(flusso):  # noqa: F811
    t = await _crossplay(flusso, [(A, "xbox")])
    await S.imposta_stato(t["id"], G, "chiuso")
    with pytest.raises(ErroreAC) as e:
        await S.correggi_piattaforma(t["id"], G, A, "pc", STAFF, e_staff=True)
    assert e.value.chiave == "ac_torneo_non_aperto" and await flusso.piattaforma_di(t["id"], A) == "xbox"


async def test_ingresso_con_codice_rispetta_le_piattaforme_ammesse(flusso):  # noqa: F811
    """D202: il Desktop è Windows, quindi dichiara «pc»: un torneo senza PC rifiuta; con PC ammesso iscrive come pc."""
    t = await _torneo(flusso, giocatori=())
    await S.imposta_piattaforme(t["id"], G, ["playstation"])
    codice = await S.crea_codice(t["id"], G, ORG)
    with pytest.raises(ErroreAC) as errore:
        await S.entra_con_codice(A, codice)
    assert errore.value.chiave == "ac_piattaforma_non_ammessa" and not await flusso.e_iscritto(t["id"], A)
    await S.imposta_piattaforme(t["id"], G, ["pc", "playstation"])
    await S.entra_con_codice(A, codice)
    assert await flusso.piattaforma_di(t["id"], A) == "pc"


async def test_correzione_a_pc_vale_solo_finche_resta_iscritto_e_fino_al_rientro(flusso):  # noqa: F811
    """D201/D202: dopo il ritiro la correzione a PC non conta più, nemmeno se la persona si riscrive da sé."""
    t = await _crossplay(flusso, [(A, "xbox")])
    await S.correggi_piattaforma(t["id"], G, A, "pc", STAFF, e_staff=True)
    assert A in await flusso.corretti_a_pc(t["id"])
    await S.ritira(t["id"], G, A)
    assert A not in await flusso.corretti_a_pc(t["id"])
    await S.iscrivi(t["id"], G, A, piattaforma="pc")
    assert A not in await flusso.corretti_a_pc(t["id"])
