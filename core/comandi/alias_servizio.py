"""
core/comandi/alias_servizio.py
==============================
Il punto unico (D16) per i prefissi (sempre «!» più un extra scelto dal server) e gli alias di un server: lo usano i comandi
(`/admin-bot alias`, `/admin-bot setup wizard`, `/admin-messaggi-tag prefisso`) e lo userà il pannello web.
Legge e scrive `guild_config.prefix` (l'extra) e la tabella `alias_comandi`, con i controlli (nome, percorso,
collisioni, tetto per server, niente comandi dell'owner) e una piccola cache.
Funzioni coperte: #167, D146
Dipende da: core/comandi/alias_comandi.py, core/repositories/alias_repo.py
"""

from __future__ import annotations

import time
from typing import Any

import discord
from discord import app_commands

from core.alias_comandi import (
    ALIAS_BASE,
    MAX_ALIAS_SERVER,
    MAX_LUNGHEZZA_PERCORSO,
    ErroreAlias,
    e_gruppo_owner,
    errore_prefisso,
    normalizza_nome_alias,
    normalizza_percorso,
    prefissi_effettivi,
    prefisso_extra_effettivo,
)
from core.bounded_cache import BoundedCache
from core.comandi_diretti import percorso_vero
from core.percorsi_comandi import percorso_italiano
from core.repositories.alias_repo import alias_repo
from core.repositories.custom_command_repo import custom_command_repo

_TTL = 60.0
_cache_prefissi: BoundedCache[int, tuple[str | None, float]] = BoundedCache(2000)
_cache_alias: BoundedCache[int, tuple[dict[str, str | None], float]] = BoundedCache(2000)


def svuota_cache() -> None:
    _cache_prefissi.clear()
    _cache_alias.clear()


# ---------------------------------------------------------------------------
# prefisso
# ---------------------------------------------------------------------------
async def prefisso_extra(guild_id: int) -> str | None:
    """Il prefisso in più scelto dal server (uno solo), o None. «!» non è qui: vale sempre."""
    voce = _cache_prefissi.get(guild_id)
    ora = time.monotonic()
    if voce is not None and voce[1] > ora:
        return voce[0]
    extra = prefisso_extra_effettivo(await custom_command_repo.get_prefix(guild_id))
    _cache_prefissi.set(guild_id, (extra, ora + _TTL))
    return extra


async def prefissi_server(guild_id: int) -> tuple[str, ...]:
    """Tutti i prefissi del server: sempre «!», più l'extra se c'è. Li usano alias e comandi personalizzati."""
    return prefissi_effettivi(await prefisso_extra(guild_id))


async def imposta_prefisso(guild_id: int, simbolo: str) -> str | None:
    """
    Sceglie il prefisso in più del server (uno solo; sostituisce l'extra di prima). «!» vale sempre e non si
    toglie: `simbolo` vuoto o «!» = nessun extra. Restituisce l'extra salvato (None se non c'è).
    ErroreAlias se il simbolo non va.
    """
    simbolo = simbolo.strip()
    if simbolo:
        chiave = errore_prefisso(simbolo)
        if chiave is not None:
            raise ErroreAlias(chiave)
    extra = prefisso_extra_effettivo(simbolo)
    await custom_command_repo.set_prefix(guild_id, extra)
    _cache_prefissi.set(guild_id, (extra, time.monotonic() + _TTL))
    return extra


# ---------------------------------------------------------------------------
# percorsi veri
# ---------------------------------------------------------------------------
def _foglie(nodo: Any):
    if isinstance(nodo, app_commands.Group):
        for figlio in nodo.commands:
            yield from _foglie(figlio)
    else:
        yield nodo


def percorsi_veri(tree: app_commands.CommandTree) -> dict[str, app_commands.Command]:
    """Tutti i comandi veri (foglie) con il loro percorso, senza i diretti (sono doppioni) e senza i gruppi dell'owner."""
    trovati: dict[str, app_commands.Command] = {}
    for radice in tree.get_commands(type=discord.AppCommandType.chat_input):
        for foglia in _foglie(radice):
            percorso = percorso_vero(foglia)
            if percorso and not e_gruppo_owner(percorso):
                trovati.setdefault(percorso, foglia)
    return trovati


def trova_comando(tree: app_commands.CommandTree, percorso: str) -> app_commands.Command | None:
    """Il comando vero (foglia) del percorso, o None. Un nome diretto (`play`) vale il suo comando lungo."""
    parti = normalizza_percorso(percorso).split(" ")
    nodo: Any = tree.get_command(parti[0])
    for parte in parti[1:]:
        if not isinstance(nodo, app_commands.Group):
            return None
        nodo = nodo.get_command(parte)
    if nodo is None or isinstance(nodo, app_commands.Group):
        return None
    lungo = getattr(nodo, "lungo", None)  # comando diretto: si usa quello lungo
    return lungo if lungo is not None else nodo


def percorso_valido(tree: app_commands.CommandTree, grezzo: str) -> str:
    """Il percorso vero di un comando esistente (anche scritto col nome diretto). ErroreAlias se non va."""
    percorso = percorso_italiano(normalizza_percorso(grezzo))
    if not percorso or len(percorso) > MAX_LUNGHEZZA_PERCORSO:
        raise ErroreAlias("alias_percorso_non_valido")
    if e_gruppo_owner(percorso):
        raise ErroreAlias("alias_percorso_owner")
    comando = trova_comando(tree, percorso)
    if comando is None:
        raise ErroreAlias("alias_percorso_non_esiste", percorso=percorso[:60])
    vero = percorso_vero(comando)
    if e_gruppo_owner(vero):
        raise ErroreAlias("alias_percorso_owner")
    return vero


# ---------------------------------------------------------------------------
# alias
# ---------------------------------------------------------------------------
async def alias_propri(guild_id: int) -> dict[str, str | None]:
    """Gli alias scritti dal server (None = alias di base spento), con cache."""
    voce = _cache_alias.get(guild_id)
    ora = time.monotonic()
    if voce is not None and voce[1] > ora:
        return voce[0]
    righe = await alias_repo.tutti(guild_id)
    _cache_alias.set(guild_id, (righe, ora + _TTL))
    return righe


async def alias_efficaci(guild_id: int) -> dict[str, str]:
    """Gli alias che funzionano nel server: quelli di base (meno gli spenti) con sopra quelli propri."""
    propri = await alias_propri(guild_id)
    risultato = {a: p for a, p in ALIAS_BASE.items() if a not in propri}
    risultato.update({a: p for a, p in propri.items() if p is not None})
    return risultato


async def risolvi(guild_id: int, nome: str) -> str | None:
    """Il percorso a cui porta l'alias `nome` in questo server, o None."""
    propri = await alias_propri(guild_id)
    if nome in propri:
        return propri[nome]
    return ALIAS_BASE.get(nome)


async def elenco(guild_id: int) -> list[tuple[str, str | None, str]]:
    """(alias, percorso, origine) in ordine: origine `base`, `server` (propri o cambiati) o `spento`."""
    propri = await alias_propri(guild_id)
    righe: list[tuple[str, str | None, str]] = []
    for alias in sorted(set(ALIAS_BASE) | set(propri)):
        if alias in propri:
            percorso = propri[alias]
            righe.append((alias, percorso, "spento" if percorso is None else "server"))
        else:
            righe.append((alias, ALIAS_BASE[alias], "base"))
    return righe


async def imposta_alias(tree: app_commands.CommandTree, guild_id: int, alias: str, percorso: str, user_id: int) -> str:
    """
    Aggiunge o cambia un alias del server. Restituisce l'alias (normalizzato). Se il percorso è lo stesso
    dell'alias di base si toglie la riga propria (torna quello di base). ErroreAlias se non va.
    """
    nome = normalizza_nome_alias(alias)
    vero = percorso_valido(tree, percorso)
    if ALIAS_BASE.get(nome) == vero:
        await alias_repo.togli(guild_id, nome)
    else:
        esito = await alias_repo.imposta(guild_id, nome, vero, user_id, MAX_ALIAS_SERVER)
        if esito == "tag":
            raise ErroreAlias("alias_nome_di_tag", alias=nome)
        if esito == "pieno":
            raise ErroreAlias("alias_pieno", massimo=MAX_ALIAS_SERVER)
    _cache_alias.delete(guild_id)
    return nome


async def togli_alias(guild_id: int, alias: str, user_id: int) -> str:
    """
    Toglie un alias dal server. Uno proprio sparisce (e torna quello di base, se c'era); uno di base si spegne.
    Restituisce `tolto`, `spento` o `ripristinato` (era spento: torna). ErroreAlias `alias_non_esiste` se non c'è.
    """
    nome = normalizza_nome_alias(alias)
    propri = await alias_propri(guild_id)
    if nome in propri and propri[nome] is None:
        await alias_repo.togli(guild_id, nome)
        esito = "ripristinato"
    elif nome in ALIAS_BASE:
        if await alias_repo.imposta(guild_id, nome, None, user_id, MAX_ALIAS_SERVER) == "pieno":
            raise ErroreAlias("alias_pieno", massimo=MAX_ALIAS_SERVER)
        esito = "spento"
    elif nome in propri:
        await alias_repo.togli(guild_id, nome)
        esito = "tolto"
    else:
        raise ErroreAlias("alias_non_esiste", alias=nome)
    _cache_alias.delete(guild_id)
    return esito
