"""
tests/test_desktop_repo.py
==========================
SPEC D.1, D.5-D.7, D.9 (#108): token (solo impronta), avvisi, eventi e azioni su PostgreSQL vero.
"""

from tests.support import desktop_aiuti as _aiuti
import pytest

from core.repositories.desktop_repo import DesktopRepository, PreferenzeDesktop


@pytest.fixture
def repo(clean_db):
    return DesktopRepository(pool_provider=lambda: clean_db)


async def test_token_si_riconosce_si_sostituisce_si_revoca(repo):
    await repo.imposta_token(5, "a" * 64)
    assert await _aiuti.utente_del_token(repo, "a" * 64) == 5 and await repo.collegato(5)
    await repo.imposta_token(5, "b" * 64)
    assert await _aiuti.utente_del_token(repo, "a" * 64) is None and await _aiuti.utente_del_token(repo, "b" * 64) == 5
    assert await repo.revoca_token(5) and not await repo.revoca_token(5)
    assert await _aiuti.utente_del_token(repo, "b" * 64) is None and not await repo.collegato(5)


async def test_avvisi_spenti_di_base_poi_acceso_con_parole(repo):
    assert await repo.preferenze(5) == PreferenzeDesktop()
    assert await repo.utenti_con_avvisi() == {}
    await repo.imposta_parole(5, ["ciao"])
    assert await repo.utenti_con_avvisi() == {}  # le parole da sole non accendono nulla
    await repo.imposta_token(5, "a" * 64)
    await repo.imposta_token(6, "b" * 64)
    await repo.imposta_menzioni(5, True)
    await repo.imposta_menzioni(6, True)
    assert await repo.utenti_con_avvisi() == {5: ["ciao"], 6: []}
    assert await repo.preferenze(5) == PreferenzeDesktop(True, ("ciao",))
    await repo.imposta_menzioni(5, False)
    assert await repo.utenti_con_avvisi() == {6: []}
    await repo.revoca_token(6)
    assert await repo.utenti_con_avvisi() == {}  # scollegato: nessun testo di altri si salva più per lui


async def test_eventi_dopo_id_filtro_e_tetto(repo):
    for n in range(5):
        await repo.aggiungi_evento(5, "menzione" if n % 2 == 0 else "parola", message_id=n, testo=f"t{n}", massimo=3)
    await repo.aggiungi_evento(6, "menzione", message_id=99)
    tutti = await repo.eventi(5)
    assert [e["message_id"] for e in tutti] == [2, 3, 4]  # al massimo 3: i più vecchi spariscono
    assert [e["message_id"] for e in await repo.eventi(5, dopo=tutti[0]["id"])] == [3, 4]
    assert [e["message_id"] for e in await repo.eventi(5, tipo="parola")] == [3]
    assert [e["message_id"] for e in await repo.eventi(5, limite=1)] == [4]
    assert [e["message_id"] for e in await repo.eventi(6)] == [99]


async def test_azioni_per_server_e_per_utente(repo):
    await repo.registra_azione(5, 100, "blocca_canale", "x" * 400, "ok")
    await repo.registra_azione(6, 100, "timeout", "u", "ok")
    await repo.registra_azione(5, 200, "annuncio", "", "rifiutata")
    assert [a["azione"] for a in await repo.azioni_server(100)] == ["timeout", "blocca_canale"]
    assert len((await repo.azioni_server(100))[1]["dettaglio"]) == 300
    assert [a["guild_id"] for a in await repo.azioni_utente(5)] == [200, 100]


# ---------------------------------------------------------------- DK0: dispositivi, ambiti, scadenza, accoppiamento
async def test_piu_dispositivi_ognuno_con_nome_e_ambiti(repo):
    uno = await _aiuti.aggiungi_dispositivo(repo, 5, "a" * 64, "PC di casa")
    due = await _aiuti.aggiungi_dispositivo(repo, 5, "b" * 64, "Portatile", ("base", "staff"))
    assert uno != due
    riga = await repo.token_valido("b" * 64)
    assert riga["user_id"] == 5 and riga["id"] == due and list(riga["ambiti"]) == ["base", "staff"]
    assert list((await repo.token_valido("a" * 64))["ambiti"]) == ["base"]
    assert [(d["nome"]) for d in await repo.dispositivi(5)] == ["PC di casa", "Portatile"]
    assert not await repo.revoca_dispositivo(6, uno)  # di un'altra persona: no
    assert await repo.revoca_dispositivo(5, uno) and await _aiuti.utente_del_token(repo, "a" * 64) is None
    assert await _aiuti.utente_del_token(repo, "b" * 64) == 5
    assert await repo.imposta_ambiti(5, due, ("base",)) and list((await repo.token_valido("b" * 64))["ambiti"]) == ["base"]
    assert not await repo.imposta_ambiti(6, due, ("base", "staff"))


async def test_al_massimo_due_dispositivi_a_piattaforma_e_quelli_scaduti_non_contano(repo, clean_db):
    for n in range(2):  # il limite di base per piattaforma (D179)
        assert await _aiuti.aggiungi_dispositivo(repo, 5, f"{n:064x}", f"D{n}") is not None
    assert await _aiuti.aggiungi_dispositivo(repo, 5, "f" * 64, "Sesto") is None
    assert await repo.imposta_token(5, "e" * 64, "Nuovo") is None  # il collegamento a mano non scavalca il tetto
    await clean_db.execute("UPDATE desktop_tokens SET scade_il = now() - interval '1 day' WHERE nome = 'D0'")
    assert await _aiuti.aggiungi_dispositivo(repo, 5, "f" * 64, "Sesto") is not None
    assert await _aiuti.aggiungi_dispositivo(repo, 6, "d" * 64, "Altro") is not None  # il tetto è per persona


async def test_il_collegamento_a_mano_sostituisce_il_dispositivo_con_lo_stesso_nome(repo):
    await _aiuti.aggiungi_dispositivo(repo, 5, "a" * 64, "Altro")
    await repo.imposta_token(5, "b" * 64)
    await repo.imposta_token(5, "c" * 64)
    assert await _aiuti.utente_del_token(repo, "b" * 64) is None and await _aiuti.utente_del_token(repo, "c" * 64) == 5
    assert await _aiuti.utente_del_token(repo, "a" * 64) == 5  # l'altro dispositivo resta


async def test_scade_dopo_90_giorni_senza_uso_e_ogni_uso_la_sposta(repo, clean_db):
    await _aiuti.aggiungi_dispositivo(repo, 5, "a" * 64)
    await clean_db.execute("UPDATE desktop_tokens SET scade_il = now() + interval '1 day', last_used_at = now() - interval '1 hour'")
    assert await _aiuti.utente_del_token(repo, "a" * 64) == 5
    giorni = await clean_db.fetchval("SELECT extract(day FROM scade_il - now()) FROM desktop_tokens")
    assert giorni >= 89  # usato: ricomincia da 90 giorni
    await clean_db.execute("UPDATE desktop_tokens SET scade_il = now() - interval '1 second'")
    assert await _aiuti.utente_del_token(repo, "a" * 64) is None
    scaduto = await clean_db.fetchval("SELECT scade_il FROM desktop_tokens")
    assert await _aiuti.utente_del_token(repo, "a" * 64) is None
    assert scaduto == await clean_db.fetchval("SELECT scade_il FROM desktop_tokens")  # un token scaduto non risorge usandolo


async def test_la_migrazione_lascia_i_token_vecchi_con_solo_l_ambito_base(clean_db):
    colonne = {r["column_name"]: r for r in await clean_db.fetch(
        "SELECT column_name, column_default FROM information_schema.columns WHERE table_name = 'desktop_tokens'")}
    assert {"id", "nome", "ambiti", "scade_il"} <= set(colonne)
    assert "base" in colonne["ambiti"]["column_default"] and "staff" not in colonne["ambiti"]["column_default"]
    assert await clean_db.fetchval("SELECT count(*) FROM pg_constraint WHERE conrelid = 'desktop_tokens'::regclass AND contype = 'p'") == 1


async def test_accoppiamento_scrive_una_volta_e_si_ritira_una_volta(repo):
    assert await repo.crea_accoppiamento("id1", "c1", "a" * 64, "PC")
    assert not await repo.crea_accoppiamento("id2", "c1", "b" * 64, "PC")  # stesso codice: se ne prova un altro
    assert await repo.ritira_accoppiamento("id1") is None  # nessuno l'ha ancora collegato
    assert (await repo.stato_accoppiamento("id1"))["user_id"] is None
    assert await repo.completa_accoppiamento(5, "c1") == ("ok", "PC", await repo._pool.fetchval("SELECT id FROM desktop_tokens"))
    assert (await repo.ritira_accoppiamento("id1"))["user_id"] == 5
    assert await repo.ritira_accoppiamento("id1") is None and await repo.stato_accoppiamento("id1") is None
    assert await _aiuti.utente_del_token(repo, "a" * 64) == 5


async def test_i_accoppiamenti_scaduti_si_ripuliscono_alla_prossima_richiesta(repo, clean_db):
    await repo.crea_accoppiamento("vecchio", "c1", "a" * 64, "PC")
    await clean_db.execute("UPDATE desktop_accoppiamenti SET scade_il = now() - interval '1 minute'")
    assert await clean_db.fetchval("SELECT count(*) FROM desktop_accoppiamenti WHERE scade_il > now()") == 0
    await repo.crea_accoppiamento("nuovo", "c2", "b" * 64, "PC")
    assert [r["id"] for r in await clean_db.fetch("SELECT id FROM desktop_accoppiamenti")] == ["nuovo"]
