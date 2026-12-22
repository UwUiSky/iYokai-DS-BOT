"""
core/musica/music_queue_logic.py
================================
Logica pura della coda musicale (catalogo MUS, issue #126): chi ha messo
cosa, brano precedente, mescola solo i propri, ordine equo (MUS-037),
cerca (MUS-035), salta per intervallo o utente (MUS-030), pulisci chi
e' uscito (MUS-027).
Nessuna dipendenza da discord.py o wavelink: lavora su liste di titoli e di
id utente. Chi ha richiesto un brano sta in `track.extras.requester_id`
(vedi `requester_of`).
"""

from __future__ import annotations

import random
import unicodedata
from collections import Counter

from core.i18n import t
from core.music_logic import truncate_title

MAX_SHARE_LINES = 5
MAX_HISTORY_SHOWN = 10
MAX_RISULTATI_CERCA = 10


TIPO_ANNUNCIO_VOCE = "voce"      # «Ora in onda: …» detto da Yokai prima del brano (D203)
TIPO_ANNUNCIO_SPONSOR = "sponsor"  # annunci di servizi e sponsor: stesso tipo di elemento, stesse regole (D203, non ancora in uso)
CHIAVE_ANNUNCIO = "annuncio"
CHIAVE_TESTO_ANNUNCIO = "annuncio_testo"
MAX_TESTO_ANNUNCIO = 150


def _extra(track, chiave: str):
    extras = getattr(track, "extras", None)
    if isinstance(extras, dict):
        return extras.get(chiave)
    return getattr(extras, chiave, None)


def e_annuncio(track) -> bool:
    """Vero se l'elemento è un annuncio (D203) e non un brano. Unico punto: conteggi, coda salvata, cronologia, salti."""
    return bool(_extra(track, CHIAVE_ANNUNCIO))


def tipo_annuncio(track) -> str | None:
    valore = _extra(track, CHIAVE_ANNUNCIO)
    return valore if isinstance(valore, str) and valore else None


def testo_annuncio(track) -> str:
    """Il testo da mostrare al posto del titolo del file (che è un nome tecnico)."""
    valore = _extra(track, CHIAVE_TESTO_ANNUNCIO)
    return truncate_title(valore, MAX_TESTO_ANNUNCIO) if isinstance(valore, str) else ""


def segna_annuncio(track, testo: str, tipo: str = TIPO_ANNUNCIO_VOCE):
    """Segna la traccia come annuncio (non come brano). Restituisce la stessa traccia."""
    track.extras = {CHIAVE_ANNUNCIO: tipo, CHIAVE_TESTO_ANNUNCIO: testo}
    return track


def senza_annunci(tracce) -> list:
    """Solo i brani: toglie gli annunci da una lista di tracce."""
    return [t for t in tracce if not e_annuncio(t)]


def corrente_reale(player):
    """Il brano in corso, o None se in corso c'è un annuncio."""
    corrente = getattr(player, "current", None)
    return None if e_annuncio(corrente) else corrente


def requester_of(track) -> int | None:
    """L'id di chi ha messo il brano in coda; None se non si sa (radio, vecchie code)."""
    extras = getattr(track, "extras", None)
    if isinstance(extras, dict):
        valore = extras.get("requester_id")
    else:
        valore = getattr(extras, "requester_id", None)
    return valore if isinstance(valore, int) else None


def share_by_user(richiedenti: list[int | None]) -> list[tuple[int, int, int]]:
    """
    (id utente, brani, percentuale intera) dal più al meno presente. I
    brani senza richiedente noto non contano nella lista ma restano nel
    totale della percentuale.
    """
    totale = len(richiedenti)
    if totale == 0:
        return []
    conteggi = Counter(r for r in richiedenti if r is not None)
    righe = [(uid, n, round(100 * n / totale)) for uid, n in conteggi.items()]
    return sorted(righe, key=lambda r: (-r[1], r[0]))


def format_share(righe: list[tuple[int, int, int]], max_chars: int = 1024, lingua: str = "it") -> str:
    """Testo per un campo di embed (1024): al massimo 5 utenti, sempre entro il limite."""
    testo = "\n".join(
        t("music_quota_riga_uno" if n == 1 else "music_quota_riga_piu", lingua, uid=uid, n=n, pct=pct)
        for uid, n, pct in righe[:MAX_SHARE_LINES]
    )
    return truncate_title(testo, max_chars)


def previous_track_position(lunghezza_storico: int, c_e_un_corrente: bool = True) -> int | None:
    """
    L'indice nello storico del brano da riprendere. Con un brano in corso, lo
    storico lo contiene (wavelink lo aggiunge quando parte): il precedente e' il
    penultimo. A coda finita (nessun brano in corso) l'ultimo dello storico e' il
    brano appena finito: e' quello che si riprende. None se non c'e'.
    """
    if c_e_un_corrente:
        return lunghezza_storico - 2 if lunghezza_storico >= 2 else None
    return lunghezza_storico - 1 if lunghezza_storico >= 1 else None


def own_shuffle_order(
    richiedenti: list[int | None], user_id: int, rng: random.Random | None = None
) -> list[int]:
    """
    Nuovo ordine (indici della coda attuale) in cui SOLO i brani di
    `user_id` si scambiano di posto tra loro: gli altri restano dove sono.
    Con almeno due brani suoi l'ordine cambia sempre.
    """
    rng = rng or random
    suoi = [i for i, r in enumerate(richiedenti) if r == user_id]
    mescolati = suoi[:]
    rng.shuffle(mescolati)
    if mescolati == suoi:  # il sorteggio ha ridato l'ordine di prima: si sposta tutto di un posto
        mescolati = suoi[1:] + suoi[:1]
    ordine = list(range(len(richiedenti)))
    for posto, scelto in zip(suoi, mescolati):
        ordine[posto] = scelto
    return ordine


def fair_order(richiedenti: list[int | None]) -> list[int]:
    """
    Ordine «equo» (indici della coda attuale): a giro tra gli utenti, un
    brano a testa. Dentro ogni utente l'ordine dei brani resta; gli utenti
    vanno nell'ordine della loro prima comparsa. I brani senza richiedente
    (None) contano come un utente a parte.
    """
    per_utente: dict[int | None, list[int]] = {}
    for indice, richiedente in enumerate(richiedenti):
        per_utente.setdefault(richiedente, []).append(indice)
    code = list(per_utente.values())
    ordine: list[int] = []
    for giro in range(max((len(c) for c in code), default=0)):
        ordine.extend(c[giro] for c in code if giro < len(c))
    return ordine


def _per_ricerca(testo: str) -> str:
    """Minuscole, senza accenti, spazi singoli. Tiene ogni alfabeto (giapponese, cirillico, coreano)."""
    scomposto = unicodedata.normalize("NFKD", testo or "")
    senza_accenti = "".join(c for c in scomposto if not unicodedata.combining(c))
    return " ".join(unicodedata.normalize("NFC", senza_accenti).casefold().split())


def find_in_queue(titoli: list[str], testo: str, limite: int = MAX_RISULTATI_CERCA) -> list[tuple[int, str]]:
    """(posizione da 1, titolo) dei brani il cui titolo contiene il testo, senza maiuscole e accenti."""
    cercato = _per_ricerca(testo)
    if not cercato:
        return []
    trovati = [(n, t) for n, t in enumerate(titoli, start=1) if cercato in _per_ricerca(t)]
    return trovati[:limite]


def indici_da_saltare(
    richiedenti: list[int | None], da: int | None = None, a: int | None = None, utente_id: int | None = None
) -> list[int]:
    """
    Indici da togliere dalla coda: posizioni da 1, estremi inclusi, tagliati alla
    lunghezza; e/o i brani di `utente_id`. Con tutti e due i criteri servono entrambi.
    Senza nessun criterio non si toglie niente.
    """
    if da is None and a is None and utente_id is None:
        return []
    primo = 1 if da is None else max(1, da)
    ultimo = len(richiedenti) if a is None else min(a, len(richiedenti))
    return [
        i
        for i, r in enumerate(richiedenti)
        if primo <= i + 1 <= ultimo and (utente_id is None or r == utente_id)
    ]


def indici_di_assenti(richiedenti: list[int | None], presenti: set[int]) -> list[int]:
    """I brani di chi non e' tra i presenti. Quelli senza richiedente non si toccano."""
    return [i for i, r in enumerate(richiedenti) if r is not None and r not in presenti]


MAX_BYTE_FILE_CODA = 1_000_000  # MUS-043: molto sotto il limite degli allegati di Discord


def _riga_pulita(testo: str, massimo: int = 200) -> str:
    return " ".join((testo or "").split())[:massimo]


def coda_come_testo(attuale: tuple[str, str, str] | None, coda: list[tuple[str, str, str]], lingua: str = "it") -> str:
    """
    MUS-043: la coda come testo semplice, un brano per riga (titolo, autore, indirizzo). `attuale` e ogni voce sono
    (titolo, autore, indirizzo). Gli indirizzi che non cominciano con http(s) non entrano; i titoli su una riga sola.
    Niente nomi di chi ha chiesto i brani (dati personali). Si ferma prima di `MAX_BYTE_FILE_CODA`.
    """
    def pezzi(voce: tuple[str, str, str]) -> list[str]:
        titolo, autore, indirizzo = voce
        valori = [_riga_pulita(titolo) or t("music_file_coda_senza_titolo", lingua), _riga_pulita(autore, 100)]
        if (indirizzo or "").lower().startswith(("http://", "https://")) and len(indirizzo) <= 500 and " " not in indirizzo:
            valori.append(indirizzo)
        return [v for v in valori if v]

    if attuale is None and not coda:
        return t("music_coda_vuota_riga", lingua) + "\n"
    righe: list[str] = []
    if attuale is not None:
        righe.append(t("music_file_coda_in_riproduzione", lingua, voce=" — ".join(pezzi(attuale))))
    for numero, voce in enumerate(coda, start=1):
        righe.append(f"{numero}. " + " — ".join(pezzi(voce)))
    testo, usati = [], 0
    for riga in righe:
        usati += len(riga.encode()) + 1
        if usati > MAX_BYTE_FILE_CODA:
            testo.append("… (elenco tagliato)")
            break
        testo.append(riga)
    return "\n".join(testo) + "\n"
