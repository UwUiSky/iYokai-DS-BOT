"""
core/app/app_ponte.py
=====================
Il «ponte» tra iYokai App e il bot principale (D154): l'app è un'applicazione a parte e non entra nei server, ma dove
il bot principale è nel server (stesso processo) gli chiede di leggere la storia del canale e di scrivere come bot.
Un solo punto controlla tutto: bot nel server, permessi del bot nel canale, permessi veri dell'utente, politica dei
comandi del server. Senza ponte l'app resta com'è (1 risposta + 5 messaggi per interazione). Il principale non
riceve mai comandi dell'app: qui si usano solo la cache e la REST del suo client.
Funzioni coperte: SPEC §B (NF-36, #107)
Dipende da: core/comandi/command_policy.py, core/base/i18n.py
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import discord

from core.command_policy import leggi_politica, valuta
from core.i18n import testo_per

logger = logging.getLogger("iyokai.app_ponte")

MAX_LETTURA = 100  # una sola richiesta REST per lettura
MAX_MESSAGGIO = 1900  # sotto i 2000 caratteri di Discord
# Dove l'app non è nel server: la risposta + 5 messaggi successivi (errore 40094 al sesto).
MAX_MESSAGGI_INTERAZIONE = 6
NESSUNA_MENZIONE = discord.AllowedMentions.none()


@dataclass(frozen=True)
class Ponte:
    """Il bot principale (`client`), il server e il canale dove lavora, e chi lo chiede (`membro`)."""

    client: discord.Client
    guild: discord.Guild
    canale: discord.abc.Messageable
    membro: discord.Member
    utente_scrive: bool  # l'utente potrebbe scrivere lui stesso in quel canale


async def _membro(guild: discord.Guild, user_id: int) -> discord.Member | None:
    membro = guild.get_member(user_id)
    if membro is not None:
        return membro
    try:
        return await guild.fetch_member(user_id)
    except discord.HTTPException:  # non è nel server (404) o Discord non risponde: niente ponte
        return None


async def ponte_per(principale, guild_id: int | None, channel_id: int | None, user_id: int) -> Ponte | None:
    """Il ponte per un server, un canale e una persona (serve anche alla consegna dei promemoria, senza interazione).
    None se manca anche una sola condizione: bot principale nel server e nel canale, con i permessi per vedere,
    leggere la storia e scrivere; persona nel server e con il permesso di vedere il canale e leggerne la storia."""
    if principale is None or guild_id is None or channel_id is None:
        return None
    guild = principale.get_guild(guild_id)
    if guild is None or guild.me is None:
        return None
    canale = guild.get_channel_or_thread(channel_id)
    if canale is None or not hasattr(canale, "history"):
        return None
    mie = canale.permissions_for(guild.me)
    if not (mie.view_channel and mie.read_message_history and mie.send_messages):
        return None
    membro = await _membro(guild, user_id)
    if membro is None:
        return None
    sue = canale.permissions_for(membro)
    if not (sue.view_channel and sue.read_message_history):
        return None
    return Ponte(principale, guild, canale, membro, bool(sue.send_messages))


async def bot_nel_server(interaction: discord.Interaction) -> Ponte | None:
    """Il ponte per l'interazione dell'app (vedi `ponte_per`); None senza bot principale o fuori da un server."""
    principale = getattr(interaction.client, "bot_principale", None)
    return await ponte_per(principale, interaction.guild_id, interaction.channel_id, interaction.user.id)


def _id_canali(canale) -> list[int]:
    ids = [getattr(canale, "id", None), getattr(canale, "parent_id", None), getattr(canale, "category_id", None)]
    padre = getattr(canale, "parent", None)
    ids.append(getattr(padre, "category_id", None))
    return [i for i in ids if isinstance(i, int)]


async def motivo_politica(ponte: Ponte, percorso: str) -> str | None:
    """La chiave del motivo per cui la politica dei comandi del server vieta questa funzione qui, o None.
    Se la politica non si legge si lascia passare: una politica rotta non deve bloccare l'app."""
    from core.config import config

    try:
        politica = await leggi_politica(ponte.guild.id)
        permessi = getattr(ponte.membro, "guild_permissions", None)
        esente = (
            ponte.membro.id == config.OWNER_ID
            or ponte.guild.owner_id == ponte.membro.id
            or getattr(permessi, "manage_guild", False) is True
        )
        return valuta(
            politica, percorso=percorso, canali=_id_canali(ponte.canale),
            ruoli=[r.id for r in ponte.membro.roles], user_id=ponte.membro.id, esente=esente,
        )
    except Exception:  # noqa: BLE001
        logger.warning("Politica dei comandi non letta per il ponte (server %s).", ponte.guild.id, exc_info=True)
        return None


async def leggi_canale(
    canale, limite: int, *, prima: discord.abc.Snowflake | None = None,
    dopo: discord.abc.Snowflake | None = None, dal_piu_vecchio: bool = False,
) -> list[discord.Message]:
    """Fino a `MAX_LETTURA` messaggi di un canale letti con il client di chi chiama (per l'app: solo il DM con
    l'app; altrove la REST darebbe 403, che conta nel blocco per indirizzo). Se Discord rifiuta, lista vuota."""
    try:
        return [
            m async for m in canale.history(
                limit=min(max(limite, 1), MAX_LETTURA), before=prima, after=dopo, oldest_first=dal_piu_vecchio or None,
            )
        ]
    except (discord.HTTPException, AttributeError, TypeError):
        logger.warning("Storia del canale %s non letta.", getattr(canale, "id", "?"))
        return []


async def leggi_storia(ponte: Ponte, limite: int, **come) -> list[discord.Message]:
    """Come `leggi_canale`, ma letta dal bot principale nel canale del ponte."""
    return await leggi_canale(ponte.canale, limite, **come)


async def leggi_ultimi(ponte: Ponte, quanti: int) -> list[discord.Message]:
    """Gli ultimi `quanti` messaggi (al massimo 2 richieste), dal più recente: chi chiama li ordina come serve."""
    letti = await leggi_storia(ponte, min(quanti, MAX_LETTURA))
    if quanti > MAX_LETTURA and len(letti) == MAX_LETTURA:
        letti += await leggi_storia(ponte, quanti - MAX_LETTURA, prima=letti[-1])
    return letti


async def pubblica(ponte: Ponte, testo: str, *, menziona: int | None = None) -> bool:
    """Scrive nel canale come bot. Nessuna menzione, tranne `menziona` (l'utente che l'ha chiesto). False se Discord rifiuta."""
    menzioni = NESSUNA_MENZIONE if menziona is None else discord.AllowedMentions(
        users=[discord.Object(id=menziona)], everyone=False, roles=False, replied_user=False
    )
    try:
        await ponte.canale.send(testo[:2000], allowed_mentions=menzioni)
    except discord.HTTPException:
        return False
    return True


def spezza(testo: str, massimo: int = MAX_MESSAGGIO) -> list[str]:
    """Pezzi non più lunghi di `massimo`, spezzati a fine riga quando si può."""
    pezzi: list[str] = []
    attuale = ""
    for riga in testo.split("\n"):
        while len(riga) > massimo:
            if attuale:
                pezzi.append(attuale)
                attuale = ""
            pezzi.append(riga[:massimo])
            riga = riga[massimo:]
        if attuale and len(attuale) + 1 + len(riga) > massimo:
            pezzi.append(attuale)
            attuale = ""
        attuale = f"{attuale}\n{riga}" if attuale else riga
    if attuale.strip():
        pezzi.append(attuale)
    return [p for p in pezzi if p.strip()]


def testo_conversazione(messaggi: list, massimo: int) -> str:
    """«autore: testo» per riga, dal più vecchio al più nuovo; se non c'è posto per tutti restano i più recenti."""
    righe: list[str] = []
    totale = 0
    for m in reversed(messaggi):
        testo = " ".join((m.content or "").split())
        if not testo:
            continue
        riga = f"{m.author.display_name}: {testo}"[:massimo]
        if totale + len(riga) + 1 > massimo:
            break
        righe.append(riga)
        totale += len(riga) + 1
    return "\n".join(reversed(righe))


async def rispondi_lungo(interaction: discord.Interaction, testo: str, *, privata: bool, ponte: Ponte | None) -> None:
    """Manda un testo lungo dopo un `defer()`: i primi `MAX_MESSAGGI_INTERAZIONE` pezzi con l'interazione.
    Il resto lo scrive il bot nel canale solo se la risposta è pubblica (l'utente ha scelto «pubblica») e
    l'utente potrebbe scrivere lì; altrimenti si taglia e si dice perché."""
    pezzi = spezza(testo)
    dentro, fuori = pezzi[:MAX_MESSAGGI_INTERAZIONE], pezzi[MAX_MESSAGGI_INTERAZIONE:]
    if fuori and not (ponte is not None and not privata and ponte.utente_scrive):
        avviso = await testo_per(interaction, "app_ponte_troncato")
        dentro[-1] = f"{dentro[-1][:MAX_MESSAGGIO - len(avviso) - 1]}\n{avviso}"
        fuori = []
    for pezzo in dentro:
        await interaction.followup.send(pezzo, ephemeral=privata, allowed_mentions=NESSUNA_MENZIONE)
    for pezzo in fuori:
        if not await pubblica(ponte, pezzo):
            break
