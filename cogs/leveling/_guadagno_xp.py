"""
cogs/leveling/_guadagno_xp.py
=============================
XP testuale e vocale, annuncio del livello, ruoli-premio, drop casuali.
L'XP non guarda mai il testo: gli basta sapere che un messaggio è stato inviato. L'XP vocale usa un giro ogni
minuto e non `on_voice_state_update`: si accumula per tutta la permanenza in vocale.
Funzioni coperte: SPEC §15; LIV-013, LIV-019, LIV-043, LIV-046
"""

from __future__ import annotations

import asyncio
import io
import random
import time

import discord
from discord.ext import commands

from core.moderation_shadowban import add_roles_se_libero
from core.voce_eventi_logic import lancia_evento_vocale
from core.database import db
from core.bounded_cache import BoundedCache
from core.i18n import lingua_risposta, t, testo_guild, testo_per
from core.role_safety import check_role_assignable
from core.repositories.blacklist_repo import blacklist_repo
from core.repositories.leveling_repo import leveling_repo
from core.repositories.level_reward_repo import level_reward_repo
from core.ui_base import BaseView
from cogs.leveling._pagine import taglia
from core.rank_card_image import (
    colore_medio,
    render_levelup_card,
)
from core.safe_image import SandboxNonDisponibile, run_image_task
from core.greetings_embed_logic import embed_con_segnaposto
from core.repositories.saved_embed_repo import saved_embed_repo
from core.drop_logic import DEFAULT_DROP_CHANCE, DEFAULT_MAX_COINS, DEFAULT_MIN_COINS, should_trigger_drop
from core.repositories.giveaway_repo import giveaway_repo
from core.repositories.guild_clan_repo import guild_clan_repo
from core.leveling_logic import (
    level_for_xp,
    ConfigLivelli,
    LevelingSettings,
    rendi_annuncio,
    id_canali_per_le_regole,
    deve_annunciare,
    scegli_premi,
    MAX_REAZIONI_AL_GIORNO,
    contesto_con_xp,
    ha_prefisso_ignorato,
    xp_con_moltiplicatore,
    xp_messaggio,
    is_eligible_for_voice_xp,
)
from core.config import config as app_config
from core.repositories.voto_repo import voto_repo
from core.voto_logic import segreto_valido
from core.giro_periodico import giro_periodico
from core.motivi_salvati import motivo_registro
from cogs.leveling._comune import MODULE_LEVELING, logger

# LIV-043: un membro si ricontrolla al massimo ogni 10 minuti; i lavori su molti membri vanno a lotti.
RNG = random.SystemRandom()  # le monete non si indovinano osservando i numeri già usciti
SECONDI_PAUSA_SINCRONIA = 600
LOTTO_SINCRONIA = 50
SECONDI_TRA_LOTTI = 2

# Solo questi tipi di messaggio danno XP: quelli scritti da una persona.
TIPI_DI_MESSAGGIO_CON_XP = (discord.MessageType.default, discord.MessageType.reply)


def tipo_di_canale(canale) -> str:
    """LIV-014/015/016: "forum" (post), "thread", "chat_vocale" (canali vocali e stage) o "testo"."""
    if isinstance(canale, discord.Thread):
        return "forum" if isinstance(getattr(canale, "parent", None), discord.ForumChannel) else "thread"
    if isinstance(canale, (discord.VoiceChannel, discord.StageChannel)):
        return "chat_vocale"
    return "testo"


async def _fattore_voto(guild_id: int, user_id: int) -> float:
    """LIV-019: +N% di XP per qualche ora dopo aver votato il bot. Senza chiave del voto vale 1 e non tocca il database."""
    if not segreto_valido(app_config.VOTO_SEGRETO):
        return 1.0
    try:
        return await voto_repo.fattore_xp(guild_id, user_id)
    except Exception:
        return 1.0


def _sopra_esecutore(guild: discord.Guild, ruolo: discord.Role, esecutore: discord.Member | None) -> bool:
    """Chi lancia il comando non tocca ruoli alti come il suo o di più, tranne il proprietario del server."""
    return (
        esecutore is not None
        and esecutore.id != guild.owner_id
        and ruolo.position >= esecutore.top_role.position
    )


def _ruoli_premio_da_togliere(guild: discord.Guild, id_ruoli: list[int], esecutore) -> list[discord.Role]:
    """Solo i ruoli che il bot può gestire e che chi comanda può toccare."""
    return [
        ruolo for ruolo in filter(None, map(guild.get_role, id_ruoli))
        if not ruolo.managed
        and ruolo.position < guild.me.top_role.position
        and not _sopra_esecutore(guild, ruolo, esecutore)
    ]


class GuadagnoXp:
    """XP da messaggi, reazioni, comandi e voce, con annunci e ruoli-premio."""

    @staticmethod
    async def _xp_totale(guild_id: int, user_id: int) -> int:
        """LIV-031: gli XP totali per il segnaposto {xp} dell'annuncio."""
        return (await leveling_repo.get_totals(guild_id, user_id)).xp_total

    async def _annuncia_level_up(
        self,
        member: discord.Member,
        guild: discord.Guild,
        canale_corrente,
        new_level: int,
        impostazioni: LevelingSettings,
        livello_precedente: int | None = None,
    ) -> None:
        """
        Dice del level-up dove ha scelto il server (spento, canale in cui
        è successo, DM, canale scelto). Un errore di Discord non ferma mai
        l'assegnazione dei ruoli.
        """
        try:
            await leveling_repo.registra_level_up(guild.id, member.id, new_level)  # LIV-039
        except Exception:
            logger.warning("Level-up di %s non registrato nel server %s.", member.id, guild.id)
        ha_premio = False
        ruoli_premio: list[str] = []
        if impostazioni.levelup_only_rewards or impostazioni.levelup_testo:
            premi = await level_reward_repo.get_rewards_up_to_level(guild.id, new_level)
            # Con un salto di più livelli conta il premio di qualunque livello saltato.
            prima = new_level - 1 if livello_precedente is None else min(livello_precedente, new_level - 1)
            dati = [r for r in premi if prima < r.level_threshold <= new_level]
            ha_premio = bool(dati)
            ruoli_premio = [f"<@&{r.role_id}>" for r in dati]
        if not deve_annunciare(new_level, impostazioni, ha_premio, livello_precedente):
            return

        if impostazioni.levelup_testo:  # LIV-034
            testo = rendi_annuncio(
                impostazioni.levelup_testo, utente=member.mention, livello=new_level,
                server=guild.name, ruoli_premio=ruoli_premio,
                xp=await self._xp_totale(guild.id, member.id) if "{xp}" in impostazioni.levelup_testo else 0,
            )
        else:
            testo = t(
                "leveling_levelup_annuncio", await lingua_risposta(guild.id, pubblica=True),
                mention=member.mention, livello=new_level,
            )
        if impostazioni.levelup_mode == "dm":
            destinazione = member
        elif impostazioni.levelup_mode == "canale_scelto":
            destinazione = guild.get_channel(impostazioni.levelup_channel_id or 0)
        else:
            destinazione = canale_corrente
        if destinazione is None:
            return
        extra: dict = {}
        embed = await self._embed_annuncio(guild, member, impostazioni, testo, new_level, ruoli_premio)  # LIV-032
        file = await self._immagine_annuncio(member, impostazioni, new_level)  # LIV-033
        if file is not None:
            extra["file"] = file
            if embed is not None:
                embed.set_image(url=f"attachment://{file.filename}")
        if embed is not None:
            extra["embed"] = embed
        try:
            # Si menziona solo chi è salito di livello: mai ruoli, mai @everyone.
            await destinazione.send(
                testo, allowed_mentions=discord.AllowedMentions(users=[member], roles=False, everyone=False), **extra
            )
        except discord.HTTPException:
            return
        if isinstance(destinazione, discord.TextChannel):  # voce facoltativa del server (solo in un canale, mai nei privati)
            lancia_evento_vocale(guild.id, "livello", destinazione, [member.display_name], livello=new_level)

    async def _embed_annuncio(self, guild, member, impostazioni, testo: str, new_level: int, ruoli_premio: list[str]) -> discord.Embed | None:
        """LIV-032: l'embed salvato scelto dal server, con i segnaposto; None se non c'è o non è valido."""
        if not impostazioni.levelup_embed:
            return None
        try:
            salvato = await saved_embed_repo.get(guild.id, impostazioni.levelup_embed)
            if salvato is None:
                return None
            xp = await self._xp_totale(guild.id, member.id)
            return embed_con_segnaposto(
                salvato.data,
                lambda t: rendi_annuncio(t, utente=member.mention, livello=new_level, server=guild.name, ruoli_premio=ruoli_premio, xp=xp),
            )
        except Exception:
            logger.warning("Embed dell'annuncio non pronto nel server %s.", guild.id, exc_info=True)
            return None

    async def _immagine_annuncio(self, member, impostazioni, new_level: int) -> discord.File | None:
        """LIV-033: la piccola card del level-up; Pillow fuori dal ciclo principale, se fallisce l'annuncio parte senza."""
        if not impostazioni.levelup_immagine:
            return None
        try:
            try:
                avatar = await member.display_avatar.read()
            except Exception:
                avatar = None
            png = await run_image_task(render_levelup_card, member.display_name, new_level, avatar)
            return discord.File(io.BytesIO(png), filename="level-up.png")
        except (SandboxNonDisponibile, Exception):
            logger.warning("Immagine del level-up non disegnata per %s.", member.id, exc_info=True)
            return None

    async def _grant_level_rewards(
        self,
        member: discord.Member,
        guild: discord.Guild,
        new_level: int,
        modo: str = "accumula",
        togli_superiori: bool = False,
        esecutore: discord.Member | None = None,
        avvisa: bool = False,
    ) -> bool:
        """
        Vero se i ruoli sono a posto, falso se Discord ha rifiutato la modifica.
        Condiviso tra XP testuale e vocale (SPEC.md §15.13) — un
        solo punto che assegna i ruoli-premio, non due copie della
        stessa logica. Salta i ruoli che il membro ha già (un
        re-invio ripetuto non deve fallire né generare richieste
        Discord inutili).

        `modo` (NF-15): "accumula" tiene tutti i ruoli dei livelli
        raggiunti; "sostituisci" dà solo quello del livello più alto e
        toglie gli altri ruoli-premio.

        SEC-4/SEC-17: l'assegnazione è automatica (self_service=True),
        quindi ogni ruolo viene ricontrollato con check_role_assignable
        prima di assegnarlo — il ruolo può aver preso permessi
        pericolosi dopo la configurazione del ruolo-premio.

        `esecutore` (modifica a mano dello staff): chi ha lanciato il comando
        non può far dare o togliere ruoli più in alto del suo (a meno che
        non sia il proprietario del server): vale per assegnare e togliere.

        `avvisa` (LIV-047): manda il DM ai ruoli dati che lo chiedono; si usa quando si sale di
        livello, non nel ricontrollo. Un DM chiuso si ignora. Senza il permesso «Gestisci ruoli»
        il bot salta tutto e lo scrive nel registro una volta sola per server.
        """
        ricompense, non_piu_raggiunti = await self._premi_del_livello(member, guild, new_level, togli_superiori)
        if not ricompense and not non_piu_raggiunti:
            return True

        id_da_dare, id_da_togliere = scegli_premi(ricompense, modo)
        posseduti = {ruolo.id for ruolo in member.roles}
        da_assegnare = self._ruoli_premio_da_dare(guild, [i for i in id_da_dare if i not in posseduti], esecutore)
        da_togliere = _ruoli_premio_da_togliere(guild, [i for i in id_da_togliere if i in posseduti], esecutore)
        da_togliere_sempre = _ruoli_premio_da_togliere(guild, [i for i in non_piu_raggiunti if i in posseduti], esecutore)
        if (da_assegnare or da_togliere or da_togliere_sempre) and not guild.me.guild_permissions.manage_roles:
            self._avvisa_una_volta(guild.id, 0, "Al bot manca «Gestisci ruoli»: ruoli-premio %s saltati.")
            return False

        # "Sostituisci": i vecchi ruoli si tolgono SOLO se il nuovo è arrivato
        # (o c'era già). Un ruolo nuovo non assegnabile non lascia il membro
        # senza nessun ruolo-premio.
        if not set(id_da_dare) <= posseduti | {ruolo.id for ruolo in da_assegnare}:
            da_togliere = []
        try:
            if da_assegnare:
                await add_roles_se_libero(
                    member, *da_assegnare,
                    reason=await motivo_registro(guild, "reg_leveling_ruolo_premio_per_aver_raggiunto", new_level=new_level),
                )
            if da_togliere:
                await member.remove_roles(
                    *da_togliere,
                    reason=await motivo_registro(guild, "reg_leveling_ruolo_premio_sostituito_al_livello", new_level=new_level),
                )
            if da_togliere_sempre:
                await member.remove_roles(
                    *da_togliere_sempre,
                    reason=await motivo_registro(guild, "reg_leveling_livello_sceso_ruolo_premio_non", new_level=new_level),
                )
        except discord.HTTPException:
            logger.warning(
                "Impossibile aggiornare i ruoli-premio di %s nel server %s.", member.id, guild.id
            )
            return False
        if avvisa and da_assegnare:
            await self._avvisa_in_dm(member, guild, da_assegnare, ricompense)
        return True

    async def _premi_del_livello(self, member, guild, livello: int, togli_superiori: bool) -> tuple[list, list[int]]:
        """I premi che spettano a questo livello e gli ID dei ruoli che non spettano più."""
        ricompense = await level_reward_repo.get_rewards_up_to_level(guild.id, livello)
        non_piu_raggiunti = []
        if togli_superiori:
            non_piu_raggiunti = [
                r.role_id
                for r in await level_reward_repo.list_rewards(guild.id)
                if r.level_threshold > livello
            ]
        if any(r.livello_vocale for r in ricompense):  # LIV-046: serve anche il livello vocale
            impostazioni_voce = (await self._config(guild.id)).impostazioni
            livello_vocale = level_for_xp(
                await leveling_repo.xp_vocale(guild.id, member.id), impostazioni_voce.max_level, impostazioni_voce.formula
            )
            if togli_superiori:
                non_piu_raggiunti += [r.role_id for r in ricompense if r.livello_vocale > livello_vocale]
            ricompense = [r for r in ricompense if r.livello_vocale <= livello_vocale]
        return ricompense, non_piu_raggiunti

    def _ruoli_premio_da_dare(self, guild: discord.Guild, id_ruoli: list[int], esecutore) -> list[discord.Role]:
        ruoli = []
        for ruolo in filter(None, map(guild.get_role, id_ruoli)):
            if check_role_assignable(guild, ruolo, guild.me, self_service=True) is not None:
                self._avvisa_una_volta(guild.id, ruolo.id, "Ruolo-premio %s non assegnabile (gerarchia o permessi).")
            elif not _sopra_esecutore(guild, ruolo, esecutore):
                ruoli.append(ruolo)
        return ruoli

    def _avvisa_una_volta(self, guild_id: int, ruolo_id: int, messaggio: str) -> None:
        """Un problema di ruoli (gerarchia, permesso) si scrive nel registro una volta sola per server e ruolo."""
        visti = self.__dict__.setdefault("_problemi_ruoli", BoundedCache(max_size=5_000))
        if (guild_id, ruolo_id) in visti:
            return
        visti.set((guild_id, ruolo_id), True)
        logger.warning(messaggio + " Server %s.", ruolo_id or guild_id, guild_id)

    async def _avvisa_in_dm(self, member, guild, dati: list, ricompense: list) -> None:
        """LIV-047: DM per i ruoli appena dati che lo chiedono. DM chiusi: si ignora, mai un secondo tentativo."""
        vogliono = {r.role_id for r in ricompense if r.avvisa_dm}
        nomi = [ruolo.name for ruolo in dati if ruolo.id in vogliono]
        if not nomi:
            return
        testo = await testo_guild(guild, "premi_dm", server=taglia(guild.name, 100), ruoli=", ".join(nomi))
        try:
            await member.send(testo[:2000])
        except discord.HTTPException:
            logger.info("Avviso del ruolo-premio non mandato a %s: DM chiusi.", member.id)

    async def _ha_premi_vocali(self, guild_id: int) -> bool:
        """LIV-046: il server ha ruoli premio con livello vocale? Si rilegge ogni 5 minuti, non a ogni minuto vocale."""
        memoria = self.__dict__.setdefault("_premi_vocali", BoundedCache(max_size=5_000))
        adesso = time.monotonic()
        noto = memoria.get(guild_id)
        if noto is not None and adesso - noto[0] < 300:
            return noto[1]
        valore = await level_reward_repo.ha_requisiti_vocali(guild_id)
        memoria.set(guild_id, (adesso, valore))
        return valore

    async def sincronizza_premi(self, guild, member, forza: bool = False):
        """
        LIV-043: rimette a posto i ruoli-premio di un membro in base al suo livello (dà quelli
        raggiunti, toglie gli altri). Al massimo una volta ogni 10 minuti per membro, salvo `forza`.
        None = in pausa o bot; altrimenti l'esito di `_grant_level_rewards`.
        """
        if getattr(member, "bot", False):
            return None
        visti = self.__dict__.setdefault("_sincronia", BoundedCache(max_size=20_000))
        chiave = (guild.id, member.id)
        adesso = time.monotonic()
        ultima = visti.get(chiave)
        if not forza and ultima is not None and adesso - ultima < SECONDI_PAUSA_SINCRONIA:
            return None
        visti.set(chiave, adesso)
        impostazioni = (await self._config(guild.id)).impostazioni
        livello = (await leveling_repo.get_totals(guild.id, member.id)).level
        return await self._grant_level_rewards(
            member, guild, livello, impostazioni.reward_mode, togli_superiori=True
        )

    async def sincronizza_server(self, guild, user_ids=()) -> int:
        """
        LIV-043: ricontrolla i premi di chi tiene un ruolo-premio e delle persone indicate (dopo un
        azzeramento o un ripristino). A lotti di 50 con pausa: niente raffiche verso Discord.
        Restituisce quanti membri ha controllato.
        """
        membri: dict[int, discord.Member] = {}
        for premio in await level_reward_repo.list_rewards(guild.id):
            ruolo = guild.get_role(premio.role_id)
            for m in getattr(ruolo, "members", []) or []:
                membri[m.id] = m
        for uid in user_ids:
            if uid not in membri and (m := guild.get_member(uid)) is not None:
                membri[uid] = m
        elenco = list(membri.values())
        for inizio in range(0, len(elenco), LOTTO_SINCRONIA):
            for m in elenco[inizio:inizio + LOTTO_SINCRONIA]:
                try:
                    await self.sincronizza_premi(guild, m, forza=True)
                except Exception:
                    logger.warning("Premi di %s non ricontrollati nel server %s.", m.id, guild.id, exc_info=True)
            if inizio + LOTTO_SINCRONIA < len(elenco):
                await asyncio.sleep(SECONDI_TRA_LOTTI)
        return len(elenco)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        """LIV-043: chi rientra riprende i suoi ruoli-premio (se il modulo è acceso)."""
        try:
            if member.bot or not await db.is_module_active_for_guild(member.guild.id, MODULE_LEVELING):
                return
            await self.sincronizza_premi(member.guild, member)
        except Exception:
            logger.warning("Premi di %s non ricontrollati all'ingresso.", member.id, exc_info=True)

    class DropClaimView(BaseView):
        """
        "Primo che clicca vince" — self.claimed_by è lo stato
        condiviso in memoria per QUESTO drop specifico (un'istanza
        per drop, non persistita: se il bot si riavvia mentre un
        drop è ancora aperto, va semplicemente perso, accettabile
        per una piccola sorpresa occasionale).
        """

        def __init__(self, guild_id: int, amount: int, lingua: str = "it") -> None:
            super().__init__(timeout=120)
            self.guild_id = guild_id
            self.amount = amount
            self.lingua = lingua  # lingua del server: il drop è un messaggio pubblico
            self.claimed_by: int | None = None
            self.raccogli.label = t("leveling_drop_raccogli", lingua)

        @discord.ui.button(emoji="💰", style=discord.ButtonStyle.success)
        async def raccogli(
            self, interaction: discord.Interaction, button: discord.ui.Button
        ) -> None:
            # BUG-17: nessun await tra controllo e assegnazione: è atomico.
            if self.claimed_by is not None:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_questo_drop_gia_stato_raccolto"), ephemeral=True
                )
                return

            self.claimed_by = interaction.user.id
            await leveling_repo.add_coins(self.guild_id, interaction.user.id, self.amount)

            button.disabled = True
            button.label = t("leveling_drop_raccolto_da", self.lingua, nome=interaction.user.display_name)
            await interaction.response.edit_message(view=self)

    async def _colore_server(self, guild: discord.Guild, impostazioni: LevelingSettings) -> str | None:
        """LIV-056: il colore predefinito delle card del server; «auto» è il colore medio dell'icona."""
        scelto = impostazioni.card_colore
        if scelto.startswith("#"):
            return scelto
        if scelto != "auto" or guild.icon is None:
            return None
        chiave = (guild.id, guild.icon.key)
        noto = self._colori_icona.get(chiave)
        if noto is not None:
            return noto or None  # "" = icona già provata e non leggibile
        try:
            colore = await run_image_task(colore_medio, await guild.icon.read())
        except (SandboxNonDisponibile, Exception):
            colore = None
        self._colori_icona.set(chiave, colore or "")
        return colore

    async def _xp_testuale(
        self, message: discord.Message, config: ConfigLivelli, id_ruoli: list[int], id_canale: list[int]
    ) -> None:
        # Chi è escluso (canale, categoria o ruolo) non dà XP nemmeno alla
        # gilda: questo metodo non viene chiamato (vedi on_message).
        impostazioni = config.impostazioni
        # LIV-018: i comandi di altri bot (prefisso) non danno XP.
        if ha_prefisso_ignorato(message.content, impostazioni.prefissi_ignorati):
            return
        clan = await guild_clan_repo.get_member_clan_in_guild(message.guild.id, message.author.id)
        if clan is not None and clan.officialized:
            # Lato TESTUALE del guadagno ×2 di gilda (SPEC.md
            # §15.14) — indipendente dall'XP personale sotto: stesso
            # cooldown del testo normale, nessuna coin, nessun boost
            # (scoped al solo vocale, Fase 54). Un fallimento qui non
            # deve mai impedire l'XP personale.
            await guild_clan_repo.apply_text_tick(clan.id, message.author.id)

        await self._assegna_xp_testo(
            message.author, message.guild, message.channel, config, id_ruoli, id_canale,
            xp_messaggio(
                impostazioni, message.content,
                any((a.content_type or "").startswith("image/") for a in message.attachments),
            ),
        )

    async def _assegna_xp_testo(
        self, utente, guild, canale, config: ConfigLivelli, id_ruoli: list[int], id_canale: list[int], base: int
    ) -> None:
        """Dà l'XP testuale (stessa attesa per messaggi e comandi) e annuncia il level-up."""
        impostazioni = config.impostazioni
        importo = xp_con_moltiplicatore(base, config.moltiplicatore(id_canale, id_ruoli) * await _fattore_voto(guild.id, utente.id))
        risultato = await leveling_repo.add_text_xp(
            guild.id,
            utente.id,
            amount=importo,
            cooldown_seconds=impostazioni.text_cooldown_seconds,
            max_level=impostazioni.max_level,
            formula=impostazioni.formula,
        )
        if risultato.granted and risultato.leveled_up:
            await self._annuncia_level_up(
                utente, guild, canale, risultato.new_level, impostazioni, risultato.previous_level,
            )
            await self._grant_level_rewards(
                utente, guild, risultato.new_level, impostazioni.reward_mode, avvisa=True
            )

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent) -> None:
        """
        LIV-008/009: XP a chi mette una reazione e a chi la riceve (spento di base). Mai su se stessi,
        mai da o verso un bot; stesse esclusioni dell'XP dei messaggi; attesa e tetto al giorno nel database.
        """
        membro = payload.member
        if payload.guild_id is None or membro is None or membro.bot:
            return
        guild = membro.guild
        try:
            if not await db.is_module_active_for_guild(guild.id, MODULE_LEVELING):
                return
            config = await self._config(guild.id)
            imp = config.impostazioni
            if not (imp.xp_reazione_messa or imp.xp_reazione_ricevuta):
                return
            canale = guild.get_channel_or_thread(payload.channel_id)
            id_canale = id_canali_per_le_regole(canale) if canale is not None else [payload.channel_id]
            if not contesto_con_xp(imp, tipo_di_canale(canale)):
                return
            autore_id = payload.message_author_id
            if autore_id is None or autore_id == membro.id:
                return  # autore ignoto o reazione al proprio messaggio
            autore = guild.get_member(autore_id)
            if autore is not None and autore.bot:
                return
            if imp.xp_reazione_messa:
                await self._xp_reazione(membro, canale, id_canale, config, "messa", imp.xp_reazione_messa)
            if imp.xp_reazione_ricevuta and autore is not None:
                await self._xp_reazione(autore, canale, id_canale, config, "ricevuta", imp.xp_reazione_ricevuta)
        except Exception:
            logger.warning("XP della reazione non assegnati (server %s).", guild.id, exc_info=True)

    async def _xp_reazione(
        self, utente, canale, id_canale: list[int], config: ConfigLivelli, direzione: str, base: int
    ) -> None:
        imp = config.impostazioni
        id_ruoli = [r.id for r in getattr(utente, "roles", [])]
        if config.e_escluso(id_canale, id_ruoli) or await blacklist_repo.is_user_blacklisted(utente.id):
            return
        importo = xp_con_moltiplicatore(base, config.moltiplicatore(id_canale, id_ruoli) * await _fattore_voto(utente.guild.id, utente.id))
        risultato = await leveling_repo.add_reaction_xp(
            utente.guild.id, utente.id, importo, direzione, imp.reazioni_attesa,
            max_level=imp.max_level, formula=imp.formula, tetto_giorno=MAX_REAZIONI_AL_GIORNO,
        )
        if risultato.granted and risultato.leveled_up:
            await self._annuncia_level_up(
                utente, utente.guild, canale, risultato.new_level, imp, risultato.previous_level
            )
            await self._grant_level_rewards(
                utente, utente.guild, risultato.new_level, imp.reward_mode, avvisa=True
            )

    @commands.Cog.listener()
    async def on_app_command_completion(self, interaction: discord.Interaction, command) -> None:
        """LIV-017: un comando slash riuscito dà XP, se il server lo ha acceso (di base no)."""
        utente, guild = interaction.user, interaction.guild
        if guild is None or utente is None or getattr(utente, "bot", False):
            return
        if interaction.type is not discord.InteractionType.application_command:
            return
        try:
            if not await db.is_module_active_for_guild(guild.id, MODULE_LEVELING):
                return
            config = await self._config(guild.id)
            if not config.impostazioni.xp_comandi:
                return
            if await blacklist_repo.is_user_blacklisted(utente.id):
                return
            id_ruoli = [r.id for r in getattr(utente, "roles", [])]
            id_canale = id_canali_per_le_regole(interaction.channel) if interaction.channel else []
            if config.e_escluso(id_canale, id_ruoli):
                return
            # Importo fisso (non conta parole): stessa attesa dell'XP dei messaggi, così non si somma.
            await self._assegna_xp_testo(
                utente, guild, interaction.channel, config, id_ruoli, id_canale, config.impostazioni.text_xp
            )
        except Exception:
            logger.warning("XP del comando non assegnati (server %s).", guild.id, exc_info=True)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or message.guild is None:
            return
        # I messaggi di sistema (boost, messaggio fissato, benvenuto
        # automatico) hanno un autore vero ma non li ha scritti lui.
        if message.type not in TIPI_DI_MESSAGGIO_CON_XP:
            return

        # SEC-10: un utente in blacklist non deve continuare a
        # guadagnare XP/coin scrivendo messaggi.
        if await blacklist_repo.is_user_blacklisted(message.author.id):
            return

        if not await db.is_module_active_for_guild(message.guild.id, MODULE_LEVELING):
            return

        config = await self._config(message.guild.id)
        id_ruoli = [r.id for r in getattr(message.author, "roles", [])]
        # NF-15: canali e ruoli senza XP. Il drop sotto resta indipendente.
        # Un thread o un post di forum vale come il suo canale di origine.
        id_canale = id_canali_per_le_regole(message.channel)
        if not config.e_escluso(id_canale, id_ruoli) and contesto_con_xp(
            config.impostazioni, tipo_di_canale(message.channel)
        ):
            # NF-28: i messaggi contano per i giveaway che chiedono un minimo,
            # con le stesse esclusioni e la stessa attesa dell'XP testuale.
            try:
                await giveaway_repo.count_message(
                    message.guild.id, message.author.id,
                    config.impostazioni.text_cooldown_seconds,
                )
            except Exception:
                logger.warning("Messaggi dei giveaway non contati nel server %s.", message.guild.id)
            await self._xp_testuale(message, config, id_ruoli, id_canale)

        await self._drop_casuale(message, config.impostazioni)

    async def _drop_casuale(self, message: discord.Message, impostazioni: LevelingSettings) -> None:
        """ECO-053: con la probabilità scelta dal server compare un drop (primo che clicca vince)."""
        per_mille = getattr(impostazioni, "drop_per_mille", 5)  # le impostazioni finte dei test possono non averlo
        if per_mille <= 0:
            return
        if getattr(impostazioni, "drop_canale_id", None) and impostazioni.drop_canale_id not in id_canali_per_le_regole(message.channel):
            return
        # Il tiro si riscala sulla probabilità di base (0,5%): scatta se tiro < probabilità del server.
        if not should_trigger_drop(RNG.random() * DEFAULT_DROP_CHANCE / (per_mille / 1000)):
            return
        adesso = time.monotonic()
        if adesso - self._ultimo_drop.get(message.guild.id, -1e9) < getattr(impostazioni, "drop_pausa", 0):
            return
        self._ultimo_drop[message.guild.id] = adesso
        importo = RNG.randint(getattr(impostazioni, "drop_min", DEFAULT_MIN_COINS), max(getattr(impostazioni, "drop_min", DEFAULT_MIN_COINS), getattr(impostazioni, "drop_max", DEFAULT_MAX_COINS)))
        view = self.DropClaimView(message.guild.id, importo, await lingua_risposta(message.guild.id, pubblica=True))
        try:
            await message.channel.send(
                await testo_guild(message.guild, "leveling_e_apparso_un_drop_di", importo=importo, moneta=getattr(impostazioni, 'currency_name', 'coin')),
                view=view,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except discord.HTTPException:
            pass

    # ================================================================
    # XP vocale — task periodico
    # ================================================================
    @giro_periodico(seconds=60)
    async def _voice_xp_tick(self) -> None:
        for guild in self.bot.guilds:
            try:
                if not await db.is_module_active_for_guild(guild.id, MODULE_LEVELING):
                    continue
                await self._process_guild_voice_xp(guild)
            except Exception:
                # Un errore in UN server non deve interrompere il
                # giro per tutti gli altri.
                logger.exception(
                    "Errore nel calcolo XP vocale per il server %s", guild.id
                )

    @_voice_xp_tick.before_loop
    async def _before_voice_xp_tick(self) -> None:
        await self.bot.wait_until_ready()

    async def _process_guild_voice_xp(self, guild: discord.Guild) -> None:
        afk_channel_id = guild.afk_channel.id if guild.afk_channel else None

        # PERF-4: si raccolgono tutti i presenti del server e si scrive in
        # una volta sola (una query per la blacklist, una transazione per
        # l'XP), non una transazione per ogni persona.
        config = await self._config(guild.id)
        presenti: list[tuple[discord.Member, discord.VoiceChannel, bool]] = []
        moltiplicatori: dict[int, float] = {}
        for channel in guild.voice_channels:
            members = [m for m in channel.members if not m.bot]
            if not members:
                continue

            is_afk = channel.id == afk_channel_id
            for member in members:
                imp = config.impostazioni
                others_not_muted = sum(
                    1
                    for other in members
                    if other.id != member.id and (not imp.anti_farm or not other.voice.self_mute)
                )
                eligible = is_eligible_for_voice_xp(
                    is_self_deaf=member.voice.self_deaf,
                    is_afk_channel=is_afk,
                    other_members_not_self_muted=others_not_muted,
                    min_persone=imp.voce_min_persone,  # LIV-011
                    anti_farm=imp.anti_farm,  # LIV-012
                )
                id_ruoli = [r.id for r in getattr(member, "roles", [])]
                # NF-15: canali e ruoli senza XP valgono come non idonei.
                id_canale = id_canali_per_le_regole(channel)
                if config.e_escluso(id_canale, id_ruoli):
                    eligible = False
                moltiplicatori[member.id] = config.moltiplicatore(id_canale, id_ruoli) * await _fattore_voto(guild.id, member.id)
                presenti.append((member, channel, eligible))

        if not presenti:
            return

        # SEC-10: un utente in blacklist non deve continuare a
        # guadagnare XP vocale.
        bloccati = await blacklist_repo.blacklisted_among([m.id for m, _, _ in presenti])
        presenti = [p for p in presenti if p[0].id not in bloccati]
        if not presenti:
            return

        risultati = await leveling_repo.add_voice_minutes(
            guild.id,
            [(m.id, ch.id, ok) for m, ch, ok in presenti],
            impostazioni=config.impostazioni,
            moltiplicatori=moltiplicatori,
        )
        if risultati and await self._ha_premi_vocali(guild.id):
            # LIV-046: il livello vocale può essere salito anche senza un level-up totale: si ricontrolla (al massimo
            # ogni 10 minuti per membro).
            for member, _, _ in presenti:
                grant = risultati.get(member.id)
                if grant is not None and grant.xp_granted > 0 and not grant.leveled_up:
                    try:
                        await self.sincronizza_premi(guild, member)
                    except Exception:
                        logger.warning("Premi vocali di %s non ricontrollati.", member.id, exc_info=True)
        for member, channel, _ in presenti:
            grant = risultati.get(member.id)
            if grant is None or not grant.leveled_up:
                continue
            # Il canale "corrente" è quello VOCALE stesso: i canali vocali
            # moderni hanno la propria chat integrata, ed è l'unico posto
            # sensato per un task periodico che gira su più server insieme.
            await self._annuncia_level_up(
                member, guild, channel, grant.new_level, config.impostazioni,
                grant.previous_level,
            )
            await self._grant_level_rewards(
                member, guild, grant.new_level, config.impostazioni.reward_mode, avvisa=True
            )
