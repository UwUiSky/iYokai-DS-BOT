"""
ac_driver/tests/test_ac_rust.py
===============================
Il Rust dell'AC (ac_driver/rust) dà gli stessi risultati del C, su dati veri e rotti apposta. Il C resta il metro finché un pezzo
non passa nel servizio. Senza cargo o clang la prova si salta sul PC, non nella CI.
Funzioni coperte: SPEC D.18, D237
"""

from __future__ import annotations

import os
import re
import shutil
import struct
import subprocess
from pathlib import Path

import pytest

from ac_driver.tests import compilatori as cc

RUST = cc.RADICE / "rust"
SERVIZIO = cc.RADICE / "servizio"
SECONDI = int(os.environ.get("IYOKAI_FUZZ_SECONDI", "8"))
SOLO_LINUX = pytest.mark.skipif(not cc.SU_LINUX, reason="il fuzzer gira su Linux (bot.yml)")


def _serve(*nomi: str) -> str:
    percorso = next(filter(None, map(shutil.which, nomi)), None)
    if percorso is None:
        if os.environ.get("CI"):
            pytest.fail(f"{nomi[0]} non installato")
        pytest.skip(f"{nomi[0]} non installato")
    return percorso


def _struttura(tipo: int, corpo: bytes, *testi: str) -> bytes:
    coda = b"".join(t.encode() + b"\x00" for t in testi) + b"\x00" if testi else b"\x00\x00"
    return bytes([tipo, len(corpo) + 4, 0, 0]) + corpo + coda


def semi() -> dict[str, bytes]:
    """Un ingresso giusto per pezzo: il fuzzer parte già dentro i formati."""
    bios = _struttura(0, bytes([1, 2, 0, 0xF0, 3, 0xFF, *[0] * 8, 0, 0, 5, 17, 255, 255]), "Ditta", "F31", "12/20/2025")
    cpu = _struttura(4, bytes([1, 3, 0xCD, 2, 0x71, 6, 0x0B, 0, 255, 251, 235, 191, *[0] * 28]), "LGA1700", "Ditta")
    ram = b"".join(_struttura(17, struct.pack("<HHHHHBBBBHBBBB", 1, 0xFFFE, 64, 64, 16384, 9, 0, 1, 2, 128, 3, 4, 5, 6) + bytes(12),
                              "DIMM", "P0", "Ditta", f"1A2B{i:04d}", "x", "CMK32GX5") for i in range(2))
    tabella = bios + cpu + ram + bytes([127, 4, 0, 0, 0, 0])
    edid = bytearray(256)
    edid[:8], edid[8:18], edid[126] = b"\x00" + b"\xff" * 6 + b"\x00", bytes([0x1E, 0x6D, 0x7F, 0x5B, 1, 2, 3, 0, 20, 33]), 1
    edid[72:90], edid[90:108] = b"\x00\x00\x00\xfc\x00LG ULTRAGEAR\n", b"\x00\x00\x00\xff\x00" + b"812NTAB1234\n "
    edid[128:138] = bytes([2, 3, 20, 0x70, 0x67, 3, 0x0C, 0, 0x10, 0])
    for blocco in (0, 128):
        edid[blocco + 127] = -sum(edid[blocco:blocco + 127]) % 256
    h = "ab" * 32
    torneo = "\n".join(["IYAC-TORNEO 1", "apri", "12", h, h, "1798000000", h, "FIRMA " + h * 2]).encode()
    schermi = struct.pack("<III", 0x31484353, 140, 1) + b"GSM5B7F\x00" + struct.pack("<II", 123, 9) + bytes(112)
    dischi = bytearray(512)
    dischi[48], dischi[112], dischi[128] = 4, 9, 77
    grande = bytes(edid[:126]) + b"\x0b" + bytes(128 * 12 - 127)
    sha1, sha256 = struct.pack("<HH", 4, 20), struct.pack("<HH", 11, 32)
    spec = b"Spec ID Event03\x00" + bytes(8) + struct.pack("<I", 2) + sha1 + sha256 + b"\x00"

    def evento(pcr: int, tipo: int, dati: bytes) -> bytes:
        return struct.pack("<IIIH", pcr, tipo, 2, 4) + b"\x11" * 20 + struct.pack("<H", 11) + b"\x22" * 32 + struct.pack("<I", len(dati)) + dati

    avvio = (struct.pack("<II", 0, 3) + bytes(20) + struct.pack("<I", len(spec)) + spec + evento(0, 3, b"StartupLocality\x00\x03")
             + evento(0, 8, b"firmware") + evento(7, 0x80000001, b"SecureBoot") + bytes(16))
    vecchio = b"".join(struct.pack("<II", pcr, 8) + b"\x33" * 20 + struct.pack("<I", 3) + b"abc" for pcr in (0, 0, 4))
    # SHA-256 dichiarato due volte (32 e 1 byte): il C leggeva 31 byte oltre la fine.
    doppio = (struct.pack("<II", 0, 3) + bytes(20) + struct.pack("<I", 36) + b"Spec ID Event03\x00" + bytes(8) + struct.pack("<I4H", 2, 11, 32, 11, 1)
              + struct.pack("<IIIHBI", 1, 8, 1, 11, 0xAA, 0))
    pci = bytearray(4096)
    pci[0:4], pci[6], pci[0x30:0x34], pci[0x34] = b"\x86\x80\x34\x12", 0x10, b"\x01\x00\x00\xf0", 0x40
    pci[0x40:0x42], pci[0x50:0x52], pci[0x5C:0x60], pci[0x62:0x64] = b"\x03\x50", b"\x10\x00", b"\x42\x00\x00\x00", b"\x42\x00"
    for dove, ident, dopo in ((0x100, 1, 0x140), (0x140, 3, 0x150), (0x150, 0x0F, 0x160), (0x160, 0x10, 0)):
        pci[dove:dove + 4] = struct.pack("<I", ident | 1 << 16 | dopo << 20)
    pci[0x104], pci[0x110], pci[0x157], pci[0x168], pci[0x16E], pci[0x170] = 1, 2, 0x80, 1, 4, 2
    mac = b"\xaa\xbb\xcc\x11\x22\x33"
    dma = bytes([0x33, 0x22, 0x11, 0xFE, 0xFF, 0xCC, 0xBB, 0xAA, 0]) + mac + bytes([0, 2, 5, 0x31, 0x30, 0xFF])
    smi = b"".join(bytes([5]) + struct.pack("<H", 8 + i % 2) for i in range(40))
    buchi = bytes([4]) + bytes([2, 10, 5, 90, 3, *[0] * 12]) * 4
    protezioni = bytes([0x7F, 1]) + struct.pack("<7Q", 1 << 32, 0, 0, 0, 0x40, 1, 0x4060)
    elenco = (b"# overlay\r\nprogramma|Discord|Discord.exe,DiscordPTB.exe\nprogramma|Steam|steam*.exe\nimpostazioni|Discord|discord,discordptb\n"
              b"oggetto|Discord|pipe|discord-*\noggetto|Steam|sezione|GameOverlay?\nsteamwebhelper.exe")
    discord = b'{"a": [1, "x"], "OVERLAY_ENABLED": false, "overlayKey": "Shift+F1", "overlay_n": -12.5, "LegacyOverlay" : true, "overlay_o": {}}'

    def testo(s: bytes, n: int) -> bytes:
        return s + bytes(n - len(s))

    aiutante = struct.pack("<7I", 0x31554941, 11080, 1, 2, 0, 1, 0) + struct.pack("<II", 1, 0)
    aiutante += testo(testo(b"OVERLAY_ENABLED", 48) + testo(b"false", 48) + struct.pack("<I", 1), 804)
    aiutante += b"".join(struct.pack("<QIIIIi", 77 + i, 5, 3 + i, 17, 60, i) + testo(b"gioco.exe", 64) + testo(b"Finestra", 68) for i in range(2))
    usb = (bytes([0, 0, 0, 2, 0x37, 5, 13, 5, 9, 2, 59, 0, 2, 1, 0, 0x80, 50]) + bytes([9, 4, 0, 0, 1, 3, 1, 2, 0, 7, 5, 0x81, 3, 8, 0, 1])
           + bytes([9, 4, 1, 0, 1, 2, 2, 1, 0, 7, 5, 0x82, 3, 16, 0, 10]) + bytes([9, 4, 1, 1, 0, 0xFF, 0, 0, 0, 9, 4, 2, 0, 0, 8, 6, 80, 0]))
    dritto = bytes([0xF5, 6, 1]) * 40
    storto = bytes([0x05, 90, 3, 0x05, 166, 253, 0x05, 60, 60, 0xF9, 5, 251]) * 8
    ain = struct.pack("<5I", 0x314E4941, 532, 5000, 1, 0) + struct.pack("<16I", 0x046D, 0xC08B, 9, 1, 5000, 4999, 1000, 5, 900, 40, 30, 20, 3, 4, 6, 4900)
    tpm = struct.pack(">HIIBII", 0x8001, 19 + 5 * 8, 0, 0, 6, 5) + struct.pack(">10I", 0x105, 0x494E5443, 0x106, 0x496E7465, 0x107, 0x6C002020, 0x10B, 7, 0x10C, 9)
    chiave = struct.pack("<6I", 0x5344414B, 1, 24, 3, 4, 5) + bytes(12)
    installazioni = (b">>>  [Device Install (Hardware initiated) - ACPI\\MSFT0101\\1]\r\n>>>  Section start 2026/02/03 04:05:06.789\r\n<<<  fine\n"
                     b">>>  [Device Install - SCSI\\Disk&Ven_NVMe\\5]\n>>>  Section start 2026/01/02 04:05:06\n>>>  [Altro]\n>>>  Section start 2026/03/02 04:05:06\n")
    disco = b"SCSI\\Disk&Ven_NVMe&Prod_Samsung_SSD_990\\5&2A"
    largo = [s.encode("utf-16-le") for s in ("\\SystemRoot\\System32\\drivers\\x.sys -k", ' "C:\\A B\\y.sys" -z', "\\??\\D:\\z.sys", "\\Windows\\w.sys",
                                              "System32\\v.exe /q", "%windir%\\u.sys", "\\SystemRoot\\", "%windir%\\a", "ACPI\\PNP0F13", "ACPI\\VEN_PNP&DEV_0F03")]
    codice = bytes([0x3F, 2, 7, 2, 4, 8, 3]) + bytes(range(20)) + bytes([0, 1, 9, 9, 9, 9, 6, 7, 1, 1, 1, *range(11, 20)])
    numeri = bytes([0]) + struct.pack("<8i", 0, 0, 1 << 20, 1 << 20, 0, 0, 1 << 21, 1 << 20) + struct.pack("<BHHB", 1, 900, 80, 0x0E) + struct.pack("<QQBBB", 5, 10**13, 3, 2, 4)
    ingressi = [(0, tabella), (1, bytes(edid)), (1, grande), (2, torneo), (3, tabella), (4, schermi), (5, bytes(dischi)), (6, avvio), (6, vecchio), (6, doppio),
                (7, struct.pack("<IB", 0x54, 4) + bytes(pci)), (7, struct.pack("<IB", 9, 1) + bytes(pci[:300])), (8, dma), (9, smi), (10, buchi), (11, protezioni),
                (12, elenco), (13, b"steam*over?ay.exe\x00SteamGameOverlay.exe"), (14, discord), (15, testo(aiutante, 11080)), (16, usb), (17, dritto + storto),
                (18, testo(ain, 532)), (19, tpm), (19, chiave), (19, h.encode()), (20, installazioni), (20, disco), (20, b"To Be Filled By O.E.M."),
                (22, codice), (23, numeri), *((21, x) for x in largo)]
    identita = _struttura(1, bytes([1, 2, 0, 3, *range(16), 6, 0, 0]), "Ditta", "PC", "Default string") + _struttura(2, bytes([1, 2, 0, 4]), "Ditta", "Z790 ", "x", " S123 ")
    ingressi.append((3, identita + _struttura(3, bytes([0, 0x83, 0, 0, 0])) + bios))
    return {f"s{i}": bytes([quale]) + d for i, (quale, d) in enumerate(ingressi + _al_limite(bytes(pci), avvio, vecchio, aiutante))}


def _al_limite(pci: bytes, avvio: bytes, vecchio: bytes, aiutante: bytes) -> list[tuple[int, bytes]]:
    """Ingressi sul bordo esatto dei controlli: a caso il fuzzer ci arriva di rado."""
    limiti = []
    for n in (0x1A, 0x1B, 0x1F, 0x20):
        banco = struct.pack("<HHHHHBBBBHBBBB", 1, 0xFFFE, 64, 64, 0x7FFF, 9, 0, 1, 2, 128, 3, 4, 5, 6) + struct.pack("<BIII", 0, 0, 65536, 0)
        limiti.append((0, _struttura(17, banco[:n - 4], "DIMM", "P0", "Ditta", "SerNum01", "x", "K" * 45)))
    limiti += [(3, _struttura(0, bytes([1, 2, 0, 0xF0, 3, *range(20)])[:n - 4], "D" * 70, "F31", "12/20/2025")) for n in (0x11, 0x12, 0x17, 0x18)]
    limiti += [(3, _struttura(1, bytes([1, 2, 0, 3, *range(16)])[:n - 4], "Ditta", "PC", "S" * 66)) for n in (7, 8, 0x17, 0x18)]
    limiti += [(3, _struttura(2, bytes([1, 2, 0, 4])[:n - 4], "Ditta", "Z790")) for n in (5, 6, 7, 8)] + [(3, _struttura(3, bytes([0, 0x83])) + _struttura(2, bytes([1, 2, 3, 4])))]
    limiti += [(6, struct.pack("<II", 0, 3) + bytes(20) + struct.pack("<I", n) + b"Spec ID Event03\x00" + bytes(n - 16) + vecchio) for n in (28, 29, 32)]
    limiti += [(6, vecchio + vecchio), (6, avvio[:-16] + bytes(11)), (6, avvio[:-16] + bytes(11) + b"\x01"), (6, avvio + avvio[33 + 36:])]
    limiti += [(19, struct.pack(">HIIBII", 0x8001, 19 + n * 8, 0, 0, 6, n) + struct.pack(">II", 0x105, 7) * n) for n in (0, 64, 65)]
    limiti.append((20, b">>>  [Device Install - MSFT0101]\n>>>  Section start 2026/01/01 00:00:00\n>>>  [Device Install - MSFT0101]\n>>>  Section start 2026/01/01 00:00:01\n"))
    limiti += [(20, t) for t in (b"X\\PROD_", b"X\\PROD_1", b"X" * 250 + b"\\PROD_12", b"X" * 249 + b"\\APROD_12", b"X\\PROD_" + b"9" * 70, b"SCSI\\" + b"y" * 506 + b"VHD",
                                   b"SCSI\\" + b"y" * 507 + b"VHD")]
    base = bytearray(pci)
    for dove in (0xE8, 0xEC, 0xF0):
        cfg = bytearray(base)
        cfg[0x34] = dove
        cfg[dove:dove + 2] = b"\x10\x00"
        limiti.append((7, struct.pack("<IB", 0, 0) + bytes(cfg)))
    for ident, spazio in ((1, 0x18), (3, 12), (0x0F, 8), (0x10, 0x1C)):
        for dove in (4096 - spazio, 4096 - spazio + 4):
            cfg = bytearray(base)
            cfg[0x100:0x104] = struct.pack("<I", 0x0B | 1 << 16 | dove << 20)
            cfg[dove:] = (struct.pack("<I", ident | 1 << 16) + bytes(range(1, 40)))[:4096 - dove]
            limiti.append((7, struct.pack("<IB", 0x100, 0) + bytes(cfg)))
    cfg = bytearray(base)
    cfg[0x16E], cfg[0x170], cfg[0x174], cfg[0x176] = 2, 2, 1, 1
    limiti.append((7, struct.pack("<IB", 0x5C, 8) + bytes(cfg)))
    for ultima in (0xDF8, 0xDFC, 0xE00):
        cfg = bytearray(base)
        cfg[0x100:0x104], cfg[ultima:ultima + 4] = struct.pack("<I", 0x0B | 1 << 16 | ultima << 20), struct.pack("<I", 0x0B)
        limiti.append((7, struct.pack("<IB", 12345, 0) + bytes(cfg)))
    limiti += [(12, b"programma|" + b"N" * n + b"|" + b"e" * n + b".exe\noggetto|x|mutex|" + b"m" * n) for n in (59, 60, 63, 64)]
    limiti += [(12, b"programma|P|" + b",".join(b"%d.exe" % i for i in range(n)) + b"\nimpostazioni|P|" + b",".join(b"c%d" % i for i in range(n)) + b"\n") for n in (4, 5, 8, 9)]
    limiti += [(12, b"programma|P|a.exe\n" * n + b"oggetto|x|evento|y\n" * (n * 4) + b"#" + b"r" * 300) for n in (16, 17)]
    limiti += [(12, b"programma|P|" + b"r" * n + b",a.exe") for n in (237, 238, 242, 243, 244)] + [(13, m) for m in (b"*ab*b\x00aabab", b"a*\x00a", b"*?b\x00bb", b"a*bc\x00abbbc")]
    limiti += [(14, b'{"overlay' + b"k" * (n - 7) + b'": "' + b"v" * n + b'", "overlay2": ' + b"9" * n + b"}") for n in (46, 47, 48)]
    limiti += [(14, b", ".join(b'"overlay%d": true' % i for i in range(n))) for n in (8, 9)]
    for dove, valore in ((8, 2), (12, 65), (24, 8), (24, 7), (24, 0xFFFFFFFF), (28, 9), (840 + 12, 0x20), (840 + 20, 100), (840 + 20, 101), (840 + 24, 3), (840 + 24, 0xFFFFFFFF), (840 + 24, 2)):
        r = bytearray(aiutante + bytes(11080 - len(aiutante)))
        r[dove:dove + 4] = struct.pack("<I", valore)
        limiti.append((15, bytes(r)))
    limiti.append((16, bytes([0, 0, 0, 1, 0x30, 5, 13, 5, 9, 2, 39, 0, 1, 1, 0, 0x80, 50, 9, 4, 0, 0, 3, 3, 1, 2, 0]) + b"".join(
        bytes([7, 5, 0x81 + i, 3, 8 + i, 0, 4]) for i in range(3))))
    limiti += [(16, bytes([0, 0, 0, 2, 0, 9, 2, 25, 0, 1, 1, 0, 0x80, 50, 9, 4, 0, 0, 1, 3, 1, 2, 0, 7, 5, 0x81, 3, 8, 0, b])) for b in (1, 16, 17, 255)]
    attesa = [bytes([1]) + struct.pack("<I", us - 250) + bytes([5, 9, 9]) for us in (30000, 30001, 100000, 100001, 1500, 1501)]
    limiti += [(17, bytes([0x55, 9, 2]) + a + bytes([0x55, 9, 2, 5, 0xF7, 0xFE])) for a in attesa]
    limiti += [(17, bytes([0x05, 3, 4]) * 2 + bytes([0x05, 40, 0, 5, 5, 0]) + bytes([0x05, 39, 0, 5, 4, 0, 5, 20, 0, 5, 0xEC, 0, 5, 19, 0, 5, 0xEC, 0]) + bytes([0x05, 3, 0]) * n) for n in (11, 12, 13)]
    ain = [0x046D, 0xC08B, 9, 1, 100, 99, 1000, 5, 900, 40, 30, 20, 3, 4, 6, 40]
    for campo, valore in ((0, 0xFFFF), (0, 0x10000), (3, 0), (3, 2), (3, 3), (5, 100), (5, 101), (4, 2000000), (4, 2000001), (10, 40), (10, 41), (11, 41), (15, 39), (12, 1), (12, 0), (14, 4), (14, 5), (9, 29)):
        voci = [valore if i == campo else v for i, v in enumerate(ain)]
        limiti.append((18, struct.pack("<5I", 0x314E4941, 532, 120000, 1, 0) + struct.pack("<16I", *voci) + bytes(448)))
    limiti.append((18, struct.pack("<5I", 0x314E4941, 532, 120001, 0, 0) + bytes(512)))
    for intervalli, media, cv in ((499, 799, 10), (500, 799, 10), (500, 800, 11), (2000, 900, 10), (2000, 900, 11), (1999, 900, 10)):
        limiti.append((18, struct.pack("<5I", 0x314E4941, 532, 1, 1, 0) + struct.pack("<16I", 1, 1, 1, 1, 3000, intervalli, media, cv, 1, 50, 20, 15, 0, 0, 0, 90) + bytes(448)))
    limiti += [(22, bytes([v, 1, v, da, n]) + bytes(range(20)) + bytes(range(20))) for v, da, n in ((0x20, 12, 8), (0x1F, 13, 8), (4, 20, 0), (0, 19, 1))]
    return limiti


@SOLO_LINUX
def test_c_e_rust_danno_gli_stessi_risultati(tmp_path):
    cargo, clang = _serve("cargo"), _serve("clang", "clang-18")
    r = subprocess.run([cargo, "build", "--release", "--locked", "--target-dir", str(tmp_path / "rust")], cwd=RUST, capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stderr[-3000:]
    fuzzer = tmp_path / "confronto"
    r = subprocess.run(
        [clang, "-g", "-O1", "-Wall", "-Werror", "-fshort-wchar", "-fsanitize=fuzzer,address,undefined", "-fno-sanitize-recover=all",
         f"-I{SERVIZIO}", str(Path(__file__).with_name("confronto_rust.c")), *map(str, sorted(SERVIZIO.glob("*_analisi.c"))),
         str(tmp_path / "rust" / "release" / "libiyac_ponte.a"), "-lm", "-o", str(fuzzer)], capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stderr[-3000:]
    corpo = tmp_path / "corpo"
    corpo.mkdir()
    for nome, dati in semi().items():
        (corpo / nome).write_bytes(dati)
    r = subprocess.run([str(fuzzer), f"-max_total_time={SECONDI}", "-max_len=12000", "-use_value_profile=1", "-timeout=5", "-print_final_stats=1", "-malloc_limit_mb=64",
                        "-rss_limit_mb=0", f"-artifact_prefix={tmp_path}/", str(corpo)], capture_output=True, text=True, check=False, timeout=SECONDI + 120)
    assert r.returncode == 0, r.stderr[-4000:]
    assert int(re.search(r"number_of_executed_units:\s*(\d+)", r.stderr).group(1)) > 1_000


def test_unsafe_sta_solo_nel_ponte():
    assert "#![forbid(unsafe_code)]" in (RUST / "analisi" / "src" / "lib.rs").read_text(encoding="utf-8")
    assert "#![no_std]" in (RUST / "ponte" / "src" / "lib.rs").read_text(encoding="utf-8")


def test_la_versione_di_rust_e_bloccata():
    assert re.search(r'channel = "\d+\.\d+\.\d+"', (RUST / "rust-toolchain.toml").read_text(encoding="utf-8"))


def test_nessun_oggetto_da_chiudere_nasce_prima_del_controllo():
    """`ok.then_some(Oggetto(h))` costruisce l'oggetto anche se `ok` è falso, e lo chiude subito da vuoto: ci vuole `then(|| …)`."""
    file = sorted((RUST / "servizio" / "src").rglob("*.rs"))
    testi = {f.name: f.read_text(encoding="utf-8") for f in file}
    da_chiudere = {nome for t in testi.values() for nome in re.findall(r"impl Drop for (\w+)", t)}
    assert {"Handle", "Com", "Tbs"} <= da_chiudere
    sbagliati = []
    for nome_file, testo in testi.items():
        for m in re.finditer(r"then_some\((\w+)\s*[({]", testo):
            nome = m[1]
            if nome == "Self":
                nome = re.findall(r"^impl(?:<[^>]*>)? (?:\w+ for )?(\w+)", testo[:m.start()], re.M)[-1]
            if nome in da_chiudere:
                sbagliati.append(f"{nome_file}: {nome}")
    assert sbagliati == []
