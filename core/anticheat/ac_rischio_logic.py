"""
core/anticheat/ac_rischio_logic.py
==================================
Punteggio di rischio di un rapporto di iYokai AC (D189, D190 §8): segnali pesati, profili di riferimento per modello di
scheda madre e versione del BIOS (si riempiono da soli con i rapporti puliti), soglie in un solo punto. Il punteggio non
bandisce nessuno: serve a mettere un avviso davanti allo staff (D164). Pesi e soglie sono PROVVISORI fino al confronto
con PC veri (vedi `ac_driver/docs/FIRMWARE_SMM.md` §6).
Funzioni coperte: SPEC D.19 (#179, D189, D190, AC6, D205)
Dipende da: core/anticheat/ac_rapporto_logic.py (RapportoAC)
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from core.ac_rapporto_logic import RapportoAC

# ---------------------------------------------------------------- soglie: l'UNICO punto dove si cambiano
SOGLIA_AVVISO = 40       # da qui un avviso nello storico per lo staff
SOGLIA_ALTO = 70         # da qui l'avviso è «alto» e si propone la conferma dello staff iYokai (mai un ban automatico)
PUNTEGGIO_MASSIMO = 100
PROFILO_MIN_CAMPIONI = 10   # un profilo vale solo dopo tante PERSONE diverse con rapporti puliti...
PROFILO_MIN_QUOTA = 0.8     # ...e solo se la variante più comune è almeno l'80% del totale
PROFILO_MAX_VARIANTI = 20   # per scheda: oltre, le varianti nuove non entrano
PROFILO_MAX_RIGHE = 50_000  # in tutta la tabella
MOVIMENTO_MASSIMO = 20      # i segnali del movimento valgono al più tanto, e solo insieme a un segnale di un'altra categoria

# Segnale -> (peso, categoria). Un segnale che non è qui non pesa (un nome nuovo del programma non gonfia il punteggio).
SEGNALI: dict[str, tuple[int, str]] = {
    # copertura e registro dall'avvio (D188)
    "copertura_avvio_assente": (50, "copertura"), "registro_non_dall_avvio": (45, "copertura"),
    "registro_non_attivo": (40, "copertura"), "registro_non_letto": (30, "copertura"), "registro_eventi_persi": (25, "copertura"),
    "driver_non_a_richiesta": (10, "copertura"), "registro_senza_volume_sistema": (20, "copertura"),
    # integrità del programma e del sistema
    "tentativi_sul_processo_ac": (30, "integrita"), "protezione_processo_non_attiva": (35, "integrita"),
    "integrita_non_letta": (15, "integrita"), "sistema_non_letto": (20, "integrita"), "moduli_non_letti": (15, "integrita"),
    # il servizio ha trovato una manomissione di sé stesso (autocontrollo.c). «servizio_manomesso» è sempre presente (base, da sola
    # supera l'avviso); un debugger sul processo aggiunge; il codice cambiato in memoria pesa di più (prova più forte, da solo è «alto»).
    "servizio_manomesso": (45, "integrita"), "debugger_utente_agganciato": (25, "integrita"),
    "integrita_servizio_fallita": (40, "integrita"),
    "test_signing_attivo": (30, "sistema"), "debug_di_avvio_attivo": (30, "sistema"), "debugger_kernel_attivo": (35, "sistema"),
    "hvci_spento": (5, "sistema"), "protezione_dma_kernel_spenta": (10, "sistema"), "secure_boot_spento": (10, "sistema"),
    "secure_boot_non_leggibile": (5, "sistema"), "uefi_in_setup_mode": (25, "sistema"), "secure_launch_spento": (3, "sistema"),
    "protezione_smm_windows_spenta": (5, "sistema"), "device_guard_non_letto": (5, "sistema"), "elenco_non_valido": (15, "sistema"),
    "driver_vulnerabile_caricato": (45, "sistema"),
    # PCI e PCI Express (D189)
    "dispositivo_dma_noto": (60, "pci"), "id_in_elenco_dma": (60, "pci"), "produttore_fpga": (25, "pci"), "pci_incoerente": (35, "pci"),
    "hwid_incoerente": (30, "pci"), "pcie_configurazione_incoerente": (30, "pci"), "pcie_link_incoerente": (20, "pci"),
    "pcie_ats_abilitato": (15, "pci"), "funzione_windows_assente": (20, "pci"), "bus_master_senza_bar": (15, "pci"),
    "sottosistema_vuoto": (5, "pci"), "classe_non_assegnata": (5, "pci"), "senza_driver": (3, "pci"),
    "dispositivo_con_problema": (3, "pci"), "config_non_leggibile": (10, "pci"), "pci_non_letto": (15, "pci"),
    "pcie_non_letto": (15, "pci"), "iommu_non_dichiarato_dal_firmware": (10, "pci"),
    "smbios_diverso_tra_kernel_e_utente": (35, "firmware"), "firmware_non_letto": (20, "firmware"),
    # firmware e SMM (D187)
    "smi_regolari_e_continue": (30, "firmware"), "smi_periodiche": (20, "firmware"), "smi_non_contate": (10, "firmware"),
    "buchi_su_tutti_i_core": (20, "firmware"), "tempo_rubato_non_misurato": (5, "firmware"), "firmware_smm_non_letto": (15, "firmware"),
    "smram_aperta": (45, "firmware"), "smram_non_attiva": (10, "firmware"), "smram_non_bloccata": (15, "firmware"),
    "smrr_non_attivo": (10, "firmware"), "smm_feature_non_bloccata": (5, "firmware"), "smm_non_bloccata_amd": (10, "firmware"),
    "smm_code_check_spento": (5, "firmware"), "bios_scrivibile": (20, "firmware"), "bios_senza_blocco_scrittura": (10, "firmware"),
    "bios_senza_smm_bwp": (5, "firmware"), "boot_guard_spento": (5, "firmware"), "smi_da_porta_b2": (5, "firmware"),
    "smi_timer_software": (5, "firmware"), "smi_usb_legacy": (3, "firmware"), "wsmt_assente": (3, "firmware"),
    "wsmt_incompleto": (10, "firmware"), "variabili_uefi_non_lette": (10, "firmware"),
    "variabili_uefi_cambiate_in_sessione": (15, "firmware"), "privilegio_uefi_in_programma_esterno": (30, "firmware"),
    "processi_privilegio_uefi_non_letti": (5, "firmware"),
    # sonde sui dispositivi senza driver (D190)
    "sonda_scrittura_accettata": (50, "pci"), "sonda_ripristino_fallito": (20, "pci"), "bar_identita_vuoto": (20, "pci"),
    "sonda_non_eseguita": (3, "pci"), "bar_fuori_risorse": (40, "pci"),   # da solo arriva all'avviso per lo staff
    # overlay (D188)
    "overlay_toccato_da_estraneo": (40, "overlay"), "finestra_esclusa_dalla_cattura": (15, "overlay"),
    "finestra_esclusa_dalla_cattura_sul_gioco": (35, "overlay"), "finestra_trasparente_sul_gioco_non_nota": (25, "overlay"),
    "overlay_sopra_non_nota": (25, "overlay"), "gioco_non_indicato": (5, "overlay"), "overlay_dati_assenti": (10, "overlay"),
    "overlay_handle_non_letti": (10, "overlay"), "overlay_non_letto": (15, "overlay"),
    # residui AC4 (D187, D188, D190): pesi provvisori, solo avvisi per lo staff. Timer ACPI/TSC: nessun segnale finché non ci sono misure su Windows.
    "porta_aer_non_correggibile": (10, "pci"), "pcie_sriov_incoerente": (30, "pci"), "pcie_rom_abilitata": (10, "pci"),
    "pcie_identita_cambiata_nel_tempo": (40, "pci"), "pcie_domanda_falsa_con_risposta": (40, "pci"),
    "tpm_assente": (5, "firmware"), "log_tcg_non_letto": (5, "firmware"),
    "overlay_escluso_non_catturabile": (35, "overlay"), "overlay_cliente_spento_ma_finestra_sul_gioco": (30, "overlay"),
    "overlay_aiutante_risposta_non_valida": (15, "overlay"),
    # dispositivi di input (AC6 voce 1): ID e chip dall'elenco firmato, dispositivi composti, forma del descrittore
    "input_id_noto": (60, "input"), "input_chip_programmabile": (25, "input"), "input_composto_seriale": (30, "input"),
    "input_composto_rete": (35, "input"), "input_composto_archivio": (15, "input"), "input_stringhe_vuote": (5, "input"),
    "input_mouse_doppio": (20, "input"), "input_non_letto": (15, "input"), "input_piu_mouse_attivi": (10, "input"),
    "input_mouse_e_controller_attivi": (10, "input"), "input_dati_desktop_non_validi": (10, "input"),
    "input_movimento_iniettato": (20, "input"), "input_frequenza_oltre_endpoint": (25, "input"),
    # movimento (AC6 voce 2): segnali deboli, non contano mai da soli (vedi `valuta`)
    "input_movimento_troppo_lineare": (10, "movimento"), "input_accelerazione_costante": (10, "movimento"),
    "input_correzioni_impossibili": (10, "movimento"), "input_rapporti_identici_di_fila": (10, "movimento"),
    "input_tempi_fissi": (5, "movimento"),
    # DMA che manca (AC6 voce 3, D190 7.4-7.5): errori dell'IOMMU e identità
    "iommu_errore_cancellato_senza_whea": (40, "pci"), "iommu_errore_da_id_inesistente": (25, "pci"),
    "iommu_errori_nella_sessione": (10, "pci"), "identita_mac_locale": (3, "pci"),
    # confronti tra PC fatti dal server (AC6, core/anticheat/ac_confronti_logic.py)
    "identita_dsn_su_altri_pc": (35, "confronto"), "identita_mac_su_altri_pc": (35, "confronto"),
    "identita_disco_su_altri_pc": (25, "confronto"), "input_seriale_su_altri_pc": (25, "confronto"),
    "identita_oui_insolito": (15, "confronto"), "identita_dsn_non_da_mac": (25, "confronto"),
    "input_descrittore_diverso_dal_modello": (25, "confronto"), "input_stringhe_diverse_dal_modello": (15, "confronto"),
    "bios_impronta_diversa_dalla_versione": (35, "confronto"), "mouse_ps2_insolito_per_la_scheda": (15, "confronto"),
    "emulazione_usb_legacy_insolita_per_la_scheda": (10, "confronto"), "bios_log_tcg_non_valido": (15, "firmware"),
    # TPM e HWID (D205, core/anticheat/ac_tpm_logic.py e core/anticheat/ac_hwid_logic.py): pesi provvisori, solo avvisi per lo staff
    "tpm_quote_assente": (5, "tpm"), "tpm_quote_non_valida": (40, "tpm"), "tpm_quote_nonce_diverso": (40, "tpm"),
    "tpm_pcr_diversi_dal_log": (30, "tpm"), "tpm_ek_assente": (5, "tpm"), "tpm_ek_certificato_non_valido": (30, "tpm"),
    "tpm_ek_radice_sconosciuta": (5, "tpm"), "tpm_ek_emittente_diverso_dal_produttore": (30, "tpm"),
    "tpm_firmware_diverso_dalla_cpu": (35, "tpm"), "tpm_virtuale": (30, "tpm"), "tpm_modulo_esterno": (5, "tpm"),
    "tpm_produttore_sconosciuto": (10, "tpm"), "tpm_dati_incoerenti": (25, "tpm"),
    "tpm_aik_non_legata": (35, "tpm"),
    "tpm_chiave_non_attestata": (30, "tpm"),     # W1: certificazione della chiave del torneo presente ma che non torna
    "tpm_quote_senza_corpo": (10, "tpm"),        # W1: quote con il solo nonce, non legata a questo rapporto
    "tpm_non_attestato": (5, "tpm"),             # W1: manca un pezzo della catena (spesso solo un TPM senza certificato EK)
    "tpm_ek_non_verificato": (25, "tpm"),        # quote legata a un EK senza catena fino a una radice nota (TPM software?)
    "tpm_ek_certificato_assente": (15, "tpm"),   # TPM 2.0 senza certificato EK (né NV né scaricato da Windows)   # quote firmata da una AIK non attivata con l'EK nella sessione (può essere di software)
    "tpm_ek_su_altri_pc": (25, "confronto"), "identita_scheda_su_altri_pc": (35, "confronto"),
    "identita_ram_su_altri_pc": (25, "confronto"), "identita_monitor_su_altri_pc": (5, "confronto"),   # un monitor si presta e si vende
    # D231: chi torna con TPM, Windows e seriali nuovi. I PC tutti uguali di una sala LAN possono dare il primo e il terzo
    "hwid_stessi_modelli_seriali_nuovi": (35, "hwid"), "hwid_disco_stesso_contaore": (45, "hwid"), "tpm_cambiato_piu_volte": (40, "hwid"),
    "hwid_pezzi_di_un_escluso": (60, "hwid"), "hwid_pc_simile_a_un_escluso": (25, "hwid"), "hwid_cpu_incoerente": (30, "hwid"),
    "monitor_edid_non_valido": (10, "hwid"), "hwid_punto_tpm_nuovo_su_pc_usato": (1, "hwid"),
    "tpm_produttore_insolito_per_la_scheda": (15, "confronto"),
    # D235: fuser dello schermo. Il registro lo cambia anche CRU; tutti insieme superano l'avviso, da soli no
    "monitor_edid_sostituito": (3, "hwid"), "monitor_identita_cambiata": (15, "hwid"),
    "monitor_nome_diverso_dal_modello": (10, "confronto"), "monitor_ddc_diverso_dal_modello": (5, "confronto"),
    "hwid_cambiati_senza_reinstallazione": (30, "hwid"), "hwid_incoerenti": (30, "hwid"),
    "hwid_machine_guid_cambiato_da_solo": (25, "hwid"),
    # D205-bis: punti che coincidono (TPM cambiato o non di serie, Windows recente, ID cambiati dopo, tempi brevi, driver tolti);
    # il peso è nel conteggio, i punti (peso 1) sono il dettaglio per lo staff
    "hwid_coincidenze_2": (20, "hwid"), "hwid_coincidenze_3": (40, "hwid"), "hwid_coincidenze_4": (60, "hwid"),
    "hwid_punto_tpm_cambiato": (1, "hwid"), "hwid_punto_tpm_non_di_serie": (1, "hwid"), "hwid_punto_windows_recente": (1, "hwid"),
    "hwid_punto_id_cambiati_dopo": (1, "hwid"), "hwid_punto_tempi_brevi": (1, "hwid"), "hwid_punto_tracce_driver": (1, "hwid"),
    # segnali che il server aggiunge da solo
    "rapporto_abi_vecchio": (10, "server"), "campi_sconosciuti": (5, "server"),
    "profilo_acpi_diverso": (30, "profilo"), "profilo_registri_diversi": (20, "profilo"),
}
for _s in ("copertura", "registro", "pcie", "smm", "overlay", "input", "iommu", "identita", "bios_impronta", "tpm", "hwid"):
    SEGNALI[f"sezione_mancante_{_s}"] = (25, "server")

# Tavole ACPI stabili per scheda e BIOS (le altre cambiano da PC a PC e non entrano nel profilo).
TAVOLE_PROFILO = ("DMAR", "IVRS", "FACP", "MCFG", "HPET", "WSMT")
REGISTRI_PROFILO = ("smm_feature_control", "smrr_mask", "host_smramc", "bios_cntl", "amd_hwcr", "boot_guard")


@dataclass(frozen=True)
class Segnale:
    nome: str
    peso: int
    categoria: str


@dataclass(frozen=True)
class Valutazione:
    punteggio: int
    livello: str                 # ok | avviso | alto
    segnali: tuple[Segnale, ...]  # ordinati dal più pesante: sono quelli che lo staff legge


def livello(punteggio: int) -> str:
    return "alto" if punteggio >= SOGLIA_ALTO else "avviso" if punteggio >= SOGLIA_AVVISO else "ok"


def da_avvisare(nuovo: str, precedente: str | None) -> bool:
    """Si avvisa lo staff solo quando il livello sale (il primo avviso, poi l'eventuale «alto»): niente messaggi a ogni rapporto."""
    ordine = {None: -1, "ok": 0, "avviso": 1, "alto": 2}
    return nuovo != "ok" and ordine[nuovo] > ordine.get(precedente, -1)


def segnali_leggibili(segnali, massimo: int = 6, testo=None) -> str:
    """
    I segnali per lo staff, dal più pesante: testo breve e peso, al massimo `massimo` (gli altri come «+N»). `testo(nome)` dà la frase
    nella lingua dello staff (chiavi `ac_segnale_*`); senza, il nome con gli spazi.
    """
    righe = [f"{(testo(s['nome']) if testo else s['nome'].replace('_', ' '))} ({s['peso']})" for s in segnali[:massimo]]
    if len(segnali) > massimo:
        righe.append(f"+{len(segnali) - massimo}")
    return ", ".join(righe)


def _ordina(segnali: list[Segnale]) -> tuple[Segnale, ...]:
    return tuple(sorted(segnali, key=lambda s: (-s.peso, s.nome)))


def punteggio_da_segnali(segnali) -> int:
    """
    Somma dei pesi, con un tetto. I segnali del movimento (AC6) sono deboli: contano al più `MOVIMENTO_MASSIMO` e solo se c'è
    almeno un segnale di un'altra categoria. Lo staff li vede comunque nell'elenco.
    """
    altri = sum(s.peso for s in segnali if s.categoria != "movimento")
    movimento = min(MOVIMENTO_MASSIMO, sum(s.peso for s in segnali if s.categoria == "movimento"))
    return min(PUNTEGGIO_MASSIMO, altri + (movimento if altri > 0 else 0))


# ---------------------------------------------------------------- profilo della scheda madre e del BIOS
def _acpi_stabile(dati: dict) -> dict[str, str]:
    tavole = ((dati.get("firmware") or {}).get("acpi")) or []
    return {t["firma"]: t["sha256"] for t in tavole if t.get("firma") in TAVOLE_PROFILO and t.get("sha256") and not t.get("doppia")}


def _registri_stabili(dati: dict) -> dict:
    reg = (dati.get("smm") or {}).get("registri") or {}
    return {k: reg[k] for k in REGISTRI_PROFILO if k in reg and reg[k] is not None}


def chiave_profilo(dati: dict) -> str | None:
    """
    Chi è la scheda: CPU (produttore, famiglia, modello) più l'impronta delle tavole ACPI stabili. None se mancano i dati
    per dirlo (rapporto ABI 1, firmware o CPU non letti): senza chiave non c'è profilo e non c'è confronto.
    """
    cpu = (dati.get("smm") or {}).get("cpu") or {}
    acpi = _acpi_stabile(dati)
    if not cpu or not acpi or not {"DMAR", "IVRS"} & set(acpi):
        return None
    base = json.dumps([cpu.get("produttore"), cpu.get("famiglia"), cpu.get("modello"), sorted(acpi.items())], separators=(",", ":"))
    return hashlib.sha256(("profilo:" + base).encode("utf-8")).hexdigest()


def variante_profilo(dati: dict) -> tuple[dict, str]:
    """`(contenuto, impronta)`: ciò che il profilo ricorda di questo rapporto, e la sua impronta."""
    contenuto = {"acpi": _acpi_stabile(dati), "registri": _registri_stabili(dati)}
    return contenuto, hashlib.sha256(json.dumps(contenuto, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def profilo_di_riferimento(varianti) -> dict | None:
    """
    `varianti`: righe `{contenuto, campioni}` della stessa chiave. Il riferimento è la variante più comune se i rapporti puliti
    sono almeno `PROFILO_MIN_CAMPIONI` e quella variante ne ha almeno `PROFILO_MIN_QUOTA`. Altrimenti None: ancora si impara.
    """
    righe = [(r["contenuto"] if isinstance(r["contenuto"], dict) else json.loads(r["contenuto"]), r["campioni"]) for r in varianti]
    totale = sum(c for _, c in righe)
    if totale < PROFILO_MIN_CAMPIONI:
        return None
    contenuto, campioni = max(righe, key=lambda r: r[1])
    return contenuto if campioni / totale >= PROFILO_MIN_QUOTA else None


def segnali_del_profilo(dati: dict, riferimento: dict | None) -> list[Segnale]:
    """Differenze tra il rapporto e il profilo maturo della stessa scheda e dello stesso BIOS."""
    if riferimento is None:
        return []
    contenuto, _ = variante_profilo(dati)
    trovati = []
    if contenuto["acpi"] != riferimento.get("acpi"):
        trovati.append(Segnale("profilo_acpi_diverso", *SEGNALI["profilo_acpi_diverso"]))
    ref_registri = riferimento.get("registri") or {}
    if contenuto["registri"] and ref_registri and contenuto["registri"] != ref_registri:
        trovati.append(Segnale("profilo_registri_diversi", *SEGNALI["profilo_registri_diversi"]))
    return trovati


# ---------------------------------------------------------------- valutazione
def valuta(rapporto: RapportoAC, riferimento: dict | None = None, confronti=()) -> Valutazione:
    """
    Il punteggio del rapporto: i segnali del programma (solo quelli con un peso), quelli del server, quelli del profilo e i nomi
    in `confronti` (confronti tra PC, `core/anticheat/ac_confronti.py`).
    """
    trovati: dict[str, Segnale] = {}
    for nome in confronti:
        if nome in SEGNALI:
            trovati[nome] = Segnale(nome, *SEGNALI[nome])
    for nome in rapporto.dati.get("segnali") or []:
        if nome in SEGNALI:
            trovati[nome] = Segnale(nome, *SEGNALI[nome])
    if rapporto.abi < 2:
        trovati["rapporto_abi_vecchio"] = Segnale("rapporto_abi_vecchio", *SEGNALI["rapporto_abi_vecchio"])
    if rapporto.scartati:
        trovati["campi_sconosciuti"] = Segnale("campi_sconosciuti", *SEGNALI["campi_sconosciuti"])
    for sezione in rapporto.mancanti:
        nome = f"sezione_mancante_{sezione}"
        trovati[nome] = Segnale(nome, *SEGNALI[nome])
    for s in segnali_del_profilo(rapporto.dati, riferimento):
        trovati[s.nome] = s
    ordinati = _ordina(list(trovati.values()))
    punti = punteggio_da_segnali(ordinati)
    return Valutazione(punti, livello(punti), ordinati)


def rapporto_pulito_per_profilo(rapporto: RapportoAC, valutazione: Valutazione) -> bool:
    """Solo un rapporto ABI 2 senza nessun segnale può insegnare qualcosa al profilo."""
    return rapporto.abi >= 2 and not valutazione.segnali and not rapporto.mancanti and not rapporto.dati.get("segnali")
