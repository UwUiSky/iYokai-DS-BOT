"""
core/base/codifiche.py
======================
Le codifiche di testo che arrivano da fuori. Chi scrive al bot (feed, richieste al pannello, webhook) dichiara da sé la codifica
e Python ne accetta una, `punycode`, che costa un tempo che cresce col quadrato della misura: 2 MB terrebbero fermo tutto il
bot per minuti. Qui la si limita alla misura di un nome di dominio, una volta sola per tutto il processo (aiohttp compreso).
Si carica da `core/__init__.py`, prima di ogni altra cosa.
Funzioni coperte: SPEC §25.3 (sicurezza, #150)
"""

from __future__ import annotations

import encodings.punycode as _punycode
import re

MASSIMO_PUNYCODE = 1_000  # un'etichetta di dominio ha al massimo 63 caratteri

# Le codifiche che un sito vero può dichiarare: tutto il resto si legge come UTF-8.
_DA_WEB = re.compile(
    r"(utf[-_]?(8|16|32)([-_]?(le|be|sig))?|us-ascii|ascii|(iso[-_]?8859|latin|windows|cp|ibm|koi8|mac|iso[-_]?2022|euc|iso-ir|tis|"
    r"shift|gb|big5|hz)[-_a-z0-9]*|sjis|ms_?kanji|x-sjis)",
    re.IGNORECASE,
)


def codifica_da_web(nome: str | None) -> str:
    """Il nome della codifica se è di quelle usate sul web, altrimenti «utf-8»."""
    pulito = (nome or "").strip()
    return pulito if _DA_WEB.fullmatch(pulito) else "utf-8"


def limita_punycode() -> None:
    """Fa rifiutare a Python i testi `punycode` più lunghi di un nome di dominio (`UnicodeError`). Ripeterla non cambia niente."""
    vera = _punycode.punycode_decode
    if getattr(vera, "limitata", False):
        return

    def punycode_decode(testo, errori):
        if len(testo) > MASSIMO_PUNYCODE:
            raise UnicodeError("testo punycode troppo lungo")
        return vera(testo, errori)

    punycode_decode.limitata = True
    _punycode.punycode_decode = punycode_decode


limita_punycode()
