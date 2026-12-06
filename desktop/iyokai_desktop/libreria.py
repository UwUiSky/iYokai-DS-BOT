"""
desktop/iyokai_desktop/libreria.py
==================================
La logica del programma, senza righe di comando e senza stampe: chi la usa (oggi la riga di comando, domani una
finestra) riceve dati e codici di errore e li mostra come vuole. Collegamento con codice breve (il codice del
dispositivo lo crea il programma e non lascia mai il PC: il servizio riceve solo la sua impronta), collegamento a
mano, dispositivi, riepilogo con ETag, rich presence, avvisi, traduzione, testi pronti, pannello rapido dello staff,
hub degli streamer (elenchi, ricerca, preferiti, pagina del pannello da aprire, griglia, anteprime), clip (buffer, salvataggio,
taglio, galleria, compressione sotto 100 MB e condivisione tramite il bot).
Funzioni coperte: SPEC D.1-D.11, D.13, D.14
Dipende da: impostazioni.py, servizio.py, ipc.py, presenza.py, notifiche.py, appunti.py, clip.py, clip_registratore.py
"""

from __future__ import annotations

import hashlib
import re
import secrets
import shutil
import socket
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
import urllib.parse
import webbrowser
from threading import Event

from . import appunti, clip, clip_windows, notifiche, presenza, rpc_avanzato
from .clip import ErroreClip
from .clip_galleria import Galleria, titolo_valido
from .clip_registratore import Registratore, Strumenti, trova_ffmpeg
from .impostazioni import ErroreImpostazioni, Impostazioni
from .ipc import ClienteIPC
from .servizio import MAX_ANTEPRIMA, ErroreServizio, Servizio, scarica_anteprima

PREFISSO_CODICE = "dsk_"
NOME_PREDEFINITO = "Programma"
MAX_NOME = 40
_NOME = re.compile(r"^[^\W_][\w .()\-]*$")
MAX_ANTEPRIME_IN_CACHE = 100  # in memoria, mai su disco: i dati di Twitch non si tengono oltre 24 ore
MAX_GRIGLIA = 6
PIATTAFORME_STREAMER = ("twitch", "kick")
RICERCA_MIN, RICERCA_MAX = 3, 50
PAUSA_RICERCA = 2.0  # il servizio accetta una ricerca ogni 2 secondi
_SITI_STREAMER = ("twitch.tv", "kick.com")
ATTESA_ACCOPPIAMENTO = 15  # secondi per ogni richiesta d'attesa all'esito (il servizio ne accetta fino a 20)


def nuovo_codice_dispositivo() -> str:
    """Il codice del dispositivo, scelto qui: il servizio non lo vede mai, ne conserva solo l'impronta."""
    return PREFISSO_CODICE + secrets.token_urlsafe(32)


def impronta(codice: str) -> str:
    return hashlib.sha256(codice.encode("utf-8")).hexdigest()


def nome_valido(testo: str | None) -> str:
    """Il nome del dispositivo (1-40 caratteri: lettere, cifre, spazio, `.()-_`). Solleva `nome_non_valido`."""
    nome = " ".join((testo or "").split())
    if not 0 < len(nome) <= MAX_NOME or not _NOME.match(nome):
        raise ErroreImpostazioni("nome_non_valido")
    return nome


def nome_del_computer() -> str:
    """Il nome di questo PC come nome del dispositivo, ripulito dai caratteri che il servizio non accetta."""
    try:
        grezzo = socket.gethostname()
    except OSError:
        return NOME_PREDEFINITO
    pulito = "".join(c for c in grezzo if re.match(r"[\w .()\-]", c))[:MAX_NOME].strip()
    try:
        return nome_valido(pulito)
    except ErroreImpostazioni:
        return NOME_PREDEFINITO


def pagina_del_pannello(base: str, url: str) -> str:
    """
    La pagina del pannello da caricare nel lettore: solo https, lo stesso sito del servizio (nessuna porta o utente in
    più) e solo `/hub/guarda/...` o `/hub/griglia`. Mai file:// né localhost: Twitch accetta il lettore solo da una
    pagina https del nostro dominio. Errore: `indirizzo_pannello_non_valido`.
    """
    errore = ErroreServizio("indirizzo_pannello_non_valido")
    parti, origine = urllib.parse.urlsplit(url or ""), urllib.parse.urlsplit(base or "")
    if parti.scheme != "https" or origine.scheme != "https" or parti.netloc.lower() != origine.netloc.lower() or parti.username or parti.fragment:
        raise errore
    percorso = urllib.parse.unquote(parti.path)
    if ".." in percorso or not (percorso.startswith("/hub/guarda/") or percorso == "/hub/griglia"):
        raise errore
    return url


def url_griglia(base: str, canali: list[tuple[str, str]]) -> str:
    """L'indirizzo della griglia con i canali scelti (da 1 a 6, senza doppioni). Errori: `griglia_piena`, `dati_non_validi`."""
    scelti: list[tuple[str, str]] = []
    for piattaforma, canale in canali:
        if piattaforma not in PIATTAFORME_STREAMER or not canale:
            raise ErroreServizio("dati_non_validi")
        if (piattaforma, canale) not in scelti:
            scelti.append((piattaforma, canale))
    if not scelti:
        raise ErroreServizio("dati_non_validi")
    if len(scelti) > MAX_GRIGLIA:
        raise ErroreServizio("griglia_piena")
    return pagina_del_pannello(base, f"{base.rstrip('/')}/hub/griglia?" + urllib.parse.urlencode([("c", f"{p}:{c}") for p, c in scelti]))


def link_piattaforma_valido(link) -> str | None:
    """Il link «Apri su Twitch» / «Apri su Kick»: solo https dei due siti, altrimenti None."""
    parti = urllib.parse.urlsplit(link) if isinstance(link, str) else None
    host = (parti.hostname or "").lower() if parti else ""
    if not parti or parti.scheme != "https" or parti.username or not any(host == s or host == "www." + s for s in _SITI_STREAMER):
        return None
    return link


def link_canale(piattaforma: str, canale: str) -> str:
    """Il canale sul sito della piattaforma (per «Apri su Twitch» / «Apri su Kick»)."""
    return f"https://www.twitch.tv/{canale}" if piattaforma == "twitch" else f"https://kick.com/{canale}"


def minuti_in_onda(iniziata, ora: datetime | None = None) -> int | None:
    """Da quanti minuti è in onda una diretta (ISO 8601 con o senza «Z»). None se la data manca o non si legge."""
    try:
        inizio = datetime.fromisoformat(str(iniziata).replace("Z", "+00:00"))
    except ValueError:
        return None
    if inizio.tzinfo is None:
        inizio = inizio.replace(tzinfo=timezone.utc)
    return max(0, int(((ora or datetime.now(timezone.utc)) - inizio).total_seconds() // 60))


class LimiteRicerca:
    """Una ricerca ogni `PAUSA_RICERCA` secondi (come il servizio): `manca()` dice quanto aspettare, `segna()` conta una ricerca."""

    def __init__(self, ora=time.monotonic) -> None:
        self._ora = ora
        self._ultima: float | None = None

    def manca(self) -> float:
        return 0.0 if self._ultima is None else max(0.0, self._ultima + PAUSA_RICERCA - self._ora())

    def segna(self) -> None:
        self._ultima = self._ora()


class Programma:
    """Tutto ciò che il programma sa fare. `servizio_di` e `cliente_di` si sostituiscono nelle prove."""

    def __init__(self, impostazioni: Impostazioni, servizio_di=Servizio, cliente_di=ClienteIPC) -> None:
        self.imp = impostazioni
        self._servizio_di = servizio_di
        self._cliente_di = cliente_di
        self.archivio = presenza.ArchivioProfili(impostazioni.cartella / "profili.json")
        self._etag: str | None = None
        self._riepilogo: dict | None = None
        self._anteprime: dict[str, bytes] = {}
        self._scarica_anteprima = scarica_anteprima
        self._clip_strumenti: Strumenti | None = None
        self._clip_registratore: Registratore | None = None
        self._processo_in_primo_piano = clip_windows.processo_in_primo_piano
        self._finestra_in_primo_piano = clip_windows.finestra_in_primo_piano
        self._cartelle_ffmpeg = [Path(sys.executable).parent, Path(__file__).resolve().parent.parent]
        self._ora = datetime.now

    # ------------------------------------------------ impostazioni e collegamento
    def configura(self, servizio: str | None = None, app_id: str | None = None, lingua: str | None = None) -> None:
        if servizio:
            self.imp.imposta_servizio(servizio)
        if app_id:
            self.imp.imposta_app_id(app_id)
        if lingua:
            self.imp.imposta_lingua(lingua)

    def _base(self) -> str:
        base = self.imp.leggi("servizio")
        if not base:
            raise ErroreServizio("nessun_servizio")
        return base

    def servizio(self) -> Servizio:
        """Il servizio con il codice di questo dispositivo. `nessun_servizio` o `nessun_codice` se mancano."""
        base, codice = self._base(), self.imp.codice()
        if not codice:
            raise ErroreServizio("nessun_codice")
        return self._servizio_di(base, codice)

    def collega_a_mano(self, codice: str) -> None:
        """Il codice lungo creato dall'app (collegamento a mano): si prova prima di salvarlo."""
        codice = codice.strip()
        self._servizio_di(self._base(), codice).io()
        self.imp.salva_codice(codice)

    def accoppia(self, nome: str | None, mostra, fermati: Event, *, ora=time.monotonic) -> str:
        """
        Collegamento con codice breve. `mostra(codice_breve, secondi)` fa vedere il codice alla persona. Aspetta che lo
        scriva nell'app e salva il codice del dispositivo solo a collegamento fatto. Ritorna il nome del dispositivo.
        Errori: `accoppiamento_scaduto` (5 minuti), `annullato`.
        """
        nome = nome_valido(nome) if nome else nome_del_computer()
        servizio = self._servizio_di(self._base(), "")
        codice = nuovo_codice_dispositivo()
        richiesta = servizio.accoppia(impronta(codice), nome)
        mostra(richiesta["codice"], int(richiesta["scade_tra"]))
        fine = ora() + float(richiesta["scade_tra"])
        while not fermati.is_set():
            if ora() >= fine:
                raise ErroreServizio("accoppiamento_scaduto", 410)
            esito = servizio.ritira_accoppiamento(richiesta["id"], ATTESA_ACCOPPIAMENTO)
            if esito.get("stato") == "collegato":
                self.imp.salva_codice(codice)
                return str(esito.get("nome") or nome)
        raise ErroreServizio("annullato")

    def scollega(self) -> bool:
        """Toglie il codice da questo PC. Il dispositivo si toglie anche dall'elenco con `revoca_dispositivo`."""
        return self.imp.dimentica_codice()

    # ------------------------------------------------ dispositivi e riepilogo
    def dispositivi(self) -> list[dict]:
        return self.servizio().dispositivi()

    def revoca_dispositivo(self, numero: int) -> None:
        self.servizio().revoca_dispositivo(numero)

    def riepilogo(self) -> dict:
        """Il riepilogo. Se non è cambiato dall'ultima volta il servizio lo dice e si riusa quello già in mano."""
        dati, self._etag = self.servizio().riepilogo(self._etag)
        if dati is not None:
            self._riepilogo = dati
        elif self._riepilogo is None:  # ETag senza riepilogo in mano (non dovrebbe succedere): si richiede intero
            self._riepilogo, self._etag = self.servizio().riepilogo(None)
        return self._riepilogo or {}

    # ------------------------------------------------ rich presence
    def _cliente(self) -> ClienteIPC:
        app_id = self.imp.leggi("app_id")
        if not app_id:
            raise ErroreServizio("nessun_app_id")
        cliente = self._cliente_di(app_id)
        cliente.connetti()
        return cliente

    def presenza(self, campi: dict | None = None, profilo: str | None = None, ferma: bool = False) -> None:
        cliente = self._cliente()
        if ferma:
            cliente.imposta_attivita(None)
            return
        scelti = self.archivio.carica(profilo) if profilo else (campi or {})
        if scelti is None:
            raise presenza.ErrorePresenza("profilo_inesistente")
        cliente.imposta_attivita(presenza.costruisci(scelti))

    def rotazione(self, nomi: list[str], ogni: int, fermati: Event) -> None:
        elenco = [self.archivio.carica(n) for n in nomi]
        if any(e is None for e in elenco):
            raise presenza.ErrorePresenza("profilo_inesistente")
        presenza.ruota(self._cliente(), elenco, ogni, fermati)

    # ------------------------------------------------ avvisi, storico, traduzione, testi pronti
    def avvisi(self, fermati: Event) -> None:
        notifiche.avvisi_in_ascolto(self.servizio(), self.imp, fermati)

    def eventi(self, tipo: str | None = None) -> list[dict]:
        return self.servizio().eventi(tipo=tipo, limite=50)

    def apri_messaggio(self, evento: dict) -> bool:
        return notifiche.salta_al_messaggio(evento)

    def storico(self) -> dict:
        return self.servizio().storico()

    def traduci(self, testo: str, lingua: str) -> str:
        return self.servizio().traduci(testo, lingua)

    def traduci_appunti(self, lingua: str) -> str:
        return appunti.traduci_appunti(self.servizio(), lingua)

    def risposte(self) -> list[dict]:
        return self.servizio().risposte()

    def incolla(self, nome: str) -> None:
        appunti.copia_risposta(self.servizio(), nome)

    def server(self) -> list[dict]:
        return self.servizio().server()

    def radio(self) -> dict:
        return self.servizio().radio()

    # ------------------------------------------------ hub degli streamer
    def streamer_elenco(self, piattaforma: str, categoria: str = "", pagina: int = 1) -> dict:
        return self.servizio().streamer(piattaforma, categoria, pagina)

    def streamer_categorie(self, piattaforma: str) -> list[dict]:
        return self.servizio().streamer_categorie(piattaforma)

    def streamer_cerca(self, testo: str) -> list[dict]:
        """Cerca un canale (da 3 a 50 caratteri). Errore `ricerca_non_valida` senza chiamare il servizio."""
        pulito = " ".join((testo or "").split())
        if not RICERCA_MIN <= len(pulito) <= RICERCA_MAX:
            raise ErroreServizio("ricerca_non_valida")
        return self.servizio().streamer_cerca(pulito)

    def streamer_preferiti(self) -> list[dict]:
        return self.servizio().streamer_preferiti()

    def streamer_aggiungi_preferito(self, piattaforma: str, canale: str) -> str:
        return self.servizio().streamer_aggiungi_preferito(piattaforma, canale)

    def streamer_togli_preferito(self, piattaforma: str, canale: str) -> None:
        self.servizio().streamer_togli_preferito(piattaforma, canale)

    def streamer_guarda(self, piattaforma: str, canale: str) -> dict:
        """`pagina` (verificata: solo il nostro pannello in https) e `apri` (solo Twitch o Kick; altrimenti vuoto)."""
        dati = self.servizio().streamer_guarda(piattaforma, canale)
        return {"piattaforma": piattaforma, "canale": canale, "pagina": pagina_del_pannello(self._base(), dati.get("pagina")),
                "apri": link_piattaforma_valido(dati.get("apri")) or ""}

    def streamer_url_griglia(self, canali: list[tuple[str, str]]) -> str:
        return url_griglia(self._base(), canali)

    def verifica_pagina(self, url: str) -> str:
        """L'indirizzo se è una pagina del nostro pannello (vedi `pagina_del_pannello`), altrimenti solleva."""
        return pagina_del_pannello(self._base(), url)

    def apri_pagina_nel_browser(self, url: str, apri=None) -> bool:
        """Ripiego se il lettore integrato manca: la stessa pagina del pannello nel browser (stesse regole di `pagina_del_pannello`)."""
        return bool((apri or webbrowser.open)(pagina_del_pannello(self._base(), url)))

    def apri_link_piattaforma(self, link: str | None, apri=None) -> bool:
        """«Apri su Twitch» / «Apri su Kick»: apre solo il sito della piattaforma. False se il link non è valido."""
        valido = link_piattaforma_valido(link)
        return bool(valido) and bool((apri or webbrowser.open)(valido))

    def anteprima(self, url: str) -> bytes:
        """L'immagine d'anteprima, tenuta in memoria (al massimo 100) e mai su disco. Solo https dei siti delle piattaforme."""
        if url not in self._anteprime:
            if len(self._anteprime) >= MAX_ANTEPRIME_IN_CACHE:
                self._anteprime.pop(next(iter(self._anteprime)))
            self._anteprime[url] = self._scarica_anteprima(url)
        return self._anteprime[url]

    # ------------------------------------------------ clip
    def clip_cartella(self) -> Path:
        scelta = self.imp.clip()["cartella"]
        return Path(scelta) if scelta else Path.home() / "Videos" / "iYokai Clip"

    def clip_galleria(self) -> Galleria:
        return Galleria(self.clip_cartella())

    def clip_strumenti(self) -> Strumenti:
        """ffmpeg accanto al programma o nel PATH. Errore: `ffmpeg_mancante`."""
        if self._clip_strumenti is None:
            self._clip_strumenti = Strumenti(trova_ffmpeg(self._cartelle_ffmpeg))
        return self._clip_strumenti

    def _registratore(self) -> Registratore:
        if self._clip_registratore is None:
            self._clip_registratore = Registratore(self.imp.cartella / "clip_buffer", self.clip_strumenti().ffmpeg)
        return self._clip_registratore

    def clip_attiva(self) -> bool:
        return self._clip_registratore is not None and self._clip_registratore.attivo()

    def clip_avvia(self) -> None:
        """Accende il buffer con le impostazioni salvate. Errori: `solo_windows`, `ffmpeg_mancante`."""
        i = self.imp.clip()
        strumenti = self.clip_strumenti()
        codificatore = clip.scegli_codificatore(strumenti.codificatori(), i["codificatore"])
        finestra = self._finestra_in_primo_piano() if i["fonte"] == "finestra" else None
        self._registratore().avvia(i["durata"], codificatore, i["fps"], i["fonte"], i["monitor"], i["audio_pc"] or None, i["microfono"] or None, finestra)

    def clip_ferma(self) -> None:
        if self._clip_registratore is not None:
            self._clip_registratore.ferma()

    def clip_ruota(self) -> int:
        return self._clip_registratore.ruota() if self.clip_attiva() else 0

    def clip_salva(self, secondi: int | None = None) -> dict:
        """
        «Salva clip»: gli ultimi secondi (di base la durata scelta) in una cartella col nome del gioco in primo piano, con
        miniatura. Il gioco non si ferma. Ritorna i dati della clip. Errori: `non_attivo`, `buffer_vuoto`, `codifica_fallita`.
        """
        if not self.clip_attiva():
            raise ErroreClip("non_attivo")
        gioco = clip.nome_cartella_gioco(self._processo_in_primo_piano())
        galleria = self.clip_galleria()
        ora = self._ora()
        percorso = galleria.percorso_nuovo(gioco, None, ora)
        esito = self._clip_registratore.salva(secondi or self.imp.clip()["durata"], percorso)
        try:
            self.clip_strumenti().miniatura(percorso, galleria.miniatura(percorso), min(1.0, esito["durata"] / 2))
        except ErroreClip:
            pass  # la miniatura è un di più
        return galleria.scrivi(percorso, titolo=percorso.stem, gioco=gioco, durata=float(esito["durata"]), creata=ora.isoformat())

    def clip_elenco(self) -> list[dict]:
        return self.clip_galleria().elenco()

    def clip_titolo(self, percorso: str, titolo: str) -> dict:
        return self.clip_galleria().scrivi(percorso, titolo=titolo)

    def clip_elimina(self, percorso: str) -> None:
        self.clip_galleria().elimina(percorso)

    def clip_taglia(self, percorso: str, inizio: float, fine: float, titolo: str | None = None) -> dict:
        """Il taglio è una clip nuova (l'originale resta). Errori: `taglio_non_valido`, `codifica_fallita`."""
        galleria = self.clip_galleria()
        dati = galleria.leggi(percorso)
        nuovo = galleria.percorso_nuovo(dati["gioco"], "taglio", self._ora())
        self.clip_strumenti().taglia(Path(dati["percorso"]), nuovo, inizio, fine)
        durata = self.clip_strumenti().info(nuovo)["durata"]
        self.clip_miniatura_di(nuovo, 0.0)
        return galleria.scrivi(nuovo, titolo=titolo_valido(titolo or dati["titolo"]), gioco=dati["gioco"], durata=durata, creata=self._ora().isoformat())

    def clip_miniatura_di(self, percorso: Path | str, secondo: float) -> None:
        galleria = self.clip_galleria()
        p = Path(galleria.leggi(percorso)["percorso"])
        self.clip_strumenti().miniatura(p, galleria.miniatura(p), secondo)

    def clip_decisione(self, percorso: str) -> clip.Decisione:
        """Cosa serve per mandare questa clip a Discord (`invia`, `comprimi` o `oltre_limite`)."""
        dati = self.clip_galleria().leggi(percorso)
        info = self.clip_strumenti().info(dati["percorso"])
        return clip.decidi(dati["byte"], info["durata"], info["altezza"], info["fps"], info["tracce_audio"])

    def clip_destinazioni(self) -> list[dict]:
        return self.servizio().clip_destinazioni()

    def clip_dispositivi_audio(self) -> list[str]:
        return self.clip_strumenti().dispositivi_audio()

    def clip_codificatori(self) -> list[str]:
        return ["auto", *(c for c in clip.CODIFICATORI if c in self.clip_strumenti().codificatori())]

    def link_clip(self, codice: str) -> str:
        """L'indirizzo pubblico di una clip (pagina del pannello): lo compone il programma, non si fida di quello del servizio."""
        return f"{self._base()}/clip/{codice}"

    def _prepara_invio(self, percorso: str, dati: dict) -> tuple[Path, Path | None]:
        """(file da inviare, cartella temporanea da togliere). Comprime solo se serve; oltre il limite spiega e non carica."""
        strumenti = self.clip_strumenti()
        info = strumenti.info(dati["percorso"])
        decisione = clip.decidi(dati["byte"], info["durata"], info["altezza"], info["fps"], info["tracce_audio"])
        if decisione.azione == "invia":
            return Path(dati["percorso"]), None
        if decisione.azione == "oltre_limite":
            raise ErroreClip("oltre_limite", {"durata_massima": decisione.durata_massima, "alternative": list(decisione.alternative)})
        lavoro = self.clip_cartella() / "_per_discord"
        lavoro.mkdir(parents=True, exist_ok=True)
        uscita, scartati, tentativo = lavoro / "invio.mp4", set(), 0
        try:
            while True:
                codificatore = clip.scegli_codificatore(strumenti.codificatori(), self.imp.clip()["codificatore"], scartati)
                try:
                    dimensione = strumenti.comprimi(Path(dati["percorso"]), uscita, decisione, codificatore, info, lavoro)
                except ErroreClip as errore:
                    if errore.codice != "codifica_fallita" or codificatore == "libx264":
                        raise
                    scartati.add(codificatore)  # l'hardware non ce l'ha fatta: si ripiega su x264
                    continue
                decisione_nuova = clip.prossimo_tentativo(decisione, dimensione, tentativo)
                if dimensione <= clip.INVIO_BYTE:
                    return uscita, lavoro
                if decisione_nuova is None:
                    raise ErroreClip("oltre_limite", {"durata_massima": 0, "alternative": list(clip.ALTERNATIVE)})
                decisione, tentativo = decisione_nuova, tentativo + 1
        except BaseException:
            shutil.rmtree(lavoro, ignore_errors=True)
            raise

    def clip_condividi(self, percorso: str, titolo: str | None = None, server: int | None = None, canale: int | None = None, avanzamento=None) -> dict:
        """
        Manda la clip al bot (comprimendola sotto 100 MB se serve) e, se c'è una destinazione, la fa inoltrare nel canale scelto.
        Ritorna `{"codice", "link", "condivisa", "errore"}`. Oltre il limite non carica: `oltre_limite` con le alternative.
        Se il caricamento riesce ma l'inoltro no, il link resta valido e `errore` dice perché.
        """
        galleria = self.clip_galleria()
        dati = galleria.leggi(percorso)
        titolo = titolo_valido(titolo or dati["titolo"])
        servizio = self.servizio()
        da_inviare, lavoro = self._prepara_invio(percorso, dati)
        try:
            codice = servizio.clip_carica(str(da_inviare), titolo, dati["gioco"], dati["durata"], avanzamento)["codice"]
        finally:
            if lavoro is not None:
                shutil.rmtree(lavoro, ignore_errors=True)  # il file compresso non resta sul disco
        link = self.link_clip(codice)
        galleria.scrivi(percorso, link=link, titolo=titolo)
        esito = {"codice": codice, "link": link, "condivisa": False, "errore": ""}
        if server and canale:
            try:
                servizio.clip_condividi(codice, server, canale)
                esito["condivisa"] = True
            except ErroreServizio as errore:
                esito["errore"] = errore.codice
        return esito

    # ------------------------------------------------ pannello rapido dello staff
    def staff_azioni(self, server: int) -> list[dict]:
        return self.servizio().staff_azioni(server)

    def staff_azione(self, server: int, azione: str, **dati) -> str:
        """Il codice dell'esito (`ok` o il motivo del rifiuto). Il servizio ricontrolla i permessi veri."""
        return self.servizio().staff_azione(server, azione, **dati)

    @staticmethod
    def funzioni_da_attivare() -> list[tuple[str, str, str]]:
        return list(rpc_avanzato.elenco())
