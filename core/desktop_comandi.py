"""
core/desktop_comandi.py
=======================
L'indice dei comandi per iYokai Desktop: l'albero vero del bot, diviso per famiglia, con nome e descrizione nella
lingua della persona, le opzioni (tipo, scelte, obbligatorie), gli alias del server e, per ogni comando, «puoi usarlo»
o i motivi per cui no. I motivi si calcolano con gli stessi controlli dei comandi (livello dei gruppi e `@richiedi`,
permesso predefinito e Integrazioni di Discord, politica del server con il canale, moduli accesi, premium, livello
della funzione): niente regole copiate. Il programma traduce i codici dei motivi con i suoi testi.
Funzioni coperte: SPEC D.14 (#108)
Dipende da: core/command_access.py, core/command_policy.py, core/alias_esecuzione.py, core/command_search_logic.py
"""

from __future__ import annotations

import logging
from types import SimpleNamespace
from typing import Any

import discord

from core import alias_servizio
from core import command_policy as pol
from core import command_search_logic as ricerca
from core import livelli_funzione
from core.alias_comandi import e_gruppo_owner
from core.alias_esecuzione import MOTIVO_INTEGRAZIONI, MOTIVO_PERMESSO_DISCORD, negato_da_discord
from core.command_access import Livello, puo_usare
from core.command_translator import aiuto_comando, descrizione_tradotta, nomi_opzioni_del_comando, parametro_tradotto, scelta_tradotta
from core.comandi_diretti import percorso_vero
from core.config import config
from core.database import db
from core.i18n import DEFAULT_LANGUAGE
from core.moderation_permessi_azioni import COMANDI as AZIONI_DEI_COMANDI
from core.percorsi_comandi import percorso_localizzato
from core.premium import guild_has_premium_access, registry
from core.repositories.blacklist_repo import blacklist_repo

logger = logging.getLogger("iyokai.desktop_comandi")

MAX_AIUTO = 1500
MAX_RISPOSTA = 4 * 1024 * 1024  # indice e wiki sono ~1000 comandi: il programma accetta fino a qui, il test lo controlla
MAX_SCELTE = 25

# Codici dei motivi (il programma ha il testo di ciascuno nelle sue lingue).
M_LIVELLO = "livello"
M_PERMESSO = MOTIVO_PERMESSO_DISCORD
M_INTEGRAZIONI = MOTIVO_INTEGRAZIONI
M_MODULO_SPENTO = "modulo_spento"
M_PREMIUM = "premium"
M_LIVELLO_FUNZIONE = "livello_funzione"
M_BLOCCATO = "bloccato"
M_POLITICA = {
    pol.MOTIVO_COMANDO_OFF: "comando_spento",
    pol.MOTIVO_UTENTE_IGNORATO: "utente_ignorato",
    pol.MOTIVO_CANALE_VIETATO: "canale_vietato",
    pol.MOTIVO_CANALE_NON_PERMESSO: "canale_non_permesso",
    pol.MOTIVO_RUOLO_RICHIESTO: "ruolo_richiesto",
}


def _richiesta(bot, guild, membro, canale, permessi, comando) -> Any:
    """Ciò che i controlli veri leggono da un'interazione, senza un'interazione (la persona non sta usando il comando)."""
    return SimpleNamespace(
        guild=guild, guild_id=guild.id, user=membro, channel=canale, channel_id=getattr(canale, "id", None),
        client=bot, command=comando, type=discord.InteractionType.application_command, permissions=permessi,
        is_guild_integration=lambda: True,
    )


def _tipo(parametro) -> str:
    return getattr(parametro.type, "name", str(parametro.type)).lower()


def _opzioni(info: ricerca.ComandoInfo, lingua: str) -> list[dict]:
    comando = info.comando
    nomi = nomi_opzioni_del_comando(comando, lingua) if lingua != DEFAULT_LANGUAGE else {}
    percorso = percorso_vero(comando)
    risultato = []
    for p in list(getattr(comando, "parameters", ()))[:25]:
        descrizione = (parametro_tradotto(percorso, p.name, lingua) if lingua != DEFAULT_LANGUAGE else None) or str(p.description or "")
        scelte = [
            {"nome": (scelta_tradotta(str(c.name), lingua) if lingua != DEFAULT_LANGUAGE else None) or str(c.name), "valore": c.value}
            for c in list(p.choices or [])[:MAX_SCELTE]
        ]
        # Ciò che è come di solito (nessuna scelta, nome non tradotto, non facoltativa a ricerca) non si manda: sono ~1000 comandi.
        voce = {"nome": nomi.get(p.name, p.name), "tipo": _tipo(p), "obbligatoria": bool(p.required)}
        if voce["nome"] != p.name:
            voce["nome_it"] = p.name
        if descrizione:
            voce["descrizione"] = descrizione
        if scelte:
            voce["scelte"] = scelte
        if getattr(p, "autocomplete", False):
            voce["ricerca"] = True
        for chiave in ("min_value", "max_value"):
            valore = getattr(p, chiave, None)
            if valore is not None:
                voce["minimo" if chiave == "min_value" else "massimo"] = valore
        risultato.append(voce)
    return risultato


class _Contesto:
    """Le risposte che non cambiano da un comando all'altro, lette una volta sola per richiesta."""

    def __init__(self, bot, guild, membro, canale) -> None:
        self.bot, self.guild, self.membro, self.canale = bot, guild, membro, canale
        self.permessi = canale.permissions_for(membro) if canale is not None else membro.guild_permissions
        self.politica: pol.Politica | None = None
        self.bloccato = False
        self.moduli: dict[str, bool] = {}
        self.premium: dict[str, bool] = {}
        self.livelli: dict[tuple, bool] = {}
        self.funzioni: dict[str, bool] = {}

    async def prepara(self) -> None:
        self.bloccato = await blacklist_repo.is_user_blacklisted(self.membro.id)
        self.politica = await pol.leggi_politica(self.guild.id)

    def _canali(self) -> list[int]:
        return pol._canali_dell_interazione(_richiesta(self.bot, self.guild, self.membro, self.canale, self.permessi, None))

    def _esente(self) -> bool:
        return pol._e_esente(_richiesta(self.bot, self.guild, self.membro, self.canale, self.permessi, None))


async def motivi_del_comando(ctx: _Contesto, info: ricerca.ComandoInfo) -> list[dict]:
    """Perché questa persona non può usare il comando qui (vuoto = può). Un motivo è {codice, dettaglio}."""
    if ctx.bloccato:
        return [{"codice": M_BLOCCATO, "dettaglio": None}]
    comando = info.comando
    percorso = percorso_vero(comando)
    motivi: list[dict] = []
    richiesta = _richiesta(ctx.bot, ctx.guild, ctx.membro, ctx.canale, ctx.permessi, comando)
    azione = AZIONI_DEI_COMANDI.get(percorso)
    for livello in dict.fromkeys(info.livelli):
        chiave = (livello, azione)
        if chiave not in ctx.livelli:
            ctx.livelli[chiave] = bool(await puo_usare(richiesta, livello))
        if not ctx.livelli[chiave]:
            motivi.append({"codice": M_LIVELLO, "dettaglio": livello.value})
    radice = comando
    while getattr(radice, "parent", None) is not None:
        radice = radice.parent
    motivo_discord = await negato_da_discord(
        ctx.bot, ctx.guild, ctx.membro, ctx.canale, ctx.permessi, comando, se_ignoto=False
    )
    if motivo_discord is not None:
        richiesti = getattr(radice, "default_permissions", None)
        nomi = [n for n, v in richiesti if v] if richiesti is not None and motivo_discord == M_PERMESSO else None
        motivi.append({"codice": motivo_discord, "dettaglio": nomi})
    if info.moduli:
        for modulo in info.moduli:
            if modulo not in ctx.moduli:
                ctx.moduli[modulo] = bool(await db.is_module_active_for_guild(ctx.guild.id, modulo))
        if not any(ctx.moduli[m] for m in info.moduli):
            motivi.append({"codice": M_MODULO_SPENTO, "dettaglio": info.moduli[0]})
        for modulo in info.moduli:
            if modulo not in ctx.premium:
                ctx.premium[modulo] = bool(
                    registry.is_module_premium(modulo)
                    and not await guild_has_premium_access(ctx.guild.id, modulo, bot=ctx.bot)
                )
            if ctx.premium[modulo]:
                motivi.append({"codice": M_PREMIUM, "dettaglio": modulo})
                break
    funzione = livelli_funzione.funzione_del_comando(percorso)
    if funzione is not None:
        livello_f = livelli_funzione.livello_di(funzione)
        if livello_f != livelli_funzione.GRATUITO:
            if funzione not in ctx.funzioni:
                ctx.funzioni[funzione] = bool(await livelli_funzione.ha_livello(richiesta, livello_f, funzione))
            if not ctx.funzioni[funzione]:
                motivi.append({"codice": M_LIVELLO_FUNZIONE, "dettaglio": livello_f})
    politica = ctx.politica
    if politica is not None and not politica.vuota:
        motivo = pol.valuta(
            politica, percorso=percorso, canali=ctx._canali(), ruoli=[r.id for r in getattr(ctx.membro, "roles", ())],
            user_id=ctx.membro.id, esente=ctx._esente(),
        )
        # Senza canale scelto le regole sui canali non si possono valutare: non contano.
        if motivo is not None and not (ctx.canale is None and motivo in (pol.MOTIVO_CANALE_NON_PERMESSO, pol.MOTIVO_CANALE_VIETATO)):
            motivi.append({"codice": M_POLITICA[motivo], "dettaglio": None})
    return motivi


def _scheda(info: ricerca.ComandoInfo, lingua: str, *, con_aiuto: bool) -> dict:
    """Ciò che è uguale per tutti: nome, descrizione, opzioni (e la spiegazione lunga, solo per la wiki)."""
    percorso = percorso_vero(info.comando)
    tradotta = lingua != DEFAULT_LANGUAGE
    scheda = {
        "percorso": percorso, "nome": percorso_localizzato(percorso, lingua),
        "descrizione": (descrizione_tradotta(percorso, lingua) if tradotta else None) or info.descrizione,
        "opzioni": _opzioni(info, lingua),
    }
    if con_aiuto and (aiuto := aiuto_comando(percorso, lingua)):
        scheda["aiuto"] = aiuto[:MAX_AIUTO]
    return scheda


async def elenco(bot, guild: discord.Guild, membro: discord.Member, canale, lingua: str, *, e_owner: bool) -> dict:
    """L'indice dei comandi per `membro` nel server (e nel canale, se dato), nella lingua."""
    albero = bot.tree
    info = ricerca.raccogli_comandi(albero.get_commands())
    if guild.id == config.MAIN_GUILD_ID:
        info += ricerca.raccogli_comandi(albero.get_commands(guild=guild))
    if not e_owner:
        info = [i for i in info if not e_gruppo_owner(i.percorso)]
    ctx = _Contesto(bot, guild, membro, canale)
    await ctx.prepara()
    alias_per_percorso: dict[str, list[str]] = {}
    for nome, percorso in sorted((await alias_servizio.alias_efficaci(guild.id)).items()):
        alias_per_percorso.setdefault(percorso, []).append(nome)
    famiglie: dict[str, list[dict]] = {}
    for i in sorted(info, key=lambda c: c.percorso):
        motivi = await motivi_del_comando(ctx, i)
        scheda = _scheda(i, lingua, con_aiuto=False)
        scheda.update(alias=alias_per_percorso.get(i.percorso, []), puoi=not motivi, motivi=motivi)
        famiglie.setdefault(i.gruppo, []).append(scheda)
    return {
        "lingua": lingua, "server": str(guild.id), "canale": str(canale.id) if canale is not None else None,
        "prefissi": list(await alias_servizio.prefissi_server(guild.id)),
        "famiglie": [
            {"nome": nome, "nome_mostrato": percorso_localizzato(nome, lingua), "comandi": comandi}
            for nome, comandi in sorted(famiglie.items())
        ],
    }


def wiki(bot, lingua: str, url_pannello: str | None) -> dict:
    """Le pagine della wiki (una per comando, senza i permessi di nessuno) nella lingua, con l'indirizzo di quella del pannello."""
    famiglie: dict[str, list[dict]] = {}
    for i in sorted((i for i in ricerca.raccogli_comandi(bot.tree.get_commands()) if not e_gruppo_owner(i.percorso)), key=lambda c: c.percorso):
        scheda = _scheda(i, lingua, con_aiuto=True)
        scheda["pagina"] = f"{url_pannello}/wiki/{scheda['percorso'].replace(' ', '/')}" if url_pannello else None
        famiglie.setdefault(i.gruppo, []).append(scheda)
    return {
        "lingua": lingua,
        "famiglie": [
            {"nome": nome, "nome_mostrato": percorso_localizzato(nome, lingua), "comandi": comandi}
            for nome, comandi in sorted(famiglie.items())
        ],
    }
