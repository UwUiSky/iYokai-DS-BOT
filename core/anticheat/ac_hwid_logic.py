"""
core/anticheat/ac_hwid_logic.py
===============================
HWID cambiati o falsificati (D205, D205-bis): impronte HMAC degli identificativi del PC (EK del TPM, seriali e UUID SMBIOS,
dischi interni, MAC delle schede fisiche, MachineGuid e data di installazione di Windows) e confronto con le sessioni
precedenti della stessa persona. La reinstallazione pulita NON scagiona (D205-bis): lo schema di uno «spoofer» è TPM cambiato
(spesso fTPM -> discreto o esterno), Windows appena installato, identificativi DELLA MACCHINA cambiati DOPO l'installazione
(SMBIOS, MachineGuid, disco di sistema interno, scheda di rete integrata) e poco tempo tra installazione, Discord e cambio.
Si contano i punti che coincidono (servono almeno il TPM o un ID della macchina cambiati): più punti, più peso, e il dettaglio
di ogni punto va allo staff. Una reinstallazione normale, anche con periferiche esterne, driver RST/VMD, VPN o strumenti come
CPU-Z, non arriva mai a 2 coincidenze: le periferiche esterne non sono ID della macchina, i tempi contano solo con un ID
cambiato, i driver tolti sono solo un dettaglio, un aggiornamento di funzionalità non è un Windows nuovo.
Restano i segnali di D205: ID cambiati con la stessa installazione, MachineGuid cambiato da solo, SMBIOS nuovi con lo stesso EK.
Mai valori in chiaro: solo HMAC-SHA256 con la chiave segreta del server. Solo segnali per lo staff (D164, D190).
Funzioni pure: i dati li legge e scrive `core/anticheat/ac_hwid.py`.
Funzioni coperte: SPEC D.19 (#179, D205, D205-bis)
"""

from __future__ import annotations

import hashlib
import hmac
import re

FORTI = ("ek", "sistema_seriale", "scheda_seriale", "uuid")   # cambiano solo cambiando pezzi importanti
SMBIOS = ("sistema_seriale", "scheda_seriale", "uuid")
INSIEMI = ("dischi", "mac")                                   # cambiano anche per un disco o una scheda di rete nuovi
MAX_VOCI_INSIEME = 16
# Bit di `hwid.segnaposto`: il valore SMBIOS è vuoto o di fabbrica («To be filled by O.E.M.»), quindi non identifica.
BIT_SEGNAPOSTO = {"sistema_seriale": 1, "scheda_seriale": 2, "uuid": 4}

# Soglie (provvisorie, D205-bis): «da poco» e «poco tempo».
ORE_WINDOWS_RECENTE = 48
ORE_CAMBIO_RAPIDO = 48
ORE_DISCORD_RAPIDO = 2
PUNTI = ("tpm_cambiato", "tpm_non_di_serie", "windows_recente", "id_cambiati_dopo", "tempi_brevi", "tracce_driver")
NECESSARI = ("tpm_cambiato", "id_cambiati_dopo")        # senza uno di questi non c'è schema (reinstallare da soli è normale)
DETTAGLI = ("tracce_driver",)                           # si mostrano allo staff ma non contano tra le coincidenze
# Classi della sezione `hwid.dispositivi` (servizio con DIGCF_PRESENT, «rimovibile» sui nodi padre, tolti in finestra).
CLASSI_MACCHINA = ("disco_sistema", "rete_pci")
# STORAGE_BUS_TYPE (ntddstor.h) dei dischi che non identificano la macchina: 1394, Fibre, USB, iSCSI, SD, MMC, Virtual,
# FileBackedVirtual (VHD), Spaces.
BUS_ESTERNI = {4, 6, 7, 9, 12, 13, 14, 15, 16}
TIPI_NON_DI_SERIE = ("discreto", "discreto_di_serie", "modulo_esterno")

SEGNALI = ("hwid_cambiati_senza_reinstallazione", "hwid_incoerenti", "hwid_machine_guid_cambiato_da_solo",
           "hwid_coincidenze_2", "hwid_coincidenze_3", "hwid_coincidenze_4") + tuple(f"hwid_punto_{p}" for p in PUNTI)

_HEX64 = re.compile(r"[0-9a-f]{64}")


def _hmac(chiave: bytes, tipo: str, valore: str) -> str:
    return hmac.new(chiave, f"hwid|{tipo}|{valore}".encode("utf-8"), hashlib.sha256).hexdigest()


def impronte(dati: dict, chiave: bytes | None) -> dict | None:
    """Le impronte HMAC del rapporto, o None senza chiave o senza nessun identificativo."""
    if not chiave:
        return None
    hwid = dati.get("hwid") or {}
    tpm = dati.get("tpm") or {}
    identita = dati.get("identita") or {}
    uscita: dict = {}
    if isinstance(tpm.get("ek_pub"), str) and tpm["ek_pub"]:
        uscita["ek"] = _hmac(chiave, "ek", hashlib.sha256(tpm["ek_pub"].encode("ascii")).hexdigest())
    segnaposto = hwid.get("segnaposto") if isinstance(hwid.get("segnaposto"), int) else 0
    for nome in SMBIOS + ("machine_guid", "installazione"):
        valore = hwid.get(nome)
        if isinstance(valore, str) and _HEX64.fullmatch(valore) and not segnaposto & BIT_SEGNAPOSTO.get(nome, 0):
            uscita[nome] = _hmac(chiave, nome, valore)
    dischi = {d["seriale_sha256"] for d in identita.get("dischi") or []
              if _HEX64.fullmatch(d.get("seriale_sha256") or "") and d.get("bus") not in BUS_ESTERNI}
    mac = {m["sha256"] for m in identita.get("mac") or []          # niente MAC locali (VPN, virtuali) né USB
           if not m.get("locale") and not m.get("usb") and _HEX64.fullmatch(m.get("sha256") or "")}
    for nome, valori in (("dischi", dischi), ("mac", mac)):
        if valori:
            uscita[nome] = sorted(_hmac(chiave, nome, v) for v in valori)[:MAX_VOCI_INSIEME]
    return uscita or None


def _cambiato(prima: dict, ora: dict, nome: str) -> bool | None:
    """True/False se il valore c'è in tutte e due le sessioni; None se manca in una (non si giudica)."""
    a, b = prima.get(nome), ora.get(nome)
    if not a or not b:
        return None
    if nome in INSIEMI:
        return not set(a) & set(b)                    # cambiato solo se non resta nemmeno un valore di prima
    return a != b


def confronta(prima: dict | None, ora: dict | None, tipo_tpm: str | None = None) -> list[str]:
    """
    Segnali di D205 tra l'ultima sessione (`prima`) e questa (`ora`). Con la stessa installazione di Windows un ID «forte»
    cambiato è un cambio dopo l'installazione. Con una reinstallazione il giudizio passa a `coincidenze` (D205-bis).
    """
    if not prima or not ora:
        return []
    guid, data = _cambiato(prima, ora, "machine_guid"), _cambiato(prima, ora, "installazione")
    segnali = set()
    if guid and data is False:
        segnali.add("hwid_machine_guid_cambiato_da_solo")
    if data is False and any(_cambiato(prima, ora, n) for n in FORTI):
        segnali.add("hwid_cambiati_senza_reinstallazione")
    smbios = [n for n in SMBIOS if _cambiato(prima, ora, n)]
    if smbios and _cambiato(prima, ora, "ek") is False and tipo_tpm != "modulo_esterno":
        segnali.add("hwid_incoerenti")               # scheda «nuova» con lo stesso TPM: il TPM saldato o nella CPU non si sposta
    if _cambiato(prima, ora, "ek") and all(_cambiato(prima, ora, n) is False for n in SMBIOS) \
            and tipo_tpm == "firmware_cpu" and data is False:
        segnali.add("hwid_incoerenti")               # EK della CPU nuovo ma scheda identica, con lo stesso Windows
    return sorted(segnali)


def _n(valore) -> int:
    return valore if isinstance(valore, int) and not isinstance(valore, bool) else 0


def _poco(valore, soglia: int) -> bool:
    return isinstance(valore, int) and not isinstance(valore, bool) and valore <= soglia


def punti(prima: dict | None, ora: dict | None, prima_installazione: dict | None, tipo_tpm: str | None,
          tracce: dict | None) -> list[str]:
    """
    I punti di D205-bis che coincidono. `prima`: l'ultima sessione; `prima_installazione`: la prima sessione registrata con
    la stessa installazione di Windows; `tracce`: la sezione `hwid` del rapporto (ore e conteggi del PC). Contano solo gli
    identificativi della macchina; i dischi USB, UAS, SCSI esterni e VHD, il disco rienumerato dal driver RST/VMD e le
    schede virtuali o VPN il servizio non li mette tra `disco_sistema` e `rete_pci`.
    """
    tracce = tracce or {}
    prima, ora = prima or {}, ora or {}
    dispositivi = {d.get("classe"): d for d in tracce.get("dispositivi") or [] if isinstance(d, dict)}
    log = tracce.get("setupapi") or {}
    tpm_disp = dispositivi.get("tpm") or {}
    pezzi = [dispositivi.get(c) or {} for c in CLASSI_MACCHINA]
    aggiornamento = tracce.get("aggiornamento") is True
    trovati = set()
    if _cambiato(prima, ora, "ek") or _n(log.get("tpm_dopo")) or _n(tpm_disp.get("nuovi_dopo")) or _n(tpm_disp.get("tolti")):
        trovati.add("tpm_cambiato")
    if tipo_tpm == "modulo_esterno" or (prima.get("tpm_tipo") == "firmware_cpu" and tipo_tpm in TIPI_NON_DI_SERIE):
        trovati.add("tpm_non_di_serie")
    if not aggiornamento and (_poco(tracce.get("installazione_ore"), ORE_WINDOWS_RECENTE) or _cambiato(prima, ora, "installazione")):
        trovati.add("windows_recente")
    cambiati_dopo = prima_installazione is not None and any(
        _cambiato(prima_installazione, ora, n) for n in SMBIOS + ("machine_guid",) + INSIEMI)
    if cambiati_dopo or _n(tracce.get("mac_sovrascritti")) or any(_n(d.get("nuovi_dopo")) or _n(d.get("tolti")) for d in pezzi):
        trovati.add("id_cambiati_dopo")
    if trovati & set(NECESSARI):                    # i tempi contano solo con un cambio del TPM o di un ID della macchina
        ore_cambio = [log.get("tpm_primo_dopo_ore")] + [d.get("primo_dopo_ore") for d in pezzi + [tpm_disp]]
        if _poco(tracce.get("discord_dopo_ore"), ORE_DISCORD_RAPIDO) or any(_poco(o, ORE_CAMBIO_RAPIDO) for o in ore_cambio):
            trovati.add("tempi_brevi")
    if _n(tracce.get("driver_senza_file")):
        trovati.add("tracce_driver")
    return [p for p in PUNTI if p in trovati]


def coincidenze(elenco: list[str]) -> list[str]:
    """
    Il segnale pesato per quanti punti coincidono (2, 3, 4 o più; i `DETTAGLI` non si contano) e un segnale di dettaglio
    (peso 1) per ogni punto.
    """
    contano = [p for p in elenco if p not in DETTAGLI]
    if len(contano) < 2 or not set(contano) & set(NECESSARI):
        return []
    return [f"hwid_coincidenze_{min(len(contano), 4)}"] + [f"hwid_punto_{p}" for p in elenco]
