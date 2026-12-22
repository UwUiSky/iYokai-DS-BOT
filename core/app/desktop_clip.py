"""
core/app/desktop_clip.py
========================
Il caricamento di una clip dal programma (CL2, D159): legge la richiesta `multipart/form-data` A PEZZI e scrive il video
su un file temporaneo (mai tutto in memoria). Il tipo si controlla dai primi byte appena arrivano, la dimensione a ogni
pezzo. Chi manda decide il ritmo: per questo la lettura NON tiene un posto del cancello dei download (servirebbe a log,
ticket e AutoMod) e ha un tempo massimo, un'attesa massima tra due pezzi e una velocità minima. Quante clip arrivano
insieme (una a persona, poche in tutto) lo decide chi chiama. Chi chiama toglie il file subito dopo il caricamento su
Discord (o in caso di errore).
Funzioni coperte: SPEC D.14 (#108, D159)
Dipende da: core/app/clip_logic.py
"""

from __future__ import annotations

import asyncio
import os
import tempfile
import time
from dataclasses import dataclass

from aiohttp import BodyPartReader, MultipartReader, web

from core import clip_logic as L
from core.clip_servizio import ErroreClip

PEZZO = 64 * 1024
MARGINE_CORPO = 64 * 1024  # intestazioni dei campi e dei confini, oltre al video
MAX_CAMPO = 1024
RICHIESTA_NON_VALIDA = "richiesta_non_valida"
CARICAMENTO_LENTO = "caricamento_lento"
TEMPO_MASSIMO_S = 900  # tutta la richiesta
ATTESA_PEZZO_S = 30  # silenzio massimo tra un pezzo e l'altro
GRAZIA_S = 20  # prima di misurare la velocità
VELOCITA_MINIMA = 16 * 1024  # byte al secondo, in media dall'inizio


@dataclass
class ClipRicevuta:
    percorso: str
    dimensione: int
    tipo: str
    titolo: str
    gioco: str
    durata_s: int


def togli_file(percorso: str) -> None:
    try:
        os.remove(percorso)
    except OSError:
        pass


async def _entro(attesa):
    """Aspetta un pezzo del corpo al massimo ATTESA_PEZZO_S secondi."""
    try:
        return await asyncio.wait_for(attesa, ATTESA_PEZZO_S)
    except TimeoutError:
        raise ErroreClip(CARICAMENTO_LENTO) from None


def _troppo_lento(ricevuti: int, inizio: float) -> bool:
    passati = time.monotonic() - inizio
    return passati > GRAZIA_S and ricevuti < passati * VELOCITA_MINIMA


async def _campo(parte: BodyPartReader) -> str:
    totale = bytearray()
    while pezzo := await _entro(parte.read_chunk(PEZZO)):
        totale += pezzo
        if len(totale) > MAX_CAMPO:
            raise ErroreClip(RICHIESTA_NON_VALIDA)
    return bytes(totale).decode("utf-8", "replace")


async def _video(parte: BodyPartReader, massimo: int) -> tuple[str, int, str]:
    """(percorso, byte, tipo). Il file temporaneo si toglie qui se qualcosa non va."""
    descrittore, percorso = tempfile.mkstemp(suffix=".clip", prefix="iyokai-clip-")
    try:
        totale, testa, tipo, inizio = 0, b"", None, time.monotonic()
        with os.fdopen(descrittore, "wb") as f:
            while pezzo := await _entro(parte.read_chunk(PEZZO)):
                totale += len(pezzo)
                if totale > massimo:
                    raise ErroreClip(L.ERR_TROPPO_GRANDE)
                if _troppo_lento(totale, inizio):
                    raise ErroreClip(CARICAMENTO_LENTO)
                if tipo is None:
                    testa += pezzo[: 64 - len(testa)]
                    if len(testa) >= 64:
                        tipo = L.tipo_dai_byte(testa)
                        if tipo is None:
                            raise ErroreClip(L.ERR_TIPO)
                f.write(pezzo)
        if tipo is None:  # file più corto di 64 byte
            tipo = L.tipo_dai_byte(testa)
        if tipo is None:
            raise ErroreClip(L.ERR_TIPO if totale else L.ERR_VUOTA)
        return percorso, totale, tipo
    except BaseException:
        togli_file(percorso)
        raise


async def ricevi(request: web.Request, massimo: int) -> ClipRicevuta:
    """Legge titolo, gioco, durata e il file `clip`. Solleva `ErroreClip` (anche per dimensione, tipo e lentezza)."""
    try:
        async with asyncio.timeout(TEMPO_MASSIMO_S):
            return await _ricevi(request, massimo)
    except TimeoutError:
        raise ErroreClip(CARICAMENTO_LENTO) from None


async def _ricevi(request: web.Request, massimo: int) -> ClipRicevuta:
    if not (request.content_type or "").startswith("multipart/"):
        raise ErroreClip(RICHIESTA_NON_VALIDA)
    lettore = MultipartReader(
        request.headers, request.content, client_max_size=massimo + MARGINE_CORPO, max_size_error_cls=web.HTTPRequestEntityTooLarge
    )
    campi: dict[str, str] = {}
    video = None
    try:
        for _ in range(8):  # al massimo 8 parti
            parte = await _entro(lettore.next())
            if parte is None:
                break
            if not isinstance(parte, BodyPartReader):
                raise ErroreClip(RICHIESTA_NON_VALIDA)
            if parte.name == "clip":
                if video is not None:
                    raise ErroreClip(RICHIESTA_NON_VALIDA)
                video = await _video(parte, massimo)
            elif parte.name in ("titolo", "gioco", "durata"):
                campi[parte.name] = await _campo(parte)
            else:
                raise ErroreClip(RICHIESTA_NON_VALIDA)
        else:
            raise ErroreClip(RICHIESTA_NON_VALIDA)
        if video is None:
            raise ErroreClip(RICHIESTA_NON_VALIDA)
    except BaseException:
        if video is not None:
            togli_file(video[0])
        raise
    titolo = L.pulisci_titolo(campi.get("titolo", ""), L.MAX_TITOLO)
    if not titolo:
        togli_file(video[0])
        raise ErroreClip(RICHIESTA_NON_VALIDA)
    return ClipRicevuta(video[0], video[1], video[2], titolo, L.pulisci_titolo(campi.get("gioco", ""), L.MAX_GIOCO), L.durata_valida(campi.get("durata")))
