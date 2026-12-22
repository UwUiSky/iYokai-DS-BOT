"""
core/tornei/tornei_punteggi_logic.py
====================================
Le regole pure dei punteggi dei tornei (D164): calendario del girone all'italiana, tabellone a eliminazione diretta, classifica
(3 punti la vittoria, 1 il pareggio), controllo dei punteggi dichiarati, controllo dell'indirizzo di uno screenshot e le FONTI UFFICIALI
dei giochi (un'interfaccia per fonte; la prima è lo stato di partita di CS2, che il gioco stesso manda). Mai lettura della memoria del gioco.
Funzioni coperte: SPEC D.17 (#108)
"""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlsplit

FORMATI = ("girone", "eliminazione")
PUNTI_VITTORIA, PUNTI_PAREGGIO = 3, 1
MAX_PUNTEGGIO = 10_000
FONTI = ("ufficiale", "capitano", "moderatori")
_HOST_ALLEGATI = ("cdn.discordapp.com", "media.discordapp.net")


def calendario_girone(giocatori: list[int]) -> list[tuple[int, int, int]]:
    """Girone all'italiana (metodo del cerchio): `(turno, a, b)`, ognuno incontra tutti una volta. Con un numero dispari uno riposa a turno."""
    gioc: list[int | None] = list(dict.fromkeys(giocatori))
    if len(gioc) % 2:
        gioc.append(None)
    n = len(gioc)
    incontri = []
    for turno in range(1, n):
        for i in range(n // 2):
            a, b = gioc[i], gioc[n - 1 - i]
            if a is not None and b is not None:
                incontri.append((turno, a, b))
        gioc = [gioc[0], gioc[-1], *gioc[1:-1]]
    return incontri


def primo_turno_eliminazione(giocatori: list[int]) -> tuple[list[tuple[int, int]], list[int]]:
    """Primo turno a eliminazione diretta nell'ordine dato (testa di serie): `(incontri, passano_di_diritto)`. Chi ha il bye passa al turno dopo."""
    gioc = list(dict.fromkeys(giocatori))
    potenza = 1
    while potenza < len(gioc):
        potenza *= 2
    bye = potenza - len(gioc)
    passano, resto = gioc[:bye], gioc[bye:]
    return [(resto[i], resto[len(resto) - 1 - i]) for i in range(len(resto) // 2)], passano


def turno_successivo(vincitori: list[int]) -> list[tuple[int, int]]:
    """Gli incontri del turno dopo, dalla coppia di vincitori nell'ordine in cui sono usciti. Un dispari lascia l'ultimo passare."""
    return [(vincitori[i], vincitori[i + 1]) for i in range(0, len(vincitori) - 1, 2)]


def punteggi_validi(giocatori: list[int], punteggi: object, *, ammesso_pareggio: bool = True) -> dict[int, int]:
    """Controlla `{id: punti}`: tutti e soli i giocatori del match, interi tra 0 e il tetto. Solleva ValueError senza dettagli personali."""
    if not isinstance(punteggi, dict):
        raise ValueError("punteggi")
    try:
        chiavi = {int(k): v for k, v in punteggi.items()}
    except (TypeError, ValueError):
        raise ValueError("punteggi") from None
    if set(chiavi) != set(giocatori) or any(isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= MAX_PUNTEGGIO for v in chiavi.values()):
        raise ValueError("punteggi")
    if not ammesso_pareggio and len(set(chiavi.values())) < len(chiavi) and len(chiavi) == 2:
        raise ValueError("pareggio")
    return chiavi


def screenshot_valido(url: object) -> str | None:
    """L'indirizzo di un allegato di Discord (https, solo i server degli allegati, senza credenziali), o None."""
    if not isinstance(url, str) or len(url) > 500:
        return None
    parti = urlsplit(url.strip())
    if parti.scheme != "https" or parti.hostname not in _HOST_ALLEGATI or parti.username or parti.password:
        return None
    return url.strip()


@dataclass
class Riga:
    giocatore: int
    giocati: int = 0
    vittorie: int = 0
    pareggi: int = 0
    sconfitte: int = 0
    punti: int = 0
    differenza: int = 0


def classifica(giocatori: list[int], risultati: list[dict[int, int]]) -> list[Riga]:
    """La classifica dai soli risultati confermati o decisi: punti, poi differenza punteggio, poi vittorie, poi l'ordine di iscrizione."""
    righe = {g: Riga(g) for g in giocatori}
    for ris in risultati:
        valori = sorted(ris.values(), reverse=True)
        for g, p in ris.items():
            r = righe.setdefault(g, Riga(g))
            r.giocati += 1
            r.differenza += p - (sum(ris.values()) - p) // max(1, len(ris) - 1)
            if len(valori) > 1 and valori[0] == valori[1] and p == valori[0]:
                r.pareggi, r.punti = r.pareggi + 1, r.punti + PUNTI_PAREGGIO
            elif p == valori[0]:
                r.vittorie, r.punti = r.vittorie + 1, r.punti + PUNTI_VITTORIA
            else:
                r.sconfitte += 1
    ordine = {g: i for i, g in enumerate(giocatori)}
    return sorted(righe.values(), key=lambda r: (-r.punti, -r.differenza, -r.vittorie, ordine.get(r.giocatore, 10**9)))


def vincitore(ris: dict[int, int]) -> int | None:
    """Chi ha più punti, o None se è pareggio."""
    valori = sorted(ris.items(), key=lambda kv: -kv[1])
    return valori[0][0] if len(valori) > 1 and valori[0][1] > valori[1][1] else None


# ---------------------------------------------------------------- fonti ufficiali dei giochi
class FonteUfficiale:
    """Una fonte ufficiale: `leggi(payload, squadre)` -> `{id_giocatore: punti}` a partita finita, oppure None."""

    nome = ""

    def leggi(self, payload: object, squadre: dict[str, int]) -> dict[int, int] | None:  # pragma: no cover - interfaccia
        raise NotImplementedError


class FonteCs2Gsi(FonteUfficiale):
    """
    Counter-Strike 2, Game State Integration: il gioco stesso manda un JSON con `map.phase` e i punti delle due squadre
    (`team_ct.score`, `team_t.score`). Serve sapere chi gioca da quale lato (`squadre = {"ct": id, "t": id}`, dichiarato dai giocatori
    e controllato contro il match): vale solo a partita finita (`gameover`).
    """

    nome = "cs2_gsi"

    def leggi(self, payload: object, squadre: dict[str, int]) -> dict[int, int] | None:
        if not isinstance(payload, dict) or not isinstance(payload.get("map"), dict):
            return None
        mappa = payload["map"]
        if mappa.get("phase") != "gameover":
            return None
        try:
            ct, t = int(mappa["team_ct"]["score"]), int(mappa["team_t"]["score"])
            id_ct, id_t = int(squadre["ct"]), int(squadre["t"])
        except (KeyError, TypeError, ValueError):
            return None
        if id_ct == id_t or not (0 <= ct <= MAX_PUNTEGGIO and 0 <= t <= MAX_PUNTEGGIO):
            return None
        return {id_ct: ct, id_t: t}


FONTI_UFFICIALI: dict[str, FonteUfficiale] = {f.nome: f for f in (FonteCs2Gsi(),)}
