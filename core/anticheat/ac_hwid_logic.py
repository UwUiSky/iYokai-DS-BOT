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
D231, chi torna «con un PC nuovo»: stessi modelli di pezzi ma seriali tutti nuovi, disco con lo stesso contaore e seriale
diverso, TPM cambiato più volte sulla stessa scheda, TPM con poche ore di vita su un PC usato, pezzi di una persona già esclusa.
Restano i segnali di D205: ID cambiati con la stessa installazione, MachineGuid cambiato da solo, SMBIOS nuovi con lo stesso EK.
Mai valori in chiaro: solo HMAC-SHA256 con la chiave segreta del server. Solo segnali per lo staff (D164, D190).
Funzioni pure: i dati li legge e scrive `core/anticheat/ac_hwid.py`.
Funzioni coperte: SPEC D.19 (#179, D205, D205-bis, D231)
"""

from __future__ import annotations

import hashlib
import hmac
import re

FORTI = ("ek", "sistema_seriale", "scheda_seriale", "uuid")   # cambiano solo cambiando pezzi importanti
SMBIOS = ("sistema_seriale", "scheda_seriale", "uuid")
INSIEMI = ("dischi", "mac", "ram")                            # cambiano anche per un disco, una rete o una RAM nuovi
MAX_VOCI_INSIEME = 16
# Bit di `hwid.segnaposto`: il valore SMBIOS è vuoto o di fabbrica («To be filled by O.E.M.»), quindi non identifica.
BIT_SEGNAPOSTO = {"sistema_seriale": 1, "scheda_seriale": 2, "uuid": 4}

# Soglie (provvisorie, D205-bis): «da poco» e «poco tempo».
ORE_WINDOWS_RECENTE = 48
ORE_CAMBIO_RAPIDO = 48
ORE_DISCORD_RAPIDO = 2
PUNTI = ("tpm_cambiato", "tpm_non_di_serie", "tpm_nuovo_su_pc_usato", "windows_recente", "id_cambiati_dopo", "tempi_brevi", "tracce_driver")
NECESSARI = ("tpm_cambiato", "id_cambiati_dopo")        # senza uno di questi non c'è schema (reinstallare da soli è normale)
DETTAGLI = ("tracce_driver",)                           # si mostrano allo staff ma non contano tra le coincidenze
# Classi della sezione `hwid.dispositivi` (servizio con DIGCF_PRESENT, «rimovibile» sui nodi padre, tolti in finestra).
CLASSI_MACCHINA = ("disco_sistema", "rete_pci")
# STORAGE_BUS_TYPE (ntddstor.h) dei dischi che non identificano la macchina: 1394, Fibre, USB, iSCSI, SD, MMC, Virtual,
# FileBackedVirtual (VHD), Spaces.
BUS_ESTERNI = {4, 6, 7, 9, 12, 13, 14, 15, 16}
# D231 (provvisorie): un TPM «appena acceso», un disco «vissuto», quanti pezzi uguali bastano e quanti TPM sulla stessa scheda.
ORE_TPM_NUOVO = 72
ORE_DISCO_USATO = 1000
MIN_MODELLI_UGUALI = 3
MIN_MODELLI_ESCLUSO = 4
MIN_TPM_DIVERSI = 3
ORE_CONTAORE_MIN = 100        # sotto, i contaore di due dischi nuovi si somigliano per caso
CICLI_ALL_ORA = 4
# Pezzo -> i campi delle impronte con il suo seriale.
PEZZI = {"scheda": ("scheda_seriale", "uuid"), "dischi": ("dischi",), "mac": ("mac",), "ram": ("ram",), "monitor": ("monitor",)}
TIPI_NON_DI_SERIE = ("discreto", "discreto_di_serie", "modulo_esterno")

SEGNALI = ("hwid_cambiati_senza_reinstallazione", "hwid_incoerenti", "hwid_machine_guid_cambiato_da_solo",
           "hwid_coincidenze_2", "hwid_coincidenze_3", "hwid_coincidenze_4", "hwid_stessi_modelli_seriali_nuovi", "hwid_disco_stesso_contaore", "tpm_cambiato_piu_volte",
           "hwid_pezzi_di_un_escluso", "hwid_pc_simile_a_un_escluso", "hwid_cpu_incoerente", "monitor_edid_non_valido",
           "monitor_edid_sostituito", "monitor_identita_cambiata") + tuple(f"hwid_punto_{p}" for p in PUNTI)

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
    pezzi = hwid.get("pezzi") or {}
    seriali = {n: {p["seriale_sha256"] for p in pezzi.get(n) or [] if _HEX64.fullmatch(p.get("seriale_sha256") or "")}
               for n in ("ram", "monitor")}
    for nome, valori in (("dischi", dischi), ("mac", mac), ("ram", seriali["ram"]), ("monitor", seriali["monitor"])):
        if valori:
            uscita[nome] = sorted(_hmac(chiave, nome, v) for v in valori)[:MAX_VOCI_INSIEME]
    modelli = _modelli(dati, chiave)
    if uscita and modelli:
        uscita["modelli"] = modelli
    schermi = {"|".join((_hmac(chiave, "struttura|monitor", p["struttura"]), _hmac(chiave, "modello|monitor", str(p.get("modello")).lower()),
                         _hmac(chiave, "monitor", p["seriale_sha256"])))
               for p in pezzi.get("monitor") or [] if _HEX64.fullmatch(p.get("struttura") or "") and _HEX64.fullmatch(p.get("seriale_sha256") or "")}
    if uscita and schermi:
        uscita["schermi"] = sorted(schermi)[:MAX_VOCI_INSIEME]      # D235: struttura|modello|seriale di ogni monitor
    return uscita or None


def _modelli(dati: dict, chiave: bytes) -> dict[str, list[str]]:
    """D231: il modello di ogni pezzo fisso, ripetizioni comprese (due banchi uguali sono due). Solo HMAC."""
    identita, hwid = dati.get("identita") or {}, dati.get("hwid") or {}
    scheda = (dati.get("bios_impronta") or {}).get("scheda") or {}
    pezzi = hwid.get("pezzi") or {}
    grezzi = {
        "scheda": [f"{scheda.get('produttore')}|{scheda.get('prodotto')}"] if scheda.get("produttore") and scheda.get("prodotto") else [],
        "dischi": [d.get("modello") for d in identita.get("dischi") or [] if d.get("bus") not in BUS_ESTERNI],
        "mac": [f"{m.get('ven')}:{m.get('dev')}" for m in identita.get("mac") or []
                if not m.get("locale") and not m.get("usb") and m.get("ven") is not None],
        "ram": [f"{p.get('modello')}|{p.get('mb')}" for p in pezzi.get("ram") or [] if p.get("modello")],
        "monitor": [p.get("modello") for p in pezzi.get("monitor") or []],
    }
    return {nome: sorted(_hmac(chiave, f"modello|{nome}", str(v).lower()) for v in valori if v)[:MAX_VOCI_INSIEME]
            for nome, valori in grezzi.items() if any(valori)}


def contatori(dati: dict, chiave: bytes | None) -> list[dict]:
    """D231: i contaore dei dischi interni (ore accese, accensioni, dati scritti) con modello e seriale in HMAC."""
    if not chiave:
        return []
    uscita = []
    for d in (dati.get("identita") or {}).get("dischi") or []:
        numeri = [d.get(c) for c in ("ore", "cicli", "scritti")]
        if d.get("bus") in BUS_ESTERNI or not d.get("modello") or not _HEX64.fullmatch(d.get("seriale_sha256") or "") \
                or any(not isinstance(n, int) or isinstance(n, bool) or n >= 2**63 for n in numeri):
            continue
        uscita.append({"modello": _hmac(chiave, "modello|dischi", d["modello"].lower()), "seriale": _hmac(chiave, "dischi", d["seriale_sha256"]),
                       "ore": numeri[0], "cicli": numeri[1], "scritti": numeri[2]})
    return uscita[:MAX_VOCI_INSIEME]


# ---------------------------------------------------------------- D231: chi torna «con un PC nuovo»
def modelli_uguali_seriali_nuovi(prima: dict, ora: dict) -> list[str]:
    """I pezzi con lo stesso modello di prima e nessun seriale di prima. Un PC nuovo davvero ha anche modelli diversi."""
    a, b = prima.get("modelli") or {}, ora.get("modelli") or {}
    trovati = []
    for pezzo, campi in PEZZI.items():
        if not a.get(pezzo) or a.get(pezzo) != b.get(pezzo):
            continue
        cambi = [_cambiato(prima, ora, c) for c in campi]
        if True in cambi and False not in cambi:
            trovati.append(pezzo)
    return trovati


def stesso_contaore(prima: list[dict], ora: list[dict], ore_passate: float) -> bool:
    """
    Lo stesso disco con un altro seriale: stesso modello, seriale di prima sparito, e ore, accensioni e dati scritti cresciuti di
    quanto è possibile nel tempo passato. Uno spoofer cambia il seriale, non la vita del disco.
    """
    presenti = {d["seriale"] for d in ora}
    margine = max(0.0, ore_passate) + 2
    for p in prima:
        if p["seriale"] in presenti or p["ore"] < ORE_CONTAORE_MIN:
            continue
        for d in ora:
            if d["modello"] == p["modello"] and 0 <= d["ore"] - p["ore"] <= margine \
                    and 0 <= d["cicli"] - p["cicli"] <= CICLI_ALL_ORA * margine and d["scritti"] >= p["scritti"]:
                return True
    return False


def tpm_diversi(storico: list[dict], ora: dict) -> int:
    """Quanti TPM diversi ha avuto la persona sullo stesso modello di scheda madre, questo compreso."""
    scheda = (ora.get("modelli") or {}).get("scheda")
    if not scheda or not ora.get("ek"):
        return 0
    return len({ora["ek"]} | {r["ek"] for r in storico if r.get("ek") and (r.get("modelli") or {}).get("scheda") == scheda})


def monitor_con_altra_identita(prima: dict, ora: dict) -> bool:
    """
    D235: sullo stesso PC un monitor con la stessa struttura EDID di prima ma modello e seriale tutti e due nuovi: così fa un fuser
    che inventa l'identità. Due monitor gemelli collegati insieme, un'altra presa o lo stesso modello ricomprato non contano.
    """
    if not _stesso_pc(prima, ora):
        return False
    a, b = ([tuple(s.split("|")) for s in v.get("schermi") or []] for v in (prima, ora))
    return any(x[0] == y[0] and x[1] != y[1] and x[2] != y[2] for x in a if x not in b for y in b if y not in a)


def confronta_storico(storico: list[dict], ora: dict, contaore: list[dict]) -> list[str]:
    """`storico`: righe `{valori, contatori, ore_passate}` della stessa persona, dalla più nuova."""
    segnali = set()
    # Se il PC di adesso è già nello storico non è «tornato nuovo»: è uno dei PC della persona.
    noto = any(_stesso_pc(r["valori"], ora) for r in storico)
    if not noto and any(len(modelli_uguali_seriali_nuovi(r["valori"], ora)) >= MIN_MODELLI_UGUALI for r in storico):
        segnali.add("hwid_stessi_modelli_seriali_nuovi")
    if any(stesso_contaore(r["contatori"], contaore, r["ore_passate"]) for r in storico):
        segnali.add("hwid_disco_stesso_contaore")
    if tpm_diversi([r["valori"] for r in storico], ora) >= MIN_TPM_DIVERSI:
        segnali.add("tpm_cambiato_piu_volte")
    if any(monitor_con_altra_identita(r["valori"], ora) for r in storico):
        segnali.add("monitor_identita_cambiata")
    return sorted(segnali)


def _stesso_pc(prima: dict, ora: dict) -> bool:
    return any(_cambiato(prima, ora, c) is False for c in ("scheda_seriale", "uuid", "dischi"))


def confronta_esclusi(esclusi: list[dict], ora: dict, contaore: list[dict]) -> list[str]:
    """
    `esclusi`: righe come sopra delle persone già escluse per manomissione o bannate da iYokai. Un pezzo in comune (o il contaore
    del disco) è un legame vero; tanti modelli uguali con seriali tutti nuovi sono solo un indizio. Il monitor da solo non basta.
    """
    segnali = set()
    for r in esclusi:
        valori = r["valori"]
        if any(_cambiato(valori, ora, c) is False for c in FORTI + INSIEMI) or stesso_contaore(r["contatori"], contaore, r["ore_passate"]):
            segnali.add("hwid_pezzi_di_un_escluso")
        elif len(modelli_uguali_seriali_nuovi(valori, ora)) >= MIN_MODELLI_ESCLUSO:
            segnali.add("hwid_pc_simile_a_un_escluso")
    return sorted(segnali)


def pezzi_incoerenti(dati: dict) -> list[str]:
    """Il processore che dice di essere un altro (SMBIOS contro CPUID) e un monitor con i dati rotti o sostituiti dal registro (D235)."""
    pezzi = (dati.get("hwid") or {}).get("pezzi") or {}
    segnali = []
    if pezzi.get("cpu_coerente") is False:
        segnali.append("hwid_cpu_incoerente")
    if any(m.get("valido") is False for m in pezzi.get("monitor") or []):
        segnali.append("monitor_edid_non_valido")
    if any(m.get("sostituito") is True for m in pezzi.get("monitor") or []):
        segnali.append("monitor_edid_sostituito")
    return segnali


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
          tracce: dict | None, ore_tpm: int | None = None, ore_disco: int | None = None) -> list[str]:
    """
    I punti di D205-bis che coincidono. `prima`: l'ultima sessione; `prima_installazione`: la prima sessione registrata con
    la stessa installazione di Windows; `tracce`: la sezione `hwid` del rapporto (ore e conteggi del PC). Contano solo gli
    identificativi della macchina; i dischi USB, UAS, SCSI esterni e VHD, il disco rienumerato dal driver RST/VMD e le
    schede virtuali o VPN il servizio non li mette tra `disco_sistema` e `rete_pci`. `ore_tpm`: vita del TPM firmata da lui;
    `ore_disco`: il disco interno più vissuto (D231). Da solo un TPM giovane non dice niente: si azzera anche dal BIOS.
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
    if trovati and _poco(ore_tpm, ORE_TPM_NUOVO) and _n(ore_disco) >= ORE_DISCO_USATO:
        trovati.add("tpm_nuovo_su_pc_usato")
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
