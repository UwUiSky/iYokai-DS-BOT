"""
cogs/moderation/_shared.py
=============================
Helper condivisi da tutti i cog del modulo moderazione. Il nome
inizia con "_" apposta: core/base/cog_manager.py salta i file che
iniziano con underscore (non sono cog, sono supporto — vedi
discover_cog_modules in quel file).

Qui vivono le costanti dei nomi modulo (usate sia per il controllo
"è attivo su questo server?" sia per la registrazione premium), i
limiti di Discord che valgono per tutta la moderazione (motivo 512,
campo 1024, elenchi entro 4000) e le funzioni che altrimenti si
ripeterebbero identiche in ogni singolo file di comandi.
Funzioni coperte: SPEC §5, §18.1 (mod-log dal router)
"""

from __future__ import annotations

import discord
from discord import app_commands

from core import channel_router as router
from core.moderazione_traduci import traducibile
from core import lockdown_service
from core.database import db
from core.i18n import lingua_interazione, testo_per
from core.lockdown_logic import puo_agire_in_panico
from core.repositories.security_repo import security_repo
from core.duration_logic import format_duration, parse_duration  # noqa: F401 — re-export
from core.moderation_validation_logic import is_valid_reason
from core import moderation_aspetto, moderation_motivi, moderation_opzioni, motivi_salvati
from core.permissions import ModerationActor, can_moderate

# Nomi dei tre moduli premium-differenziabili di moderazione, come
# da schema di progetto:
#   - le azioni base (warn/kick/ban/timeout...) restano SEMPRE gratis
#   - il case system avanzato (storico, note) è candidato premium
#   - il clear con filtri è candidato premium
MODULE_ACTIONS = "moderation_actions"
MODULE_CASE_SYSTEM = "moderation_case_system"
MODULE_CLEAR = "moderation_clear"
MODULE_CHANNEL_CONTROL = "moderation_channel_control"
MODULE_REPORT = "moderation_report"

# Chiave in guild_config.settings per il canale mod-log dedicato
# (SPEC.md §5.10) — stesso meccanismo generico già usato da
# cogs/moderation/report.py per il proprio canale, non una nuova
# colonna dedicata.
SETTING_MOD_LOG_CHANNEL = "mod_log_channel_id"
SETTING_AVVISO_CANALE = "mod_avviso_canale_id"  # MOD-060: l'avviso della sanzione in un canale invece che in DM

# Il registro di controllo di Discord accetta un motivo di 512
# caratteri al massimo (LIM-8). Dichiararlo sull'opzione fa rifiutare
# il testo troppo lungo a Discord, prima che arrivi al bot.
MAX_REASON_LENGTH = 512
Reason = app_commands.Range[str, 3, MAX_REASON_LENGTH]
# MOD-065: il motivo dei comandi di sanzione è facoltativo nella firma; l'obbligo lo decide il server.
MOTIVO_NON_INDICATO = "Nessun motivo indicato"


def audit_reason(text: str) -> str:
    """
    Taglia a 512 caratteri un motivo destinato al registro di
    controllo. Serve quando il bot aggiunge un prefisso al motivo
    scritto dal moderatore (es. "Softban: …").
    """
    if len(text) <= MAX_REASON_LENGTH:
        return text
    return text[: MAX_REASON_LENGTH - 1] + "…"


# Limiti di un embed (LIM-8): la descrizione tiene 4096 caratteri, un
# campo 1024. Gli elenchi si fermano a 4000 per lasciare posto alla
# riga "…e altri N".
MAX_LIST_LENGTH = 4000
MAX_FIELD_LENGTH = 1024
MAX_LINE_TEXT_LENGTH = 300


def truncate_text(text: str, limit: int) -> str:
    """Taglia il testo a `limit` caratteri, con "…" in fondo se tagliato."""
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def join_within_limit(
    lines: list[str], left_out_text: str, limit: int = MAX_LIST_LENGTH
) -> str:
    """
    Unisce le righe (separate da una riga vuota) finché stanno in
    `limit` caratteri. Se qualcuna resta fuori aggiunge
    `left_out_text`, dove "{n}" diventa il numero delle escluse
    (es. "…e altri {n} casi.").
    """
    shown: list[str] = []
    length = 0
    for line in lines:
        length += len(line) + 2  # 2 = la riga vuota che separa le voci
        if length > limit:
            break
        shown.append(line)

    text = "\n\n".join(shown)
    left_out = len(lines) - len(shown)
    if left_out:
        text += "\n\n" + left_out_text.format(n=left_out)
    return text


async def validate_reason(interaction: discord.Interaction, reason: str) -> bool:
    """
    Controlla che il motivo fornito sia valido (SPEC.md §5.9, "reason
    obbligatorio"). Se non lo è, risponde all'utente e restituisce
    False — stesso pattern di ensure_module_enabled: il chiamante fa
    `if not await validate_reason(...): return`.
    """
    if not is_valid_reason(reason):
        await interaction.response.send_message(
            await testo_per(interaction, "shared_il_motivo_deve_avere_almeno"),
            ephemeral=True,
        )
        return False
    return True


async def risolvi_motivo(
    interaction: discord.Interaction, reason: str | None, *, obbligatorio: bool | None = None
) -> str | None:
    """
    MOD-065 e MOD-113: dà il motivo da usare, oppure None dopo aver risposto all'utente.
    Un motivo pronto (`#m<id>` dal completamento) diventa il suo testo. Senza motivo: errore se il server lo
    vuole (`mod_motivo_obbligatorio`, base sì, o `obbligatorio=True`), altrimenti «Nessun motivo indicato».
    """
    if reason is not None and reason.strip():
        testo = (await moderation_motivi.espandi(interaction.guild.id, reason.strip()))[:MAX_REASON_LENGTH]
        if is_valid_reason(testo):
            return testo
        await interaction.response.send_message(
            await testo_per(interaction, "shared_il_motivo_deve_avere_almeno"), ephemeral=True
        )
        return None
    if obbligatorio is None:
        obbligatorio = (await moderation_opzioni.leggi(interaction.guild.id)).motivo_obbligatorio
    if obbligatorio:
        await interaction.response.send_message(await testo_per(interaction, "shared_motivo_obbligatorio"), ephemeral=True)
        return None
    return await motivi_salvati.testo_salvato(interaction.guild.id, "dati_nessun_motivo")  # D176


async def completa_motivo(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    """MOD-116: i motivi pronti del server che contengono quello che sta scrivendo (al massimo 25)."""
    if interaction.guild is None:
        return []
    elenco = await moderation_motivi.elenco(interaction.guild.id)
    return [app_commands.Choice(name=nome, value=valore) for nome, valore in moderation_motivi.suggerimenti(elenco, current)]


async def post_to_mod_log(guild: discord.Guild, embed: discord.Embed) -> None:
    """
    Pubblica una copia dell'embed di un caso nel canale mod-log
    dedicato, se configurato (SPEC.md §5.10). Non fa nulla (non
    solleva, non blocca il comando) se il canale non è configurato o
    non è più raggiungibile — il log dedicato è un'aggiunta, non deve
    mai far fallire l'azione di moderazione vera.
    """
    channel_id = await db.get_guild_setting(guild.id, SETTING_MOD_LOG_CHANNEL)
    if channel_id is None:
        return
    # §18.1: passa dal router (forum, un solo avviso al proprietario, iYokai Mod).
    dest = await router.destinazione(guild, router.TIPO_MODERAZIONE, channel_id)
    if dest is not None:
        try:  # MOD-053: colore e icona scelti dal server; un errore qui non ferma il log
            embed = moderation_aspetto.applica(embed, moderation_aspetto.pulita(
                await db.get_guild_setting(guild.id, moderation_aspetto.SETTING_ASPETTO)
            ))
        except Exception:
            pass
        await router.invia_a(dest, guild, router.TIPO_MODERAZIONE, **await traducibile(guild, embed=embed))


async def ensure_module_enabled(
    interaction: discord.Interaction, module_name: str
) -> bool:
    """
    Controlla se il modulo è attivo su questo server. Se non lo è,
    risponde all'utente e restituisce False — il chiamante deve
    fare `if not await ensure_module_enabled(...): return` come
    prima riga del comando.
    """
    if interaction.guild is None:
        await interaction.response.send_message(
            await testo_per(interaction, "guild_only_command"),
            ephemeral=True,
        )
        return False

    if module_name != MODULE_REPORT and lockdown_service.panico_riservato(interaction.guild.id):
        # SIC-012: durante il panico i gruppi mod-… li usano solo proprietario e fidati
        # (/report resta aperto: e' il canale con cui i membri avvisano lo staff).
        impostazioni = await security_repo.get_settings(interaction.guild.id)
        if not puo_agire_in_panico(interaction.user.id, interaction.guild.owner_id, impostazioni.anti_nuke):
            await interaction.response.send_message(
                await testo_per(interaction, "shared_il_server_in_panico_in"),
                ephemeral=True,
            )
            return False

    enabled = await db.is_module_active_for_guild(interaction.guild.id, module_name)
    if not enabled:
        await interaction.response.send_message(
            await testo_per(interaction, "ping_questo_modulo_non_attivo_su"),
            ephemeral=True,
        )
        return False
    return True


def actor_from_member(member: discord.Member) -> ModerationActor:
    """
    Converte un discord.Member vero nei soli dati semplici che
    core.permissions.can_moderate() si aspetta. Questa è la
    conversione di cui parla il commento in cima a core/base/permissions.py:
    la logica di decisione è lì, testata in isolamento; qui c'è solo
    l'estrazione dei valori dall'oggetto Discord reale.
    """
    return ModerationActor(
        user_id=member.id,
        top_role_position=member.top_role.position,
        is_guild_owner=(member.id == member.guild.owner_id),
        is_bot_itself=member.bot and member.id == member.guild.me.id,
    )


async def check_can_moderate(
    interaction: discord.Interaction,
    target: discord.Member,
    *,
    azione_su_discord: bool = True,
) -> bool:
    """
    Verifica se chi ha lanciato il comando può moderare `target` in
    questo server. Se non può, risponde con il motivo e restituisce
    False. Il bersaglio del bot stesso, il proprietario del server,
    ruoli pari o superiori, ecc. — tutta la logica reale è in
    core/base/permissions.py, qui c'è solo il collegamento con l'oggetto
    Interaction per rispondere all'utente.
    Con `azione_su_discord=False` (solo un caso registrato) la posizione
    del bot non conta: valgono gerarchia e ruoli immuni.
    """
    guild = interaction.guild
    if guild is None:  # già controllato da ensure_module_enabled: qui non deve mai arrivare
        raise ValueError("serve un server")

    moderator = guild.get_member(interaction.user.id)
    if moderator is None:
        await interaction.response.send_message(
            await testo_per(interaction, "shared_non_riesco_verificare_tuoi_permessi"),
            ephemeral=True,
        )
        return False

    actor = actor_from_member(moderator)
    target_actor = actor_from_member(target)

    posizione_bot = guild.me.top_role.position
    if not azione_su_discord:
        posizione_bot = max(posizione_bot, target_actor.top_role_position + 1)
    allowed, reason = can_moderate(
        actor, target_actor, bot_top_role_position=posizione_bot, lingua=await lingua_interazione(interaction)
    )
    if not allowed:
        await interaction.response.send_message(reason, ephemeral=True)
        return False
    immune = await motivo_immune(guild, moderator, target)
    if immune:
        await interaction.response.send_message(immune, ephemeral=True)
        return False
    return True


async def motivo_immune(guild: discord.Guild, moderatore: discord.Member, target) -> str | None:
    """MOD-068: il motivo se `target` ha un ruolo immune (`/founder moderazione immuni`), altrimenti None."""
    if not isinstance(target, discord.Member):
        return None
    opzioni = await moderation_opzioni.leggi(guild.id)
    return moderation_opzioni.motivo_immune(
        opzioni.ruoli_immuni,
        [r.id for r in target.roles],
        attore_proprietario=moderatore.id == guild.owner_id,
    )


async def _avviso_in_canale(user, embed: discord.Embed, guild_id: int) -> discord.Message | None:
    """
    MOD-060: se il server ha scelto un canale per gli avvisi, l'avviso va lì (con la menzione della persona,
    solo di lei) invece che in DM. None se non c'è il canale, non si può scrivere o la persona non è un membro
    del server (un ban per ID): si prova col DM.
    """
    guild = getattr(user, "guild", None)
    try:
        canale_id = await db.get_guild_setting(guild_id, SETTING_AVVISO_CANALE)
    except Exception:
        return None
    canale = guild.get_channel(canale_id) if guild is not None and isinstance(canale_id, int) else None
    if not isinstance(canale, discord.TextChannel):
        return None
    permessi = canale.permissions_for(guild.me)
    if not (permessi.view_channel and permessi.send_messages and permessi.embed_links):
        return None
    try:
        return await canale.send(
            content=user.mention, embed=embed,
            allowed_mentions=discord.AllowedMentions(everyone=False, roles=False, users=[user], replied_user=False),
        )
    except discord.HTTPException:
        return None


async def try_dm_message(
    user: discord.abc.Snowflake,
    embed: discord.Embed,
    view: discord.ui.View | None = None,
    *,
    azione: str | None = None,
    guild_id: int | None = None,
    forza: bool | None = None,
) -> discord.Message | None:
    """
    Prova a mandare un DM e restituisce il messaggio inviato, o None se
    non è partito (DM chiusi o nessun server in comune). Serve a kick e
    ban: il messaggio parte PRIMA dell'azione, perché dopo non c'è più un
    server in comune e Discord lo rifiuta. Se l'azione fallisce il
    messaggio si cancella con `delete_dm`. Con `azione` e `guild_id` il
    DM non parte se il server l'ha spento per quell'azione (MOD-057). `forza` (MOD-058, l'opzione `dm` del
    comando) vince sul server: False = niente DM, True = DM anche se il server l'ha spento.
    """
    if forza is False:
        return None
    if forza is None and azione is not None and guild_id is not None and not await moderation_opzioni.dm_attivo(guild_id, azione):
        return None
    if guild_id is not None:
        avviso = await _avviso_in_canale(user, embed, guild_id)
        if avviso is not None:
            return avviso
    try:
        # user qui è sempre un discord.Member/discord.User vero
        # (Snowflake nel type hint solo per generalità); .send()
        # esiste su entrambi.
        if view is not None:
            return await user.send(embed=embed, view=view)  # type: ignore[attr-defined]
        return await user.send(embed=embed)  # type: ignore[attr-defined]
    except (discord.Forbidden, discord.HTTPException):
        return None


async def delete_dm(message: discord.Message | None) -> None:
    """Cancella un DM già inviato (azione poi fallita). Non solleva errori."""
    if message is None:
        return
    try:
        await message.delete()
    except (discord.Forbidden, discord.HTTPException):
        pass


async def try_dm(
    user: discord.abc.Snowflake,
    embed: discord.Embed,
    *,
    azione: str | None = None,
    guild_id: int | None = None,
    forza: bool | None = None,
) -> bool:
    """
    Prova a mandare un DM. Restituisce True/False invece di
    sollevare un'eccezione: un utente con i DM chiusi non deve far
    fallire l'intero comando di moderazione, solo far sapere al
    moderatore che la notifica non è arrivata.
    """
    return await try_dm_message(user, embed, azione=azione, guild_id=guild_id, forza=forza) is not None
