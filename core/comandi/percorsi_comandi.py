"""
core/comandi/percorsi_comandi.py
================================
I percorsi dei comandi nei testi, nella lingua di chi legge (D1, D58, #77).
Funzioni coperte: SPEC §21
Dipende da: core/comandi/command_translator.py (nomi tradotti), core/comandi/comandi_diretti.py

Nei file `testi.json` di ogni lingua un comando non si scrive mai con il suo percorso:
si scrive il segnaposto `{cmd:percorso italiano}`, per esempio `{cmd:admin-livelli config}`.
La funzione `t()` di `core/base/i18n.py` chiama `sostituisci_percorsi`, che lo trasforma in:

- la menzione cliccabile `</admin-livelli config:ID>` se l'ID del comando è noto (si impara da Discord
  dopo la sync, vedi `carica_id_comandi`): Discord la mostra con il nome della lingua di chi legge;
- altrimenti il percorso nella lingua di chi legge: il nome tradotto tra apici inversi, con la barra davanti.

Le descrizioni dei comandi (`comandi.json`) usano `sostituisci_percorsi_semplici`: solo il percorso con la barra.
Se un nome non ha traduzione (o non è valido per Discord) si lascia quello italiano, come fa la sync.
Un comando diretto (`/play`, `/ban`, D137) ha lo stesso nome in tutte le lingue.
Il percorso nel segnaposto è sempre quello italiano e vero: un test (`tests/test_percorsi_nei_testi.py`)
controlla che esista nell'albero dei comandi.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Iterable, Mapping
from typing import Any

logger = logging.getLogger("iyokai.percorsi_comandi")

# {cmd:admin-livelli config}: da 1 a 3 nomi separati da uno spazio (profondità massima dei comandi, D137).
SEGNAPOSTO = re.compile(r"\{cmd:([^\s{}:]+(?: [^\s{}:]+){0,2})\}")

# Un percorso scritto a mano: una barra dopo uno spazio, un apice, un asterisco, una parentesi aperta o l'inizio,
# seguita da una lettera. Non lo sono gli URL, «e/o», «Ein-/ausschalten», «(a)/(b)». Il cricchetto dei testi lo cerca.
PERCORSO_A_MANO = re.compile(r"(?<![\w/:<.{)\]-])/(?=[^\W\d_])")

# Radice del comando (nome italiano) -> ID dato da Discord. Si riempie dopo la sync; vuoto = niente menzioni.
_ID_RADICI: dict[str, int] = {}
# Percorsi che si possono eseguire (non gruppi): solo questi diventano menzioni, Discord non rende cliccabile un gruppo.
_FOGLIE: set[str] = set()
_NOMI_SCRITTI: dict[str, str] = {}  # si svuota quando cambiano i comandi noti


def imposta_id_comandi(ids: Mapping[str, int], foglie: Iterable[str] | None = None) -> None:
    """
    Sostituisce gli ID noti (nome italiano di primo livello -> ID). Un valore non valido si scarta.
    `foglie`: i percorsi eseguibili; se manca, si considerano tali le sole radici (comandi senza sotto-comandi).
    """
    nuovi = {n: i for n, i in ids.items() if isinstance(n, str) and isinstance(i, int) and i > 0}
    _ID_RADICI.clear()
    _ID_RADICI.update(nuovi)
    _FOGLIE.clear()
    _NOMI_SCRITTI.clear()
    _FOGLIE.update(foglie if foglie is not None else nuovi)


def id_comandi() -> dict[str, int]:
    return dict(_ID_RADICI)


def percorso_localizzato(percorso: str, lingua: str | None) -> str:
    """Il percorso italiano scritto con i nomi della lingua (un nome senza traduzione resta italiano)."""
    from core.command_translator import nome_tradotto
    from core.comandi_diretti import DIRETTI
    from core.i18n import normalizza_lingua

    codice = normalizza_lingua(lingua)
    if codice is None or percorso in DIRETTI:
        return percorso
    return " ".join(nome_tradotto(segmento, codice) or segmento for segmento in percorso.split(" "))


def _risolvi(percorso: str, lingua: str | None) -> str:
    id_comando = _ID_RADICI.get(percorso.split(" ", 1)[0])
    if id_comando is not None and percorso in _FOGLIE:
        return f"</{percorso}:{id_comando}>"
    return f"`/{percorso_localizzato(percorso, lingua)}`"


def sostituisci_percorsi(testo: str, lingua: str | None) -> str:
    """Trasforma ogni `{cmd:percorso}` del testo. Non solleva mai: in caso di errore resta il percorso italiano."""
    if "{cmd:" not in testo:
        return testo

    def una(m: re.Match[str]) -> str:
        try:
            return _risolvi(m.group(1), lingua)
        except Exception:
            logger.debug("Percorso non risolto: %s", m.group(1), exc_info=True)
            return f"`/{m.group(1)}`"

    return SEGNAPOSTO.sub(una, testo)


def sostituisci_percorsi_semplici(testo: str, lingua: str | None) -> str:
    """
    Come `sostituisci_percorsi`, ma sempre il percorso con la barra, nella lingua, senza menzione né apici: per le descrizioni dei
    comandi, che Discord mostra come testo semplice (una menzione lì non si clicca).
    """
    if "{cmd:" not in testo:
        return testo
    return SEGNAPOSTO.sub(lambda m: "/" + percorso_localizzato(m.group(1), lingua), testo)


def segnaposto_del_testo(testo: str) -> list[str]:
    """I percorsi italiani citati con il segnaposto in un testo."""
    return SEGNAPOSTO.findall(testo)


def percorsi_dell_albero(radici: Iterable[Any]) -> set[str]:
    """
    Ogni percorso che un utente può scrivere nell'albero: gruppi, sotto-gruppi e comandi (anche quelli diretti,
    che hanno solo il loro nome). I menu del tasto destro non si scrivono con la barra e non contano.
    """
    from discord import app_commands

    trovati: set[str] = set()

    def scendi(nodo: Any, prefisso: str) -> None:
        if isinstance(nodo, app_commands.ContextMenu):
            return
        percorso = f"{prefisso}{nodo.name}"
        trovati.add(percorso)
        if isinstance(nodo, app_commands.Group):
            for figlio in nodo.commands:
                scendi(figlio, f"{percorso} ")

    for radice in radici:
        scendi(radice, "")
    return trovati


def _nomi_scritti() -> dict[str, str]:
    """{comando o gruppo scritto in una lingua qualunque: percorso italiano}. Si prepara una volta sola; l'italiano vince."""
    from core.i18n import LINGUE

    if not _NOMI_SCRITTI:
        noti = sorted({" ".join(p[:n]) for p in (f.split(" ") for f in _FOGLIE) for n in range(1, len(p) + 1)})
        _NOMI_SCRITTI.update((p, p) for p in noti)
        for lingua in LINGUE:
            for percorso in noti:
                _NOMI_SCRITTI.setdefault(percorso_localizzato(percorso, lingua).lower(), percorso)
    return _NOMI_SCRITTI


def percorso_italiano(scritto: str) -> str:
    """
    Il percorso italiano di un comando (o di un gruppo) scritto a mano con i nomi di una lingua qualunque: «images meme» -> «immagini meme».
    Se è già italiano, o non è un comando noto, torna com'è: chi chiama controlla comunque che esista.
    """
    pulito = " ".join((scritto or "").strip().lstrip("/").lower().split())
    return _nomi_scritti().get(pulito, pulito)


async def carica_id_comandi(bot: Any, *guild_ids: int | None) -> int:
    """
    Legge da Discord gli ID dei comandi (globali e, se dati, dei server) e li registra per le menzioni.
    Mai eccezioni: un errore lascia gli ID vecchi. Restituisce quanti ID ha trovato.
    """
    import discord

    ids: dict[str, int] = {}
    foglie: set[str] = set()
    try:
        comandi = list(await bot.tree.fetch_commands())
        for guild_id in guild_ids:
            if guild_id:
                comandi += await bot.tree.fetch_commands(guild=discord.Object(id=guild_id))
        for c in comandi:
            if c.type is not discord.AppCommandType.chat_input or c.name in ids:
                continue
            ids[c.name] = c.id
            foglie.update(_foglie_di(c.name, c.options))
    except Exception as exc:
        logger.warning("ID dei comandi non letti (%s): niente menzioni cliccabili.", type(exc).__name__)
        return 0
    if ids:
        imposta_id_comandi(ids, foglie)
    return len(ids)


def _foglie_di(percorso: str, opzioni: Iterable[Any]) -> set[str]:
    """I percorsi eseguibili sotto un comando letto da Discord (sé stesso se non ha sotto-comandi)."""
    from discord import AppCommandOptionType

    sotto = [o for o in opzioni if o.type in (AppCommandOptionType.subcommand, AppCommandOptionType.subcommand_group)]
    if not sotto:
        return {percorso}
    trovate: set[str] = set()
    for o in sotto:
        trovate |= _foglie_di(f"{percorso} {o.name}", getattr(o, "options", []) or [])
    return trovate
