"""
core/automod/automod_file_logic.py
==================================
Quando un allegato è un file trappola: dal nome (estensione che si esegue, pagina attiva, lettere rovesciate) e dai
primi byte (programma travestito, pagina o archivio con nome di immagine, svg con script). Logica pura.
Funzioni coperte: SPEC §6 (file pericolosi)
Dipende da: core/log/allegati_tipo_logic.py
"""

from __future__ import annotations

import re
from urllib.parse import unquote

from core.allegati_tipo_logic import categoria_di, estensioni_di, riconosci
from core.url_host import URL_NEL_TESTO, pulisci, scomponi

ESEGUIBILE = "eseguibile"
PAGINA_ATTIVA = "pagina_attiva"
INVERSIONE = "inversione"
SVG_ATTIVO = "svg_attivo"
ARCHIVIO_TRAVESTITO = "archivio_travestito"

HOST_ALLEGATI = frozenset({"cdn.discordapp.com", "media.discordapp.net"})
MAX_LINK = 100
# Scritture che girano il testo (U+202E e simili): il nome mostrato finisce in un modo, il file in un altro.
_ROVESCIANO = frozenset("\u202d\u202e\u2066\u2067\u2068\u2069\u202a\u202b")
_PAGINE = frozenset({"html", "htm", "xhtml", "svgz"})
_SVG_CON_CODICE = re.compile(
    r"<script|\son\w+\s*=|javascript:|<foreignobject|<!entity|<iframe|<embed|<object|href\s*=\s*[\"']?\s*(?:data:|&#)",
    re.IGNORECASE,
)


def motivo_nome(nome: str | None) -> str | None:
    """Perché il nome basta a togliere il file (None se il nome non lo dice)."""
    if any(c in _ROVESCIANO for c in nome or ""):
        return INVERSIONE
    estensioni = estensioni_di(nome)
    if not estensioni:
        return None
    if categoria_di(estensioni[-1]) == ESEGUIBILE:
        return ESEGUIBILE
    return PAGINA_ATTIVA if estensioni[-1] in _PAGINE else None


def _decodifica(dati: bytes) -> str:
    if dati[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return dati.decode("utf-16", errors="replace")
    return dati.decode("utf-8", errors="replace")


def motivo_byte(dati: bytes, nome: str | None) -> str | None:
    """Perché il contenuto è una trappola (None se va bene). `dati` è il file intero."""
    vero = riconosci(dati)
    if vero.categoria == ESEGUIBILE:
        return ESEGUIBILE
    estensioni = estensioni_di(nome)
    ultima = estensioni[-1] if estensioni else ""
    dichiarata = categoria_di(ultima)
    if ultima == "svg" or (vero.formato == "svg" and dichiarata == "immagine"):
        return SVG_ATTIVO if _SVG_CON_CODICE.search(_decodifica(dati)) else None
    if vero.categoria == "web" and dichiarata not in (None, "testo", "web"):
        return PAGINA_ATTIVA
    if vero.categoria in ("archivio", "office") and dichiarata == "immagine":
        return ARCHIVIO_TRAVESTITO
    return None


def inizio_basta(inizio: bytes, nome: str | None) -> bool:
    """Se i primi byte di un file grande bastano a dire che cos'è. No per gli svg (il codice può stare in fondo)
    e per un contenuto che non si riconosce."""
    estensioni = estensioni_di(nome)
    vero = riconosci(inizio)
    if (estensioni and estensioni[-1] == "svg") or vero.formato == "svg":
        return False
    return vero.categoria != "sconosciuto"


def nomi_dai_link(testo: str) -> tuple[str, ...]:
    """I nomi dei file dei link al deposito degli allegati di Discord: contano come allegati."""
    nomi: list[str] = []
    for grezzo in URL_NEL_TESTO.findall(pulisci(testo or ""))[:MAX_LINK]:
        parti = scomponi(grezzo.rstrip(".,;:!?)]}>*_~|"))
        if parti.host not in HOST_ALLEGATI:
            continue
        percorso = re.split(r"[?#]", parti.resto, maxsplit=1)[0].replace("\\", "/").rstrip("/")
        nome = unquote(percorso.rsplit("/", 1)[-1])
        if nome and nome not in nomi:
            nomi.append(nome)
    return tuple(nomi)
