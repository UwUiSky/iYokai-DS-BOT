"""
desktop/iyokai_desktop/libreria.py
==================================
La logica del programma, senza righe di comando e senza stampe: chi la usa (oggi la riga di comando, domani una
finestra) riceve dati e codici di errore e li mostra come vuole. Collegamento con codice breve (il codice del
dispositivo lo crea il programma e non lascia mai il PC: il servizio riceve solo la sua impronta), collegamento a
mano, dispositivi, riepilogo con ETag, rich presence, avvisi, traduzione, testi pronti, pannello rapido dello staff.
Funzioni coperte: SPEC D.1-D.11
Dipende da: impostazioni.py, servizio.py, ipc.py, presenza.py, notifiche.py, appunti.py
"""

from __future__ import annotations

import hashlib
import re
import secrets
import socket
import time
from threading import Event

from . import appunti, notifiche, presenza, rpc_avanzato
from .impostazioni import ErroreImpostazioni, Impostazioni
from .ipc import ClienteIPC
from .servizio import ErroreServizio, Servizio

PREFISSO_CODICE = "dsk_"
NOME_PREDEFINITO = "Programma"
MAX_NOME = 40
_NOME = re.compile(r"^[^\W_][\w .()\-]*$")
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


class Programma:
    """Tutto ciò che il programma sa fare. `servizio_di` e `cliente_di` si sostituiscono nelle prove."""

    def __init__(self, impostazioni: Impostazioni, servizio_di=Servizio, cliente_di=ClienteIPC) -> None:
        self.imp = impostazioni
        self._servizio_di = servizio_di
        self._cliente_di = cliente_di
        self.archivio = presenza.ArchivioProfili(impostazioni.cartella / "profili.json")
        self._etag: str | None = None
        self._riepilogo: dict | None = None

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

    # ------------------------------------------------ pannello rapido dello staff
    def staff_azioni(self, server: int) -> list[dict]:
        return self.servizio().staff_azioni(server)

    def staff_azione(self, server: int, azione: str, **dati) -> str:
        """Il codice dell'esito (`ok` o il motivo del rifiuto). Il servizio ricontrolla i permessi veri."""
        return self.servizio().staff_azione(server, azione, **dati)

    @staticmethod
    def funzioni_da_attivare() -> list[tuple[str, str, str]]:
        return list(rpc_avanzato.elenco())
