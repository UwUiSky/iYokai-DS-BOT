"""
tests/test_avviso_codice_collega.py
===================================
B14: chi collega un dispositivo legge, per primo, di non usare un codice ricevuto da altri, e che il nome del
programma l'ha scelto il programma stesso.
"""

import json
from pathlib import Path

import pytest

LOCALES = Path(__file__).resolve().parent.parent / "locales"
AVVISI = {
    "it": "Non usare mai un codice che ti ha dato qualcun altro",
    "en-US": "Never use a code that someone else gave you",
    "es-ES": "No uses nunca un código que te haya dado otra persona",
    "fr": "N'utilise jamais un code que quelqu'un d'autre t'a donné",
    "de": "Verwende niemals einen Code, den dir jemand anderes gegeben hat",
    "ja": "他の人から渡されたコードは絶対に使わないでください",
    "ko": "다른 사람이 준 코드는 절대 사용하지 마세요",
    "ru": "Никогда не вводи код, который тебе дал кто-то другой",
    "uk": "Ніколи не вводь код, який тобі дав хтось інший",
    "zh-CN": "绝不要使用别人给你的代码",
}


@pytest.mark.parametrize("lingua", sorted(p.name for p in LOCALES.iterdir() if p.is_dir()))
def test_l_avviso_viene_prima_del_nome_scelto_dal_programma(lingua):
    testo = json.loads((LOCALES / lingua / "testi.json").read_text(encoding="utf-8"))["app_desktop_collega_chiede"]
    assert testo.index(AVVISI[lingua]) < testo.index("{nome}")
