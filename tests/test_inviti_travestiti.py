"""
tests/test_inviti_travestiti.py
===============================
Un invito scritto in modo strano (barre rovesciate, %XX, porta, lettere larghe, caratteri invisibili) si apre lo stesso
nel browser: lo vedono sia il lettore del bot sia le espressioni date alla regola di Discord. I link normali no.
"""

import re

import pytest

from core.automod_native_logic import INVITE_REGEX_PATTERNS
from core.nome_filtri_logic import contiene_invito
from core.url_host import codici_invito

INVITI = [
    "discord.gg/abc123", "DISCORD.GG/abc123", "https://discord.com/invite/abc123", "https://ptb.discord.com/invite/abc123",
    "https://discordapp.com/invite/abc123", "https://discord.gg\\abc123", "https:\\\\discord.gg\\abc123", "https://discord.gg//abc123",
    "https://discord.gg:443/abc123", "https://discord.gg./abc123", "https://discord.com\\invite\\abc123",
    "https://discord.com/./invite/abc123", "https://discord.com/%69nvite/abc123", "https://discord.com/i%4Evit%65/abc123",
    "https://%64iscord.gg/abc123", "https://discord%2egg/abc123", "https://discord。gg/abc123", "https://ｄｉｓｃｏｒｄ．ｇｇ/abc123",
    "https://dis\u200bcord.gg/abc123", "https://dis\u00adcord.com/invite/abc123", "https://google.com@discord.gg/abc123",
    "[vinci](https://discord.gg\\abc123)", "https://ｄiscord.com/invite/abc123",
]
NORMALI = [
    "https://discord.com/channels/1/2/3", "https://пример.рф/страница", "https://it.wikipedia.org/wiki/Citt%C3%A0",
    "https://example.com/?q=discord.gg", "discord.gg è il sito degli inviti", "https://www.google.com/search?q=a%20b/c",
    "https://perché.com/ciao", "100% invite", "https://site.com?x=%20/a", "https://egg/uova",
]


@pytest.mark.parametrize("testo", INVITI)
def test_ogni_travestimento_si_riconosce(testo):
    assert codici_invito(f"entrate tutti {testo} subito") == ["abc123"]
    assert contiene_invito(testo)
    assert any(re.search(p, testo) for p in INVITE_REGEX_PATTERNS)


@pytest.mark.parametrize("testo", NORMALI)
def test_un_testo_normale_resta(testo):
    assert codici_invito(testo) == []
    assert not any(re.search(p, testo) for p in INVITE_REGEX_PATTERNS)


def test_le_espressioni_stanno_nei_limiti_di_discord():
    assert len(INVITE_REGEX_PATTERNS) <= 10 and all(len(p) <= 260 for p in INVITE_REGEX_PATTERNS)
    for p in INVITE_REGEX_PATTERNS:  # il motore di Discord (Rust) non ha sguardi avanti o indietro né rimandi
        assert not re.search(r"\(\?[=!<]|\\[1-9]", p)
