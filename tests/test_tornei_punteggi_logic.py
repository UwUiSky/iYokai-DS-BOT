"""
tests/test_tornei_punteggi_logic.py
===================================
Punteggi dei tornei (D164): girone all'italiana, eliminazione diretta, classifica, controllo dei punteggi e degli screenshot, fonte
ufficiale di CS2 (solo a partita finita, solo con le squadre dichiarate).
"""

import itertools

import pytest

from core import tornei_punteggi_logic as P


@pytest.mark.parametrize("n", [2, 3, 4, 5, 8])
def test_il_girone_fa_incontrare_tutti_una_volta_sola_e_nessuno_gioca_due_volte_nello_stesso_turno(n):
    gioc = list(range(1, n + 1))
    cal = P.calendario_girone(gioc)
    assert {frozenset((a, b)) for _, a, b in cal} == {frozenset(c) for c in itertools.combinations(gioc, 2)}
    assert len(cal) == n * (n - 1) // 2
    for turno in {t for t, _, _ in cal}:
        visti = [g for t, a, b in cal if t == turno for g in (a, b)]
        assert len(visti) == len(set(visti))


def test_eliminazione_con_bye_e_turno_dopo():
    incontri, passano = P.primo_turno_eliminazione([1, 2, 3, 4, 5])
    assert passano == [1, 2, 3] and incontri == [(4, 5)]
    assert P.primo_turno_eliminazione([1, 2, 3, 4]) == ([(1, 4), (2, 3)], [])
    assert P.turno_successivo([1, 2, 3]) == [(1, 2)]


def test_classifica_punti_differenza_e_ordine():
    righe = P.classifica([1, 2, 3], [{1: 3, 2: 1}, {2: 2, 3: 2}, {1: 5, 3: 0}])
    assert [(r.giocatore, r.punti) for r in righe] == [(1, 6), (2, 1), (3, 1)] and righe[0].differenza == 7
    assert (righe[1].pareggi, righe[1].sconfitte) == (1, 1)
    assert [r.giocatore for r in P.classifica([7, 8], [])] == [7, 8]  # senza risultati: ordine di iscrizione


def test_punteggi_validi():
    assert P.punteggi_validi([1, 2], {"1": 3, "2": 1}) == {1: 3, 2: 1}
    for storto in ({"1": 3}, {"1": 3, "2": -1}, {"1": 3, "2": True}, {"1": 3, "3": 1}, {"x": 1, "2": 1}, [1, 2], {"1": 3, "2": 10**6}):
        with pytest.raises(ValueError):
            P.punteggi_validi([1, 2], storto)
    with pytest.raises(ValueError):
        P.punteggi_validi([1, 2], {"1": 2, "2": 2}, ammesso_pareggio=False)


def test_screenshot_solo_allegati_di_discord():
    ok = "https://cdn.discordapp.com/attachments/1/2/foto.png?ex=1"
    assert P.screenshot_valido(ok) == ok and P.screenshot_valido("https://media.discordapp.net/a.png")
    for no in ("http://cdn.discordapp.com/a.png", "https://evil.example/a.png", "https://u:p@cdn.discordapp.com/a.png", "javascript:x", 5, "x" * 600):
        assert P.screenshot_valido(no) is None


def test_la_fonte_cs2_vale_solo_a_partita_finita_e_con_le_squadre():
    f = P.FONTI_UFFICIALI["cs2_gsi"]
    fine = {"map": {"phase": "gameover", "team_ct": {"score": 13}, "team_t": {"score": 7}}}
    assert f.leggi(fine, {"ct": 1, "t": 2}) == {1: 13, 2: 7}
    assert f.leggi({"map": {**fine["map"], "phase": "live"}}, {"ct": 1, "t": 2}) is None
    assert f.leggi(fine, {"ct": 1}) is None and f.leggi(fine, {"ct": 1, "t": 1}) is None
    assert f.leggi("x", {"ct": 1, "t": 2}) is None and f.leggi({"map": {"phase": "gameover"}}, {"ct": 1, "t": 2}) is None


def test_vincitore():
    assert P.vincitore({1: 3, 2: 1}) == 1 and P.vincitore({1: 2, 2: 2}) is None
