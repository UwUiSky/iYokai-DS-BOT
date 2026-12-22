"""
core/musica/voce_radio.py
=========================
La voce di Yokai nella radio dei canali vocali, senza un nuovo client vocale: sigle e annunci del brano sono file
OGG nella cartella locale che il nodo Lavalink già legge (`local:`), messi in coda tra un brano e l'altro dal player
della radio. La sintesi usa il servizio e la cache della voce (in coda, fuori dal ciclo principale); un file già
scritto non si rifà. Parte solo con voce accesa, interruttore `radio` e motore attivo; altrimenti la radio è quella di prima.
Funzioni coperte: SPEC §14.19 (passo 5)
Dipende da: core/voce/voice_client.py, core/musica/voce_radio_logic.py
"""

from __future__ import annotations

import asyncio
import logging
import os
import random
from pathlib import Path

from core import voce_radio_logic as logica
from core.repositories.ai_voce_repo import ai_voce_repo
from core.voce_eventi_logic import codice_lingua
from core.voice_client import servizio_voce
from core.voice_profile import profilo, tono_consentito

logger = logging.getLogger("iyokai.voce_radio")

CONTESTO = "ANNOUNCEMENT"
BUDGET_AVVIO = 3      # sintesi nuove che si aspettano all'avvio della radio; il resto si completa dopo
SOTTOCARTELLA = ".voce"  # nascosta: la scansione della cartella degli inediti non la prende per musica


def _rinfresca(file: Path) -> None:
    """Aggiorna la data del file: l'uso conta come «giovane». Un errore si ignora."""
    try:
        os.utime(file)
    except OSError:
        pass


def _scrivi(cartella: Path, nome: str, ogg: bytes) -> None:
    """Scrive il file in un colpo solo (file temporaneo e rinomina) e toglie i più vecchi oltre il tetto."""
    cartella.mkdir(parents=True, exist_ok=True)
    temporaneo = cartella / f"{nome}.tmp"
    temporaneo.write_bytes(ogg)
    os.replace(temporaneo, cartella / nome)
    esistenti = [(p.name, p.stat().st_mtime) for p in cartella.glob("voce-*.ogg")]
    for vecchio in logica.da_potare(esistenti):
        (cartella / vecchio).unlink(missing_ok=True)


class RadioVoce:
    """Le sigle e gli annunci della radio di un server, nella sua lingua e nel suo tono."""

    def __init__(self, lingua: str, tono: str, cartella: Path, radice_nodo: str, *, budget: int = BUDGET_AVVIO) -> None:
        self.lingua = lingua
        self.tono = tono
        self.cartella = Path(cartella) / SOTTOCARTELLA
        self.radice_nodo = radice_nodo.rstrip("/")
        self.budget = budget
        self.rimasti: list[str] = []  # testi non ancora sintetizzati: `completa` li prepara per il prossimo avvio

    def _percorso_nodo(self, nome: str) -> str:
        return f"{self.radice_nodo}/{SOTTOCARTELLA}/{nome}"

    async def clip(self, testo: str, *, senza_budget: bool = False) -> str | None:
        """Il percorso del file come lo vede il nodo; None se non c'è e non lo si può fare adesso (o mai: motore spento)."""
        nome = logica.nome_clip(testo, self.lingua, self.tono)
        if (self.cartella / nome).is_file():
            await asyncio.to_thread(_rinfresca, self.cartella / nome)  # la pulizia dei 7 giorni non toglie un clip ancora usato
            return self._percorso_nodo(nome)
        if not senza_budget:
            if self.budget <= 0:
                if testo not in self.rimasti:
                    self.rimasti.append(testo)
                return None
            self.budget -= 1
        vocale = await servizio_voce().genera(
            testo, profilo(CONTESTO, self.tono, False), fisso=True, lingua=self.lingua, tono=self.tono)
        if vocale is None:
            return None
        try:
            await asyncio.to_thread(_scrivi, self.cartella, nome, vocale.ogg)
        except OSError:
            logger.warning("Clip della radio non scritto.", exc_info=True)
            return None
        return self._percorso_nodo(nome)

    async def identificatori_prima_di(self, numero_brano: int, titolo: str) -> list[str]:
        """Gli identificatori `local:` da mettere in coda prima del brano: la sigla (ogni tanto) e l'annuncio."""
        frasi = []
        if logica.serve_sigla(numero_brano):
            frasi.append(logica.frase_sigla(self.lingua, random.Random(numero_brano // logica.OGNI_SIGLA % 2)))
        annuncio = logica.frase_annuncio(titolo, self.lingua)
        if annuncio:
            frasi.append(annuncio)
        percorsi = [await self.clip(f) for f in frasi]
        return [f"local:{p}" for p in percorsi if p]

    async def completa(self) -> None:
        """Prepara in coda i clip che all'avvio non c'era tempo di fare, al massimo `MAX_SINTESI_PER_AVVIO`: gli altri ai prossimi avvii."""
        for _ in range(logica.MAX_SINTESI_PER_AVVIO):
            if not self.rimasti:
                break
            testo = self.rimasti.pop(0)
            try:
                await self.clip(testo, senza_budget=True)
            except Exception:  # noqa: BLE001 - un clip in meno non ferma gli altri
                logger.warning("Clip della radio non preparato.", exc_info=True)


async def voce_della_radio(
    guild_id: int, cartella: str, radice_nodo: str, lingua_server: str, evento: str = "radio"
) -> RadioVoce | None:
    """La voce della radio di questo server, o None: voce spenta, interruttore (`radio`, o `annunci` per i player) spento,
    motore spento, nessuna cartella locale o lingua che il motore non sa dire (ripiego: inglese)."""
    if not cartella or not radice_nodo or not servizio_voce().attivo:
        return None
    cfg = await ai_voce_repo.config(guild_id)
    if not cfg.evento_acceso(evento):
        return None
    lingua = codice_lingua(lingua_server)
    if not servizio_voce().sa_fare(lingua):
        lingua = "en"
        if not servizio_voce().sa_fare(lingua):
            return None
    return RadioVoce(lingua, tono_consentito(cfg.tono, False), Path(cartella), radice_nodo)


async def voce_degli_annunci(guild_id: int, cartella: str, radice_nodo: str, lingua_server: str) -> RadioVoce | None:
    """La voce degli annunci dei player musicali (D203): come la radio, con l'interruttore `annunci`."""
    return await voce_della_radio(guild_id, cartella, radice_nodo, lingua_server, "annunci")
