"""
core/comandi/parole_scritte.py
==============================
Le parole che un'opzione di testo capisce («lun», «cuori», «nessuno»…), in tutte le lingue del bot (#186).
Dipende da: core/base/i18n.py (testi `parola_<gruppo>_<parola italiana>` di `testi.json`)

Discord mostra tradotte le descrizioni delle opzioni: chi legge «mon-fri» deve poterlo scrivere. Il bot dentro usa sempre la
parola italiana: qui si passa da quella scritta, in qualunque lingua, a quella italiana, e al contrario per i messaggi.
Un testo può avere più forme separate da «|»: la prima è quella che si mostra. Maiuscole e accenti non contano.
"""

from __future__ import annotations

import re
import unicodedata
from functools import lru_cache

from core.i18n import LINGUE, t

GIORNI = ("lun", "mar", "mer", "gio", "ven", "sab", "dom")
GRUPPI: dict[str, tuple[str, ...]] = {
    "togli": ("nessuno", "togli", "predefinito", "base", "tutti"),
    "giorno": (*GIORNI, "ogni_giorno"),
    "carta": ("rosso", "nero", "cuori", "quadri", "fiori", "picche"),
    "permesso": ("allegati", "link", "reazioni", "emoji", "vocali"),
    "riga": ("monete", "banca", "animali", "partner", "prestigio", "amici"),
}
_TORNA_NORMALE = frozenset({"base", "predefinito"})  # la stessa cosa: molte lingue hanno una parola sola
_SEGNI = str.maketrans({"、": ",", "，": ",", "・": ",", "；": ";", "–": "-", "—": "-", "〜": "-", "～": "-", "：": ":"})


def pulisci(testo: str) -> str:
    """Minuscole, senza accenti, con i segni asiatici (、；：) uguali ai nostri."""
    aperto = unicodedata.normalize("NFKD", (testo or "").translate(_SEGNI).casefold())
    senza = "".join(c for c in aperto if not unicodedata.combining(c))
    return " ".join(unicodedata.normalize("NFKC", senza).split())


@lru_cache(maxsize=None)
def _forme(gruppo: str) -> dict[str, str]:
    """{parola pulita, in ogni lingua: parola italiana}. L'italiano entra per primo e vince."""
    fuori: dict[str, str] = {}
    for lingua in LINGUE:
        for italiana in GRUPPI[gruppo]:
            for forma in t(f"parola_{gruppo}_{italiana}", lingua).split("|"):
                fuori.setdefault(pulisci(forma), italiana)
    return fuori


def italiana(gruppo: str, testo: str) -> str | None:
    """La parola italiana del gruppo che corrisponde a quella scritta in una lingua qualunque; None se non è nota."""
    return _forme(gruppo).get(pulisci(testo).strip(" ."))


def nella_lingua(gruppo: str, parola: str, lingua: str) -> str:
    """Come si mostra la parola italiana a chi legge in `lingua`."""
    return t(f"parola_{gruppo}_{parola}", lingua).split("|")[0]


def e_parola(testo: str | None, *parole: str) -> bool:
    """Vero se il testo è una delle parole che tolgono una scelta («nessuno», «togli», «predefinito», «base», «tutti»)."""
    scritta = italiana("togli", testo or "")
    return scritta in parole or (scritta in _TORNA_NORMALE and not _TORNA_NORMALE.isdisjoint(parole))


def elenco(gruppo: str, testo: str) -> tuple[list[str], str | None]:
    """
    Più parole separate da virgole o spazi -> (parole italiane senza doppioni, prima parola sconosciuta).
    Un pezzo tra virgole si prova prima intero: «pièces jointes» è una parola sola.
    """
    trovate: list[str] = []
    for pezzo in pulisci(testo).split(","):
        intera = italiana(gruppo, pezzo)
        for parola in [intera] if intera else pezzo.split():
            nota = intera or italiana(gruppo, parola)
            if nota is None:
                return trovate, parola
            if nota not in trovate:
                trovate.append(nota)
    return trovate, None


def traduci_giorni(testo: str, lingua: str) -> str:
    """Un orario con i giorni in italiano («lun-ven 09:00-18:00») scritto con i giorni della lingua di chi legge."""
    return re.sub(rf"\b({'|'.join(GIORNI)})\b", lambda m: nella_lingua("giorno", m.group(1), lingua), testo)
