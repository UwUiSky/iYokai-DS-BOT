"""
desktop/iyokai_desktop/clip_registratore.py
===========================================
Il registratore: tiene ffmpeg (processo esterno, incluso nella build) che scrive il buffer a segmenti di 2 secondi in una
cartella a parte; «salva clip» unisce gli ultimi secondi senza fermare il gioco. Anche taglio, miniatura, informazioni di un
file e compressione per Discord (con i comandi di `clip.py`). La cattura è solo su Windows; il resto gira ovunque.
Processi e disco passano da `lancia` e `esegui` (si sostituiscono nelle prove); mai una riga di shell.
Funzioni coperte: SPEC D.14
Dipende da: clip.py
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from . import clip
from .clip import ErroreClip

NOMI_FFMPEG = ("ffmpeg.exe", "ffmpeg")
NASCONDI_FINESTRA = 0x08000000  # CREATE_NO_WINDOW: su Windows ffmpeg non apre una finestra nera


def trova_ffmpeg(cartelle: list[Path], cerca=shutil.which) -> str:
    """ffmpeg accanto al programma (cartella `ffmpeg/` o la stessa), altrimenti nel PATH. Errore: `ffmpeg_mancante`."""
    for cartella in cartelle:
        for nome in NOMI_FFMPEG:
            for candidato in (Path(cartella) / "ffmpeg" / nome, Path(cartella) / nome):
                if candidato.is_file():
                    return str(candidato)
    for nome in NOMI_FFMPEG:
        trovato = cerca(nome)
        if trovato:
            return trovato
    raise ErroreClip("ffmpeg_mancante")


def esegui_normale(comando: list[str], attesa: int = 900) -> tuple[int, str]:
    """(codice di uscita, testo di uscita e degli errori). Nessuna shell, nessuna finestra, tempo massimo."""
    flags = NASCONDI_FINESTRA if sys.platform.startswith("win") else 0
    try:
        r = subprocess.run(comando, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=attesa, creationflags=flags)
    except (OSError, subprocess.TimeoutExpired) as errore:
        return 1, str(errore)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def lancia_normale(comando: list[str], registro: Path):
    """Avvia ffmpeg e lo lascia girare; gli avvisi vanno in un file (mai in un tubo che si riempie)."""
    flags = NASCONDI_FINESTRA if sys.platform.startswith("win") else 0
    with open(registro, "wb") as f:
        return subprocess.Popen(comando, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=f, creationflags=flags)


class Strumenti:
    """Le operazioni su file con ffmpeg: informazioni, taglio, miniatura, compressione, elenco dei codificatori e dei dispositivi."""

    def __init__(self, ffmpeg: str, esegui=None) -> None:
        self.ffmpeg = ffmpeg
        self._esegui = esegui or esegui_normale

    def _fatto(self, comando: list[str], errore: str) -> None:
        codice, testo = self._esegui(comando)
        if codice != 0:
            raise ErroreClip(errore, {"dettaglio": testo[-300:]})

    def codificatori(self) -> set[str]:
        return clip.codificatori_dal_testo(self._testo([self.ffmpeg, "-hide_banner", "-encoders"]))

    def dispositivi_audio(self) -> list[str]:
        return clip.dispositivi_audio_dal_testo(self._testo([self.ffmpeg, "-hide_banner", "-list_devices", "true", "-f", "dshow", "-i", "dummy"]))

    def _testo(self, comando: list[str]) -> str:
        return self._esegui(comando)[1]

    def info(self, percorso: Path | str) -> dict:
        info = clip.info_dal_testo(self._testo([self.ffmpeg, "-hide_banner", "-i", str(percorso)]))
        if info["durata"] <= 0:
            raise ErroreClip("clip_vuota")
        return info

    def taglia(self, ingresso: Path, uscita: Path, inizio: float, fine: float) -> None:
        durata = self.info(ingresso)["durata"]
        inizio, fine = clip.taglio_valido(inizio, fine, durata)
        self._fatto(clip.comando_taglio(self.ffmpeg, str(ingresso), str(uscita), inizio, fine), "codifica_fallita")

    def miniatura(self, ingresso: Path, uscita: Path, secondo: float = 0.0) -> None:
        self._fatto(clip.comando_miniatura(self.ffmpeg, str(ingresso), str(uscita), secondo), "codifica_fallita")

    def comprimi(self, ingresso: Path, uscita: Path, decisione: clip.Decisione, codificatore: str, info: dict, cartella_lavoro: Path) -> int:
        """Una compressione (uno o due passaggi); ritorna la dimensione ottenuta. Pulisce i file dei passaggi."""
        nullo = "NUL" if sys.platform.startswith("win") else "/dev/null"
        registro = str(cartella_lavoro / "passaggio")
        try:
            for comando in clip.comandi_comprimi(self.ffmpeg, str(ingresso), str(uscita), decisione, codificatore, info["tracce_audio"], info["altezza"], nullo, registro):
                self._fatto(comando, "codifica_fallita")
        finally:
            for f in cartella_lavoro.glob("passaggio*"):
                f.unlink(missing_ok=True)
        return Path(uscita).stat().st_size


class Registratore:
    """Il buffer in memoria. `avvia(...)`, `salva(secondi, uscita)`, `ruota()`, `ferma()`."""

    def __init__(self, cartella: Path, ffmpeg: str, esegui=None, lancia=None, e_win: bool | None = None) -> None:
        self.cartella = Path(cartella)
        self.ffmpeg = ffmpeg
        self._esegui = esegui or esegui_normale
        self._lancia = lancia or lancia_normale
        self._attivo_su_windows = sys.platform.startswith("win") if e_win is None else e_win
        self._processo = None
        self.durata_massima = clip.DURATA_PREDEFINITA

    # ------------------------------------------------ stato
    def attivo(self) -> bool:
        return self._processo is not None and self._processo.poll() is None

    def _nomi(self) -> list[str]:
        return [p.name for p in self.cartella.glob("seg_*.ts")] if self.cartella.exists() else []

    # ------------------------------------------------ buffer
    def avvia(self, durata: int, codificatore: str, fps: int, fonte: str = "schermo", monitor: int = 0, audio_pc: str | None = None,
              microfono: str | None = None, finestra: int | None = None) -> None:
        """Errori: `solo_windows`, `durata_non_valida`, `gia_attivo`, `dispositivo_non_valido`."""
        if not self._attivo_su_windows:
            raise ErroreClip("solo_windows")
        if durata not in clip.DURATE or fps not in clip.FPS_AMMESSI:
            raise ErroreClip("durata_non_valida")
        if self.attivo():
            raise ErroreClip("gia_attivo")
        self.svuota()
        self.cartella.mkdir(parents=True, exist_ok=True)
        kbps = clip.BITRATE_BUFFER[1080] * (fps / 60 if fps < 60 else 1)
        comando = clip.comando_buffer(self.ffmpeg, str(self.cartella), codificatore, int(kbps), fps, fonte, monitor, audio_pc, microfono, finestra)
        self.durata_massima = durata
        self._processo = self._lancia(comando, self.cartella / "ffmpeg.log")

    def ferma(self) -> None:
        processo, self._processo = self._processo, None
        if processo is not None and processo.poll() is None:
            processo.terminate()
            try:
                processo.wait(timeout=5)
            except Exception:  # noqa: BLE001 - non risponde: si chiude con la forza
                processo.kill()
        self.svuota()

    def svuota(self) -> None:
        """Il buffer non resta sul disco quando si ferma."""
        if self.cartella.exists():
            shutil.rmtree(self.cartella, ignore_errors=True)

    def ruota(self) -> int:
        """Toglie i segmenti più vecchi della durata scelta. Ritorna quanti ne ha tolti (da chiamare ogni qualche secondo)."""
        vecchi = clip.segmenti_da_cancellare(self._nomi(), self.durata_massima)
        for nome in vecchi:
            (self.cartella / nome).unlink(missing_ok=True)
        return len(vecchi)

    # ------------------------------------------------ salvataggio
    def salva(self, secondi: int, uscita: Path) -> dict:
        """Unisce gli ultimi `secondi` secondi in `uscita` senza fermare la registrazione. Ritorna `{"durata": …}`. Errori: `non_attivo`, `buffer_vuoto`."""
        if not self.attivo():
            raise ErroreClip("non_attivo")
        scelti = clip.segmenti_da_unire(self._nomi(), min(int(secondi), self.durata_massima))
        if not scelti:
            raise ErroreClip("buffer_vuoto")
        lista = self.cartella / f"unisci_{datetime.now():%H%M%S%f}.txt"
        lista.write_text(clip.testo_lista_concatenazione([str(self.cartella / n) for n in scelti]), encoding="utf-8")
        try:
            Path(uscita).parent.mkdir(parents=True, exist_ok=True)
            codice, testo = self._esegui(clip.comando_unisci(self.ffmpeg, str(lista), str(uscita)))
        finally:
            lista.unlink(missing_ok=True)
        if codice != 0:
            Path(uscita).unlink(missing_ok=True)
            raise ErroreClip("codifica_fallita", {"dettaglio": testo[-300:]})
        return {"durata": len(scelti) * clip.SEGMENTO}
