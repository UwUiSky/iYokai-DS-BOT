"""
core/voce/voice_sintesi.py
==========================
Il motore di sintesi come fornitore `audio` dello snodo AI: gira sulla macchina del bot, senza chiave e senza quota.
Interfaccia unica `sintetizza(testo, lingua, tono) -> PCM`. Motore locale: Kokoro (Apache 2.0), caricato solo se è
installato (`requirements-voce.txt`, mai obbligatorio). Il lavoro pesante gira in un thread a parte, in coda, al
massimo 2 insieme. Se nessun motore sa la lingua risponde `VoceNonDisponibile` e chi chiama manda il solo testo.
Funzioni coperte: SPEC §14.19, §25.102 (D22)
"""

from __future__ import annotations

import asyncio
import logging
import os
from dataclasses import dataclass
from typing import Mapping, Protocol

logger = logging.getLogger("iyokai.voce")

TIPO_FORNITORE = "audio"
MAX_INSIEME = 2
FREQUENZA_KOKORO = 24000

# Lingua del bot -> (codice lingua di Kokoro, voce femminile). Le altre lingue non hanno una voce locale.
LINGUE_KOKORO: dict[str, tuple[str, str]] = {
    "en": ("a", "af_heart"), "es": ("e", "ef_dora"), "fr": ("f", "ff_siwis"), "hi": ("h", "hf_alpha"),
    "it": ("i", "if_sara"), "ja": ("j", "jf_alpha"), "pt": ("p", "pf_dora"),
}
# Velocità di lettura per tono (Kokoro non ha altri comandi di espressione).
VELOCITA_TONO = {"dolce": 0.92, "scherzosa": 1.0, "provocante": 0.95, "piccante": 0.9}


class VoceNonDisponibile(Exception):
    """Nessun motore sa questa lingua (o la coda è piena): resta il testo."""


@dataclass(frozen=True)
class Pcm:
    """Audio grezzo: campioni a 16 bit con segno, little endian, mono."""

    campioni: bytes
    frequenza: int

    @property
    def durata(self) -> float:
        return len(self.campioni) / 2 / self.frequenza if self.frequenza else 0.0


class MotoreSintesi(Protocol):
    nome: str
    versione: str
    lingue: frozenset[str]

    def sintetizza(self, testo: str, lingua: str, tono: str) -> Pcm: ...


class MotoreKokoro:
    """Kokoro sul processore. Un `KPipeline` per lingua, creato al primo uso. Chiamare solo da un thread a parte."""

    nome = "kokoro"
    versione = "82m-1"
    lingue = frozenset(LINGUE_KOKORO)

    def __init__(self) -> None:
        self._pipeline: dict[str, object] = {}

    def sintetizza(self, testo: str, lingua: str, tono: str) -> Pcm:
        import numpy as np
        from kokoro import KPipeline

        if lingua not in LINGUE_KOKORO:
            raise VoceNonDisponibile(lingua)
        codice, voce = LINGUE_KOKORO[lingua]
        if codice not in self._pipeline:
            self._pipeline[codice] = KPipeline(lang_code=codice)
        pezzi = []
        for _, _, audio in self._pipeline[codice](testo, voice=voce, speed=VELOCITA_TONO.get(tono, 1.0)):
            pezzi.append(np.asarray(audio, dtype="float32"))
        if not pezzi:
            raise VoceNonDisponibile(lingua)
        onda = np.clip(np.concatenate(pezzi), -1.0, 1.0)
        return Pcm((onda * 32767).astype("<i2").tobytes(), FREQUENZA_KOKORO)


class SintesiLocale:
    """Il fornitore `audio`: sceglie il motore per lingua, tiene la coda e porta il lavoro fuori dal ciclo principale."""

    def __init__(self, motori: list[MotoreSintesi], *, max_insieme: int = MAX_INSIEME, coda_massima: int = 8, timeout: float = 90) -> None:
        self.motori = motori
        self.coda_massima = coda_massima
        self.timeout = timeout
        self._turno = asyncio.Semaphore(max_insieme)
        self._in_coda = 0

    def motore_per(self, lingua: str) -> MotoreSintesi | None:
        return next((m for m in self.motori if lingua in m.lingue), None)

    def sa_fare(self, lingua: str) -> bool:
        return self.motore_per(lingua) is not None

    def lingue(self) -> list[str]:
        return sorted({lg for m in self.motori for lg in m.lingue})

    async def sintetizza(self, testo: str, lingua: str, tono: str) -> Pcm:
        motore = self.motore_per(lingua)
        if motore is None:
            raise VoceNonDisponibile(lingua)
        if self._in_coda >= self.coda_massima:
            raise VoceNonDisponibile("coda piena")
        self._in_coda += 1
        try:
            async with self._turno:
                return await asyncio.wait_for(asyncio.to_thread(motore.sintetizza, testo, lingua, tono), self.timeout)
        finally:
            self._in_coda -= 1


def leggi_motori(env: Mapping[str, str] | None = None) -> list[MotoreSintesi]:
    """I motori locali presenti. Kokoro solo se il pacchetto c'è e la voce non è spenta; altrimenti lista vuota."""
    env = os.environ if env is None else env
    if (env.get("VOCE_ATTIVA") or "").strip().lower() == "no":
        return []
    try:
        import kokoro  # noqa: F401
    except ImportError:
        logger.info("Kokoro non è installato: nessuna voce locale oltre al motore italiano.")
        return []
    return [MotoreKokoro()]
