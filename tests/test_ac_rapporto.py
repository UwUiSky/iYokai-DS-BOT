"""
tests/test_ac_rapporto.py
=========================
Rapporto di iYokai AC (ABI 1 e 2) sul server: campi noti, tipi e tetti, campi sconosciuti scartati, ABI 1 ancora accettato,
sezioni dell'ABI 2 che mancano, e salvataggio accanto al verdetto.
"""

import copy

import pytest

from core import ac_rapporto_logic as R
from core import iyokai_ac_logic as L
from core import iyokai_ac_servizio as S
from core.iyokai_ac_logic import ErroreAC
from tests.support.ac_firma_finta import firmato
from tests.test_desktop_api import ME
from tests.test_iyokai_ac import AMB, PULITO, _pronto, _v, repo  # noqa: F401 - fixture e aiuti del blocco AC

NONCE = "ab" * 32
H = "cd" * 32


def _abi1() -> dict:
    return {
        "versione": 1, "nonce": NONCE, "ora_unix": 1_780_000_000, "driver": {"versione": "1.2.3", "abi": 1},
        "sistema": {"ci_opzioni": 1, "dma_kernel": True, "secure_boot": True, "setup_mode": False, "debugger_kernel": False,
                    "driver_avvio": 3},
        "integrita": {"protezione_attiva": True, "ob_stato": 0, "aperture_processo_ridotte": 0, "aperture_thread_ridotte": 0,
                      "ultimo_pid": 0},
        "firmware": {"smbios_sha256": H, "smbios_lunghezza": 900, "smbios_utente_sha256": H, "smbios_coerente": True,
                     "dmar": True, "dmar_flag": 1, "ivrs": False, "ivrs_info": 0, "acpi_totale": 1,
                     "acpi": [{"firma": "DMAR", "lunghezza": 64, "sha256": H, "doppia": False}]},
        "pci": [{"bus": 1, "dispositivo": 0, "funzione": 0, "ven": 4318, "dev": 7425, "sub_ven": 0, "sub_dev": 0,
                 "classe": 197632, "rev": 161, "driver": True, "problema": None, "hwid": "PCI\\VEN_10DE", "segnali": []}],
        "pci_totale": 1, "pci_letto": True,
        "moduli": [{"percorso": "\\SystemRoot\\system32\\ntoskrnl.exe", "dimensione": 100, "sha256": H, "vulnerabile_noto": False}],
        "moduli_totale": 1, "elenco": {"stato": "ok", "data": "2026-12-06", "sha256": H}, "segnali": ["secure_boot_spento"],
    }


def _abi2() -> dict:
    r = _abi1()
    r["driver"]["abi"] = 2
    r["copertura"] = {"torneo_aperto": True, "tipo_avvio": 0, "caricato_dopo_secondi": 4, "partito_con_windows": True,
                      "riavvio_necessario": False, "rinvii": 0}
    r["registro"] = {"attivo": True, "processi": True, "immagini": True, "moduli_all_avvio": True, "avvio_unix": 1_779_990_000,
                     "totale": 2, "sovrascritti_driver": 0, "mancanti": 0, "immagini_non_registrate": 0,
                     "omessi_nel_rapporto": 0, "primo_evento_ms": 900,
                     "eventi": [{"t_ms": 10, "tipo": "processo", "pid": 4, "padre": 0, "dimensione": 0, "kernel": False,
                                 "percorso": "\\Users\\*\\gioco.exe"}]}
    r["pcie"] = [{"bus": 1, "dispositivo": 0, "funzione": 0, "tipo_porta": 0, "velocita": 4, "velocita_max": 4, "larghezza": 16,
                  "larghezza_max": 16, "spazio_esteso": True, "capacita_estese": [1, 3], "funzione_windows": "presente",
                  "segnali": []}]
    r["sonde_accese"] = False
    r["smm"] = {"letto": True, "cpu": {"produttore": "intel", "famiglia": 6, "modello": 151, "hypervisor": False, "core": 8},
                "smi": {"contatore_valido": True, "regolare": False, "totale_viste": 3},
                "registri": {"msr_letti": 3, "boot_guard": 0, "smi_en": None, "protezioni": ["smrr_assente"]}}
    r["overlay"] = {"letto": True, "dati_letti": True, "dati_sha256": H, "giri": 4,
                    "finestre": [{"pid": 9, "exe": "discord.exe", "classe": "Chrome_WidgetWin_1", "affinita": 0,
                                  "copertura_percento": 10, "esclusa_dalla_cattura": False, "trasparente": True,
                                  "in_primo_piano": False, "programma_noto": True, "viste": 5, "primo_ms": 1, "ultimo_ms": 9}],
                    "oggetti": []}
    r["wsmt"] = {"presente": True, "buffer_fissi": True}
    r["uefi"] = {"letto": True, "totale": 1, "variabili": [{"guid": "{x}", "nome": "SecureBoot"}]}
    r["input"] = {"letto": True, "fuori_torneo": False, "giri": 3, "giri_falliti": 0, "rifiutati": 0, "mouse_attivi_max": 1,
                  "controller_attivi_max": 0, "giri_mouse_e_controller": 0, "dispositivi": [], "attivi": []}
    r["iommu"] = {"fuori_torneo": False, "letture": 4, "letture_fallite": 0, "whea_non_letto": 0, "hypervisor": False, "unita": 2,
                  "unita_lette": 2, "errori_nuovi": 0, "cancellati_senza_whea": 0, "eventi_amd_mossi": 0, "sorgenti": []}
    r["identita"] = {"pci_letto": True, "dsn": [], "mac": [], "dischi": []}
    r["bios_impronta"] = {"log_tcg_letto": True, "log_tcg_valido": True, "algoritmo": 11, "eventi_pcr0": 9,
                          "pcr0_sha256": "9" * 64, "scheda": {"produttore": "Prova", "prodotto": "Z1"}, "mouse_ps2": False,
                          "mouse_ps2_presenti": 0}
    r["tpm"] = {"presente": False, "versione": None, "interfaccia": None, "produttore": None, "vendor": None, "firmware": None,
                "ek_pub": None, "ek_certificato": None, "aik": None, "dichiarazione": None, "errore": 0, "stato": 0,
                "log_algoritmo": 11, "log_localita": 0, "log_troncato": False, "log_eventi": [{"pcr": 0, "d": "1" * 64}]}
    r["hwid"] = {"letto": True, "sistema_seriale": "2" * 64, "scheda_seriale": "3" * 64, "uuid": None, "segnaposto": 4,
                 "telaio": 3, "machine_guid": "4" * 64, "installazione": "5" * 64}
    return r


def test_un_rapporto_abi1_resta_accettato():
    ris = R.leggi_rapporto(_abi1())
    assert ris.abi == 1 and ris.mancanti == () and ris.scartati == 0
    assert ris.dati["firmware"]["acpi"][0]["firma"] == "DMAR"


def test_un_rapporto_abi2_completo_e_accettato_con_i_campi_nuovi():
    ris = R.leggi_rapporto(_abi2())
    assert ris.abi == 2 and ris.mancanti == ()
    assert ris.dati["copertura"]["partito_con_windows"] is True
    assert ris.dati["registro"]["eventi"][0]["percorso"] == "\\Users\\*\\gioco.exe"
    assert ris.dati["smm"]["cpu"]["produttore"] == "intel" and ris.dati["pcie"][0]["larghezza"] == 16
    assert ris.dati["overlay"]["finestre"][0]["exe"] == "discord.exe"


def test_le_sezioni_dell_abi2_tolte_si_vedono():
    r = _abi2()
    del r["copertura"], r["overlay"]
    assert R.leggi_rapporto(r).mancanti == ("copertura", "overlay")


def test_i_campi_sconosciuti_si_scartano_a_ogni_livello():
    r = _abi2()
    r["extra"] = {"x": 1}
    r["copertura"]["comando"] = "calc.exe"
    r["registro"]["eventi"][0]["segreto"] = "x"
    ris = R.leggi_rapporto(r)
    assert ris.scartati == 3
    assert "extra" not in ris.dati and "comando" not in ris.dati["copertura"] and "segreto" not in ris.dati["registro"]["eventi"][0]


@pytest.mark.parametrize("guasto", [
    lambda r: r.update(versione=2),
    lambda r: r.update(nonce="xyz"),
    lambda r: r["driver"].update(abi=3),
    lambda r: r["driver"].update(abi=True),
    lambda r: r["copertura"].update(partito_con_windows="si"),
    lambda r: r["copertura"].update(rinvii=-1),
    lambda r: r["copertura"].update(rinvii=2**64),
    lambda r: r["firmware"].update(smbios_sha256="12"),
    lambda r: r.update(segnali=["Segnale Con Spazi"]),
    lambda r: r.update(segnali=["a"] * 65),
    lambda r: r.update(pcie=[r["pcie"][0]] * 129),
    lambda r: r["registro"].update(eventi=[r["registro"]["eventi"][0]] * 1501),
    lambda r: r.update(overlay=[]),
    lambda r: r.update(pci="no"),
])
def test_un_campo_noto_sbagliato_o_oltre_il_tetto_rifiuta_tutto(guasto):
    r = _abi2()
    guasto(r)
    with pytest.raises(ErroreAC) as e:
        R.leggi_rapporto(r)
    assert e.value.chiave == "ac_rapporto_non_valido"


def test_non_oggetti_e_rapporti_enormi_sono_rifiutati():
    for dati in (None, [], "x", 5):
        with pytest.raises(ErroreAC):
            R.leggi_rapporto(dati)
    r = _abi2()
    r["registro"]["eventi"][0]["percorso"] = "a" * 2_000_000  # i testi si tagliano, ma il rapporto intero ha un tetto
    with pytest.raises(ErroreAC):
        R.leggi_rapporto(r)


def test_i_testi_si_puliscono_e_gli_eventi_tenuti_hanno_un_tetto():
    r = _abi2()
    r["overlay"]["finestre"][0]["exe"] = "a`b[x](http://t.example)"
    r["registro"]["eventi"] = [copy.deepcopy(r["registro"]["eventi"][0]) for _ in range(500)]
    ris = R.leggi_rapporto(r)
    assert "`" not in ris.dati["overlay"]["finestre"][0]["exe"] and "](" not in ris.dati["overlay"]["finestre"][0]["exe"]
    assert len(ris.dati["registro"]["eventi"]) == R.MAX_EVENTI_TENUTI


def test_il_verdetto_porta_il_rapporto_ripulito_e_senza_rapporto_resta_com_era():
    v = L.leggi_verdetto({"match": 5, "segnali": [], "rapporto": _abi2()})
    assert v.rapporto is not None and v.rapporto.abi == 2
    assert L.leggi_verdetto({"match": 5, "segnali": []}).rapporto is None
    with pytest.raises(ErroreAC) as e:
        L.leggi_verdetto({"match": 5, "segnali": [], "rapporto": {"versione": 9}})
    assert e.value.chiave == "ac_rapporto_non_valido"


async def test_il_rapporto_si_salva_con_il_verdetto_e_un_rapporto_guasto_non_salva_nulla(repo):  # noqa: F811
    t, m = await _pronto()
    await S.inizia_match(m["id"], G_ := 700)
    with pytest.raises(ErroreAC):
        await S.registra_verdetto(11, {**_v(PULITO, m), "rapporto": {"versione": 1, "nonce": "no"}}, AMB)
    assert await repo.verdetti_match(m["id"]) == []
    esito = await S.registra_verdetto(11, {**_v(PULITO, m), "rapporto": _abi2()}, AMB)
    riga = esito["verdetto"]
    assert riga["abi"] == 2 and G_ == 700
    import json
    assert json.loads(riga["rapporto"])["copertura"]["torneo_aperto"] is True


async def test_registra_rapporto_dice_cosa_manca_e_cosa_e_stato_scartato(repo):  # noqa: F811
    t, m = await _pronto()
    await S.inizia_match(m["id"], 700)
    r = _abi2()
    del r["smm"]
    r["extra"] = 1
    esito = await S.registra_rapporto(11, await firmato(m["id"], r, versione_client="1.0"), AMB)
    assert esito["mancanti"] == ("smm",) and esito["scartati"] == 1
    with pytest.raises(ErroreAC):  # senza rapporto non è una richiesta di rapporto
        await S.registra_rapporto(11, {"match": m["id"]}, AMB)
    with pytest.raises(ErroreAC) as e:  # un estraneo al match
        await S.registra_rapporto(99, await firmato(m["id"], _abi2(), utente=99), AMB)
    assert e.value.chiave == "ac_match_non_attivo"


# ------------------------------------------------------------------ rotta
from tests.test_iyokai_ac_api import G as G_API, _auth, _consenso, _match_in_corso, _post, ac, mondo  # noqa: E402,F401


async def test_la_rotta_rapporto_salva_rifiuta_il_guasto_e_il_corpo_enorme(ac):  # noqa: F811
    assert (await ac.client.post("/api/ac/rapporto")).status == 401
    await _consenso(ac)
    m = await _match_in_corso(ac)
    await S.inizia_match(m["id"], G_API)
    r = await _post(ac, "/api/ac/rapporto", await firmato(m["id"], {**_abi2(), "extra": 1}, utente=ME))
    assert r.status == 200 and await r.json() == {"esito": "pulito", "abi": 2, "mancanti": [], "scartati": 1}
    r = await _post(ac, "/api/ac/rapporto", await firmato(m["id"], {"versione": 1}, utente=ME))
    assert r.status == 400 and (await r.json())["errore"] == "ac_rapporto_non_valido"
    grande = await ac.client.post("/api/ac/rapporto", data=b"{" + b" " * (R.MAX_BYTE_RAPPORTO + 10000) + b"}", headers=_auth(ac))
    assert grande.status == 413
    assert len(await ac.ac_repo.verdetti_match(m["id"])) == 1


# ------------------------------------------------------------------ campi aggiunti dopo (BIOS da SMBIOS tipo 0, base ACPI)
def test_bios_e_base_acpi_si_leggono_con_tipi_e_tetti():
    r = _abi2()
    r["firmware"]["bios"] = {"produttore": "American Megatrends Inc.", "versione": "F31`\u200b", "data": "03/14/2024", "extra": 1}
    r["smm"]["base_acpi_confermata"] = True
    ris = R.leggi_rapporto(r)
    assert ris.dati["firmware"]["bios"] == {"produttore": "American Megatrends Inc.", "versione": "F31'", "data": "03/14/2024"}
    assert ris.dati["smm"]["base_acpi_confermata"] is True and ris.scartati == 1
    r["firmware"]["bios"] = None  # SMBIOS senza tipo 0: il campo può mancare
    r["smm"]["base_acpi_confermata"] = None
    assert R.leggi_rapporto(r).dati["firmware"]["bios"] is None
    assert R.leggi_rapporto(_abi2()).dati["smm"].get("base_acpi_confermata") is None  # un servizio più vecchio non li manda


@pytest.mark.parametrize("guasto", [
    lambda r: r["firmware"].update(bios="AMI"),
    lambda r: r["firmware"].update(bios={"produttore": 5}),
    lambda r: r["firmware"].update(bios={"versione": ["x"]}),
    lambda r: r["smm"].update(base_acpi_confermata="si"),
    lambda r: r["smm"].update(base_acpi_confermata=1),
])
def test_bios_e_base_acpi_sbagliati_rifiutano_il_rapporto(guasto):
    r = _abi2()
    guasto(r)
    with pytest.raises(ErroreAC):
        R.leggi_rapporto(r)


def test_i_testi_del_bios_hanno_un_tetto():
    r = _abi2()
    r["firmware"]["bios"] = {"produttore": "A" * 5000, "versione": "B" * 5000, "data": "C" * 5000}
    ris = R.leggi_rapporto(r)
    bios = ris.dati["firmware"]["bios"]
    assert len(bios["produttore"]) <= 64 and len(bios["versione"]) <= 64 and len(bios["data"]) <= 16


# ------------------------------------------------------------------ residui di AC4: PCIe, TPM, tempo secondario, overlay del cliente
def _abi2_residui() -> dict:
    r = _abi2()
    r["firmware"].update(tpm_presente=True, log_tcg_lunghezza=2048, log_tcg_sha256=H)
    r["pcie"][0].update(vpd=False, rom_registro=0, rom_abilitata=False, sriov=True, sriov_acceso=False, sriov_totali=8, sriov_attivi=0,
                        sriov_id_vf=1, firma_capacita=2**32 - 1, compatibile_xilinx7=False, aer_porta=0)
    r["sonde_casuali"] = {"domande": 12, "vere": 7, "false": 5, "diverse_da_prima": 0, "false_con_risposta": 0}
    r["smm"]["tempo_secondario"] = {"timer_acpi": True, "pmt_ticks": 7159, "tsc_ticks": 2**63 + 5, "finestra_us": 2000, "aperf": 10, "mperf": 11,
                                    "kbc_0x64": 28}
    r["overlay"]["cliente"] = {"letto": True, "overlay_spento": False, "voci": [{"chiave": "overlayEnabled", "valore": "true"}]}
    r["overlay"]["finestre"][0]["cattura"] = 2
    r["overlay"].update(aiutante_errore=0, giri_falliti=1)
    return r


def test_i_campi_nuovi_di_ac4_si_leggono_e_non_sono_scartati():
    ris = R.leggi_rapporto(_abi2_residui())
    d = ris.dati
    assert ris.scartati == 0
    assert d["firmware"]["tpm_presente"] is True and d["firmware"]["log_tcg_lunghezza"] == 2048 and d["firmware"]["log_tcg_sha256"] == H
    assert d["pcie"][0]["sriov_totali"] == 8 and d["pcie"][0]["compatibile_xilinx7"] is False and d["pcie"][0]["aer_porta"] == 0
    assert d["sonde_casuali"]["false"] == 5 and d["smm"]["tempo_secondario"]["tsc_ticks"] == 2**63 + 5
    assert d["overlay"]["cliente"]["voci"][0] == {"chiave": "overlayEnabled", "valore": "true"} and d["overlay"]["finestre"][0]["cattura"] == 2


def test_i_campi_nuovi_possono_essere_nulli_o_mancare():
    r = _abi2_residui()
    r["firmware"].update(tpm_presente=False, log_tcg_lunghezza=None, log_tcg_sha256=None)
    r["smm"]["tempo_secondario"].update(pmt_ticks=None, tsc_ticks=None, aperf=None, mperf=None, kbc_0x64=None, timer_acpi=False)
    r["overlay"]["cliente"].update(overlay_spento=None, voci=[])
    r["overlay"]["finestre"][0]["cattura"] = None
    r["overlay"].update(aiutante_errore=None, giri_falliti=None)
    del r["pcie"][0]["sriov_acceso"], r["pcie"][0]["sriov_totali"]  # il servizio li scrive solo con SR-IOV
    assert R.leggi_rapporto(r).scartati == 0
    assert R.leggi_rapporto(_abi2()).scartati == 0  # un servizio più vecchio non li manda


@pytest.mark.parametrize("guasto", [
    lambda r: r["firmware"].update(tpm_presente="si"),
    lambda r: r["firmware"].update(log_tcg_sha256="12"),
    lambda r: r["firmware"].update(log_tcg_lunghezza=-1),
    lambda r: r["pcie"][0].update(sriov_totali=2**64),
    lambda r: r["pcie"][0].update(aer_porta="x"),
    lambda r: r["pcie"][0].update(sriov=1),
    lambda r: r["sonde_casuali"].update(domande=-1),
    lambda r: r.update(sonde_casuali=[]),
    lambda r: r["smm"]["tempo_secondario"].update(timer_acpi="si"),
    lambda r: r["smm"]["tempo_secondario"].update(finestra_us=None),
    lambda r: r["smm"]["tempo_secondario"].update(tsc_ticks=2**64),
    lambda r: r["overlay"]["cliente"].update(voci=[{"chiave": "a", "valore": "b"}] * 9),
    lambda r: r["overlay"]["cliente"].update(overlay_spento="no"),
    lambda r: r["overlay"]["finestre"][0].update(cattura="nera"),
    lambda r: r["overlay"].update(aiutante_errore="x"),
    lambda r: r["overlay"].update(giri_falliti=-1),
])
def test_un_campo_nuovo_sbagliato_rifiuta_il_rapporto(guasto):
    r = _abi2_residui()
    guasto(r)
    with pytest.raises(ErroreAC):
        R.leggi_rapporto(r)


def test_i_testi_delle_voci_dell_overlay_del_cliente_si_puliscono_e_si_tagliano():
    r = _abi2_residui()
    r["overlay"]["cliente"]["voci"] = [{"chiave": "k`\u200b" + "x" * 500, "valore": "v" * 500}, {"chiave": "a", "valore": "b", "extra": 1}]
    ris = R.leggi_rapporto(r)
    voci = ris.dati["overlay"]["cliente"]["voci"]
    assert len(voci[0]["chiave"]) <= 48 and len(voci[0]["valore"]) <= 48 and "`" not in voci[0]["chiave"] and "\u200b" not in voci[0]["chiave"]
    assert voci[1] == {"chiave": "a", "valore": "b"} and ris.scartati == 1


def test_tpm_e_hwid_d205_si_leggono_e_l_esadecimale_ha_un_tetto():
    r = _abi2()
    r["tpm"].update(ek_pub="ab" * 300, dichiarazione="00ff")
    letto = R.leggi_rapporto(r)
    assert letto.scartati == 0 and letto.mancanti == ()
    assert letto.dati["tpm"]["ek_pub"] == "ab" * 300 and letto.dati["hwid"]["telaio"] == 3
    for cattivo in ("abc", "AB", "zz", "ab" * 2049, 7):
        r["tpm"]["ek_pub"] = cattivo
        with pytest.raises(ErroreAC):
            R.leggi_rapporto(r)
    senza = _abi2()
    del senza["tpm"], senza["hwid"]
    assert R.leggi_rapporto(senza).mancanti == ("tpm", "hwid")
