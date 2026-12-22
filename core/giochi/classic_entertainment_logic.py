"""
core/giochi/classic_entertainment_logic.py
==========================================
Logica pura di "altri comandi di intrattenimento classici" (SPEC.md
§16.8): barzelletta, citazione, curiosità casuali. Liste curate a
mano, incorporate qui — nessuna chiamata di rete per questi tre
comandi: a differenza di §16.4 (comandi animal, che hanno bisogno di
immagini vere da un'API) e §16.9 (ricerca immagini), qui il
contenuto è testuale e non ha bisogno di essere "fresco" ogni volta,
quindi una lista locale è la scelta più semplice che funzioni davvero
senza dipendenze esterne o chiavi API. Italiano e inglese (D178): le altre lingue mostrano l'inglese.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

JOKES = (
    "Perché i programmatori confondono Halloween e Natale? Perché OCT 31 == DEC 25.",
    "Un byte entra in un bar. Il barista gli chiede: \"Tutto bene?\" — \"Un po' bit-uto.\"",
    "Ci sono 10 tipi di persone al mondo: chi capisce il binario e chi no.",
    "Perché gli sviluppatori preferiscono la modalità scura? Perché la luce attira i bug.",
    "Un SQL entra in un bar, vede due tavoli e chiede: \"Posso fare un JOIN?\"",
    "Ho scritto un programma che conta all'infinito. Sto ancora aspettando i risultati.",
    "\"Funziona sul mio computer\" — ultime parole famose prima del deploy in produzione.",
)

QUOTES = (
    "\"La semplicità è la sofisticazione suprema.\" — Leonardo da Vinci",
    "\"Il futuro appartiene a chi crede nella bellezza dei propri sogni.\" — Eleanor Roosevelt",
    "\"Non è la specie più forte a sopravvivere, ma quella più adattabile.\" — Charles Darwin",
    "\"Ciò che non ci uccide ci rende più forti.\" — Friedrich Nietzsche",
    "\"L'unico modo per fare un ottimo lavoro è amare quello che fai.\" — Steve Jobs",
    "\"La vita è quello che ci accade mentre siamo occupati a fare altri progetti.\" — John Lennon",
)

FACTS = (
    "Il miele non scade mai, se conservato correttamente: sono stati trovati vasetti di miele "
    "commestibile nelle tombe egizie.",
    "Un fulmine è più caldo della superficie del Sole per una frazione di secondo.",
    "I polpi hanno tre cuori e il sangue blu.",
    "Le impronte digitali dei koala sono così simili a quelle umane che possono contaminare "
    "una scena del crimine.",
    "Venere è il pianeta più caldo del sistema solare, non Mercurio, nonostante sia più lontano "
    "dal Sole.",
    "Un giorno su Venere (una rotazione completa) dura più di un anno venusiano.",
)


JOKES_TEMATICHE = {
    "papà": (
        "Come si chiama un cinghiale che fa la dieta? Un cinghialetto light.",
        "Cosa fa un orologio in una stanza buia? Fa tic tac al buio.",
        "Perché il pomodoro non riesce a dormire? Perché ha la salsa che gli gira in testa.",
        "Sai qual è il colmo per un elettricista? Non fare mai una scintilla di simpatia.",
        "Qual è il formaggio più dispettoso? Il dispetto-lino... ehm, il groviera che ti fa i buchi.",
    ),
    "videogiochi": (
        "Perché il giocatore ha portato una scala? Per raggiungere il livello successivo.",
        "Il boss finale ha chiesto un incontro: voleva solo parlare dei vostri ultimi 40 tentativi.",
        "Ho provato a nascondermi nel gioco, ma il minimap mi ha tradito.",
        "Quanti giocatori servono per cambiare una lampadina? Nessuno, la skill è in cooldown.",
        "Ho salvato il mondo cinquanta volte. Il mio frigo, però, è ancora vuoto.",
    ),
    "informatica": JOKES,
}

# Barzellette su Chuck Norris: elenco nostro in italiano (nessun servizio esterno), in data/barzellette_chuck.json.
with open(Path(__file__).resolve().parent.parent.parent / "data" / "barzellette_chuck.json", encoding="utf-8") as _file:
    JOKES_TEMATICHE["chuck"] = tuple(json.load(_file))

FACTS_ANIMALI = {
    "gatti": (
        "I gatti dormono in media dalle 12 alle 16 ore al giorno.",
        "Il fusare di un gatto vibra a una frequenza che si pensa favorisca il rilassamento.",
        "I gatti non sentono il sapore dolce: manca loro il recettore.",
        "Ogni naso di gatto ha un disegno unico, come un'impronta digitale.",
    ),
    "cani": (
        "L'olfatto di un cane è decine di migliaia di volte più sensibile di quello umano.",
        "Anche i cani, come noi, hanno impronte uniche: quella del naso.",
        "I cuccioli nascono sordi e aprono gli occhi dopo circa due settimane.",
        "Il Basenji è chiamato \"cane che non abbaia\": emette suoni simili a una risata.",
    ),
}


# ---------------------------------------------------------------- inglese (D178)
# Italiano e inglese per tutte; le altre lingue mostrano l'inglese. Le barzellette con giochi di parole italiani
# non si traducono: l'inglese ha le sue.
JOKES_EN = (
    "Why do programmers confuse Halloween and Christmas? Because OCT 31 == DEC 25.",
    "A byte walks into a bar. The bartender asks, \"Everything okay?\" \"I'm feeling a bit off.\"",
    "There are 10 types of people in the world: those who understand binary and those who don't.",
    "Why do developers prefer dark mode? Because light attracts bugs.",
    "A SQL query walks into a bar, sees two tables and asks, \"Can I join you?\"",
    "I wrote a program that counts to infinity. I'm still waiting for the results.",
    "\"It works on my machine\" - famous last words before the production deploy.",
)

QUOTES_EN = (
    "\"Simplicity is the ultimate sophistication.\" - Leonardo da Vinci",
    "\"The future belongs to those who believe in the beauty of their dreams.\" - Eleanor Roosevelt",
    "\"It is not the strongest species that survives, but the one most adaptable to change.\" - Charles Darwin",
    "\"That which does not kill us makes us stronger.\" - Friedrich Nietzsche",
    "\"The only way to do great work is to love what you do.\" - Steve Jobs",
    "\"Life is what happens to you while you're busy making other plans.\" - John Lennon",
)

FACTS_EN = (
    "Honey never spoils if stored properly: edible jars of honey have been found in Egyptian tombs.",
    "For a fraction of a second, a bolt of lightning is hotter than the surface of the Sun.",
    "Octopuses have three hearts and blue blood.",
    "Koala fingerprints are so similar to human ones that they can contaminate a crime scene.",
    "Venus is the hottest planet in the solar system, not Mercury, even though it is farther from the Sun.",
    "A day on Venus (one full rotation) lasts longer than a Venusian year.",
)

JOKES_TEMATICHE_EN = {
    "papà": (
        "I only know 25 letters of the alphabet. I don't know y.",
        "What do you call a fake noodle? An impasta.",
        "Why don't eggs tell jokes? They'd crack each other up.",
        "I used to hate facial hair, but then it grew on me.",
        "Why did the scarecrow win an award? He was outstanding in his field.",
    ),
    "videogiochi": (
        "Why did the gamer bring a ladder? To reach the next level.",
        "The final boss asked for a meeting: he only wanted to talk about your last 40 attempts.",
        "I tried to hide in the game, but the minimap gave me away.",
        "How many gamers does it take to change a light bulb? None, the skill is on cooldown.",
        "I have saved the world fifty times. My fridge, though, is still empty.",
    ),
    "informatica": JOKES_EN,
    "chuck": (
        "Chuck Norris counted to infinity. Twice.",
        "When Chuck Norris dives into a pool, the pool gets wet.",
        "Chuck Norris doesn't sleep: he waits for sleep to work up the courage.",
        "The dark is afraid of Chuck Norris, which is why he never turns on the light.",
        "Chuck Norris can win a game of Monopoly without leaving Go.",
        "Chuck Norris once stared at a clock until it apologized for being late.",
        "Chuck Norris doesn't read books. He stares them down until he gets the information he wants.",
        "Chuck Norris's calendar goes straight from March 31st to April 2nd. Nobody fools Chuck Norris.",
        "Chuck Norris can slam a revolving door.",
        "Chuck Norris doesn't use a password. The computer just knows better than to ask.",
    ),
}

FACTS_ANIMALI_EN = {
    "gatti": (
        "Cats sleep on average 12 to 16 hours a day.",
        "A cat's purr vibrates at a frequency believed to promote relaxation.",
        "Cats cannot taste sweetness: they lack the receptor.",
        "Every cat's nose has a unique pattern, like a fingerprint.",
    ),
    "cani": (
        "A dog's sense of smell is tens of thousands of times more sensitive than a human's.",
        "Dogs have unique prints too, just like us: the nose print.",
        "Puppies are born deaf and open their eyes after about two weeks.",
        "The Basenji is called the \"barkless dog\": it makes sounds similar to laughter.",
    ),
}


def _italiano(lingua: str | None) -> bool:
    """Italiano per l'italiano (e senza lingua); ogni altra lingua mostra l'inglese finché non ha le sue raccolte."""
    return not lingua or lingua == "it"


def random_joke(rng: random.Random, lingua: str | None = None) -> str:
    return rng.choice(JOKES if _italiano(lingua) else JOKES_EN)


def random_quote(rng: random.Random, lingua: str | None = None) -> str:
    return rng.choice(QUOTES if _italiano(lingua) else QUOTES_EN)


def random_fact(rng: random.Random, lingua: str | None = None) -> str:
    return rng.choice(FACTS if _italiano(lingua) else FACTS_EN)


def joke_tematica(tema: str, rng: random.Random, lingua: str | None = None) -> str:
    return rng.choice((JOKES_TEMATICHE if _italiano(lingua) else JOKES_TEMATICHE_EN)[tema])


def fact_animale(animale: str, rng: random.Random, lingua: str | None = None) -> str:
    return rng.choice((FACTS_ANIMALI if _italiano(lingua) else FACTS_ANIMALI_EN)[animale])
