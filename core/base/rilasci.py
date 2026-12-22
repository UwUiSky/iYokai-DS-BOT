"""
core/base/rilasci.py
====================
I rilasci di iYokai Desktop ospitati dal bot (AG, D163, #108): la cartella `data/rilasci/`, il manifesto firmato con
Ed25519 e i controlli che il servizio fa sulle versioni. Il bot NON firma mai: serve il manifesto fatto dall'owner
(`scripts/firma_rilascio.py`) e lo mostra solo se la firma vale con la chiave pubblica scritta nel `.env`
(`RILASCI_CHIAVE_PUBBLICA`). Senza chiave, o senza rilasci, il servizio non rifiuta nessuna versione.
Cartelle: `<canale>/manifesto.json` + `manifesto.sig` (il rilascio in corso), `storico/<versione>-<canale>.json|sig`
(i rilasci passati: le loro build restano riconosciute), `desktop/<versione>/<file>`, `ffmpeg/<file>` + `ffmpeg/ffmpeg.json`.
Funzioni coperte: SPEC D.16 (#108)
Dipende da: cryptography
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import logging
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from core.json_sicuro import carica_json

logger = logging.getLogger("iyokai.rilasci")

CANALI = ("stabile", "prova")
MAX_MANIFESTO = 256 * 1024
MAX_FILE_PER_MANIFESTO = 20
MAX_INSTALLATI = 5000
MAX_NOTA = 600
RINNOVO_SECONDI = 30  # ogni quanto si rilegge la cartella (solo se un file è cambiato)
_VERSIONE = re.compile(r"^\d{1,4}\.\d{1,4}\.\d{1,4}$")
_SHA = re.compile(r"^[0-9a-f]{64}$")
_NOME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._\-]{0,119}$")
_SEGMENTO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._\-]{0,119}$")
PERCORSO_DOWNLOAD = re.compile(r"^[A-Za-z0-9._\-]{1,120}(/[A-Za-z0-9._\-]{1,120}){1,2}$")
_LINGUA = re.compile(r"^[a-z]{2}(-[A-Z]{2})?$")


def canonico(dati) -> bytes:
    """La forma che si firma: JSON con chiavi ordinate, senza spazi, UTF-8. Uguale in `scripts/firma_rilascio.py` e nel programma."""
    return json.dumps(dati, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def versione_tupla(testo) -> tuple[int, int, int] | None:
    if not isinstance(testo, str) or not _VERSIONE.match(testo):
        return None
    a, b, c = testo.split(".")
    return int(a), int(b), int(c)


def chiave_da_testo(testo: str | None) -> Ed25519PublicKey | None:
    """La chiave pubblica scritta come base64 di 32 byte, o None se manca o è storta."""
    try:
        grezzo = base64.b64decode((testo or "").strip(), validate=True)
        return Ed25519PublicKey.from_public_bytes(grezzo) if len(grezzo) == 32 else None
    except (ValueError, TypeError):
        return None


def firma_valida(manifesto: dict, firma_b64: str, chiave: Ed25519PublicKey) -> bool:
    try:
        chiave.verify(base64.b64decode(firma_b64.strip(), validate=True), canonico(manifesto))
        return True
    except (InvalidSignature, ValueError, TypeError, AttributeError):
        return False


def _voce_file_valida(v) -> bool:
    return (
        isinstance(v, dict) and isinstance(v.get("nome"), str) and bool(_NOME.match(v["nome"]))
        and isinstance(v.get("percorso"), str) and bool(PERCORSO_DOWNLOAD.match(v["percorso"])) and ".." not in v["percorso"]
        and v["percorso"].rsplit("/", 1)[-1] == v["nome"]
        and isinstance(v.get("sha256"), str) and bool(_SHA.match(v["sha256"]))
        and type(v.get("dimensione")) is int and 0 < v["dimensione"] <= 2 * 1024**3
    )


def manifesto_valido(m) -> bool:
    """La forma del manifesto: versione, canale, minima, build, file e SHA dei file installati. Una forma storta si rifiuta tutta."""
    if not isinstance(m, dict) or versione_tupla(m.get("versione")) is None or versione_tupla(m.get("minima")) is None:
        return False
    if versione_tupla(m["minima"]) > versione_tupla(m["versione"]) or m.get("canale") not in CANALI:
        return False
    if not isinstance(m.get("data"), str) or not re.match(r"^\d{4}-\d{2}-\d{2}$", m["data"]):
        return False
    if type(m.get("firmato_il")) is not int or m["firmato_il"] <= 0:  # contro i manifesti vecchi rimandati
        return False
    if not isinstance(m.get("build"), str) or not _SHA.match(m["build"]):
        return False
    file = m.get("file")
    if not isinstance(file, list) or not 1 <= len(file) <= MAX_FILE_PER_MANIFESTO or not all(_voce_file_valida(v) for v in file):
        return False
    note = m.get("note")
    if not isinstance(note, dict) or not all(isinstance(k, str) and _LINGUA.match(k) and isinstance(v, str) and len(v) <= MAX_NOTA for k, v in note.items()):
        return False
    installati = m.get("installati")
    if not isinstance(installati, dict) or not 1 <= len(installati) <= MAX_INSTALLATI:
        return False
    return all(isinstance(p, str) and 0 < len(p) <= 300 and not p.startswith(("/", "\\")) and ".." not in p and isinstance(s, str) and _SHA.match(s) for p, s in installati.items())


def build_dei_file_installati(installati: dict[str, str]) -> str:
    """L'identificativo della build: SHA-256 dell'elenco canonico dei file installati con i loro SHA."""
    return hashlib.sha256(canonico(installati)).hexdigest()


@dataclass(frozen=True)
class Rilascio:
    manifesto: dict
    firma: str
    grezzo: bytes  # il manifesto in forma canonica (serve all'ETag)


@dataclass
class Stato:
    """Ciò che si sa dei rilasci dopo l'ultima lettura."""

    correnti: dict[str, Rilascio] = field(default_factory=dict)  # canale -> rilascio in corso
    build: dict[str, str] = field(default_factory=dict)  # build -> versione (anche dei rilasci passati)
    scaricabili: dict[str, dict] = field(default_factory=dict)  # percorso -> {sha256, dimensione}
    minima: tuple[int, int, int] | None = None  # dal canale stabile

    @property
    def attivo(self) -> bool:
        """I controlli sulle versioni valgono solo con la chiave scritta e un rilascio stabile firmato."""
        return self.minima is not None


def _leggi_coppia(json_file: Path, sig_file: Path, chiave: Ed25519PublicKey) -> Rilascio | None:
    try:
        if json_file.stat().st_size > MAX_MANIFESTO or sig_file.stat().st_size > 1024:
            return None
        manifesto = carica_json(json_file.read_bytes())
        firma = sig_file.read_text(encoding="ascii").strip()
    except (OSError, ValueError):
        return None
    if not manifesto_valido(manifesto) or not firma_valida(manifesto, firma, chiave):
        logger.warning("Manifesto %s scartato: forma o firma non valide.", json_file.name)
        return None
    return Rilascio(manifesto, firma, canonico(manifesto))


def _firma_cartella(radice: Path) -> tuple:
    """Nome, data e peso dei file che contano: se non cambia, non si rilegge niente."""
    pezzi = []
    for pattern in ("*/manifesto.json", "*/manifesto.sig", "storico/*.json", "storico/*.sig", "ffmpeg/ffmpeg.json"):
        for p in sorted(radice.glob(pattern)):
            try:
                s = p.stat()
                pezzi.append((str(p.relative_to(radice)), s.st_mtime_ns, s.st_size))
            except OSError:
                continue
    return tuple(pezzi)


def _elenco_ffmpeg(radice: Path) -> dict[str, dict]:
    """I file di ffmpeg ospitati (`ospita_ffmpeg.py` scrive l'elenco): percorso -> {sha256, dimensione}."""
    try:
        dati = carica_json((radice / "ffmpeg" / "ffmpeg.json").read_bytes()[:MAX_MANIFESTO])
    except (OSError, ValueError):
        return {}
    voci = dati.get("file") if isinstance(dati, dict) else None
    if not isinstance(voci, list):
        return {}
    return {v["percorso"]: {"sha256": v["sha256"], "dimensione": v["dimensione"]} for v in voci[:MAX_FILE_PER_MANIFESTO] if _voce_file_valida(v) and v["percorso"].startswith("ffmpeg/")}


def leggi_stato(radice: Path, chiave: Ed25519PublicKey | None) -> Stato:
    """Rilegge la cartella. Senza chiave pubblica non si fida di niente: stato vuoto."""
    stato = Stato()
    if chiave is None or not radice.is_dir():
        return stato
    for canale in CANALI:
        r = _leggi_coppia(radice / canale / "manifesto.json", radice / canale / "manifesto.sig", chiave)
        if r is not None and r.manifesto["canale"] == canale:
            stato.correnti[canale] = r
    tutti = list(stato.correnti.values())
    for json_file in sorted((radice / "storico").glob("*.json"))[:500]:
        r = _leggi_coppia(json_file, json_file.with_suffix(".sig"), chiave)
        if r is not None:
            tutti.append(r)
    for r in tutti:
        stato.build[r.manifesto["build"]] = r.manifesto["versione"]
    for r in stato.correnti.values():
        for v in r.manifesto["file"]:
            stato.scaricabili[v["percorso"]] = {"sha256": v["sha256"], "dimensione": v["dimensione"]}
    stato.scaricabili.update(_elenco_ffmpeg(radice))
    stabile = stato.correnti.get("stabile")
    stato.minima = versione_tupla(stabile.manifesto["minima"]) if stabile else None
    return stato


class Archivio:
    """Lo stato dei rilasci in memoria, riletto al più ogni `RINNOVO_SECONDI` e solo se i file sono cambiati."""

    def __init__(self, radice: Path, chiave_testo: str | None, ora=time.monotonic) -> None:
        self.radice = Path(radice)
        self.chiave = chiave_da_testo(chiave_testo)
        self._ora = ora
        self._stato = Stato()
        self._firma: tuple | None = None
        self._ultimo = -1e9

    async def stato(self) -> Stato:
        if self.chiave is None:
            return self._stato
        if self._ora() - self._ultimo >= RINNOVO_SECONDI:
            self._ultimo = self._ora()
            firma = await asyncio.to_thread(_firma_cartella, self.radice) if self.radice.is_dir() else ()
            if firma != self._firma:
                self._stato = await asyncio.to_thread(leggi_stato, self.radice, self.chiave)
                self._firma = firma
        return self._stato


def controlla_versione(stato: Stato, versione: str | None, build: str | None) -> tuple[int, str] | None:
    """
    None se va bene, altrimenti (stato HTTP, parola): 426 `aggiornamento_richiesto` (versione sotto la minima o mancante)
    o 403 `build_sconosciuta` (la build non è in nessun manifesto firmato, o non è di quella versione).
    """
    if not stato.attivo:
        return None
    v = versione_tupla(versione)
    if v is None or v < stato.minima:
        return 426, "aggiornamento_richiesto"
    if not isinstance(build, str) or stato.build.get(build) != versione:
        return 403, "build_sconosciuta"
    return None
