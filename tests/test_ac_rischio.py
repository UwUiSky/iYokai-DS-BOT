"""
tests/test_ac_rischio.py
========================
Punteggio di rischio di iYokai AC (D189, D190 §8): ogni segnale del servizio ha un peso, le soglie stanno in un punto solo,
il profilo di una scheda madre vale solo con tanti campioni puliti e una variante dominante, un rapporto con segnali non
insegna nulla al profilo, e il punteggio finisce nella riga del verdetto senza mai bannare nessuno.
"""

import copy
import json
import re
from pathlib import Path

import pytest

from core import ac_rapporto_logic as R
from core import ac_rischio_logic as K
from core import iyokai_ac_servizio as S
from tests.support.ac_firma_finta import firmato
from tests.test_ac_rapporto import H, _abi1, _abi2
from tests.test_iyokai_ac import AMB, PULITO, _pronto, _v, repo  # noqa: F401

SERVIZIO = Path(__file__).resolve().parents[1] / "ac_driver" / "servizio"


def _pulito() -> dict:
    """Un rapporto ABI 2 senza nessun segnale, con le tavole ACPI e i registri che servono al profilo."""
    r = _abi2()
    r["segnali"] = []
    r["firmware"]["acpi"] = [{"firma": "DMAR", "lunghezza": 64, "sha256": H, "doppia": False},
                             {"firma": "FACP", "lunghezza": 244, "sha256": "ee" * 32, "doppia": False}]
    r["smm"]["registri"].update({"smm_feature_control": 5, "smrr_mask": 4096, "host_smramc": 2, "bios_cntl": 1})
    return r


def _leggi(r: dict) -> R.RapportoAC:
    return R.leggi_rapporto(r)


def test_ogni_segnale_del_servizio_ha_un_peso():
    nomi = set()
    for file in SERVIZIO.glob("*.c"):
        testo = file.read_text(encoding="utf-8", errors="replace")
        nomi |= set(re.findall(r'(?:IyacSegnale|IyacSmmSegnale|IyacAggiungiSegnale|IyacOvSegnale)\([^;"]*"([a-z0-9_]+)"', testo))
        if file.name in ("overlay_analisi.c", "smm_analisi.c"):
            nomi |= set(re.findall(r'return "([a-z0-9_]+)";', testo))
    nomi -= {"sconosciuto"}
    assert len(nomi) > 40  # il controllo vede davvero i segnali
    assert sorted(nomi - set(K.SEGNALI)) == []


def test_pesi_e_soglie_sono_coerenti():
    assert all(1 <= peso <= 100 for peso, _ in K.SEGNALI.values())
    assert 0 < K.SOGLIA_AVVISO < K.SOGLIA_ALTO <= K.PUNTEGGIO_MASSIMO
    assert [K.livello(p) for p in (0, K.SOGLIA_AVVISO - 1, K.SOGLIA_AVVISO, K.SOGLIA_ALTO - 1, K.SOGLIA_ALTO, 100)] == [
        "ok", "ok", "avviso", "avviso", "alto", "alto"]


def test_un_rapporto_pulito_vale_zero():
    v = K.valuta(_leggi(_pulito()))
    assert v.punteggio == 0 and v.livello == "ok" and v.segnali == ()


def test_i_segnali_si_sommano_si_ordinano_e_il_massimo_e_cento():
    r = _pulito()
    r["segnali"] = ["hvci_spento", "dispositivo_dma_noto", "copertura_avvio_assente"]
    v = K.valuta(_leggi(r))
    assert [s.nome for s in v.segnali] == ["dispositivo_dma_noto", "copertura_avvio_assente", "hvci_spento"]
    assert v.punteggio == 100 and v.livello == "alto"
    r["segnali"] = ["hvci_spento"]
    assert K.valuta(_leggi(r)).punteggio == 5 and K.valuta(_leggi(r)).livello == "ok"


def test_i_segnali_di_manomissione_del_servizio_pesano():
    # autocontrollo del servizio (#179): il codice patchato in memoria pesa più del debugger; l'ombrello da solo è già un avviso.
    # Resta solo un allarme per lo staff (D164): nessun ban automatico anche a «alto».
    assert K.SEGNALI["integrita_servizio_fallita"][0] > K.SEGNALI["debugger_utente_agganciato"][0]
    r = _pulito()
    r["segnali"] = ["servizio_manomesso"]
    assert K.valuta(_leggi(r)).punteggio == 45 and K.valuta(_leggi(r)).livello == "avviso"
    r["segnali"] = ["servizio_manomesso", "debugger_utente_agganciato"]       # debugger sul processo
    assert K.valuta(_leggi(r)).punteggio == 70 and K.valuta(_leggi(r)).livello == "alto"
    r["segnali"] = ["servizio_manomesso", "integrita_servizio_fallita"]       # codice cambiato: pesa di più
    assert K.valuta(_leggi(r)).punteggio == 85 and K.valuta(_leggi(r)).livello == "alto"
    r["segnali"] = ["servizio_manomesso", "debugger_utente_agganciato", "integrita_servizio_fallita"]
    assert K.valuta(_leggi(r)).punteggio == 100 and K.valuta(_leggi(r)).livello == "alto"


def test_un_nome_che_il_server_non_conosce_non_pesa():
    r = _pulito()
    r["segnali"] = ["nome_nuovo_del_programma"] * 3 + ["segnale_inventato"]
    assert K.valuta(_leggi(r)).punteggio == 0


def test_abi1_campi_sconosciuti_e_sezioni_tolte_pesano():
    assert [s.nome for s in K.valuta(_leggi(_abi1())).segnali if s.categoria == "server"] == ["rapporto_abi_vecchio"]
    r = _pulito()
    del r["overlay"], r["smm"]
    r["extra"] = 1
    nomi = {s.nome for s in K.valuta(_leggi(r)).segnali}
    assert nomi == {"sezione_mancante_overlay", "sezione_mancante_smm", "campi_sconosciuti"}
    assert K.valuta(_leggi(r)).livello == "avviso"  # 25 + 25 + 5


def test_la_chiave_del_profilo_esiste_solo_con_cpu_e_tavole_stabili():
    assert K.chiave_profilo(_pulito()) is not None
    assert K.chiave_profilo(_abi1()) is None  # ABI 1: niente CPU
    r = _pulito()
    r["firmware"]["acpi"] = [{"firma": "SSDT", "lunghezza": 9, "sha256": H, "doppia": False}]
    assert K.chiave_profilo(r) is None
    a, b = _pulito(), _pulito()
    b["smm"]["cpu"]["modello"] = 152
    assert K.chiave_profilo(a) != K.chiave_profilo(b)  # un'altra CPU è un'altra scheda


def _riga(dati, campioni):
    contenuto, _ = K.variante_profilo(dati)
    return {"contenuto": contenuto, "campioni": campioni}


def test_il_profilo_vale_solo_con_campioni_e_variante_dominante():
    base = _pulito()
    altra = copy.deepcopy(base)
    altra["smm"]["registri"]["smrr_mask"] = 0
    assert K.profilo_di_riferimento([]) is None
    assert K.profilo_di_riferimento([_riga(base, K.PROFILO_MIN_CAMPIONI - 1)]) is None
    assert K.profilo_di_riferimento([_riga(base, 10)]) == K.variante_profilo(base)[0]
    assert K.profilo_di_riferimento([_riga(base, 8), _riga(altra, 2)]) == K.variante_profilo(base)[0]
    assert K.profilo_di_riferimento([_riga(base, 6), _riga(altra, 5)]) is None  # nessuna variante domina


def test_il_confronto_con_il_profilo_segnala_tavole_e_registri_diversi():
    base = _pulito()
    ref = K.variante_profilo(base)[0]
    assert K.valuta(_leggi(base), ref).segnali == ()
    acpi = copy.deepcopy(base)
    acpi["firmware"]["acpi"][1]["sha256"] = "11" * 32
    assert [s.nome for s in K.valuta(_leggi(acpi), ref).segnali] == ["profilo_acpi_diverso"]
    reg = copy.deepcopy(base)
    reg["smm"]["registri"]["smrr_mask"] = 0
    assert [s.nome for s in K.valuta(_leggi(reg), ref).segnali] == ["profilo_registri_diversi"]
    assert K.valuta(_leggi(acpi), None).segnali == ()  # senza profilo maturo non c'è confronto


def test_solo_un_rapporto_senza_segnali_insegna_al_profilo():
    pulito = _leggi(_pulito())
    assert K.rapporto_pulito_per_profilo(pulito, K.valuta(pulito))
    sporco = _pulito()
    sporco["segnali"] = ["nome_nuovo"]  # non pesa, ma non è pulito
    assert not K.rapporto_pulito_per_profilo(_leggi(sporco), K.valuta(_leggi(sporco)))
    vecchio = _leggi(_abi1())
    assert not K.rapporto_pulito_per_profilo(vecchio, K.valuta(vecchio))


# ------------------------------------------------------------------ servizio e database
async def _in_corso(repo):  # noqa: F811
    t, m = await _pronto()
    await S.inizia_match(m["id"], 700)
    return m


async def test_il_punteggio_finisce_nella_riga_del_verdetto_e_nessuno_viene_bannato(repo):  # noqa: F811
    m = await _in_corso(repo)
    r = _pulito()
    r["segnali"] = ["dispositivo_dma_noto", "hvci_spento"]
    esito = await S.registra_rapporto(11, await firmato(m["id"], r), AMB)
    assert esito["rischio"].punteggio == 65 and esito["rischio"].livello == "avviso"
    riga = (await repo.verdetti_match(m["id"]))[0]
    assert riga["rischio"] == 65 and riga["livello_rischio"] == "avviso"
    assert [s["nome"] for s in json.loads(riga["segnali_rischio"])] == ["dispositivo_dma_noto", "hvci_spento"]
    assert esito["esito"] == "pulito"  # il punteggio da solo non cambia il verdetto: avvisi e ban sono un'altra cosa


async def test_una_sola_persona_non_puo_riempire_il_profilo(repo):  # noqa: F811
    """Tanti rapporti puliti della stessa persona contano una volta: un BIOS modificato non diventa «normale» da solo."""
    m = await _in_corso(repo)
    for _ in range(K.PROFILO_MIN_CAMPIONI):
        await S.registra_rapporto(11, await firmato(m["id"], _pulito()), AMB)
    varianti = await repo.varianti_profilo(K.chiave_profilo(_pulito()))
    assert len(varianti) == 1 and varianti[0]["campioni"] == 1
    assert K.profilo_di_riferimento(varianti) is None


async def test_il_profilo_si_riempie_con_persone_diverse_e_poi_segnala_la_differenza(repo):  # noqa: F811
    m = await _in_corso(repo)
    await S.registra_rapporto(11, await firmato(m["id"], _pulito()), AMB)
    chiave = K.chiave_profilo(_pulito())
    contenuto, variante = K.variante_profilo(_pulito())
    for persona in range(1000, 1000 + K.PROFILO_MIN_CAMPIONI - 1):  # altre persone con la stessa scheda, già pulite
        await repo.impara_profilo(chiave, variante, contenuto, persona, K.PROFILO_MAX_VARIANTI, K.PROFILO_MAX_RIGHE)
    varianti = await repo.varianti_profilo(chiave)
    assert len(varianti) == 1 and varianti[0]["campioni"] == K.PROFILO_MIN_CAMPIONI
    cambiato = _pulito()
    cambiato["smm"]["registri"]["smrr_mask"] = 0
    esito = await S.registra_rapporto(11, await firmato(m["id"], cambiato), AMB)
    assert [s.nome for s in esito["rischio"].segnali] == ["profilo_registri_diversi"]
    assert (await repo.varianti_profilo(chiave))[0]["campioni"] == K.PROFILO_MIN_CAMPIONI  # il rapporto diverso non insegna


async def test_un_rapporto_con_segnali_non_tocca_i_profili(repo):  # noqa: F811
    m = await _in_corso(repo)
    r = _pulito()
    r["segnali"] = ["secure_boot_spento"]
    await S.registra_rapporto(11, await firmato(m["id"], r), AMB)
    assert await repo.varianti_profilo(K.chiave_profilo(r)) == []


async def test_le_varianti_di_una_scheda_hanno_un_tetto(repo):  # noqa: F811
    chiave = "ab" * 32
    for i in range(K.PROFILO_MAX_VARIANTI + 5):
        await repo.impara_profilo(chiave, f"{i:064x}", {"n": i}, 1, K.PROFILO_MAX_VARIANTI, K.PROFILO_MAX_RIGHE)
    assert len(await repo.varianti_profilo(chiave)) == K.PROFILO_MAX_VARIANTI
    assert await repo.impara_profilo(chiave, f"{0:064x}", {"n": 0}, 2, K.PROFILO_MAX_VARIANTI, K.PROFILO_MAX_RIGHE)  # una esistente cresce
    assert not await repo.impara_profilo(chiave, "ff" * 32, {"n": 99}, 1, K.PROFILO_MAX_VARIANTI, K.PROFILO_MAX_RIGHE)
    assert not await repo.impara_profilo("cd" * 32, "ee" * 32, {}, 1, 20, 1)  # tetto totale


NUOVI_SEGNALI_AC4 = ("porta_aer_non_correggibile", "pcie_sriov_incoerente", "pcie_rom_abilitata", "pcie_identita_cambiata_nel_tempo",
                     "pcie_domanda_falsa_con_risposta", "tpm_assente", "log_tcg_non_letto", "overlay_escluso_non_catturabile",
                     "overlay_cliente_spento_ma_finestra_sul_gioco", "overlay_aiutante_risposta_non_valida")


def test_i_segnali_nuovi_di_ac4_pesano_poco_e_non_bastano_da_soli_per_un_avviso_alto():
    for nome in NUOVI_SEGNALI_AC4:
        peso, _ = K.SEGNALI[nome]
        assert 1 <= peso < K.SOGLIA_ALTO, nome  # un solo segnale mai «alto»: decide una persona
    r = _pulito()
    r["segnali"] = ["tpm_assente", "log_tcg_non_letto"]
    assert [s.nome for s in K.valuta(_leggi(r)).segnali] == ["log_tcg_non_letto", "tpm_assente"] and K.valuta(_leggi(r)).livello == "ok"
    r["segnali"] = ["pcie_identita_cambiata_nel_tempo", "pcie_domanda_falsa_con_risposta"]  # il servizio li scrive tra i segnali globali
    assert K.valuta(_leggi(r)).punteggio == 80 and K.valuta(_leggi(r)).livello == "alto"  # due segnali forti insieme: avviso alto (decide una persona)


def test_la_misura_del_tempo_secondario_si_registra_senza_segnale():
    assert not [n for n in K.SEGNALI if n != "smi_timer_software" and ("timer" in n or "tsc" in n or "aperf" in n or "kbc" in n)]
    r = _pulito()
    r["smm"]["tempo_secondario"] = {"timer_acpi": True, "pmt_ticks": 1, "tsc_ticks": 99999999, "finestra_us": 2000, "aperf": 1, "mperf": 9, "kbc_0x64": 255}
    assert K.valuta(_leggi(r)).punteggio == K.valuta(_leggi(_pulito())).punteggio
