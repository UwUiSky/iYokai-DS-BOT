"""
tests/test_intrattenimento_lingue.py
====================================
D178 (#180): barzellette, citazioni e curiosità in italiano e inglese; le altre lingue mostrano l'inglese.
Le barzellette basate su giochi di parole italiani non si traducono: l'inglese ha le sue.
"""

import random

import pytest

from core import classic_entertainment_logic as c


def test_italiano_e_inglese_hanno_tutte_le_raccolte():
    assert set(c.JOKES_TEMATICHE_EN) == set(c.JOKES_TEMATICHE)
    assert set(c.FACTS_ANIMALI_EN) == set(c.FACTS_ANIMALI)
    assert len(c.JOKES_EN) >= len(c.JOKES) and len(c.QUOTES_EN) == len(c.QUOTES) and len(c.FACTS_EN) == len(c.FACTS)
    assert all(c.JOKES_TEMATICHE_EN[t] for t in c.JOKES_TEMATICHE_EN) and all(c.FACTS_ANIMALI_EN[t] for t in c.FACTS_ANIMALI_EN)
    assert all("Chuck Norris" in b and len(b) <= 300 for b in c.JOKES_TEMATICHE_EN["chuck"])


@pytest.mark.parametrize("lingua,raccolta", [("it", c.JOKES), ("en-US", c.JOKES_EN), ("ja", c.JOKES_EN), ("zh-CN", c.JOKES_EN), (None, c.JOKES)])
def test_la_barzelletta_segue_la_lingua_con_ripiego_inglese(lingua, raccolta):
    assert c.random_joke(random.Random(1), lingua) in raccolta


def test_citazione_curiosita_e_temi_per_lingua():
    rng = random.Random(2)
    assert c.random_quote(rng, "de") in c.QUOTES_EN and c.random_quote(rng, "it") in c.QUOTES
    assert c.random_fact(rng, "ko") in c.FACTS_EN and c.random_fact(rng, "it") in c.FACTS
    assert c.joke_tematica("papà", rng, "fr") in c.JOKES_TEMATICHE_EN["papà"]
    assert c.joke_tematica("papà", rng, "it") in c.JOKES_TEMATICHE["papà"]
    assert c.fact_animale("gatti", rng, "es-ES") in c.FACTS_ANIMALI_EN["gatti"]
    assert c.fact_animale("cani", rng, "it") in c.FACTS_ANIMALI["cani"]


def test_nessuna_barzelletta_inglese_e_tradotta_parola_per_parola():
    # i giochi di parole italiani (cinghialetto, groviera, bit-uto) non compaiono tradotti
    testo = " ".join(c.JOKES_EN + tuple(b for v in c.JOKES_TEMATICHE_EN.values() for b in v)).lower()
    for spia in ("cinghiale", "groviera", "bit-uto", "boar"):
        assert spia not in testo
