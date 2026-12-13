"""
tests/test_ai_voce_sintesi.py
=============================
Voce di Yokai passo 1, voci 1-2 (#142): fornitore `audio` locale (Kokoro facoltativo, motore finto nei test),
coda di 2, lingue senza voce, formato di Discord (OGG Opus 48 kHz mono, forma d'onda di 256 punti), cache.
"""

import asyncio
import base64
import math
import struct
import threading
import time

import pytest

from core.voice_audio import ErroreAudio, MAX_BYTE, pcm_a_ogg_opus
from core.voice_cache import CacheVoce, chiave
from core.voice_client import ServizioVoce
from core.voice_profile import profilo
from core.voice_sintesi import LINGUE_KOKORO, Pcm, SintesiLocale, VoceNonDisponibile, leggi_motori


def _pcm(secondi: float = 0.5, freq: int = 24000) -> Pcm:
    dati = b"".join(struct.pack("<h", int(9000 * math.sin(i / 10))) for i in range(int(freq * secondi)))
    return Pcm(dati, freq)


class FintoMotore:
    nome, versione = "finto-locale", "1"
    lingue = frozenset({"en", "fr", "ja"})

    def __init__(self, pausa: float = 0.0):
        self.pausa = pausa
        self.chiamate = 0
        self.attivi = 0
        self.massimo = 0
        self._blocco = threading.Lock()

    def sintetizza(self, testo, lingua, tono):
        with self._blocco:
            self.chiamate += 1
            self.attivi += 1
            self.massimo = max(self.massimo, self.attivi)
        time.sleep(self.pausa)
        with self._blocco:
            self.attivi -= 1
        return _pcm()


def test_kokoro_facoltativo_senza_pacchetto():
    assert leggi_motori({}) == []  # qui Kokoro non è installato
    assert leggi_motori({"VOCE_ATTIVA": "no"}) == []
    assert {"en", "es", "fr", "it", "ja", "pt", "hi"} == set(LINGUE_KOKORO)  # elenco chiaro delle lingue con voce


async def test_lingua_senza_motore_non_disponibile():
    s = SintesiLocale([FintoMotore()])
    assert s.sa_fare("fr") and not s.sa_fare("de")
    with pytest.raises(VoceNonDisponibile):
        await s.sintetizza("Hallo", "de", "dolce")
    assert s.lingue() == ["en", "fr", "ja"]


async def test_al_massimo_due_insieme_e_fuori_dal_ciclo():
    m = FintoMotore(pausa=0.15)
    s = SintesiLocale([m])
    inizio = time.monotonic()
    ticchettii = 0

    async def battito():
        nonlocal ticchettii
        while True:
            await asyncio.sleep(0.01)
            ticchettii += 1

    b = asyncio.create_task(battito())
    await asyncio.gather(*(s.sintetizza("Hello there", "en", "dolce") for _ in range(5)))
    b.cancel()
    assert m.massimo == 2
    assert ticchettii > 5  # il ciclo principale non si è fermato
    assert time.monotonic() - inizio >= 0.4  # 5 lavori a 2 per volta


async def test_coda_piena_non_disponibile():
    s = SintesiLocale([FintoMotore(pausa=0.2)], coda_massima=1)
    primo = asyncio.create_task(s.sintetizza("Hello", "en", "dolce"))
    await asyncio.sleep(0.02)
    with pytest.raises(VoceNonDisponibile):
        await s.sintetizza("Hello again", "en", "dolce")
    await primo


async def test_formato_discord_da_pcm():
    pcm = _pcm(1.0)
    ogg, durata, onda = await pcm_a_ogg_opus(pcm.campioni, pcm.frequenza)
    assert ogg[:4] == b"OggS" and b"OpusHead" in ogg[:64]
    assert ogg[40:48] != b""  # file non vuoto
    assert 0.99 <= durata <= 1.01
    punti = base64.b64decode(onda)
    assert len(punti) == 256 and max(punti) > 20
    assert len(ogg) < MAX_BYTE


async def test_pcm_vuoto_o_enorme_rifiutato(monkeypatch):
    with pytest.raises(ErroreAudio):
        await pcm_a_ogg_opus(b"", 24000)
    import core.voice_audio as va

    async def grosso(args, ingresso, timeout=60):
        return b"x" * (va.MAX_BYTE + 1)

    monkeypatch.setattr(va, "_ffmpeg", grosso)
    with pytest.raises(ErroreAudio):
        await pcm_a_ogg_opus(_pcm().campioni, 24000)


async def test_servizio_altre_lingue_cache_e_ripiego(tmp_path):
    m = FintoMotore()
    s = ServizioVoce(None, CacheVoce(tmp_path), sintesi=SintesiLocale([m]))
    assert s.attivo and s.sa_fare("fr") and not s.sa_fare("it") and not s.sa_fare("de")
    p = profilo("PUBLIC", "dolce")
    v1 = await s.genera("Bonjour à tous", p, lingua="fr", tono="dolce")
    v2 = await s.genera("Bonjour à tous", p, lingua="fr", tono="dolce")
    assert v1 and v1.ogg[:4] == b"OggS" and not v1.da_cache
    assert v2 and v2.da_cache and m.chiamate == 1
    await s.genera("Bonjour à tous", profilo("PUBLIC", "scherzosa"), lingua="fr", tono="scherzosa")
    assert m.chiamate == 2  # altro tono = altro file
    assert await s.genera("Hallo zusammen", p, lingua="de", tono="dolce") is None  # senza voce: resta il testo
    assert await s.genera("Ciao a tutti", p, lingua="it") is None  # italiano: serve il motore di Paola


def test_chiave_lingua_e_tono():
    base = chiave("ciao", "a", "m", "1")
    assert chiave("ciao", "a", "m", "1", "", "") == base  # le chiavi di prima non cambiano
    assert chiave("ciao", "a", "m", "1", "fr", "dolce") != chiave("ciao", "a", "m", "1", "en", "dolce")
    assert chiave("ciao", "a", "m", "1", "fr", "dolce") != chiave("ciao", "a", "m", "1", "fr", "scherzosa")
