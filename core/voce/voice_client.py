"""
core/voce/voice_client.py
=========================
Il servizio voce: testo → vocale pronto. Prepara il testo, guarda la cache, altrimenti mette la sintesi in coda
(al massimo 2 insieme, con tempo massimo). Ogni 20 scritture pulisce la cache (scaduti, tetto di spazio). Se il motore manca, è occupato o sbaglia, restituisce None e il bot manda il solo testo.
Funzioni coperte: SPEC §14.19, §25.102 (AI-R-109)
"""

from __future__ import annotations

import asyncio
import logging
import os
from dataclasses import dataclass

from core import voice_cache as cache_mod
from core import voice_text_logic as testo_logic
from core.voice_audio import a_ogg_opus, pcm_a_ogg_opus
from core.voice_engine import MotoreVoce, leggi_motore
from core.voice_profile import TONO_PREDEFINITO, VoiceProfile, firma
from core.voice_sintesi import SintesiLocale, VoceNonDisponibile
from core.voice_sintesi import leggi_motori as leggi_motori_locali

logger = logging.getLogger("iyokai.voce")

CODA_MASSIMA = 8
TIMEOUT_SECONDI = 90
PULIZIA_OGNI = 20


@dataclass(frozen=True)
class Vocale:
    ogg: bytes
    durata: float
    onda: str
    testo: str  # il testo pronunciato (già ripulito)
    da_cache: bool = False


class ServizioVoce:
    def __init__(self, motore: MotoreVoce | None, cache: cache_mod.CacheVoce | None = None, *, timeout: float = TIMEOUT_SECONDI, coda_massima: int = CODA_MASSIMA,
                 pulizia_ogni: int = PULIZIA_OGNI, sintesi: SintesiLocale | None = None) -> None:
        self.motore = motore  # il motore italiano (Piper)
        self.sintesi = sintesi  # i motori per le altre lingue (Kokoro)
        self.cache = cache
        self.timeout = timeout
        self.coda_massima = coda_massima
        self._turno = asyncio.Semaphore(2)
        self._in_coda = 0
        self.pulizia_ogni = pulizia_ogni
        self._scritture = 0

    @property
    def attivo(self) -> bool:
        return self.motore is not None or self.sintesi is not None

    def sa_fare(self, lingua: str) -> bool:
        """Questa lingua si può dire a voce? Se no, chi chiama manda il solo testo."""
        if lingua == "it" and self.motore is not None:
            return True
        return self.sintesi is not None and self.sintesi.sa_fare(lingua)

    async def genera(self, testo: str, profilo: VoiceProfile, *, nomi: dict[int, str] | None = None, fisso: bool = False,
                    lingua: str = "it", tono: str = TONO_PREDEFINITO) -> Vocale | None:
        """Il vocale per il testo, o None (motore spento, lingua senza voce, coda piena, errore): chi chiama manda solo il testo."""
        pronto = testo_logic.prepara(testo, nomi)
        if not pronto or not self.sa_fare(lingua):
            return None
        if lingua == "it" and self.motore is not None:
            nome, versione, extra = self.motore.nome, self.motore.versione, ("", "")
        else:
            m = self.sintesi.motore_per(lingua)
            nome, versione, extra = m.nome, m.versione, (lingua, tono)
        k = cache_mod.chiave(pronto, firma(profilo), nome, versione, *extra)
        if self.cache is not None:
            trovato = await asyncio.to_thread(self.cache.leggi, k)
            if trovato is not None:
                return Vocale(trovato.ogg, trovato.durata, trovato.onda, pronto, True)
        if self._in_coda >= self.coda_massima:
            logger.warning("Coda della voce piena: solo testo.")
            return None
        try:
            if extra[0]:  # altre lingue: il fornitore audio tiene la sua coda
                pcm = await self.sintesi.sintetizza(pronto, lingua, tono)
                ogg, durata, onda = await pcm_a_ogg_opus(pcm.campioni, pcm.frequenza)
            else:
                self._in_coda += 1
                try:
                    async with self._turno:
                        wav = await asyncio.wait_for(self.motore.sintetizza(testo_logic.frasi(pronto), profilo), self.timeout)
                finally:
                    self._in_coda -= 1
                ogg, durata, onda = await a_ogg_opus(wav)
        except VoceNonDisponibile:
            logger.info("Voce non disponibile per la lingua %s: solo testo.", lingua)
            return None
        except Exception:  # noqa: BLE001 - la voce è un di più: mai blocca chi la chiede
            logger.warning("Sintesi vocale non riuscita.", exc_info=True)
            return None
        if self.cache is not None:
            try:  # disco pieno o cartella non scrivibile: il vocale parte lo stesso
                await asyncio.to_thread(self.cache.scrivi, k, cache_mod.VocaleSalvato(ogg, durata, onda), fisso)
                self._scritture += 1
                if self._scritture % self.pulizia_ogni == 0:
                    await asyncio.to_thread(self.cache.pulisci)
            except OSError:
                logger.warning("Cache della voce non scritta o non pulita.", exc_info=True)
        return Vocale(ogg, durata, onda, pronto)


_servizio: ServizioVoce | None = None


def servizio_voce() -> ServizioVoce:
    global _servizio
    if _servizio is None:
        cartella = os.environ.get("VOCE_CACHE_DIR") or "data/voce_cache"
        _servizio = ServizioVoce(leggi_motore(), cache_mod.CacheVoce(cartella), sintesi=SintesiLocale(motori) if (motori := leggi_motori_locali()) else None)
    return _servizio


def imposta_servizio_voce(s: ServizioVoce | None) -> None:
    """Per i test."""
    global _servizio
    _servizio = s
