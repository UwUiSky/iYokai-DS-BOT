"""
ac_driver/tests/finto_driver.py
===============================
Il driver finto per provare il servizio intero, in C e in Rust, senza un driver vero: un file di risposte che le due build di prova
leggono al suo posto. I dati sono inventati; con un seme diverso cambiano.
Funzioni coperte: D237
Dipende da: `rust/servizio/src/win/protocollo.rs` (forma delle strutture; il C usa la sua, `include/iyac_ioctl.h`: se non coincidono i
due rapporti sono diversi).
"""

from __future__ import annotations

import random
import re
import struct
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
PROTOCOLLO = RADICE / "rust" / "servizio" / "src" / "win" / "protocollo.rs"
INTERI = {"u8": "B", "u16": "H", "u32": "I", "i32": "i"}
ABI = 2


def _forme() -> tuple[dict[str, list[tuple[str, str]]], dict[str, int]]:
    testo = re.sub(r"//.*", "", PROTOCOLLO.read_text(encoding="utf-8"))
    corpo = testo.split("strutture! {", 1)[1]
    forme, codici = {}, {}
    for nome, funzione, campi in re.findall(r"(\w+)(?: = legge\((0x\w+)\))?, [\d +*]+, \{([^}]*)\}", corpo):
        forme[nome] = re.findall(r"(\w+): (.+?)(?:,\s|,?\s*$)", " ".join(campi.split()))
        if funzione:
            codici[nome] = 0x8A1C << 16 | 1 << 14 | int(funzione, 16) << 2
    return forme, codici


FORME, CODICI = _forme()


def _valore(tipo: str, v) -> bytes:
    if tipo in INTERI:
        return struct.pack("<" + INTERI[tipo], v or 0)
    if tipo == "U64":
        return struct.pack("<Q", v or 0)
    if elenco := re.fullmatch(r"\[(.+); (\d+)\]", tipo):
        dentro, n = elenco[1], int(elenco[2])
        if isinstance(v, str):
            v = v.encode() if dentro == "u8" else list(struct.unpack(f"<{len(v)}H", v.encode("utf-16-le")))
        v = list(v or [])
        assert len(v) <= n, (tipo, len(v))
        return b"".join(_valore(dentro, x) for x in v + [None] * (n - len(v)))
    return fatta(tipo, **(v or {}))


def fatta(nome: str, **campi) -> bytes:
    """I byte di una struttura: i campi non detti sono a zero, la testa si riempie da sola."""
    sconosciuti = campi.keys() - {c for c, _ in FORME[nome]}
    assert not sconosciuti, sconosciuti
    dati = b"".join(_valore(t, campi.get(c)) for c, t in FORME[nome] if c != "testa")
    if ("testa", "Testa") in FORME[nome]:
        dati = struct.pack("<II", len(dati) + 8, ABI) + dati
    return dati


class Risposte:
    def __init__(self) -> None:
        self.dati = b""

    def metti(self, nome: str, domanda: bytes = b"", **campi) -> None:
        r = fatta(nome, **campi)
        self.dati += struct.pack("<III", CODICI[nome], len(domanda), len(r)) + domanda + r

    def pagine(self, nome: str, voci: list[dict], per: int) -> None:
        for da in range(0, max(1, len(voci)), per):
            qui = voci[da:da + per]
            self.metti(nome, fatta("PaginaIn", da=da), totale=len(voci), da=da, n=len(qui), voci=qui)


def _pci(caso: random.Random, i: int) -> dict:
    """Una funzione PCI: ogni tanto con un difetto."""
    ven, dev = caso.choice([(0x8086, 0x1234), (0x10EE, 0x0666), (0x10DE, 0x2684), (0x1022, 0x1480), (0x10EC, 0x8125)])
    classe = caso.choice([0x060400, 0x020000, 0x030000, 0xFF0000, 0x010802, 0x0C0330])
    base = bytearray(256)
    struct.pack_into("<HHHH", base, 0, ven, dev, caso.choice([0, 4, 6, 0x406]), caso.choice([0, 0x10]))
    struct.pack_into("<I", base, 8, classe << 8 | caso.randrange(256))
    base[0x0E] = 1 if classe == 0x060400 else caso.choice([0, 0x80])
    struct.pack_into("<I", base, 0x10, caso.choice([0, 0xF0000000, 0xF000000C]))
    struct.pack_into("<HH", base, 0x2C, caso.choice([0, 0x1043, 0xFFFF]), caso.randrange(65536))
    struct.pack_into("<I", base, 0x30, caso.choice([0, 0xE0000001]))   # ROM accesa
    base[0x34] = 0x40
    base[0x40:0x48] = bytes([1, 0x50, 3, 0, 8, 0, 0, 0])   # Power Management
    base[0x50:0x58] = bytes([5, 0x60, 0x80, 0, 0, 0, 0, 0])   # MSI
    struct.pack_into("<BBHIHHIHH", base, 0x60, 0x10, 0, 2, caso.choice([0x8000, 0x10008FE2]), 0x2810, 0, 0x477C12, 0x40, 0x1012)
    hven = ven if caso.random() < 0.8 else 0x8086
    hwid = f"PCI\\VEN_{hven:04X}&DEV_{dev:04X}&SUBSYS_00000000&REV_01"
    config = caso.random() < 0.9
    return {"flags": 0x07 | (0x20 if caso.random() < 0.8 else 0) | (0x40 if caso.random() < 0.3 else 0) | (0x80 if config else 0),
            "bus": i // 4, "indirizzo": (i % 4) << 16 | caso.randrange(2), "problema": caso.choice([0, 28, 43]),
            "config_byte": 256 if config else 0, "hwid": hwid, "classe": "System", "config": bytes(base) if config else b""}


def _estesa(caso: random.Random, base: bytes) -> bytes:
    c = bytearray(base.ljust(256, b"\0") + bytes(4096 - 256))
    struct.pack_into("<I", c, 0x100, 0x0001 | 2 << 16 | 0x140 << 20)   # AER
    struct.pack_into("<IIII", c, 0x110, caso.choice([0, 1, 0x2000]), 0x2000, 0, 0)
    struct.pack_into("<III", c, 0x140, 0x0003 | 1 << 16 | 0x150 << 20, caso.randrange(2**32), caso.choice([0, 0x000A3500]))   # DSN
    struct.pack_into("<IHH", c, 0x150, 0x0018 | 1 << 16, 0x1003, 0x1003)   # LTR
    return bytes(c)


def _evento(caso: random.Random, i: int) -> dict:
    percorso = caso.choice(["\\Windows\\System32\\drivers\\ndis.sys", "\\Users\\Mario Rossi\\AppData\\gioco.exe", "\\Programmi\\a\"b.dll"])
    return {"seq": i, "tipo": caso.randrange(1, 5), "pid": 4 * (i + 1), "padre": 4, "tempo": 10**7 * (i + 3), "dimensione": 4096 * i,
            "flags": caso.choice([0, 1, 2, 4]), "percorso": percorso}


def scenario(seme: int = 0) -> bytes:
    """Tutte le risposte che il servizio può chiedere."""
    caso = random.Random(seme)
    r = Risposte()
    r.metti("VersioneOut", maggiore=1, minore=caso.randrange(9), correzione=caso.randrange(20), abi=ABI)
    r.metti("SistemaOut", validi=caso.randrange(16), ci_opzioni=caso.choice([1, 0x401, 0x83]), dma_kernel=caso.randrange(2),
            secure_boot=caso.randrange(2), setup_mode=caso.randrange(2), debugger=0, debugger_assente=caso.randrange(2))
    r.metti("IntegritaOut", flags=caso.choice([1, 3]), pid=8, aperture_processo=caso.randrange(3), aperture_thread=caso.randrange(2),
            ultimo_pid=1234)
    r.metti("AvvioOut", flags=1, caricato=caso.choice([4, 300]) * 10**7, adesso=900 * 10**7)
    firme = [b"DMAR", b"FACP", b"IVRS", b"WSMT", b"SS\0T", b"a\"b\\"]
    tabelle = [{"firma": int.from_bytes(f, "little"), "lunghezza": 36 + i, "flags": caso.choice([0, 1, 9]), "sha256": caso.randbytes(32)}
               for i, f in enumerate(firme[:caso.randrange(1, 7)])]
    r.metti("FirmwareOut", flags=caso.randrange(16), smbios_byte=1000, smbios_sha256=caso.randbytes(32), acpi_totale=len(tabelle) + 1,
            acpi_n=len(tabelle), dmar_flags=caso.randrange(4), ivrs_info=caso.randrange(4), tabelle=tabelle)
    voci = [_pci(caso, i) for i in range(caso.choice([0, 3, 8, 19]))]
    r.pagine("PciOut", voci, 8)
    for v in voci:
        if v["config"] and caso.random() < 0.9:
            dove = {"bus": v["bus"], "indirizzo": v["indirizzo"]}
            r.metti("PciEstesoOut", fatta("PciEstesoIn", **dove), **dove, flags=1, byte=4096, config=_estesa(caso, v["config"]))
    moduli = ["\\SystemRoot\\system32\\ntoskrnl.exe", "\\??\\C:\\windows\\system32\\kernel32.dll", "\\Windows\\win.ini", "strano.sys",
              "\\SystemRoot\\System32\\drivers\\manca\xe8.sys", "\\SystemRoot\\System32\\drivers\\iyac.sys"]
    r.pagine("ModuliOut", [{"dimensione": 4096 * (i + 1), "percorso": m.encode("latin-1")} for i, m in enumerate(moduli * 4)], 16)
    eventi = [_evento(caso, i) for i in range(11)]
    comune = {"flags": caso.choice([0x1F, 0x17, 0x01]), "prossimo": len(eventi), "persi": caso.randrange(2), "adesso": 900 * 10**7}
    for da in (0, 8):
        qui = eventi[da:da + 8]
        r.metti("EventiOut", fatta("EventiIn", da=da), **comune, n=len(qui), voci=qui)
    r.metti("EventiOut", fatta("EventiIn", da=len(eventi)), **comune, n=0)
    intel = caso.random() < 0.5
    r.metti("SmmOut", flags=(1 if intel else 2) | caso.choice([0, 4]) | caso.choice([8, 0x18, 0x20]) | caso.choice([0, 0x7C0]) | 0x800,
            core=8, msr_validi=caso.randrange(32), famiglia=6 if intel else 25, modello=caso.randrange(200), smi=[500 + i for i in range(8)],
            boot_guard=caso.choice([0, 1 << 32, 1 << 32 | 0x20]), feature_control=caso.randrange(8), smrr_mask=caso.choice([0, 0x800]),
            hwcr=caso.randrange(2), smramc=caso.choice([0x1A, 0x4A, 2**32 - 1]), bios_cntl_lpc=caso.choice([0x2A, 1]),
            bios_cntl_spi=caso.choice([2**32 - 1, 0x22]), pm_base=0x1800, smi_en=caso.choice([1, 0x4021, 0x20048]), pmt_tick=3579,
            kbc=0x1C, finestra_us=1000, finestra_tsc=3_000_000, aperf=5_000, mperf=4_000)
    buchi = [{"flags": 2 | (caso.random() < 0.2), "n": 2, "buchi": [[100, 60], [5000 + caso.randrange(3), 300]]} for _ in range(8)]
    r.metti("CampioneOut", fatta("CampioneIn"), flags=0, core=8, durata_us=20_000, soglia_us=30, tsc_khz=3_000_000, voci=buchi)
    errori = [{"indice": i, "sid": caso.choice([0x100, 0x300]), "motivo": caso.randrange(8), "flags": 1} for i in range(caso.randrange(4))]
    unita = [{"flags": caso.choice([1, 3, 5]), "segmento": 0, "stato": caso.randrange(4), "controllo": 0x80000000, "globale": 0xC0000000,
              "cap": 0xD2008C40660462, "registri": 1, "n": len(errori), "errori": errori}]
    r.metti("IommuOut", flags=caso.choice([1, 3]), n=1, unita=unita)
    return r.dati


def registro_tcg(seme: int = 0) -> bytes:
    """Un registro d'avvio con SHA-1 e SHA-256: la voce iniziale, qualche evento per PCR, a volte tagliato."""
    caso = random.Random(f"tcg{seme}")
    spec = (b"Spec ID Event03\0" + struct.pack("<IBBBBI", 0, 0, 2, 0, 2, 2) + struct.pack("<HHHH", 4, 20, 0xB, 32) + b"\0")
    dati = struct.pack("<II20sI", 0, 3, bytes(20), len(spec)) + spec
    for i in range(caso.randrange(1, 40)):
        testo = caso.randbytes(caso.randrange(1, 60))
        dati += struct.pack("<III", caso.randrange(10), caso.choice([1, 8, 0x80000001, 4]), 2)
        dati += struct.pack("<H", 4) + caso.randbytes(20) + struct.pack("<H", 0xB) + caso.randbytes(32)
        dati += struct.pack("<I", len(testo)) + testo
    return dati if caso.random() < 0.8 else dati[:-3]
