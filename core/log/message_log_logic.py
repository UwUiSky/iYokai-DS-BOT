"""
core/log/message_log_logic.py
=============================
Prepara il testo dei log dei messaggi: tagli ai limiti di Discord,
regole su cosa ignorare, riepilogo di una cancellazione in blocco,
archivio di un canale in file sotto i 10 MiB con i messaggi cancellati
di recente (tenuti solo in memoria, svuotati per autore dalla richiesta
privacy NF-04). Solo stringhe e numeri, niente discord.py.
Funzioni coperte: SPEC §8.16 (NF-02), §8.18 (LOG-004, LOG-027, LOG-030), §18.6
"""

from __future__ import annotations

import functools
import time
from collections.abc import Iterable
from dataclasses import dataclass, field

import discord.utils
from core.regex_utente import compila

from core.allegati_tipo_logic import nome_pulito
from core.i18n import t
from core.testo_limiti import CAMPO_MAX, tronca

# LIM-55: un allegato deve restare sotto i 10 MiB. Si lascia margine.
FILE_MAX_BYTE = 8 * 1024 * 1024
RIGA_BLOCCO_MAX = 500

GENERI_IGNORA = ("canale", "utente", "prefisso", "ruolo", "regex")
PREFISSO_MAX = 20
IGNORATI_MAX_PER_SERVER = 200

# LOG-024: un'espressione regolare scritta da un amministratore gira su OGNI messaggio.
# Si usa RE2 (google-re2): tempo lineare, nessun backtracking.
REGEX_MAX_LUNGHEZZA = 100
REGEX_MAX_PER_SERVER = 5
REGEX_TESTO_MAX = 500


def senza_accento_grave(testo: str) -> str:
    """Un blocco di codice si chiude con tre accenti gravi: meglio neutralizzarli."""
    return testo.replace("```", "'''")


@dataclass(frozen=True)
class Ignorati:
    canali: frozenset[int] = field(default_factory=frozenset)
    utenti: frozenset[int] = field(default_factory=frozenset)
    prefissi: tuple[str, ...] = ()
    ruoli: frozenset[int] = field(default_factory=frozenset)
    regex: tuple[str, ...] = ()


def regex_non_valida(schema: str, lingua: str = "it") -> str | None:
    """
    None se lo schema si può usare nel log, altrimenti il motivo (per chi lo ha scritto).
    Il motore è RE2 (tempo lineare, nessun backtracking): riferimenti all'indietro e
    lookaround non esistono e uno schema non può rallentare il bot, qualunque sia.
    """
    if not schema or len(schema) > REGEX_MAX_LUNGHEZZA:
        return t("log_msg_regex_lunghezza", lingua, massimo=REGEX_MAX_LUNGHEZZA)
    try:
        _compila(schema)
    except Exception as errore:  # noqa: BLE001 - re2.error non è una classe esportata in modo stabile
        dettaglio = str(errore).strip("b'\" ")
        return t("log_msg_regex_non_ammessa", lingua, dettaglio=dettaglio[:80])
    return None


@functools.lru_cache(maxsize=256)
def _compila(schema: str):
    return compila("(?i)" + schema)


def corrisponde_regex(schemi: tuple[str, ...], testo: str) -> bool:
    """True se il testo (tagliato a 500 caratteri) corrisponde a uno degli schemi."""
    taglio = testo[:REGEX_TESTO_MAX]
    for schema in schemi:
        try:
            compilata = _compila(schema)
        except Exception:  # noqa: BLE001 - riga vecchia o rovinata: si salta
            continue
        if compilata.search(taglio):
            return True
    return False


def da_ignorare(
    ignorati: Ignorati,
    *,
    channel_id: int,
    author_id: int | None,
    testo: str | None,
    category_id: int | None = None,
    thread_parent_id: int | None = None,
    ruoli_autore: Iterable[int] = (),
) -> bool:
    """True se il messaggio non va nel log (canale, categoria, thread, utente, ruolo, prefisso, regex)."""
    if channel_id in ignorati.canali:
        return True
    if category_id is not None and category_id in ignorati.canali:
        return True
    if thread_parent_id is not None and thread_parent_id in ignorati.canali:
        return True
    if author_id is not None and author_id in ignorati.utenti:
        return True
    if ignorati.ruoli and not ignorati.ruoli.isdisjoint(ruoli_autore):
        return True
    if testo and any(testo.startswith(p) for p in ignorati.prefissi):
        return True
    if testo and ignorati.regex and corrisponde_regex(ignorati.regex, testo):
        return True
    return False


def evento_ignorato(
    ignorati: Ignorati,
    *,
    channel_ids: Iterable[int | None] = (),
    user_id: int | None = None,
    ruoli: Iterable[int] = (),
) -> bool:
    """
    True se un evento dei log (voce, canali, thread, membri) riguarda un canale,
    una categoria, un utente o un ruolo ignorati. Prefissi e testi valgono solo
    per i messaggi. SPEC §18.6.
    """
    if ignorati.canali and any(c in ignorati.canali for c in channel_ids if c is not None):
        return True
    if user_id is not None and user_id in ignorati.utenti:
        return True
    return bool(ignorati.ruoli) and not ignorati.ruoli.isdisjoint(ruoli)


def normalizza_prefisso(prefisso: str) -> str | None:
    """Il prefisso senza spazi ai bordi; None se vuoto o troppo lungo."""
    pulito = prefisso.strip()
    if not pulito or len(pulito) > PREFISSO_MAX:
        return None
    return pulito


def testo_allegati(nomi: list[str]) -> str:
    """Elenco dei nomi dei file allegati, entro un campo di embed."""
    if not nomi:
        return ""
    nomi_puliti = [nome_pulito(n).replace("`", "'") for n in nomi]  # D74: niente inversioni di testo
    return tronca(", ".join(f"`{n}`" for n in nomi_puliti), CAMPO_MAX)


EMBED_MAX_LOG = 5  # LOG-004: al massimo 5 embed di un messaggio nel log
EMBED_RIGA_MAX = 200


def testo_embed(embeds: Iterable[tuple[str | None, str | None]]) -> str:
    """
    LOG-004: titolo e descrizione degli embed di un messaggio cancellato, per un campo di embed.
    Solo testo: niente link, immagini o miniature; markdown e menzioni neutralizzati, ogni riga tagliata.
    """
    righe = []
    for titolo, descrizione in list(embeds)[:EMBED_MAX_LOG]:
        parti = [p for p in (titolo, descrizione) if p]
        if not parti:
            continue
        testo = " — ".join(senza_accento_grave(" ".join(p.split())).replace("](", "] (") for p in parti)
        testo = discord.utils.escape_markdown(discord.utils.escape_mentions(tronca(testo, EMBED_RIGA_MAX)))
        righe.append(f"• {testo}")
    return tronca("\n".join(righe), CAMPO_MAX)


@dataclass(frozen=True)
class MessaggioArchiviato:
    message_id: int
    author_id: int | None
    author_nome: str
    testo: str
    quando: str  # già formattato (UTC ISO breve)


def riga_blocco(m: MessaggioArchiviato, massimo: int = RIGA_BLOCCO_MAX, lingua: str = "it") -> str:
    testo = tronca(m.testo.replace("\n", " ⏎ "), massimo) or t("log_msg_senza_testo_riga", lingua)
    autore = f"{m.author_nome} ({m.author_id})" if m.author_id else t("log_msg_autore_sconosciuto", lingua)
    return f"[{m.quando}] {autore} #{m.message_id}: {testo}"


def file_blocco(messaggi: list[MessaggioArchiviato], non_in_cache: int, lingua: str = "it") -> bytes:
    """
    Testo del file allegato a una cancellazione in blocco, sotto FILE_MAX_BYTE.
    Se non c'è posto per tutte le righe, ci si ferma e lo si scrive in fondo.
    """
    intestazione = t("log_msg_blocco_intestazione", lingua, totale=len(messaggi) + non_in_cache, in_memoria=len(messaggi)) + "\n\n"
    corpo: list[str] = []
    usati = len(intestazione.encode("utf-8"))
    omessi = 0
    for m in sorted(messaggi, key=lambda x: x.message_id):
        riga = riga_blocco(m, RIGA_BLOCCO_MAX, lingua) + "\n"
        peso = len(riga.encode("utf-8"))
        if usati + peso > FILE_MAX_BYTE - 200:
            omessi += 1
            continue
        usati += peso
        corpo.append(riga)
    coda = "\n" + t("log_msg_blocco_omesse", lingua, omessi=omessi) + "\n" if omessi else ""
    return (intestazione + "".join(corpo) + coda).encode("utf-8")


def riepilogo_blocco(totale: int, in_memoria: int, channel_id: int, lingua: str = "it") -> str:
    if in_memoria < totale:
        return t("log_msg_blocco_riepilogo_persi", lingua, totale=totale, canale=channel_id, persi=totale - in_memoria)
    return t("log_msg_blocco_riepilogo", lingua, totale=totale, canale=channel_id)


def scegli_bersaglio(
    channel_id: int | None,
    user_id: int | None,
    prefisso: str | None,
    role_id: int | None = None,
    regex: str | None = None,
    lingua: str = "it",
) -> tuple[str, str] | str:
    """
    Da cosa ha scelto chi usa /admin-log ignora ricava (genere, valore). Se la scelta
    non va bene restituisce il messaggio da mostrare.
    """
    scelti = [x for x in (channel_id, user_id, prefisso, role_id, regex) if x is not None]
    if len(scelti) != 1:
        return t("log_msg_una_sola_cosa", lingua)
    if channel_id is not None:
        return ("canale", str(channel_id))
    if user_id is not None:
        return ("utente", str(user_id))
    if role_id is not None:
        return ("ruolo", str(role_id))
    if regex is not None:
        motivo = regex_non_valida(regex, lingua)
        return motivo if motivo else ("regex", regex)
    pulito = normalizza_prefisso(prefisso or "")
    if pulito is None:
        return t("log_msg_prefisso_lunghezza", lingua, massimo=PREFISSO_MAX)
    return ("prefisso", pulito)


def testo_elenco_ignorati(ig: Ignorati, lingua: str = "it") -> str:
    if not (ig.canali or ig.utenti or ig.prefissi or ig.ruoli or ig.regex):
        return t("log_msg_ignora_niente", lingua)
    righe = []
    if ig.canali:
        righe.append(f"**{t('log_msg_el_canali', lingua)}**: " + ", ".join(f"<#{c}>" for c in sorted(ig.canali)))
    if ig.utenti:
        righe.append(f"**{t('log_msg_el_utenti', lingua)}**: " + ", ".join(f"<@{u}>" for u in sorted(ig.utenti)))
    if ig.ruoli:
        righe.append(f"**{t('log_msg_el_ruoli', lingua)}**: " + ", ".join(f"<@&{r}>" for r in sorted(ig.ruoli)))
    if ig.regex:
        righe.append(f"**{t('log_msg_el_espressioni', lingua)}**: " + ", ".join(f"`{x.replace('`', chr(39))}`" for x in ig.regex))
    if ig.prefissi:
        righe.append(f"**{t('log_msg_el_prefissi', lingua)}**: " + ", ".join(f"`{p.replace('`', chr(39))}`" for p in ig.prefissi))
    return tronca("\n".join(righe), 1900)


# LOG-027: i messaggi cancellati di recente restano in memoria (mai su disco)
# per poterli mettere nell'archivio di un canale.
CANCELLATI_PER_CANALE = 100
CANCELLATI_SECONDI = 3600
CANCELLATI_CANALI_MAX = 2000
ARCHIVIO_MESSAGGI_MAX = 20_000
RIGA_ARCHIVIO_MAX = 4500  # un messaggio arriva a 4000 caratteri, più gli allegati
# Tetto di testo letto per un archivio: 20.000 messaggi lunghi (fino a ~360 MB)
# terrebbero occupata la memoria del bot di tutti i server. Oltre ci si ferma.
ARCHIVIO_BYTE_MAX = 24 * 1024 * 1024


class CancellatiRecenti:
    """Per ogni canale gli ultimi messaggi cancellati, al massimo un'ora e 100 per canale."""

    def __init__(self, orologio) -> None:
        self._orologio = orologio
        self._canali: dict[int, list[tuple[float, MessaggioArchiviato]]] = {}

    def aggiungi(self, channel_id: int, messaggio: MessaggioArchiviato) -> None:
        voci = self._canali.pop(channel_id, [])
        voci.append((self._orologio(), messaggio))
        self._canali[channel_id] = voci[-CANCELLATI_PER_CANALE:]
        while len(self._canali) > CANCELLATI_CANALI_MAX:
            self._canali.pop(next(iter(self._canali)))

    def di(self, channel_id: int) -> list[MessaggioArchiviato]:
        limite = self._orologio() - CANCELLATI_SECONDI
        voci = [(t, m) for t, m in self._canali.get(channel_id, []) if t >= limite]
        if voci:
            self._canali[channel_id] = voci
        else:
            self._canali.pop(channel_id, None)
        return [m for _, m in voci]

    def dimentica_autore(self, user_id: int) -> None:
        """Toglie i messaggi dell'utente da ogni canale (richiesta privacy, NF-04)."""
        for channel_id in list(self._canali):
            voci = [(t, m) for t, m in self._canali[channel_id] if m.author_id != user_id]
            if voci:
                self._canali[channel_id] = voci
            else:
                del self._canali[channel_id]


# L'unica memoria dei cancellati del processo: la scrive il log dei messaggi,
# la legge /admin-log archivio-canale, la svuota core/backup/forget_user_service.py.
cancellati_recenti = CancellatiRecenti(time.monotonic)


def file_archivio(
    nome_canale: str, messaggi: list[MessaggioArchiviato], cancellati: list[MessaggioArchiviato],
    massimo: int = FILE_MAX_BYTE, lingua: str = "it",
) -> list[bytes]:
    """
    Archivio di un canale (LOG-030) in più file sotto `massimo` byte, in ordine
    di tempo; i cancellati di recente (LOG-027) sono segnati con [cancellato].
    """
    righe = [(m.message_id, riga_blocco(m, RIGA_ARCHIVIO_MAX, lingua)) for m in messaggi]
    righe += [(m.message_id, t("log_msg_cancellato_tag", lingua) + " " + riga_blocco(m, RIGA_ARCHIVIO_MAX, lingua)) for m in cancellati]
    righe.sort(key=lambda r: r[0])
    intestazione = (
        t("log_msg_archivio_titolo", lingua, canale=nome_canale, n=len(messaggi))
        + (t("log_msg_archivio_cancellati", lingua, n=len(cancellati)) if cancellati else "")
        + "\n\n"
    )
    parti: list[bytes] = []
    corrente = [intestazione]
    usati = len(intestazione.encode("utf-8"))
    for _, riga in righe:
        dati = riga + "\n"
        peso = len(dati.encode("utf-8"))
        if usati + peso > massimo and len(corrente) > 1:
            parti.append("".join(corrente).encode("utf-8"))
            corrente, usati = [], 0
        corrente.append(dati)
        usati += peso
    parti.append("".join(corrente).encode("utf-8"))
    return parti
