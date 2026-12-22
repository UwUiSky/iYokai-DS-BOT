"""
core/moderazione/url_host.py
============================
Un solo punto che legge un indirizzo come lo legge un browser: barra rovesciata = barra, nome utente prima della
chiocciola, lettere scritte con %XX, caratteri invisibili, punti «cinesi», lettere larghe, punycode, segni del
markdown attaccati e punto finale. Lo usano liste nere e bianche, phishing, IP logger, accorciatori e controllo_link.
Senza Discord e senza rete.
Funzioni coperte: SPEC §6 (filtri dei link)
"""

from __future__ import annotations

import re
import unicodedata
from typing import NamedTuple
from urllib.parse import unquote

# Indirizzo dentro un testo: anche con le barre rovesciate, che il browser accetta.
URL_NEL_TESTO = re.compile(r"https?:[/\\]+[^\s<>\"']+", re.IGNORECASE)

# Caratteri che il browser toglie dal nome di un sito (oltre alla categoria Cf: U+00AD, U+200B, U+2060...).
_INVISIBILI = frozenset("\u034f\u115f\u1160\u17b4\u17b5\u180b\u180c\u180d\u180f\u3164\uffa0") | {
    chr(c) for c in range(0xFE00, 0xFE10)
}
_PUNTI = str.maketrans({"\u3002": ".", "\uff0e": ".", "\uff61": "."})
_SEMPLICE = re.compile(r"[a-z0-9_-]+(?:\.[a-z0-9_-]+)+")
_SCHEMA = re.compile(r"^([a-z][a-z0-9+.\-]*):[/\\]+", re.IGNORECASE)
_AUTORITA = re.compile(r"[^/\\?#]*")
_FINE_HOST = re.compile(r"[\s/\\<>\[\]^|(){}\"'`*~,;!$&=+%#?:@\ufffd]")


class Parti(NamedTuple):
    schema: str  # "" se non scritto
    host: str  # minuscolo e in punycode
    porta: str
    resto: str  # percorso, domanda e frammento


def pulisci(testo: str) -> str:
    """Il testo senza caratteri invisibili e con i punti «cinesi» resi punti."""
    if testo.isascii():
        return testo
    return "".join(
        c for c in testo if c not in _INVISIBILI and unicodedata.category(c) != "Cf"
    ).translate(_PUNTI)


def _punycode(etichetta: str) -> str:
    if etichetta.isascii():
        return etichetta
    return "xn--" + etichetta.encode("punycode").decode("ascii")


def _host_canonico(grezzo: str) -> str:
    host = pulisci(unicodedata.normalize("NFKC", pulisci(unquote(grezzo)))).lower()
    host = _FINE_HOST.split(host.lstrip("<|*_~ "), maxsplit=1)[0]
    return ".".join(_punycode(p) for p in host.strip(".").rstrip("-_.").split("."))


def scomponi(url: str) -> Parti:
    """Le parti di un indirizzo, scritto con o senza schema. Host vuoto se non ce n'è uno leggibile."""
    testo = pulisci(url or "").strip().strip("<>").strip()
    testo = testo.replace("\t", "").replace("\r", "").replace("\n", "")
    schema = ""
    trovato = _SCHEMA.match(testo)
    if trovato:
        schema, testo = trovato.group(1).lower(), testo[trovato.end():]
    else:
        testo = testo.lstrip("/\\")
    autorita = _AUTORITA.match(testo).group()
    resto = testo[len(autorita):]
    autorita = autorita.rpartition("@")[2]
    if autorita.startswith("["):  # indirizzo IPv6
        dentro, _, coda = autorita[1:].partition("]")
        return Parti(schema, dentro.lower(), coda.lstrip(":"), resto)
    host, _, porta = autorita.partition(":")
    return Parti(schema, _host_canonico(host), re.match(r"\d*", porta).group(), resto)


def estrai_host(url: str) -> str:
    """Il sito a cui porta davvero l'indirizzo, come lo aprirebbe un browser ('' se non c'è)."""
    if _SEMPLICE.fullmatch(url or ""):  # le liste scaricate hanno centinaia di migliaia di righe così
        return url
    return scomponi(url).host


# Un invito a un server Discord, letto come fa un browser: anche con porta, punto finale, barre doppie e «/./».
_INVITO = re.compile(
    r"discord(?:\.gg\.?(?::\d*)?|(?:app)?\.com\.?(?::\d*)?/+(?:\./+)*invite)/+([a-z0-9-]{2,32})", re.IGNORECASE
)


def codici_invito(testo: str) -> list[str]:
    """I codici degli inviti a server Discord nel testo, senza doppioni, anche se l'indirizzo è travestito."""
    testo = testo or ""
    if not testo.isascii() or "%" in testo:
        testo = pulisci(unicodedata.normalize("NFKC", pulisci(unquote(testo))))
    return list(dict.fromkeys(_INVITO.findall(testo.replace("\\", "/"))))


def come_browser(url: str) -> str:
    """L'indirizzo http/https riscritto come lo aprirebbe un browser ('' se non è leggibile)."""
    parti = scomponi(url)
    if not parti.host or parti.schema not in ("", "http", "https"):
        return ""
    taglio = re.search(r"[?#]", parti.resto)
    fine = taglio.start() if taglio else len(parti.resto)
    resto = parti.resto[:fine].replace("\\", "/") + parti.resto[fine:]
    host = f"[{parti.host}]" if ":" in parti.host else parti.host
    porta = f":{parti.porta}" if parti.porta else ""
    return f"{parti.schema or 'https'}://{host}{porta}{resto}"
