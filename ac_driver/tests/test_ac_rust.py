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
PEZZI = ("pezzi", "tpm", "smbios", "torneo")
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
    return {f"s{i}": bytes([quale]) + d for i, (quale, d) in enumerate(
        [(0, tabella), (1, bytes(edid)), (1, grande), (2, torneo), (3, tabella), (4, schermi), (5, bytes(dischi))])}


@SOLO_LINUX
def test_c_e_rust_danno_gli_stessi_risultati(tmp_path):
    cargo, clang = _serve("cargo"), _serve("clang", "clang-18")
    r = subprocess.run([cargo, "build", "--release", "--locked", "--target-dir", str(tmp_path / "rust")], cwd=RUST, capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stderr[-3000:]
    fuzzer = tmp_path / "confronto"
    r = subprocess.run(
        [clang, "-g", "-O1", "-Wall", "-Werror", "-fsanitize=fuzzer,address,undefined", "-fno-sanitize-recover=all", f"-I{SERVIZIO}",
         str(Path(__file__).with_name("confronto_rust.c")), *(str(SERVIZIO / f"{p}_analisi.c") for p in PEZZI),
         str(tmp_path / "rust" / "release" / "libiyac_ponte.a"), "-lm", "-o", str(fuzzer)], capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stderr[-3000:]
    corpo = tmp_path / "corpo"
    corpo.mkdir()
    for nome, dati in semi().items():
        (corpo / nome).write_bytes(dati)
    r = subprocess.run([str(fuzzer), f"-max_total_time={SECONDI}", "-max_len=3000", "-timeout=5", "-print_final_stats=1", "-malloc_limit_mb=64",
                        "-rss_limit_mb=0", f"-artifact_prefix={tmp_path}/", str(corpo)], capture_output=True, text=True, check=False, timeout=SECONDI + 120)
    assert r.returncode == 0, r.stderr[-4000:]
    assert int(re.search(r"number_of_executed_units:\s*(\d+)", r.stderr).group(1)) > 1_000


def test_unsafe_sta_solo_nel_ponte():
    assert "#![forbid(unsafe_code)]" in (RUST / "analisi" / "src" / "lib.rs").read_text(encoding="utf-8")
    assert "#![no_std]" in (RUST / "ponte" / "src" / "lib.rs").read_text(encoding="utf-8")


def test_la_versione_di_rust_e_bloccata():
    assert re.search(r'channel = "\d+\.\d+\.\d+"', (RUST / "rust-toolchain.toml").read_text(encoding="utf-8"))
