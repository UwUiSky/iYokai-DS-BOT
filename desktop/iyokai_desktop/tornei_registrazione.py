"""
desktop/iyokai_desktop/tornei_registrazione.py
==============================================
La registrazione integrale delle partite di un torneo (D166). ffmpeg (lo stesso delle clip) scrive file continui a pezzi (720p a
30 fotogrammi, ~4 Mbit/s, una traccia audio del gioco; il microfono solo se la persona lo sceglie). I pezzi RESTANO su questo PC
in una cartella dedicata: appena un pezzo si chiude se ne calcola l'impronta SHA-256 e la si manda al servizio (dati minuscoli,
`/api/ac/registrazione/impronta`), così il file caricato dopo deve coincidere pezzo per pezzo. I pezzi non si cancellano prima
della fine della finestra di conservazione né con una richiesta aperta. Il caricamento parte solo se il servizio ha una richiesta
(un moderatore o il regolamento del torneo), a pezzi, verso indirizzi firmati a tempo; l'elenco dei pezzi su disco
(`manifesto.json`) è la coda persistente: se il PC si spegne si riprende da dove si era.
Funzioni coperte: SPEC D.19
Dipende da: clip.py, clip_registratore.py
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import time
from pathlib import Path

from . import clip
from .clip import ErroreClip
from .clip_registratore import lancia_normale, spazio_libero_normale

SEGMENTO_REGISTRAZIONE = 120  # secondi per pezzo
ALTEZZA = 720
FPS = 30
KBPS = 4000
DURATA_PREDEFINITA_S = 3600
TETTO_PREDEFINITO_GB = 20
CARTELLA = "tornei_registrazioni"
_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_PEZZO = re.compile(r"^pezzo_(\d{6})\.ts$")


def stima_byte(durata_s: int, tracce_audio: int = 1) -> int:
    """Quanto pesa al massimo una registrazione di `durata_s` secondi (col margine della stima)."""
    return int(clip.byte_al_secondo(KBPS, tracce_audio) * durata_s)


def sha256_file(percorso: Path) -> str:
    h = hashlib.sha256()
    with open(percorso, "rb") as f:
        for blocco in iter(lambda: f.read(1024 * 1024), b""):
            h.update(blocco)
    return h.hexdigest()


class Archivio:
    """La cartella dedicata: `<base>/tornei_registrazioni/<match>/` con i pezzi e `manifesto.json` (la coda persistente)."""

    def __init__(self, base: Path, ora=time.time) -> None:
        self.radice = Path(base) / CARTELLA
        self._ora = ora

    def cartella(self, match_id: str) -> Path:
        if not _ID.fullmatch(str(match_id)):
            raise ErroreClip("match_non_valido")
        return self.radice / str(match_id)

    def leggi(self, match_id: str) -> dict | None:
        try:
            dati = json.loads((self.cartella(match_id) / "manifesto.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return dati if isinstance(dati, dict) and isinstance(dati.get("pezzi"), list) else None

    def scrivi(self, match_id: str, dati: dict) -> None:
        cartella = self.cartella(match_id)
        cartella.mkdir(parents=True, exist_ok=True)
        temporaneo = cartella / "manifesto.json.tmp"
        temporaneo.write_text(json.dumps(dati, indent=1), encoding="utf-8")
        temporaneo.replace(cartella / "manifesto.json")  # mai un manifesto a metà

    def elenco(self) -> list[dict]:
        if not self.radice.is_dir():
            return []
        trovati = [self.leggi(c.name) for c in sorted(self.radice.iterdir()) if c.is_dir() and _ID.fullmatch(c.name)]
        return [m for m in trovati if m]

    def usato(self) -> int:
        """I byte occupati da tutte le registrazioni su questo PC."""
        if not self.radice.is_dir():
            return 0
        return sum(f.stat().st_size for f in self.radice.rglob("*") if f.is_file())

    def protetta(self, manifesto: dict) -> bool:
        """Prima della fine della finestra di revisione (o con una richiesta ancora aperta) non si cancella niente."""
        ora = self._ora()
        fino = manifesto.get("finestra_fino")
        if not isinstance(fino, (int, float)) or ora < fino:
            return True
        richiesta = manifesto.get("richiesta")
        da_caricare = any(not p.get("caricato") for p in manifesto["pezzi"])
        return bool(richiesta and richiesta.get("stato", "in_attesa") == "in_attesa" and da_caricare and ora < float(richiesta.get("scadenza") or 0))

    def elimina(self, match_id: str) -> None:
        """Errori: `registrazione_protetta` (finestra di revisione aperta o richiesta in corso), `registrazione_in_corso`."""
        manifesto = self.leggi(match_id)
        if manifesto is None:
            return
        if manifesto.get("stato") == "in_corso":
            raise ErroreClip("registrazione_in_corso")
        if self.protetta(manifesto):
            raise ErroreClip("registrazione_protetta")
        shutil.rmtree(self.cartella(match_id), ignore_errors=True)

    def ripulisci(self) -> list[str]:
        """Toglie le registrazioni la cui finestra di revisione è finita. Ritorna i match tolti."""
        tolti = []
        for m in self.elenco():
            try:
                self.elimina(m["match_id"])
            except ErroreClip:
                continue
            tolti.append(m["match_id"])
        return tolti

    def segna(self, match_id: str, **campi) -> dict:
        manifesto = self.leggi(match_id)
        assert manifesto is not None, match_id
        manifesto.update(campi)
        self.scrivi(match_id, manifesto)
        return manifesto


class Registrazione:
    """Una registrazione alla volta. `avvia(...)`, `tick()` (ogni qualche secondo), `ferma()`."""

    def __init__(self, archivio: Archivio, ffmpeg: str, lancia=None, spazio=None, e_win: bool | None = None, ora=time.time) -> None:
        import sys

        self.archivio, self.ffmpeg = archivio, ffmpeg
        self._lancia = lancia or lancia_normale
        self._spazio = spazio or spazio_libero_normale
        self._windows = sys.platform.startswith("win") if e_win is None else e_win
        self._ora = ora
        self._processo = None
        self.match_id: str | None = None

    def attiva(self) -> bool:
        return self._processo is not None and self._processo.poll() is None

    def avvia(
        self, match_id: str, torneo_id: str, codificatore: str, durata_massima_s: int = DURATA_PREDEFINITA_S, finestra_fino: float | None = None,
        carica_entro: float | None = None, audio_pc: str | None = None, microfono: str | None = None, fonte: str = "schermo", monitor: int = 0,
        finestra: int | None = None, tetto_gb: int = TETTO_PREDEFINITO_GB, segmento: int = SEGMENTO_REGISTRAZIONE, **prova,
    ) -> dict:
        """Errori: `solo_windows`, `gia_attivo`, `match_non_valido`, `spazio_insufficiente`, `tetto_registrazioni`, `dispositivo_non_valido`."""
        if not self._windows and not prova:
            raise ErroreClip("solo_windows")
        if self.attiva():
            raise ErroreClip("gia_attivo")
        cartella = self.archivio.cartella(match_id)
        tracce = sum(1 for d in (audio_pc, microfono) if d)
        stima = stima_byte(durata_massima_s, tracce)
        if self.archivio.usato() + stima > int(tetto_gb) * clip.GIB:
            raise ErroreClip("tetto_registrazioni", {"gb": int(tetto_gb)})
        clip.controlla_spazio(self._spazio(self.archivio.radice), stima)
        esistente = self.archivio.leggi(match_id)
        if esistente is not None and esistente.get("pezzi"):
            raise ErroreClip("registrazione_in_corso")  # una registrazione già fatta per questo match non si sovrascrive
        cartella.mkdir(parents=True, exist_ok=True)
        comando = clip.comando_a_segmenti(
            self.ffmpeg, str(cartella), codificatore, KBPS, FPS, fonte, monitor, audio_pc, microfono, finestra,
            segmento=segmento, prefisso="pezzo", altezza=ALTEZZA, **prova,
        )
        manifesto = {
            "match_id": str(match_id), "torneo_id": str(torneo_id), "iniziata": self._ora(), "stato": "in_corso", "finestra_fino": finestra_fino,
            "carica_entro": carica_entro, "microfono": bool(microfono), "pezzi": [], "richiesta": None, "completata": False,
        }
        self.archivio.scrivi(match_id, manifesto)
        self.match_id = str(match_id)
        self._processo = self._lancia(comando, cartella / "ffmpeg.log")
        return manifesto

    def _nomi(self) -> list[str]:
        cartella = self.archivio.cartella(self.match_id)
        return sorted(p.name for p in cartella.glob("pezzo_*.ts") if _PEZZO.match(p.name))

    def tick(self) -> list[dict]:
        """Chiude i pezzi finiti: ne calcola l'impronta e li scrive nel manifesto. Ritorna i pezzi nuovi."""
        if self.match_id is None:
            return []
        manifesto = self.archivio.leggi(self.match_id)
        if manifesto is None:
            return []
        noti = {p["nome"] for p in manifesto["pezzi"]}
        nomi = self._nomi()
        chiusi = nomi if not self.attiva() else nomi[:-1]  # l'ultimo è ancora in scrittura
        nuovi = []
        cartella = self.archivio.cartella(self.match_id)
        for nome in chiusi:
            if nome in noti:
                continue
            percorso = cartella / nome
            if percorso.stat().st_size == 0:
                continue
            pezzo = {"indice": int(_PEZZO.match(nome).group(1)), "nome": nome, "byte": percorso.stat().st_size, "sha256": sha256_file(percorso), "impronta_inviata": False, "caricato": False}
            manifesto["pezzi"].append(pezzo)
            nuovi.append(pezzo)
        if nuovi:
            self.archivio.scrivi(self.match_id, manifesto)
        return nuovi

    def ferma(self) -> list[dict]:
        """Ferma ffmpeg, chiude l'ultimo pezzo e segna la registrazione finita. Ritorna i pezzi chiusi ora."""
        processo, self._processo = self._processo, None
        if processo is not None and processo.poll() is None:
            processo.terminate()
            try:
                processo.wait(timeout=10)
            except Exception:  # noqa: BLE001 - non risponde: si chiude con la forza
                processo.kill()
        nuovi = self.tick()
        if self.match_id is not None and self.archivio.leggi(self.match_id) is not None:
            self.archivio.segna(self.match_id, stato="chiusa", finita=self._ora())
        self.match_id = None
        return nuovi


# ---------------------------------------------------------------- impronte e caricamento (coda persistente)
def invia_impronte(archivio: Archivio, match_id, servizio) -> int:
    """
    Manda al servizio le impronte dei pezzi chiusi che non sono ancora partite (dati minuscoli: numero e SHA-256). Senza rete si
    riprova alla prossima volta (il manifesto ricorda cosa manca). Ritorna quante ne sono partite.
    """
    from .servizio import ErroreServizio

    manifesto = archivio.leggi(match_id)
    if manifesto is None:
        return 0
    partite = 0
    for pezzo in manifesto["pezzi"]:
        if pezzo.get("impronta_inviata"):
            continue
        try:
            servizio.ac_impronta(int(match_id), pezzo["indice"], pezzo["sha256"])
        except ErroreServizio as errore:
            if errore.codice == "rete_non_raggiungibile":
                break
            raise
        pezzo["impronta_inviata"] = True
        partite += 1
    archivio.scrivi(match_id, manifesto)
    return partite


def carica(archivio: Archivio, match_id, servizio, avanzamento=None, fermati=None) -> dict:
    """
    Carica i pezzi non ancora caricati (solo se è stato chiesto), uno alla volta, ognuno verso il suo indirizzo firmato. Prima si
    ricalcola l'impronta: un pezzo diverso da quello registrato durante la partita NON parte (`pezzo_modificato`). Dopo ogni pezzo
    si dichiara al servizio (`ac_caricamento`) e si segna: se il PC si spegne si riprende dal primo mancante. `avanzamento(fatti,
    totali)`. Ritorna `{esito}` (`completata` o `in_corso`). Errori: `registrazione_in_corso`, `pezzo_modificato`, `file_mancante`,
    `caricamento_interrotto`, `caricamento_diverso` (il servizio dice che il pezzo non è quello della partita); quelli del servizio.
    """
    manifesto = archivio.leggi(match_id)
    if manifesto is None or not manifesto["pezzi"]:
        raise ErroreClip("file_mancante")
    if manifesto.get("stato") == "in_corso":
        raise ErroreClip("registrazione_in_corso")
    cartella = archivio.cartella(match_id)
    totali = len(manifesto["pezzi"])
    esito = "in_corso"
    for pezzo in manifesto["pezzi"]:
        if fermati is not None and fermati.is_set():
            raise ErroreClip("caricamento_interrotto")
        if pezzo.get("caricato"):
            continue
        percorso = cartella / pezzo["nome"]
        if not percorso.is_file():
            raise ErroreClip("file_mancante")
        if percorso.stat().st_size != pezzo["byte"] or sha256_file(percorso) != pezzo["sha256"]:
            raise ErroreClip("pezzo_modificato", {"indice": pezzo["indice"]})
        dove = servizio.ac_destinazione(int(match_id), pezzo["indice"], pezzo["byte"], pezzo["sha256"])
        servizio.carica_a_url_firmato(dove["url"], str(percorso), None, dove["intestazioni"])
        esito = servizio.ac_caricamento(int(match_id), pezzo["indice"], pezzo["sha256"])
        if esito == "diverso":
            raise ErroreClip("caricamento_diverso", {"indice": pezzo["indice"]})
        pezzo["caricato"] = True
        archivio.scrivi(match_id, manifesto)
        if avanzamento:
            avanzamento(sum(1 for p in manifesto["pezzi"] if p.get("caricato")), totali)
    archivio.segna(match_id, completata=esito == "completata" or all(p.get("caricato") for p in manifesto["pezzi"]))
    return {"esito": esito}
