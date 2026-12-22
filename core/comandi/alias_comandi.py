"""
core/comandi/alias_comandi.py
=============================
Alias a prefisso (#167, D146): `!p ciao` al posto di `/music play ciao`. Qui sta la parte senza
Discord e senza database: la tabella degli alias di base, le regole dei nomi, il taglio del
messaggio in nome e argomenti, e la conversione degli argomenti nei tipi delle opzioni del comando
vero. Chi esegue il comando (con gli stessi controlli dello slash) è `core/comandi/alias_esecuzione.py`;
chi salva gli alias del server è `core/comandi/alias_servizio.py`.
Funzioni coperte: #167, D146
Dipende da: core/comandi/comandi_diretti.py (percorso vero), core/comandi/command_groups.py (gruppi solo owner)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

PREFISSO_PREDEFINITO = "!"  # vale sempre in ogni server, non si può togliere (D146)
MAX_LUNGHEZZA_PREFISSO = 5  # del prefisso extra scelto dal server
MAX_ALIAS_SERVER = 200  # alias propri di un server (tetto del database)
MAX_LUNGHEZZA_ALIAS = 16
MAX_LUNGHEZZA_PERCORSO = 100
MAX_ARGOMENTI = 1500  # caratteri del messaggio dopo il nome che si leggono (un messaggio ne ha 2000)
ELENCO_PER_PAGINA = 15
MAX_SCELTE = 25  # un autocompletamento di Discord ha al massimo 25 voci

# Lettere (anche non latine), cifre, - e _: da 1 a 16 caratteri, senza spazi.
NOME_ALIAS_RE = re.compile(r"^[\w-]{1,%d}$" % MAX_LUNGHEZZA_ALIAS)
_PREFISSO_VIETATI = set("@#<>*_`~|\\")  # «/» a parte: da solo si confonde con gli slash, ma «//» va bene

# alias di base -> percorso vero del comando. Ogni server può cambiarli o spegnerli. Un test controlla
# che ogni percorso esista nell'albero dei comandi e che nessuno sia un comando dell'owner.
ALIAS_BASE: dict[str, str] = {
    # musica
    "p": "music play", "play": "music play",
    "s": "music skip", "skip": "music skip",
    "st": "music stop", "stop": "music stop",
    "pa": "music pause", "pause": "music pause",
    "r": "music resume", "resume": "music resume",
    "q": "music coda mostra", "queue": "music coda mostra",
    "np": "music nowplaying",
    "vol": "music volume set",
    "sh": "music shuffle",
    "lp": "music loop track",
    "lq": "music loop queue",
    "dc": "music disconnect",
    "j": "music join",
    "prev": "music previous",
    "cl": "music coda svuota",
    "rm": "music coda togli",
    "mv": "music coda sposta",
    "sa": "music coda salta-a",
    "ly": "music brano testo",
    "seek": "music brano vai-a",
    "radio": "music radio",
    "pl": "music-playlist elenco",
    # moderazione
    "b": "mod-ban ban", "ban": "mod-ban ban",
    "k": "mod-ban kick", "kick": "mod-ban kick",
    "tb": "mod-ban tempban",
    "sb": "mod-ban softban",
    "ub": "mod-ban unban",
    "m": "mod-sanzioni mute", "mute": "mod-sanzioni mute",
    "um": "mod-sanzioni unmute",
    "w": "mod-sanzioni warn", "warn": "mod-sanzioni warn",
    "to": "mod-sanzioni timeout",
    "uto": "mod-sanzioni untimeout",
    "nick": "mod-sanzioni nick",
    "qr": "mod-sanzioni quarantena",
    "case": "mod-casi caso vedi",
    "cases": "mod-casi caso storico",
    "notes": "mod-casi nota elenca",
    "note": "mod-casi nota aggiungi",
    "unwarn": "mod-casi avvisi togli",
    "warns": "mod-casi avvisi elenco",
    "lock": "mod-canali lock",
    "unlock": "mod-canali unlock",
    "slow": "mod-canali slowmode",
    "purge": "mod-canali clear",
    # economia e livelli
    "bal": "monete balance",
    "daily": "monete daily",
    "weekly": "monete settimanale",
    "monthly": "monete mensile",
    "work": "monete work",
    "pay": "monete pay",
    "shop": "monete shop list",
    "buy": "monete shop buy",
    "inv": "monete inventario",
    "rank": "level rank",
    "lb": "level leaderboard",
    "profile": "level profilo",
    "rep": "level rep dai",
    # divertimento e immagini
    "dice": "fun dice",
    "coin": "fun coinflip",
    "8ball": "fun 8ball",
    "pick": "fun scegli",
    "ship": "fun ship",
    "joke": "fun joke",
    "meme": "immagini meme",
    "gif": "immagini gif cerca",
    # utility
    "help": "help", "h": "help",
    "ping": "utility ping",
    "info": "utility info",
    "av": "utility strumenti avatar",
    "ui": "utility scheda utente",
    "si": "utility scheda server",
    "remind": "utility reminder set",
    "reminders": "utility reminder list",
    "snipe": "utility snipe messaggio",
    "suggest": "utility suggest",
    "report": "utility report",
    "bday": "utility-server compleanno mostra",
    "meteo": "utility-web meteo",
    "wiki": "utility-web wiki",
    "dict": "utility-web dizionario",
    # ticket
    "tclose": "ticket close",
    "tclaim": "ticket claim",
}


class ErroreAlias(ValueError):
    """Un errore da dire a chi ha scritto: `chiave` è la chiave del testo (nelle 10 lingue), `valori` i suoi segnaposto."""

    def __init__(self, chiave: str, **valori: Any) -> None:
        super().__init__(chiave)
        self.chiave = chiave
        self.valori = valori


# ---------------------------------------------------------------------------
# nomi, prefisso, percorsi
# ---------------------------------------------------------------------------
def normalizza_nome_alias(grezzo: str) -> str:
    """Il nome dell'alias in minuscolo. ErroreAlias se è vuoto, troppo lungo o ha caratteri non ammessi."""
    nome = (grezzo or "").strip().lower()
    if not nome:
        raise ErroreAlias("alias_nome_vuoto")
    if len(nome) > MAX_LUNGHEZZA_ALIAS:
        raise ErroreAlias("alias_nome_lungo", massimo=MAX_LUNGHEZZA_ALIAS)
    if not NOME_ALIAS_RE.match(nome):
        raise ErroreAlias("alias_nome_caratteri")
    return nome


def normalizza_percorso(grezzo: str) -> str:
    """Il percorso con una sola spazio tra le parti, senza `/` iniziale e in minuscolo."""
    return " ".join((grezzo or "").strip().lstrip("/").lower().split())


def errore_prefisso(prefisso: str) -> str | None:
    """
    None se il prefisso extra va bene, altrimenti la chiave del testo con il motivo: da 1 a 5 simboli,
    niente lettere, cifre o spazi, niente menzioni o emoji personalizzate, e «/» da solo no (come gli slash).
    """
    if not 1 <= len(prefisso) <= MAX_LUNGHEZZA_PREFISSO:
        return "alias_prefisso_lunghezza"
    for c in prefisso:
        if c.isalnum() or c.isspace():
            return "alias_prefisso_lettere"
        if c in _PREFISSO_VIETATI:
            return "alias_prefisso_vietato"
    if prefisso == "/":
        return "alias_prefisso_slash"
    return None


def prefisso_extra_effettivo(salvato: str | None) -> str | None:
    """Il prefisso in più scelto dal server: vuoto o NULL = nessuno. «!» c'è già, quindi non conta come extra."""
    extra = (salvato or "").strip()
    return None if not extra or extra == PREFISSO_PREDEFINITO else extra


def prefissi_effettivi(extra: str | None) -> tuple[str, ...]:
    """Tutti i prefissi che valgono in un server: sempre «!», poi l'extra (uno solo, senza doppioni)."""
    return (PREFISSO_PREDEFINITO,) + ((extra,) if extra and extra != PREFISSO_PREDEFINITO else ())


def trova_prefisso(contenuto: str, prefissi: tuple[str, ...]) -> str | None:
    """Il prefisso con cui comincia il messaggio; se ne combaciano due vince il più lungo («//p» non si spezza in due prefissi)."""
    combacianti = [p for p in prefissi if p and contenuto.startswith(p)]
    return max(combacianti, key=len) if combacianti else None


def estrai_alias(contenuto: str, prefissi: tuple[str, ...]) -> tuple[str, str] | None:
    """
    Da `!B @utente spam` a ("b", "@utente spam"). None se il messaggio non comincia con uno dei prefissi,
    se dopo il prefisso c'è uno spazio o niente, o se il primo pezzo non è un nome ammesso.
    """
    prefisso = trova_prefisso(contenuto, prefissi)
    if prefisso is None:
        return None
    resto = contenuto[len(prefisso):]
    if not resto or resto[0].isspace():
        return None
    nome, _, argomenti = resto.partition(" ")
    nome = nome.strip().lower()
    if not NOME_ALIAS_RE.match(nome):
        return None
    return nome, argomenti.strip()[:MAX_ARGOMENTI]


def e_gruppo_owner(percorso: str) -> bool:
    """Vero se il percorso è di un gruppo solo per l'owner del bot (`/owner`, `/owner-radio`)."""
    from core.command_groups import GRUPPI_SOLO_OWNER

    return normalizza_percorso(percorso).split(" ")[0] in GRUPPI_SOLO_OWNER


# ---------------------------------------------------------------------------
# taglio degli argomenti
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Pezzo:
    """Un pezzo del testo: la parola (senza virgolette) e dove comincia nel testo originale."""

    testo: str
    inizio: int
    fine: int
    tra_virgolette: bool = False


_PEZZO_RE = re.compile(r'["“]([^"”]*)["”]|(\S+)')


def taglia(testo: str) -> list[Pezzo]:
    """Taglia il testo in parole; le virgolette tengono insieme più parole. Una virgoletta non chiusa è testo."""
    pezzi: list[Pezzo] = []
    for m in _PEZZO_RE.finditer(testo):
        if m.group(1) is not None:
            pezzi.append(Pezzo(m.group(1), m.start(), m.end(), True))
        else:
            pezzi.append(Pezzo(m.group(2), m.start(), m.end(), False))
    return pezzi


# ---------------------------------------------------------------------------
# conversione degli argomenti
# ---------------------------------------------------------------------------
@dataclass
class DatiOpzione:
    """Ciò che serve di un'opzione del comando (letto da `app_commands.Parameter`, senza dipendere da Discord)."""

    nome: str  # nome visibile (display_name): quello delle opzioni a nome (`motivo=...`)
    chiave: str  # nome della funzione (name)
    tipo: str  # string | integer | number | boolean | user | channel | role | mentionable | attachment
    obbligatoria: bool
    scelte: tuple[tuple[str, Any], ...] = ()  # (nome, valore)
    minimo: float | None = None
    massimo: float | None = None
    lunghezza_min: int | None = None
    lunghezza_max: int | None = None
    ha_autocompletamento: bool = False
    tipi_canale: tuple[Any, ...] = ()


@dataclass
class Richiesta:
    """Lo spoglio di `!alias argomenti`: un valore grezzo per opzione (menzioni da risolvere con Discord)."""

    valori: dict[str, Any] = field(default_factory=dict)  # chiave -> valore già del tipo giusto o ("utente", id) ecc.


_SI = frozenset({"si", "sì", "s", "yes", "y", "true", "on", "1", "vero", "ja", "oui", "sí"})
_NO = frozenset({"no", "n", "false", "off", "0", "falso", "nein", "non"})
_MENZIONE_UTENTE = re.compile(r"^<@!?(\d{15,21})>$")
_MENZIONE_RUOLO = re.compile(r"^<@&(\d{15,21})>$")
_MENZIONE_CANALE = re.compile(r"^<#(\d{15,21})>$")
_SOLO_ID = re.compile(r"^\d{15,21}$")


def _numero(opz: DatiOpzione, parola: str) -> int | float:
    try:
        valore = int(parola) if opz.tipo == "integer" else float(parola.replace(",", "."))
    except ValueError:
        raise ErroreAlias("alias_arg_numero", opzione=opz.nome, valore=parola[:40]) from None
    if valore != valore or valore in (float("inf"), float("-inf")):
        raise ErroreAlias("alias_arg_numero", opzione=opz.nome, valore=parola[:40])
    if opz.minimo is not None and valore < opz.minimo:
        raise ErroreAlias("alias_arg_minimo", opzione=opz.nome, minimo=_pulito(opz.minimo))
    if opz.massimo is not None and valore > opz.massimo:
        raise ErroreAlias("alias_arg_massimo", opzione=opz.nome, massimo=_pulito(opz.massimo))
    return valore


def _pulito(n: float) -> str:
    return str(int(n)) if float(n).is_integer() else str(n)


def _booleano(opz: DatiOpzione, parola: str) -> bool:
    p = parola.strip().lower()
    if p in _SI:
        return True
    if p in _NO:
        return False
    raise ErroreAlias("alias_arg_booleano", opzione=opz.nome, valore=parola[:40])


def _scelta(opz: DatiOpzione, parola: str) -> Any:
    p = parola.strip().lower()
    for nome, valore in opz.scelte:
        if p == str(nome).lower() or p == str(valore).lower():
            return valore
    elenco = ", ".join(str(n) for n, _ in opz.scelte[:10])
    raise ErroreAlias("alias_arg_scelta", opzione=opz.nome, valore=parola[:40], scelte=elenco)


def _testo(opz: DatiOpzione, testo: str) -> str:
    if opz.lunghezza_min is not None and len(testo) < opz.lunghezza_min:
        raise ErroreAlias("alias_arg_corto", opzione=opz.nome, minimo=opz.lunghezza_min)
    if opz.lunghezza_max is not None and len(testo) > opz.lunghezza_max:
        raise ErroreAlias("alias_arg_lungo", opzione=opz.nome, massimo=opz.lunghezza_max)
    return testo


def converti_pezzo(opz: DatiOpzione, pezzo: str) -> Any:
    """
    Una parola nel valore dell'opzione. Per utenti, canali e ruoli torna `(tipo, id)`: chi esegue li
    cerca nel server (qui non c'è Discord). ErroreAlias con il motivo se non va.
    """
    if opz.tipo == "string":
        if opz.scelte:
            return _scelta(opz, pezzo)
        return _testo(opz, pezzo)
    if opz.tipo in ("integer", "number"):
        if opz.scelte:
            return _scelta(opz, pezzo)
        return _numero(opz, pezzo)
    if opz.tipo == "boolean":
        return _booleano(opz, pezzo)
    if opz.tipo in ("user", "mentionable"):
        m = _MENZIONE_UTENTE.match(pezzo) or _SOLO_ID.match(pezzo)
        if m:
            return ("utente", int((m.group(1) if m.groups() else pezzo)))
        if opz.tipo == "mentionable":
            r = _MENZIONE_RUOLO.match(pezzo)
            if r:
                return ("ruolo", int(r.group(1)))
        raise ErroreAlias("alias_arg_utente", opzione=opz.nome, valore=pezzo[:40])
    if opz.tipo == "role":
        m = _MENZIONE_RUOLO.match(pezzo) or _SOLO_ID.match(pezzo)
        if m:
            return ("ruolo", int(m.group(1) if m.groups() else pezzo))
        raise ErroreAlias("alias_arg_ruolo", opzione=opz.nome, valore=pezzo[:40])
    if opz.tipo == "channel":
        m = _MENZIONE_CANALE.match(pezzo) or _SOLO_ID.match(pezzo)
        if m:
            return ("canale", int(m.group(1) if m.groups() else pezzo))
        raise ErroreAlias("alias_arg_canale", opzione=opz.nome, valore=pezzo[:40])
    raise ErroreAlias("alias_arg_tipo_non_supportato", opzione=opz.nome)


def _prende_il_resto(opz: DatiOpzione, seguenti: list[DatiOpzione]) -> bool:
    """Una opzione di testo prende tutto il resto del messaggio se dopo non ce n'è nessuna obbligatoria."""
    return opz.tipo == "string" and not opz.scelte and not any(o.obbligatoria for o in seguenti)


def interpreta(opzioni: list[DatiOpzione], argomenti: str) -> dict[str, Any]:
    """
    Dal testo dopo il nome dell'alias ai valori delle opzioni: `chiave -> valore`.
    - `nome=valore` (con il nome visibile di un'opzione) la imposta, ovunque stia nel testo;
    - le altre parole riempiono le opzioni in ordine; un'opzione di testo che non ha altre
      obbligatorie dopo di sé prende tutto il resto del messaggio ("testo finale");
    - gli allegati non si possono scrivere: se sono obbligatori ErroreAlias `alias_arg_allegato`.
    Le opzioni facoltative non scritte restano fuori dal risultato (le riempie il comando).
    ErroreAlias con `alias_arg_manca` se una obbligatoria non c'è.
    """
    pezzi = taglia(argomenti)
    per_nome = {o.nome.lower(): o for o in opzioni}
    risultato: dict[str, Any] = {}
    posizionali: list[Pezzo] = []
    a_nome: list[Pezzo] = []  # le parole `nome=valore`: non fanno parte del testo finale
    for pezzo in pezzi:
        chiave, sep, valore = pezzo.testo.partition("=")
        opz = per_nome.get(chiave.lower()) if sep and not pezzo.tra_virgolette else None
        if opz is not None and opz.chiave not in risultato and opz.tipo != "attachment" and valore:
            risultato[opz.chiave] = converti_pezzo(opz, valore.strip('"“”'))
            a_nome.append(pezzo)
        else:
            posizionali.append(pezzo)

    libere = [o for o in opzioni if o.chiave not in risultato and o.tipo != "attachment"]
    for i, opz in enumerate(libere):
        if not posizionali:
            break
        if _prende_il_resto(opz, libere[i + 1:]):
            primo = posizionali[0]
            resto = _resto(argomenti, primo.inizio, a_nome)
            if primo.tra_virgolette and primo.fine == len(argomenti.rstrip()):
                resto = primo.testo  # un solo pezzo tra virgolette: senza le virgolette
            risultato[opz.chiave] = _testo(opz, resto)
            posizionali = []
            break
        risultato[opz.chiave] = converti_pezzo(opz, posizionali.pop(0).testo)
    if posizionali:
        raise ErroreAlias("alias_arg_troppi", resto=" ".join(p.testo for p in posizionali)[:60])
    for opz in opzioni:
        if opz.obbligatoria and opz.chiave not in risultato:
            if opz.tipo == "attachment":
                raise ErroreAlias("alias_arg_allegato", opzione=opz.nome)
            raise ErroreAlias("alias_arg_manca", opzione=opz.nome, uso=uso(opzioni))
    return risultato


def _resto(argomenti: str, da: int, a_nome: list[Pezzo]) -> str:
    """Il testo da `da` in poi, senza le parole `nome=valore` e con gli spazi in ordine."""
    testo = argomenti[da:]
    for pezzo in sorted((p for p in a_nome if p.inizio >= da), key=lambda p: -p.inizio):
        testo = testo[: pezzo.inizio - da] + " " + testo[pezzo.fine - da:]
    return " ".join(testo.split()) if a_nome else testo.strip()


def uso(opzioni: list[DatiOpzione]) -> str:
    """`<member> <reason>` per le obbligatorie, `[dm]` per le facoltative: come si scrive."""
    parti = []
    for o in opzioni:
        if o.tipo == "attachment":
            continue
        parti.append(f"<{o.nome}>" if o.obbligatoria else f"[{o.nome}]")
    return " ".join(parti)


# ---------------------------------------------------------------------------
# permessi delle integrazioni di Discord
# ---------------------------------------------------------------------------
def negato_dalle_integrazioni(
    voci: list[dict], *, utente_id: int, ruoli_ids: set[int], canale_ids: set[int], guild_id: int
) -> bool:
    """
    Vero se le regole che l'admin ha messo in «Integrazioni» di Discord per questo comando lo
    vietano a questa persona qui. Scelta prudente: si guarda solo il divieto esplicito.
    Un permesso esplicito dato a un utente vince su tutto il resto; un divieto del canale (o del
    «tutti i canali») vale sempre; per i ruoli basta un divieto se nessun ruolo della persona
    (compreso @everyone) lo permette. Una regola che permette non dà mai più del permesso predefinito.
    `voci` sono le regole del comando: {id, type (1 ruolo, 2 utente, 3 canale), permission}.
    """
    ruoli_ok = ruoli_no = False
    for v in voci:
        quale, tipo, consentito = int(v["id"]), v["type"], bool(v["permission"])
        if tipo == 2 and quale == utente_id:
            return not consentito
    for v in voci:
        quale, tipo, consentito = int(v["id"]), v["type"], bool(v["permission"])
        if tipo == 3 and not consentito and (quale in canale_ids or quale == guild_id - 1):
            return True
        if tipo == 1 and (quale in ruoli_ids or quale == guild_id):
            ruoli_ok = ruoli_ok or consentito
            ruoli_no = ruoli_no or not consentito
    return ruoli_no and not ruoli_ok
