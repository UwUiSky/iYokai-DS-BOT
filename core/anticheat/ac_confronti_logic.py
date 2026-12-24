"""
core/anticheat/ac_confronti_logic.py
====================================
Confronti tra PC diversi fatti dal server per iYokai AC (AC6): cloni 1 a 1 (stesso DSN, MAC, seriale del disco o del
dispositivo di input su persone diverse), forma dei dispositivi di input diversa dalla maggioranza dello stesso VID:PID,
OUI insolito per il modello, DSN che non viene dal MAC dove il modello lo fa sempre, impronta del firmware diversa dagli altri
PC con la stessa versione dichiarata del BIOS, mouse PS/2 o emulazione USB legacy dove la scheda di solito non li ha, EK del TPM
su persone diverse e costruttore del TPM insolito per la scheda (D205),
scheda madre, RAM e monitor visti con un altro account (D231), nome e risposta DDC del monitor diversi da quelli di tutti gli altri con
lo stesso modello (D235). Solo segnali per lo staff.
Soglie provvisorie in un solo punto. I valori dei cloni (DSN, MAC, seriali) si salvano e si confrontano solo come
HMAC-SHA256 con la chiave segreta del server (`proteggi`): mai lo SHA-256 ricevuto. Funzioni pure: i dati li legge e
scrive `core/anticheat/ac_confronti.py`.
Funzioni coperte: SPEC D.19 (#179, D187 §7.1, D190 §7.5, AC6, D205, D231, D235)
"""

from __future__ import annotations

import hashlib
import hmac
import re
from dataclasses import dataclass

# ---------------------------------------------------------------- soglie (provvisorie)
MIN_PERSONE_MAGGIORANZA = 10   # una maggioranza vale da tante persone diverse...
QUOTA_MAGGIORANZA = 0.8        # ...e se il valore più comune ne ha almeno l'80%
# D235: per i monitor serve quasi tutti d'accordo. Su 65.749 EDID veri (linuxhw/EDID) il nome sbaglia così lo 0,24% dei monitor onesti.
QUOTA_PER_TIPO = {"monitor_nome": 0.9, "monitor_ddc": 0.9}
MIN_PERSONE_RARO = 20          # un OUI si dice insolito solo con tanti campioni...
QUOTA_RARO = 0.05              # ...e se lo ha meno del 5%
MIN_RIGHE_MODELLO = 10         # per dire che un modello ha seriali tutti uguali (non unici)...
QUOTA_VALORI_UNICI = 0.5       # ...valori diversi / persone sotto il 50%
MAX_VOCI = 128                 # voci prese da un rapporto

TIPI_UNICI = {"dsn": "identita_dsn_su_altri_pc", "mac": "identita_mac_su_altri_pc", "disco": "identita_disco_su_altri_pc",
              "input_seriale": "input_seriale_su_altri_pc", "ek": "tpm_ek_su_altri_pc",
              "scheda": "identita_scheda_su_altri_pc", "uuid": "identita_scheda_su_altri_pc", "ram": "identita_ram_su_altri_pc",
              "monitor": "identita_monitor_su_altri_pc"}
TIPI_MAGGIORANZA = {"input_forma": "input_descrittore_diverso_dal_modello",
                    "input_stringhe": "input_stringhe_diverse_dal_modello",
                    "dsn_mac": "identita_dsn_non_da_mac",
                    "bios": "bios_impronta_diversa_dalla_versione",
                    "ps2": "mouse_ps2_insolito_per_la_scheda",
                    "usb_legacy": "emulazione_usb_legacy_insolita_per_la_scheda",
                    "tpm_produttore": "tpm_produttore_insolito_per_la_scheda",
                    "monitor_nome": "monitor_nome_diverso_dal_modello",
                    "monitor_ddc": "monitor_ddc_diverso_dal_modello"}
TIPI_RARI = {"dsn_oui": "identita_oui_insolito", "mac_oui": "identita_oui_insolito"}
TUTTI_I_TIPI = set(TIPI_UNICI) | set(TIPI_MAGGIORANZA) | set(TIPI_RARI)
SEGNALI = sorted(set(TIPI_UNICI.values()) | set(TIPI_MAGGIORANZA.values()) | set(TIPI_RARI.values()))

_HEX64 = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class Voce:
    tipo: str
    chiave: str
    valore: str


def _modello(a, b) -> str | None:
    if not isinstance(a, int) or not isinstance(b, int) or not (0 <= a <= 0xFFFF and 0 <= b <= 0xFFFF):
        return None
    return f"{a:04x}:{b:04x}"


def _testo(valore, massimo: int = 80) -> str | None:
    if not isinstance(valore, str):
        return None
    pulito = "".join(c for c in valore.strip().lower() if c.isprintable())[:massimo]
    return pulito or None


def chiave_bios(dati: dict) -> str | None:
    """Scheda e versione DICHIARATA del BIOS: produttore e modello della scheda (SMBIOS 2) più produttore, versione e data (SMBIOS 0)."""
    fw = dati.get("firmware") or {}
    bios = fw.get("bios") or {}
    scheda = (dati.get("bios_impronta") or {}).get("scheda") or {}
    parti = [scheda.get("produttore"), scheda.get("prodotto"), bios.get("produttore"), bios.get("versione"), bios.get("data")]
    if not all(isinstance(p, str) and p.strip() for p in parti):
        return None
    return hashlib.sha256("|".join(p.strip().lower() for p in parti).encode("utf-8")).hexdigest()[:64]


def chiave_scheda(dati: dict) -> str | None:
    """Solo il modello della scheda madre (SMBIOS 2): per le cose che non dipendono dalla versione del BIOS."""
    scheda = (dati.get("bios_impronta") or {}).get("scheda") or {}
    parti = [scheda.get("produttore"), scheda.get("prodotto")]
    if not all(isinstance(p, str) and p.strip() for p in parti):
        return None
    return hashlib.sha256("|".join(p.strip().lower() for p in parti).encode("utf-8")).hexdigest()[:64]


def _voci_dei_pezzi(dati: dict, aggiungi) -> None:
    """D231: scheda madre, RAM e monitor, per vederli con un altro account."""
    hwid = dati.get("hwid") or {}
    segnaposto = hwid.get("segnaposto") if isinstance(hwid.get("segnaposto"), int) else 0
    for tipo, campo, bit in (("scheda", "scheda_seriale", 2), ("uuid", "uuid", 4)):
        if _HEX64.fullmatch(hwid.get(campo) or "") and not segnaposto & bit:
            aggiungi(tipo, chiave_scheda(dati), hwid[campo])
    for tipo in ("ram", "monitor"):
        for pezzo in (hwid.get("pezzi") or {}).get(tipo) or []:
            if _HEX64.fullmatch(pezzo.get("seriale_sha256") or ""):
                aggiungi(tipo, _testo(pezzo.get("modello"), 40), pezzo["seriale_sha256"])


def _voci_dei_monitor(dati: dict, aggiungi) -> None:
    """D235: nome nell'EDID e risposta DDC per modello di monitor. Il prodotto 0000 è di mille monitor economici: non si confronta."""
    pezzi = (dati.get("hwid") or {}).get("pezzi") or {}
    for tipo, campo in (("monitor_nome", "monitor"), ("monitor_ddc", "ddc")):
        for m in pezzi.get(campo) or []:
            modello = _testo(m.get("modello"), 8)
            if modello is None or modello.endswith("0000"):
                continue
            aggiungi(tipo, modello, _testo(m.get("nome"), 13) if campo == "monitor" else f"{m.get('modello_ddc')}:{m.get('controllore')}")


def voci(dati: dict) -> list[Voce]:
    """Le voci da confrontare in un rapporto già ripulito (`ac_rapporto_logic`). Senza doppioni, al massimo `MAX_VOCI`."""
    trovate: list[Voce] = []

    def aggiungi(tipo: str, chiave: str | None, valore: str | None) -> None:
        if chiave and valore and tipo in TUTTI_I_TIPI:
            trovate.append(Voce(tipo, chiave[:80], valore[:80]))

    identita = dati.get("identita") or {}
    for d in identita.get("dsn") or []:
        modello = _modello(d.get("ven"), d.get("dev"))
        if d.get("sha256") and _HEX64.fullmatch(d["sha256"]):
            aggiungi("dsn", modello, d["sha256"])
        if isinstance(d.get("oui"), int):
            aggiungi("dsn_oui", modello, f"{d['oui']:06x}")
        if isinstance(d.get("classe"), int) and d["classe"] >> 16 == 0x02 and isinstance(d.get("da_mac"), bool):
            aggiungi("dsn_mac", modello, "1" if d["da_mac"] else "0")
    for m in identita.get("mac") or []:
        if m.get("locale"):
            continue                       # MAC scelto da Windows o dall'utente: non è del pezzo
        modello = _modello(m.get("ven"), m.get("dev"))
        if m.get("sha256") and _HEX64.fullmatch(m["sha256"]):
            aggiungi("mac", modello, m["sha256"])
        if isinstance(m.get("oui"), int):
            aggiungi("mac_oui", modello, f"{m['oui']:06x}")
    for disco in identita.get("dischi") or []:
        if disco.get("seriale_sha256") and _HEX64.fullmatch(disco["seriale_sha256"]):
            aggiungi("disco", _testo(disco.get("modello"), 40), disco["seriale_sha256"])
    _voci_dei_pezzi(dati, aggiungi)
    _voci_dei_monitor(dati, aggiungi)
    for d in (dati.get("input") or {}).get("dispositivi") or []:
        modello = _modello(d.get("vid"), d.get("pid"))
        if d.get("seriale_sha256") and _HEX64.fullmatch(d["seriale_sha256"]):
            aggiungi("input_seriale", modello, d["seriale_sha256"])
        if d.get("descrittore_letto") and isinstance(d.get("impronta"), int):
            aggiungi("input_forma", modello, str(d["impronta"]))
        if d.get("descrittore_letto") and isinstance(d.get("impronta_stringhe"), int):
            aggiungi("input_stringhe", modello, str(d["impronta_stringhe"]))
    impronta = dati.get("bios_impronta") or {}
    if isinstance(impronta.get("pcr0_sha256"), str) and _HEX64.fullmatch(impronta["pcr0_sha256"]):
        aggiungi("bios", chiave_bios(dati), impronta["pcr0_sha256"])
    if isinstance(impronta.get("mouse_ps2"), bool):
        aggiungi("ps2", chiave_scheda(dati), "1" if impronta["mouse_ps2"] else "0")
    registri = (dati.get("smm") or {}).get("registri") or {}
    if isinstance(registri.get("smi_en"), int):        # emulazione USB legacy (SMI_EN), letta da smm (AC4)
        aggiungi("usb_legacy", chiave_scheda(dati), "1" if "smi_usb_legacy" in (registri.get("protezioni") or []) else "0")
    tpm = dati.get("tpm") or {}
    if isinstance(tpm.get("ek_pub"), str) and tpm["ek_pub"]:        # EK (D205): lo stesso TPM su persone diverse
        aggiungi("ek", "ek", hashlib.sha256(tpm["ek_pub"].encode("ascii")).hexdigest())
    if isinstance(tpm.get("produttore"), int) and tpm.get("presente"):  # costruttore del TPM per modello di scheda
        aggiungi("tpm_produttore", chiave_scheda(dati), f"{tpm['produttore']:08x}")
    visti, uniche = set(), []
    for v in trovate:
        if v not in visti:
            visti.add(v)
            uniche.append(v)
    return uniche[:MAX_VOCI]


def proteggi(elenco: list[Voce], chiave: bytes | None) -> list[Voce]:
    """
    I valori dei cloni (`TIPI_UNICI`) diventano HMAC-SHA256(chiave, tipo|chiave|valore): uno SHA-256 di un MAC o di un
    seriale si inverte provando tutti i valori, un HMAC senza la chiave del server no. Senza chiave quelle voci si tolgono
    (nessun ripiego in chiaro). Deterministico: lo stesso valore dà lo stesso HMAC, il confronto tra persone resta.
    """
    uscita = []
    for v in elenco:
        if v.tipo not in TIPI_UNICI:
            uscita.append(v)
        elif chiave:
            firma = hmac.new(chiave, f"{v.tipo}|{v.chiave}|{v.valore}".encode("utf-8"), hashlib.sha256).hexdigest()
            uscita.append(Voce(v.tipo, v.chiave, firma))
    return uscita


def da_imparare(elenco: list[Voce], pulito: bool) -> list[Voce]:
    """Le voci dei cloni si ricordano sempre (i cloni stanno tra i sospetti); quelle delle maggioranze solo da rapporti puliti."""
    return [v for v in elenco if v.tipo in TIPI_UNICI or pulito]


def segnali(elenco: list[Voce], uguali: dict, modelli: dict, distribuzioni: dict) -> list[str]:
    """
    `uguali[(tipo, chiave, valore)]` = persone DIVERSE con lo stesso valore; `modelli[(tipo, chiave)]` = (righe, valori diversi)
    delle altre persone; `distribuzioni[(tipo, chiave)]` = {valore: persone} delle altre persone.
    """
    trovati: set[str] = set()
    for v in elenco:
        if v.tipo in TIPI_UNICI:
            if uguali.get((v.tipo, v.chiave, v.valore), 0) < 1:
                continue
            righe, diversi = modelli.get((v.tipo, v.chiave), (0, 0))
            if righe >= MIN_RIGHE_MODELLO and diversi / righe < QUOTA_VALORI_UNICI:
                continue                   # modello con seriali uguali per tutti: un doppione non dice nulla
            trovati.add(TIPI_UNICI[v.tipo])
        elif v.tipo in TIPI_MAGGIORANZA:
            dist = distribuzioni.get((v.tipo, v.chiave)) or {}
            totale = sum(dist.values())
            if totale < MIN_PERSONE_MAGGIORANZA:
                continue
            comune, quante = max(dist.items(), key=lambda kv: (kv[1], kv[0]))
            if quante / totale < QUOTA_PER_TIPO.get(v.tipo, QUOTA_MAGGIORANZA) or v.valore == comune:
                continue
            if v.tipo == "dsn_mac" and comune != "1":
                continue                   # conta solo se il modello deriva sempre il DSN dal MAC
            if v.tipo in ("ps2", "usb_legacy") and v.valore != "1":
                continue                   # conta solo il mouse PS/2 (o l'emulazione) che c'è dove di solito non c'è
            trovati.add(TIPI_MAGGIORANZA[v.tipo])
        elif v.tipo in TIPI_RARI:
            dist = distribuzioni.get((v.tipo, v.chiave)) or {}
            totale = sum(dist.values())
            if totale >= MIN_PERSONE_RARO and dist.get(v.valore, 0) / totale < QUOTA_RARO:
                trovati.add(TIPI_RARI[v.tipo])
    return sorted(trovati)
