"""
core/comandi/command_access.py
==============================
Chi può usare i gruppi di comandi (D24). UNA sola strada, usata dai
comandi e dal futuro pannello web (D16): decisione pura
(`decidi_accesso`), controllo per le interazioni (`controlla`,
`puo_usare`), `richiedi` per i comandi, `GruppoYokai` per i gruppi, e le
funzioni che leggono e scrivono i ruoli scelti dall'admin del server.
Funzioni coperte: NF-05 (issue #76), CFG-024 (azioni di moderazione date a un ruolo)
Dipende da: core/base/config.py (OWNER_ID), core/base/database.py (impostazioni)

REGOLA PER GLI AUTOCOMPLETE: discord.py NON esegue i controlli dei
comandi né dei gruppi sugli autocomplete. Ogni autocomplete di un comando
sotto un gruppo protetto (o con `richiedi`) va decorato con
`@autocomplete_protetto(Livello.X)`, con lo stesso livello del gruppo:
chi non può usare il comando riceve un elenco vuoto. Sotto un gruppo
protetto un sotto-gruppo deve essere un `GruppoYokai` (un `Group`
semplice viene rifiutato con TypeError).

Il rifiuto non risponde da solo: solleva `AccessoNegato`, che il gestore
globale degli errori (core/abbonamenti/premium.py) trasforma in UNA risposta effimera.
"""

from __future__ import annotations

import enum
import functools
import logging
from collections.abc import Iterable

import discord
from discord import app_commands

from core import moderation_permessi_azioni as permessi_azioni
from core.config import config
from core.database import db
from core.i18n import ErroreTesto, t

SETTING_ADMIN_ROLE = "admin_role_id"
SETTING_MOD_ROLE = "mod_role_id"
SETTING_MODBAN_ROLE = "modban_role_id"


class Livello(enum.Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MOD = "mod"
    MODBAN = "modban"
    SECURITY = "security"
    LOG = "log"
    FOUNDER = "founder"


class TipoRuolo(enum.Enum):
    """Ruoli del bot che l'admin sceglie nel passo di /admin-bot setup attiva."""

    ADMIN = SETTING_ADMIN_ROLE
    MOD = SETTING_MOD_ROLE
    MODBAN = SETTING_MODBAN_ROLE


CHIAVI_RUOLI = (SETTING_ADMIN_ROLE, SETTING_MOD_ROLE, SETTING_MODBAN_ROLE)


def ruolo_valido_per_server(guild: discord.Guild, ruolo_id) -> bool:
    """True se `ruolo_id` è un ruolo vero di questo server (non @everyone, che ha l'id del server)."""
    return (
        isinstance(ruolo_id, int)
        and not isinstance(ruolo_id, bool)
        and ruolo_id != guild.id
        and guild.get_role(ruolo_id) is not None
    )


# Per ogni livello del server: permesso di Discord che basta da solo e
# il tipo di ruolo del bot che vale al suo posto.
_REGOLE: dict[Livello, tuple[str, TipoRuolo]] = {
    Livello.ADMIN: ("manage_guild", TipoRuolo.ADMIN),
    Livello.SECURITY: ("administrator", TipoRuolo.ADMIN),
    Livello.LOG: ("manage_guild", TipoRuolo.ADMIN),
    Livello.MOD: ("moderate_members", TipoRuolo.MOD),
    Livello.MODBAN: ("ban_members", TipoRuolo.MODBAN),
}

_MESSAGGI: dict[Livello, str] = {
    Livello.OWNER: "Questo comando è riservato al proprietario del bot.",
    Livello.ADMIN: "Non puoi usare questo comando: serve il permesso «Gestisci server» o il ruolo admin del bot.",
    Livello.SECURITY: "Non puoi usare questo comando: serve il permesso «Amministratore» o il ruolo admin del bot.",
    Livello.LOG: "Non puoi usare questo comando: serve il permesso «Gestisci server» o il ruolo admin del bot.",
    Livello.MOD: "Non puoi usare questo comando: serve il permesso «Metti in timeout i membri» o il ruolo mod del bot.",
    Livello.MODBAN: "Non puoi usare questo comando: serve il permesso «Banna i membri» o il ruolo ban del bot.",
    Livello.FOUNDER: "Questo comando è riservato al proprietario del server.",
}
MESSAGGIO_SOLO_SERVER = "Questo comando si usa solo dentro un server."


class AccessoNegato(app_commands.CheckFailure):
    """Sollevata dal controllo. `messaggio` è il testo effimero per l'utente."""

    def __init__(self, livello: Livello | None = None, messaggio: str | None = None) -> None:
        self.livello = livello
        # Chiave del catalogo delle lingue (locales/): il gestore errori traduce con questa.
        self.chiave = "accesso_solo_server" if messaggio == MESSAGGIO_SOLO_SERVER else (
            f"accesso_{livello.value}" if livello is not None and messaggio is None else None
        )
        self.messaggio = messaggio or _MESSAGGI.get(livello, "Non puoi usare questo comando.")
        super().__init__(self.messaggio)


def decidi_accesso(
    livello: Livello,
    *,
    user_id: int,
    owner_bot_id: int,
    guild_owner_id: int | None,
    permessi: discord.Permissions,
    ruoli_utente_ids: Iterable[int],
    ruolo_configurato_id: int | None,
    ruolo_esiste: bool = True,
) -> bool:
    """
    Decisione pura, senza Discord. OWNER: solo l'ID dell'owner del bot.
    Gli altri livelli: permesso di Discord, OPPURE il ruolo configurato
    (se esiste ancora nel server), OPPURE proprietario del server.
    """
    if livello is Livello.OWNER:
        return user_id == owner_bot_id
    if livello is Livello.FOUNDER:  # D60: solo guild.owner_id, né permessi né ruoli
        return guild_owner_id is not None and user_id == guild_owner_id
    permesso, _ = _REGOLE[livello]
    if guild_owner_id is not None and user_id == guild_owner_id:
        return True
    if getattr(permessi, permesso):
        return True
    return bool(
        ruolo_configurato_id is not None
        and ruolo_esiste
        and ruolo_configurato_id in set(ruoli_utente_ids)
    )


# ----------------------------------------------------------------------
# Ruoli configurati (D16: un solo punto, usato da comandi e pannello)
# ----------------------------------------------------------------------
async def leggi_ruolo(guild_id: int, tipo: TipoRuolo) -> int | None:
    """
    ID del ruolo configurato, o None se non c'è. Un valore corrotto
    (non numerico, <= 0) o uguale all'id del server (@everyone) vale
    "non configurato": restano i permessi di Discord.
    """
    valore = await db.get_guild_setting(guild_id, tipo.value)
    if not isinstance(valore, int) or isinstance(valore, bool) or valore <= 0 or valore == guild_id:
        return None
    return valore


# #148: chi vuole sapere quando l'admin cambia un ruolo (oggi: la scrittura dei permessi
# dei comandi su Discord, core/comandi/command_permissions.py) si registra qui. Un errore del
# callback non impedisce di salvare il ruolo.
_dopo_imposta_ruolo = None


def registra_dopo_imposta_ruolo(callback) -> None:
    """`callback(guild, tipo, ruolo_vecchio_id, ruolo_nuovo_id)` async; None per toglierlo."""
    global _dopo_imposta_ruolo
    _dopo_imposta_ruolo = callback


class RuoloAdminNegato(ErroreTesto):
    """Chi scrive non può scegliere il ruolo admin del bot (D28). Il testo è la chiave `impval_ruolo_admin`."""

    def __init__(self) -> None:
        super().__init__("impval_ruolo_admin")


def errore_ruolo_admin(
    guild: discord.Guild, autore: discord.Member | None, vecchio: int | None, nuovo, lingua: str = "it"
) -> str | None:
    """
    D28: il ruolo admin del bot vale anche per il livello SECURITY
    («Amministratore»). Metterne uno nuovo (diverso da quello attuale)
    richiede «Amministratore» o la proprietà del server; toglierlo no.
    Restituisce il motivo del rifiuto, o None. Punto unico per pannello,
    `/admin-bot-config import` e `/admin-bot-config rollback`.
    """
    if nuovo is None or nuovo == vecchio:
        return None
    if autore is not None and (autore.id == guild.owner_id or autore.guild_permissions.administrator):
        return None
    return t("impval_ruolo_admin", lingua)


# Voce 3 del blocco A: un ruolo mod o ban del bot lo sceglie solo chi ha GIÀ su Discord il permesso
# che quel ruolo darebbe (come D28 per l'admin). Altrimenti un helper si darebbe il ban da solo.
PERMESSO_PER_TIPO_RUOLO = {TipoRuolo.MOD: "moderate_members", TipoRuolo.MODBAN: "ban_members"}
def chiave_messaggio_ruolo_bot(tipo: "TipoRuolo") -> str:
    """La chiave del testo che spiega perché un ruolo mod o ban del bot non si può scegliere."""
    return f"accesso_ruolo_bot_{tipo.name.lower()}"


class RuoloBotNegato(ErroreTesto):
    """Chi scrive non ha su Discord il permesso che il ruolo mod o ban del bot darebbe ad altri."""

    def __init__(self, tipo: "TipoRuolo") -> None:
        self.tipo = tipo
        super().__init__(chiave_messaggio_ruolo_bot(tipo))


def errore_ruolo_bot(
    guild: discord.Guild, tipo: "TipoRuolo", autore: discord.Member | None, vecchio: int | None, nuovo,
    lingua: str = "it",
) -> str | None:
    """
    Il motivo del rifiuto, o None. Vale per tutti e tre i ruoli: l'admin (D28) con «Amministratore», il mod con
    «Metti in timeout i membri», il ban con «Banna i membri»; il proprietario del server passa sempre. Mettere un
    ruolo uguale a quello di oggi o toglierlo non apre nulla e passa. Chi non si conosce (`autore` None) è rifiutato.
    Punto unico per comandi, pannello, procedura guidata, import e rollback.
    """
    if tipo is TipoRuolo.ADMIN:
        return errore_ruolo_admin(guild, autore, vecchio, nuovo, lingua)
    if nuovo is None or nuovo == vecchio:
        return None
    if autore is not None and (
        autore.id == guild.owner_id
        or autore.guild_permissions.administrator
        or getattr(autore.guild_permissions, PERMESSO_PER_TIPO_RUOLO[tipo])
    ):
        return None
    return t(chiave_messaggio_ruolo_bot(tipo), lingua)


async def imposta_ruolo(
    guild: discord.Guild,
    tipo: TipoRuolo,
    ruolo: discord.Role | None,
    changed_by: int | None = None,
    *,
    autore: discord.Member | None = None,
) -> None:
    """
    Salva il ruolo (None lo toglie). Rifiuta @everyone e ruoli di altri
    server. Il ruolo nuovo lo sceglie solo `autore` con il permesso che quel ruolo darebbe (admin: «Amministratore»,
    D28; mod: «Metti in timeout i membri»; ban: «Banna i membri») o proprietario (`RuoloAdminNegato`, `RuoloBotNegato`).
    """
    if ruolo is not None:
        if ruolo.id == guild.id:
            raise ErroreTesto("impval_everyone_bot")
        if not ruolo_valido_per_server(guild, ruolo.id):
            raise ErroreTesto("impval_ruolo_inesistente")
    vecchio = await leggi_ruolo(guild.id, tipo)
    nuovo = ruolo.id if ruolo is not None else None
    if errore_ruolo_bot(guild, tipo, autore, vecchio, nuovo) is not None:
        raise RuoloAdminNegato() if tipo is TipoRuolo.ADMIN else RuoloBotNegato(tipo)
    await db.set_guild_setting(guild.id, tipo.value, nuovo, changed_by)
    if _dopo_imposta_ruolo is not None:
        try:
            await _dopo_imposta_ruolo(guild, tipo, vecchio, nuovo)
        except Exception:  # noqa: BLE001 - il ruolo è già salvato: il resto è un di più
            logging.getLogger("iyokai.command_access").exception(
                "Aggiornamento dei permessi dei comandi fallito per il server %s.", guild.id
            )


async def ha_livello_sicurezza(guild: discord.Guild, membro: discord.Member | None) -> bool:
    """
    Chi può toccare la sicurezza del server ADESSO: «Amministratore», ruolo admin del bot (D28) o proprietario del
    server, come il livello SECURITY dei comandi `admin-sicurezza…`. Punto unico per il pannello e per ogni via
    che non passa da un comando (procedura guidata, assistente). `membro` None = nessuno.
    """
    if membro is None:
        return False
    ruolo_admin = await leggi_ruolo(guild.id, TipoRuolo.ADMIN)
    return decidi_accesso(
        Livello.SECURITY,
        user_id=membro.id,
        owner_bot_id=config.OWNER_ID,
        guild_owner_id=guild.owner_id,
        permessi=membro.guild_permissions,
        ruoli_utente_ids=[r.id for r in membro.roles],
        ruolo_configurato_id=ruolo_admin,
        ruolo_esiste=ruolo_admin is not None and guild.get_role(ruolo_admin) is not None,
    )


async def ha_livello(guild: discord.Guild, membro: discord.Member | None, livello: Livello) -> bool:
    """
    Lo stesso esito di `controlla` per chi non passa da un'interazione (Desktop, pannello, sincronia dei ban): permesso di Discord,
    ruolo configurato o proprietario del server, ADESSO. `membro` None = nessuno. OWNER e FOUNDER seguono `decidi_accesso`.
    """
    if membro is None:
        return False
    configurato = None
    if livello in _REGOLE:
        configurato = await leggi_ruolo(guild.id, _REGOLE[livello][1])
    return decidi_accesso(
        livello,
        user_id=membro.id,
        owner_bot_id=config.OWNER_ID,
        guild_owner_id=guild.owner_id,
        permessi=membro.guild_permissions,
        ruoli_utente_ids=[r.id for r in membro.roles],
        ruolo_configurato_id=configurato,
        ruolo_esiste=configurato is not None and guild.get_role(configurato) is not None,
    )


# ----------------------------------------------------------------------
# Controllo sulle interazioni
# ----------------------------------------------------------------------
async def controlla(interaction: discord.Interaction, livello: Livello, azione: str | None = None) -> bool:
    """
    True se può usare il comando, altrimenti solleva AccessoNegato. CFG-024: ai livelli mod e modban passa anche
    chi ha un ruolo con l'azione di questo comando (`azione` serve ai tasti, che non hanno un comando).
    """
    if livello is Livello.OWNER:
        if interaction.user.id == config.OWNER_ID:
            return True
        raise AccessoNegato(livello)

    guild = interaction.guild
    utente = interaction.user
    if guild is None or not isinstance(utente, discord.Member):
        raise AccessoNegato(livello, MESSAGGIO_SOLO_SERVER)

    if livello is Livello.FOUNDER:
        configurato = None
    else:
        _, tipo = _REGOLE[livello]
        configurato = await leggi_ruolo(guild.id, tipo)
    ok = decidi_accesso(
        livello,
        user_id=utente.id,
        owner_bot_id=config.OWNER_ID,
        guild_owner_id=guild.owner_id,
        permessi=utente.guild_permissions,
        ruoli_utente_ids=[r.id for r in utente.roles],
        ruolo_configurato_id=configurato,
        ruolo_esiste=configurato is not None and guild.get_role(configurato) is not None,
    )
    if not ok and await permessi_azioni.consente(interaction, livello.value, azione):
        return True
    if not ok:
        raise AccessoNegato(livello)
    return True


async def puo_usare(interaction: discord.Interaction, livello: Livello, azione: str | None = None) -> bool:
    """Come `controlla`, ma restituisce False invece di sollevare."""
    try:
        return await controlla(interaction, livello, azione)
    except AccessoNegato:
        return False


def richiedi(livello: Livello):
    """Decorator per un comando: `@richiedi(Livello.MOD)`."""

    async def predicate(interaction: discord.Interaction) -> bool:
        return await controlla(interaction, livello)

    predicate.livello = livello  # letto da cerca-comando per nascondere i comandi che l'utente non può usare
    return app_commands.check(predicate)


def autocomplete_protetto(livello: Livello):
    """
    Decorator per un autocomplete (funzione o metodo di un cog):
    `(interaction, current)` o `(self, interaction, current)`. Chi non
    ha il livello riceve `[]`, mai un errore.
    """

    def decorator(funzione):
        @functools.wraps(funzione)
        async def avvolta(*args, **kwargs):
            interaction = next((a for a in args if isinstance(a, discord.Interaction)), None)
            if interaction is None or not await puo_usare(interaction, livello):
                return []
            return await funzione(*args, **kwargs)

        return avvolta

    return decorator


class GruppoYokai(app_commands.Group):
    """
    Gruppo con controllo di accesso. Un sotto-gruppo (senza `livello`)
    passa il controllo al padre: discord.py guarda solo il genitore
    diretto, quindi senza questa catena un sotto-gruppo resterebbe aperto.
    """

    def __init__(self, *, livello: Livello | None = None, **kwargs) -> None:
        super().__init__(**kwargs)
        self.livello = livello

    def _livello_effettivo(self) -> Livello | None:
        gruppo = self
        while gruppo is not None:
            livello = getattr(gruppo, "livello", None)
            if livello is not None:
                return livello
            gruppo = gruppo.parent
        return None

    def add_command(self, command, /, *, override: bool = False) -> None:
        """
        Sotto un gruppo protetto un sotto-gruppo deve essere un
        GruppoYokai: un `Group` semplice non controlla niente e i suoi
        comandi passerebbero a chiunque.
        """
        if (
            isinstance(command, app_commands.Group)
            and not isinstance(command, GruppoYokai)
            and self._livello_effettivo() is not None
        ):
            raise TypeError(
                f"'{command.name}' è un Group semplice sotto un gruppo protetto "
                f"('{self.name}'): usa GruppoYokai, altrimenti il controllo di "
                f"accesso non si applica ai suoi comandi."
            )
        super().add_command(command, override=override)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        if self.parent is not None and not await self.parent.interaction_check(interaction):
            return False
        if self.livello is not None:
            return await controlla(interaction, self.livello)
        return True
