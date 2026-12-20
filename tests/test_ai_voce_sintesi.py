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


# ------------------------------------------------------------------ voci 3-4: invio, bottoni, comando

from unittest.mock import AsyncMock, MagicMock

import discord

from cogs.ai import voce
from core.database import db
from core.discord_raw import MAX_BYTE as MAX_ALLEGATO, VocaleTroppoGrande, corpo_vocale, invia_vocale
from core.repositories.ai_voce_repo import ai_voce_repo
from core.voice_client import imposta_servizio_voce
from tests.support.discord_fakes import fake_interaction, fake_text_channel

G = 9301


@pytest.fixture
def repo(clean_db, monkeypatch):
    monkeypatch.setattr(ai_voce_repo, "_pool_provider", lambda: clean_db)
    monkeypatch.setattr(db, "_pool", clean_db, raising=False)
    yield ai_voce_repo
    imposta_servizio_voce(None)


def test_corpo_vocale_ha_solo_un_allegato_senza_testo():
    c = corpo_vocale(3.0, "AAAA")
    assert set(c) == {"flags", "attachments", "allowed_mentions"} and c["flags"] == 8192
    assert len(c["attachments"]) == 1 and set(c["attachments"][0]) == {"id", "filename", "duration_secs", "waveform"}


async def test_vocale_oltre_10_mib_non_parte():
    http = MagicMock()
    with pytest.raises(VocaleTroppoGrande):
        await invia_vocale(http, 1, b"x" * (MAX_ALLEGATO + 1), 3.0, "AAAA")


async def test_traduzione_salvata_per_lingua_e_riusata(repo, monkeypatch):
    await repo.salva_vocale(5001, G, 1, "Buongiorno a tutti", "it")
    i = fake_interaction()
    i.message = MagicMock(id=5001)
    i.locale = discord.Locale.american_english
    i.guild_id, i.channel_id = G, 1
    risposta = MagicMock(testo="Good morning everyone")
    chiesto = AsyncMock(return_value=(risposta, "en"))
    monkeypatch.setattr(voce, "chiedi", chiesto)
    await voce.VocaleView().nella_mia_lingua.callback(i)
    assert await repo.traduzione(5001, "en") == "Good morning everyone"
    i.response.defer.assert_awaited_once_with(ephemeral=True)
    i2 = fake_interaction()
    i2.message = MagicMock(id=5001)
    i2.locale = discord.Locale.american_english
    i2.guild_id, i2.channel_id = G, 1
    await voce.VocaleView().nella_mia_lingua.callback(i2)
    chiesto.assert_awaited_once()  # la seconda volta niente nuova chiamata
    assert "Good morning" in i2.response.send_message.call_args.args[0]


async def test_traduzione_non_si_salva_senza_il_vocale_e_ha_chiave_unica(repo):
    await repo.salva_traduzione(777, "en", G, "x")  # vocale inesistente
    assert await repo.traduzione(777, "en") is None
    await repo.salva_vocale(5002, G, 1, "Ciao", "it")
    await repo.salva_traduzione(5002, "en", G, "A" * 5000)
    await repo.salva_traduzione(5002, "en", G, "altro")
    assert len(await repo.traduzione(5002, "en")) == 2000
    await repo.salva_traduzione(5002, "fr", G, "Salut")
    assert await repo.traduzione(5002, "fr") == "Salut"


def _cog():
    bot = MagicMock()
    return voce.AiVoceCog(bot)


def _inter(guild_id=G):
    i = fake_interaction()
    i.guild_id = guild_id
    i.locale = discord.Locale.italian
    i.channel = fake_text_channel()
    return i


async def test_comando_filtri_e_limite_prima_della_voce(repo, monkeypatch):
    await repo.imposta(G, attiva=True)
    cog = _cog()
    parlato = AsyncMock(return_value=True)
    monkeypatch.setattr(voce, "parla", parlato)
    monkeypatch.setattr(voce.AiVoceCog, "_controlla_testo", AsyncMock(return_value="ai_voce_testo_non_trasformabile"))
    i = _inter()
    await cog.utility_parla.callback(cog, i, "testo vietato qui")
    parlato.assert_not_awaited()
    i.response.defer.assert_not_awaited()  # fermo prima di tutto il resto
    monkeypatch.setattr(voce.AiVoceCog, "_controlla_testo", AsyncMock(return_value=None))
    i = _inter()
    await cog.utility_parla.callback(cog, i, "va bene questo")
    parlato.assert_awaited_once()
    i = _inter()  # secondo colpo subito dopo: limite per utente (stessa persona)
    i.user = parlato.await_args.kwargs["chi"]
    cog._recenti[i.user.id] = [__import__("time").monotonic()]
    await cog.utility_parla.callback(cog, i, "ancora uno qui")
    assert parlato.await_count == 1


async def test_comando_privato_dm_chiuso_risposta_chiara(repo, monkeypatch):
    await repo.imposta(G, attiva=True)
    cog = _cog()
    monkeypatch.setattr(voce.AiVoceCog, "_controlla_testo", AsyncMock(return_value=None))
    monkeypatch.setattr(voce, "parla", AsyncMock(side_effect=discord.Forbidden(MagicMock(status=403, reason="x"), "dm chiusi")))
    i = _inter()
    i.user.create_dm = AsyncMock(return_value=MagicMock())
    await cog.utility_parla.callback(cog, i, "un saluto qui", None, True)
    assert "privato" in i.followup.send.call_args.args[0].lower() or "privati" in i.followup.send.call_args.args[0].lower()
    assert i.followup.send.call_args.kwargs["ephemeral"] is True


async def test_comando_fuori_dal_server_niente_filtri_ma_limite(repo, monkeypatch):
    cog = _cog()
    filtro = AsyncMock(return_value="ai_voce_testo_non_trasformabile")
    monkeypatch.setattr(voce.AiVoceCog, "_controlla_testo", filtro)
    parlato = AsyncMock(return_value=True)
    monkeypatch.setattr(voce, "parla", parlato)
    i = _inter(guild_id=None)
    i.user.create_dm = AsyncMock(return_value=MagicMock())
    await cog.utility_parla.callback(cog, i, "ciao da qui", "fr", False)
    filtro.assert_not_awaited()
    assert parlato.await_args.kwargs["guild_id"] is None and parlato.await_args.kwargs["lingua"] == "fr"


async def test_piccante_si_ferma_a_provocante_senza_bot_nsfw(repo, monkeypatch):
    await repo.imposta(G, attiva=True, tono="piccante")
    visti = []

    class Spia:
        async def genera(self, testo, p, **kw):
            visti.append((kw["tono"], p.style))
            return None

    monkeypatch.setattr(voce, "servizio_voce", lambda: Spia())
    canale = fake_text_channel()
    canale.is_nsfw = lambda: True
    canale.send = AsyncMock()
    bot = MagicMock(istanza="principale")
    await voce.parla(bot, canale, "Ciao a tutti", "PUBLIC", guild_id=G)
    assert visti[-1] == ("provocante", "PUBLIC")
    bot.istanza = "nsfw"
    await voce.parla(bot, canale, "Ciao a tutti", "PUBLIC", guild_id=G)
    assert visti[-1] == ("piccante", "NSFW")


async def test_ffmpeg_lento_si_ferma_senza_catena_di_eccezioni(monkeypatch):
    """B904: il «troppo lento» non porta dietro il TimeoutError interno (from None). Processo vero, che non finisce mai da solo."""
    import core.voice_audio as va

    vero = asyncio.create_subprocess_exec

    processi = []

    async def lento(*_args, **kwargs):
        processi.append(await vero("sleep", "30", **kwargs))
        return processi[-1]

    monkeypatch.setattr(va.asyncio, "create_subprocess_exec", lento)
    inizio = time.monotonic()
    with pytest.raises(ErroreAudio) as e:
        await va._ffmpeg([], b"", timeout=0.2)
    assert time.monotonic() - inizio < 5
    assert e.value.__cause__ is None and e.value.__suppress_context__
    assert processi[0].returncode is not None  # ucciso e raccolto subito: nessun processo zombie

