"""
desktop/iyokai_desktop/integrita.py
===================================
L'integrità dell'installazione (AG, D163, #108): accanto al programma c'è `integrita.json` con l'elenco dei file installati
e il loro SHA-256, firmato dall'owner (`integrita.sig`, Ed25519). All'avvio il programma controlla la firma con la chiave
pubblica incorporata e poi ogni file: se ne manca o ne è cambiato uno, o c'è un programma in più accanto a lui, l'installazione
è «danneggiata o modificata» e le funzioni del servizio si fermano finché non si reinstalla. L'identificativo della build
(`build`) si manda al servizio con ogni chiamata. Nessuna impronta del computer, nessun processo nascosto.
Questo alza il costo di una copia manomessa, non lo azzera: la protezione vera sta nel servizio, che lega tutto al codice
del dispositivo dell'account.
Funzioni coperte: SPEC D.16
Dipende da: aggiornamenti.py (firma e forma canonica), chiave_rilasci.py
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

from . import VERSIONE, nativo
from .aggiornamenti import build_dei_file, sha256_file, verifica_firma
from .chiave_rilasci import CHIAVE_PUBBLICA

NOME_INTEGRITA = "integrita.json"
NOME_FIRMA = "integrita.sig"
MAX_FILE_INTEGRITA = 2 * 1024 * 1024
SUFFISSI_ESEGUIBILI = (".exe", ".dll", ".pyd", ".bat", ".cmd", ".ps1", ".vbs", ".js", ".scr", ".msi")
MAX_PROBLEMI = 20
_build: str | None = None


@dataclass
class Esito:
    ok: bool
    motivo: str = "ok"  # ok, sviluppo, integrita_mancante, integrita_firma_non_valida, integrita_storta, modificata
    build: str | None = None
    problemi: list[str] = field(default_factory=list)


def e_compilato() -> bool:
    """True nel programma costruito con Nuitka (o congelato): lì l'integrità è obbligatoria."""
    return bool(getattr(sys, "frozen", False)) or "__compiled__" in globals()


def cartella_installazione() -> Path:
    return Path(sys.executable).resolve().parent


def intestazioni() -> dict[str, str]:
    """`X-Iyokai-Versione` sempre; `X-Iyokai-Build` solo dopo un controllo riuscito."""
    risultato = {"X-Iyokai-Versione": VERSIONE}
    if _build:
        risultato["X-Iyokai-Build"] = _build
    return risultato


def imposta_build(build: str | None) -> None:
    global _build
    _build = build


def _percorso_sicuro(rel: str) -> bool:
    return bool(rel) and not rel.startswith(("/", "\\")) and ".." not in rel.split("/") and ":" not in rel and "\\" not in rel


def controlla(cartella: Path, chiave: str | None = None, compilato: bool | None = None) -> Esito:
    """
    Controlla l'installazione in `cartella`. Senza chiave pubblica o fuori dal programma costruito: `sviluppo` (ok, nessun
    controllo). Altrimenti la firma e ogni file; l'elenco dei problemi è corto (al massimo 20 nomi).
    """
    chiave = CHIAVE_PUBBLICA if chiave is None else chiave
    compilato = e_compilato() if compilato is None else compilato
    if not chiave or not compilato:
        return Esito(True, "sviluppo")
    try:
        build, problemi = _controlla_file(cartella, chiave, VERSIONE)
    except IntegritaRifiutata as e:
        return Esito(False, str(e))
    return Esito(False, "modificata", build, problemi) if problemi else Esito(True, "ok", build)


class IntegritaRifiutata(Exception):
    """L'argomento è il motivo: `integrita_mancante`, `integrita_storta`, `integrita_firma_non_valida`."""


def _controlla_file(cartella: Path, chiave: str, versione: str) -> tuple[str, list[str]]:
    """La build e i file che non tornano (al massimo 20): prima la forma e la firma dell'elenco, poi ogni file."""
    try:
        grezzo = (cartella / NOME_INTEGRITA).read_bytes()[: MAX_FILE_INTEGRITA + 1]
        firma = (cartella / NOME_FIRMA).read_text(encoding="ascii").strip()
    except (OSError, UnicodeDecodeError):
        raise IntegritaRifiutata("integrita_mancante") from None
    try:
        dati = json.loads(grezzo) if len(grezzo) <= MAX_FILE_INTEGRITA else None
        installati = dati["installati"] if isinstance(dati, dict) else None
        assert isinstance(installati, dict) and installati and all(isinstance(p, str) and isinstance(s, str) for p, s in installati.items())
        assert dati.get("versione") == versione and dati.get("build") == build_dei_file(installati)
    except (ValueError, KeyError, AssertionError, TypeError):
        raise IntegritaRifiutata("integrita_storta") from None
    if not verifica_firma(dati, firma, chiave):
        raise IntegritaRifiutata("integrita_firma_non_valida")
    problemi: list[str] = []
    for rel, sha in installati.items():
        if not _percorso_sicuro(rel):
            problemi.append(rel[:80])
            continue
        file = cartella / rel
        try:
            if not file.is_file() or sha256_file(file) != sha:
                problemi.append(rel)
        except OSError:
            problemi.append(rel)
    for posto in (cartella, cartella / "ffmpeg"):  # un programma in più dove Windows cerca le librerie: solo qui, non in tutto l'albero
        for file in sorted(posto.glob("*")) if posto.is_dir() else []:
            _extra(file, cartella, installati, problemi)
    return dati["build"], problemi[:MAX_PROBLEMI]


def _extra(file: Path, cartella: Path, installati: dict, problemi: list[str]) -> None:
    if len(problemi) < MAX_PROBLEMI and file.is_file() and file.suffix.lower() in SUFFISSI_ESEGUIBILI and not file.name.lower().startswith("unins"):
        rel = file.relative_to(cartella).as_posix()
        if rel not in installati:
            problemi.append(rel)


def ffmpeg_per_elevati(cartella: Path, destinazione: Path, chiave: str | None = None, compilato: bool | None = None) -> str | None:
    """
    Per il programma ELEVATO (modalità torneo): ffmpeg non si lancia da una cartella scrivibile dall'utente (e mai dal PATH). Si copia quello
    installato in `destinazione` (una cartella sicura, solo SYSTEM e Administrators) e si controlla la COPIA contro l'impronta del manifesto di
    integrità firmato; se non torna: `ffmpeg_non_fidato`. Ritorna il percorso della copia, o None fuori dal programma costruito (sviluppo).
    """
    from .clip import ErroreClip

    chiave = CHIAVE_PUBBLICA if chiave is None else chiave
    compilato = e_compilato() if compilato is None else compilato
    if not compilato:
        return None
    if not chiave:  # programma costruito senza chiave dei rilasci: niente da cui fidarsi, da elevati non si lancia
        raise ErroreClip("ffmpeg_non_fidato")
    try:
        return _copia_ffmpeg(cartella, destinazione, chiave)
    except IntegritaRifiutata as e:
        raise ErroreClip(str(e)) from None


def _copia_ffmpeg(cartella: Path, destinazione: Path, chiave: str) -> str:
    import shutil

    try:
        dati = json.loads((cartella / NOME_INTEGRITA).read_bytes()[: MAX_FILE_INTEGRITA + 1])
        firma = (cartella / NOME_FIRMA).read_text(encoding="ascii").strip()
        installati = dati["installati"]
        assert isinstance(installati, dict) and verifica_firma(dati, firma, chiave)
    except (OSError, ValueError, KeyError, AssertionError, TypeError):
        raise IntegritaRifiutata("ffmpeg_non_fidato") from None
    for rel in ("ffmpeg/ffmpeg.exe", "ffmpeg.exe"):
        atteso = installati.get(rel)
        if isinstance(atteso, str) and (cartella / rel).is_file():
            copia = destinazione / "ffmpeg.exe"
            shutil.copyfile(cartella / rel, copia)
            if sha256_file(copia) != atteso:
                copia.unlink(missing_ok=True)
                raise IntegritaRifiutata("ffmpeg_non_fidato")
            return str(copia)
    raise IntegritaRifiutata("ffmpeg_non_fidato")


nativo.usa(globals(), "_percorso_sicuro")
nativo.usa(globals(), "_controlla_file", "_copia_ffmpeg", errore=IntegritaRifiutata)
