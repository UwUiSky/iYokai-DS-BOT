"""
cogs/utility/server_stats.py
================================
Server Stats: `/utility serverstats` mostra i numeri del server, i grafici (messaggi, vocale, canale, membro,
membri nel tempo, ingressi e uscite, online), le classifiche, la ritenzione e le fonti degli ingressi; si può
avere anche il CSV. Due menu col tasto destro (membro, canale). Solo chi ha il permesso scelto dall'admin vede.
Funzioni coperte: SPEC §14.18; STA-001..005, 007, 008, 010, 011, 013..024, 053..056
Dipende da: core/repositories/activity_stats_repo.py (conteggi), core/utilita/server_stats_image.py (grafici)
"""

from __future__ import annotations

import io
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands

from core.command_groups import CogConGruppi, comando_di_gruppo
from core.database import db
from core.i18n import lingua_interazione, lingua_risposta, t, testo_per
from core.ui_base import BaseView
from core.premium import PremiumModule, registry
from core.repositories.activity_stats_repo import activity_stats_repo
from core.repositories.citazioni_repo import comandi_uso_repo
from core.repositories.event_log_repo import event_log_repo
from core.repositories.invite_stats_repo import invite_stats_repo
from core.safe_image import run_image_task
from core.server_stats_image import render_bar_chart, render_growth_chart, render_line_chart
from core.activity_stats_logic import per_giorno_settimana
from core.server_stats_logic import (
    compute_daily_net_change,
    fill_missing_days,
    ritenzione,
    tabella_in_csv,
    totale_membri_per_giorno,
)

MODULE_SERVER_STATS = "server_stats"
DEFAULT_DAYS = 14


VISTE = {
    "crescita": "Crescita netta dei membri",
    "ingressi": "Ingressi per giorno",
    "uscite": "Uscite per giorno",
    "canali": "Canali più attivi",
    "membri": "Membri più attivi",
    "ore": "Attività per ora del giorno",
    "giorni-settimana": "Attività per giorno della settimana",
    "membro": "Attività di un membro",
    "panoramica": "Panoramica del server",
    "messaggi": "Messaggi per giorno",
    "vocale": "Minuti in vocale per giorno",
    "canale": "Attività di un canale",
    "totale-membri": "Numero di membri nel tempo",
    "ingressi-uscite": "Ingressi e uscite insieme",
    "ritenzione": "Chi resta dopo l'ingresso",
    "fonti": "Da dove arrivano i nuovi membri",
    "inviti": "Inviti e invitanti migliori",
    "online": "Membri online nel tempo",
    "giochi": "A cosa giocano i membri",
}
RIGHE_CLASSIFICA = 10
PERIODI_BOTTONI = (7, 30, 90)
_NESSUNA_MENZIONE = discord.AllowedMentions.none()
MAX_GIORNI = 90
NOME_ANONIMO_CHIAVE = "stv_anonimo"


@dataclass
class Vista:
    """Il risultato di una vista: l'embed, il grafico (PNG) e i numeri in forma di tabella (per il CSV)."""

    embed: discord.Embed
    png: bytes | None = None
    intestazione: list[str] = field(default_factory=list)
    righe: list[list] = field(default_factory=list)


def _canale_visibile(guild: discord.Guild, canale_id: int, membro: discord.Member) -> bool:
    canale = guild.get_channel(canale_id)
    return canale is None or canale.permissions_for(membro).view_channel


def puo_vedere(membro, view_roles: list[int]) -> bool:
    """STA-013: chi gestisce il server vede sempre; se l'admin ha scelto dei ruoli, solo chi ne ha uno."""
    if not view_roles:
        return True
    permessi = getattr(membro, "guild_permissions", None)
    if permessi is not None and (permessi.administrator or permessi.manage_guild):
        return True
    return bool({r.id for r in getattr(membro, "roles", ())} & set(view_roles))


async def _eventi_giornalieri(guild_id: int, since: datetime, tipo: str) -> dict:
    eventi = await event_log_repo.get_events_by_type_since(guild_id, tipo, since)
    conteggi: dict = {}
    for e in eventi:
        conteggi[e.created_at.date()] = conteggi.get(e.created_at.date(), 0) + 1
    return conteggi


def _campi_server(embed: discord.Embed, guild: discord.Guild, ruolo, _, lingua: str = "it") -> None:
    embed.add_field(name=_("membri"), value=str(guild.member_count), inline=True)
    embed.add_field(
        name=_("canali"),
        value=(
            t("server_stats_testo_vocali_forum_stage_categorie", lingua, p1=len(guild.text_channels), p2=len(guild.voice_channels), p3=len(guild.forums), p4=len(guild.stage_channels), p5=len(guild.categories))
        ),
        inline=True,
    )
    embed.add_field(name=_("ruoli"), value=str(len(guild.roles)), inline=True)
    embed.add_field(name=t("server_stats_emoji", lingua), value=f"{len(guild.emojis)} / {guild.emoji_limit}", inline=True)
    embed.add_field(name=t("server_stats_boost", lingua), value=t("server_stats_livello_boost", lingua, premium_tier=guild.premium_tier, premium_subscription_count=guild.premium_subscription_count), inline=True)
    embed.add_field(name=_("creato_il"), value=discord.utils.format_dt(guild.created_at, style="D"), inline=True)
    if ruolo is not None:
        con = len(ruolo.members)
        embed.add_field(name=_("con_ruolo", nome=ruolo.name[:60]), value=_("con_senza", con=con, senza=max(0, guild.member_count - con)), inline=False)
    if guild.icon is not None:
        embed.set_thumbnail(url=guild.icon.url)


async def _chiavi_anonime(ids: list[int]) -> set[int]:
    """STA-028: chi ha scelto di comparire come «utente anonimo»."""
    return await activity_stats_repo.anonymous_among(ids)


@dataclass
class _Richiesta:
    """Una vista da disegnare: cosa, per quanto tempo, per chi. `esito` si riempie strada facendo."""

    guild: discord.Guild
    vista: str
    giorni: int
    metrica: str
    ruolo: discord.Role | None
    utente: discord.Member | None
    visti_da: discord.Member | None
    canale: object
    presenze: bool
    lingua: str
    esito: Vista = None

    def __post_init__(self) -> None:
        self.adesso = datetime.now(timezone.utc)
        self.giorni = max(1, min(self.giorni, MAX_GIORNI))
        self.since = self.adesso - timedelta(days=self.giorni)
        self.dal = (self.adesso - timedelta(days=self.giorni - 1)).date()
        self.serie_giorni = [self.dal + timedelta(days=i) for i in range((self.adesso.date() - self.dal).days + 1)]
        embed = discord.Embed(title=f"📊 {self._('vista_' + self.vista)} — {self.guild.name}"[:256], color=discord.Color.blurple())
        embed.set_footer(text=self._("ultimi_giorni", giorni=self.giorni))
        self.esito = Vista(embed)

    def _(self, chiave: str, **valori) -> str:
        return t(f"stv_{chiave}", self.lingua, **valori)

    @property
    def embed(self) -> discord.Embed:
        return self.esito.embed

    @property
    def unita(self) -> str:
        return self._(f"unita_{self.metrica}")

    def tabella(self, intestazione: list[str], righe: list[list]) -> None:
        self.esito.intestazione, self.esito.righe = intestazione, righe

    def testo(self, righe) -> None:
        self.embed.description = "\n".join(righe) or self._("nessun_dato")

    def asse(self, per_giorno: dict) -> list[int]:
        return [per_giorno.get(g, 0) for g in self.serie_giorni]

    async def grafico(self, disegna, *dati) -> None:
        self.esito.png = await run_image_task(disegna, *dati)

    async def grafico_giorni(self, per_giorno: dict, titolo: str) -> None:
        valori = self.asse(per_giorno)
        await self.grafico(render_bar_chart, [g.strftime("%d/%m") for g in self.serie_giorni], valori, titolo)
        self.tabella(["giorno", "valore"], [[g.isoformat(), v] for g, v in zip(self.serie_giorni, valori)])

    async def eventi(self, tipo: str) -> dict:
        return await _eventi_giornalieri(self.guild.id, self.since, tipo)


async def _vista_comandi(r: _Richiesta) -> None:
    """Comandi più usati (D69 B16): la classifica vale per tutte le viste."""
    top = await comandi_uso_repo.piu_usati(r.guild.id, r.dal, RIGHE_CLASSIFICA)
    r.testo(f"{i}. `/{c}` — **{n}** {r.unita}" for i, (c, n) in enumerate(top, 1))
    r.tabella(["comando", "usi"], [[c, n] for c, n in top])


async def _vista_crescita(r: _Richiesta) -> None:
    if r.vista == "crescita":
        entrati = await event_log_repo.get_events_by_type_since(r.guild.id, "member_join", r.since)
        usciti = await event_log_repo.get_events_by_type_since(r.guild.id, "member_remove", r.since)
        grezze = compute_daily_net_change(
            [(e.created_at, "member_join") for e in entrati] + [(e.created_at, "member_remove") for e in usciti]
        )
    elif r.vista == "ingressi":
        grezze = await r.eventi("member_join")
    else:
        grezze = {g: -n for g, n in (await r.eventi("member_remove")).items()}
    serie = fill_missing_days(grezze, start=r.since.date(), end=r.adesso.date())
    await r.grafico(render_growth_chart, serie, r._("grafico_ultimi_giorni", vista=r._("vista_" + r.vista), giorni=r.giorni))
    r.tabella(["giorno", "variazione"], [[g.isoformat(), v] for g, v in sorted(serie.items())])
    _campi_server(r.embed, r.guild, r.ruolo, r._, lingua=await lingua_risposta(r.guild.id, pubblica=True))


async def _canali_attivi(r: _Richiesta, metrica: str) -> list[tuple[int, int]]:
    """I canali più attivi. Chi guarda non vede nomi e numeri dei canali che non può aprire."""
    top = await activity_stats_repo.top_channels(r.guild.id, r.dal, metrica, RIGHE_CLASSIFICA * 5)
    return [(c, n) for c, n in top if r.visti_da is None or _canale_visibile(r.guild, c, r.visti_da)][:RIGHE_CLASSIFICA]


async def _vista_panoramica(r: _Richiesta) -> None:
    """STA-001"""
    messaggi = await activity_stats_repo.by_day(r.guild.id, r.dal, "messages")
    vocale = await activity_stats_repo.by_day(r.guild.id, r.dal, "voice_minutes")
    entrati, usciti = await r.eventi("member_join"), await r.eventi("member_remove")
    r.embed.add_field(name=r._("membri"), value=str(r.guild.member_count), inline=True)
    for nome, valori in (("messaggi", messaggi), ("minuti_vocale", vocale), ("ingressi", entrati), ("uscite", usciti)):
        r.embed.add_field(name=r._(nome), value=str(sum(valori.values())), inline=True)
    top = await _canali_attivi(r, "messages")
    if top:
        r.embed.add_field(name=r._("canale_top"), value=f"<#{top[0][0]}> ({top[0][1]})", inline=True)
    await r.grafico_giorni(messaggi, r._("titolo_messaggi"))
    r.tabella(
        ["giorno", "messaggi", "minuti_vocale", "ingressi", "uscite"],
        [[g.isoformat(), *(v.get(g, 0) for v in (messaggi, vocale, entrati, usciti))] for g in r.serie_giorni],
    )


async def _vista_per_giorno(r: _Richiesta) -> None:
    """Messaggi o minuti in vocale (STA-002, 003, 014, 015); per la voce anche lo stato (STA-006)."""
    misura = "messages" if r.vista == "messaggi" else "voice_minutes"
    per_giorno = await activity_stats_repo.by_day(r.guild.id, r.dal, misura)
    r.embed.description = r._("totale_periodo", n=sum(per_giorno.values()), unita=r._("unita_" + misura))
    if misura == "voice_minutes":
        stati = await activity_stats_repo.voice_states(r.guild.id, r.dal)
        r.embed.add_field(name=r._("per_stato"), value=r._("stati", **stati), inline=False)
    await r.grafico_giorni(per_giorno, f"{r._('unita_' + misura)} — {r.giorni}")


async def _vista_canale(r: _Richiesta) -> None:
    """STA-004, 016"""
    if r.canale is None:
        r.embed.description = r._("scegli_canale")
        return
    if r.visti_da is not None and not r.canale.permissions_for(r.visti_da).view_channel:
        r.embed.description = r._("canale_non_visibile")
        return
    vocale = isinstance(r.canale, (discord.VoiceChannel, discord.StageChannel))
    misura = "voice_minutes" if r.metrica == "messages" and vocale else r.metrica
    per_giorno = await activity_stats_repo.by_day_for_channel(r.guild.id, r.canale.id, r.dal, misura)
    totale = r._("totale_periodo", n=sum(per_giorno.values()), unita=r._("unita_" + misura))
    r.embed.description = f"{r.canale.mention}: {totale}"
    await r.grafico_giorni(per_giorno, r._("unita_" + misura) + " — " + getattr(r.canale, "name", "")[:40])


async def _vista_canali(r: _Richiesta) -> None:
    top = await _canali_attivi(r, r.metrica)
    r.testo(f"{i}. <#{c}> — **{n}** {r.unita}" for i, (c, n) in enumerate(top, 1))
    r.tabella(["canale_id", "valore"], [[c, n] for c, n in top])


async def _vista_membri(r: _Richiesta) -> None:
    solo = {m.id for m in r.ruolo.members} if r.ruolo is not None else None
    top = await activity_stats_repo.top_members(r.guild.id, r.dal, r.metrica, RIGHE_CLASSIFICA, solo_utenti=solo)
    anonimi = await _chiavi_anonime([u for u, _n in top])
    r.testo(f"{i}. {_chi(r, u, anonimi)} — **{n}** {r.unita}" for i, (u, n) in enumerate(top, 1))
    r.tabella(["posizione", "membro_id", "valore"], [[i, 0 if u in anonimi else u, n] for i, (u, n) in enumerate(top, 1)])
    if r.ruolo is not None:
        r.embed.set_footer(text=r._("solo_ruolo", nome=r.ruolo.name[:60]))


def _chi(r: _Richiesta, user_id: int, anonimi: set[int]) -> str:
    """STA-028: chi ha scelto l'anonimato non si nomina."""
    return r._("anonimo") if user_id in anonimi else f"<@{user_id}>"


async def _vista_ore(r: _Richiesta) -> None:
    ore = await activity_stats_repo.by_hour(r.guild.id, r.dal, r.metrica)
    await r.grafico(render_bar_chart, [str(h) for h in range(24)], ore, r._("grafico_per_ora", unita=r.unita))
    r.tabella(["ora_utc", "valore"], [[h, v] for h, v in enumerate(ore)])
    r.embed.set_footer(text=r._("ultimi_giorni_utc", giorni=r.giorni))


async def _vista_giorni_settimana(r: _Richiesta) -> None:
    nomi = [r._(f"giorno_{n}") for n in range(7)]
    totali = per_giorno_settimana(await activity_stats_repo.by_day(r.guild.id, r.dal, r.metrica))
    await r.grafico(render_bar_chart, nomi, totali, r._("grafico_per_giorno_settimana", unita=r.unita))
    r.tabella(["giorno_settimana", "valore"], [[n, v] for n, v in zip(nomi, totali)])


async def _vista_membro(r: _Richiesta) -> None:
    """STA-005 (anche le proprie), 017. STA-028: un anonimo non si vede nemmeno guardando il singolo membro."""
    chi = r.utente or r.visti_da
    if chi is None:
        r.embed.description = r._("scegli_membro")
        return
    if await activity_stats_repo.is_anonymous(chi.id) and (r.visti_da is None or r.visti_da.id != chi.id):
        r.embed.description = r._("membro_anonimo")
        return
    messaggi = await activity_stats_repo.member_total(r.guild.id, chi.id, r.dal, "messages")
    voce = await activity_stats_repo.member_total(r.guild.id, chi.id, r.dal, "voice_minutes")
    r.embed.description = r._("membro_totali", mention=chi.mention, mess=messaggi, voce=voce)
    stati = await activity_stats_repo.voice_states(r.guild.id, r.dal, chi.id)
    if any(stati.values()):
        r.embed.add_field(name=r._("per_stato"), value=r._("stati", **stati), inline=False)
    misura = r.metrica if r.metrica in ("messages", "voice_minutes") else "messages"
    per_giorno = await activity_stats_repo.by_day_for_member(r.guild.id, chi.id, r.dal, misura)
    await r.grafico_giorni(per_giorno, r._("unita_" + misura) + " — " + getattr(chi, "display_name", "")[:30])


async def _vista_membri_nel_tempo(r: _Richiesta) -> None:
    """STA-018, 019"""
    entrati, usciti = await r.eventi("member_join"), await r.eventi("member_remove")
    etichette = [g.strftime("%d/%m") for g in r.serie_giorni]
    if r.vista == "totale-membri":
        variazioni = {g: entrati.get(g, 0) - usciti.get(g, 0) for g in r.serie_giorni}
        totale = totale_membri_per_giorno(r.guild.member_count or 0, variazioni, r.dal, r.adesso.date())
        linee = [("membri", [totale[g] for g in r.serie_giorni])]
    else:
        linee = [("ingressi", r.asse(entrati)), ("uscite", r.asse(usciti))]
    await r.grafico(render_line_chart, etichette, [(r._(nome), valori) for nome, valori in linee], r._("vista_" + r.vista))
    colonne = zip(r.serie_giorni, *(valori for _nome, valori in linee))
    r.tabella(["giorno", *(nome for nome, _valori in linee)], [[g.isoformat(), *v] for g, *v in colonne])
    r.embed.add_field(name=r._("membri"), value=str(r.guild.member_count), inline=True)
    r.embed.set_footer(text=r._("da_registro", giorni=r.giorni))


async def _vista_ritenzione(r: _Richiesta) -> None:
    """STA-053"""
    async def chi_e_quando(tipo: str) -> list:
        eventi = await event_log_repo.get_events_by_type_since(r.guild.id, tipo, r.since)
        return [(e.target_user_id, e.created_at) for e in eventi if e.target_user_id]

    dati = ritenzione(await chi_e_quando("member_join"), await chi_e_quando("member_remove"), r.adesso)
    r.embed.description = r._("ritenzione_testo", **dati) if dati["ingressi"] else r._("nessun_dato")
    if dati["dopo_7g_restano"] is not None:
        r.embed.add_field(name=r._("dopo_7g"), value=f"{dati['dopo_7g_restano']}%", inline=False)
    r.tabella(list(dati.keys()), [list(dati.values())])


async def _vista_fonti(r: _Richiesta) -> None:
    """STA-054"""
    fonti = await invite_stats_repo.per_fonte_dal(r.guild.id, r.since)
    totale = sum(fonti.values())

    def nome(k: str) -> str:
        return r._("fonte_" + k) if k in ("normale", "vanity", "personale", "sconosciuto") else k[:30]

    r.testo(f"**{nome(k)}** — {n} ({round(100 * n / totale)}%)" for k, n in sorted(fonti.items(), key=lambda x: -x[1]))
    r.tabella(["fonte", "ingressi"], [[k, n] for k, n in sorted(fonti.items())])


async def _vista_inviti(r: _Richiesta) -> None:
    """STA-055"""
    invitanti, codici = await invite_stats_repo.top_nel_periodo(r.guild.id, r.since)
    anonimi = await _chiavi_anonime([u for u, _n in invitanti])
    persone = [f"{i}. {_chi(r, u, anonimi)} — **{n}**" for i, (u, n) in enumerate(invitanti, 1)]
    link = [f"{i}. `{c[:32].replace('`', '')}` — **{n}**" for i, (c, n) in enumerate(codici, 1)]
    for nome, righe in (("invitanti", persone), ("codici", link)):
        r.embed.add_field(name=r._(nome), value="\n".join(righe) or r._("nessun_dato"), inline=False)
    r.tabella(
        ["tipo", "id_o_codice", "ingressi"],
        [["invitante", 0 if u in anonimi else u, n] for u, n in invitanti] + [["codice", c, n] for c, n in codici],
    )


async def _vista_online(r: _Richiesta) -> None:
    """STA-008"""
    campioni = await activity_stats_repo.online_samples(r.guild.id, r.since)
    if not campioni:
        r.embed.description = r._("online_vuoto")
        return
    ore = [c[0].strftime("%d/%m %H") for c in campioni]
    await r.grafico(render_line_chart, ore, [(r._("online"), [c[1] for c in campioni])], r._("vista_online"))
    r.tabella(["ora_utc", "online"], [[c[0].isoformat(), c[1]] for c in campioni])


async def _vista_giochi(r: _Richiesta) -> None:
    """STA-007: una fotografia di adesso, non si salva nulla."""
    if not r.presenze:
        r.embed.description = r._("giochi_senza_intent")
        return
    conteggio = Counter(
        discord.utils.escape_markdown(discord.utils.escape_mentions(a.name))[:40]
        for m in r.guild.members if not m.bot for a in m.activities
        if a.type in (discord.ActivityType.playing, discord.ActivityType.competing) and getattr(a, "name", None)
    )
    top = sorted(conteggio.items(), key=lambda x: (-x[1], x[0]))[:RIGHE_CLASSIFICA]
    r.testo(f"{i}. **{n}** — {c}" for i, (n, c) in enumerate(top, 1))
    r.tabella(["gioco", "membri"], [[n, c] for n, c in top])
    r.embed.set_footer(text=r._("adesso"))


_DISEGNA = {
    "crescita": _vista_crescita, "ingressi": _vista_crescita, "uscite": _vista_crescita, "panoramica": _vista_panoramica,
    "messaggi": _vista_per_giorno, "vocale": _vista_per_giorno, "canale": _vista_canale, "canali": _vista_canali,
    "membri": _vista_membri, "membro": _vista_membro, "ore": _vista_ore, "giorni-settimana": _vista_giorni_settimana,
    "totale-membri": _vista_membri_nel_tempo, "ingressi-uscite": _vista_membri_nel_tempo, "ritenzione": _vista_ritenzione,
    "fonti": _vista_fonti, "inviti": _vista_inviti, "online": _vista_online, "giochi": _vista_giochi,
}


async def costruisci_vista(
    guild: discord.Guild,
    vista: str,
    giorni: int,
    metrica: str = "messages",
    ruolo: discord.Role | None = None,
    utente: discord.Member | None = None,
    visti_da: discord.Member | None = None,
    canale=None,
    presenze: bool = False,
    lingua: str = "it",
) -> Vista:
    """Embed, grafico e tabella di /utility serverstats per la vista scelta (STA-001..005, 009, 014..024, 053..055)."""
    r = _Richiesta(guild, vista, giorni, metrica, ruolo, utente, visti_da, canale, presenze, lingua)
    await (_vista_comandi if metrica == "comandi" else _DISEGNA[vista])(r)
    if r.esito.png is not None:
        r.embed.set_image(url="attachment://statistiche.png")
    return r.esito


async def costruisci_statistiche(
    guild: discord.Guild,
    vista: str,
    giorni: int,
    metrica: str = "messages",
    ruolo: discord.Role | None = None,
    utente: discord.Member | None = None,
    visti_da: discord.Member | None = None,
    canale=None,
    presenze: bool = False,
    lingua: str = "it",
) -> tuple[discord.Embed, discord.File | None]:
    """Embed (e grafico) di /utility serverstats per la vista scelta."""
    v = await costruisci_vista(guild, vista, giorni, metrica, ruolo, utente, visti_da, canale, presenze, lingua)
    return v.embed, (discord.File(io.BytesIO(v.png), filename="statistiche.png") if v.png else None)


def _b36(n: int | None) -> str:
    n = n or 0
    cifre = "0123456789abcdefghijklmnopqrstuvwxyz"
    out = ""
    while n:
        n, r = divmod(n, 36)
        out = cifre[r] + out
    return out or "0"


_SIGLA_METRICA = {"messages": "m", "voice_minutes": "v", "comandi": "c"}
_DA_SIGLA = {v: k for k, v in _SIGLA_METRICA.items()}


class _BottoneStat(discord.ui.DynamicItem[discord.ui.Button], template=(
    r"stv:(?P<v>[a-z\-]{3,20}):(?P<g>\d{1,2}):(?P<m>[mvc]):(?P<r>[0-9a-z]{1,13}):(?P<u>[0-9a-z]{1,13}):"
    r"(?P<c>[0-9a-z]{1,13}):(?P<a>[0-9a-z]{1,13}):(?P<x>[0-9a-z]{1,2})"
)):
    """STA-010: bottone che sopravvive al riavvio del bot. Tutto lo stato sta nel custom_id (≤ 100 caratteri);
    gli oggetti (ruolo, membro, canale) si ritrovano nel server dell'interazione, mai in un altro."""

    def __init__(self, dati: dict, azione: str, acceso: bool = False, lingua: str = "it") -> None:
        self.dati, self.azione = dati, azione
        etichetta = t("stv_btn_aggiorna", lingua) if azione == "r" else t("stv_btn_giorni", lingua, n=azione)
        codice = ":".join(["stv", dati["v"], str(dati["g"]), _SIGLA_METRICA.get(dati["m"], "m"), _b36(dati["r"]),
                           _b36(dati["u"]), _b36(dati["c"]), _b36(dati["a"]), azione])
        super().__init__(discord.ui.Button(
            label=etichetta, custom_id=codice,
            style=discord.ButtonStyle.primary if acceso else discord.ButtonStyle.secondary,
        ))

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        n = lambda k: int(match[k], 36) or None  # noqa: E731
        dati = {"v": match["v"], "g": int(match["g"]), "m": _DA_SIGLA[match["m"]], "r": n("r"), "u": n("u"), "c": n("c"), "a": n("a")}
        return cls(dati, match["x"], lingua=await lingua_interazione(interaction))

    async def callback(self, interaction: discord.Interaction) -> None:
        d = self.dati
        if interaction.user.id != d["a"]:
            await interaction.response.send_message(await testo_per(interaction, "serverstats_questi_bottoni_sono_di_chi"), ephemeral=True)
            return
        guild = interaction.guild
        if guild is None or d["v"] not in VISTE or not await _consenti(interaction, rispondi_ok=False):
            return
        await interaction.response.defer()
        giorni = d["g"] if self.azione == "r" else int(self.azione)
        ruolo = guild.get_role(d["r"]) if d["r"] else None
        utente = guild.get_member(d["u"]) if d["u"] else None
        canale = guild.get_channel(d["c"]) if d["c"] else None
        lingua = await lingua_interazione(interaction)
        presenze = bool(getattr(getattr(interaction.client, "intents", None), "presences", False))
        embed, file = await costruisci_statistiche(guild, d["v"], giorni, d["m"], ruolo, utente, interaction.user, canale, presenze, lingua)
        nuova = _PeriodoView(d["a"], guild, d["v"], giorni, d["m"], ruolo, utente, interaction.user, canale, lingua=lingua)
        await interaction.edit_original_response(
            embed=embed, attachments=[file] if file else [], view=nuova, allowed_mentions=_NESSUNA_MENZIONE
        )


class _PeriodoView(BaseView):
    """Bottoni sotto la risposta: periodo (7, 30, 90) e aggiorna. Persistenti (STA-010); li usa solo chi ha lanciato il comando."""

    def __init__(self, autore_id: int, guild, vista, giorni, metrica, ruolo, utente, visti_da=None,
                 canale=None, presenze: bool = False, lingua: str = "it") -> None:
        super().__init__(timeout=None)
        dati = {"v": vista, "g": giorni, "m": metrica if metrica in _SIGLA_METRICA else "messages",
                "r": getattr(ruolo, "id", None), "u": getattr(utente, "id", None), "c": getattr(canale, "id", None), "a": autore_id}
        self.giorni = giorni
        for periodo in PERIODI_BOTTONI:
            self.add_item(_BottoneStat(dati, str(periodo), periodo == giorni, lingua))
        self.add_item(_BottoneStat(dati, "r", lingua=lingua))


async def _consenti(interaction: discord.Interaction, rispondi_ok: bool = True) -> bool:
    """Modulo acceso e, se l'admin ha scelto dei ruoli, solo per loro (STA-013). Risponde da sé se rifiuta."""
    guild = interaction.guild
    if guild is None:
        await interaction.response.send_message(await testo_per(interaction, "guild_only_command"), ephemeral=True)
        return False
    if not await db.is_module_active_for_guild(guild.id, MODULE_SERVER_STATS):
        await interaction.response.send_message(await testo_per(interaction, "ping_questo_modulo_non_attivo_su"), ephemeral=True)
        return False
    imp = await activity_stats_repo.get_settings(guild.id)
    if not puo_vedere(interaction.user, imp.view_roles):
        await interaction.response.send_message(await testo_per(interaction, "serverstats_non_puoi_vedere"), ephemeral=True)
        return False
    return True


NOME_MENU_MEMBRO = "Statistiche del membro"
NOME_MENU_CANALE = "Statistiche del canale"
GIORNI_MENU = 30


class ServerStatsCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        # STA-011: i menu col tasto destro (Discord ha solo menu sull'utente e sul messaggio: quello del canale
        # si apre sul messaggio e mostra il canale che lo contiene)
        self._menu_membro = app_commands.ContextMenu(
            name=NOME_MENU_MEMBRO, callback=self.menu_membro, type=discord.AppCommandType.user,
            allowed_contexts=app_commands.AppCommandContext(guild=True, dm_channel=False, private_channel=False),
        )
        self._menu_canale = app_commands.ContextMenu(
            name=NOME_MENU_CANALE, callback=self.menu_canale, type=discord.AppCommandType.message,
            allowed_contexts=app_commands.AppCommandContext(guild=True, dm_channel=False, private_channel=False),
        )

    async def cog_load(self) -> None:
        await super().cog_load()
        self.bot.add_dynamic_items(_BottoneStat)
        self.bot.tree.add_command(self._menu_membro)
        self.bot.tree.add_command(self._menu_canale)

    async def cog_unload(self) -> None:
        self.bot.remove_dynamic_items(_BottoneStat)
        self.bot.tree.remove_command(NOME_MENU_MEMBRO, type=discord.AppCommandType.user)
        self.bot.tree.remove_command(NOME_MENU_CANALE, type=discord.AppCommandType.message)
        await super().cog_unload()

    def _presenze(self) -> bool:
        return bool(getattr(getattr(self.bot, "intents", None), "presences", False))

    async def _rispondi(self, interaction, vista, giorni, metrica="messages", ruolo=None, utente=None, canale=None, effimera=False) -> None:
        lingua = await lingua_interazione(interaction)
        embed, file = await costruisci_statistiche(
            interaction.guild, vista, giorni, metrica, ruolo, utente, interaction.user, canale, self._presenze(), lingua
        )
        view = _PeriodoView(interaction.user.id, interaction.guild, vista, giorni, metrica, ruolo, utente,
                            interaction.user, canale, self._presenze(), lingua)
        kwargs = {"embed": embed, "view": view, "allowed_mentions": _NESSUNA_MENZIONE}
        if file is not None:
            kwargs["file"] = file
        await interaction.followup.send(ephemeral=effimera, **kwargs)

    async def menu_membro(self, interaction: discord.Interaction, membro: discord.Member) -> None:
        if not await _consenti(interaction):
            return
        await interaction.response.defer(ephemeral=True)
        await self._rispondi(interaction, "membro", GIORNI_MENU, utente=membro, effimera=True)

    async def menu_canale(self, interaction: discord.Interaction, messaggio: discord.Message) -> None:
        if not await _consenti(interaction):
            return
        await interaction.response.defer(ephemeral=True)
        canale = messaggio.channel
        if not isinstance(canale, discord.abc.GuildChannel):  # un thread: si guarda il suo canale
            canale = getattr(canale, "parent", None) or canale
        await self._rispondi(interaction, "canale", GIORNI_MENU, canale=canale, effimera=True)

    @comando_di_gruppo(
        "utility",
        nome="serverstats",
        descrizione="Statistiche del server: crescita, attività dei canali e dei membri.",
    )
    @app_commands.describe(
        days="Quanti giorni indietro (default 14, massimo 90)",
        vista="Cosa mostrare (default: crescita)",
        metrica="Messaggi o minuti in vocale (per le viste di attività)",
        ruolo="Limita la classifica ai membri con questo ruolo, o conta chi lo ha",
        utente="Il membro, per la vista «Attività di un membro» (vuoto: tu)",
        canale="Il canale, per la vista «Attività di un canale»",
        formato="Grafico (predefinito) o file CSV con i numeri",
    )
    @app_commands.choices(
        vista=[app_commands.Choice(name=nome, value=chiave) for chiave, nome in VISTE.items()],
        metrica=[
            app_commands.Choice(name="Messaggi", value="messages"),
            app_commands.Choice(name="Minuti in vocale", value="voice_minutes"),
            app_commands.Choice(name="Comandi usati", value="comandi"),
        ],
        formato=[app_commands.Choice(name="Grafico", value="grafico"), app_commands.Choice(name="File CSV", value="csv")],
    )
    async def server_stats(
        self,
        interaction: discord.Interaction,
        days: app_commands.Range[int, 1, 90] = DEFAULT_DAYS,
        vista: app_commands.Choice[str] | None = None,
        metrica: app_commands.Choice[str] | None = None,
        ruolo: discord.Role | None = None,
        utente: discord.Member | None = None,
        canale: discord.abc.GuildChannel | None = None,
        formato: app_commands.Choice[str] | None = None,
    ) -> None:
        if not await _consenti(interaction):
            return
        guild = interaction.guild
        await interaction.response.defer()
        chiave = vista.value if vista is not None else "crescita"
        misura = metrica.value if metrica is not None else "messages"
        if formato is not None and formato.value == "csv":  # STA-056
            lingua = await lingua_interazione(interaction)
            v = await costruisci_vista(guild, chiave, days, misura, ruolo, utente, interaction.user, canale, self._presenze(), lingua)
            if not v.righe:
                await interaction.followup.send(await testo_per(interaction, "serverstats_csv_senza_tabella"), ephemeral=True)
                return
            dati = tabella_in_csv(v.intestazione, v.righe)
            await interaction.followup.send(
                embed=v.embed, file=discord.File(io.BytesIO(dati), filename=f"statistiche-{chiave}.csv"), allowed_mentions=_NESSUNA_MENZIONE
            )
            return
        await self._rispondi(interaction, chiave, days, misura, ruolo, utente, canale)


async def setup(bot: commands.Bot) -> None:
    registry.register(
        PremiumModule(
            name=MODULE_SERVER_STATS,
            display_name="Server Stats",
            category="utility",
            description="Statistiche del server: crescita, attività di canali e membri, ruoli per attività.",
            premium_capable=False,
        )
    )
    await bot.add_cog(ServerStatsCog(bot))
