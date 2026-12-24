"""
desktop/iyokai_desktop/ac_avvio.py
==================================
Il client della pipe `iyokai-ac` del servizio iYokai AC (D188, D197): apre e chiude l'avvio con Windows del driver per un torneo,
registra la chiave del torneo (`SESSIONE`, firmata con il segreto della build) e attiva la AIK del TPM con l'EK (`ATTIVA`, D205),
gestisce il riavvio («Riavvia ora», tra 5 minuti,
forzato a T-5; rimandabile una sola volta, lo conta il servizio), accende le sonde, dice quale è il processo del gioco, manda
l'inventario delle finestre (`OVERLAY`), dà l'elenco firmato del bot (`ELENCO`, una volta per sessione del servizio, D165), chiede il rapporto firmato e a fine torneo la pulizia totale (`PULIZIA`), che manda al bot.
Aprire e chiudere il torneo, riavviare, spegnere le sonde e pulire durante il torneo vogliono il messaggio firmato dal bot (D210):
sfida monouso del servizio (`TORNEO sfida`), firma del bot (`POST /api/ac/torneo`), messaggio in coda al comando.
Funziona solo su Windows: altrove dice «non disponibile» e non apre niente. Una richiesta per connessione, come vuole il servizio.
Funzioni coperte: SPEC D.19 (#179, D188, D197, D205)
Dipende da: servizio.py
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import sys
import time

from . import VERSIONE
from .servizio import MAX_ELENCO, MAX_RAPPORTO_INVIO, ErroreServizio

NOME_PIPE = r"\\.\pipe\iyokai-ac"
MAX_RICHIESTA = 70 * 1024      # il servizio non legge oltre
MAX_RISPOSTA = 1024 * 1024     # un rapporto più grande non è valido
ATTESA_RIAVVIO_S = 300         # il conto alla rovescia di «tra 5 minuti»
RIAVVIO_FORZATO_S = 60         # T-5 (D197): l'avviso di Windows dura un minuto, poi il riavvio chiude i programmi
RINVIO_MIN_S, RINVIO_MAX_S = 30, 300   # un rinvio a T-5 deve lasciare il PC pronto all'inizio: lo sceglie chi chiama
RINVII_MAX = 1                 # si rimanda una volta sola
MAX_PID = 0x3FFFFFFF
MAX_BUILD_PULIZIA = 64         # impronte delle build ricevute da cercare sui dischi
MAX_TORNEO = 2**63 - 1
# Codici d'errore del servizio (iyac_servizio.h): il resto è un errore generico di Windows.
_CODICI_SERVIZIO = {0x20000001: "torneo_chiuso", 0x20000002: "rinvio_gia_usato", 0x20000003: "riavvio_non_necessario",
                    0x20000004: "build_senza_segreto", 0x20000006: "non_autorizzato", 0x20000007: "non_in_console",
                    0x20000008: "chiave_server_assente"}
_MESSAGGIO_TORNEO = re.compile(r"IYAC-TORNEO 1\n(?:apri|chiudi|riavvio|sonde_spegni|pulizia|fine|gioco_0)\n[1-9][0-9]{0,18}\n"
                               r"[0-9a-f]{64}\n[0-9a-f]{64}\n[1-9][0-9]{0,18}\n[0-9a-f]{64}\nFIRMA [0-9a-f]{128}")
_SHA = re.compile(r"[0-9a-f]{64}")
_HEX128 = re.compile(r"[0-9a-f]{128}")

_FIRMA = re.compile(rb"FIRMA ([0-9a-f]{128})")
_CHIAVE = re.compile(rb"CHIAVE ([0-9a-f]{128})")
_FORNITORE = re.compile(rb"FORNITORE (tpm|software)")
_NONCE = re.compile(r"[0-9a-f]{64}")
_BLOB = re.compile(r"(?:[0-9a-f]{2}){1,8192}")      # AIK (IdBinding) ed EK del TPM nella SESSIONE (D205)
_CREDENZIALE = re.compile(r"(?:[0-9a-f]{2}){4,1024}")
_SEGRETO = re.compile(r"[0-9a-f]{64}")


class ErroreAc(Exception):
    """`codice`: `servizio_non_raggiungibile`, `risposta_non_valida`, `richiesta_non_valida`, `torneo_chiuso`, `rinvio_gia_usato`, o la parola del servizio."""

    def __init__(self, codice: str) -> None:
        super().__init__(codice)
        self.codice = codice


class ErroreRapportoPulizia(ErroreAc):
    """La PULIZIA è riuscita (il servizio non c'è più) ma il rapporto firmato non è arrivato al bot: `esito` ha il rapporto da rimandare."""

    def __init__(self, esito: "RisultatoPulizia") -> None:
        super().__init__("rapporto_pulizia_non_inviato")
        self.esito = esito


class RisultatoPulizia:
    """
    `pulizia`: la sezione `pulizia` del servizio (`copie_trovate`, `file_rimossi`, `al_riavvio`, `riavvio_necessario`).
    `firmato`: il rapporto finale firmato con la chiave del torneo (cancellata subito dopo), None se la chiave non c'era più.
    """

    def __init__(self, pulizia: dict, firmato: "RapportoFirmato | None") -> None:
        self.pulizia, self.firmato = pulizia, firmato


class RapportoFirmato:
    """`grezzo`: le 4 righe tali e quali, come le ha scritte il servizio: il bot controlla la firma su quel testo, mai su un JSON rifatto."""

    def __init__(self, rapporto: dict, firma: str, chiave: str, fornitore: str, grezzo: str = "") -> None:
        self.rapporto, self.firma, self.chiave, self.fornitore, self.grezzo = rapporto, firma, chiave, fornitore, grezzo


def e_windows(piattaforma: str | None = None) -> bool:
    return (piattaforma or sys.platform).startswith("win")


ATTESA_RIAVVIO_FINALE_S = 30


def riavvia_windows(esegui=None, percorso: str | None = None) -> None:
    """`<System32>\\shutdown.exe /r /t 30 /c ...`: percorso assoluto, argomenti in lista, niente shell. Fuori da Windows non fa niente."""
    if not sys.platform.startswith("win"):
        return
    import subprocess

    from . import cartella_sicura

    try:
        exe = percorso or cartella_sicura.percorso_shutdown()
        esito = (esegui or subprocess.run)([exe, "/r", "/t", str(ATTESA_RIAVVIO_FINALE_S), "/c", "iYokai"], capture_output=True, timeout=20, check=False)
    except (OSError, subprocess.SubprocessError, ErroreAc):
        raise ErroreAc("riavvio_non_partito") from None
    if getattr(esito, "returncode", 0) != 0:
        raise ErroreAc("riavvio_non_partito")


def _apri_servizio(nome: str, modo: str):
    from . import ac_pipe_win

    return ac_pipe_win.apri(nome, modo)


class PipeWindows:
    """Apre la pipe, scrive la richiesta, legge la risposta, chiude. `apri(nome, modo)` si sostituisce nelle prove."""

    def __init__(self, apri=None) -> None:
        self._apri = apri or _apri_servizio   # SC4-5: CreateFileW con SQOS e PID del servizio, mai open()

    def richiedi(self, richiesta: bytes) -> bytes:
        if not isinstance(richiesta, bytes) or not 0 < len(richiesta) <= MAX_RICHIESTA:
            raise ErroreAc("richiesta_non_valida")
        try:
            f = self._apri(NOME_PIPE, "r+b")
        except OSError:  # il servizio non c'è, è occupato o non ci lascia entrare
            raise ErroreAc("servizio_non_raggiungibile") from None
        try:
            f.write(richiesta)
            return f.read(MAX_RISPOSTA + 1)
        except OSError:
            raise ErroreAc("servizio_non_raggiungibile") from None
        finally:
            f.close()


class ClientAc:
    """I comandi del servizio. Fuori da Windows ogni comando torna `None` e non apre niente."""

    def __init__(self, pipe=None, piattaforma: str | None = None, ora=time.time, riavvia_pc=None) -> None:
        self.disponibile = e_windows(piattaforma)
        self._riavvia_pc = riavvia_pc or riavvia_windows
        self._pipe = pipe if pipe is not None else PipeWindows()
        self._ora = ora
        self._copertura: dict | None = None
        self._conto_fino_a: float | None = None
        self._forzato = False
        self._contesto: tuple | None = None   # (servizio del bot, torneo) dell'ultima azione autorizzata
        self._elenco_inviato: str | None = None   # SHA-256 dell'ultimo elenco già dato al servizio (accettato o rifiutato): non si rimanda
        self.esito_elenco: str | None = None      # `ok`, la parola del servizio (`vecchio`, `firma_non_valida`...) o `elenco_non_*`

    # ---------------------------------------------------------------- trasporto
    def _chiedi(self, richiesta: bytes) -> bytes:
        try:
            risposta = self._pipe.richiedi(richiesta)
        except OSError:
            raise ErroreAc("servizio_non_raggiungibile") from None
        if not isinstance(risposta, bytes) or not risposta or len(risposta) > MAX_RISPOSTA:
            raise ErroreAc("risposta_non_valida")
        return risposta

    def _json(self, richiesta: bytes) -> dict:
        try:
            dati = json.loads(self._chiedi(richiesta).decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            raise ErroreAc("risposta_non_valida") from None
        if not isinstance(dati, dict):
            raise ErroreAc("risposta_non_valida")
        if isinstance(dati.get("errore"), str):
            raise ErroreAc(dati["errore"][:40])
        copertura = dati.get("copertura")
        if isinstance(copertura, dict):
            self._copertura = copertura
        return dati

    def _esito(self, richiesta: bytes, chiave: str) -> dict:
        """AVVIO e RIAVVIO: `{<chiave>: ok|errore, codice, copertura}`."""
        dati = self._json(richiesta)
        if dati.get(chiave) != "ok":
            codice = dati.get("codice")
            raise ErroreAc(_CODICI_SERVIZIO.get(codice, "errore_servizio") if isinstance(codice, int) else "risposta_non_valida")
        return dati

    # ---------------------------------------------------------------- autorizzazione del bot (D210)
    def autorizzazione(self, servizio, torneo: int, azione: str) -> bytes:
        """
        Il messaggio firmato dal bot per `azione`, da mettere in coda al comando («\\n» + messaggio). La sfida è del servizio e vale
        una volta sola: il messaggio non si riusa. Errori: `non_autorizzato` (o il codice del bot), `risposta_non_valida`.
        """
        if isinstance(torneo, bool) or not isinstance(torneo, int) or not 0 < torneo <= MAX_TORNEO or servizio is None:
            raise ErroreAc("richiesta_non_valida")
        dati = self._json(b"TORNEO sfida")
        sfida, build, sessione = dati.get("sfida"), dati.get("build"), dati.get("sessione")
        if not all(isinstance(x, str) and _SHA.fullmatch(x) for x in (sfida, build, sessione)):
            raise ErroreAc("risposta_non_valida")
        try:
            esito = servizio._chiama("POST", "/api/ac/torneo", corpo={"torneo": torneo, "azione": azione, "sfida": sfida,
                                                                     "build": build, "sessione": sessione})
        except ErroreServizio as e:
            raise ErroreAc(str(getattr(e, "codice", "") or "non_autorizzato")[:40]) from None
        messaggio = esito.get("messaggio") if isinstance(esito, dict) else None
        if not isinstance(messaggio, str) or not _MESSAGGIO_TORNEO.fullmatch(messaggio):
            raise ErroreAc("risposta_non_valida")
        self._contesto = (servizio, torneo)
        return b"\n" + messaggio.encode("ascii")

    def collega(self, servizio, torneo: int) -> None:
        """Il bot e il torneo da usare per le autorizzazioni quando chi chiama non li passa (es. il rinvio del riavvio)."""
        if isinstance(torneo, bool) or not isinstance(torneo, int) or not 0 < torneo <= MAX_TORNEO or servizio is None:
            raise ErroreAc("richiesta_non_valida")
        self._contesto = (servizio, torneo)

    def _autorizzato(self, richiesta: bytes, azione: str, servizio, torneo, obbligatoria: bool) -> bytes:
        """La richiesta con l'autorizzazione in coda. Senza bot e torneo (né un contesto di prima): errore se serve, se no com'è."""
        if servizio is None or torneo is None:
            servizio, torneo = self._contesto or (None, None)
        if servizio is None or torneo is None:
            if obbligatoria:
                raise ErroreAc("non_autorizzato")
            return richiesta
        try:
            return richiesta + self.autorizzazione(servizio, torneo, azione)
        except ErroreAc:
            if obbligatoria:
                raise
            return richiesta   # fuori dal torneo il servizio non la chiede: decide lui

    # ---------------------------------------------------------------- comandi
    def stato(self) -> dict | None:
        return self._json(b"STATO") if self.disponibile else None

    def avvia(self, servizio=None, torneo: int | None = None) -> dict | None:
        """Per un torneo con l'AC: il driver parte con Windows (solo con l'apertura firmata dal bot). Se non era partito con Windows serve un riavvio."""
        if not self.disponibile:
            return None
        return self._esito(self._autorizzato(b"AVVIO apri", "apri", servizio, torneo, True), "avvio")

    def chiudi(self, servizio=None, torneo: int | None = None) -> dict | None:
        """Il torneo è finito: il driver torna a partire solo su richiesta (il bot firma solo a torneo chiuso)."""
        if not self.disponibile:
            return None
        return self._esito(self._autorizzato(b"AVVIO chiudi", "chiudi", servizio, torneo, True), "avvio")

    def sonde(self, accendi: bool, servizio=None, torneo: int | None = None) -> dict | None:
        if not self.disponibile:
            return None
        if accendi:
            return self._json(b"SONDE accendi")
        return self._json(self._autorizzato(b"SONDE spegni", "sonde_spegni", servizio, torneo, False))

    def gioco(self, pid: int) -> dict | None:
        """Il processo del gioco, per l'inventario degli overlay."""
        if isinstance(pid, bool) or not isinstance(pid, int) or not 0 < pid <= MAX_PID:
            raise ErroreAc("richiesta_non_valida")
        return self._json(f"GIOCO {pid}".encode("ascii")) if self.disponibile else None

    def riavvio_ora(self, servizio=None, torneo: int | None = None) -> dict | None:
        return self._riavvio(b"RIAVVIO ora", None, servizio, torneo) if self.disponibile else None

    def riavvio_tra_5_minuti(self, servizio=None, torneo: int | None = None) -> dict | None:
        return self._riavvio(b"RIAVVIO attesa", ATTESA_RIAVVIO_S, servizio, torneo) if self.disponibile else None

    def riavvio_forzato(self, servizio=None, torneo: int | None = None) -> dict | None:
        """
        T-5 (D197), dopo l'avviso chiaro del Desktop («il lavoro non salvato si perde»): riavvio tra 60 secondi che chiude i programmi.
        Il servizio lo rifiuta a torneo chiuso (`torneo_chiuso`) e se il driver è già partito con Windows (`riavvio_non_necessario`).
        """
        if not self.disponibile:
            return None
        dati = self._riavvio(b"RIAVVIO forzato", RIAVVIO_FORZATO_S, servizio, torneo)
        self._forzato = True
        return dati

    def rimanda_riavvio(self, secondi: int | None = None, servizio=None, torneo: int | None = None) -> dict | None:
        """
        Una volta sola: la seconda non si chiede nemmeno al servizio. Senza `secondi` il conto riparte da 5 minuti; con `secondi`
        (30-300) da lì: a T-5 chi chiama sceglie un rinvio che lasci il PC pronto all'inizio. Dopo un riavvio forzato resta forzato.
        """
        if not self.disponibile:
            return None
        if secondi is not None and (isinstance(secondi, bool) or not isinstance(secondi, int) or not RINVIO_MIN_S <= secondi <= RINVIO_MAX_S):
            raise ErroreAc("richiesta_non_valida")
        if int((self._copertura or {}).get("rinvii") or 0) >= RINVII_MAX:
            raise ErroreAc("rinvio_gia_usato")
        if secondi is None:
            return self._riavvio(b"RIAVVIO rimanda", ATTESA_RIAVVIO_S, servizio, torneo)
        return self._riavvio(f"RIAVVIO rimanda {secondi}".encode("ascii"), secondi, servizio, torneo)

    def _riavvio(self, richiesta: bytes, attesa_s: int | None, servizio=None, torneo: int | None = None) -> dict:
        """Ogni riavvio vuole l'autorizzazione del bot (D210); il servizio lo accetta solo da chi è davanti al PC."""
        dati = self._esito(self._autorizzato(richiesta, "riavvio", servizio, torneo, True), "riavvio")
        self._conto_fino_a = self._ora() + attesa_s if attesa_s else None
        return dati

    # ---------------------------------------------------------------- chiave del torneo (D197: niente chiave fissa)
    def sessione(self, torneo: int, sfida: str) -> dict | None:
        """
        La chiave che firma i rapporti nasce ora, per questo torneo (nel TPM se c'è, altrimenti in memoria, mai su disco). Il servizio
        firma la sfida del bot con il segreto della build. Torna `{chiave, fornitore, build, firma_build}` da mandare al bot.
        """
        if not self.disponibile:
            return None
        if isinstance(torneo, bool) or not isinstance(torneo, int) or not 0 < torneo <= MAX_TORNEO:
            raise ErroreAc("richiesta_non_valida")
        if not isinstance(sfida, str) or not _NONCE.fullmatch(sfida):
            raise ErroreAc("richiesta_non_valida")
        dati = self._json(f"SESSIONE {torneo} {sfida}".encode("ascii"))
        if dati.get("sessione") != "ok":
            codice = dati.get("codice")
            raise ErroreAc(_CODICI_SERVIZIO.get(codice, "errore_servizio") if isinstance(codice, int) else "risposta_non_valida")
        chiave, firma, build, fornitore = dati.get("chiave"), dati.get("firma_build"), dati.get("build"), dati.get("fornitore")
        if not (isinstance(chiave, str) and _HEX128.fullmatch(chiave) and isinstance(firma, str) and _HEX128.fullmatch(firma)
                and isinstance(build, str) and _SHA.fullmatch(build) and fornitore in ("tpm", "software")):
            raise ErroreAc("risposta_non_valida")
        firmata = {"chiave": chiave, "fornitore": fornitore, "build": build, "firma_build": firma}
        aik, ek = dati.get("aik"), dati.get("ek_pub")
        if isinstance(aik, str) and _BLOB.fullmatch(aik) and isinstance(ek, str) and _BLOB.fullmatch(ek):
            firmata.update(aik=aik, ek_pub=ek)      # la AIK del TPM da legare all'EK (D205); senza TPM non c'è
        return firmata

    def attiva(self, credenziale: str) -> str | None:
        """ActivateCredential nel TPM (`ATTIVA`): il segreto che solo quel TPM sa aprire per la AIK della sessione (D205)."""
        if not self.disponibile:
            return None
        if not isinstance(credenziale, str) or not _CREDENZIALE.fullmatch(credenziale):
            raise ErroreAc("richiesta_non_valida")
        dati = self._json(f"ATTIVA {credenziale}".encode("ascii"))
        segreto = dati.get("segreto")
        if dati.get("attiva") != "ok" or not isinstance(segreto, str) or not _SEGRETO.fullmatch(segreto):
            return None
        return segreto

    def registra_sessione(self, servizio, torneo: int) -> dict | None:
        """
        Sfida dal bot (`GET /api/ac/nonce`), firma del servizio, registrazione (`POST /api/ac/sessione`). Da fare a ogni avvio del
        PC. Se il bot manda la credenziale della AIK (D205), il servizio la apre nel TPM e il segreto torna al bot
        (`POST /api/ac/attiva`). Se l'attivazione non va, la sessione resta: la quote sarà solo «non legata» per lo staff.
        """
        if not self.disponibile:
            return None
        sfida = servizio.ac_nonce()
        firmata = self.sessione(torneo, sfida)
        esito = servizio._chiama("POST", "/api/ac/sessione", corpo={"torneo": torneo, "sfida": sfida, **firmata})
        credenziale = esito.get("attivazione") if isinstance(esito, dict) else None
        if isinstance(credenziale, str) and _CREDENZIALE.fullmatch(credenziale):
            segreto = self.attiva(credenziale)
            if segreto is not None:
                servizio._chiama("POST", "/api/ac/attiva", corpo={"torneo": torneo, "segreto": segreto})
        return esito

    def controlla_pc(self, servizio, torneo: int) -> dict | None:
        """
        Subito dopo la sessione (D232): il rapporto firmato va al bot (`POST /api/ac/pc`), che dice se questo PC può giocare.
        Errore del bot `ac_hardware_bannato` se non può.
        """
        if not self.disponibile:
            return None
        firmato = self.rapporto(servizio.ac_nonce())
        if firmato is None:
            return None
        return servizio._chiama("POST", "/api/ac/pc", corpo={"torneo": torneo, "risposta": firmato.grezzo})

    # ---------------------------------------------------------------- domande a sorpresa (D187)
    def domanda(self, torneo: int, sfida: str) -> str | None:
        """La firma del servizio sulla domanda a sorpresa del bot (solo la build della sessione sa farla). Torna la firma (128 hex)."""
        if not self.disponibile:
            return None
        if isinstance(torneo, bool) or not isinstance(torneo, int) or not 0 < torneo <= MAX_TORNEO:
            raise ErroreAc("richiesta_non_valida")
        if not isinstance(sfida, str) or not _NONCE.fullmatch(sfida):
            raise ErroreAc("richiesta_non_valida")
        dati = self._json(f"DOMANDA {torneo} {sfida}".encode("ascii"))
        if dati.get("domanda") != "ok":
            codice = dati.get("codice")
            raise ErroreAc(_CODICI_SERVIZIO.get(codice, "errore_servizio") if isinstance(codice, int) else "risposta_non_valida")
        firma = dati.get("firma")
        if not isinstance(firma, str) or not _HEX128.fullmatch(firma):
            raise ErroreAc("risposta_non_valida")
        return firma

    def rispondi_domanda(self, servizio, torneo: int) -> dict | None:
        """
        Da chiamare una volta al minuto durante il torneo: chiede al bot (`GET /api/ac/domanda`) e, se c'è una domanda, la fa firmare
        al servizio e risponde subito (`POST /api/ac/domanda`). Torna `{tra}` se non c'era, o l'esito `{esito, ms}`.
        """
        if not self.disponibile:
            return None
        if isinstance(torneo, bool) or not isinstance(torneo, int) or not 0 < torneo <= MAX_TORNEO:
            raise ErroreAc("richiesta_non_valida")
        chiesta = servizio._chiama("GET", "/api/ac/domanda", {"torneo": torneo})
        d = chiesta.get("domanda") if isinstance(chiesta, dict) else None
        if not isinstance(d, dict):
            return {"tra": chiesta.get("tra") if isinstance(chiesta, dict) else None}
        if isinstance(d.get("id"), bool) or not isinstance(d.get("id"), int):
            raise ErroreAc("risposta_non_valida")
        return servizio._chiama("POST", "/api/ac/domanda", corpo={"id": d["id"], "firma": self.domanda(torneo, d.get("sfida"))})

    # ---------------------------------------------------------------- pacchetto del torneo
    @staticmethod
    def pacchetto(servizio, torneo: int) -> dict:
        """
        Il pacchetto AC costruito per questo torneo e per questa persona (`GET /api/ac/pacchetto`): manifesto firmato (schema di
        `core/base/rilasci.py`), firma, nonce. Solo per chi è iscritto a un torneo con l'AC. Il controllo del manifesto lo fa chi installa.
        """
        if isinstance(torneo, bool) or not isinstance(torneo, int) or not 0 < torneo <= MAX_TORNEO:
            raise ErroreAc("richiesta_non_valida")
        return servizio._chiama("GET", "/api/ac/pacchetto", {"torneo": torneo}, massimo=256 * 1024)

    # ---------------------------------------------------------------- overlay (l'inventario lo fa il Desktop: la sessione 0 non vede)
    def overlay(self, dati: bytes) -> dict | None:
        """
        Il risultato dell'inventario delle finestre e delle catture di prova (struttura fissa di `ac_overlay.impacchetta`). Il servizio
        lo controlla con `IyacAiutanteConvalida` e lo tiene come segnale debole (D164): viene da un programma dell'utente.
        """
        if not self.disponibile:
            return None
        if not isinstance(dati, bytes) or not 0 < len(dati) <= MAX_RICHIESTA - 8:
            raise ErroreAc("richiesta_non_valida")
        risposta = self._json(b"OVERLAY " + dati)
        if risposta.get("overlay") != "ok":
            raise ErroreAc("overlay_rifiutato")
        return risposta

    def giro_overlay(self, pid_gioco: int = 0, cattura: bool = False) -> dict | None:
        """Un giro dell'inventario nella sessione dell'utente (`ac_overlay.inventario`, solo Windows) mandato al servizio."""
        if not self.disponibile:
            return None
        if isinstance(pid_gioco, bool) or not isinstance(pid_gioco, int) or not 0 <= pid_gioco <= 0x3FFFFFFF:
            raise ErroreAc("richiesta_non_valida")
        from . import ac_overlay
        return self.overlay(ac_overlay.inventario(pid_gioco, bool(cattura)))

    # ---------------------------------------------------------------- tempi e movimento di mouse e controller (AC6, D197)
    def input(self, dati: bytes) -> dict | None:
        """
        Tempi e statistiche del movimento misurati dal Desktop (struttura fissa di `ac_input.impacchetta`, mai i tasti). Il servizio
        li controlla con `IyacAinConvalida` e li tiene come segnale debole (D164): vengono da un programma dell'utente.
        """
        if not self.disponibile:
            return None
        if not isinstance(dati, bytes) or not 0 < len(dati) <= MAX_RICHIESTA - 6:
            raise ErroreAc("richiesta_non_valida")
        risposta = self._json(b"INPUT " + dati)
        if risposta.get("input") != "ok":
            raise ErroreAc("input_rifiutato")
        return risposta

    def giro_input(self, durata_ms: int = 10_000) -> dict | None:
        """Un giro di Raw Input su mouse e controller nella sessione dell'utente (`ac_input.raccogli`, solo Windows) mandato al servizio."""
        if not self.disponibile:
            return None
        if isinstance(durata_ms, bool) or not isinstance(durata_ms, int) or not 0 < durata_ms <= 60_000:
            raise ErroreAc("richiesta_non_valida")
        from . import ac_input
        return self.input(ac_input.raccogli(durata_ms))

    # ---------------------------------------------------------------- risposte DDC degli schermi (D235)
    def schermi(self, dati: bytes) -> dict | None:
        """Come rispondono i monitor sul canale DDC (struttura fissa di `ac_schermi.impacchetta`). Segnale debole (D164)."""
        if not self.disponibile:
            return None
        if not isinstance(dati, bytes) or not 0 < len(dati) <= MAX_RICHIESTA - 8:
            raise ErroreAc("richiesta_non_valida")
        risposta = self._json(b"SCHERMI " + dati)
        if risposta.get("schermi") != "ok":
            raise ErroreAc("schermi_rifiutati")
        return risposta

    # ---------------------------------------------------------------- pulizia totale a fine torneo (D197)
    def pulizia(self, nonce: str, sha_build, servizio=None, torneo: int | None = None) -> RisultatoPulizia | None:
        """
        Toglie tutto: servizio e driver, file, chiave del torneo, registro, log; cerca sui dischi copie dei file (le impronte delle
        build ricevute più le proprie) e le cancella. Torna la sezione `pulizia` e il rapporto finale firmato (con `copie_trovate`).
        Dopo, il servizio non c'è più: serve il riavvio (lo chiede il Desktop con il popup di fine torneo).
        """
        if not self.disponibile:
            return None
        if not isinstance(nonce, str) or not _NONCE.fullmatch(nonce):
            raise ErroreAc("richiesta_non_valida")
        elenco = list(dict.fromkeys(sha_build or ()))
        if len(elenco) > MAX_BUILD_PULIZIA or any(not isinstance(s, str) or not _SHA.fullmatch(s) for s in elenco):
            raise ErroreAc("richiesta_non_valida")
        richiesta = ("PULIZIA " + nonce + "".join("\n" + s for s in elenco)).encode("ascii")
        grezzo = self._chiedi(self._autorizzato(richiesta, "pulizia", servizio, torneo, False))
        if not grezzo.endswith(b"\n"):  # senza chiave del torneo: una riga JSON, non firmata
            try:
                dati = json.loads(grezzo.decode("utf-8"))
            except (UnicodeDecodeError, ValueError):
                raise ErroreAc("risposta_non_valida") from None
            if not isinstance(dati, dict):
                raise ErroreAc("risposta_non_valida")
            if isinstance(dati.get("errore"), str):
                raise ErroreAc(dati["errore"][:40])
            if not isinstance(dati.get("pulizia"), dict):
                raise ErroreAc("risposta_non_valida")
            return RisultatoPulizia(dati["pulizia"], None)
        firmato = self._leggi_firmato(grezzo, nonce)
        sezione = firmato.rapporto.get("pulizia")
        if not isinstance(sezione, dict):
            raise ErroreAc("risposta_non_valida")
        return RisultatoPulizia(sezione, firmato)

    def invia_pulizia(self, servizio, torneo: int, sha_build) -> RisultatoPulizia | None:
        """Nonce dal bot, pulizia, rapporto finale al bot (`POST /api/ac/pulizia`) se firmato: le copie trovate vanno allo staff."""
        if not self.disponibile:
            return None
        if isinstance(torneo, bool) or not isinstance(torneo, int) or not 0 < torneo <= MAX_TORNEO:
            raise ErroreAc("richiesta_non_valida")
        esito = self.pulizia(servizio.ac_nonce(), sha_build, servizio, torneo)
        if esito is not None and esito.firmato is not None:
            try:
                servizio._chiama("POST", "/api/ac/pulizia", corpo={"torneo": torneo, "risposta": esito.firmato.grezzo})
            except ErroreServizio:  # il servizio AC non c'è più: il rapporto non si rifà, chi chiama lo salva e lo rimanda
                raise ErroreRapportoPulizia(esito) from None
        return esito

    def riavvio_finale(self) -> dict | None:
        """
        Dopo la PULIZIA il servizio è chiuso e la chiave del registro è tolta: il riavvio non passa più dalla pipe (D197). Lo chiede il Desktop
        (elevato) con `shutdown.exe` col percorso assoluto di System32, senza forzare i programmi: 30 secondi, poi Windows riavvia.
        """
        if not self.disponibile:
            return None
        self._riavvia_pc()
        return {"riavvio": "ok"}

    # ---------------------------------------------------------------- pulsante e avviso
    def stato_pulsante(self) -> str:
        """`non_disponibile` | `avvia` (da premere) | `riavvio_necessario` | `pronto` (il driver è partito con Windows)."""
        if not self.disponibile:
            return "non_disponibile"
        c = self._copertura or {}
        if c.get("riavvio_necessario"):
            return "riavvio_necessario"
        return "pronto" if c.get("torneo_aperto") and c.get("partito_con_windows") else "avvia"

    def avviso(self) -> dict | None:
        """
        L'avviso del riavvio, o None se non serve: `azioni` (`ora`, `tra_5_minuti`, e `rimanda` solo con un conto in corso e un rinvio
        ancora libero), `forzato` (solo se vero, T-5: niente «ora» né «tra 5 minuti», il riavvio chiude i programmi) e `scade_tra_s` (secondi al
        riavvio, None se il conto non è partito).
        """
        if not self.disponibile or not (self._copertura or {}).get("riavvio_necessario"):
            return None
        conto = self._conto_fino_a is not None
        azioni = [] if self._forzato else ["ora", "tra_5_minuti"]
        if conto and int(self._copertura.get("rinvii") or 0) < RINVII_MAX:
            azioni.append("rimanda")
        avviso = {"azioni": azioni, "scade_tra_s": max(0, int(round(self._conto_fino_a - self._ora()))) if conto else None}
        if self._forzato:
            avviso["forzato"] = True
        return avviso

    # ---------------------------------------------------------------- elenco firmato
    def elenco(self, testo: str) -> str | None:
        """`ELENCO\\n<testo>`: dà l'elenco firmato al servizio, che lo controlla. Torna il suo stato (`ok`, `vecchio`, `firma_non_valida`...)."""
        if not self.disponibile:
            return None
        if not isinstance(testo, str) or not testo or len(testo) > MAX_ELENCO or not testo.isascii():
            raise ErroreAc("richiesta_non_valida")
        stato = self._json(b"ELENCO\n" + testo.encode("ascii")).get("elenco")
        if not isinstance(stato, str) or not re.fullmatch(r"[a-z_]{1,32}", stato):
            raise ErroreAc("risposta_non_valida")
        return stato

    def assicura_elenco(self, servizio, impronta: str | None) -> None:
        """
        Prima di un rapporto: se il bot serve un elenco (`impronta`) diverso da quello già dato al servizio, lo scarica e lo manda.
        Non solleva mai: un rifiuto (`vecchio`, firma, forma) o un guasto non ferma il torneo, resta in `esito_elenco` e il rapporto dice lo
        stato dell'elenco (sezione `elenco`). Un elenco già dato non si rimanda; uno rifiutato nemmeno, finché non cambia.
        """
        if not self.disponibile or not impronta or impronta == self._elenco_inviato:
            return
        try:
            testo = servizio.ac_elenco()
            sha = hashlib.sha256(testo.encode("ascii")).hexdigest()
            if sha == self._elenco_inviato:
                return
            self.esito_elenco = self.elenco(testo)
            self._elenco_inviato = sha
        except ErroreServizio:
            self.esito_elenco = "elenco_non_scaricato"
        except ErroreAc:
            self.esito_elenco = "elenco_non_inviato"

    # ---------------------------------------------------------------- rapporto
    def rapporto(self, nonce: str | None = None) -> RapportoFirmato | None:
        """Il rapporto firmato, a quattro righe (rapporto, firma, chiave, fornitore). Il nonce (64 esadecimali) deve tornare uguale."""
        if not self.disponibile:
            return None
        nonce = nonce if nonce is not None else secrets.token_hex(32)
        if not isinstance(nonce, str) or not _NONCE.fullmatch(nonce):
            raise ErroreAc("richiesta_non_valida")
        grezzo = self._chiedi(b"RAPPORTO " + nonce.encode("ascii"))
        if not grezzo.endswith(b"\n"):
            try:  # una risposta di errore è una riga sola, senza a capo
                dati = json.loads(grezzo.decode("utf-8"))
            except (UnicodeDecodeError, ValueError):
                raise ErroreAc("risposta_non_valida") from None
            if isinstance(dati, dict) and isinstance(dati.get("errore"), str):
                raise ErroreAc(dati["errore"][:40])
            raise ErroreAc("risposta_non_valida")
        return self._leggi_firmato(grezzo, nonce)

    @staticmethod
    def _leggi_firmato(grezzo: bytes, nonce: str) -> RapportoFirmato:
        righe = grezzo[:-1].split(b"\n")
        if len(righe) != 4:
            raise ErroreAc("risposta_non_valida")
        m_firma, m_chiave, m_fornitore = _FIRMA.fullmatch(righe[1]), _CHIAVE.fullmatch(righe[2]), _FORNITORE.fullmatch(righe[3])
        try:
            rapporto = json.loads(righe[0].decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            raise ErroreAc("risposta_non_valida") from None
        if not (m_firma and m_chiave and m_fornitore) or not isinstance(rapporto, dict) or rapporto.get("nonce") != nonce \
                or rapporto.get("versione") != 1:
            raise ErroreAc("risposta_non_valida")
        try:
            testo = grezzo.decode("ascii")  # il servizio scrive solo ASCII
        except UnicodeDecodeError:
            raise ErroreAc("risposta_non_valida") from None
        return RapportoFirmato(rapporto, m_firma.group(1).decode(), m_chiave.group(1).decode(), m_fornitore.group(1).decode(), testo)

    def invia_rapporto(self, servizio, match: int) -> dict | None:
        """
        Prende un nonce dal bot, chiede il rapporto firmato al servizio con quel nonce e lo manda tale e quale. Il bot decide:
        qui non si valuta niente. Il nonce lo sceglie il server, mai il programma.
        """
        if not self.disponibile:
            return None
        nonce = servizio.ac_nonce()
        self.assicura_elenco(servizio, getattr(servizio, "elenco_impronta", None))   # prima del rapporto: così lo conta
        firmato = self.rapporto(nonce)
        if firmato is None:
            return None
        sezione = firmato.rapporto.get("elenco")
        if isinstance(sezione, dict) and sezione.get("stato") == "assente":
            self._elenco_inviato = None   # il servizio è stato ricambiato (ogni 4 ore): al prossimo rapporto l'elenco si manda di nuovo
        return servizio.ac_rapporto(match, firmato.grezzo, VERSIONE)


__all__ = ["ClientAc", "ErroreAc", "MAX_RAPPORTO_INVIO", "NOME_PIPE", "PipeWindows", "RapportoFirmato", "RisultatoPulizia", "e_windows"]
