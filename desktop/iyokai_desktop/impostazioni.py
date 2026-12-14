"""
desktop/iyokai_desktop/impostazioni.py
======================================
Le impostazioni sul PC: indirizzo del servizio iYokai, ID dell'applicazione della rich presence, lingua, tema,
tasti rapidi, avvisi già letti, ultimo avviso visto. Il codice personale sta nel deposito delle credenziali del sistema (Windows, macOS) se la libreria
`keyring` c'è; se non c'è, o se il deposito non risponde, in un file a parte leggibile solo dalla persona: un codice
trovato nel file viene spostato nel deposito alla prima lettura. Nessun segreto nel programma.
Da elevati (modalità torneo, D197) NIENTE si scrive nella cartella dell'utente (giunzioni e collegamenti scambiati): si legge soltanto, e le tre voci del
flusso del torneo (`CHIAVI_DA_ELEVATI`) vanno in `%ProgramData%\\iYokai\\AC\\impostazioni\\elevato.json` (`cartella_sicura.cartella_dati`); ogni altra
modifica fatta da elevati si salva «da applicare» in `da_applicare.json` e la applica il programma normale al primo avvio (`applica_da_torneo`, D200); il codice
del dispositivo non si scrive né si toglie.
Funzioni coperte: SPEC D.1, D.15, D.20
"""

from __future__ import annotations

import functools
import json
import os
import re
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

from . import clip as _clip

NOME_CARTELLA = "iyokai-desktop"
SERVIZIO_CREDENZIALI = "iyokai-desktop"  # nome della voce nel deposito delle credenziali
UTENTE_CREDENZIALI = "codice"
_ID = re.compile(r"^\d{15,25}$")
LINGUE = ("it", "en-US", "de", "es-ES", "fr", "ja", "ko", "ru", "uk", "zh-CN")  # le 10 lingue del bot
TEMI = ("sistema", "chiaro", "scuro")
VISTA_VALIDA_S = 14 * 86400  # quanto vale la «ultima versione vista» di un canale (contro i manifesti rimandati)
MAX_REVOCHE_IN_CODA = 20
CHIAVI_DA_ELEVATI = ("build_ac", "tornei_ac_seguiti", "tornei_finiti_gestiti")  # lo stato del flusso del torneo: le uniche voci scrivibili da elevati
MAX_LETTI = 500  # quanti avvisi letti si ricordano (i più recenti)
# `clip` (clip rapida) e `salienti` (momenti salienti) si registrano solo mentre il buffer è acceso: F10 e F11 senza modificatori.
TASTI_PREDEFINITI = {"apri": "Ctrl+Alt+I", "traduci": "Ctrl+Alt+T", "clip": "F10", "salienti": "F11"}
CODIFICATORI_CLIP = ("auto", "h264_nvenc", "h264_amf", "h264_qsv", "libx264")
CLIP_PREDEFINITE = {
    "attiva": False, "durata": 60, "fps": 60, "fonte": "schermo", "monitor": 0, "codificatore": "auto", "audio_pc": "", "microfono": "", "cartella": "",
    "durata_rapida": 60, "cartella_buffer": "", "salienti": "auto", "giorni_sessioni": 3, "tetto_sessioni_gb": 30,
}
AGGIORNAMENTI_PREDEFINITI = {"canale": "stabile", "automatico": True}
_VERSIONE_VISTA = re.compile(r"^\d{1,4}\.\d{1,4}\.\d{1,4}$")
_TASTO = re.compile(r"^[A-Za-z0-9+_ ]{1,40}$")
MAX_COMANDI_PREFERITI = 50
MAX_COMANDI_RECENTI = 15
_PERCORSO_COMANDO = re.compile(r"^[\w\- ]{1,120}$")  # «gruppo sotto-gruppo comando»: parole e trattini
FLAG = ("non_disturbare", "avvio_con_windows", "incolla_discord")
FLAG_ACCESI_DI_BASE = ("incolla_discord",)  # D182: «Incolla in Discord» è acceso finché la persona non lo spegne


def lingua_base(lingua: str | None) -> str:
    """Il codice corto usato dai testi della riga di comando: «en-US» -> «en», «it» -> «it»."""
    return (lingua or "it").split("-")[0]


def _clip_valido(chiave: str, valore) -> bool:
    if type(valore) is not type(CLIP_PREDEFINITE[chiave]):
        return False
    if chiave == "durata":
        return valore in _clip.DURATE
    if chiave == "durata_rapida":
        return valore in _clip.DURATE_RAPIDE
    if chiave == "salienti":
        return valore in _clip.MODI_SALIENTI
    if chiave == "giorni_sessioni":
        return valore in _clip.GIORNI_SESSIONI
    if chiave == "tetto_sessioni_gb":
        return valore in _clip.TETTI_SESSIONI_GB
    if chiave == "fps":
        return valore in (30, 60)
    if chiave == "fonte":
        return valore in ("schermo", "finestra")
    if chiave == "codificatore":
        return valore in CODIFICATORI_CLIP
    if chiave == "monitor":
        return 0 <= valore <= 7
    return not isinstance(valore, str) or len(valore) <= 200 and not any(c in valore for c in '"\x00\n\r')


def pulisci_clip(salvate: dict) -> dict:
    """Le impostazioni delle clip: ogni valore storto, di tipo sbagliato o mancante torna predefinito."""
    return {c: (salvate[c] if c in salvate and _clip_valido(c, salvate[c]) else d) for c, d in CLIP_PREDEFINITE.items()}


TORNEI_TETTI_GB = (10, 20, 50, 100)
TORNEI_PREDEFINITE = {"tetto_gb": 20, "gsi_porta": 0, "gsi_token": ""}  # i moduli NON si salvano mai: partono sempre spenti (D166)


_BLOCCO = threading.RLock()  # un solo scrittore alla volta (leggi-cambia-scrivi); chi legge non lo prende: la scrittura è atomica


def _scrive(funzione):
    """Un setter che prima legge (`self.clip()`, `self.letti()`…) e poi scrive: tutto sotto il blocco."""
    @functools.wraps(funzione)
    def con_blocco(*a, **k):
        with _BLOCCO:
            return funzione(*a, **k)
    return con_blocco


class ErroreImpostazioni(Exception):
    def __init__(self, codice: str) -> None:
        super().__init__(codice)
        self.codice = codice


def cartella_config(ambiente: dict | None = None, piattaforma: str | None = None) -> Path:
    ambiente = os.environ if ambiente is None else ambiente
    piattaforma = piattaforma or sys.platform
    casa = Path(ambiente.get("HOME") or ambiente.get("USERPROFILE") or ".")
    if piattaforma.startswith("win"):
        return Path(ambiente.get("APPDATA") or casa / "AppData" / "Roaming") / NOME_CARTELLA
    if piattaforma == "darwin":
        return casa / "Library" / "Application Support" / NOME_CARTELLA
    return Path(ambiente.get("XDG_CONFIG_HOME") or casa / ".config") / NOME_CARTELLA


def indirizzo_valido(url: str) -> str:
    """Il servizio si raggiunge solo in https (http solo sul proprio PC, per le prove)."""
    parti = urlsplit((url or "").strip())
    locale = parti.hostname in ("localhost", "127.0.0.1")
    if not parti.netloc or parti.username or parti.password or parti.query or parti.fragment:
        raise ErroreImpostazioni("indirizzo_non_valido")
    if parti.scheme != "https" and not (parti.scheme == "http" and locale):
        raise ErroreImpostazioni("indirizzo_non_sicuro")
    return f"{parti.scheme}://{parti.netloc}{parti.path.rstrip('/')}"


def deposito_di_sistema(piattaforma: str | None = None):
    """
    Il modulo `keyring` se si può usare davvero (Windows, macOS, con una libreria che parla col sistema), altrimenti
    None. Su Linux non si usa: spesso manca un servizio di chiavi e il file resta il ripiego più prevedibile.
    """
    piattaforma = piattaforma or sys.platform
    if not (piattaforma.startswith("win") or piattaforma == "darwin"):
        return None
    try:
        import keyring
        from keyring.backends import fail

        return None if isinstance(keyring.get_keyring(), fail.Keyring) else keyring
    except Exception:  # noqa: BLE001 - libreria assente o rotta: si usa il file
        return None


def _e_elevato() -> bool:
    from . import tornei_elevazione

    return tornei_elevazione.e_amministratore()


def _file_elevato() -> Path:
    from . import cartella_sicura

    return cartella_sicura.cartella_dati("impostazioni") / "elevato.json"


def _file_da_applicare() -> Path:
    from . import cartella_sicura

    return cartella_sicura.cartella_dati("impostazioni") / "da_applicare.json"


class Impostazioni:
    def __init__(self, cartella: Path, deposito="sistema") -> None:
        """`deposito`: un oggetto con get_password/set_password/delete_password (come `keyring`), None per non usarlo."""
        self.cartella = Path(cartella)
        self._file = self.cartella / "impostazioni.json"
        self._file_token = self.cartella / "codice.txt"
        self._deposito = deposito_di_sistema() if deposito == "sistema" else deposito
        self._ora = time.time
        self._e_elevato = _e_elevato                  # prove: si sostituisce
        self._file_elevato = _file_elevato            # prove: si sostituisce (`Path` del file nella cartella sicura)
        self._file_da_applicare = _file_da_applicare  # prove: si sostituisce (le altre modifiche fatte da elevati, D200)
        self.su_rinviata = None                       # la GUI ci mette una funzione: si chiama quando una modifica da elevati viene rimandata a fine torneo

    def _elevato(self) -> bool:
        try:
            return bool(self._e_elevato())
        except Exception:  # noqa: BLE001 - nel dubbio si scrive come da elevati (niente), mai nella cartella dell'utente
            return True

    def _leggi_sicuro(self, file_di) -> dict:
        """Un file JSON della cartella sicura, letto da un handle senza collegamenti e con un tetto. Assente, rotto o cartella non sicura: `{}`."""
        try:
            from . import cartella_sicura

            dati = json.loads(cartella_sicura.leggi_file_sicuro(Path(file_di()), 256 * 1024).decode("utf-8"))
        except Exception:  # noqa: BLE001 - file assente o rotto, cartella sicura non disponibile (ErroreAc)
            return {}
        return dati if isinstance(dati, dict) else {}

    def _dati_elevati(self) -> dict:
        """Le voci del flusso scritte dal programma elevato (file nella cartella sicura)."""
        return {k: v for k, v in self._leggi_sicuro(self._file_elevato).items() if k in CHIAVI_DA_ELEVATI}

    def _dati_da_applicare(self) -> dict:
        """Le altre modifiche fatte da elevati (D200): aspettano il primo avvio senza permessi di amministratore."""
        return {k: v for k, v in self._leggi_sicuro(self._file_da_applicare).items() if isinstance(k, str) and k not in CHIAVI_DA_ELEVATI}

    def _dati(self) -> dict:
        try:
            dati = json.loads(self._file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            dati = {}
        if not isinstance(dati, dict):
            dati = {}
        return {**dati, **self._dati_da_applicare(), **self._dati_elevati()} if self._elevato() else dati

    def _dati_per_scrivere(self) -> dict:
        """Come `_dati`, ma per cambiare qualcosa: un file che non si riesce a leggere non diventa `{}` (si perderebbe tutto)."""
        if self._elevato():
            return self._dati_elevati()
        try:
            testo = self._file.read_text(encoding="utf-8")
        except FileNotFoundError:
            return {}
        except OSError:
            raise ErroreImpostazioni("impostazioni_illeggibili") from None
        try:
            dati = json.loads(testo)
            if isinstance(dati, dict):
                return dati
        except ValueError:
            pass
        self._file.replace(self._file.with_name(self._file.name + ".rotto"))  # rotto davvero: lo si tiene da parte, non si perde
        return {}

    def _cambia(self, parti: dict) -> None:
        """Legge, cambia e riscrive sotto il blocco (i setter lo prendono già: il blocco si può riprendere)."""
        with _BLOCCO:
            if self._elevato():   # D197/D200: da elevati niente nella cartella dell'utente; lo stato del flusso e le modifiche «da applicare» stanno nella cartella sicura
                flusso = {k: v for k, v in parti.items() if k in CHIAVI_DA_ELEVATI}
                altre = {k: v for k, v in parti.items() if k not in CHIAVI_DA_ELEVATI}
                if flusso:
                    self._salva_elevato({**self._dati_elevati(), **flusso})
                if altre:
                    self._salva_elevato({**self._dati_da_applicare(), **altre}, self._file_da_applicare)
                    if self.su_rinviata:
                        try:
                            self.su_rinviata()
                        except Exception:  # noqa: BLE001 - un avviso che non parte non ferma il salvataggio
                            pass
                return
            self._salva({**self._dati_per_scrivere(), **parti})

    def applica_da_torneo(self) -> bool:
        """
        D200: le modifiche fatte da elevati durante il torneo si applicano al primo avvio normale e il file si toglie (se non si riesce a toglierlo si riapplicano:
        sono le stesse). True se c'era qualcosa. Mai da elevati.
        """
        if self._elevato():
            return False
        with _BLOCCO:
            da_applicare = self._dati_da_applicare()
            if not da_applicare:
                return False
            self._cambia(da_applicare)
            try:
                Path(self._file_da_applicare()).unlink(missing_ok=True)
            except Exception:  # noqa: BLE001
                pass
            return True

    def _salva_elevato(self, dati: dict, file_di=None) -> None:
        """Il file dello stato del flusso nella cartella sicura: temporaneo accanto e sostituzione (nessuno, tranne SYSTEM e Administrators, può scriverci)."""
        try:
            file = Path((file_di or self._file_elevato)())
        except Exception:  # noqa: BLE001 - la cartella sicura non c'è o non torna: si preferisce non salvare che scrivere altrove
            return
        temporaneo = file.with_name(file.name + ".tmp")
        try:
            temporaneo.write_text(json.dumps(dati, indent=2), encoding="utf-8")
            os.replace(temporaneo, file)
        except OSError:
            temporaneo.unlink(missing_ok=True)

    def _salva(self, dati: dict) -> None:
        """Scrittura atomica: file temporaneo nella stessa cartella, poi `os.replace`. Uno spegnimento lascia il file di prima. Mai da elevati."""
        if self._elevato():
            return
        self.cartella.mkdir(parents=True, exist_ok=True)
        temporaneo = self._file.with_name(f"{self._file.name}.{os.getpid()}.{threading.get_ident()}.tmp")
        try:
            temporaneo.write_text(json.dumps(dati, indent=2), encoding="utf-8")
            for tentativo in range(4):
                try:
                    os.replace(temporaneo, self._file)
                    return
                except PermissionError:  # Windows: un lettore ha il file aperto per un attimo
                    if tentativo == 3:
                        raise
                    time.sleep(0.05)
        finally:
            temporaneo.unlink(missing_ok=True)

    def leggi(self, chiave: str, predefinito=None):
        return self._dati().get(chiave, predefinito)

    @_scrive
    def imposta_servizio(self, url: str) -> None:
        self._cambia({"servizio": indirizzo_valido(url)})

    @_scrive
    def imposta_app_id(self, app_id: str) -> None:
        if not _ID.match(app_id or ""):
            raise ErroreImpostazioni("app_id_non_valido")
        self._cambia({"app_id": app_id})

    @_scrive
    def imposta_lingua(self, lingua: str) -> None:
        if lingua not in LINGUE and lingua != "en":  # «en» è il vecchio codice della riga di comando
            raise ErroreImpostazioni("lingua_non_valida")
        self._cambia({"lingua": lingua})

    def lingua(self) -> str:
        """La lingua scelta tra le 10; un valore vecchio o storto vale «it»."""
        valore = self._dati().get("lingua", "it")
        valore = "en-US" if valore == "en" else valore
        return valore if valore in LINGUE else "it"

    def tema(self) -> str:
        valore = self._dati().get("tema", "sistema")
        return valore if valore in TEMI else "sistema"

    @_scrive
    def imposta_tema(self, tema: str) -> None:
        if tema not in TEMI:
            raise ErroreImpostazioni("tema_non_valido")
        self._cambia({"tema": tema})

    def flag(self, chiave: str) -> bool:
        """Un interruttore (`non_disturbare`, `avvio_con_windows`, `incolla_discord`): se manca o è storto vale il valore di base (spento; acceso per `FLAG_ACCESI_DI_BASE`)."""
        valore = self._dati().get(chiave)
        return valore if isinstance(valore, bool) else chiave in FLAG_ACCESI_DI_BASE

    @_scrive
    def imposta_flag(self, chiave: str, valore: bool) -> None:
        assert chiave in FLAG, chiave
        self._cambia({chiave: bool(valore)})

    # ------------------------------------------------ comandi: preferiti, recenti, ultimo server
    def _elenco_comandi(self, chiave: str, massimo: int) -> list[str]:
        valore = self._dati().get(chiave)
        pulito = [p for p in valore if isinstance(p, str) and _PERCORSO_COMANDO.match(p)] if isinstance(valore, list) else []
        return list(dict.fromkeys(pulito))[:massimo]

    def comandi_preferiti(self) -> list[str]:
        return self._elenco_comandi("comandi_preferiti", MAX_COMANDI_PREFERITI)

    @_scrive
    def imposta_comando_preferito(self, percorso: str, acceso: bool) -> None:
        """Aggiunge o toglie un comando dai preferiti (al massimo 50). Errori: `comando_non_valido`, `preferiti_pieni`."""
        if not _PERCORSO_COMANDO.match(percorso or ""):
            raise ErroreImpostazioni("comando_non_valido")
        elenco = [p for p in self.comandi_preferiti() if p != percorso]
        if acceso:
            if len(elenco) >= MAX_COMANDI_PREFERITI:
                raise ErroreImpostazioni("preferiti_pieni")
            elenco.append(percorso)
        self._cambia({"comandi_preferiti": elenco})

    def comandi_recenti(self) -> list[str]:
        """I comandi copiati o incollati da ultimo, il più recente per primo."""
        return self._elenco_comandi("comandi_recenti", MAX_COMANDI_RECENTI)

    @_scrive
    def segna_comando_recente(self, percorso: str) -> None:
        if not _PERCORSO_COMANDO.match(percorso or ""):
            raise ErroreImpostazioni("comando_non_valido")
        elenco = [percorso] + [p for p in self.comandi_recenti() if p != percorso]
        self._cambia({"comandi_recenti": elenco[:MAX_COMANDI_RECENTI]})

    def ultimo_server_comandi(self) -> str | None:
        valore = self._dati().get("comandi_server")
        return valore if isinstance(valore, str) and _ID.match(valore) else None

    @_scrive
    def imposta_ultimo_server_comandi(self, server: str) -> None:
        if not _ID.match(str(server)):
            raise ErroreImpostazioni("server_non_valido")
        self._cambia({"comandi_server": str(server)})

    def tasti(self) -> dict[str, str]:
        """I tasti rapidi (`apri`, `traduci`) come testo («Ctrl+Alt+T»); quelli mancanti o storti tornano predefiniti."""
        salvati = self._dati().get("tasti")
        salvati = salvati if isinstance(salvati, dict) else {}
        return {n: (salvati[n] if isinstance(salvati.get(n), str) and _TASTO.match(salvati[n]) else d) for n, d in TASTI_PREDEFINITI.items()}

    @_scrive
    def imposta_tasto(self, nome: str, tasto: str) -> None:
        """Il controllo vero (almeno un modificatore e un tasto) lo fa `gui.tasti`: qui solo forma e lunghezza."""
        if nome not in TASTI_PREDEFINITI or not _TASTO.match(tasto or ""):
            raise ErroreImpostazioni("tasto_non_valido")
        self._cambia({"tasti": {**self.tasti(), nome: tasto}})

    # ------------------------------------------------ clip
    def clip(self) -> dict:
        """Le impostazioni della registrazione delle clip; ogni valore storto o mancante torna predefinito."""
        salvate = self._dati().get("clip")
        return pulisci_clip(salvate if isinstance(salvate, dict) else {})

    @_scrive
    def imposta_clip(self, **campi) -> None:
        """Cambia alcune impostazioni delle clip. Errore: `impostazione_clip_non_valida` (nome, tipo o valore)."""
        nuove = {**self.clip(), **campi}
        if any(c not in CLIP_PREDEFINITE for c in campi) or pulisci_clip(nuove) != nuove:
            raise ErroreImpostazioni("impostazione_clip_non_valida")
        self._cambia({"clip": nuove})

    # ------------------------------------------------ tornei (D166)
    def tornei(self) -> dict:
        """Il tetto di spazio delle registrazioni e l'ingresso locale del punteggio. Mai lo stato dei moduli."""
        salvate = self._dati().get("tornei")
        salvate = salvate if isinstance(salvate, dict) else {}
        porta, token, tetto = salvate.get("gsi_porta"), salvate.get("gsi_token"), salvate.get("tetto_gb")
        return {
            "tetto_gb": tetto if tetto in TORNEI_TETTI_GB else TORNEI_PREDEFINITE["tetto_gb"],
            "gsi_porta": porta if type(porta) is int and 1024 <= porta <= 65535 else 0,
            "gsi_token": token if isinstance(token, str) and re.fullmatch(r"[A-Za-z0-9_-]{16,64}", token) else "",
        }

    @_scrive
    def imposta_tornei(self, **campi) -> None:
        """Errore: `impostazione_tornei_non_valida` (nome o valore)."""
        nuove = {**self.tornei(), **campi}
        if any(c not in TORNEI_PREDEFINITE for c in campi) or {**nuove} != {**self._pulisci_tornei(nuove)}:
            raise ErroreImpostazioni("impostazione_tornei_non_valida")
        self._cambia({"tornei": nuove})

    def _pulisci_tornei(self, nuove: dict) -> dict:
        return {
            "tetto_gb": nuove["tetto_gb"] if nuove["tetto_gb"] in TORNEI_TETTI_GB else None,
            "gsi_porta": nuove["gsi_porta"] if type(nuove["gsi_porta"]) is int and (nuove["gsi_porta"] == 0 or 1024 <= nuove["gsi_porta"] <= 65535) else None,
            "gsi_token": nuove["gsi_token"] if isinstance(nuove["gsi_token"], str) and (nuove["gsi_token"] == "" or re.fullmatch(r"[A-Za-z0-9_-]{16,64}", nuove["gsi_token"])) else None,
        }

    # ------------------------------------------------ aggiornamenti (AG, D163)
    def aggiornamenti(self) -> dict:
        """`canale` (`stabile` o `prova`) e `automatico` (scarica e installa da solo); la versione minima vale sempre."""
        salvate = self._dati().get("aggiornamenti")
        salvate = salvate if isinstance(salvate, dict) else {}
        canale = salvate.get("canale")
        automatico = salvate.get("automatico")
        return {
            "canale": canale if canale in ("stabile", "prova") else AGGIORNAMENTI_PREDEFINITI["canale"],
            "automatico": automatico if isinstance(automatico, bool) else AGGIORNAMENTI_PREDEFINITI["automatico"],
        }

    @_scrive
    def imposta_aggiornamenti(self, **campi) -> None:
        """Errore: `impostazione_aggiornamenti_non_valida` (nome, tipo o valore)."""
        nuove = {**self.aggiornamenti(), **campi}
        if any(c not in AGGIORNAMENTI_PREDEFINITI for c in campi) or nuove["canale"] not in ("stabile", "prova") or not isinstance(nuove["automatico"], bool):
            raise ErroreImpostazioni("impostazione_aggiornamenti_non_valida")
        self._cambia({"aggiornamenti": nuove})

    def ultima_versione_vista(self, canale: str | None = None) -> str | None:
        """
        La versione più nuova che un manifesto firmato di QUEL canale (di base quello scelto) ha offerto: un manifesto più vecchio rimandato
        dopo non vale. Si ricorda `VISTA_VALIDA_S`: un rilascio ritirato dall'owner non blocca per sempre. Il vecchio valore unico si ignora.
        """
        canale = canale or self.aggiornamenti()["canale"]
        viste = self._dati().get("ultima_versione_vista")
        voce = viste.get(canale) if isinstance(viste, dict) else None
        if not isinstance(voce, dict) or not isinstance(voce.get("versione"), str) or not _VERSIONE_VISTA.match(voce["versione"]):
            return None
        visto_il = voce.get("il")
        if not isinstance(visto_il, (int, float)) or isinstance(visto_il, bool) or not 0 <= self._ora() - visto_il <= VISTA_VALIDA_S:
            return None
        return voce["versione"]

    @_scrive
    def segna_versione_vista(self, versione: str, canale: str | None = None) -> None:
        if _VERSIONE_VISTA.match(versione or ""):
            canale = canale or self.aggiornamenti()["canale"]
            viste = self._dati().get("ultima_versione_vista")
            viste = dict(viste) if isinstance(viste, dict) else {}
            viste[canale] = {"versione": versione, "il": int(self._ora())}
            self._cambia({"ultima_versione_vista": viste})

    def revoche_in_coda(self) -> list[tuple[int, str]]:
        """Le revoche del consenso ai tornei non ancora arrivate al servizio (il programma si è chiuso prima): `(torneo, modulo)`. Mai lo stato dei moduli."""
        valore = self._dati().get("revoche_in_coda")
        fuori: list[tuple[int, str]] = []
        for voce in valore if isinstance(valore, list) else []:
            if isinstance(voce, (list, tuple)) and len(voce) == 2 and type(voce[0]) is int and voce[0] >= 0 and voce[1] in ("tornei", "registrazione"):
                if (voce[0], voce[1]) not in fuori:
                    fuori.append((voce[0], voce[1]))
        return fuori[:MAX_REVOCHE_IN_CODA]

    @_scrive
    def imposta_revoche_in_coda(self, voci) -> None:
        self._cambia({"revoche_in_coda": [[int(t), str(m)] for t, m in list(voci)[:MAX_REVOCHE_IN_CODA]]})

    def tornei_finiti_gestiti(self) -> list[int]:
        """I tornei con l'AC di cui questo PC ha già fatto pulizia e riavvio finale (D197): il popup di fine non si rifà."""
        valore = self._dati().get("tornei_finiti_gestiti")
        return [n for n in valore if type(n) is int and n >= 0][-MAX_REVOCHE_IN_CODA:] if isinstance(valore, list) else []

    @_scrive
    def segna_torneo_finito(self, torneo: int) -> None:
        gestiti = [n for n in self.tornei_finiti_gestiti() if n != int(torneo)] + [int(torneo)]
        self._cambia({"tornei_finiti_gestiti": gestiti[-MAX_REVOCHE_IN_CODA:]})

    def tornei_ac_seguiti(self) -> list[int]:
        """I tornei con l'AC in corso su questo PC (dal riavvio a 5 minuti alla fine): anche riavviato il PC il programma continua a guardarli."""
        valore = self._dati().get("tornei_ac_seguiti")
        return [n for n in valore if type(n) is int and n >= 0][-MAX_REVOCHE_IN_CODA:] if isinstance(valore, list) else []

    @_scrive
    def imposta_tornei_ac_seguiti(self, torneo_ids) -> None:
        self._cambia({"tornei_ac_seguiti": sorted({int(n) for n in torneo_ids})[-MAX_REVOCHE_IN_CODA:]})

    def build_ac(self, torneo: int) -> list[str]:
        """Le impronte dei pacchetti AC ricevuti per quel torneo: servono alla pulizia finale per cercarne le copie. Mai segreti."""
        valore = self._dati().get("build_ac")
        elenco = valore.get(str(int(torneo))) if isinstance(valore, dict) else None
        return [h for h in elenco if isinstance(h, str) and re.fullmatch(r"[0-9a-f]{64}", h)][:64] if isinstance(elenco, list) else []

    @_scrive
    def imposta_build_ac(self, torneo: int, impronte) -> None:
        valore = self._dati().get("build_ac")
        tutti = dict(valore) if isinstance(valore, dict) else {}
        unite = list(dict.fromkeys([*self.build_ac(torneo), *impronte]))[:64]
        if unite:
            tutti[str(int(torneo))] = unite
        else:
            tutti.pop(str(int(torneo)), None)
        self._cambia({"build_ac": dict(list(tutti.items())[-MAX_REVOCHE_IN_CODA:])})

    def letti(self) -> set[int]:
        """I numeri degli avvisi segnati come letti su questo PC."""
        valore = self._dati().get("letti")
        return {n for n in valore if isinstance(n, int)} if isinstance(valore, list) else set()

    @_scrive
    def segna_letti(self, numeri) -> None:
        """Aggiunge avvisi ai letti; se sono più di MAX_LETTI si tengono i più recenti (numero più alto)."""
        tutti = sorted(self.letti() | {int(n) for n in numeri})[-MAX_LETTI:]
        self._cambia({"letti": tutti})

    def ultimo_evento(self) -> int:
        valore = self._dati().get("ultimo_evento", 0)
        return valore if isinstance(valore, int) and valore >= 0 else 0

    @_scrive
    def imposta_ultimo_evento(self, numero: int) -> None:
        self._cambia({"ultimo_evento": int(numero)})

    # ------------------------------------------------ il codice personale
    def dove_e_il_codice(self) -> str | None:
        """`sistema` (deposito delle credenziali), `file`, o None se non c'è un codice."""
        if self._da_deposito():
            return "sistema"
        return "file" if self._da_file() else None

    def _da_deposito(self) -> str | None:
        if self._deposito is None:
            return None
        try:
            return (self._deposito.get_password(SERVIZIO_CREDENZIALI, UTENTE_CREDENZIALI) or "").strip() or None
        except Exception:  # noqa: BLE001 - il deposito non risponde: si guarda il file
            return None

    def _da_file(self) -> str | None:
        try:
            return self._file_token.read_text(encoding="utf-8").strip() or None
        except OSError:
            return None

    def _scrivi_file(self, codice: str) -> None:
        if self._elevato():
            return
        self.cartella.mkdir(parents=True, exist_ok=True)
        descrittore = os.open(self._file_token, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descrittore, "w", encoding="utf-8") as f:
            f.write(codice.strip())
        try:
            os.chmod(self._file_token, 0o600)
        except OSError:
            pass  # Windows: i permessi del file seguono la cartella dell'utente

    def _togli_file(self) -> bool:
        """Cancella il file del codice, dopo averne coperto il contenuto (non resta nel disco com'era). Da elevati non si tocca."""
        if self._elevato():
            return False
        try:
            lunghezza = self._file_token.stat().st_size
            self._file_token.write_bytes(b"0" * lunghezza)
            self._file_token.unlink()
            return True
        except OSError:
            return False

    def _metti_in_deposito(self, codice: str) -> bool:
        """True solo se il codice è stato scritto E riletto uguale: altrimenti il file non si tocca."""
        if self._deposito is None:
            return False
        try:
            self._deposito.set_password(SERVIZIO_CREDENZIALI, UTENTE_CREDENZIALI, codice)
            return self._deposito.get_password(SERVIZIO_CREDENZIALI, UTENTE_CREDENZIALI) == codice
        except Exception:  # noqa: BLE001
            return False

    def salva_codice(self, codice: str) -> None:
        if self._elevato():
            return
        codice = codice.strip()
        if self._metti_in_deposito(codice):
            self._togli_file()  # un codice vecchio in chiaro non deve restare accanto a quello nuovo
        else:
            self._scrivi_file(codice)

    def codice(self) -> str | None:
        """Il codice. Se sta ancora nel file e il deposito c'è, lo sposta nel deposito (migrazione) e toglie il file."""
        dal_deposito = self._da_deposito()
        if dal_deposito:
            if not self._elevato() and self._file_token.exists():
                self._togli_file()
            return dal_deposito
        dal_file = self._da_file()
        if dal_file and not self._elevato() and self._metti_in_deposito(dal_file):
            self._togli_file()
        return dal_file

    def dimentica_codice(self) -> bool:
        if self._elevato():
            return False
        fatto = False
        if self._deposito is not None:
            try:
                self._deposito.delete_password(SERVIZIO_CREDENZIALI, UTENTE_CREDENZIALI)
                fatto = True
            except Exception:  # noqa: BLE001 - non c'era, o il deposito non risponde
                pass
        return self._togli_file() or fatto
