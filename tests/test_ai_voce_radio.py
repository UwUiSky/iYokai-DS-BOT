"""
tests/test_ai_voce_radio.py
===========================
La voce di Yokai nella radio via Lavalink (§14.19, passo 5): sigle e annunci del brano come file nella cartella locale
del nodo, in cache; solo con la voce accesa e l'interruttore `radio`; la radio parte uguale anche senza voce.
Motore finto, cartella temporanea, nessun nodo vero.
"""

import random
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from tests.support.area import area
player_module = area("cogs.music.player")
from cogs.music.player import MusicCog
from core import voce_radio as radio
from core import voce_radio_logic as logica
from core.database import db
from core.repositories.ai_voce_repo import ai_voce_repo
from core.voice_client import ServizioVoce, imposta_servizio_voce
from tests.test_ai_voce import MotoreFinto

G = 9301


# ------------------------------------------------------------ logica
def test_nome_del_file_e_sempre_uno_stesso_nome_sicuro():
    a = logica.nome_clip("Ora in onda: Alba.", "it", "scherzosa")
    assert a == logica.nome_clip("Ora in onda: Alba.", "it", "scherzosa")
    assert a != logica.nome_clip("Ora in onda: Alba.", "en", "scherzosa")
    assert a != logica.nome_clip("Ora in onda: Alba.", "it", "dolce")
    assert logica.nome_clip("../../x", "it", "dolce").startswith("voce-") and "/" not in logica.nome_clip("../../x", "it", "dolce")
    import re
    assert re.fullmatch(r"voce-[0-9a-f]{24}\.ogg", a)


def test_annuncio_toglie_markup_e_link_e_taglia_i_titoli_lunghi():
    frase = logica.frase_annuncio("**Alba** https://x.it/a", "it")
    assert frase == "Ora in onda: Alba un link."
    lunga = logica.frase_annuncio("A" * 300, "it")
    assert lunga is not None and len(lunga) < 120


def test_annuncio_senza_titolo_da_dire_non_c_e():
    assert logica.frase_annuncio("", "it") is None
    assert logica.frase_annuncio("🎵🎵 ***", "it") is None


def test_la_sigla_e_una_frase_fissa_della_lingua_del_server():
    assert "iYokai" in logica.frase_sigla("it", random.Random(1)) and "iYokai" in logica.frase_sigla("de", random.Random(2))


def test_sigla_ogni_n_brani_e_annuncio_per_ognuno():
    assert logica.serve_sigla(0) is False and logica.serve_sigla(logica.OGNI_SIGLA) is True and logica.serve_sigla(1) is False


def test_da_potare_toglie_i_piu_vecchi_oltre_il_tetto():
    file = [(f"f{i}", float(i)) for i in range(10)]
    assert logica.da_potare(file, 7) == ["f0", "f1", "f2"]
    assert logica.da_potare(file, 20) == []


# ------------------------------------------------------------ file e sintesi
@pytest.fixture
def servizio():
    motore = MotoreFinto()
    imposta_servizio_voce(ServizioVoce(motore, None))
    yield motore
    imposta_servizio_voce(None)


def _voce(tmp_path, **kw):
    return radio.RadioVoce("it", "scherzosa", tmp_path / "locale", "/audio/local", **kw)


async def test_il_clip_nasce_nella_cartella_e_il_nodo_lo_vede_dalla_sua_radice(tmp_path, servizio):
    voce = _voce(tmp_path)
    percorso = await voce.clip("Ora in onda: Alba.")
    assert percorso.startswith("/audio/local/.voce/voce-") and percorso.endswith(".ogg")
    nome = percorso.rsplit("/", 1)[1]
    scritto = tmp_path / "locale" / ".voce" / nome
    assert scritto.read_bytes()[:4] == b"OggS"
    assert not list((tmp_path / "locale" / ".voce").glob("*.tmp"))


async def test_stesso_testo_stesso_file_senza_nuova_sintesi(tmp_path, servizio):
    voce = _voce(tmp_path)
    a = await voce.clip("Ora in onda: Alba.")
    chiamate = servizio.chiamate
    assert await voce.clip("Ora in onda: Alba.") == a and servizio.chiamate == chiamate


async def test_senza_motore_o_con_lingua_senza_voce_nessun_clip(tmp_path):
    imposta_servizio_voce(ServizioVoce(None, None))
    try:
        assert await _voce(tmp_path).clip("Ora in onda: Alba.") is None
    finally:
        imposta_servizio_voce(None)


async def test_il_budget_limita_le_sintesi_all_avvio_e_il_resto_si_completa_dopo(tmp_path, servizio):
    voce = _voce(tmp_path, budget=1)
    assert await voce.clip("Ora in onda: Uno.") is not None
    assert await voce.clip("Ora in onda: Due.") is None          # budget finito: niente attesa
    assert servizio.chiamate == 1 and voce.rimasti == ["Ora in onda: Due."]
    await voce.completa()
    assert servizio.chiamate == 2 and voce.rimasti == []
    assert await voce.clip("Ora in onda: Due.") is not None       # ora c'e', senza budget


async def test_un_errore_di_sintesi_o_di_disco_non_ferma_niente(tmp_path, servizio, monkeypatch):
    voce = _voce(tmp_path)
    monkeypatch.setattr(radio, "_scrivi", lambda *a: (_ for _ in ()).throw(OSError("pieno")))
    assert await voce.clip("Ora in onda: Alba.") is None


async def test_prima_di_ogni_brano_annuncio_e_ogni_n_anche_la_sigla(tmp_path, servizio):
    voce = _voce(tmp_path, budget=99)
    primo = await voce.identificatori_prima_di(1, "Alba")
    assert len(primo) == 1 and primo[0].startswith("local:/audio/local/.voce/voce-")
    quarto = await voce.identificatori_prima_di(logica.OGNI_SIGLA, "Tramonto")
    assert len(quarto) == 2 and quarto[0] != quarto[1]
    assert await voce.identificatori_prima_di(2, "") == []         # titolo non dicibile, niente sigla fuori turno


# ------------------------------------------------------------ interruttore
@pytest.fixture
def repo(clean_db, monkeypatch):
    monkeypatch.setattr(ai_voce_repo, "_pool_provider", lambda: clean_db)
    monkeypatch.setattr(db, "_pool", clean_db, raising=False)
    yield ai_voce_repo
    imposta_servizio_voce(None)


async def test_la_voce_della_radio_serve_voce_accesa_interruttore_e_motore(repo, tmp_path, servizio):
    cartelle = (str(tmp_path / "locale"), "/audio/local")
    assert await radio.voce_della_radio(G, *cartelle, "it") is None                # tutto spento
    await repo.imposta(G, attiva=True)
    assert await radio.voce_della_radio(G, *cartelle, "it") is None                # manca l'interruttore
    await repo.imposta_evento(G, "radio", True)
    voce = await radio.voce_della_radio(G, *cartelle, "it")
    assert voce is not None and voce.lingua == "it" and voce.tono == "scherzosa"
    assert await radio.voce_della_radio(G, "", "", "it") is None                   # nessuna cartella locale
    imposta_servizio_voce(ServizioVoce(None, None))
    assert await radio.voce_della_radio(G, *cartelle, "it") is None                # motore spento


async def test_il_tono_piccante_nella_radio_resta_provocante(repo, tmp_path, servizio):
    await repo.imposta(G + 1, attiva=True, tono="piccante")
    await repo.imposta_evento(G + 1, "radio", True)
    voce = await radio.voce_della_radio(G + 1, str(tmp_path), "/x", "it")
    assert voce.tono == "provocante"


async def test_lingua_senza_voce_ripiega_sull_inglese_poi_silenzio(repo, tmp_path, servizio):
    await repo.imposta(G + 2, attiva=True)
    await repo.imposta_evento(G + 2, "radio", True)
    assert await radio.voce_della_radio(G + 2, str(tmp_path), "/x", "ja") is None  # il motore finto sa solo l'italiano


# ------------------------------------------------------------ nella radio
class _Coda:
    def __init__(self):
        self.mode = None
        self.messi = []

    async def put_wait(self, t):
        self.messi.append(t)


class _PlayerRadio:
    def __init__(self):
        self.queue = _Coda()
        self.is_radio = False
        self.inactive_channel_tokens = "x"

    async def play(self, traccia, start=0):
        self.corrente = traccia


class _Gestore:
    def __init__(self):
        self.locale = "locale"

    def locale_di(self, chiave):
        return self.locale

    def node_for(self, chiave, preferisci_locale=False):
        return "pubblico"


def _cog_radio(monkeypatch, voce):
    from datetime import datetime, timezone
    tracce = [SimpleNamespace(identifier=f"local:/audio/local/{i}.mp3", duration_ms=1000, label=f"Brano {i}") for i in range(6)]

    class _Repo:
        async def list_tracks(self):
            return tracce

        async def get_state(self):
            return SimpleNamespace(track_index=0, track_started_at=datetime.now(timezone.utc), is_active=True)

        async def set_state(self, **kw):
            pass

    monkeypatch.setattr(player_module, "main_radio_repo", _Repo())
    cog = MusicCog(bot=SimpleNamespace(music_nodes=_Gestore()))

    async def _risolvi(identifier, nodo=None):
        return SimpleNamespace(title=identifier, length=1000, extras={})

    cog._resolve_radio_track = _risolvi
    player = _PlayerRadio()
    cog.entra_in_canale = AsyncMock(return_value=(player, None))
    cog._voce_della_radio = AsyncMock(return_value=voce)
    return cog, player


async def test_la_radio_intercala_annunci_e_sigle_tra_i_brani(monkeypatch, tmp_path, servizio):
    voce = _voce(tmp_path, budget=99)
    cog, player = _cog_radio(monkeypatch, voce)
    esito = await cog._avvia_radio(SimpleNamespace(id=G), object())
    assert "Radio avviata" in esito
    titoli = [t.title for t in player.queue.messi]
    brani = [t for t in titoli if t.startswith("local:/audio/local/") and "/.voce/" not in t]
    clip = [t for t in titoli if "/.voce/" in t]
    assert len(brani) == 5                                   # il primo suona subito, gli altri 5 in coda
    assert len(clip) == 5 + 1                                # un annuncio per brano + una sigla (al quarto)
    assert all(t.extras.get("voce_radio") for t in player.queue.messi if "/.voce/" in t.title)
    assert "/.voce/" in titoli[0] and "/.voce/" not in titoli[1]  # prima il clip, poi il brano che annuncia


async def test_la_radio_senza_voce_resta_com_era(monkeypatch, tmp_path):
    cog, player = _cog_radio(monkeypatch, None)
    await cog._avvia_radio(SimpleNamespace(id=G), object())
    assert len(player.queue.messi) == 5 and not any("/.voce/" in t.title for t in player.queue.messi)


async def test_un_errore_della_voce_non_ferma_la_radio(monkeypatch, tmp_path, servizio):
    voce = _voce(tmp_path)
    voce.identificatori_prima_di = AsyncMock(side_effect=RuntimeError("no"))
    cog, player = _cog_radio(monkeypatch, voce)
    assert "Radio avviata" in await cog._avvia_radio(SimpleNamespace(id=G), object())
    assert len(player.queue.messi) == 5


async def test_la_cartella_dei_clip_e_nascosta_alla_scansione_degli_inediti(tmp_path, servizio):
    from core.music_cartella_logic import scansiona
    voce = _voce(tmp_path)
    await voce.clip("Ora in onda: Alba.")
    assert scansiona(tmp_path / "locale").brani == []


async def test_la_voce_della_radio_solo_sul_nodo_locale(monkeypatch):
    cog = MusicCog(bot=SimpleNamespace(music_nodes=_Gestore()))
    chiamata = AsyncMock(return_value="voce")
    monkeypatch.setattr(player_module, "voce_della_radio", chiamata)
    monkeypatch.setattr(player_module, "config", SimpleNamespace(MAIN_RADIO_LOCAL_FOLDER="/dati/inediti", LAVALINK_LOCAL_ROOT=""))
    assert await cog._voce_della_radio(SimpleNamespace(id=G), "pubblico") is None   # nodo pubblico: nessun file da leggere
    chiamata.assert_not_awaited()
    monkeypatch.setattr(player_module, "lingua_risposta", AsyncMock(return_value="de"))
    assert await cog._voce_della_radio(SimpleNamespace(id=G), "locale") == "voce"
    chiamata.assert_awaited_once_with(G, "/dati/inediti", "/dati/inediti", "de")


def test_la_potatura_non_tocca_i_file_giovani_anche_oltre_il_tetto():
    ora = 1_000_000_000.0
    giorno = 86400.0
    file = [("giovane1", ora - 1 * giorno), ("giovane2", ora - 6 * giorno), ("vecchio1", ora - 30 * giorno), ("vecchio2", ora - 10 * giorno)]
    assert logica.da_potare(file, 1, ora) == ["vecchio1", "vecchio2"]      # i due giovani restano, anche se il tetto e' superato
    assert logica.da_potare(file, 3, ora) == ["vecchio1"]
    assert logica.da_potare(file[:2], 0, ora) == []


async def test_la_scrittura_pota_solo_i_vecchi_con_mtime_finti(tmp_path):
    import os
    import time
    cartella = tmp_path / ".voce"
    cartella.mkdir()
    ora = time.time()
    for i in range(305):
        f = cartella / f"voce-{i:024x}.ogg"
        f.write_bytes(b"OggS")
        eta = 20 if i < 5 else 1  # 5 vecchi, 300 giovani
        os.utime(f, (ora - eta * 86400, ora - eta * 86400))
    radio._scrivi(cartella, "voce-nuovo.ogg", b"OggS")
    restano = {p.name for p in cartella.glob("voce-*.ogg")}
    assert len(restano) == 301 and all(f"voce-{i:024x}.ogg" not in restano for i in range(5))
    assert "voce-nuovo.ogg" in restano and f"voce-{5:024x}.ogg" in restano


async def test_completa_si_ferma_al_tetto_di_sintesi(tmp_path, servizio):
    voce = _voce(tmp_path, budget=0)
    for i in range(100):
        await voce.clip(f"Ora in onda: Brano {i}.")
    assert len(voce.rimasti) == 100
    await voce.completa()
    assert servizio.chiamate == logica.MAX_SINTESI_PER_AVVIO == 40 and len(voce.rimasti) == 60


async def test_un_clip_gia_presente_rinfresca_la_sua_data(tmp_path, servizio):
    import os
    import time
    voce = _voce(tmp_path)
    percorso = await voce.clip("Ora in onda: Alba.")
    file = tmp_path / "locale" / ".voce" / percorso.rsplit("/", 1)[1]
    vecchio = time.time() - 6 * 86400
    os.utime(file, (vecchio, vecchio))
    chiamate = servizio.chiamate
    assert await voce.clip("Ora in onda: Alba.") == percorso and servizio.chiamate == chiamate
    assert file.stat().st_mtime > time.time() - 60
