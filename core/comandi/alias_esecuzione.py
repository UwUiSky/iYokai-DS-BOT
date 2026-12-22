"""
core/comandi/alias_esecuzione.py
================================
Esegue un alias (`!b @utente spam`) come se fosse il comando slash vero. Si costruisce un'interazione
finta fatta dal messaggio (`InterazioneMessaggio`) le cui risposte sono messaggi nel canale, poi si
passa dagli STESSI controlli dello slash, nello stesso ordine:
1. permesso predefinito del gruppo e regole dell'admin nelle Integrazioni di Discord;
2. i controlli dell'albero (lista nera, politica del server, ruoli richiesti, sospensioni, livello di abbonamento);
3. gli argomenti (testo -> tipi delle opzioni);
4. i controlli del comando (moduli, cooldown, permessi del comando);
5. il corpo del comando, con la gestione errori dell'albero.
Un alias non salta mai un controllo. Cosa cambia rispetto allo slash: una risposta «privata» (ephemeral) del
corpo del comando arriva in messaggio privato (nel canale solo se è un rifiuto o un errore); un comando che apre
una finestra (modal) o vuole un allegato non si può fare da testo: si risponde di usare il comando slash.
Funzioni coperte: #167, D146
Dipende da: core/comandi/alias_comandi.py, core/comandi/alias_servizio.py, core/moderazione/blacklist_tree.py
"""

from __future__ import annotations

import logging
import time
from typing import Any

import discord
from discord import app_commands

from core.alias_comandi import DatiOpzione, ErroreAlias, interpreta
from core.alias_servizio import trova_comando
from core.bounded_cache import BoundedCache
from core.comandi_diretti import percorso_vero
from core.i18n import t, testo_guild

logger = logging.getLogger("iyokai.alias")

SECONDI_RIFIUTO = 20  # un rifiuto o un errore detto nel canale si cancella da solo
_TTL_INTEGRAZIONI = 60.0
_TIPI_OPZIONE = {
    discord.AppCommandOptionType.string: "string",
    discord.AppCommandOptionType.integer: "integer",
    discord.AppCommandOptionType.number: "number",
    discord.AppCommandOptionType.boolean: "boolean",
    discord.AppCommandOptionType.user: "user",
    discord.AppCommandOptionType.channel: "channel",
    discord.AppCommandOptionType.role: "role",
    discord.AppCommandOptionType.mentionable: "mentionable",
    discord.AppCommandOptionType.attachment: "attachment",
}
_integrazioni: BoundedCache[int, tuple[list[dict], float]] = BoundedCache(500)
_id_comandi: tuple[dict[str, int], float] | None = None


def svuota_cache() -> None:
    """Dimentica le regole delle Integrazioni e gli id dei comandi (i test; o dopo un cambio di comandi)."""
    global _id_comandi
    _integrazioni.clear()
    _id_comandi = None


class SoloSlash(Exception):
    """Il comando ha bisogno di una finestra (modal) o di qualcosa che da testo non si può dare."""


# ---------------------------------------------------------------------------
# risposte
# ---------------------------------------------------------------------------
_CAMPI_MESSAGGIO = (
    "content", "tts", "embed", "embeds", "file", "files", "view", "delete_after", "allowed_mentions", "silent",
    "suppress_embeds", "poll",
)


def _campi(kw: dict) -> dict:
    """Solo ciò che un messaggio normale ammette (ephemeral, wait, thread... sono dello slash)."""
    return {k: v for k, v in kw.items() if k in _CAMPI_MESSAGGIO and v is not discord.utils.MISSING}


class RispostaMessaggio:
    """Fa da `interaction.response`: la prima risposta è un messaggio che cita quello dell'alias."""

    def __init__(self, interazione: "InterazioneMessaggio") -> None:
        self._parent = interazione
        self._fatta = False

    def is_done(self) -> bool:
        return self._fatta

    async def defer(self, *, ephemeral: bool = False, thinking: bool = False) -> None:
        """Dice «sta scrivendo...» e segna la risposta come data; il messaggio vero parte con il primo followup."""
        if self._fatta:
            raise discord.InteractionResponded(self._parent)
        self._fatta = True
        try:
            await self._parent._state.http.send_typing(self._parent._canale.id)
        except discord.HTTPException:
            pass  # l'indicatore è solo di cortesia

    async def send_message(self, content: Any = None, **kw) -> None:
        if self._fatta:
            raise discord.InteractionResponded(self._parent)
        self._fatta = True
        await self._parent._invia(bool(kw.get("ephemeral")), content=content, **kw)

    async def edit_message(self, **kw) -> None:
        raise SoloSlash("edit_message")

    async def send_modal(self, modal: Any) -> None:
        raise SoloSlash("send_modal")

    async def pong(self) -> None:
        self._fatta = True

    async def autocomplete(self, choices: Any) -> None:
        raise SoloSlash("autocomplete")


class SeguitoMessaggio:
    """Fa da `interaction.followup`."""

    def __init__(self, interazione: "InterazioneMessaggio") -> None:
        self._parent = interazione

    async def send(self, content: Any = None, **kw) -> discord.Message | None:
        return await self._parent._invia(bool(kw.get("ephemeral")), content=content, **kw)

    async def edit_message(self, message_id: Any, **kw) -> discord.Message:
        return await self._parent.edit_original_response(**kw)

    async def delete_message(self, message_id: Any) -> None:
        await self._parent.delete_original_response()


class _CanaleRisolto:
    """Fa da `AppCommandChannel` per il trasformatore delle opzioni: `resolve()` dà il canale vero."""

    def __init__(self, canale: Any) -> None:
        self._canale = canale
        self.id = canale.id

    def resolve(self) -> Any:
        return self._canale


class InterazioneMessaggio(discord.Interaction):
    """L'interazione di un alias: nata da un messaggio, risponde con messaggi nel canale."""

    def __init__(self, messaggio: discord.Message, comando: app_commands.Command) -> None:
        stato = messaggio._state
        self._state = stato
        self._client = stato._get_client()
        self._session = None  # nessuna chiamata di interazione: si risponde con messaggi
        self._original_response = None
        self._baton = discord.utils.MISSING
        self.extras = {}
        self.command_failed = False
        self.id = messaggio.id
        self.type = discord.InteractionType.application_command
        self.data = {"name": comando.qualified_name.split(" ")[0], "type": 1, "id": messaggio.id}
        self.token = ""
        self.version = 1
        self.guild_id = messaggio.guild.id
        self.application_id = self._client.application_id or 0
        self.entitlement_sku_ids = []
        self.entitlements = []
        self.filesize_limit = messaggio.guild.filesize_limit
        # il bot è installato nel server (0 = server): senza questo la politica del server non verrebbe applicata
        self._integration_owners = {0: messaggio.guild.id}
        self.context = app_commands.AppCommandContext(guild=True)
        self.locale = messaggio.guild.preferred_locale
        self.guild_locale = messaggio.guild.preferred_locale
        self.channel = messaggio.channel
        self.message = None
        self.user = messaggio.author
        self._permissions = messaggio.channel.permissions_for(messaggio.author).value
        self._app_permissions = messaggio.channel.permissions_for(messaggio.guild.me).value
        # sorgente e stato dell'alias
        self._sorgente = messaggio
        self._canale = messaggio.channel
        self._risposta = RispostaMessaggio(self)
        self._seguito = SeguitoMessaggio(self)
        self._nel_corpo = False  # vero solo mentre gira il corpo del comando
        self._primo_invio = True
        self._cs_command = comando
        self._cs_namespace = app_commands.Namespace.__new__(app_commands.Namespace)

    # Le regole del server (risposte private, cancellazioni) provano a sostituire `response`: qui no,
    # una risposta di testo non ha niente da regolare. Il getter dà sempre quella dell'alias.
    @property
    def _cs_response(self) -> RispostaMessaggio:
        return self._risposta

    @_cs_response.setter
    def _cs_response(self, valore: Any) -> None:
        return None

    @property
    def _cs_followup(self) -> SeguitoMessaggio:
        return self._seguito

    @_cs_followup.setter
    def _cs_followup(self, valore: Any) -> None:
        return None

    def is_expired(self) -> bool:
        return False

    async def _invia(self, privata: bool, **kw) -> discord.Message | None:
        """Manda un messaggio. Privato dal corpo del comando = messaggio privato alla persona; il resto nel canale."""
        campi = _campi(kw)
        if privata and self._nel_corpo:
            return await self._invia_in_privato(campi)
        if not self._nel_corpo and "delete_after" not in campi:
            campi["delete_after"] = SECONDI_RIFIUTO  # rifiuti ed errori non restano nel canale
        if self._primo_invio:
            campi["reference"] = self._sorgente.to_reference(fail_if_not_exists=False)
            campi["mention_author"] = False
        try:
            messaggio = await self._canale.send(**campi)
        except discord.HTTPException:
            logger.warning("Alias: risposta non inviata nel canale %s.", self._canale.id, exc_info=True)
            return None
        if self._primo_invio:
            self._primo_invio = False
            self._original_response = messaggio
        return messaggio

    async def _invia_in_privato(self, campi: dict) -> discord.Message | None:
        campi.pop("delete_after", None)
        try:
            return await self.user.send(**campi)
        except discord.HTTPException:
            testo = await testo_guild(self.guild, "alias_privato_non_consegnato")
            await self._invia_pubblico_breve(testo)
            return None

    async def _invia_pubblico_breve(self, testo: str) -> None:
        try:
            await self._canale.send(testo, delete_after=SECONDI_RIFIUTO, allowed_mentions=discord.AllowedMentions.none(),
                                    reference=self._sorgente.to_reference(fail_if_not_exists=False), mention_author=False)
        except discord.HTTPException:
            pass

    async def original_response(self) -> discord.Message:
        if self._original_response is None:
            raise discord.NotFound(_Vuota(), "nessuna risposta")
        return self._original_response

    async def edit_original_response(self, **kw) -> discord.Message:
        campi = {k: v for k, v in _campi(kw).items() if k in ("content", "embed", "embeds", "view", "allowed_mentions")}
        if "file" in kw or "files" in kw or "attachments" in kw:
            campi.update({k: v for k, v in kw.items() if k in ("attachments",) and v is not discord.utils.MISSING})
        if self._original_response is None:
            return await self._invia(False, **kw)
        self._original_response = await self._original_response.edit(**campi)
        return self._original_response

    async def delete_original_response(self) -> None:
        if self._original_response is not None:
            try:
                await self._original_response.delete()
            except discord.HTTPException:
                pass


class _Vuota:
    """Risposta HTTP finta per costruire un `NotFound` senza rete."""

    status = 404
    reason = "Not Found"


# ---------------------------------------------------------------------------
# opzioni del comando
# ---------------------------------------------------------------------------
def dati_opzioni(comando: app_commands.Command) -> list[DatiOpzione]:
    """Le opzioni del comando nel formato di `core/alias_comandi.interpreta`."""
    risultato = []
    for p in comando.parameters:
        tipo = _TIPI_OPZIONE.get(p.type, "string")
        stringa = tipo == "string"
        risultato.append(DatiOpzione(
            nome=p.display_name, chiave=p.display_name, tipo=tipo, obbligatoria=p.required,
            scelte=tuple((c.name, c.value) for c in p.choices),
            minimo=None if stringa else p.min_value, massimo=None if stringa else p.max_value,
            lunghezza_min=p.min_value if stringa else None, lunghezza_max=p.max_value if stringa else None,
            ha_autocompletamento=p.autocomplete,
            tipi_canale=tuple(p.channel_types or ()),
        ))
    return risultato


async def _risolvi_valori(guild: discord.Guild, grezzi: dict[str, Any], opzioni: list[DatiOpzione]) -> dict[str, Any]:
    """Trasforma `("utente", id)` e simili negli oggetti del server. ErroreAlias se non si trovano."""
    per_chiave = {o.chiave: o for o in opzioni}
    pronti: dict[str, Any] = {}
    for chiave, valore in grezzi.items():
        if not (isinstance(valore, tuple) and len(valore) == 2 and valore[0] in ("utente", "ruolo", "canale")):
            pronti[chiave] = valore
            continue
        genere, numero = valore
        opz = per_chiave[chiave]
        if genere == "utente":
            membro = guild.get_member(numero)
            if membro is None:
                try:
                    membro = await guild.fetch_member(numero)
                except discord.HTTPException:
                    raise ErroreAlias("alias_arg_utente_non_trovato", opzione=opz.nome) from None
            pronti[chiave] = membro
        elif genere == "ruolo":
            ruolo = guild.get_role(numero)
            if ruolo is None:
                raise ErroreAlias("alias_arg_ruolo_non_trovato", opzione=opz.nome)
            pronti[chiave] = ruolo
        else:
            canale = guild.get_channel_or_thread(numero)
            if canale is None or (opz.tipi_canale and canale.type not in opz.tipi_canale):
                raise ErroreAlias("alias_arg_canale_non_trovato", opzione=opz.nome)
            pronti[chiave] = _CanaleRisolto(canale)
    return pronti


# ---------------------------------------------------------------------------
# permessi
# ---------------------------------------------------------------------------
def _radice(comando: app_commands.Command) -> Any:
    nodo: Any = comando
    while getattr(nodo, "parent", None) is not None:
        nodo = nodo.parent
    return nodo


async def _regole_integrazioni(bot: Any, guild_id: int) -> list[dict] | None:
    """
    Le regole delle Integrazioni del server per i comandi del bot (cache di un minuto).
    None se Discord non le dà: chi chiama rifiuta l'alias (un divieto dell'admin non si salta mai), e non si
    mette in cache, così al messaggio dopo si riprova.
    """
    voce = _integrazioni.get(guild_id)
    ora = time.monotonic()
    if voce is not None and voce[1] > ora:
        return voce[0]
    try:
        regole = await bot.http.get_guild_application_command_permissions(bot.application_id, guild_id)
    except discord.HTTPException:
        logger.warning("Alias: regole delle Integrazioni non lette nel server %s.", guild_id, exc_info=True)
        return None
    _integrazioni.set(guild_id, (regole, ora + _TTL_INTEGRAZIONI))
    return regole


async def _id_comando(bot: Any, nome: str) -> int | None:
    global _id_comandi
    ora = time.monotonic()
    if _id_comandi is None or _id_comandi[1] < ora:
        try:
            comandi = await bot.tree.fetch_commands()
        except discord.HTTPException:
            return None
        _id_comandi = ({c.name: c.id for c in comandi}, ora + 300)
    return _id_comandi[0].get(nome)


async def permesso_di_discord(bot: Any, interazione: InterazioneMessaggio, comando: app_commands.Command) -> bool:
    """
    I permessi che Discord applicherebbe allo slash e che il bot da solo non applica: il permesso predefinito del
    gruppo (`default_permissions`) e i divieti messi dall'admin nelle Integrazioni (utente, ruolo, canale).
    """
    motivo = await negato_da_discord(
        bot, interazione.guild, interazione.user, interazione._canale, interazione.permissions, comando, se_ignoto=True
    )
    return motivo is None


MOTIVO_PERMESSO_DISCORD = "permesso_discord"
MOTIVO_INTEGRAZIONI = "integrazioni"


async def negato_da_discord(
    bot: Any, guild: discord.Guild, utente: discord.Member, canale: Any, permessi: discord.Permissions,
    comando: app_commands.Command, *, se_ignoto: bool,
) -> str | None:
    """
    None se Discord lascerebbe usare lo slash a questa persona qui, altrimenti `MOTIVO_PERMESSO_DISCORD` (permesso
    predefinito del gruppo) o `MOTIVO_INTEGRAZIONI` (divieto dell'admin). `se_ignoto`: cosa si fa quando Discord non dà le regole
    (True = si nega, come per un alias; False = si lascia passare, come per un elenco che deve solo informare).
    """
    from core.alias_comandi import negato_dalle_integrazioni

    radice = _radice(comando)
    richiesti = getattr(radice, "default_permissions", None)
    if richiesti is not None and not permessi.is_superset(richiesti):
        return MOTIVO_PERMESSO_DISCORD
    regole = await _regole_integrazioni(bot, guild.id)
    if regole is None:
        return MOTIVO_INTEGRAZIONI if se_ignoto else None  # non si sa se l'admin lo vieta
    if not regole:
        return None
    id_comando = await _id_comando(bot, radice.name)
    if id_comando is None:
        return MOTIVO_INTEGRAZIONI if se_ignoto else None  # ci sono regole ma non si sa quali sono di questo comando
    voci: list[dict] = []
    for r in regole:
        if int(r["id"]) in (id_comando, bot.application_id):
            if int(r["id"]) == id_comando:
                voci = list(r.get("permissions") or [])
                break
            voci = voci or list(r.get("permissions") or [])  # regole valide per tutta l'app, se il comando non ne ha
    canali = {canale.id} if canale is not None else set()
    padre = getattr(canale, "parent_id", None)
    if padre:
        canali.add(padre)
    negato = negato_dalle_integrazioni(
        voci, utente_id=utente.id, ruoli_ids={r.id for r in utente.roles},
        canale_ids=canali, guild_id=guild.id,
    )
    return MOTIVO_INTEGRAZIONI if negato else None


# ---------------------------------------------------------------------------
# esecuzione
# ---------------------------------------------------------------------------
async def _rispondi_errore(interazione: InterazioneMessaggio, errore: ErroreAlias) -> None:
    testo = await testo_guild(interazione.guild, errore.chiave, **errore.valori)
    await interazione._invia_pubblico_breve(testo[:1900])


def nome_slash(percorso: str, lingua: str) -> str:
    """`/music play` scritto con i nomi del comando nella lingua del server (come lo vede chi usa Discord)."""
    from core.command_translator import nome_tradotto

    return "/" + " ".join(nome_tradotto(seg, lingua) or seg for seg in percorso.split(" "))


async def esegui_alias(bot: Any, messaggio: discord.Message, percorso: str, argomenti: str) -> None:
    """Esegue `percorso` per il messaggio `messaggio`, con gli stessi controlli dello slash. Non solleva mai."""
    comando = trova_comando(bot.tree, percorso)
    if comando is None:
        logger.warning("Alias verso un comando che non c'è: %s", percorso)
        return
    interazione = InterazioneMessaggio(messaggio, comando)
    try:
        await _esegui(bot, interazione, comando, argomenti)
    except SoloSlash:
        from core.i18n import lingua_risposta

        lingua = await lingua_risposta(messaggio.guild.id, pubblica=True)
        testo = t("alias_serve_slash", lingua, comando=nome_slash(percorso_vero(comando), lingua))
        await interazione._invia_pubblico_breve(testo)
    except Exception:  # noqa: BLE001 - un alias non deve mai far cadere l'ascolto dei messaggi
        logger.exception("Alias %s: errore imprevisto.", percorso)


async def _esegui(bot: Any, interazione: InterazioneMessaggio, comando: app_commands.Command, argomenti: str) -> None:
    albero = bot.tree
    if not await permesso_di_discord(bot, interazione, comando):
        await interazione._invia_pubblico_breve(await testo_guild(interazione.guild, "alias_permesso_negato"))
        return
    if not await albero.interaction_check(interazione):  # lista nera, politica, ruoli richiesti, livello: parlano da soli
        interazione.command_failed = True
        return
    opzioni = dati_opzioni(comando)
    try:
        grezzi = interpreta(opzioni, argomenti)
        valori = await _risolvi_valori(interazione.guild, grezzi, opzioni)
    except ErroreAlias as errore:
        await _rispondi_errore(interazione, errore)
        return
    interazione._cs_namespace.__dict__.update(valori)
    try:
        if not await comando._check_can_run(interazione):
            raise app_commands.CheckFailure(f"I controlli del comando {comando.name!r} non sono passati.")
        trasformati = await comando._transform_arguments(interazione, interazione._cs_namespace)
        interazione._nel_corpo = True
        try:
            await comando._do_call(interazione, trasformati)
        finally:
            interazione._nel_corpo = False
    except app_commands.AppCommandError as e:
        if isinstance(e, app_commands.CommandInvokeError) and isinstance(e.original, SoloSlash):
            raise e.original from None  # discord.py avvolge gli errori del corpo del comando
        interazione.command_failed = True
        await comando._invoke_error_handlers(interazione, e)
        await albero.on_error(interazione, e)
