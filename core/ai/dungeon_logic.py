"""
core/ai/dungeon_logic.py
========================
Regole del dungeon di gruppo, senza Discord e senza database: classi per tema,
probabilità di riuscita secondo classi e livelli di chi vota, conteggio dei
voti, lettura e controllo delle storie scritte dall'AI (albero di stanze),
storia pronta per quando l'AI è ferma (testi in 10 lingue, D175).
Funzioni coperte: SPEC §25.53–§25.55, §25.99 (AI-R-058..060, AI-R-106)
"""

from __future__ import annotations

import random
import re
from collections import Counter
from dataclasses import dataclass, field

from core.ai_testi_logic import estrai_json
from core.i18n import t

PROVE = ("forza", "astuzia", "magia")
MAX_NODI = 12
MAX_SCELTE = 3
MAX_TESTO_NODO = 700
MAX_TESTO_SCELTA = 80
SECONDI_LOBBY = 60
SECONDI_VOTO = 90
MAX_STANZE = 8  # tetto alla lunghezza di una partita
_ID = re.compile(r"^[a-z0-9_]{1,24}$")

CLASSI: dict[str, tuple[tuple[str, str], ...]] = {
    "yokai": (("Samurai", "forza"), ("Ninja", "astuzia"), ("Miko", "magia")),
    "fantasy": (("Guerriero", "forza"), ("Ladro", "astuzia"), ("Mago", "magia")),
    "cyberpunk": (("Soldato", "forza"), ("Hacker", "astuzia"), ("Tecnomante", "magia")),
    "horror": (("Cacciatore", "forza"), ("Esploratore", "astuzia"), ("Medium", "magia")),
    "spazio": (("Marine", "forza"), ("Pilota", "astuzia"), ("Scienziato", "magia")),
    "pirati": (("Spadaccino", "forza"), ("Navigatore", "astuzia"), ("Cantastorie", "magia")),
}


def classi_del_tema(tema: str | None) -> tuple[tuple[str, str], ...]:
    return CLASSI.get(tema or "", CLASSI["yokai"])


def _tradotto(chiave: str, lingua: str | None, ripiego: str) -> str:
    testo = t(chiave, lingua)
    return ripiego if testo == chiave else testo


def nome_classe(classe: str, lingua: str | None = None) -> str:
    """Il nome della classe nella lingua; nel database resta il nome italiano. Un nome ignoto si mostra com'è."""
    return _tradotto(f"dungeon_classe_{classe.lower()}", lingua, classe)


def nome_prova(prova: str, lingua: str | None = None) -> str:
    return _tradotto(f"dungeon_prova_{prova}", lingua, prova)


def prova_della_classe(tema: str | None, classe: str) -> str | None:
    return next((p for nome, p in classi_del_tema(tema) if nome == classe), None)


def probabilita_successo(prova: str, difficolta: int, giocatori: list[tuple[str | None, int]]) -> float:
    """
    La riuscita dipende da chi sta giocando adesso (AI-R-060): `giocatori` sono (prova della classe, livello).
    Chi ha la classe adatta pesa di più; i livelli alti pesano di più; la difficoltà (1-5) abbassa.
    """
    difficolta = max(1, min(5, difficolta))
    pesi = [(p, 1 + max(0, lv) / 20) for p, lv in giocatori]
    totale = sum(w for _, w in pesi)
    adatti = sum(w for p, w in pesi if p == prova)
    quota = adatti / totale if totale else 0.0
    livello_medio = (sum(lv for _, lv in giocatori) / len(giocatori)) if giocatori else 0
    prob = 0.75 - 0.1 * difficolta + 0.35 * quota + min(0.1, livello_medio / 300)
    return max(0.1, min(0.95, prob))


def riesce(prob: float, rng: random.Random | None = None) -> bool:
    return (rng or random).random() < prob


def scelta_vincente(voti: dict[int, int], numero_scelte: int, rng: random.Random | None = None) -> int:
    """La scelta più votata; a pari voti o senza voti decide la sorte tra quelle in testa (o tra tutte)."""
    rng = rng or random
    validi = [v for v in voti.values() if 0 <= v < numero_scelte]
    if not validi:
        return rng.randrange(numero_scelte)
    conta = Counter(validi)
    massimo = max(conta.values())
    return rng.choice(sorted(i for i, n in conta.items() if n == massimo))


# ---------------------------------------------------------------- storie
@dataclass(frozen=True)
class Scelta:
    testo: str
    prova: str
    difficolta: int
    successo: str
    fallimento: str


@dataclass(frozen=True)
class Nodo:
    id: str
    testo: str
    finale: bool = False
    esito: str = "neutro"
    scelte: tuple[Scelta, ...] = ()


@dataclass(frozen=True)
class Storia:
    titolo: str
    inizio: str
    nodi: tuple[Nodo, ...]

    def nodo(self, id_nodo: str) -> Nodo | None:
        return next((n for n in self.nodi if n.id == id_nodo), None)

    def rami_mancanti(self) -> list[str]:
        """Gli id a cui puntano le scelte ma che non hanno ancora una stanza: l'AI scrive solo questi."""
        presenti = {n.id for n in self.nodi}
        mancanti: list[str] = []
        for n in self.nodi:
            for s in n.scelte:
                for dest in (s.successo, s.fallimento):
                    if dest not in presenti and dest not in mancanti:
                        mancanti.append(dest)
        return mancanti


def _pulisci(testo, massimo: int) -> str:
    return re.sub(r"[`<>@]|https?://\S+", "", str(testo or "")).strip()[:massimo]


def _id(valore, predefinito: str = "") -> str:
    pulito = re.sub(r"[^a-z0-9_]+", "_", str(valore or "").strip().lower()).strip("_")[:24]
    return pulito if _ID.match(pulito) else predefinito


def _leggi_scelta(grezza, id_padre: str, indice: int) -> Scelta | None:
    if not isinstance(grezza, dict):
        return None
    testo = _pulisci(grezza.get("testo"), MAX_TESTO_SCELTA)
    if not testo:
        return None
    prova = str(grezza.get("prova") or "").lower()
    if prova not in PROVE:
        prova = PROVE[indice % len(PROVE)]
    try:
        difficolta = max(1, min(5, int(grezza.get("difficolta") or 2)))
    except (TypeError, ValueError):
        difficolta = 2
    succ = _id(grezza.get("successo"), f"{id_padre}_{indice}s")
    fall = _id(grezza.get("fallimento"), f"{id_padre}_{indice}f")
    return Scelta(testo, prova, difficolta, succ, fall)


def leggi_nodo(grezzo, id_forzato: str | None = None) -> Nodo | None:
    if not isinstance(grezzo, dict):
        return None
    id_nodo = id_forzato or _id(grezzo.get("id"))
    testo = _pulisci(grezzo.get("testo"), MAX_TESTO_NODO)
    if not id_nodo or not testo:
        return None
    esito = str(grezzo.get("esito") or "neutro").lower()
    if esito not in ("vittoria", "sconfitta", "neutro"):
        esito = "neutro"
    scelte_grezze = grezzo.get("scelte") if isinstance(grezzo.get("scelte"), list) else []
    scelte = tuple(s for s in (_leggi_scelta(g, id_nodo, i) for i, g in enumerate(scelte_grezze[:MAX_SCELTE])) if s)
    finale = bool(grezzo.get("finale")) or len(scelte) < 2  # una stanza senza scelte vere chiude la storia
    return Nodo(id_nodo, testo, finale, esito if finale else "neutro", () if finale else scelte)


def leggi_storia(testo: str) -> Storia | None:
    """Storia dell'AI resa sicura: al massimo 12 stanze, 3 scelte per stanza, testi puliti, almeno un finale."""
    dati = estrai_json(testo)
    if not dati or not isinstance(dati.get("nodi"), list):
        return None
    titolo = _pulisci(dati.get("titolo"), 80) or "Dungeon senza nome"
    nodi: list[Nodo] = []
    for g in dati["nodi"][:MAX_NODI]:
        n = leggi_nodo(g)
        if n is not None and all(n.id != x.id for x in nodi):
            nodi.append(n)
    inizio = _id(dati.get("inizio"), nodi[0].id if nodi else "")
    if not nodi or all(n.id != inizio for n in nodi) or not any(n.finale for n in nodi):
        return None
    return Storia(titolo, inizio, tuple(nodi))


def istruzioni_storia(tema_testo: str) -> str:
    return (
        "Write a branching group dungeon, consistent with the setting"
        + (f" ({tema_testo})" if tema_testo else "")
        + ". Reply ONLY with JSON: "
        '{"titolo": "...", "inizio": "id", "nodi": [{"id": "a_z_0_9", "testo": "max 500 characters", '
        '"finale": false, "esito": "vittoria|sconfitta|neutro", "scelte": [{"testo": "max 70 characters", '
        '"prova": "forza|astuzia|magia", "difficolta": 1-5, "successo": "id", "fallimento": "id"}]}]}. '
        f"At most {MAX_NODI} rooms, 2 to 3 choices in every room that is not an ending, at least one winning ending and one losing ending, "
        "every choice leads to rooms that exist. Do not mention real people or users. "
        "In the JSON, \"vittoria\" means victory, \"sconfitta\" defeat, \"neutro\" neutral; \"forza\" is strength, \"astuzia\" cunning, \"magia\" magic."
    )


def istruzioni_nodo(tema_testo: str, cronologia: list[str]) -> str:
    cammino = " -> ".join(cronologia[-6:]) or "start"
    return (
        "Continue a group dungeon by writing the next room"
        + (f" (setting: {tema_testo})" if tema_testo else "")
        + f". Path so far: {cammino}. Reply ONLY with JSON: "
        '{"testo": "max 500 characters", "finale": false, "esito": "vittoria|sconfitta|neutro", '
        '"scelte": [{"testo": "max 70 characters", "prova": "forza|astuzia|magia", "difficolta": 1-5}]}. '
        "2 to 3 choices if it is not an ending. Do not mention real people or users."
    )


def nodo_finale_locale(id_nodo: str, esito: str = "neutro", lingua: str | None = None) -> Nodo:
    return Nodo(id_nodo, t(f"dungeon_finale_{esito}", lingua), True, esito)


def storia_pronta(tema: str | None, lingua: str | None = None) -> Storia:
    """La storia per quando l'AI è ferma e la libreria è vuota: stessa trama, ambientata nel tema, nella lingua data."""
    luogo = t(f"dungeon_luogo_{tema if tema in CLASSI else 'yokai'}", lingua)
    S = Scelta

    def s(chiave: str) -> str:
        return t(f"dungeon_pronta_s_{chiave}", lingua)

    return Storia(
        t("dungeon_pronta_titolo", lingua), "inizio",
        (
            Nodo("inizio", t("dungeon_pronta_inizio", lingua, luogo=luogo),
                 scelte=(S(s("forzare_porta"), "forza", 2, "porta", "trappola"), S(s("seguire_luce"), "astuzia", 2, "luce", "trappola"),
                         S(s("leggere_segni"), "magia", 2, "luce", "trappola"))),
            Nodo("porta", t("dungeon_pronta_porta", lingua),
                 scelte=(S(s("affrontarlo"), "forza", 3, "vittoria", "sconfitta"), S(s("aggirarlo"), "astuzia", 3, "vittoria", "sconfitta"),
                         S(s("spezzare"), "magia", 3, "vittoria", "sconfitta"))),
            Nodo("luce", t("dungeon_pronta_luce", lingua),
                 scelte=(S(s("aprire"), "forza", 2, "vittoria", "trappola"), S(s("disinnescare"), "magia", 3, "vittoria", "trappola"))),
            Nodo("trappola", t("dungeon_pronta_trappola", lingua),
                 scelte=(S(s("arrampicarsi"), "forza", 3, "luce", "sconfitta"), S(s("passaggio"), "astuzia", 3, "porta", "sconfitta"))),
            Nodo("vittoria", t("dungeon_pronta_vittoria", lingua, luogo=luogo), True, "vittoria"),
            Nodo("sconfitta", t("dungeon_pronta_sconfitta", lingua, luogo=luogo), True, "sconfitta"),
        ),
    )


def riassunto_per_storia(cronologia: list[str]) -> str:
    return " -> ".join(cronologia[-8:])


@dataclass
class StatoVoto:
    """Fotografia dei voti di una stanza, per l'aggiornamento del messaggio."""

    scelte: tuple[str, ...]
    voti: dict[int, int] = field(default_factory=dict)

    def conteggio(self) -> list[int]:
        return [sum(1 for v in self.voti.values() if v == i) for i in range(len(self.scelte))]
