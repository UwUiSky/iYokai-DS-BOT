"""
desktop/iyokai_desktop/gui/contesto.py
======================================
Ciò che tutte le pagine condividono: la logica (`Programma`), i testi nella lingua scelta, chi esegue il lavoro lento,
gli appunti e i segnali di cambiamento (lingua, tema, avvisi non letti, collegamento). Una pagina non parla con le altre:
parla col contesto.
Funzioni coperte: SPEC D.1-D.11
Dipende da: libreria.py, testi.py, esecutore.py
"""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QGuiApplication

from ..impostazioni import lingua_base
from ..libreria import Programma
from ..notifiche import canale_dall_avviso
from ..testi import Testi
from .incolla import IncollaInDiscord

CODICI_DA_RICOLLEGARE = ("token_non_valido", "token_revocato")
CODICI_DA_REINSTALLARE = ("aggiornamento_richiesto", "build_sconosciuta", "installazione_modificata")  # AG, D163


class Appunti:
    """Gli appunti del sistema, tramite Qt (le prove ne mettono uno finto)."""

    def testo(self) -> str:
        return QGuiApplication.clipboard().text()

    def imposta(self, testo: str) -> None:
        QGuiApplication.clipboard().setText(testo)


class Contesto(QObject):
    lingua_cambiata = Signal()
    tema_cambiato = Signal()
    non_letti_cambiati = Signal(int)
    collegamento_cambiato = Signal(bool)
    messaggio = Signal(str)  # una riga per la barra di stato in basso
    non_disturbare_cambiato = Signal(bool)
    nuovo_avviso = Signal(object)  # un evento arrivato dal servizio mentre il programma è aperto
    controlla_aggiornamenti = Signal()  # «Controlla ora» nelle impostazioni
    problema_installazione = Signal(str)  # il servizio o i controlli dicono: aggiorna o reinstalla (il codice)
    guarda_streamer = Signal(str, str)  # (piattaforma, canale): apri il lettore (dalla notifica o dagli avvisi)

    def __init__(self, programma: Programma, esecutore, appunti=None, incollatore=None) -> None:
        super().__init__()
        self.programma = programma
        self.imp = programma.imp
        self.esecutore = esecutore
        self.appunti = appunti or Appunti()
        self.incollatore = incollatore or IncollaInDiscord()  # «Incolla in Discord»: solo Ctrl+V, mai Invio
        self.testi = Testi(self.imp.lingua())
        self.non_letti = 0
        esecutore.su_errore_non_gestito = self.mostra_errore

    # ------------------------------------------------ testi ed errori
    def t(self, chiave: str, **valori) -> str:
        return self.testi(chiave, **valori)

    @property
    def lingua_api(self) -> str:
        """Il codice corto che il servizio vuole per la traduzione («zh-CN» -> «zh»)."""
        return lingua_base(self.imp.lingua())

    def testo_errore(self, errore: Exception) -> str:
        """L'errore nella lingua scelta: parola fissa del servizio o della libreria, `err_<parola>`; altrimenti il generico."""
        codice = getattr(errore, "codice", None) or str(errore).split(":")[0] or "sconosciuto"
        chiave = f"err_{codice}"
        testo = self.t(chiave)
        return testo if testo != chiave else self.t("err_generico", codice=codice)

    def mostra_errore(self, errore: Exception) -> None:
        self.messaggio.emit(self.testo_errore(errore))
        if getattr(errore, "codice", None) in CODICI_DA_RICOLLEGARE:
            self.collegamento_cambiato.emit(False)
        if getattr(errore, "codice", None) in CODICI_DA_REINSTALLARE:
            self.problema_installazione.emit(errore.codice)

    # ------------------------------------------------ cambi
    def cambia_lingua(self, lingua: str) -> None:
        self.imp.imposta_lingua(lingua)
        self.testi.cambia(self.imp.lingua())
        self.lingua_cambiata.emit()

    def cambia_tema(self, tema: str) -> None:
        self.imp.imposta_tema(tema)
        self.tema_cambiato.emit()

    def imposta_non_disturbare(self, acceso: bool) -> None:
        """Con «Non disturbare» gli avvisi arrivano nell'elenco ma non fanno comparire notifiche."""
        self.imp.imposta_flag("non_disturbare", acceso)
        self.non_disturbare_cambiato.emit(bool(acceso))

    def imposta_non_letti(self, numero: int) -> None:
        self.non_letti = max(0, int(numero))
        self.non_letti_cambiati.emit(self.non_letti)

    def e_collegato(self) -> bool:
        return bool(self.imp.leggi("servizio")) and bool(self.imp.codice())

    def titolo_avviso(self, evento: dict) -> str:
        """Il titolo di un avviso nella lingua scelta («Ann ti ha menzionato in #generale»)."""
        tipo = str(evento.get("tipo") or "")
        chiave = f"avviso_{tipo}"
        canale = evento.get("canale") or (canale_dall_avviso(evento) or ("", "?"))[1]
        modello = self.t(chiave, autore=evento.get("autore") or "?", canale=canale)
        return (modello if modello != chiave else tipo or "iYokai")[:80]
