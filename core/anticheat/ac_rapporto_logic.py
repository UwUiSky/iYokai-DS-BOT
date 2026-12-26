"""
core/anticheat/ac_rapporto_logic.py
===================================
Controllo del rapporto di iYokai AC (ABI 1 e ABI 2): solo i campi dichiarati, tipi e tetti di dimensione, testi puliti,
campi sconosciuti scartati. Un rapporto ABI 1 (senza copertura, registro, PCIe, SMM e overlay) resta valido.
TPM (quote, EK, log) e HWID (D205) sono sezioni ABI 2: i blob binari arrivano in esadecimale con un tetto.
Funzioni coperte: SPEC D.17 (#179, D164, D187-D190, AC6, D205)
Dipende da: core/anticheat/iyokai_ac_logic.py (pulisci, ErroreAC)
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from core.iyokai_ac_logic import ErroreAC, pulisci

MAX_BYTE_RAPPORTO = 1024 * 1024
MAX_EVENTI_TENUTI = 300  # del registro si tengono i primi 300 eventi: il resto è nei totali
ABI_ACCETTATE = (1, 2)
# Le sezioni che un rapporto ABI 2 deve avere: se mancano, chi le toglie non la passa liscia (le legge il punteggio).
SEZIONI_ABI2 = ("copertura", "registro", "pcie", "smm", "overlay", "input", "iommu", "identita", "bios_impronta", "tpm", "hwid")
ERRORE = "ac_rapporto_non_valido"

_HEX64 = re.compile(r"[0-9a-f]{64}")
_HEX = re.compile(r"(?:[0-9a-f]{2})*")
_NONCE = _HEX64
_NOME_SEGNALE = re.compile(r"[a-z0-9_]{1,64}")

# Tipi dei campi: "b" bool, "u" intero senza segno, "i" intero con segno, "s<N>" testo, "h" SHA-256 esadecimale,
# "x<N>" byte in esadecimale minuscolo (al massimo N byte).
# Un `?` davanti = può essere null. Un dizionario = oggetto, ("l", massimo, voce) = elenco, ("sig",) = nomi di segnali.
_SEGNALI = ("sig",)
_SPEC_SISTEMA = {"ci_opzioni": "?u", "dma_kernel": "?b", "secure_boot": "?b", "setup_mode": "?b", "debugger_kernel": "b",
                 "driver_avvio": "u"}
_SPEC = {
    "versione": "u", "nonce": "h", "ora_unix": "u",
    "driver": {"versione": "s20", "abi": "u", "variante": "?h"},  # variante: SHA-256 dei file di questo scaricamento (D172)
    "sistema": ("?", _SPEC_SISTEMA),
    "copertura": {"torneo_aperto": "b", "tipo_avvio": "?u", "caricato_dopo_secondi": "?u", "partito_con_windows": "b",
                  "riavvio_necessario": "b", "rinvii": "u"},
    "registro": {
        "attivo": "b", "processi": "b", "immagini": "b", "moduli_all_avvio": "b", "volume_sistema": "b", "avvio_unix": "?u", "totale": "u",
        "sovrascritti_driver": "u", "mancanti": "u", "immagini_non_registrate": "u", "omessi_nel_rapporto": "u",
        "primo_evento_ms": "?u",
        "eventi": ("l", 1500, {"t_ms": "u", "tipo": "s24", "pid": "u", "padre": "u", "dimensione": "u", "kernel": "b",
                               "percorso": "?s260"}),
    },
    "integrita": ("?", {"protezione_attiva": "b", "ob_stato": "i", "aperture_processo_ridotte": "u",
                        "aperture_thread_ridotte": "u", "ultimo_pid": "u"}),
    "firmware": ("?", {
        "smbios_sha256": "?h", "smbios_lunghezza": "u", "smbios_utente_sha256": "?h", "smbios_coerente": "?b",
        "dmar": "b", "dmar_flag": "u", "ivrs": "b", "ivrs_info": "u", "acpi_totale": "u",
        "acpi": ("l", 64, {"firma": "s4", "lunghezza": "u", "sha256": "?h", "doppia": "b"}),
        "bios": ("?", {"produttore": "?s64", "versione": "?s64", "data": "?s16"}),  # SMBIOS tipo 0
        "tpm_presente": "?b", "log_tcg_lunghezza": "?u", "log_tcg_sha256": "?h",  # log TCG letto con TBS (la quote è nella sezione tpm)
    }),
    "pci": ("l", 256, {"bus": "u", "dispositivo": "u", "funzione": "u", "ven": "u", "dev": "u", "sub_ven": "u",
                       "sub_dev": "u", "classe": "u", "rev": "u", "driver": "b", "problema": "?u", "hwid": "s200",
                       "segnali": _SEGNALI}),
    "pci_totale": "u", "pci_letto": "b",
    "pcie": ("l", 128, {"bus": "u", "dispositivo": "u", "funzione": "u", "tipo_porta": "u", "velocita": "u",
                        "velocita_max": "u", "larghezza": "u", "larghezza_max": "u", "spazio_esteso": "b",
                        "capacita_estese": ("l", 64, "u"), "funzione_windows": "s20", "segnali": _SEGNALI,
                        "vpd": "?b", "rom_registro": "?u", "rom_abilitata": "?b", "sriov": "?b", "sriov_acceso": "?b", "sriov_totali": "?u",
                        "sriov_attivi": "?u", "sriov_id_vf": "?u", "firma_capacita": "?u", "compatibile_xilinx7": "?b", "aer_porta": "?u"}),
    "sonde_accese": "b",
    # Le domande a tempi casuali sulle funzioni senza driver: vere e false, con quante hanno avuto una risposta che non doveva esserci.
    "sonde_casuali": ("?", {"domande": "u", "vere": "u", "false": "u", "diverse_da_prima": "u", "false_con_risposta": "u"}),
    "sonde": ("l", 128, {"bus": "u", "dispositivo": "u", "funzione": "u", "eseguita": "b", "flag": "u", "bar_letti": "u",
                         "latenza": ("l", 3, "u"), "bar_parole": ("l", 6, ("l", 16, "u"))}),
    "smm": {
        "letto": "b", "fuori_torneo": "b", "base_acpi_confermata": "?b",
        # Seconda sorgente di tempo: la soglia non c'è ancora (servono misure su Windows), il dato si registra e basta.
        "tempo_secondario": ("?", {"timer_acpi": "b", "pmt_ticks": "?u", "tsc_ticks": "?u", "finestra_us": "u", "aperf": "?u", "mperf": "?u",
                                   "kbc_0x64": "?u"}),
        "cpu": {"produttore": "s8", "famiglia": "u", "modello": "u", "hypervisor": "b", "core": "u"},
        "smi": {"contatore_valido": "b", "con_contatore_prestazioni": "b", "contatore_occupato": "b", "totale_viste": "u",
                "media_al_secondo_x1000": "u", "massimo_al_secondo_x1000": "u", "deviazione_x1000": "u",
                "coefficiente_x1000": "u", "intervalli": "u", "intervalli_con_smi": "u", "contatore_azzerato": "u",
                "regolare": "b", "letture": "u", "letture_fallite": "u"},
        "buchi": {"misure": "u", "misure_fallite": "u", "core_validi": "u", "globali_ultima": "u", "globali_totali": "u",
                  "lunghezza_max_us": "u", "lunghezza_tot_us": "u", "tsc_khz": "u"},
        "registri": {"msr_letti": "u", "boot_guard": "u", "smm_feature_control": "u", "smrr_mask": "u", "amd_hwcr": "u",
                     "host_smramc": "?u", "bios_cntl": "?u", "smi_en": "?u", "pm_base": "u",
                     "protezioni": ("l", 32, "s40")},
    },
    "wsmt": {"presente": "b", "buffer_fissi": "b", "puntatori_annidati": "b", "risorse_di_sistema": "b"},
    "device_guard": {"letto": "b", "vbs": "i", "hvci": "b", "secure_launch": "b", "smm_misurata": "b"},
    "privilegio_uefi": ("l", 32, {"pid": "u", "nome": "s64", "percorso": "s260", "di_windows": "b"}),
    "privilegio_uefi_totale": "u",
    "uefi": {"letto": "b", "totale": "u", "cambi_nella_sessione": "u", "nuove_dopo_l_avvio": "u", "troncato": "b",
             "variabili": ("l", 256, {"guid": "s40", "nome": "s128", "nuova": "b"})},
    "overlay": {
        "letto": "b", "fuori_torneo": "b", "dati_letti": "b", "dati_sha256": "?h", "righe_scartate": "u", "gioco_pid": "u",
        "gioco_con_finestra": "b", "giri": "u", "scansioni": "u", "scansioni_fallite": "u", "oggetti_non_apribili": "u",
        "pipe_presenti": "u", "finestre_scartate": "u",
        # Le impostazioni dell'overlay di Discord sul PC: `voci` sono coppie chiave/valore già ripulite dal servizio (testi corti).
        "aiutante_errore": "?u", "giri_falliti": "?u",  # aiutante: 0 riuscito, 1 nessun utente, 2 file assente, 3 lancio fallito, 4 tempo scaduto, 5 forma non valida
        "cliente": ("?", {"letto": "b", "overlay_spento": "?b", "voci": ("l", 8, {"chiave": "s48", "valore": "s48"})}),
        "finestre": ("l", 64, {"pid": "u", "exe": "s64", "classe": "s64", "affinita": "u", "copertura_percento": "u",
                               "esclusa_dalla_cattura": "b", "trasparente": "b", "in_primo_piano": "b",
                               "programma_noto": "b", "cattura": "?u", "viste": "u", "primo_ms": "u", "ultimo_ms": "u"}),
        "oggetti": ("l", 64, {"overlay": "s64", "oggetto": "s64", "tipo": "u", "apribile": "b",
                              "proprietari": ("l", 16, {"pid": "u", "exe": "s64", "estraneo": "b"})}),
    },
    # Dispositivi di input (AC6): forma dei descrittori, ID, seriale solo come SHA-256; dal Desktop (INPUT, D197) solo tempi e conteggi del movimento.
    "input": ("?", {
        "letto": "b", "fuori_torneo": "b", "giri": "u", "giri_falliti": "u", "rifiutati": "u", "mouse_attivi_max": "u",
        "controller_attivi_max": "u", "giri_mouse_e_controller": "u",
        "dispositivi": ("l", 32, {"vid": "u", "pid": "u", "bcd": "u", "velocita": "u", "tipo": "u", "interfacce": "u", "hid": "u",
                                  "descrittore_letto": "b", "impronta": "u", "impronta_stringhe": "u", "seriale_sha256": "?h",
                                  "seriale_formato": "u", "periodo_us": "u", "volte": "u", "segnali": _SEGNALI}),
        "attivi": ("l", 16, {"vid": "u", "pid": "u", "tipo": "u", "giri": "u", "rapporti": "u", "intervalli": "u", "media_us": "u",
                             "cv_x1000": "u", "min_us": "u", "tratti": "u", "lineari": "u", "acc_costante": "u", "scatti": "u",
                             "inversioni": "u", "uguali": "u", "segnali": _SEGNALI}),
    }),
    # IOMMU letto a tempi casuali e confrontato con WHEA (AC6, D190 7.4). Solo conteggi e sorgenti (bus/dispositivo/funzione).
    "iommu": ("?", {
        "fuori_torneo": "b", "letture": "u", "letture_fallite": "u", "whea_non_letto": "u", "hypervisor": "b", "unita": "u",
        "unita_lette": "u", "errori_nuovi": "u", "cancellati_senza_whea": "u", "eventi_amd_mossi": "u",
        "sorgenti": ("l", 16, {"sid": "u", "volte": "u", "dispositivo_presente": "b"}),
    }),
    # Identità per i cloni (AC6, D190 7.5): solo SHA-256 con il modello davanti, OUI e formato. Mai valori in chiaro.
    "identita": {
        "pci_letto": "b",
        "dsn": ("l", 32, {"ven": "u", "dev": "u", "classe": "u", "sha256": "h", "oui": "u", "da_mac": "b"}),
        "mac": ("l", 16, {"ven": "u", "dev": "u", "usb": "b", "sha256": "h", "oui": "u", "locale": "b"}),
        "dischi": ("l", 16, {"bus": "u", "modello": "s40", "seriale_sha256": "?h", "seriale_formato": "u",
                               "ore": "?u", "cicli": "?u", "scritti": "?u"}),   # contaore del disco (NVMe, D231)
    },
    # Schede madri modificate (K2Mobo, AC6, D187 7.1): SHA-256 degli eventi del PCR0, modello della scheda, mouse PS/2.
    "bios_impronta": ("?", {
        "log_tcg_letto": "b", "log_tcg_valido": "b", "algoritmo": "?u", "eventi_pcr0": "u", "pcr0_sha256": "?h",
        "scheda": ("?", {"produttore": "s64", "prodotto": "s64"}), "mouse_ps2": "?b", "mouse_ps2_presenti": "u",
    }),
    # TPM (D205): quote dei PCR 0-7 col nonce del rapporto (dichiarazione di Windows), chiave di attestazione (IdBinding),
    # EK pubblico e certificato EK, costruttore e firmware, impronte SHA-256 degli eventi dei PCR 0-7 dal log TCG.
    "tpm": ("?", {
        "presente": "b", "versione": "?u", "interfaccia": "?u", "produttore": "?u", "vendor": "?s20", "firmware": "?u",
        "ek_pub": "?x2048", "ek_certificato": "?x8192", "aik": "?x8192", "dichiarazione": "?x8192",
        "chiave_attestata": "?x8192", "errore": "?u", "stato": "?u",
        "log_algoritmo": "?u", "log_localita": "?u", "log_troncato": "b",
        "log_eventi": ("l", 1024, {"pcr": "u", "d": "h"}),
    }),
    # Identificativi del PC (D205): solo SHA-256 (il server li rifà in HMAC), telaio SMBIOS e valori di fabbrica segnati.
    # Tracce dei cambi dopo l'installazione di Windows (D205-bis): solo ore e conteggi.
    "hwid": ("?", {"letto": "b", "sistema_seriale": "?h", "scheda_seriale": "?h", "uuid": "?h", "segnaposto": "u", "telaio": "?u",
                   "machine_guid": "?h", "installazione": "?h", "installazione_ore": "?u", "aggiornamento": "?b",
                   "discord_dopo_ore": "?u", "mac_sovrascritti": "u", "driver_senza_file": "u", "servizi_dopo": "?u",
                   "setupapi": ("?", {"sezioni_dopo": "u", "tpm_dopo": "u", "disco_dopo": "u", "tpm_primo_dopo_ore": "?u"}),
                   "dispositivi": ("l", 3, {"classe": "s16", "presenti": "u", "tolti": "u", "nuovi_dopo": "u",
                                            "primo_dopo_ore": "?u"}),
                   # D231: RAM, monitor e processore. Modelli in chiaro, seriali solo SHA-256.
                   "pezzi": ("?", {"cpu_coerente": "?b",
                                   "ram": ("l", 16, {"modello": "s40", "mb": "u", "seriale_sha256": "?h"}),
                                   "monitor": ("l", 8, {"modello": "s8", "seriale_sha256": "?h", "valido": "b", "sostituito": "b",
                                                        "nome": "s13", "struttura": "?h"}),   # D235: EDID senza identità
                                   "ddc": ("l", 8, {"modello": "s8", "modello_ddc": "u", "controllore": "u"})})}),
    "moduli": ("l", 512, {"percorso": "s260", "dimensione": "u", "sha256": "?h", "vulnerabile_noto": "b"}),
    "moduli_totale": "u",
    "elenco": {"stato": "s32", "data": "?s10", "sha256": "?h"},
    "segnali": _SEGNALI,
}


@dataclass(frozen=True)
class RapportoAC:
    abi: int
    dati: dict          # il rapporto ripulito: solo campi noti
    scartati: int       # quanti campi sconosciuti sono stati tolti
    mancanti: tuple     # sezioni che un rapporto ABI 2 doveva avere e non ha


class _Conto:
    scartati = 0


def _errore() -> ErroreAC:
    return ErroreAC(ERRORE)


def _foglia(tipo: str, valore):
    if tipo.startswith("?"):
        if valore is None:
            return None
        tipo = tipo[1:]
    if tipo == "b":
        if not isinstance(valore, bool):
            raise _errore()
        return valore
    if tipo in ("u", "i"):
        minimo = 0 if tipo == "u" else -(2**63)
        if isinstance(valore, bool) or not isinstance(valore, int) or not minimo <= valore < 2**64:
            raise _errore()
        return valore
    if tipo == "h":
        if not isinstance(valore, str) or not _HEX64.fullmatch(valore):
            raise _errore()
        return valore
    if tipo.startswith("x"):
        if not isinstance(valore, str) or len(valore) > 2 * int(tipo[1:]) or not _HEX.fullmatch(valore):
            raise _errore()
        return valore
    if tipo.startswith("s"):
        if not isinstance(valore, str):
            raise _errore()
        return pulisci(valore, int(tipo[1:]))
    raise ValueError(tipo)  # errore di programmazione nello schema dei campi


def _pulisci_valore(spec, valore, conto: _Conto):
    if isinstance(spec, str):
        return _foglia(spec, valore)
    if isinstance(spec, dict):
        return _oggetto(spec, valore, conto)
    if spec == _SEGNALI:
        if not isinstance(valore, list) or len(valore) > 64:
            raise _errore()
        nomi = []
        for nome in valore:
            if not isinstance(nome, str) or not _NOME_SEGNALE.fullmatch(nome):
                raise _errore()
            nomi.append(nome)
        return nomi
    if spec[0] == "?":
        return None if valore is None else _pulisci_valore(spec[1], valore, conto)
    _, massimo, voce = spec
    if not isinstance(valore, list) or len(valore) > massimo:
        raise _errore()
    return [_pulisci_valore(voce, v, conto) for v in valore]


def _oggetto(spec: dict, valore, conto: _Conto) -> dict:
    if not isinstance(valore, dict):
        raise _errore()
    pulito = {}
    for chiave, v in valore.items():
        if chiave not in spec:
            conto.scartati += 1
            continue
        pulito[chiave] = _pulisci_valore(spec[chiave], v, conto)
    return pulito


def variante_del_rapporto(rapporto: RapportoAC | None) -> str | None:
    """L'impronta della variante dichiarata dal programma, se c'è."""
    return None if rapporto is None else (rapporto.dati.get("driver") or {}).get("variante")


def leggi_rapporto(dati: object) -> RapportoAC:
    """
    Il rapporto che arriva dal programma, ripulito. Solleva `ErroreAC("ac_rapporto_non_valido")` se: non è un oggetto,
    è oltre 1 MB, la versione non è 1, il nonce non è di 64 caratteri esadecimali, l'ABI non è 1 o 2, un campo noto ha il
    tipo sbagliato o un elenco supera il suo tetto. I campi sconosciuti si scartano (e si contano).
    """
    if not isinstance(dati, dict):
        raise _errore()
    try:
        grezzo = json.dumps(dati, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    except (TypeError, ValueError, RecursionError):
        raise _errore() from None
    if len(grezzo) > MAX_BYTE_RAPPORTO:
        raise _errore()
    conto = _Conto()
    pulito = _oggetto(_SPEC, dati, conto)
    if pulito.get("versione") != 1 or not _NONCE.fullmatch(pulito.get("nonce", "")):
        raise _errore()
    abi = (pulito.get("driver") or {}).get("abi")
    if abi not in ABI_ACCETTATE:
        raise _errore()
    registro = pulito.get("registro")
    if registro and len(registro.get("eventi", [])) > MAX_EVENTI_TENUTI:
        registro["eventi"] = registro["eventi"][:MAX_EVENTI_TENUTI]
    mancanti = tuple(s for s in SEZIONI_ABI2 if s not in pulito) if abi >= 2 else ()
    return RapportoAC(abi=abi, dati=pulito, scartati=conto.scartati, mancanti=mancanti)
