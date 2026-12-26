"""
desktop/iyokai_desktop/clip_sessioni.py
=======================================
Le sessioni congelate dei momenti salienti: una cartella per sessione con i segmenti del buffer (collegati con hard link,
o copiati se il disco non li ammette: il buffer riparte e niente si sovrascrive), i segnalibri e due dati (gioco, data).
Elenco, cancellazione di una sessione, pulizia dopo N giorni e sotto un tetto di spazio. Mai percorsi fuori dalla cartella.
Funzioni coperte: SPEC D.14
Dipende da: clip.py
"""

from __future__ import annotations

import json
import os
import re
import shutil
from datetime import datetime
from pathlib import Path

from . import clip
from .clip import SEGMENTO, ErroreClip

_ID = re.compile(r"^\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}(?:_\d{1,3})?$")
MAX_SEGNALIBRI = 200
MAX_SESSIONI_IN_ELENCO = 200


def _collega(origine: Path, destinazione: Path) -> None:
    """Hard link (niente copia, niente spazio in più); se il disco non li sa fare (FAT, exFAT, rete) si copia."""
    try:
        os.link(origine, destinazione)
    except OSError:
        shutil.copy2(origine, destinazione)


class Sessioni:
    def __init__(self, cartella: Path) -> None:
        self.cartella = Path(cartella)

    # ------------------------------------------------ percorsi
    def _cartella_di(self, id_: str) -> Path:
        if not isinstance(id_, str) or not _ID.fullmatch(id_):
            raise ErroreClip("sessione_non_trovata")
        return self.cartella / id_

    @staticmethod
    def _dati(cartella: Path) -> Path:
        return cartella / "sessione.json"

    def _leggi_dati(self, id_: str) -> dict:
        try:
            dati = json.loads(self._dati(self._cartella_di(id_)).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise ErroreClip("sessione_non_trovata") from None
        if not isinstance(dati, dict) or not isinstance(dati.get("segmenti"), list):
            raise ErroreClip("sessione_non_trovata")
        return dati

    def _scrivi_dati(self, id_: str, dati: dict) -> None:
        percorso = self._dati(self._cartella_di(id_))
        provvisorio = percorso.with_suffix(".tmp")
        provvisorio.write_text(json.dumps(dati, ensure_ascii=False, indent=1), encoding="utf-8")
        provvisorio.replace(percorso)

    def _vista(self, id_: str, dati: dict) -> dict:
        segmenti = [n for n in dati["segmenti"] if isinstance(n, str) and clip._SEGMENTO.fullmatch(n)]
        return {
            "id": id_, "creata": str(dati.get("creata") or ""), "gioco": str(dati.get("gioco") or ""), "fps": int(dati.get("fps") or 60),
            "segmenti": segmenti, "durata": len(segmenti) * SEGMENTO, "aperta": bool(dati.get("aperta")),
            "segnalibri": [float(s) for s in dati.get("segnalibri", []) if isinstance(s, (int, float))][:MAX_SEGNALIBRI],
            "tracce_audio": int(dati.get("tracce_audio") or 0), "byte": self.byte(id_),
        }

    # ------------------------------------------------ creare e allungare
    def crea(self, buffer: Path, nomi: list[str], gioco: str, fps: int, tracce_audio: int, ora: datetime) -> dict:
        """Congela i segmenti `nomi` del `buffer` in una sessione nuova, con un segnalibro alla fine. Errore: `buffer_vuoto`."""
        if not nomi:
            raise ErroreClip("buffer_vuoto")
        id_ = self._id_libero(ora)
        cartella = self._cartella_di(id_)
        cartella.mkdir(parents=True)
        try:
            for nome in nomi:
                _collega(Path(buffer) / nome, cartella / nome)
        except OSError:
            shutil.rmtree(cartella, ignore_errors=True)
            raise ErroreClip("buffer_vuoto") from None
        self._scrivi_dati(id_, {
            "creata": ora.isoformat(), "gioco": gioco, "fps": fps, "tracce_audio": tracce_audio, "segmenti": list(nomi),
            "segnalibri": [len(nomi) * SEGMENTO], "aperta": True,
        })
        return self.leggi(id_)

    def _id_libero(self, ora: datetime) -> str:
        base = ora.strftime("%Y-%m-%d_%H-%M-%S")
        id_, n = base, 1
        while (self.cartella / id_).exists():
            id_, n = f"{base}_{n}", n + 1
        return id_

    def estendi(self, id_: str, buffer: Path, nomi: list[str]) -> dict | None:
        """
        Un altro momento nella stessa sessione: si aggiungono i segmenti nuovi e un segnalibro. Se tra l'ultimo segmento tenuto e
        il primo nuovo c'è un buco (il buffer li ha già cancellati), None: si deve aprire una sessione nuova.
        """
        dati = self._leggi_dati(id_)
        tenuti = dati["segmenti"]
        nuovi = [n for n in nomi if clip.numero_segmento(n) > clip.numero_segmento(tenuti[-1])] if tenuti else list(nomi)
        if nuovi and tenuti and clip.numero_segmento(nuovi[0]) != clip.numero_segmento(tenuti[-1]) + 1:
            return None
        cartella = self._cartella_di(id_)
        for nome in nuovi:
            _collega(Path(buffer) / nome, cartella / nome)
        dati["segmenti"] = tenuti + nuovi
        dati["segnalibri"] = (dati.get("segnalibri", []) + [len(dati["segmenti"]) * SEGMENTO])[-MAX_SEGNALIBRI:]
        self._scrivi_dati(id_, dati)
        return self.leggi(id_)

    # ------------------------------------------------ lettura
    def leggi(self, id_: str) -> dict:
        return self._vista(id_, self._leggi_dati(id_))

    def byte(self, id_: str) -> int:
        """Il peso dei segmenti. Con gli hard link lo spazio vero è condiviso con il buffer finché dura."""
        cartella = self._cartella_di(id_)
        totale = 0
        for f in cartella.glob("seg_*.ts"):
            try:
                totale += f.stat().st_size
            except OSError:
                continue
        return totale

    def percorsi(self, id_: str) -> list[Path]:
        """I segmenti in ordine, solo quelli che ci sono ancora su disco."""
        sessione = self.leggi(id_)
        cartella = self._cartella_di(id_)
        return [cartella / n for n in sessione["segmenti"] if (cartella / n).is_file()]

    def cartella_lavoro(self, id_: str) -> Path:
        lavoro = self._cartella_di(id_) / "lavoro"
        lavoro.mkdir(exist_ok=True)
        return lavoro

    def elenco(self) -> list[dict]:
        """Le sessioni, dalla più recente."""
        if not self.cartella.exists():
            return []
        trovate = []
        for c in self.cartella.iterdir():
            try:
                trovate.append(self.leggi(c.name))
            except ErroreClip:
                continue
        trovate.sort(key=lambda s: s["creata"], reverse=True)
        return trovate[:MAX_SESSIONI_IN_ELENCO]

    # ------------------------------------------------ cambi
    def chiudi(self, id_: str) -> None:
        """La sessione non è più «aperta»: i prossimi momenti ne aprono un'altra."""
        try:
            dati = self._leggi_dati(id_)
        except ErroreClip:
            return
        dati["aperta"] = False
        self._scrivi_dati(id_, dati)

    def elimina(self, id_: str) -> None:
        cartella = self._cartella_di(id_)
        if not self._dati(cartella).exists():
            raise ErroreClip("sessione_non_trovata")
        shutil.rmtree(cartella, ignore_errors=True)

    def pulisci(self, ora: datetime, giorni: int, tetto_byte: int, protette: set[str] | frozenset[str] = frozenset()) -> list[str]:
        """Toglie le sessioni più vecchie di `giorni` e, se serve, le più vecchie finché sta nel tetto. Ritorna gli id tolti."""
        voci = []
        for s in self.elenco():
            try:
                creata = datetime.fromisoformat(s["creata"]).timestamp()
            except ValueError:
                continue
            voci.append({"id": s["id"], "creata": creata, "byte": s["byte"]})
        tolti = clip.sessioni_da_cancellare(voci, ora.timestamp(), giorni, tetto_byte, protette)
        for id_ in tolti:
            self.elimina(id_)
        return tolti
