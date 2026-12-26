"""
desktop/iyokai_desktop/libreria.py
==================================
La logica del programma, senza righe di comando e senza stampe: chi la usa (oggi la riga di comando, domani una
finestra) riceve dati e codici di errore e li mostra come vuole. Collegamento con codice breve (il codice del
dispositivo lo crea il programma e non lascia mai il PC: il servizio riceve solo la sua impronta), collegamento a
mano, dispositivi, riepilogo con ETag, rich presence, avvisi, traduzione, testi pronti, pannello rapido dello staff,
hub degli streamer (elenchi, ricerca, preferiti, pagina del pannello da aprire, griglia, anteprime), clip (buffer lungo su disco, salvataggio, momenti salienti con sessioni congelate e editor,
taglio, galleria, compressione sotto 100 MB e condivisione tramite il bot), indice dei comandi con il testo da copiare
o incollare e wiki con copia sul PC.
Funzioni coperte: SPEC D.1-D.11, D.13, D.14, D.15
Dipende da: impostazioni.py, servizio.py, ipc.py, presenza.py, notifiche.py, appunti.py, clip.py, clip_registratore.py, clip_sessioni.py, clip_editor.py
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import shutil
import socket
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
import urllib.parse
import webbrowser
from threading import Event, Lock

from .impronta_pc import impronta_pc
from . import cartella_sicura, tornei_elevazione
from . import aggiornamenti, appunti, clip, clip_editor, clip_windows, integrita, nativo, notifiche, presenza, rpc_avanzato
from .clip import ErroreClip
from .clip_editor import Selezione
from .clip_galleria import MAX_CLIP_IN_ELENCO, Galleria, titolo_valido
from .clip_registratore import Registratore, Strumenti, spazio_libero_normale, trova_ffmpeg
from .clip_sessioni import Sessioni
from .impostazioni import ErroreImpostazioni, Impostazioni, dividi_indirizzo, indirizzo_valido
from .ipc import ClienteIPC
from .tornei import Tornei
from .servizio import ErroreServizio, Servizio, scarica_anteprima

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
MAX_VALORE_OPZIONE = 500  # un valore scritto nel modulo del comando
MAX_TESTO_COMANDO = 2000  # un messaggio di Discord
MAX_COPIE_IN_MEMORIA = 10  # indici dei comandi tenuti in mano (uno per server, canale e lingua)
MAX_COPIA_WIKI = 4 * 1024 * 1024
TIPI_NUMERICI = ("integer", "number")
TIPI_OPZIONE = ("string", "integer", "number", "boolean", "user", "channel", "role", "mentionable", "attachment")
# I codici dei motivi con cui il bot dice «non puoi usarlo» (core/app/desktop_comandi.py): la finestra ha un testo per ognuno.
MOTIVI_CONOSCIUTI = (
    "livello", "permesso_discord", "integrazioni", "modulo_spento", "premium", "livello_funzione", "bloccato",
    "comando_spento", "utente_ignorato", "canale_vietato", "canale_non_permesso", "ruolo_richiesto",
)
ATTESA_ACCOPPIAMENTO = 15  # secondi per ogni richiesta d'attesa all'esito (il servizio ne accetta fino a 20)
_EPOCA = datetime(1970, 1, 1, tzinfo=timezone.utc)


def nuovo_codice_dispositivo() -> str:
    """Il codice del dispositivo, scelto qui: il servizio non lo vede mai, ne conserva solo l'impronta."""
    return PREFISSO_CODICE + secrets.token_urlsafe(32)


def impronta(codice: str) -> str:
    return hashlib.sha256(codice.encode("utf-8")).hexdigest()


def nome_valido(testo: str | None) -> str:
    """Il nome del dispositivo (1-40 caratteri: lettere, cifre, spazio, `.()-_`). Solleva `nome_non_valido`."""
    nome = " ".join((testo or "").split())
    if not 0 < len(nome) <= MAX_NOME or not _NOME.fullmatch(nome):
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
    parti, origine = dividi_indirizzo(url or ""), dividi_indirizzo(base or "")
    if parti.scheme != "https" or origine.scheme != "https" or parti.netloc.lower() != origine.netloc.lower() or parti.username or parti.fragment:
        raise errore
    percorso = urllib.parse.unquote(parti.path)
    if ".." in percorso or not (percorso.startswith("/hub/guarda/") or percorso == "/hub/griglia"):
        raise errore
    return url


def origine_del_pannello(base: str) -> str:
    """`https://host[:porta]/` in minuscolo, o `""` se l'indirizzo del servizio non è un sito https semplice: la vista allora non lascia navigare."""
    parti = dividi_indirizzo(base or "")
    if parti.scheme != "https" or not parti.hostname or parti.username or parti.password:
        return ""
    return f"https://{parti.netloc.lower()}/"


def navigazione_consentita(base: str, url: str) -> bool:
    """La pagina principale del lettore può andare solo su un indirizzo della stessa origine del pannello (stesso host e porta, https)."""
    origine = origine_del_pannello(base)
    if not origine or not isinstance(url, str) or len(url) > 4000:
        return False
    parti = dividi_indirizzo(url)
    return parti.scheme == "https" and not parti.username and not parti.password and f"https://{parti.netloc.lower()}/" == origine


def link_esterno_valido(link) -> str | None:
    """Un link che esce dal pannello e si apre nel browser di sistema: solo https, senza utente, corto, senza caratteri di controllo."""
    if not isinstance(link, str) or not link or len(link) > 2000 or any(ord(c) < 32 or ord(c) == 127 for c in link):
        return None
    parti = dividi_indirizzo(link)
    return link if parti.scheme == "https" and parti.hostname and not parti.username and not parti.password else None


def url_wiki(base: str, percorso: str) -> str | None:
    """La pagina della wiki di un comando nel pannello del servizio («gruppo comando» -> /wiki/gruppo/comando), o None se non è un percorso."""
    parti = percorso.strip().lower().split(" ")
    if not parti or not all(re.fullmatch(r"[\w\-]{1,60}", p) for p in parti):
        return None
    return f"{indirizzo_valido(base)}/wiki/{'/'.join(parti)}"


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
    parti = dividi_indirizzo(link) if isinstance(link, str) else None
    host = (parti.hostname or "").lower() if parti else ""
    if not parti or parti.scheme != "https" or parti.username or not any(host == s or host == "www." + s for s in _SITI_STREAMER):
        return None
    return link


def link_canale(piattaforma: str, canale: str) -> str:
    """Il canale sul sito della piattaforma (per «Apri su Twitch» / «Apri su Kick»)."""
    return f"https://www.twitch.tv/{canale}" if piattaforma == "twitch" else f"https://kick.com/{canale}"


def _minuti_in_onda(iniziata: str, ora: int) -> int | None:
    """`ora`: microsecondi dal 1970."""
    try:
        inizio = datetime.fromisoformat(iniziata.replace("Z", "+00:00"))
    except ValueError:
        return None
    if inizio.tzinfo is None:
        inizio = inizio.replace(tzinfo=timezone.utc)
    return max(0, (ora - (inizio - _EPOCA) // timedelta(microseconds=1)) // 60_000_000)


def minuti_in_onda(iniziata, ora: datetime | None = None) -> int | None:
    """Da quanti minuti è in onda una diretta (ISO 8601 con o senza «Z»). None se la data manca o non si legge."""
    return _minuti_in_onda(str(iniziata), ((ora or datetime.now(timezone.utc)) - _EPOCA) // timedelta(microseconds=1))


class ErroreComando(Exception):
    """Un valore del modulo del comando che non va: `codice` (chiave `cmd_err_<codice>`) e il nome dell'opzione."""

    def __init__(self, codice: str, opzione: str = "") -> None:
        super().__init__(codice)
        self.codice, self.opzione = codice, opzione


def _valore_pulito(testo) -> str:
    """Il valore su una riga sola: ogni a capo, tabulazione o carattere di controllo diventa uno spazio (mai un Invio nel testo)."""
    pulito = "".join(" " if (c.isspace() or not c.isprintable()) else c for c in str(testo or ""))
    return " ".join(pulito.split())[:MAX_VALORE_OPZIONE]


def _valore_valido(opzione: dict, valore: str) -> str:
    """Il valore controllato sul tipo dell'opzione (scelte, numeri nei limiti, vero/falso). Errore: `valore_non_valido`."""
    nome, tipo = str(opzione.get("nome", "?")), opzione.get("tipo")
    scelte = opzione.get("scelte") or []
    if scelte:
        for scelta in scelte:
            if valore in (str(scelta.get("nome")), str(scelta.get("valore"))):
                return str(scelta.get("nome"))
        raise ErroreComando("valore_non_valido", nome)
    if tipo in TIPI_NUMERICI:
        try:
            numero = int(valore) if tipo == "integer" else float(valore.replace(",", "."))
        except ValueError:
            raise ErroreComando("valore_non_valido", nome) from None
        if not (opzione.get("minimo", numero) <= numero <= opzione.get("massimo", numero)):
            raise ErroreComando("valore_non_valido", nome)
        return str(numero)
    if tipo == "boolean":
        if valore.lower() not in ("true", "false"):
            raise ErroreComando("valore_non_valido", nome)
        return valore.lower()
    return valore


def testo_del_comando(scheda: dict, valori: dict[str, str]) -> tuple[str, list[str]]:
    """
    Il testo del comando da copiare: «/nome opzione:valore …» con i nomi della scheda (già nella lingua scelta).
    Ritorna (testo, nomi delle opzioni obbligatorie ancora vuote: restano nel testo come «nome:»). Il testo è su una riga
    sola e non contiene mai un a capo. Errori: `valore_non_valido` (con l'opzione), `testo_troppo_lungo`.
    """
    pezzi, mancanti = ["/" + str(scheda["nome"])], []
    for opzione in scheda.get("opzioni", []):
        nome = str(opzione["nome"])
        valore = _valore_pulito(valori.get(nome, ""))
        if not valore:
            if opzione.get("obbligatoria"):
                mancanti.append(nome)
                pezzi.append(f"{nome}:")
            continue
        pezzi.append(f"{nome}:{_valore_valido(opzione, valore)}")
    testo = " ".join(pezzi)
    if len(testo) > MAX_TESTO_COMANDO:
        raise ErroreComando("testo_troppo_lungo")
    return testo, mancanti


def cerca_comandi(famiglie: list[dict], testo: str = "", solo_utilizzabili: bool = True, preferiti=(), solo_preferiti: bool = False) -> list[dict]:
    """
    Le famiglie con i soli comandi che combaciano con `testo` (nome, descrizione, alias, opzioni) e, se serve, quelli che
    la persona può usare o che ha tra i preferiti. Le famiglie rimaste vuote spariscono. Non cambia i dati in mano.
    """
    parole = [p for p in testo.lower().split() if p]
    fissi = set(preferiti)
    risultato = []
    for famiglia in famiglie:
        tenuti = []
        for c in famiglia.get("comandi", []):
            if solo_utilizzabili and not c.get("puoi", True):
                continue
            if solo_preferiti and c.get("percorso") not in fissi:
                continue
            campo = " ".join([str(c.get("nome", "")), str(c.get("percorso", "")), str(c.get("descrizione", "")), " ".join(c.get("alias", []))]
                             + [str(o.get("nome", "")) for o in c.get("opzioni", [])]).lower()
            if all(p in campo for p in parole):
                tenuti.append(c)
        if tenuti:
            risultato.append({**famiglia, "comandi": tenuti})
    return risultato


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
        self._gioco_a_schermo_intero = clip_windows.gioco_a_schermo_intero
        self._spazio_libero = spazio_libero_normale
        self._sessione_aperta: str | None = None  # i momenti salienti premuti di seguito finiscono nella stessa sessione
        self._cartelle_ffmpeg = [Path(sys.executable).parent, Path(__file__).resolve().parent.parent]
        self._ora = datetime.now
        self._integrita: integrita.Esito | None = None
        self._blocco_integrita = Lock()
        self._indici: dict[tuple, tuple[str | None, dict]] = {}  # indice dei comandi: (server, canale, lingua) -> (etag, dati)
        self.tornei = Tornei(self)  # modulo Tornei (D166): tutto spento finché la persona non lo accende

    # ------------------------------------------------ impostazioni e collegamento
    def configura(self, servizio: str | None = None, app_id: str | None = None, lingua: str | None = None) -> bool:
        """
        Salva le impostazioni. Con un indirizzo del servizio DIVERSO da quello di prima il codice personale si dimentica: valeva per
        l'indirizzo vecchio e non deve arrivare al nuovo (si ricollega). Ritorna `True` se il codice è stato tolto.
        """
        ricollegare = False
        if servizio:
            prima = self.imp.leggi("servizio")
            nuovo = indirizzo_valido(servizio)  # un indirizzo non valido esce qui, prima di toccare il codice
            ricollegare = bool(prima) and str(prima).lower() != nuovo.lower()
            if ricollegare:
                self.scollega()  # prima il codice, poi l'indirizzo: se si interrompe tra i due il codice non è mai accanto al nuovo host
            self.imp.imposta_servizio(nuovo)
        if app_id:
            self.imp.imposta_app_id(app_id)
        if lingua:
            self.imp.imposta_lingua(lingua)
        return ricollegare

    def _base(self) -> str:
        base = self.imp.leggi("servizio")
        if not base:
            raise ErroreServizio("nessun_servizio")
        return base

    # ------------------------------------------------ integrità e aggiornamenti (AG, D163)
    def verifica_installazione(self, forza: bool = False) -> integrita.Esito:
        """Controlla i file installati con la firma dell'owner (una volta; `forza` per rifarlo). Imposta la build da mandare al servizio."""
        with self._blocco_integrita:
            if self._integrita is None or forza:
                self._integrita = integrita.controlla(integrita.cartella_installazione())
                integrita.imposta_build(self._integrita.build if self._integrita.ok else None)
            return self._integrita

    def installazione_ok(self) -> bool:
        return self.verifica_installazione().ok

    def _ammesso(self) -> None:
        """Con un'installazione modificata le funzioni del servizio si fermano: `installazione_modificata`."""
        if not self.verifica_installazione().ok:
            raise ErroreServizio("installazione_modificata")

    def controlla_aggiornamento(self, reinstalla: bool = False) -> aggiornamenti.Esito:
        """Chiede il manifesto firmato al servizio e lo valuta. Errori: `firma_non_valida`, `manifesto_non_valido`, `manifesto_vecchio`, `nessuna_chiave` e quelli del servizio."""
        scelte = self.imp.aggiornamenti()
        risposta = self._servizio_di(self._base(), "").versione(scelte["canale"])
        manifesto = aggiornamenti.leggi_manifesto(risposta, scelte["canale"])
        esito = aggiornamenti.valuta(manifesto, lingua=self.imp.lingua(), ultima_firma=self.imp.ultima_firma_vista(scelte["canale"]), reinstalla=reinstalla)
        self.imp.segna_firma_vista(manifesto["firmato_il"], scelte["canale"])
        return esito

    def scarica_aggiornamento(self, esito: aggiornamenti.Esito, avanzamento=None, fermati: Event | None = None) -> Path:
        if tornei_elevazione.e_amministratore():
            raise ErroreServizio("aggiornamento_non_da_elevati")   # il download andrebbe in una cartella dell'utente, scritta da amministratore
        return aggiornamenti.prepara(self._servizio_di(self._base(), ""), esito, aggiornamenti.cartella_scarico(), avanzamento, fermati)

    def installa_aggiornamento(self, percorso: Path, lancia=None) -> None:
        """Lancia l'installatore già controllato; chi chiama chiude il programma subito dopo. Mai da elevati: sarebbe un installatore preso dal %TEMP% e lanciato da amministratore."""
        if tornei_elevazione.e_amministratore():
            raise ErroreServizio("aggiornamento_non_da_elevati")
        aggiornamenti.avvia_installatore(percorso, *([lancia] if lancia else []))

    def servizio(self) -> Servizio:
        """Il servizio con il codice di questo dispositivo. `nessun_servizio`, `nessun_codice` o `installazione_modificata`."""
        self._ammesso()
        base, codice = self._base(), self.imp.codice()
        if not codice:
            raise ErroreServizio("nessun_codice")
        return self._servizio_di(base, codice)

    def collega_a_mano(self, codice: str) -> None:
        """Il codice lungo creato dall'app (collegamento a mano): si prova prima di salvarlo."""
        self._ammesso()
        codice = codice.strip()
        self._servizio_di(self._base(), codice).io()
        self.imp.salva_codice(codice)

    def accoppia(self, nome: str | None, mostra, fermati: Event, *, ora=time.monotonic, avvisa=None) -> str:
        """
        Collegamento con codice breve. `mostra(codice_breve, secondi)` fa vedere il codice alla persona. Aspetta che lo
        scriva nell'app e salva il codice del dispositivo solo a collegamento fatto. Ritorna il nome del dispositivo.
        Errori: `accoppiamento_scaduto` (5 minuti), `annullato`. Se il servizio dice che la persona ha già il massimo di
        PC (D179, `avviso`), `avvisa(codice_avviso)` è chiamata una volta; il codice resta valido e si continua ad aspettare.
        """
        self._ammesso()
        nome = nome_valido(nome) if nome else nome_del_computer()
        servizio = self._servizio_di(self._base(), "")
        codice = nuovo_codice_dispositivo()
        richiesta = servizio.accoppia(impronta(codice), nome)
        mostra(richiesta["codice"], int(richiesta["scade_tra"]))
        fine = ora() + float(richiesta["scade_tra"])
        avvisato = False
        while not fermati.is_set():
            if ora() >= fine:
                raise ErroreServizio("accoppiamento_scaduto", 410)
            esito = servizio.ritira_accoppiamento(richiesta["id"], ATTESA_ACCOPPIAMENTO)
            if esito.get("stato") == "collegato":
                self.imp.salva_codice(codice)
                self._manda_impronta(codice)
                return str(esito.get("nome") or nome)
            if avvisa is not None and not avvisato and esito.get("avviso"):
                avvisato = True
                avvisa(str(esito["avviso"]))
        raise ErroreServizio("annullato")

    def _manda_impronta(self, codice: str) -> None:
        """D183: dopo il collegamento si manda l'impronta del PC. Se non parte il collegamento resta valido."""
        try:
            self._servizio_di(self._base(), codice).invia_impronta(impronta_pc())
        except (ErroreServizio, OSError):
            pass

    def scollega_questo_dispositivo(self, elenco: list[dict] | None = None) -> bool:
        """
        Toglie QUESTO dispositivo dal servizio e poi il codice dal PC (da un filo di lavoro: rete). Senza elenco in mano lo chiede al servizio.
        Se il servizio non risponde il codice resta (il dispositivo sarebbe ancora valido): si riprova. Se il codice è già revocato o
        manca, non c'è niente da revocare e si toglie solo quello locale.
        """
        try:
            lista = elenco if elenco is not None else self.dispositivi()
            proprio = next((d for d in lista if d.get("questo")), None)
            if proprio is not None:
                self.revoca_dispositivo(int(proprio["id"]))
        except ErroreServizio as errore:
            if errore.codice not in ("token_non_valido", "token_revocato", "nessun_codice", "nessun_servizio"):
                raise
        return self.scollega()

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

    def apri_link_esterno(self, link, apri=None) -> bool:
        """Un link su cui la persona ha cliccato nel lettore e che esce dal pannello: si apre nel browser di sistema (solo https). False se non vale."""
        valido = link_esterno_valido(link)
        return bool(valido) and bool((apri or webbrowser.open)(valido))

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
    def _clip_elevata(self) -> Path | None:
        """D200: da elevati buffer, sessioni e clip salvate stanno in `%ProgramData%\\iYokai\\AC\\clip\\<SID>` (l'utente le legge e cancella, non ci scrive)."""
        return cartella_sicura.cartella_clip(crea=True) if tornei_elevazione.e_amministratore() else None

    def _clip_del_torneo(self) -> Path | None:
        """Dal programma normale: la cartella `salvate` delle clip fatte in modalità torneo, se c'è e i suoi permessi tornano. Altrimenti None."""
        if tornei_elevazione.e_amministratore():
            return None
        try:
            cartella = cartella_sicura.cartella_clip(crea=False) / "salvate"
            return cartella if cartella.is_dir() else None
        except Exception:  # noqa: BLE001 - non c'è (nessun torneo con le clip) o non torna: niente da mostrare
            return None

    def clip_cartella(self) -> Path:
        elevata = self._clip_elevata()
        if elevata is not None:
            salvate = elevata / "salvate"
            salvate.mkdir(exist_ok=True)
            return salvate
        scelta = self.imp.clip()["cartella"]
        return Path(scelta) if scelta else Path.home() / "Videos" / "iYokai Clip"

    def clip_galleria(self) -> Galleria:
        return Galleria(self.clip_cartella())

    def _galleria_di(self, percorso: Path | str) -> tuple[Galleria, bool]:
        """La galleria a cui appartiene la clip e se è una clip del torneo (sola lettura, cancellabile e spostabile) vista dal programma normale."""
        torneo = self._clip_del_torneo()
        if torneo is not None:
            try:
                if Path(percorso).resolve().is_relative_to(torneo.resolve()):
                    return Galleria(torneo), True
            except OSError:
                pass
        return self.clip_galleria(), False

    def clip_strumenti(self) -> Strumenti:
        """ffmpeg accanto al programma (mai dal PATH). Errore: `ffmpeg_mancante`."""
        if self._clip_strumenti is None:
            percorso = None
            if tornei_elevazione.e_amministratore():  # modalità torneo: da elevati si lancia solo una copia controllata in una cartella sicura (D197)
                percorso = integrita.ffmpeg_per_elevati(integrita.cartella_installazione(), cartella_sicura.crea_cartella_di_lavoro("ffmpeg"))
            self._clip_strumenti = Strumenti(percorso or trova_ffmpeg(self._cartelle_ffmpeg))
        return self._clip_strumenti

    def clip_base_buffer(self) -> Path:
        """Il disco del buffer e delle sessioni: quello scelto nelle impostazioni, di base la cartella dei dati. Dentro ci sono due cartelle nostre. Da elevati la cartella sicura."""
        elevata = self._clip_elevata()
        if elevata is not None:
            return elevata
        scelta = self.imp.clip()["cartella_buffer"]
        return Path(scelta) if scelta else self.imp.cartella

    def clip_sessioni(self) -> Sessioni:
        return Sessioni(self.clip_base_buffer() / "clip_sessioni")

    def _registratore(self) -> Registratore:
        voluta = self.clip_base_buffer() / "clip_buffer"
        corrente = self._clip_registratore
        if corrente is None or (not corrente.attivo() and getattr(corrente, "cartella", voluta) != voluta):
            self._clip_registratore = Registratore(voluta, self.clip_strumenti().ffmpeg, spazio=lambda p: self._spazio_libero(p))
        return self._clip_registratore

    def clip_stima(self, durata: int | None = None) -> dict:
        """Peso del buffer, scrittura sul disco e GB all'ora con le impostazioni (e le tracce audio scelte): per dirlo prima di accendere."""
        i = self.imp.clip()
        tracce = sum(1 for d in (i["audio_pc"], i["microfono"]) if d)
        return clip.stima_buffer(durata or i["durata"], i["fps"], tracce)

    def clip_attiva(self) -> bool:
        return self._clip_registratore is not None and self._clip_registratore.attivo()

    def clip_avvia(self) -> None:
        """Accende il buffer con le impostazioni salvate. Errori: `solo_windows`, `ffmpeg_mancante`."""
        i = self.imp.clip()
        strumenti = self.clip_strumenti()
        codificatore = clip.scegli_codificatore(strumenti.codificatori(), i["codificatore"])
        finestra = self._finestra_in_primo_piano() if i["fonte"] == "finestra" else None
        self._sessione_aperta = None
        self._registratore().avvia(i["durata"], codificatore, i["fps"], i["fonte"], i["monitor"], i["audio_pc"] or None, i["microfono"] or None, finestra)

    def clip_ferma(self) -> None:
        self._chiudi_sessione_aperta()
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
        esito = self._clip_registratore.salva(secondi or self.imp.clip()["durata_rapida"], percorso)
        try:
            self.clip_strumenti().miniatura(percorso, galleria.miniatura(percorso), min(1.0, esito["durata"] / 2))
        except ErroreClip:
            pass  # la miniatura è un di più
        return galleria.scrivi(percorso, titolo=percorso.stem, gioco=gioco, durata=float(esito["durata"]), creata=ora.isoformat())

    def clip_elenco(self) -> list[dict]:
        """Le clip della persona e, dal programma normale, anche quelle fatte in modalità torneo (`da_torneo`)."""
        proprie = self.clip_galleria().elenco()
        torneo = self._clip_del_torneo()
        if torneo is None:
            return proprie
        del_torneo = [{**c, "da_torneo": True} for c in Galleria(torneo).elenco()]
        return sorted([*proprie, *del_torneo], key=lambda c: c["creata"], reverse=True)[:MAX_CLIP_IN_ELENCO]

    def clip_sposta_da_torneo(self, percorso: str) -> dict:
        """
        D200: una clip fatta in modalità torneo passa nella cartella delle clip della persona (la scelta è sua). Lo fa solo il programma NON elevato; la clip si
        legge da un handle senza seguire collegamenti e, copiata, si toglie dalla cartella del torneo. Errori: `non_da_elevati`, `file_fuori_dalla_cartella`.
        """
        if tornei_elevazione.e_amministratore():
            raise ErroreClip("non_da_elevati")
        galleria_torneo, del_torneo = self._galleria_di(percorso)
        if not del_torneo:
            raise ErroreClip("file_fuori_dalla_cartella")
        dati = galleria_torneo.leggi(percorso)
        propria = self.clip_galleria()
        destinazione = propria.percorso_nuovo(dati["gioco"], dati["titolo"], self._ora())
        miniatura = Path(dati["miniatura"]) if dati["miniatura"] else None
        try:
            for origine, uscita in ((Path(dati["percorso"]), destinazione), *(((miniatura, propria.miniatura(destinazione)),) if miniatura else ())):
                with cartella_sicura.apri_file_sicuro(origine) as da, open(uscita, "wb") as a:
                    shutil.copyfileobj(da, a, 1024 * 1024)
        except BaseException:
            for parziale in (destinazione, propria.miniatura(destinazione)):
                parziale.unlink(missing_ok=True)
            raise
        nuova = propria.scrivi(destinazione, titolo=dati["titolo"], gioco=dati["gioco"], durata=dati["durata"], creata=dati["creata"], link=dati["link"])
        galleria_torneo.elimina(percorso)
        return nuova

    def clip_titolo(self, percorso: str, titolo: str) -> dict:
        return self.clip_galleria().scrivi(percorso, titolo=titolo)

    def clip_elimina(self, percorso: str) -> None:
        self._galleria_di(percorso)[0].elimina(percorso)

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

    def clip_opzioni_esterne(self) -> list[dict]:
        """D181: le piattaforme dove si può caricare una clip oltre il limite di Discord (da un filo di lavoro: rete)."""
        return self.servizio().clip_opzioni_esterne()

    def clip_carica_esterna(self, percorso: str, piattaforma: str, chi: str, titolo: str | None = None, avanzamento=None) -> dict:
        """
        D181: carica la clip ORIGINALE (mai compressa, mai spostata: l'originale resta sul PC) sulla piattaforma e ritorna `{"link"}`; il link si
        ricorda nella galleria. Errori: `piattaforma_non_valida`, quelli del servizio.
        """
        if piattaforma not in clip.PIATTAFORME_ESTERNE or chi not in clip.CHI_ESTERNA:
            raise ErroreClip("piattaforma_non_valida")
        galleria = self.clip_galleria()
        dati = galleria.leggi(percorso)
        titolo = titolo_valido(titolo or dati["titolo"])
        link = self.servizio().clip_carica_esterna(dati["percorso"], titolo, piattaforma, chi, avanzamento)["link"]
        galleria.scrivi(percorso, link=link, titolo=titolo)
        return {"link": link}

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
        galleria, del_torneo = self._galleria_di(percorso)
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
        if not del_torneo:   # una clip del torneo è in sola lettura: il link si ricorda solo se la persona la sposta
            galleria.scrivi(percorso, link=link, titolo=titolo)
        esito = {"codice": codice, "link": link, "condivisa": False, "errore": ""}
        if server and canale:
            try:
                servizio.clip_condividi(codice, server, canale)
                esito["condivisa"] = True
            except ErroreServizio as errore:
                esito["errore"] = errore.codice
        return esito
    # ------------------------------------------------ momenti salienti e editor (CL3)
    def _chiudi_sessione_aperta(self) -> None:
        if self._sessione_aperta:
            self.clip_sessioni().chiudi(self._sessione_aperta)
        self._sessione_aperta = None

    def clip_saliente(self) -> dict:
        """
        Il tasto dei momenti salienti: congela il buffer in una sessione (hard link: il buffer riparte e niente si sovrascrive) e
        segna l'istante come segnalibro. Premuto di nuovo si allunga la stessa sessione. Ritorna `{"sessione", "editor"}`: `editor` dice
        se aprire l'editor ora (impostazione e gioco a schermo intero). Errori: `non_attivo`, `buffer_vuoto`.
        """
        if not self.clip_attiva():
            raise ErroreClip("non_attivo")
        registratore = self._clip_registratore
        nomi = registratore.segmenti_completi()
        if not nomi:
            raise ErroreClip("buffer_vuoto")
        i = self.imp.clip()
        sessioni = self.clip_sessioni()
        sessione = None
        if self._sessione_aperta:
            try:
                sessione = sessioni.estendi(self._sessione_aperta, registratore.cartella, nomi)
            except ErroreClip:
                sessione = None  # cancellata nel frattempo
            if sessione is None:
                self._chiudi_sessione_aperta()
        if sessione is None:
            gioco = clip.nome_cartella_gioco(self._processo_in_primo_piano())
            tracce = sum(1 for d in (i["audio_pc"], i["microfono"]) if d)
            sessione = sessioni.crea(registratore.cartella, nomi, gioco, i["fps"], tracce, self._ora())
            self._sessione_aperta = sessione["id"]
        editor = clip.apri_editor(i["salienti"], self._gioco_a_schermo_intero())
        if editor:
            self._chiudi_sessione_aperta()
            sessione = sessioni.leggi(sessione["id"])
        return {"sessione": sessione, "editor": editor}

    def clip_sessioni_elenco(self) -> list[dict]:
        return self.clip_sessioni().elenco()

    def clip_sessione(self, id_: str) -> dict:
        return self.clip_sessioni().leggi(id_)

    def clip_sessione_chiudi(self, id_: str) -> None:
        """L'editor si apre su una sessione: da ora i momenti nuovi ne aprono un'altra."""
        self.clip_sessioni().chiudi(id_)
        if self._sessione_aperta == id_:
            self._sessione_aperta = None

    def clip_sessione_elimina(self, id_: str) -> None:
        self.clip_sessioni().elimina(id_)
        if self._sessione_aperta == id_:
            self._sessione_aperta = None

    def clip_sessioni_pulisci(self) -> list[str]:
        """Toglie le sessioni più vecchie dei giorni scelti e, se serve, le più vecchie per stare nel tetto di spazio."""
        i = self.imp.clip()
        protette = {self._sessione_aperta} if self._sessione_aperta else set()
        return self.clip_sessioni().pulisci(self._ora(), i["giorni_sessioni"], i["tetto_sessioni_gb"] * clip.GIB, protette)

    def clip_sessione_miniatura(self, id_: str, secondo: float) -> str:
        """La miniatura del fotogramma a `secondo` della sessione (si tiene in una cartella della sessione); ritorna il percorso."""
        sessioni = self.clip_sessioni()
        segmenti = sessioni.percorsi(id_)
        if not segmenti:
            raise ErroreClip("sessione_non_trovata")
        indice, dentro = clip_editor.segmento_del_secondo(len(segmenti), secondo)
        cartella = sessioni.cartella / id_ / "miniature"
        cartella.mkdir(exist_ok=True)
        uscita = cartella / f"{indice:05d}_{int(dentro * 10):02d}.jpg"
        if not uscita.exists():
            self.clip_strumenti().miniatura(segmenti[indice], uscita, dentro)
        return str(uscita)

    def clip_sessione_salva(self, id_: str, selezioni: list[tuple[float, float]], modo: str, preciso: bool = False, titolo: str | None = None) -> list[dict]:
        """
        Salva dalla sessione: `separate` (una clip per selezione), `unisci` (una clip sola) o `tutto` (l'intero buffer congelato).
        Senza ricodifica al segmento di 2 secondi più vicino, oppure `preciso` (si ricodifica il video). Ogni clip entra nella
        galleria. Errori: `sessione_non_trovata`, `nessuna_selezione`, `troppe_selezioni`, `taglio_non_valido`, `spazio_insufficiente`, `codifica_fallita`.
        """
        assert modo in ("separate", "unisci", "tutto"), modo
        sessioni = self.clip_sessioni()
        sessione = sessioni.leggi(id_)
        segmenti = sessioni.percorsi(id_)
        if len(segmenti) != len(sessione["segmenti"]) or not segmenti:
            raise ErroreClip("sessione_non_trovata")
        durata = float(len(segmenti) * clip.SEGMENTO)
        if modo == "tutto":
            scelte = [Selezione(0.0, durata)]
        else:
            scelte = clip_editor.selezioni_valide([Selezione(float(a), float(b)) for a, b in selezioni], durata)
        galleria, strumenti, lavoro = self.clip_galleria(), self.clip_strumenti(), sessioni.cartella_lavoro(id_)
        parte = sum(s.fine - s.inizio for s in scelte) / durata
        necessario = int(sessione["byte"] * min(1.0, parte + 0.1) * 1.1)
        if self._spazio_libero(galleria.cartella) < necessario:
            raise ErroreClip("spazio_insufficiente", {"gb": round(necessario / clip.GIB, 1), "liberi_gb": round(self._spazio_libero(galleria.cartella) / clip.GIB, 1)})
        codificatore = clip.scegli_codificatore(strumenti.codificatori(), self.imp.clip()["codificatore"]) if preciso else "libx264"
        kbps, base = clip.kbps_buffer(sessione["fps"]), titolo_valido(titolo or sessione["gioco"])
        con_audio = sessione["tracce_audio"] > 0
        ora = self._ora()
        trovate = []
        if modo in ("unisci", "tutto"):
            lavori = [(base, scelte)]
        else:
            lavori = [(base if len(scelte) == 1 else f"{base} {n}", [s]) for n, s in enumerate(scelte, 1)]
        for nome, parti in lavori:
            percorso = galleria.percorso_nuovo(sessione["gioco"], nome, ora)
            if len(parti) == 1:
                strumenti.taglia_segmenti(segmenti, percorso, parti[0], preciso, lavoro, codificatore, kbps, sessione["fps"], con_audio)
            else:
                strumenti.unisci_selezioni(segmenti, percorso, parti, preciso, lavoro, codificatore, kbps, sessione["fps"], con_audio)
            trovate.append(self._clip_nella_galleria(percorso, nome, sessione["gioco"], ora))
        return trovate

    def _clip_nella_galleria(self, percorso: Path, titolo: str, gioco: str, ora: datetime) -> dict:
        galleria, strumenti = self.clip_galleria(), self.clip_strumenti()
        durata = float(strumenti.info(percorso)["durata"])
        try:
            strumenti.miniatura(percorso, galleria.miniatura(percorso), min(1.0, durata / 2))
        except ErroreClip:
            pass  # la miniatura è un di più
        return galleria.scrivi(percorso, titolo=titolo_valido(titolo), gioco=gioco, durata=durata, creata=ora.isoformat())

    # ------------------------------------------------ indice dei comandi e wiki (D160)
    def comandi(self, server: str, canale: str | None = None) -> dict:
        """
        L'indice dei comandi per la persona nel server (e nel canale), nella lingua del programma: per ognuno `puoi` o i
        `motivi`. Con l'ETag di prima il servizio può dire «non cambiato» e si riusa l'indice in mano.
        """
        chiave = (str(server), str(canale or ""), self.imp.lingua())
        etag, in_mano = self._indici.get(chiave, (None, None))
        dati, nuovo = self.servizio().comandi(server, canale, chiave[2], etag if in_mano else None)
        if dati is None:
            return in_mano or {}
        if len(self._indici) >= MAX_COPIE_IN_MEMORIA:
            self._indici.pop(next(iter(self._indici)))
        self._indici[chiave] = (nuovo, dati)
        self.imp.imposta_ultimo_server_comandi(str(server))
        return dati

    def _file_wiki(self, lingua: str):
        return self.imp.cartella / f"wiki-{lingua}.json"

    def wiki_locale(self) -> dict | None:
        """La copia della wiki sul PC per la lingua scelta (si legge senza rete), o None se non c'è o è rovinata."""
        copia = self._leggi_copia_wiki(self.imp.lingua())
        return copia[1] if copia else None

    def _leggi_copia_wiki(self, lingua: str) -> tuple[str | None, dict] | None:
        try:
            file = self._file_wiki(lingua)
            if file.stat().st_size > MAX_COPIA_WIKI:
                return None
            contenuto = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        dati = contenuto.get("dati") if isinstance(contenuto, dict) else None
        if not isinstance(dati, dict) or not isinstance(dati.get("famiglie"), list):
            return None
        etag = contenuto.get("etag")
        return (etag if isinstance(etag, str) else None), dati

    def _scrivi_copia_wiki(self, lingua: str, etag: str | None, dati: dict) -> None:
        if tornei_elevazione.e_amministratore():
            return  # da elevati niente scritture nella cartella dell'utente (D197)
        try:
            self.imp.cartella.mkdir(parents=True, exist_ok=True)
            file = self._file_wiki(lingua)
            provvisorio = file.with_suffix(".tmp")
            provvisorio.write_text(json.dumps({"etag": etag, "dati": dati}, ensure_ascii=False), encoding="utf-8")
            provvisorio.replace(file)
        except OSError:
            pass  # la copia è un di più: senza disco si legge dalla rete

    def wiki(self) -> tuple[dict, bool]:
        """
        (pagine della wiki, `da_copia`). Chiede al servizio con l'ETag della copia; se non è cambiata o la rete manca
        (o il servizio è occupato) si legge la copia sul PC. Senza copia e senza rete l'errore sale.
        """
        lingua = self.imp.lingua()
        copia = self._leggi_copia_wiki(lingua)
        try:
            dati, etag = self.servizio().wiki(lingua, copia[0] if copia else None)
        except ErroreServizio as errore:
            if copia and (errore.codice == "rete_non_raggiungibile" or errore.stato in (429, 500, 502, 503, 504)):
                return copia[1], True
            raise
        if dati is None:
            return (copia[1] if copia else {}), False
        self._scrivi_copia_wiki(lingua, etag, dati)
        return dati, False

    def pagina_wiki_nel_browser(self, percorso: str, apri=None) -> bool:
        """«Apri nella wiki»: la pagina del comando nel pannello (https del nostro servizio), nel browser."""
        indirizzo = url_wiki(self._base(), percorso)
        return bool(indirizzo) and bool((apri or webbrowser.open)(indirizzo))

    def copia_comando(self, testo: str, scrivi_appunti, percorso: str | None = None) -> None:
        """Mette il testo del comando negli appunti (la persona lo incolla da sé) e lo ricorda tra i recenti."""
        scrivi_appunti(testo)
        if percorso:
            self.imp.segna_comando_recente(percorso)

    def incolla_in_discord(self, testo: str, scrivi_appunti, incollatore, percorso: str | None = None) -> None:
        """
        Solo se non l'ha spento nelle impostazioni (`incolla_discord`, acceso di base: D182): mette il testo negli appunti,
        porta Discord in primo piano e preme Ctrl+V. MAI Invio: la persona rilegge e invia da sé. Errore `incolla_spento`.
        """
        if not self.imp.flag("incolla_discord"):
            raise ErroreComando("incolla_spento")
        self.copia_comando(testo, scrivi_appunti, percorso)
        incollatore.porta_e_incolla()

    # ------------------------------------------------ pannello rapido dello staff
    def staff_azioni(self, server: int) -> list[dict]:
        return self.servizio().staff_azioni(server)

    def staff_azione(self, server: int, azione: str, **dati) -> str:
        """Il codice dell'esito (`ok` o il motivo del rifiuto). Il servizio ricontrolla i permessi veri."""
        return self.servizio().staff_azione(server, azione, **dati)

    @staticmethod
    def funzioni_da_attivare() -> list[tuple[str, str, str]]:
        return list(rpc_avanzato.elenco())


nativo.usa(
    globals(), "nuovo_codice_dispositivo", "impronta", "origine_del_pannello", "navigazione_consentita", "link_esterno_valido", "link_piattaforma_valido",
    "_minuti_in_onda", "cerca_comandi",
)
nativo.usa(globals(), "nome_valido", "url_wiki", errore=ErroreImpostazioni)
nativo.usa(globals(), "pagina_del_pannello", "url_griglia", errore=ErroreServizio)
nativo.usa(globals(), "testo_del_comando", errore=lambda testo: ErroreComando(*testo.split(":", 1)))
