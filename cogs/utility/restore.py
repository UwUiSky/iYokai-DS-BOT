"""
cogs/utility/restore.py
===========================
Restore massivo utenti via OAuth2 (SPEC.md §11.11/§11.12) — comandi
/admin-backup ripristino modo e /admin-backup ripristino utenti, più i listener che tengono
aggiornata la retention dei token salvati (uscita spontanea/kick/
ban, come concordato esplicitamente con l'utente).

Tre modalità per server (impostate con /admin-backup ripristino modo),
esattamente come discusso: server NUOVI raccolgono il consenso al
momento della verifica (verify_oauth, non gestito qui — vedi
cogs/security/verify.py per il pannello che offre il link);
server ESISTENTI grandi usano la modalità on-demand (default:
raccoglie il consenso solo se/quando serve un restore, riusando i
token già raccolti da restore precedenti); in alternativa, invito
classico senza alcun token.

A fine verifica (cogs/security/verify.py) il membro di un server con backup
riceve la proposta di consenso: un bottone per accettare i DM di ripristino
(M 12.12) e, in modalità «OAuth alla verifica», anche il link OAuth (M 12.14).
Il restore manda DM solo a chi ha accettato o ha dato il consenso OAuth.
Funzioni coperte: SPEC §11.11, §11.12, M 12.10–12.16
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands

from cogs.utility.backup import controlla_livello, registra_uso
from core.command_groups import SOTTOGRUPPI, CogConGruppi, comando_di_gruppo
from core.backup_permessi_logic import AZIONE_CARICA
from core.config import config
from core.database import db
from core.i18n import t, testo_guild, testo_per
from core.oauth_crypto import OAuthEncryptionNotConfigured
from core.repositories.backup_repo import backup_repo
from core.repositories.backup_user_snapshot_repo import backup_user_snapshot_repo
from core.repositories.restore_oauth_repo import STATUS_ACTIVE, STATUS_BANNED_BLACKLISTED, restore_oauth_repo
from core.repositories.verify_repo import verify_repo
from core.restore_batch_logic import (
    ACTION_AUTO_JOIN,
    ACTION_CLASSIC_INVITE,
    ACTION_REQUEST_CONSENT,
    ACTION_SKIP_BLACKLISTED,
    DEFAULT_RESTORE_MODE,
    MODE_CLASSIC_INVITE,
    MODE_ON_DEMAND_OAUTH,
    MODE_VERIFY_OAUTH,
    plan_restore_action,
)
from core.restore_oauth_logic import (
    STATE_TTL_SECONDS,
    RestoreStateSigningError,
    build_authorize_url,
)
from core.restore_orchestrator import LimiteDiFrequenza, restore_orchestrator
from core.restore_retention_logic import was_recently_kicked
from core.restore_web_server import CONSENT_ONLY_TARGET
from core.role_safety import motivo_ruolo_automatico_non_assegnabile
from core.ui_base import BaseView

logger = logging.getLogger("iyokai.restore")

# M 12.11: pausa dopo ogni DM tentato (i DM a utenti diversi hanno un limite loro)
# e margine entro cui un token si rinnova prima di scadere (M 12.10).
PAUSA_TRA_DM_SECONDI = 1.5
MARGINE_RINNOVO_TOKEN = timedelta(minutes=5)
_pausa = asyncio.sleep

SETTING_RESTORE_MODE = "backup_restore_mode"
SETTING_AUTO_INVITE_ON_JOIN = "backup_auto_invite_on_join"

# Da cogs/moderation/_shared.py — stesso canale già usato per il log
# di moderazione, riusato per l'avviso "un utente kickato è rientrato"
# invece di inventare un secondo canale da configurare a parte.
SETTING_MOD_LOG_CHANNEL = "mod_log_channel_id"


class BottoneConsensoRestore(
    discord.ui.DynamicItem[discord.ui.Button], template=r"restore:consenso:(?P<g>[0-9]+):(?P<s>si|no)"
):
    """
    M 12.12: il membro sceglie se ricevere un DM quando il server va ripristinato.
    Persistente (custom_id fisso con il server, bot.add_dynamic_items in setup):
    funziona anche dopo un riavvio e nel DM. Vale per chi clicca.
    """

    def __init__(self, guild_id: int, accetta: bool, lingua: str = "it") -> None:
        super().__init__(
            discord.ui.Button(
                label=t("restore_si_avvisami", lingua) if accetta else t("restore_no_grazie", lingua),
                style=discord.ButtonStyle.success if accetta else discord.ButtonStyle.secondary,
                custom_id=f"restore:consenso:{guild_id}:{'si' if accetta else 'no'}",
            )
        )
        self.guild_id = guild_id
        self.accetta = accetta

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["g"]), match["s"] == "si")

    async def callback(self, interaction: discord.Interaction) -> None:
        if self.accetta:
            await restore_oauth_repo.salva_consenso(self.guild_id, interaction.user.id)
            testo = await testo_per(interaction, "restore_consenso_si")
        else:
            await restore_oauth_repo.ritira_consenso(self.guild_id, interaction.user.id)
            testo = await testo_per(interaction, "restore_consenso_no")
        await interaction.response.edit_message(content=testo, view=None)


class ConsensoRestoreView(BaseView):
    """I due bottoni persistenti del consenso (M 12.12)."""

    def __init__(self, guild_id: int, lingua: str = "it") -> None:
        super().__init__(timeout=None)
        self.guild_id = guild_id
        self.add_item(BottoneConsensoRestore(guild_id, True, lingua))
        self.add_item(BottoneConsensoRestore(guild_id, False, lingua))


async def proposta_consenso_restore(
    guild_id: int, user_id: int, lingua: str = "it"
) -> tuple[str, ConsensoRestoreView] | None:
    """
    M 12.12/12.14: testo e bottoni da mostrare a fine verifica. None se il server
    non usa il backup, è in modalità «solo invito classico» senza coppia, o se
    l'utente ha già dato il consenso.
    """
    modalita = await db.get_guild_setting(guild_id, SETTING_RESTORE_MODE, DEFAULT_RESTORE_MODE)
    if modalita != MODE_VERIFY_OAUTH and await backup_repo.get_pair(guild_id) is None:
        return None
    if await restore_oauth_repo.ha_consenso(guild_id, user_id):
        return None
    testo = t("restore_proposta", lingua)
    if modalita == MODE_VERIFY_OAUTH:
        try:
            url = build_authorize_url(
                client_id=config.OAUTH2_CLIENT_ID,
                redirect_uri=config.OAUTH2_REDIRECT_URI,
                source_guild_id=guild_id,
                target_guild_id=CONSENT_ONLY_TARGET,
                user_id=user_id,
                signing_key_b64=config.OAUTH_ENCRYPTION_KEY,
            )
            testo += t("restore_proposta_oauth", lingua, url=url)
        except RestoreStateSigningError:
            logger.warning("Link OAuth di fine verifica non creato: OAUTH_ENCRYPTION_KEY non configurata.")
    return testo, ConsensoRestoreView(guild_id, lingua)


class RestoreCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    # ------------------------------------------------------------
    # Configurazione
    # ------------------------------------------------------------
    @comando_di_gruppo(
        "admin-backup",
        nome="modo",
        descrizione="Scegli come questo server gestisce il restore utenti via OAuth2.",
        sottogruppo=SOTTOGRUPPI["admin-backup ripristino"],
    )
    @app_commands.describe(
        modalita="Come raccogliere il consenso per il restore automatico",
        auto_invito_nuovi_membri="Solo con invito classico: DM automatico ai nuovi membri con il link di backup",
    )
    @app_commands.choices(
        modalita=[
            app_commands.Choice(name="OAuth al momento della verifica (server nuovi)", value=MODE_VERIFY_OAUTH),
            app_commands.Choice(name="OAuth solo al bisogno (default, server esistenti)", value=MODE_ON_DEMAND_OAUTH),
            app_commands.Choice(name="Solo invito classico (nessun token salvato)", value=MODE_CLASSIC_INVITE),
        ]
    )
    async def configura_restore(
        self,
        interaction: discord.Interaction,
        modalita: app_commands.Choice[str],
        auto_invito_nuovi_membri: bool = False,
    ) -> None:
        if not await controlla_livello(interaction, AZIONE_CARICA, db):
            return  # BKP-018 (#173): come promuovi, il modo di rientro lo cambia chi può caricare


        await db.set_guild_setting(interaction.guild.id, SETTING_RESTORE_MODE, modalita.value)
        await db.set_guild_setting(
            interaction.guild.id, SETTING_AUTO_INVITE_ON_JOIN, auto_invito_nuovi_membri
        )
        await registra_uso(interaction.guild.id, interaction.user.id, "restore-modo", modalita.value)

        await interaction.response.send_message(
            await testo_per(
                interaction, "restore_modalita_impostata", name=modalita.name,
                auto=await testo_per(interaction, "restore_auto_invito_attivo") if auto_invito_nuovi_membri else "",
            ),
            ephemeral=True,
        )

    # ------------------------------------------------------------
    # /admin-backup ripristino utenti
    # ------------------------------------------------------------
    @comando_di_gruppo(
        "admin-backup",
        nome="utenti",
        descrizione="Ripristina in QUESTO server gli utenti dell'ultimo snapshot di un altro server.",
        sottogruppo=SOTTOGRUPPI["admin-backup ripristino"],
    )
    @app_commands.describe(
        server_di_origine="ID del server (main originale) da cui ripristinare gli utenti"
    )
    async def restore_users(
        self, interaction: discord.Interaction, server_di_origine: app_commands.Range[str, 1, 20]
    ) -> None:
        if not await controlla_livello(interaction, AZIONE_CARICA, db):
            return  # BKP-018 (#173): i DM e gli ingressi a forza li fa chi può caricare

        try:
            source_guild_id = int(server_di_origine)
        except ValueError:
            await interaction.response.send_message(
                await testo_per(interaction, "restore_id_del_server_di_origine"), ephemeral=True
            )
            return

        # SEC-2: il restore è permesso SOLO dal server di origine
        # verso il suo backup designato — senza questo controllo un
        # admin potrebbe scrivere l'ID di un server qualunque e
        # farsi ripristinare (o invitare a forza) gli utenti di
        # qualcun altro nel proprio server.
        # M 12.13 (BUG-34): vale anche la coppia storica dopo una promozione.
        if not await backup_repo.is_backup_of(source_guild_id, interaction.guild.id):
            await interaction.response.send_message(
                await testo_per(interaction, "restore_questo_server_non_registrato_come"),
                ephemeral=True,
            )
            return

        snapshot = await backup_user_snapshot_repo.get_snapshot(source_guild_id)
        if not snapshot:
            await interaction.response.send_message(
                await testo_per(interaction, "restore_nessuno_snapshot_trovato_per_quel"),
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True)

        # Un solo ripristino alla volta per destinazione e per origine: due insieme rinnoverebbero lo
        # stesso token (Discord ruota il refresh token) e manderebbero DM doppi.
        async with restore_oauth_repo.blocco_restore(interaction.guild.id, source_guild_id) as preso:
            if not preso:
                await interaction.followup.send(
                    await testo_per(interaction, "restore_gia_un_ripristino_in_corso"),
                    ephemeral=True,
                )
                return
            await registra_uso(interaction.guild.id, interaction.user.id, "restore-utenti", str(source_guild_id))
            await self._esegui_restore(interaction, source_guild_id, snapshot)

    async def _esegui_restore(self, interaction, source_guild_id: int, snapshot) -> None:
        modalita = await db.get_guild_setting(
            interaction.guild.id, SETTING_RESTORE_MODE, DEFAULT_RESTORE_MODE
        )
        config_verifica = await verify_repo.get_config(interaction.guild.id)
        ruolo_verificato_id = config_verifica.verified_role_id if config_verifica else None

        contatori = {
            ACTION_AUTO_JOIN: 0,
            ACTION_REQUEST_CONSENT: 0,
            ACTION_CLASSIC_INVITE: 0,
            ACTION_SKIP_BLACKLISTED: 0,
            "dm_falliti": 0,
            "join_falliti": 0,
            "illeggibili": 0,
            "rimandati": 0,
            "gia_contattati": 0,
            "senza_consenso": 0,
            "usciti_da_soli": 0,
            "invito_mancante": 0,
            "ruolo_non_assegnato": 0,
        }

        invito_classico_url: str | None = None

        for entry in snapshot:
            stato_riga = await restore_oauth_repo.get_stato(source_guild_id, entry.user_id)
            bannato = await restore_oauth_repo.e_bannato(source_guild_id, entry.user_id)
            token = await restore_oauth_repo.get_token(source_guild_id, entry.user_id)
            if stato_riga is not None and token is None and not bannato:
                # Riga che non si legge (chiave cambiata, dato rovinato): errore già nel log.
                # Mai un permesso a rientrare: un bannato resta saltato, gli altri si trattano
                # come senza token (nuovo consenso).
                contatori["illeggibili"] += 1
            if token is not None and token.left_at is not None and token.status == STATUS_ACTIVE and not bannato:
                # È uscito da solo dal server principale: non lo si rimette dentro e non lo si contatta.
                contatori["usciti_da_soli"] += 1
                continue
            try:
                token = await self._rinnova_se_serve(source_guild_id, entry.user_id, token)
            except LimiteDiFrequenza:
                contatori["rimandati"] += 1  # il token non è scaduto: niente DM, si riprova dopo
                continue
            token_status = token.status if token is not None else None
            if bannato or stato_riga == STATUS_BANNED_BLACKLISTED:
                token_status = STATUS_BANNED_BLACKLISTED
            token_scaduto = (
                token is not None and token.expires_at < datetime.now(timezone.utc)
            )
            azione = plan_restore_action(modalita, token_status, token_scaduto)

            if azione == ACTION_SKIP_BLACKLISTED:
                contatori[azione] += 1
                continue

            if azione == ACTION_AUTO_JOIN:
                aggiunto = await restore_orchestrator.join_user_via_oauth(
                    bot_token=config.YOKAI_BOT_TOKEN,
                    guild_id=interaction.guild.id,
                    user_id=entry.user_id,
                    access_token=token.access_token,
                )
                if not aggiunto:
                    contatori["join_falliti"] += 1
                    continue
                contatori[azione] += 1  # M 12.11: si conta dopo l'esito
                if ruolo_verificato_id is not None:
                    assegnato = await self._assegna_ruolo_verificato(
                        interaction.guild, entry.user_id, ruolo_verificato_id
                    )
                    if not assegnato:
                        contatori["ruolo_non_assegnato"] += 1
                continue

            if azione in (ACTION_REQUEST_CONSENT, ACTION_CLASSIC_INVITE) and not (
                await restore_oauth_repo.ha_consenso(source_guild_id, entry.user_id)
            ):
                contatori["senza_consenso"] += 1  # M 12.12: niente contatti senza permesso
                continue

            if azione in (ACTION_REQUEST_CONSENT, ACTION_CLASSIC_INVITE) and (
                await restore_oauth_repo.gia_contattato(
                    interaction.guild.id, source_guild_id, entry.user_id
                )
            ):
                contatori["gia_contattati"] += 1  # niente DM ripetuti ai rilanci
                continue

            if azione == ACTION_REQUEST_CONSENT:
                try:
                    url = build_authorize_url(
                        client_id=config.OAUTH2_CLIENT_ID,
                        redirect_uri=config.OAUTH2_REDIRECT_URI,
                        source_guild_id=source_guild_id,
                        target_guild_id=interaction.guild.id,
                        user_id=entry.user_id,
                        signing_key_b64=config.OAUTH_ENCRYPTION_KEY,
                    )
                    utente = await self.bot.fetch_user(entry.user_id)
                    await utente.send(
                        await testo_per(interaction, "restore_il_server_ha_bisogno_di_ripristinarti", pubblica=True, name=interaction.guild.name, p2=STATE_TTL_SECONDS // 86400, url=url)
                    )
                    contatori[azione] += 1
                    await restore_oauth_repo.segna_contattato(
                        interaction.guild.id, source_guild_id, entry.user_id, azione
                    )
                except (discord.Forbidden, discord.NotFound, discord.HTTPException):
                    contatori["dm_falliti"] += 1
                except RestoreStateSigningError:
                    logger.warning(
                        "Impossibile firmare lo state OAuth2 per il restore (OAUTH_ENCRYPTION_KEY "
                        "non configurata): DM di autorizzazione non inviato a %s.",
                        entry.user_id,
                    )
                    contatori["dm_falliti"] += 1
                await _pausa(PAUSA_TRA_DM_SECONDI)
                continue

            if azione == ACTION_CLASSIC_INVITE:
                if invito_classico_url is None:
                    invito_classico_url = await self._crea_invito_classico(interaction)
                if not invito_classico_url:
                    contatori["invito_mancante"] += 1  # M 12.16: niente DM con un invito che non c'è
                    continue
                try:
                    utente = await self.bot.fetch_user(entry.user_id)
                    await utente.send(
                        await testo_per(interaction, "restore_il_server_ha_bisogno_di_ripristinarti_2", pubblica=True, name=interaction.guild.name, invito_classico_url=invito_classico_url)
                    )
                    contatori[azione] += 1
                    await restore_oauth_repo.segna_contattato(
                        interaction.guild.id, source_guild_id, entry.user_id, azione
                    )
                except (discord.Forbidden, discord.NotFound, discord.HTTPException):
                    contatori["dm_falliti"] += 1
                await _pausa(PAUSA_TRA_DM_SECONDI)
                continue

        riepilogo = await testo_per(
            interaction, "restore_riepilogo", auto=contatori[ACTION_AUTO_JOIN], consenso=contatori[ACTION_REQUEST_CONSENT],
            classici=contatori[ACTION_CLASSIC_INVITE], blacklist=contatori[ACTION_SKIP_BLACKLISTED],
            dm_falliti=contatori["dm_falliti"], join_falliti=contatori["join_falliti"], illeggibili=contatori["illeggibili"],
            rimandati=contatori["rimandati"], contattati=contatori["gia_contattati"], senza_consenso=contatori["senza_consenso"],
        )
        if contatori["invito_mancante"]:
            riepilogo += await testo_per(interaction, "restore_riepilogo_invito_mancante", n=contatori["invito_mancante"])
        if contatori["usciti_da_soli"]:
            riepilogo += await testo_per(interaction, "restore_riepilogo_usciti_da_soli", n=contatori["usciti_da_soli"])
        if contatori["ruolo_non_assegnato"]:
            riepilogo += await testo_per(interaction, "restore_riepilogo_ruolo", n=contatori["ruolo_non_assegnato"])
        await self._manda_riepilogo(interaction, riepilogo)

    async def _manda_riepilogo(self, interaction: discord.Interaction, testo: str) -> None:
        """Un solo messaggio finale. Il ciclo può durare più dei 15 minuti di vita
        della risposta dell'interazione: in quel caso il riepilogo va nel canale."""
        try:
            await interaction.followup.send(testo, ephemeral=True)
        except discord.HTTPException:
            canale = interaction.channel
            if canale is not None:
                await canale.send(testo)

    async def _rinnova_se_serve(self, source_guild_id: int, user_id: int, token):
        """
        M 12.10 (LIM-37): un token scaduto o vicino alla scadenza si rinnova con il
        refresh token e si salva. Se Discord rifiuta il rinnovo (token revocato) si
        restituisce il token com'è: sarà trattato come scaduto e si chiede il consenso.
        """
        if token is None or token.status == STATUS_BANNED_BLACKLISTED:
            return token
        if token.expires_at - MARGINE_RINNOVO_TOKEN > datetime.now(timezone.utc):
            return token
        nuovo = await restore_orchestrator.refresh_access_token(
            config.OAUTH2_CLIENT_ID, config.OAUTH2_CLIENT_SECRET, token.refresh_token
        )
        if nuovo is None:
            return token
        await restore_oauth_repo.aggiorna_token(
            source_guild_id, user_id, nuovo.access_token, nuovo.refresh_token, nuovo.expires_at
        )
        return await restore_oauth_repo.get_token(source_guild_id, user_id)

    async def _assegna_ruolo_verificato(
        self, guild: discord.Guild, user_id: int, role_id: int
    ) -> bool:
        """
        SEC-4/SEC-17: il ruolo verificato può aver preso permessi
        pericolosi dopo il /admin-sicurezza-verifica setup, quindi si ricontrolla al
        momento dell'assegnazione. Se non va bene l'utente resta nel
        server senza il ruolo (False) e resta un avviso nei log.
        """
        motivo_rifiuto = motivo_ruolo_automatico_non_assegnabile(guild, role_id)
        if motivo_rifiuto is not None:
            logger.warning(
                "Ruolo verificato %s non assegnato a %s nel server %s durante il restore: %s",
                role_id,
                user_id,
                guild.id,
                motivo_rifiuto,
            )
            return False
        return await restore_orchestrator.assign_role(
            bot_token=config.YOKAI_BOT_TOKEN,
            guild_id=guild.id,
            user_id=user_id,
            role_id=role_id,
        )

    @staticmethod
    def _canali_per_invito(interaction: discord.Interaction) -> list:
        """Dove provare a creare l'invito: il canale del comando (o il padre di un thread), poi i testuali del server."""
        canale = interaction.channel
        if isinstance(canale, discord.Thread):
            canale = canale.parent  # un thread non ha inviti: si usa il canale padre
        candidati = [canale] if canale is not None and hasattr(canale, "create_invite") else []
        me = getattr(interaction.guild, "me", None)
        for altro in getattr(interaction.guild, "text_channels", []):
            if altro in candidati:
                continue
            if me is not None and not altro.permissions_for(me).create_instant_invite:
                continue
            candidati.append(altro)
        return candidati[:3]  # pochi tentativi: niente raffica di richieste a Discord

    async def _crea_invito_classico(self, interaction: discord.Interaction) -> str:
        """L'invito per i DM; stringa vuota se Discord rifiuta (M 12.16: tetto di 1000 inviti, LIM-36)."""
        for canale in self._canali_per_invito(interaction):
            try:
                invito = await canale.create_invite(
                    max_age=7 * 24 * 60 * 60, reason="Restore utenti (SPEC.md §11.11, invito classico)"
                )
            except (discord.HTTPException, AttributeError):
                continue
            return invito.url
        logger.warning("Invito classico non creato nel server %s", interaction.guild.id)
        return ""

    # ------------------------------------------------------------
    # Listener: retention (SPEC.md §11.11)
    # ------------------------------------------------------------
    @commands.Cog.listener()
    async def on_member_ban(self, guild: discord.Guild, user: discord.abc.User) -> None:
        try:
            await restore_oauth_repo.mark_banned(guild.id, user.id)
        except OAuthEncryptionNotConfigured:
            pass  # nessun token salvato per nessuno: nulla da marcare

    @commands.Cog.listener()
    async def on_member_unban(self, guild: discord.Guild, user: discord.abc.User) -> None:
        try:
            await restore_oauth_repo.togli_ban(guild.id, user.id)
        except OAuthEncryptionNotConfigured:
            pass

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member) -> None:
        try:
            voci_kick = [
                voce
                async for voce in member.guild.audit_logs(limit=5, action=discord.AuditLogAction.kick)
            ]
        except discord.Forbidden:
            voci_kick = []  # bot senza permesso "Visualizza registro audit" - non blocchiamo nulla

        try:
            if was_recently_kicked(voci_kick, member.id, datetime.now(timezone.utc)):
                await restore_oauth_repo.mark_kicked(member.guild.id, member.id)
            else:
                await restore_oauth_repo.mark_left_voluntarily(member.guild.id, member.id)
        except OAuthEncryptionNotConfigured:
            pass

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        try:
            await restore_oauth_repo.segna_rientrato(member.guild.id, member.id)
            token = await restore_oauth_repo.get_token(member.guild.id, member.id)
        except OAuthEncryptionNotConfigured:
            return

        from core.repositories.restore_oauth_repo import STATUS_KICKED_FLAGGED

        if token is None or token.status != STATUS_KICKED_FLAGGED:
            return

        canale_id = await db.get_guild_setting(member.guild.id, SETTING_MOD_LOG_CHANNEL)
        if canale_id is None:
            return
        canale = member.guild.get_channel(canale_id)
        if canale is not None:
            await canale.send(
                await testo_guild(member.guild, "restore_era_stato_kickato_e_ha_un", mention=member.mention)
            )


async def setup(bot: commands.Bot) -> None:
    bot.add_dynamic_items(BottoneConsensoRestore)
    await bot.add_cog(RestoreCog(bot))
