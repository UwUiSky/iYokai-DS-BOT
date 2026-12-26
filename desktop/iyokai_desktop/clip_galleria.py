"""
desktop/iyokai_desktop/clip_galleria.py
=======================================
La galleria locale delle clip: una cartella per gioco, un file mp4 per clip con accanto un file `.json` (titolo, gioco,
durata, data, link condiviso) e la miniatura `.jpg`. Tutto resta sul PC della persona. Mai percorsi fuori dalla cartella.
Funzioni coperte: SPEC D.14
Dipende da: clip.py
"""

from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path

from . import cartella_sicura, nativo
from .clip import ErroreClip, nome_cartella_gioco, nome_file_clip

MAX_TITOLO = 100
MAX_CLIP_IN_ELENCO = 500
MAX_META_BYTE = 64 * 1024


def titolo_valido(testo: str | None) -> str:
    """Il titolo: da 1 a 100 caratteri, a capo e spazi doppi ripuliti. Errore: `titolo_non_valido`."""
    pulito = " ".join((testo or "").split())
    if not 0 < len(pulito) <= MAX_TITOLO:
        raise ErroreClip("titolo_non_valido")
    return pulito


class Galleria:
    def __init__(self, cartella: Path) -> None:
        self.cartella = Path(cartella)

    # ------------------------------------------------ percorsi
    def percorso_nuovo(self, gioco: str | None, titolo: str | None, ora: datetime) -> Path:
        """Dove mettere una clip nuova: `<cartella>/<gioco>/<data>_<titolo>.mp4` (la cartella si crea). Un nome già preso prende `-2`, `-3`…"""
        cartella = self.cartella / nome_cartella_gioco(gioco)
        cartella.mkdir(parents=True, exist_ok=True)
        percorso = cartella / nome_file_clip(titolo, ora)
        n = 2
        while percorso.exists() or self.miniatura(percorso).exists() or self._meta(percorso).exists():
            percorso = cartella / f"{nome_file_clip(titolo, ora)[:-4]}-{n}.mp4"
            n += 1
        return percorso

    def _dentro(self, percorso: Path | str) -> Path:
        p = Path(percorso).resolve()
        if not p.is_relative_to(self.cartella.resolve()) or p.suffix.lower() != ".mp4":
            raise ErroreClip("file_fuori_dalla_cartella")
        return p

    @staticmethod
    def _meta(p: Path) -> Path:
        return p.with_suffix(".json")

    @staticmethod
    def miniatura(p: Path) -> Path:
        return p.with_suffix(".jpg")

    # ------------------------------------------------ dati di una clip
    def leggi(self, percorso: Path | str) -> dict:
        p = self._dentro(percorso)
        try:
            dati = json.loads(cartella_sicura.leggi_file_sicuro(self._meta(p), MAX_META_BYTE).decode("utf-8"))  # senza seguire collegamenti (le clip del torneo stanno in una cartella di sistema)
        except (OSError, ValueError):
            dati = {}
        dati = dati if isinstance(dati, dict) else {}
        try:
            stato = p.stat()
        except OSError:
            raise ErroreClip("file_mancante") from None
        return {
            "percorso": str(p), "titolo": str(dati.get("titolo") or p.stem), "gioco": str(dati.get("gioco") or p.parent.name),
            "durata": float(dati.get("durata") or 0), "creata": str(dati.get("creata") or datetime.fromtimestamp(stato.st_mtime).isoformat()),
            "link": str(dati.get("link") or ""), "byte": stato.st_size, "miniatura": str(self.miniatura(p)) if self.miniatura(p).exists() else "",
        }

    def scrivi(self, percorso: Path | str, **campi) -> dict:
        """Aggiorna titolo, gioco, durata, creata, link di una clip."""
        p = self._dentro(percorso)
        attuali = self.leggi(p)
        nuovi = {k: attuali[k] for k in ("titolo", "gioco", "durata", "creata", "link")}
        for chiave, valore in campi.items():
            assert chiave in nuovi, chiave
            nuovi[chiave] = titolo_valido(valore) if chiave == "titolo" else valore
        self._meta(p).write_text(json.dumps(nuovi, ensure_ascii=False, indent=1), encoding="utf-8")
        return self.leggi(p)

    def elenco(self) -> list[dict]:
        """Le clip, dalla più recente: al massimo 500."""
        if not self.cartella.exists():
            return []
        trovate = []
        for p in self.cartella.glob("*/*.mp4"):
            try:
                trovate.append(self.leggi(p))
            except ErroreClip:
                continue
        trovate.sort(key=lambda c: c["creata"], reverse=True)
        return trovate[:MAX_CLIP_IN_ELENCO]

    def elimina(self, percorso: Path | str) -> None:
        p = self._dentro(percorso)
        for f in (p, self._meta(p), self.miniatura(p)):
            f.unlink(missing_ok=True)

    def copia_come(self, sorgente: Path | str, destinazione: Path) -> None:
        shutil.copyfile(self._dentro(sorgente), destinazione)


nativo.usa(globals(), "titolo_valido", errore=ErroreClip)
