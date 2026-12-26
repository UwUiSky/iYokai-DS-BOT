"""
desktop/iyokai_desktop/tornei_sessione.py
=========================================
La registrazione cifrata dell'intera sessione di un torneo con l'AC (D197), dall'inizio alla fine. Si riusa la registrazione a pezzi del
torneo (ffmpeg, pezzi da 2 minuti): ogni pezzo chiuso si cifra con AES-256-GCM (la chiave la dà il servizio e sta solo in memoria: dopo un
riavvio si richiede), il file in chiaro si cancella, e il pezzo entra in una catena (ogni anello dipende dal precedente: un pezzo tolto o cambiato
si vede) con una firma fatta con la chiave della sessione. Al servizio vanno prima i dati del pezzo (numero, peso, impronta, anello, firma) e
poi il file cifrato, con riprese; a fine torneo la sessione si chiude e i file locali già caricati si tolgono. L'elenco dei pezzi su disco è la
coda persistente: se il PC si spegne o si riavvia si riprende dall'ultimo pezzo.
Funzioni coperte: SPEC D.20 (TR1, #179)
Dipende da: tornei_registrazione.py (Archivio, Registrazione), clip.py, servizio.py
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from pathlib import Path

from . import nativo
from .clip import ErroreClip
from .servizio import ErroreServizio
from .tornei_registrazione import Archivio, Registrazione, sha256_file

CATENA_INIZIALE = "0" * 64
INTESTAZIONE = b"IYS1"
CARTELLA = "tornei_sessioni"
MAX_PEZZO_BYTE = 512 * 1024 * 1024


# ---------------------------------------------------------------- catena, firma, cifratura (le stesse regole del bot, core/tornei/tornei_sessione_logic.py)
def catena_successiva(precedente: str, numero: int, sha256: str) -> str:
    return hashlib.sha256(bytes.fromhex(precedente or CATENA_INIZIALE) + int(numero).to_bytes(4, "big") + bytes.fromhex(sha256)).hexdigest()


def firma_catena(chiave: bytes, sessione_id: int, numero: int, catena: str) -> str:
    firmante = hmac.new(chiave, b"iyokai-sessione-firma", hashlib.sha256).digest()
    return hmac.new(firmante, f"{int(sessione_id)}:{int(numero)}:{catena}".encode(), hashlib.sha256).hexdigest()


def _aad(sessione_id: int, numero: int) -> bytes:
    return f"sessione:{int(sessione_id)}:{int(numero)}".encode()


def cifra_file(chiave: bytes, sessione_id: int, numero: int, origine: Path, destinazione: Path) -> int:
    """`INTESTAZIONE + nonce + testo cifrato`. Il file in chiaro NON si cancella qui. Ritorna i byte scritti."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    if origine.stat().st_size > MAX_PEZZO_BYTE:
        raise ErroreClip("pezzo_troppo_grande")
    nonce = os.urandom(12)
    dati = INTESTAZIONE + nonce + AESGCM(chiave).encrypt(nonce, origine.read_bytes(), _aad(sessione_id, numero))
    temporaneo = destinazione.with_suffix(".tmp")
    temporaneo.write_bytes(dati)
    temporaneo.replace(destinazione)
    return len(dati)


def decifra_bytes(chiave: bytes, sessione_id: int, numero: int, dati: bytes) -> bytes:
    """Per la revisione (e per i test). Un byte cambiato, o un pezzo spostato in un'altra posizione: `pezzo_non_valido`."""
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    if not dati.startswith(INTESTAZIONE) or len(dati) < len(INTESTAZIONE) + 12 + 16:
        raise ErroreClip("pezzo_non_valido")
    nonce = dati[len(INTESTAZIONE):len(INTESTAZIONE) + 12]
    try:
        return AESGCM(chiave).decrypt(nonce, dati[len(INTESTAZIONE) + 12:], _aad(sessione_id, numero))
    except InvalidTag:
        raise ErroreClip("pezzo_non_valido") from None


class SessioneRegistrata:
    """Una sessione per torneo. `avvia()`, `tick()` ogni qualche secondo, `chiudi()` a fine torneo, `riprendi_caricamento()` anche dopo."""

    def __init__(self, base: Path, servizio_di, torneo_id: int, ffmpeg: str, lancia=None, spazio=None, e_win: bool | None = None, ora=time.time) -> None:
        self.base, self.torneo_id, self._servizio_di, self._ora = Path(base), int(torneo_id), servizio_di, ora
        self.cartella = self.base / CARTELLA / f"torneo_{self.torneo_id}"
        self._archivio = Archivio(self.base / CARTELLA, ora)
        self._reg = Registrazione(self._archivio, ffmpeg, lancia=lancia, spazio=spazio, e_win=e_win, ora=ora)
        self._chiave: bytes | None = None  # MAI su disco: dopo un riavvio si richiede al servizio
        self.stato = self._leggi() or {"sessione": None, "torneo": self.torneo_id, "corse": 0, "ultimo_numero": -1,
                                       "ultima_catena": CATENA_INIZIALE, "pezzi": [], "chiusa": False}

    # ------------------------------------------------ manifesto
    def _leggi(self) -> dict | None:
        try:
            dati = json.loads((self.cartella / "sessione.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return dati if isinstance(dati, dict) and isinstance(dati.get("pezzi"), list) else None

    def _scrivi(self) -> None:
        self.cartella.mkdir(parents=True, exist_ok=True)
        temporaneo = self.cartella / "sessione.json.tmp"
        temporaneo.write_text(json.dumps(self.stato, indent=1), encoding="utf-8")
        temporaneo.replace(self.cartella / "sessione.json")  # mai un manifesto a metà

    def attiva(self) -> bool:
        return self._reg.attiva()

    def chiusa(self) -> bool:
        return bool(self.stato.get("chiusa"))

    def da_caricare(self) -> int:
        return sum(1 for p in self.stato["pezzi"] if not p.get("caricato"))

    # ------------------------------------------------ avvio e ripresa
    def _collega(self) -> None:
        """Chiede al servizio la sessione (o la riprende) e ne tiene la chiave solo in memoria."""
        r = self._servizio_di().ac_sessione_avvia(self.torneo_id)
        chiave = base64.b64decode(r["chiave"])
        if len(chiave) != 32:
            raise ErroreServizio("risposta_non_valida")
        if self.stato["sessione"] not in (None, r["sessione"]):
            raise ErroreServizio("risposta_non_valida")
        self._chiave, self.stato["sessione"] = chiave, r["sessione"]
        if r["ultimo_numero"] > self.stato["ultimo_numero"]:  # il servizio ne ha di più (dati locali persi): si riparte dopo i suoi
            self.stato["ultimo_numero"], self.stato["ultima_catena"] = r["ultimo_numero"], r["ultima_catena"]
        self._scrivi()

    def avvia(self, codificatore: str, audio_pc: str | None = None, fonte: str = "schermo", monitor: int = 0, tetto_gb: int = 20, **prova) -> None:
        """Errori: quelli del servizio (`ac_consenso_mancante`…) e della registrazione (`ffmpeg`, `spazio_insufficiente`, `solo_windows`)."""
        if self.chiusa():
            raise ErroreClip("sessione_chiusa")
        if self._reg.attiva():
            return
        self._collega()
        self._raccogli_vecchie_corse()  # pezzi lasciati in chiaro da un riavvio: si cifrano prima di tutto
        self.stato["corse"] += 1
        self._scrivi()
        self._reg.avvia(f"s{self.torneo_id}-{self.stato['corse']}", str(self.torneo_id), codificatore, 3600, None, None, audio_pc, None, fonte,
                        monitor, None, tetto_gb, **prova)

    def _raccogli_vecchie_corse(self) -> None:
        for corsa in range(1, self.stato["corse"] + 1):
            self._cifra_corsa(f"s{self.torneo_id}-{corsa}", tutti=True)

    # ------------------------------------------------ pezzi
    def _cifra_corsa(self, id_corsa: str, tutti: bool = False) -> int:
        cartella = self._archivio.cartella(id_corsa)
        if not cartella.is_dir():
            return 0
        nomi = sorted(p.name for p in cartella.glob("pezzo_*.ts"))
        if not tutti and self._reg.attiva() and self._reg.match_id == id_corsa:
            nomi = nomi[:-1]  # l'ultimo è ancora in scrittura
        fatti = 0
        for nome in nomi:
            origine = cartella / nome
            if origine.stat().st_size == 0:
                origine.unlink(missing_ok=True)
                continue
            self._aggiungi(origine)
            fatti += 1
        if tutti and fatti == 0 and not any(cartella.glob("pezzo_*.ts")):
            import shutil

            shutil.rmtree(cartella, ignore_errors=True)
        return fatti

    def _aggiungi(self, origine: Path) -> None:
        """Cifra, mette in catena, scrive il manifesto e solo dopo cancella il file in chiaro (se il PC si spegne in mezzo il pezzo si rifà)."""
        if self._chiave is None:
            self._collega()
        numero = self.stato["ultimo_numero"] + 1
        destinazione = self.cartella / f"{numero:06d}.enc"
        self.cartella.mkdir(parents=True, exist_ok=True)
        cifra_file(self._chiave, self.stato["sessione"], numero, origine, destinazione)
        sha = sha256_file(destinazione)
        catena = catena_successiva(self.stato["ultima_catena"], numero, sha)
        self.stato["pezzi"].append({"numero": numero, "byte": destinazione.stat().st_size, "sha256": sha, "catena": catena,
                                    "firma": firma_catena(self._chiave, self.stato["sessione"], numero, catena), "dichiarato": False, "caricato": False})
        self.stato["ultimo_numero"], self.stato["ultima_catena"] = numero, catena
        self._scrivi()
        origine.unlink(missing_ok=True)

    def tick(self) -> int:
        """Cifra i pezzi chiusi e manda al servizio quanto manca. Ritorna quanti pezzi nuovi. Errori di rete: si riprova al giro dopo."""
        nuovi = self._cifra_corsa(self._reg.match_id) if self._reg.match_id else 0
        self.riprendi_caricamento()
        return nuovi

    def riprendi_caricamento(self) -> None:
        """Dichiara i pezzi non ancora dichiarati e carica quelli non ancora caricati, in ordine. Senza rete si ferma e riprova al giro dopo."""
        servizio = self._servizio_di()
        try:
            for p in self.stato["pezzi"]:
                if not p["dichiarato"]:
                    servizio.ac_sessione_pezzo({"sessione": self.stato["sessione"], "numero": p["numero"], "byte": p["byte"], "sha256": p["sha256"],
                                                "catena": p["catena"], "firma": p["firma"]})
                    p["dichiarato"] = True
                    self._scrivi()
            for p in self.stato["pezzi"]:
                if p["caricato"]:
                    continue
                percorso = self.cartella / f"{p['numero']:06d}.enc"
                if not percorso.is_file():
                    raise ErroreClip("file_mancante")
                if percorso.stat().st_size != p["byte"] or sha256_file(percorso) != p["sha256"]:
                    raise ErroreClip("pezzo_modificato", {"indice": p["numero"]})
                dove = servizio.ac_sessione_destinazione(self.stato["sessione"], p["numero"])
                servizio.carica_a_url_firmato(dove["url"], str(percorso), None, dove.get("intestazioni") or {})
                p["caricato"] = True
                self._scrivi()
                percorso.unlink(missing_ok=True)  # sul servizio c'è già: sul PC non serve più (e senza la chiave non si legge)
        except ErroreServizio as errore:
            if errore.codice != "rete_non_raggiungibile":
                raise

    # ------------------------------------------------ fine
    def chiudi(self) -> dict:
        """
        Fine del torneo: ferma ffmpeg, cifra l'ultimo pezzo, manda quanto manca e chiude la sessione sul servizio (parte la finestra di
        revisione). Se qualcosa non è ancora partito (rete assente) la sessione NON si segna chiusa: si riprova. Ritorna `{pezzi, da_caricare}`.
        """
        if self._reg.match_id:
            id_corsa = self._reg.match_id
            self._reg.ferma()
            self._cifra_corsa(id_corsa, tutti=True)
        self.riprendi_caricamento()
        if self.stato["sessione"] is not None and all(p["dichiarato"] for p in self.stato["pezzi"]):
            self._servizio_di().ac_sessione_chiudi(self.stato["sessione"])
            self.stato["chiusa"] = True
            self._scrivi()
        return {"pezzi": len(self.stato["pezzi"]), "da_caricare": self.da_caricare()}

    def scarta_corse(self) -> None:
        """Toglie i pezzi in chiaro rimasti di una corsa interrotta, quando non si possono più cifrare (torneo finito)."""
        import shutil

        for corsa in range(1, self.stato["corse"] + 1):
            shutil.rmtree(self._archivio.cartella(f"s{self.torneo_id}-{corsa}"), ignore_errors=True)

    def ripulisci(self) -> bool:
        """A sessione chiusa e tutto caricato la cartella si toglie. Ritorna se è stata tolta."""
        if self.chiusa() and self.da_caricare() == 0:
            import shutil

            shutil.rmtree(self.cartella, ignore_errors=True)
            return True
        return False


nativo.usa(globals(), "catena_successiva", "firma_catena", "cifra_file", "decifra_bytes", errore=ErroreClip)
