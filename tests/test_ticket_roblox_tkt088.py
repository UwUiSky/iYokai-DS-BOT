"""
tests/test_ticket_roblox_tkt088.py
==================================
TKT-088 (D66, D121): nel ticket, il profilo Roblox di chi lo apre, da Bloxlink (chiave del server, salvata cifrata) e
dall'API pubblica di Roblox. Spento senza la chiave del server. Cache di 24 ore, tempo massimo, su 401/403 l'integrazione
si spegne e si avvisa una volta sola. La chiave non compare mai in chiaro nel database né nei log. Database vero, rete finta.
"""

import asyncio
import json
import logging
from types import SimpleNamespace

import pytest

from core import data_registry
from core import ticket_integrazioni_logic as logica
from core import ticket_integrazioni_servizio as servizio
from core import ticket_roblox as tr
from core.oauth_crypto import generate_key
from core.repositories.ticket_integrazioni_repo import ticket_integrazioni_repo as repo

GUILD = 9100
CHIAVE = "chiave-finta-di-prova-123"


@pytest.fixture
async def conn(clean_db, monkeypatch):
    monkeypatch.setattr(repo, "_pool_provider", lambda: clean_db)
    cifratura = generate_key()
    monkeypatch.setattr(servizio, "config", SimpleNamespace(TICKET_TRASCRIZIONI_KEY=cifratura, OAUTH_ENCRYPTION_KEY=""))
    tr._cache.clear()
    yield SimpleNamespace(pool=clean_db, cifratura=cifratura)
    tr._cache.clear()


def _rete(monkeypatch, bloxlink=None, roblox=None, stato=200, ritardo=0.0):
    """Rete finta: Bloxlink risponde (stato, corpo), Roblox il suo profilo."""
    chiamate = []

    async def con_stato(url, **kw):
        chiamate.append((url, kw))
        if ritardo:
            await asyncio.sleep(ritardo)
        return (stato, json.dumps(bloxlink) if stato == 200 and bloxlink is not None else None)

    async def semplice(url, **kw):
        chiamate.append((url, kw))
        return json.dumps(roblox) if roblox is not None else None

    monkeypatch.setattr(tr.safe_http, "safe_richiesta_con_stato", con_stato)
    monkeypatch.setattr(tr.safe_http, "safe_richiesta", semplice)
    return chiamate


BLOX = {"robloxID": "12345"}
ROBLOX = {"name": "Giocatore_1", "displayName": "Giocatore", "created": "2020-05-01T10:00:00.000Z", "isBanned": False, "id": 12345}


async def test_senza_chiave_del_server_e_spento_e_non_chiama_la_rete(conn, monkeypatch):
    chiamate = _rete(monkeypatch)
    assert await tr.disponibile(GUILD) is False
    assert await tr.profilo(GUILD, 2) is None
    assert chiamate == []


async def test_la_chiave_si_salva_cifrata_e_mai_in_chiaro(conn):
    assert await servizio.imposta(GUILD, f"  {CHIAVE}  ", 77) is servizio.Esito.SALVATA
    riga = await conn.pool.fetchrow("SELECT * FROM ticket_integrazioni WHERE guild_id=$1", GUILD)
    assert CHIAVE not in " ".join(str(v) for v in dict(riga).values())
    assert riga["aggiornata_da"] == 77 and riga["attiva"] is True
    assert await servizio.chiave_attiva(GUILD) == CHIAVE
    # legata al server: la stessa riga copiata su un altro non si apre; con un'altra chiave del .env neppure
    assert logica.apri(riga["cifrato"], GUILD + 1, "bloxlink", conn.cifratura) is None
    assert logica.apri(riga["cifrato"], GUILD, "bloxlink", generate_key()) is None


async def test_chiavi_non_valide_non_si_salvano(conn):
    for cattiva in ("corta", "con spazio dentro 12345", "x" * 201, "chiave-é-non-ascii-12", "tab\tdentro-1234"):
        assert await servizio.imposta(GUILD, cattiva, 1) is servizio.Esito.NON_VALIDA
    assert await servizio.stato(GUILD) == (False, False)


async def test_senza_chiave_per_cifrare_non_si_salva_niente(conn, monkeypatch):
    monkeypatch.setattr(servizio, "config", SimpleNamespace(TICKET_TRASCRIZIONI_KEY="", OAUTH_ENCRYPTION_KEY=""))
    assert await servizio.imposta(GUILD, CHIAVE, 1) is servizio.Esito.SENZA_CIFRATURA
    assert await conn.pool.fetchval("SELECT count(*) FROM ticket_integrazioni") == 0


async def test_campo_vuoto_toglie_la_chiave(conn):
    assert await servizio.imposta(GUILD, "", 1) is servizio.Esito.NIENTE_DA_TOGLIERE
    await servizio.imposta(GUILD, CHIAVE, 1)
    assert await servizio.imposta(GUILD, "   ", 1) is servizio.Esito.TOLTA
    assert await servizio.stato(GUILD) == (False, False)


async def test_profilo_completo_con_chiave_nell_intestazione(conn, monkeypatch):
    await servizio.imposta(GUILD, CHIAVE, 1)
    chiamate = _rete(monkeypatch, BLOX, ROBLOX)
    p = await tr.profilo(GUILD, 20)
    assert p.nome == "Giocatore_1" and p.id == 12345 and p.creato.startswith("2020-05-01")
    assert chiamate[0][0].endswith(f"/guilds/{GUILD}/discord-to-roblox/20")
    assert chiamate[0][1]["headers"]["Authorization"] == CHIAVE
    assert "Authorization" not in (chiamate[1][1].get("headers") or {})  # la chiave va solo a Bloxlink


async def test_cache_di_24_ore_anche_per_chi_non_e_collegato(conn, monkeypatch):
    await servizio.imposta(GUILD, CHIAVE, 1)
    chiamate = _rete(monkeypatch, stato=404)
    assert tr.SECONDI_DI_CACHE == 24 * 3600
    assert await tr.profilo(GUILD, 20) is None
    assert await tr.profilo(GUILD, 20) is None
    assert len(chiamate) == 1


async def test_una_chiave_nuova_non_riusa_le_risposte_della_vecchia(conn, monkeypatch):
    await servizio.imposta(GUILD, CHIAVE, 1)
    chiamate = _rete(monkeypatch, stato=404)
    await tr.profilo(GUILD, 20)
    await servizio.imposta(GUILD, "un-altra-chiave-9876", 1)
    await tr.profilo(GUILD, 20)
    assert len(chiamate) == 2


async def test_chiave_rifiutata_spegne_e_avvisa_una_volta_sola(conn, monkeypatch):
    await servizio.imposta(GUILD, CHIAVE, 1)
    for codice in (401, 403):
        await servizio.imposta(GUILD, CHIAVE, 1)  # la rimette accesa
        _rete(monkeypatch, stato=codice)
        with pytest.raises(tr.ChiaveRifiutata):
            await tr.profilo(GUILD, 20)
        assert await servizio.stato(GUILD) == (True, False)
        assert await tr.disponibile(GUILD) is False
        assert await tr.profilo(GUILD, 21) is None  # spenta: niente rete, niente secondo avviso


async def test_rimettere_la_chiave_riaccende(conn, monkeypatch):
    await servizio.imposta(GUILD, CHIAVE, 1)
    assert await servizio.spegni(GUILD) is True and await servizio.spegni(GUILD) is False
    await servizio.imposta(GUILD, CHIAVE, 1)
    assert await tr.disponibile(GUILD) is True


async def test_errore_di_rete_non_spegne(conn, monkeypatch):
    await servizio.imposta(GUILD, CHIAVE, 1)
    _rete(monkeypatch, stato=500)
    assert await tr.profilo(GUILD, 20) is None
    assert await tr.disponibile(GUILD) is True


async def test_tempo_massimo_non_si_ricorda(conn, monkeypatch):
    await servizio.imposta(GUILD, CHIAVE, 1)
    monkeypatch.setattr(tr, "TEMPO_MASSIMO", 0.05)
    chiamate = _rete(monkeypatch, BLOX, ROBLOX, ritardo=1)
    assert await tr.profilo(GUILD, 20) is None
    assert await tr.profilo(GUILD, 20) is None
    assert len(chiamate) == 2  # riprova: il tempo scaduto non entra nella cache


async def test_la_chiave_non_finisce_nel_log(conn, monkeypatch, caplog):
    await servizio.imposta(GUILD, CHIAVE, 1)

    async def rotta(url, **kw):
        raise RuntimeError(f"fallita con {kw['headers']['Authorization']}")

    monkeypatch.setattr(tr.safe_http, "safe_richiesta_con_stato", rotta)
    with caplog.at_level(logging.DEBUG):
        assert await tr.profilo(GUILD, 20) is None
    assert CHIAVE not in caplog.text and all(CHIAVE not in str(r.exc_info) for r in caplog.records)


async def test_risposte_strane_si_scartano(conn, monkeypatch):
    await servizio.imposta(GUILD, CHIAVE, 1)
    _rete(monkeypatch, {"robloxID": "12; DROP"}, ROBLOX)
    assert await tr.profilo(GUILD, 20) is None
    tr._cache.clear()
    _rete(monkeypatch, BLOX, {"name": "x" * 80, "displayName": "a", "created": "boh"})
    assert await tr.profilo(GUILD, 20) is None


def test_il_campo_per_l_embed_non_pinga_e_ha_tetto():
    p = tr.Profilo(id=1, nome="Nome", nome_visto="@everyone", creato="2020-05-01T10:00:00.000Z", bannato=True)
    testo = tr.come_testo(p)
    assert "@everyone" not in testo.replace("@\u200beveryone", "") and "roblox.com/users/1/profile" in testo
    assert len(testo) <= 1000


def test_la_tabella_e_nel_registro_dei_dati():
    voce = next(t for t in data_registry.REGISTRO if t.nome == "ticket_integrazioni")
    assert voce.colonna_server == "guild_id" and "aggiornata_da" in voce.colonne_attore
