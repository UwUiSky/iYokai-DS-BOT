"""
core/immagini/immagini_sandbox.py
=================================
Esegue l'analisi di un'immagine in quarantena in un processo NUOVO per ogni immagine (D62), con
tetti di memoria (512 MiB), tempo di CPU (4 s) e tempo vero (8 s, poi SIGKILL), niente file
scrivibili e al massimo 6 MiB di uscita. Modo A: servizio di sistema `iyokai-sandbox` su socket
Unix (utente senza permessi, niente rete). Niente ripiego (blocco B): il bot non avvia mai il worker da
solo. Se il servizio non risponde l'esito e' `non_disponibile` e il lavoro si rifiuta. Il servizio stesso rifiuta
di lavorare se il suo processo ha una rete (`non_isolata`). Ucciso, scaduto o illeggibile = sospetta: lo decide chi chiama.
Con `converti` (D74) lo stesso schema vale per PDF, audio, video e testo (`core/immagini/conversioni_worker.py`): tetti propri per tipo (`LIMITI_CONVERSIONE`), scrittura solo in una cartella temporanea privata.
Funzioni coperte: SPEC §6 (D62), §8.16 (D74)
"""

from __future__ import annotations

import asyncio
import logging
import os
import re
import resource
import shutil
import signal
import socket
import struct
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from core.json_sicuro import carica_json

logger = logging.getLogger("iyokai.immagini.sandbox")

MODO_SERVIZIO = "servizio"
SOCKET_SERVIZIO = "/run/iyokai-sbx/sock"
VARIABILE_SOCKET = "IYOKAI_SANDBOX_SOCKET"
MAX_USCITA = 6 * 1024 * 1024
ATTESA_CHIUSURA = 5.0  # secondi concessi al figlio ucciso per sparire davvero
NOME = re.compile(r"^[0-9a-f]{32}$")
WORKER = Path(__file__).resolve().with_name("immagini_worker.py")
WORKER_CONVERSIONI = Path(__file__).resolve().with_name("conversioni_worker.py")
MAX_USCITA_CONVERSIONE = 10 * 1024 * 1024


@dataclass(frozen=True)
class Limiti:
    memoria: int = 512 * 1024 * 1024
    cpu: int = 4
    reale: float = 8.0
    file_aperti: int = 32
    scrittura: int = 0  # byte che un file puo' avere: zero per le immagini, un tetto per le conversioni (file temporanei)
    uscita: int = MAX_USCITA


# Pixel per i filtri e le schede del bot: l'immagine decodificata e ridotta torna come pixel grezzi (2048 x 2048 x 4 byte).
MAX_USCITA_PIXEL = 18 * 1024 * 1024
LIMITE_PIXEL = Limiti(memoria=1024 * 1024 * 1024, cpu=6, reale=12.0, uscita=MAX_USCITA_PIXEL)
INSIEMI_PIXEL = ("std", "png")  # formati ammessi: quelli di sempre, oppure il solo PNG
LATO_PIXEL_MIN, LATO_PIXEL_MAX = 16, 2048

# Conversioni (D74): stessi criteri delle immagini, con piu' tempo e memoria per ffmpeg. Il tempo vero e' il tetto che conta.
LIMITI_CONVERSIONE = {
    "testo": Limiti(memoria=256 * 1024 * 1024, cpu=5, reale=5.0, scrittura=0, uscita=MAX_USCITA_CONVERSIONE),
    "pdf": Limiti(memoria=768 * 1024 * 1024, cpu=20, reale=25.0, scrittura=0, uscita=MAX_USCITA_CONVERSIONE),
    "audio": Limiti(memoria=1024 * 1024 * 1024, cpu=60, reale=45.0, file_aperti=64, scrittura=12 * 1024 * 1024, uscita=MAX_USCITA_CONVERSIONE),
    "video": Limiti(memoria=1536 * 1024 * 1024, cpu=240, reale=120.0, file_aperti=64, scrittura=12 * 1024 * 1024, uscita=MAX_USCITA_CONVERSIONE),
}


@dataclass
class RisultatoSandbox:
    """`esito`: ok, errore (il decoder ha rifiutato), ucciso_tempo, ucciso (memoria o crash), uscita_enorme,
    non_disponibile (servizio assente o worker senza librerie), non_isolata (il processo ha una rete: si rifiuta)."""

    esito: str
    info: dict = field(default_factory=dict)
    png: bytes = b""
    modo: str = MODO_SERVIZIO

    @property
    def riuscita(self) -> bool:
        return self.esito == "ok"


def _imposta_limiti(limiti: Limiti):
    def pre() -> None:
        signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
        resource.setrlimit(resource.RLIMIT_AS, (limiti.memoria, limiti.memoria))
        resource.setrlimit(resource.RLIMIT_CPU, (limiti.cpu, limiti.cpu + 1))
        resource.setrlimit(resource.RLIMIT_FSIZE, (limiti.scrittura, limiti.scrittura))
        resource.setrlimit(resource.RLIMIT_NOFILE, (limiti.file_aperti, limiti.file_aperti))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        os.setsid()

    return pre


def _interfacce_reali() -> list[str]:
    """
    I nomi delle interfacce di rete del namespace di rete del processo (`if_nameindex`: non dipende da /sys, che puo'
    mostrare le interfacce del sistema). Illeggibile = non si sa = lista con un nome ignoto.
    """
    try:
        return sorted(nome for _, nome in socket.if_nameindex())
    except (OSError, AttributeError):
        return ["?"]


_interfacce_di_rete = _interfacce_reali  # i test sostituiscono questo nome


def rete_isolata() -> bool:
    """
    Vero solo se il processo non ha rete: nessuna interfaccia oltre il loopback `lo` (con `PrivateNetwork=yes`
    del servizio e' sempre cosi'). Il bot, che ha la rete, non supera mai questo controllo: per questo non puo'
    avviare il worker da solo. Non si ripiega su `unshare`: o c'e' l'isolamento del sistema o non si lavora.
    """
    return all(n == "lo" for n in _interfacce_di_rete())


def comando_worker(nome: str, pixel: tuple[int, str] | None = None) -> list[str]:
    base = [sys.executable, "-I", "-B", str(WORKER), nome]
    return base + ["pixel", str(pixel[0]), pixel[1]] if pixel else base


def comando_conversione(tipo: str, nome: str) -> list[str]:
    return [sys.executable, "-I", "-B", str(WORKER_CONVERSIONI), tipo, nome]


def leggi_uscita(grezzo: bytes) -> tuple[dict, bytes]:
    """Scompone `lunghezza + JSON + lunghezza + PNG`. ValueError se non torna."""
    try:
        n = struct.unpack(">I", grezzo[:4])[0]
        info = carica_json(grezzo[4 : 4 + n])
        m = struct.unpack(">I", grezzo[4 + n : 8 + n])[0]
        png = grezzo[8 + n : 8 + n + m]
        if len(png) != m or not isinstance(info, dict):
            raise ValueError("uscita incompleta")
        return info, png
    except (struct.error, ValueError) as errore:
        raise ValueError("uscita illeggibile") from errore


async def esegui_locale(
    nome: str, limiti: Limiti | None = None, comando: list[str] | None = None, tipo: str | None = None,
    pixel: tuple[int, str] | None = None,
) -> RisultatoSandbox:
    """
    SOLO PER IL SERVIZIO `iyokai-sandbox` (un test lo controlla): avvia il figlio con i limiti e ne legge l'esito.
    Senza isolamento di rete (`rete_isolata()` falso) non parte nulla e l'esito e' `non_isolata`.
    `comando` serve solo ai test. Con `tipo` (pdf, audio, video, testo) parte il processo delle conversioni, con una
    cartella temporanea privata che il padre toglie sempre. Con `pixel` = (lato, insieme di formati) il worker
    rende i pixel grezzi dell'immagine ridotta a quel lato.
    """
    if pixel is not None:
        if tipo is not None or not (LATO_PIXEL_MIN <= pixel[0] <= LATO_PIXEL_MAX) or pixel[1] not in INSIEMI_PIXEL:
            raise ValueError("richiesta di pixel non valida")
    if not rete_isolata():
        logger.error("Sandbox: il processo ha una rete (interfacce %s): lavoro rifiutato", _interfacce_di_rete())
        return RisultatoSandbox("non_isolata")
    if tipo is not None and tipo not in LIMITI_CONVERSIONE:
        raise ValueError("tipo di conversione non valido")
    limiti = limiti or (LIMITI_CONVERSIONE[tipo] if tipo else LIMITE_PIXEL if pixel else Limiti())
    if not NOME.fullmatch(nome):
        raise ValueError("nome di quarantena non valido")
    argv = comando or (comando_conversione(tipo, nome) if tipo else comando_worker(nome, pixel))
    ambiente = {"PATH": os.environ.get("PATH", ""), "IYOKAI_QUARANTENA_DIR": os.environ.get("IYOKAI_QUARANTENA_DIR", "")}
    temporanea = tempfile.mkdtemp(prefix="iyokai-conv-") if tipo else None
    if temporanea:
        os.chmod(temporanea, 0o700)
        ambiente["IYOKAI_CONV_TMP"] = temporanea
        ambiente["IYOKAI_CONV_SECONDI"] = str(max(1.0, limiti.reale - 3))
    try:
        return await _avvia_e_leggi(argv, limiti, ambiente)
    finally:
        if temporanea:
            shutil.rmtree(temporanea, ignore_errors=True)


async def _avvia_e_leggi(argv: list[str], limiti: Limiti, ambiente: dict) -> RisultatoSandbox:
    try:
        proc = await asyncio.create_subprocess_exec(
            *argv,
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
            preexec_fn=_imposta_limiti(limiti),
            env=ambiente,
        )
    except OSError:
        logger.exception("Sandbox: processo non avviabile")
        return RisultatoSandbox("non_disponibile")

    async def leggi() -> bytes | None:
        pezzi, totale = [], 0
        while True:
            blocco = await proc.stdout.read(65536)
            if not blocco:
                return b"".join(pezzi)
            totale += len(blocco)
            if totale > limiti.uscita:
                return None
            pezzi.append(blocco)

    def uccidi() -> None:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            proc.kill()

    async def leggi_e_attendi() -> tuple[bytes | None, int | None]:
        # Anche l'attesa della fine sta nel tempo vero: un figlio che chiude stdout e resta vivo non blocca la coda.
        grezzo = await leggi()
        return grezzo, (await proc.wait() if grezzo is not None else None)

    async def uccidi_e_chiudi() -> None:
        # Dopo il SIGKILL il tubo va svuotato: con dati non letti asyncio non vede la fine del figlio e
        # `wait()` resterebbe appeso per sempre, tenendo occupato un posto della coda.
        uccidi()

        async def svuota() -> None:
            while await proc.stdout.read(65536):
                pass
            await proc.wait()

        try:
            await asyncio.wait_for(svuota(), ATTESA_CHIUSURA)
        except asyncio.TimeoutError:
            logger.error("Sandbox: il figlio %s non si chiude dopo il SIGKILL", proc.pid)

    try:
        grezzo, codice = await asyncio.wait_for(leggi_e_attendi(), limiti.reale)
    except asyncio.TimeoutError:
        await uccidi_e_chiudi()
        return RisultatoSandbox("ucciso_tempo")
    if grezzo is None:
        await uccidi_e_chiudi()
        return RisultatoSandbox("uscita_enorme")
    if codice != 0 or not grezzo:
        return RisultatoSandbox("ucciso")
    try:
        info, png = leggi_uscita(grezzo)
    except ValueError:
        return RisultatoSandbox("errore", {"motivo": "uscita_illeggibile"})
    if info.get("esito") == "non_disponibile":
        logger.error("Sandbox: il processo figlio non trova Pillow (interprete sbagliato?)")
        return RisultatoSandbox("non_disponibile", info)
    return RisultatoSandbox("ok" if info.get("esito") == "ok" else "errore", info, png)


def socket_servizio() -> str:
    return os.environ.get(VARIABILE_SOCKET) or SOCKET_SERVIZIO


def richiesta_al_servizio(nome: str, tipo: str | None = None, pixel: tuple[int, str] | None = None) -> bytes:
    """La riga che il bot manda al servizio: `nome`, `conv <tipo> <nome>` oppure `pixel <lato> <insieme> <nome>`."""
    if pixel:
        return f"pixel {pixel[0]} {pixel[1]} {nome}".encode("ascii")
    return (f"conv {tipo} {nome}" if tipo else nome).encode("ascii")


async def _chiedi_al_servizio(nome: str, limiti: Limiti, tipo: str | None = None) -> RisultatoSandbox | None:
    """Chiede il lavoro al servizio di sistema. None solo se non c'e' o non accetta il lavoro: chi chiama rifiuta."""
    percorso = socket_servizio()
    try:  # socket assente = FileNotFoundError qui, senza uno stat bloccante prima (#150)
        lettore, scrittore = await asyncio.wait_for(asyncio.open_unix_connection(percorso), 2.0)
    except (OSError, asyncio.TimeoutError):
        return None
    try:
        scrittore.write(richiesta_al_servizio(nome, tipo) + b"\n")
        await scrittore.drain()
    except OSError:
        scrittore.close()
        return None
    # Da qui il servizio ha il lavoro: se tace o risponde male l'esito e' sospetto. Non si rifa' mai la stessa
    # immagine altrove: l'attacco non deve avere un secondo tentativo.
    try:
        grezzo = await asyncio.wait_for(lettore.read(limiti.uscita + 65536), limiti.reale + 5.0)
        # lettore.read puo' dare meno del totale: si legge fino alla chiusura
        while True:
            altro = await asyncio.wait_for(lettore.read(limiti.uscita + 65536), 2.0)
            if not altro:
                break
            grezzo += altro
            if len(grezzo) > limiti.uscita + 65536:
                return RisultatoSandbox("uscita_enorme", modo=MODO_SERVIZIO)
        info, png = leggi_uscita(grezzo)
        return RisultatoSandbox(str(info.get("stato", "errore")), info.get("info") or {}, png, MODO_SERVIZIO)
    except asyncio.TimeoutError:
        logger.warning("Sandbox: il servizio non ha risposto in tempo")
        return RisultatoSandbox("ucciso_tempo", modo=MODO_SERVIZIO)
    except (OSError, ValueError):
        logger.warning("Sandbox: il servizio non ha risposto bene", exc_info=True)
        return RisultatoSandbox("errore", {"motivo": "servizio"}, modo=MODO_SERVIZIO)
    finally:
        scrittore.close()


async def analizza(nome: str, limiti: Limiti | None = None) -> RisultatoSandbox:
    """Solo il servizio di sistema. Servizio assente o che non accetta il lavoro = `non_disponibile`: nessun ripiego."""
    limiti = limiti or Limiti()
    if not NOME.fullmatch(nome):
        raise ValueError("nome di quarantena non valido")
    risultato = await _chiedi_al_servizio(nome, limiti)
    if risultato is None:
        logger.error("Sandbox: servizio iyokai-sandbox non raggiungibile, immagine rifiutata")
        return RisultatoSandbox("non_disponibile")
    return risultato


async def converti(tipo: str, nome: str, limiti: Limiti | None = None) -> RisultatoSandbox:
    """
    Conversione sicura di un file in quarantena (D74). Solo il servizio di sistema: senza servizio il
    risultato e' `non_disponibile` (resta la scheda).
    """
    if tipo not in LIMITI_CONVERSIONE:
        raise ValueError("tipo di conversione non valido")
    if not NOME.fullmatch(nome):
        raise ValueError("nome di quarantena non valido")
    risultato = await _chiedi_al_servizio(nome, limiti or LIMITI_CONVERSIONE[tipo], tipo)
    return risultato if risultato is not None else RisultatoSandbox("non_disponibile")
