"""
core/app/clip_logic.py
======================
Le regole pure delle clip di iYokai Desktop (CL2, D159, #108): tipo del video letto dai byte (mai dal nome o dal tipo
dichiarato), titoli puliti, codice di /clip/<codice>, tetti di dimensione e di numero. Niente Discord, niente database.
Funzioni coperte: SPEC D.14 (#108, D159)
"""

from __future__ import annotations

import re
import secrets

MAX_BYTE = 100_000_000  # il limite dei file nel server del bot (livello 3 di boost): 100 MB, contati in modo prudente
MAX_TITOLO = 100
MAX_GIOCO = 60
MAX_DURATA_S = 3600
LIMITE_UTENTE_GIORNO = 10  # nuove clip a persona in 24 ore
LIMITE_GLOBALE_GIORNO = 300  # nuove clip in tutto il bot in 24 ore
MAX_CLIP_UTENTE = 100  # clip tenute in archivio a persona
LUNGHEZZA_CODICE = 10
ALFABETO = "abcdefghjkmnpqrstuvwxyz23456789"  # niente 0 o 1 l i
_CODICE = re.compile(rf"^[{ALFABETO}]{{{LUNGHEZZA_CODICE}}}$")
_CONTROLLO = re.compile(r"[\x00-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
_SPAZI = re.compile(r"\s+")

# Marchi «ftyp» che sono immagini o altro, non video.
_MARCHI_NON_VIDEO = (b"heic", b"heix", b"hevc_", b"mif1", b"msf1", b"avif", b"avis", b"crx ", b"heim", b"heis")

ERR_VUOTA = "vuota"
ERR_TROPPO_GRANDE = "troppo_grande"
ERR_TIPO = "tipo_non_valido"
ERR_LIMITE_GIORNO = "limite_giorno"
ERR_LIMITE_GLOBALE = "limite_globale"
ERR_TROPPE_CLIP = "troppe_clip"


def tipo_dai_byte(testa: bytes) -> str | None:
    """`mp4`, `webm` oppure None. Si guardano i primi byte: il nome del file e il tipo dichiarato non contano."""
    if len(testa) >= 12 and testa[4:8] == b"ftyp":
        return None if testa[8:12].lower() in _MARCHI_NON_VIDEO else "mp4"
    if testa[:4] == b"\x1a\x45\xdf\xa3":
        # Matroska e WebM hanno la stessa intestazione: si distingue dal «DocType», nei primi byte.
        return "webm" if b"webm" in testa[:64] else None
    return None


def nome_file(codice: str, tipo: str) -> str:
    """Il nome che scegliamo noi: quello del programma non si usa mai."""
    return f"clip-{codice}.{tipo}"


def pulisci_titolo(testo: str, massimo: int) -> str:
    """Senza caratteri di controllo, spazi ridotti, tagliato; `@` non può fare ping."""
    pulito = _SPAZI.sub(" ", _CONTROLLO.sub(" ", str(testo))).strip()[:massimo].strip()
    return pulito.replace("@", "@\u200b")[:massimo] if "@" in pulito else pulito


def nuovo_codice() -> str:
    return "".join(secrets.choice(ALFABETO) for _ in range(LUNGHEZZA_CODICE))


def codice_valido(codice: str) -> bool:
    return bool(_CODICE.match(codice or ""))


def durata_valida(testo) -> int:
    try:
        return max(0, min(MAX_DURATA_S, int(testo)))
    except (TypeError, ValueError):
        return 0


def controlla_dimensione(dimensione: int, limite_server: int) -> str | None:
    if dimensione <= 0:
        return ERR_VUOTA
    if dimensione > min(MAX_BYTE, limite_server):
        return ERR_TROPPO_GRANDE
    return None


def controlla_limiti(*, utente_oggi: int, totale_oggi: int, utente_totale: int) -> str | None:
    if utente_oggi >= LIMITE_UTENTE_GIORNO:
        return ERR_LIMITE_GIORNO
    if totale_oggi >= LIMITE_GLOBALE_GIORNO:
        return ERR_LIMITE_GLOBALE
    if utente_totale >= MAX_CLIP_UTENTE:
        return ERR_TROPPE_CLIP
    return None
