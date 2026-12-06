"""
tests/test_desktop_ffmpeg_costruzione.py
========================================
costruisci.ps1 scarica ffmpeg solo da un rilascio datato, con SHA-256 scritto nello script e controllato prima di usare il file (AU, D161).
"""

import re
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parent.parent / "desktop" / "costruzione" / "costruisci.ps1").read_text(encoding="utf-8")


def _val(nome):
    m = re.search(r'^\$' + nome + r' = "([^"]+)"', SCRIPT, re.M)
    assert m, nome
    return m.group(1)


def test_rilascio_datato_non_latest():
    assert re.fullmatch(r"autobuild-\d{4}-\d{2}-\d{2}-\d{2}-\d{2}", _val("ffmpegRilascio"))
    assert "latest" not in _val("ffmpegZip")


def test_sha_scritto_e_valido():
    assert re.fullmatch(r"[0-9a-f]{64}", _val("ffmpegSha256"))


def test_zip_e_gpl_x64():
    assert "win64-gpl-" in _val("ffmpegZip") and "shared" not in _val("ffmpegZip")


def test_il_controllo_viene_prima_dell_uso():
    assert SCRIPT.index("Get-FileHash") < SCRIPT.index("Expand-Archive") < SCRIPT.index("Copy-Item (Join-Path $radiceZip")
    assert "throw \"SHA-256 di ffmpeg diverso" in SCRIPT
    assert "-notmatch '^[0-9a-f]{64}$'" in SCRIPT  # senza SHA non scarica
    assert "LICENSE" in SCRIPT


def test_nessun_download_senza_controllo():
    assert SCRIPT.count("Invoke-WebRequest") == 1
