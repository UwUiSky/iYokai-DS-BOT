"""
tests/test_ac_registrazioni.py
==============================
Registrazioni integrali (D164): in partita solo l'impronta SHA-256 di ogni pezzo, richiesta del moderatore o del regolamento, caricamento
confrontato con le impronte, pezzo diverso/mancante/fuori tempo segnalato ai moderatori (mai decisioni automatiche), consenso necessario.
"""

import hashlib
from types import SimpleNamespace

import pytest

from core import ac_registrazioni_servizio as R
from core import iyokai_ac_servizio as S
from core import tornei_punteggi_servizio as T
from core.iyokai_ac_logic import MODULO_REGISTRAZIONE, ErroreAC
from core.repositories.tornei_repo import TorneiRepository

G, ORG, A, B, ESTRANEO = 910, 1, 31, 32, 99


def h(x: str) -> str:
    return hashlib.sha256(x.encode()).hexdigest()


class BotFinto:
    def __init__(self):
        self.mandati = []

    def get_guild(self, _):
        return None

    async def fetch_user(self, uid):
        async def manda(testo, **_):
            self.mandati.append((uid, testo))
        return SimpleNamespace(send=manda)


@pytest.fixture
def repo(clean_db, monkeypatch):
    r = TorneiRepository(pool_provider=lambda: clean_db)
    for modulo in (S, T, R):
        monkeypatch.setattr(modulo, "repo", r)
    monkeypatch.setattr(T, "ascoltatori", [])
    return r


async def _match(repo, consenso=True, turno=1, regola=None):
    t = await S.crea_torneo(G, ORG, "Coppa", "CS2")
    await S.imposta_stato(t["id"], G, "aperto")
    for g in (A, B):
        await S.iscrivi(t["id"], G, g)
        if consenso:
            await S.accetta_consenso(g, t["id"], t["versione_informativa"], False, modulo=MODULO_REGISTRAZIONE, durata_minuti=60)
    if regola:
        await repo.imposta_regola_registrazione(t["id"], regola, 7)
    m = await repo.crea_match_turno(t["id"], "Finale", turno, [A, B])
    await repo.cambia_stato_match(m["id"], "programmato", "in_corso")
    return t, m


_DICHIARATI: dict = {}


def _d(m, n, sha):
    _DICHIARATI[(m["id"], n)] = sha
    return {"match": m["id"], "numero": n, "sha256": sha}


@pytest.fixture(autouse=True)
def _oggetto_come_dichiarato(monkeypatch):
    """Qui si prova il confronto con le impronte di partita: l'oggetto «caricato» ha l'impronta dichiarata (il controllo vero è in test_ac_spazio)."""
    from core import ac_spazio_servizio

    async def finta(match_id, user_id, numero):
        return _DICHIARATI[(match_id, numero)]

    monkeypatch.setattr(ac_spazio_servizio, "verifica_oggetto", finta)


async def test_impronta_solo_in_partita_con_consenso_e_senza_riscritture(repo):
    t, m = await _match(repo)
    assert await R.registra_impronta(A, _d(m, 0, h("a"))) == "nuova"
    assert await R.registra_impronta(A, _d(m, 0, h("a"))) == "uguale"
    with pytest.raises(ErroreAC) as e:
        await R.registra_impronta(A, _d(m, 0, h("b")))
    assert e.value.chiave == "ac_impronta_diversa"
    assert (await repo.impronte(m["id"], A)) == {0: h("a")}
    with pytest.raises(ErroreAC) as e:
        await R.registra_impronta(ESTRANEO, _d(m, 1, h("x")))
    assert e.value.chiave == "ac_match_non_attivo"
    for storto in ({"match": m["id"], "numero": 1, "sha256": "ABC"}, {"match": m["id"], "numero": -1, "sha256": h("q")},
                   {"match": True, "numero": 1, "sha256": h("q")}, {"match": m["id"], "numero": 1, "sha256": h("q").upper()}, "x"):
        with pytest.raises(ErroreAC) as e:
            await R.registra_impronta(A, storto)
        assert e.value.chiave == "ac_impronta_non_valida"
    await repo.cambia_stato_match(m["id"], "in_corso", "chiuso")
    with pytest.raises(ErroreAC):
        await R.registra_impronta(A, _d(m, 2, h("z")))


async def test_senza_consenso_o_dopo_la_revoca_niente_si_salva(repo):
    t, m = await _match(repo, consenso=False)
    with pytest.raises(ErroreAC) as e:
        await R.registra_impronta(A, _d(m, 0, h("a")))
    assert e.value.chiave == "ac_consenso_mancante"
    await S.accetta_consenso(A, t["id"], t["versione_informativa"], False, modulo=MODULO_REGISTRAZIONE, durata_minuti=60)
    await R.registra_impronta(A, _d(m, 0, h("a")))
    await S.revoca_consenso(A, t["id"], MODULO_REGISTRAZIONE)
    with pytest.raises(ErroreAC):
        await R.registra_impronta(A, _d(m, 1, h("b")))
    assert len(await repo.impronte(m["id"], A)) == 1


async def test_solo_i_moderatori_chiedono_e_con_il_motivo(repo):
    t, m = await _match(repo)
    bot = BotFinto()
    for chi in (ESTRANEO, A):  # un giocatore non può chiedere la registrazione dell'avversario
        with pytest.raises(ErroreAC) as e:
            await R.richiedi_registrazione(bot, chi, m["id"], B, "sospetto")
        assert e.value.chiave == "ac_match_sconosciuto"
    with pytest.raises(ErroreAC) as e:
        await R.richiedi_registrazione(bot, ORG, m["id"], B, "  ")
    assert e.value.chiave == "ac_motivo_richiesta_mancante"
    with pytest.raises(ErroreAC) as e:
        await R.richiedi_registrazione(bot, ORG, m["id"], ESTRANEO, "x")
    assert e.value.chiave == "ac_giocatore_non_iscritto"
    r = await R.richiedi_registrazione(bot, ORG, m["id"], B, "sospetto")
    assert r["richiesta_da"] == ORG and r["motivo"] == "sospetto" and r["stato"] == "in_attesa"
    assert (await R.richiedi_registrazione(bot, ORG, m["id"], B, "altro"))["id"] == r["id"]  # una sola richiesta per giocatore
    assert await R.stato_richiesta(m["id"], A) is None  # l'altro giocatore non vede quella di B


async def test_caricamento_che_coincide_chiude_la_richiesta(repo):
    t, m = await _match(repo)
    for n, x in enumerate("abc"):
        await R.registra_impronta(A, _d(m, n, h(x)))
    await R.richiedi_registrazione(BotFinto(), ORG, m["id"], A, "controllo")
    for n, x in enumerate("ab"):
        assert (await R.registra_caricamento(A, _d(m, n, h(x))))[1] == "in_corso"
    st = await R.stato_richiesta(m["id"], A)
    assert st["pezzi_attesi"] == 3 and st["pezzi_caricati"] == 2 and st["pezzi_mancanti"] == [2]
    assert (await R.registra_caricamento(A, _d(m, 2, h("c"))))[1] == "completata"
    assert (await R.stato_richiesta(m["id"], A))["stato"] == "completata"
    with pytest.raises(ErroreAC) as e:
        await R.registra_caricamento(A, _d(m, 2, h("c")))
    assert e.value.chiave == "ac_richiesta_chiusa"


async def test_pezzo_diverso_va_ai_moderatori_che_decidono(repo):
    t, m = await _match(repo)
    await R.registra_impronta(A, _d(m, 0, h("a")))
    bot = BotFinto()
    await R.richiedi_registrazione(bot, ORG, m["id"], A, "controllo")
    r, esito = await R.registra_caricamento(A, _d(m, 0, h("manomesso")))
    assert esito == "diverso"
    assert await R.segnala(bot, r, "diverso") is True
    assert await R.segnala(bot, r, "diverso") is False  # una sola segnalazione
    assert len(bot.mandati) == 1 and bot.mandati[0][0] == ORG and f"<@{A}>" in bot.mandati[0][1]
    st = await R.stato_richiesta(m["id"], A)
    assert st["stato"] == "segnalata" and st["problema"] == "diverso" and st["pezzi_diversi"] == [0]
    assert (await repo.match(m["id"]))["stato"] == "in_corso"  # nessuna conseguenza automatica sul match o sulla persona
    assert await repo.ultimo_consenso(A, t["id"], MODULO_REGISTRAZIONE) is not None


async def test_scadenza_con_pezzi_mancanti_segnala_e_blocca_il_caricamento(repo, clean_db):
    t, m = await _match(repo)
    for n, x in enumerate("ab"):
        await R.registra_impronta(A, _d(m, n, h(x)))
    bot = BotFinto()
    await R.richiedi_registrazione(bot, ORG, m["id"], A, "controllo")
    await R.registra_caricamento(A, _d(m, 0, h("a")))
    assert await R.controlla_scadute(bot) == 0  # non è ancora scaduta
    await clean_db.execute("UPDATE ac_richieste_registrazione SET scade_il = now() - interval '1 minute'")
    with pytest.raises(ErroreAC) as e:
        await R.registra_caricamento(A, _d(m, 1, h("b")))
    assert e.value.chiave == "ac_richiesta_scaduta"
    assert await R.controlla_scadute(bot) == 1
    assert await R.controlla_scadute(bot) == 0
    assert (await R.stato_richiesta(m["id"], A))["problema"] == "scaduta" and len(bot.mandati) == 1


async def test_scadenza_con_tutto_caricato_non_segnala(repo, clean_db):
    t, m = await _match(repo)
    await R.registra_impronta(A, _d(m, 0, h("a")))
    await R.richiedi_registrazione(BotFinto(), ORG, m["id"], A, "controllo")
    await R.registra_caricamento(A, _d(m, 0, h("a")))
    await clean_db.execute("UPDATE ac_richieste_registrazione SET stato = 'in_attesa'")  # come se non fosse stata chiusa
    bot = BotFinto()
    assert await R.controlla_scadute(bot) == 0 and bot.mandati == []


async def test_caricamento_senza_richiesta_o_senza_consenso_rifiutato(repo):
    t, m = await _match(repo)
    await R.registra_impronta(A, _d(m, 0, h("a")))
    with pytest.raises(ErroreAC) as e:
        await R.registra_caricamento(A, _d(m, 0, h("a")))
    assert e.value.chiave == "ac_nessuna_richiesta"
    await R.richiedi_registrazione(BotFinto(), ORG, m["id"], A, "controllo")
    await S.revoca_consenso(A, t["id"], MODULO_REGISTRAZIONE)
    with pytest.raises(ErroreAC) as e:
        await R.registra_caricamento(A, _d(m, 0, h("a")))
    assert e.value.chiave == "ac_consenso_mancante"
    assert await repo.caricamenti((await repo.richiesta_registrazione(m["id"], A))["id"]) == {}


async def test_il_regolamento_chiede_da_solo_a_fine_match(repo):
    t, m = await _match(repo, turno=3, regola=3)
    await S.chiudi_match(m["id"], G)
    assert {(await repo.richiesta_registrazione(m["id"], g))["motivo"] for g in (A, B)} == {"regolamento"}
    assert (await repo.richiesta_registrazione(m["id"], A))["richiesta_da"] is None
    t2, m2 = await _match(repo, turno=2, regola=3)  # turno prima della regola: niente
    await S.chiudi_match(m2["id"], G)
    assert await repo.richiesta_registrazione(m2["id"], A) is None
    t3, m3 = await _match(repo, turno=5)  # nessuna regola: niente
    await S.chiudi_match(m3["id"], G)
    assert await repo.richiesta_registrazione(m3["id"], A) is None


async def test_regola_solo_per_i_moderatori_e_con_valori_validi(repo):
    t, m = await _match(repo)
    bot = BotFinto()
    with pytest.raises(ErroreAC):
        await R.imposta_regola(bot, ESTRANEO, t["id"], 2, 7)
    for da, giorni in ((0, 7), (2, 0), (2, 31), (True, 7), (2, True)):
        with pytest.raises(ErroreAC) as e:
            await R.imposta_regola(bot, ORG, t["id"], da, giorni)
        assert e.value.chiave == "ac_regola_non_valida"
    await R.imposta_regola(bot, ORG, t["id"], 2, 10)
    r = await repo.torneo(t["id"])
    assert (r["registrazione_da_turno"], r["registrazione_giorni"]) == (2, 10)
    await R.imposta_regola(bot, ORG, t["id"], None, 7)
    assert (await repo.torneo(t["id"]))["registrazione_da_turno"] is None


async def test_cancellare_i_miei_dati_toglie_impronte_e_richieste(repo):
    t, m = await _match(repo)
    await R.registra_impronta(A, _d(m, 0, h("a")))
    await R.registra_impronta(B, _d(m, 0, h("b")))
    await R.richiedi_registrazione(BotFinto(), ORG, m["id"], A, "controllo")
    await repo.cancella_dati_ac_persona(A)
    assert await repo.impronte(m["id"], A) == {} and await repo.richiesta_registrazione(m["id"], A) is None
    assert len(await repo.impronte(m["id"], B)) == 1
