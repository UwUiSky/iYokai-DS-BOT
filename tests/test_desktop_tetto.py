"""
tests/test_desktop_tetto.py
===========================
D179 (#181): al massimo 2 dispositivi Windows e 2 Android per persona. Il terzo di una piattaforma si rifiuta con l'elenco
e il modo di toglierne uno; il Desktop lo sa e lo dice. Il limite della licenza vale per piattaforma (di base 2).
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

import cogs.user_app.desktop as dc
from core import desktop_licenze as dlic
from core import desktop_logic as dl
from core.repositories.desktop_repo import DesktopRepository
from tests.support import desktop_aiuti as _aiuti
from tests.support.discord_fakes import fake_interaction, fake_member
from tests.test_desktop_api import ME, _auth, mondo  # noqa: F401 - `mondo` è una fixture
from tests.test_desktop_dispositivi_api import _avvia


@pytest.fixture
def repo(clean_db):
    return DesktopRepository(pool_provider=lambda: clean_db)


def test_le_piattaforme_sono_due_e_il_tetto_e_due():
    assert dl.PIATTAFORME == ("windows", "android") and dl.MAX_DISPOSITIVI == 2
    assert dl.piattaforma_valida("android") == "android" and dl.piattaforma_valida(None) == "windows"
    assert dl.piattaforma_valida("ios") is None and dl.piattaforma_valida(5) is None


async def test_due_windows_e_due_android_il_terzo_di_una_piattaforma_no(repo):
    for n in range(2):
        assert await _aiuti.aggiungi_dispositivo(repo, 5, f"{n:064x}", f"Win{n}") is not None
    assert await _aiuti.aggiungi_dispositivo(repo, 5, "f" * 64, "Win3") is None
    for n in range(2):  # gli Android non sono toccati dai Windows
        assert await _aiuti.aggiungi_dispositivo(repo, 5, f"{n + 10:064x}", f"Tel{n}", piattaforma="android") is not None
    assert await _aiuti.aggiungi_dispositivo(repo, 5, "e" * 64, "Tel3", piattaforma="android") is None
    assert await repo.imposta_token(5, "d" * 64, "A mano") is None  # il collegamento a mano è Windows
    assert [d["piattaforma"] for d in await repo.dispositivi(5)] == ["windows", "windows", "android", "android"]
    assert await _aiuti.aggiungi_dispositivo(repo, 6, "c" * 64, "Altra persona") is not None  # il tetto è per persona


async def test_il_limite_della_licenza_vale_per_piattaforma(repo):
    await repo.imposta_licenza(5, 1, max_dispositivi=3)
    for n in range(3):
        assert await _aiuti.aggiungi_dispositivo(repo, 5, f"{n:064x}", f"Win{n}") is not None
    assert await _aiuti.aggiungi_dispositivo(repo, 5, "f" * 64, "Win4") is None
    assert await _aiuti.aggiungi_dispositivo(repo, 5, "e" * 64, "Tel", piattaforma="android") is not None


async def test_la_licenza_di_base_dice_due(repo, monkeypatch):
    monkeypatch.setattr(dlic, "desktop_repo", repo)
    assert (await dlic.applica("stato", 5, 1))["max_dispositivi"] == 2


async def test_il_terzo_accoppiamento_lascia_il_codice_valido_e_segna_troppi(repo):
    for n in range(2):
        await _aiuti.aggiungi_dispositivo(repo, 5, f"{n:064x}", f"Win{n}")
    assert await repo.crea_accoppiamento("id1", "c1", "a" * 64, "Terzo")
    assert (await repo.completa_accoppiamento(5, "c1"))[0] == "troppi"
    assert (await repo.stato_accoppiamento("id1"))["esito"] == "troppi"
    # un Android nuovo con lo stesso account entra: conta solo la sua piattaforma
    assert await repo.crea_accoppiamento("id2", "c2", "b" * 64, "Telefono", piattaforma="android")
    assert (await repo.completa_accoppiamento(5, "c2"))[0] == "ok"
    # tolto un Windows, il codice di prima vale ancora e l'avviso sparisce con la riga
    assert await repo.revoca_dispositivo(5, (await repo.dispositivi(5))[0]["id"])
    assert (await repo.completa_accoppiamento(5, "c1"))[0] == "ok"
    assert [d["piattaforma"] for d in await repo.dispositivi(5)] == ["windows", "android", "windows"]


async def test_api_accoppia_con_piattaforma_e_dice_troppi_al_programma(mondo):
    r = await mondo.client.post("/api/desktop/accoppia", json={"impronta": "a" * 64, "nome": "Tel", "piattaforma": "ios"})
    assert r.status == 400 and (await r.json())["errore"] == "dati_non_validi"
    await _aiuti.aggiungi_dispositivo(mondo.repo, ME, "b" * 64, "Altro PC")  # con quello della fixture sono 2 Windows
    token, r = await _avvia(mondo, nome="Terzo")
    dati = await r.json()
    codice = dl.impronta_codice(dl.normalizza_codice(dati["codice"]))
    assert (await mondo.repo.completa_accoppiamento(ME, codice))[0] == "troppi"
    r = await mondo.client.get("/api/desktop/accoppia/" + dati["id"])
    assert await r.json() == {"stato": "in_attesa", "avviso": "troppi_dispositivi", "piattaforma": "windows"}
    # il telefono è un'altra piattaforma: passa
    r = await mondo.client.post("/api/desktop/accoppia", json={"impronta": "c" * 64, "nome": "Tel", "piattaforma": "android"})
    codice = dl.impronta_codice(dl.normalizza_codice((await r.json())["codice"]))
    assert (await mondo.repo.completa_accoppiamento(ME, codice))[0] == "ok"
    elenco = (await (await mondo.client.get("/api/desktop/dispositivi", headers=_auth(mondo))).json())["dispositivi"]
    assert [d["piattaforma"] for d in elenco] == ["windows", "windows", "android"]


# ---------------------------------------------------------------- il messaggio su Discord
@pytest.fixture
def cog(monkeypatch, clean_db):
    from core.web_panel_logic import LimiteFrequenza

    r = DesktopRepository(pool_provider=lambda: clean_db)
    monkeypatch.setattr(dc, "desktop_repo", r)
    monkeypatch.setattr(dc, "avvisa_nuovo_dispositivo", AsyncMock(return_value=True))
    monkeypatch.setattr(dc, "_LIMITE_CODICI", LimiteFrequenza(5, 60))
    c = dc.DesktopCog(MagicMock())
    c.repo = r
    return c


def _i(user_id=7):
    return fake_interaction(user=fake_member(user_id=user_id))


async def test_il_terzo_dispositivo_mostra_l_elenco_e_come_toglierne_uno(cog):
    await _aiuti.aggiungi_dispositivo(cog.repo, 7, "a" * 64, "PC di casa")
    await _aiuti.aggiungi_dispositivo(cog.repo, 7, "b" * 64, "Portatile")
    await _aiuti.aggiungi_dispositivo(cog.repo, 7, "c" * 64, "Telefono mio", piattaforma="android")
    i = _i()
    await cog.collega.callback(cog, i, "", "Terzo PC")
    testo = i.response.send_message.await_args.args[0]
    assert "PC di casa" in testo and "Portatile" in testo and "Telefono mio" not in testo
    assert "2" in testo and "Windows" in testo
    assert "/desktop dispositivi" in testo and "Desktop" in testo  # Discord e programma
    assert i.response.send_message.await_args.kwargs["allowed_mentions"].everyone is False
    assert len(await cog.repo.dispositivi(7)) == 3


async def test_il_codice_breve_al_terzo_dispositivo_mostra_l_elenco(cog):
    await _aiuti.aggiungi_dispositivo(cog.repo, 7, "a" * 64, "PC di casa")
    await _aiuti.aggiungi_dispositivo(cog.repo, 7, "b" * 64, "Portatile")
    assert await cog.repo.crea_accoppiamento("id", dl.impronta_codice("ABCDEF"), "d" * 64, "Terzo PC")
    i = _i()
    await cog.collega.callback(cog, i, "ABC-DEF")
    i2 = _i()
    await i.response.send_message.await_args.kwargs["view"]._conferma(i2)
    testo = i2.response.edit_message.await_args.kwargs["content"]
    assert "PC di casa" in testo and "Portatile" in testo and "/desktop dispositivi" in testo


# ---------------------------------------------------------------- il programma Desktop
def test_il_testo_del_tetto_pieno_c_e_in_ogni_lingua_del_programma():
    import json
    from pathlib import Path

    cartella = Path(__file__).parent.parent / "desktop" / "iyokai_desktop" / "lingue"
    for file in cartella.glob("*.json"):
        testi = json.loads(file.read_text(encoding="utf-8"))
        assert "desktop dispositivi" in testi["coll_troppi"], file.name
