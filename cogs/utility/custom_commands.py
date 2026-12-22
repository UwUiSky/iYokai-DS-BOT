"""
cogs/utility/custom_commands.py
===============================
Comandi personalizzati del server, detti tag (NF-09, SPEC §22.5): un nome,
un testo o un embed, un ruolo da dare o togliere, una pausa. Si usano con
`/utility-server tag usa` e anche scrivendo `!nome` (o `<extra>nome`, se l'admin ha
aggiunto un prefisso in più: guild_config.prefix, M 10.15, D146). Si gestiscono con
`/admin-messaggi-tag crea|modifica|elimina|elenco|prefisso`.
Funzioni coperte: SPEC §22 (NF-09), catalogo #128 UTL-003, 012, 038 (r2utl)
"""

from __future__ import annotations

import logging
from zoneinfo import ZoneInfo
from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands

from core import alias_servizio
from core.alias_comandi import MAX_LUNGHEZZA_PREFISSO, ErroreAlias
from core.moderation_shadowban import add_roles_se_libero
from core.admin_mentions_logic import menzioni_ammesse, utente_puo_pingare_ruoli
from core.bounded_cache import BoundedCache
from core.controllo_link import togli_link_pericolosi
from core.command_access import Livello, autocomplete_protetto
from core.command_groups import CogConGruppi, SOTTOGRUPPI, comando_di_gruppo
from core.custom_command_logic import (
    MAX_ARGOMENTI,
    MAX_NOME,
    MAX_PAUSA,
    MAX_TAG,
    MAX_TESTO,
    AZIONE_CANCELLA_RISPOSTA,
    azione_ruolo,
    vietato_a,
    costruisci_risposta,
    dividi_testo,
    e_nuovo_innesco,
    ha_il_permesso,
    scegli_pesata,
    nome_da_messaggio,
    pausa_residua,
)
from core.database import db
from core.repositories.blacklist_repo import blacklist_repo
from core import tag_script_logic as tag_script
from core.i18n import lingua_interazione, lingua_server, t, testo_errore, testo_guild, testo_per
from core.repositories.tag_inneschi_repo import tag_inneschi_repo
from core.repositories.tag_script_repo import massimo_chiavi, tag_script_repo
from core.tag_script_logic import ha_script
from core.tag_eliminazione import pulisci_tag_eliminato
from core.nome_logic import normalizza_nome
from core.lista_limiti_logic import righe_entro_limite
from core.premium import PremiumModule, registry
from core.embed_builder_logic import costruisci as costruisci_embed, da_json
from core.repositories.custom_command_repo import custom_command_repo
from core.repositories.saved_embed_repo import saved_embed_repo
from core.scheduler import in_seconds, scheduler
from core import azioni_sicure
from core.role_safety import check_role_assignable, motivo_ruolo_automatico_non_assegnabile
from core.motivi_salvati import motivo_registro

PAUSA_MINIMA_INNESCO = 3  # secondi tra due richieste dello stesso utente, anche con cooldown 0
logger = logging.getLogger("iyokai.custom_commands")

MODULE_CUSTOM_COMMANDS = "custom_commands"

_SG_COMANDI = ("comandi", "Comandi personalizzati e risposte automatiche")
TESTO_VUOTO = t("customcomman_vuoto", "it")  # in italiano, per i test; chi risponde usa la lingua del server

# (server, nome, utente) -> ultimo uso
_ultimo_uso: BoundedCache[tuple[int, str, int], datetime] = BoundedCache(max_size=20_000)

_SCELTE_AZIONE = [
    app_commands.Choice(name="nessuna", value="nessuna"),
    app_commands.Choice(name="dai il ruolo", value="dai"),
    app_commands.Choice(name="togli il ruolo", value="togli"),
    app_commands.Choice(name="alterna", value="alterna"),
]


class CustomCommandsCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    # ================================================================
    # Uso
    # ================================================================
    async def _prefissi(self, guild_id: int) -> tuple[str, ...]:
        """I prefissi del server: gli stessi degli alias (`core/comandi/alias_servizio.py`), sempre `!` più l'extra."""
        return await alias_servizio.prefissi_server(guild_id)

    async def _prepara(self, tag, membro: discord.Member, canale, argomenti: str, bersaglio: discord.abc.User | None = None,
                       ruolo: bool = True):
        """(testo, nota sul ruolo): applica il ruolo del tag (se `ruolo`) e costruisce la risposta (una a caso se ce ne sono con peso)."""
        lingua = await lingua_server(membro.guild.id)  # la risposta del tag è un messaggio pubblico
        nota = await self._applica_ruolo(tag, membro, lingua) if ruolo else None
        base = scegli_pesata(await custom_command_repo.get_risposte(tag.guild_id, tag.name)) or tag.response
        valori = {
            "user": membro.mention,
            "username": membro.display_name,
            "server": membro.guild.name,
            "channel": getattr(canale, "mention", ""),
            "args": argomenti,
            "bersaglio": bersaglio.mention if bersaglio is not None else "",
        }
        if ha_script(base):
            autore = getattr(tag, "created_by", None)
            creatore = membro.guild.get_member(autore) if autore else None
            staff = creatore is not None and creatore.guild_permissions.manage_guild
            archivio = tag_script_repo.archivio(tag.guild_id, lambda: massimo_chiavi(tag.guild_id, self.bot), autore=autore,
                                                massimo_autore=None if staff else tag_script.MAX_CHIAVI_AUTORE)
            esito = await tag_script.esegui(base, tag_script.Contesto(valori=valori, adesso=datetime.now(ZoneInfo("Europe/Rome")), archivio=archivio))
            if esito.errore is not None:
                logger.info("Tag %s: script fermato (%s).", tag.name, esito.errore.chiave)
                try:
                    await tag_script_repo.registra_errore(tag.guild_id, tag.name, esito.errore.chiave, esito.errore.dettaglio)
                except Exception:
                    logger.warning("Errore dello script del tag %s non registrato.", tag.name, exc_info=True)
                return await testo_guild(membro.guild, "tag_script_fermato", nome=tag.name), nota
            base = esito.testo
        return costruisci_risposta(base, valori).strip() or t("customcomman_vuoto", lingua), nota

    @staticmethod
    def _rifiuto(tag, membro: discord.Member, canale, bersaglio) -> str | None:
        """La chiave del testo se il tag non si può usare qui: permesso, canale NSFW, bersaglio mancante."""
        if not ha_il_permesso(membro.guild_permissions, tag.permesso):
            return "tag_manca_permesso"
        if tag.solo_nsfw and not (hasattr(canale, "is_nsfw") and canale.is_nsfw()):
            return "tag_solo_nsfw"
        if tag.bersaglio and bersaglio is None:
            return "tag_serve_bersaglio"
        vietato = vietato_a(tag, membro, canale)  # UTL-014
        if vietato is not None:
            return vietato
        if tag.cancella_messaggi and not (hasattr(canale, "permissions_for") and canale.permissions_for(membro).manage_messages):
            return "tag_serve_gestire_messaggi"  # chi pulisce il canale deve poterlo fare da solo
        return None

    @staticmethod
    async def _rifiuto_gruppo(tag, membro: discord.Member, canale) -> str | None:
        """Le regole del gruppo del tag: un solo canale e/o un ruolo richiesto."""
        if not tag.gruppo:
            return None
        regole = await custom_command_repo.gruppo(tag.guild_id, tag.gruppo)
        if regole is None:
            return None
        if regole["canale_id"] and getattr(canale, "id", None) != regole["canale_id"]:
            return "tag_gruppo_canale"
        if regole["ruolo_id"] and regole["ruolo_id"] not in {r.id for r in membro.roles} and not membro.guild_permissions.administrator:
            return "tag_gruppo_ruolo"
        return None

    @staticmethod
    def _destinazione(tag, membro: discord.Member, canale):
        """(dove scrivere, se la risposta va tenuta fuori dal canale). «altro» senza canale valido torna nel canale."""
        if tag.invio == "privato":
            return membro, True
        if tag.invio == "altro" and tag.canale_id:
            altro = membro.guild.get_channel(tag.canale_id)
            if isinstance(altro, discord.abc.Messageable) and altro.permissions_for(membro.guild.me).send_messages:
                return altro, True
        return canale, False

    @staticmethod
    def _menzioni(tag, guild, *utenti) -> discord.AllowedMentions:
        """Il tag di chi non è staff (o di un creatore uscito) menziona solo chi lo usa e il bersaglio: gli script non
        possono rifare la menzione di un altro. Il tag dello staff può citare chi vuole (D12: mai @everyone né @here)."""
        creatore = guild.get_member(tag.created_by) if getattr(tag, "created_by", None) and guild else None
        if getattr(tag, "created_by", None) is None or (creatore is not None and creatore.guild_permissions.manage_guild):
            return menzioni_ammesse(tag.ping_ruoli)
        return discord.AllowedMentions(
            everyone=False, roles=bool(tag.ping_ruoli), replied_user=False,
            users=[discord.Object(id=u.id) for u in utenti if u is not None],
        )

    @staticmethod
    async def _manda(invia, tag, testo: str, autore: discord.abc.User | None = None, menzioni: discord.AllowedMentions | None = None):
        """Manda il testo (diviso in due se supera 2.000 caratteri; embed fino a 4.096). Mette le reazioni e prenota la
        cancellazione se il tag la chiede. Con `autore` e invio «altro» la risposta pinga chi ha usato il tag (UTL-038).
        Se il tag ha un embed salvato (UTL-018) lo manda con il testo. Ritorna l'ultimo messaggio."""
        menzioni = menzioni or menzioni_ammesse(tag.ping_ruoli)
        testo, _ = await togli_link_pericolosi(testo)  # AMD-030: il bot non pubblica link giudicati pericolosi
        ping = f"{autore.mention} " if autore is not None and tag.invio == "altro" else ""
        salvato = await saved_embed_repo.get(tag.guild_id, tag.embed_nome) if tag.embed_nome else None
        if salvato is not None:
            inviati = [await invia((ping + testo)[:2000], embed=costruisci_embed(da_json(salvato.data)), allowed_mentions=menzioni)]
        elif tag.use_embed:
            inviati = [await invia(ping.strip() or None, embed=discord.Embed(description=testo[:4096]), allowed_mentions=menzioni)]
        else:
            pezzi = dividi_testo(testo)
            if ping and pezzi:
                pezzi[0] = (ping + pezzi[0])[:2000]
            inviati = [await invia(pezzo, allowed_mentions=menzioni) for pezzo in pezzi]
        for messaggio in inviati:
            if messaggio is None:
                continue
            for emoji in tag.reazioni or ():
                try:
                    await messaggio.add_reaction(emoji)
                except discord.HTTPException:
                    break  # emoji non valida o permesso tolto: il tag ha risposto lo stesso
            if tag.si_cancella_dopo:
                try:
                    await scheduler.schedule(
                        tag.guild_id, 0, AZIONE_CANCELLA_RISPOSTA, in_seconds(tag.si_cancella_dopo),
                        {"channel_id": messaggio.channel.id, "message_id": messaggio.id})
                except Exception:
                    logger.warning("Cancellazione del tag %s non prenotata.", tag.name, exc_info=True)
        return inviati[-1] if inviati else None

    async def handle_cancella_risposta(self, guild_id: int, user_id: int, payload: dict) -> None:
        """Handler dello scheduler: cancella la risposta di un tag. Se è già sparita non c'è niente da fare."""
        canale = self.bot.get_channel(payload.get("channel_id", 0))
        if canale is None:
            return
        try:
            await canale.get_partial_message(payload["message_id"]).delete()
        except discord.NotFound:
            return

    async def _pulisci_canale(self, tag, canale, prima_di: int) -> None:
        """Cancella gli ultimi N messaggi del canale (non fissati, più giovani di 14 giorni) prima del comando."""
        limite = datetime.now(timezone.utc) - timedelta(days=14, minutes=-5)
        try:
            await canale.purge(limit=tag.cancella_messaggi, before=discord.Object(id=prima_di), bulk=True,
                               check=lambda m: not m.pinned and m.created_at > limite, reason=await motivo_registro(canale, "reg_custom_commands_tag", name=tag.name))
        except discord.HTTPException:
            logger.warning("Tag %s: pulizia del canale %s non riuscita.", tag.name, getattr(canale, "id", None))

    async def _applica_ruolo(self, tag, membro: discord.Member, lingua: str = "it") -> str | None:
        if tag.role_id is None or tag.role_action == "nessuna":
            return None
        motivo = motivo_ruolo_automatico_non_assegnabile(membro.guild, tag.role_id, lingua)
        if motivo is not None:
            logger.warning("Tag %s: ruolo %s non assegnabile: %s", tag.name, tag.role_id, motivo)
            return t("customcomman_ruolo_non_assegnabile", lingua)
        ruolo = membro.guild.get_role(tag.role_id)
        mossa = azione_ruolo(tag.role_action, ruolo in membro.roles)
        try:
            if mossa == "dai":
                await add_roles_se_libero(membro, ruolo, reason=await motivo_registro(membro, "reg_custom_commands_comando_personalizzato", name=tag.name))
            elif mossa == "togli":
                await membro.remove_roles(ruolo, reason=await motivo_registro(membro, "reg_custom_commands_comando_personalizzato", name=tag.name))
        except discord.HTTPException:
            return t("customcomman_ruolo_non_cambiato", lingua)
        return None

    async def _azioni_extra(self, tag, guild: discord.Guild, membro: discord.Member, messaggio, lingua: str = "it") -> list[str]:
        """UTL-024: le azioni sicure del tag (fino a 3), fatte per chi lo usa e con i suoi permessi. Una che non va
        non ferma le altre; restituisce i motivi dei rifiuti. Mai solleva."""
        note: list[str] = []
        try:
            for dati in await custom_command_repo.azioni_di(guild.id, tag.name):
                try:
                    azione = azioni_sicure.da_dict(dati, ammessi=azioni_sicure.TIPI_TAG)
                except azioni_sicure.AzioneNonValida as errore:
                    note.append(testo_errore(errore, lingua))
                    continue
                motivo = await azioni_sicure.esegui(guild, azione, esecutore=membro, bersaglio=membro, messaggio=messaggio, autonomo=False, lingua=lingua)
                if motivo:
                    note.append(motivo)
        except Exception:
            logger.warning("Tag %s: azioni non eseguite.", getattr(tag, "name", "?"), exc_info=True)
        return note

    @staticmethod
    def _pausa(tag, guild_id: int, user_id: int, minimo: int = 0, canale_id: int = 0) -> float:
        """Secondi che mancano al prossimo uso. La pausa vale per utente, per canale o per tutto il server (UTL-012):
        la chiave usa l'utente, il canale (in negativo) o zero."""
        soggetto = {"canale": -canale_id, "server": 0}.get(tag.pausa_ambito, user_id)
        chiave = (guild_id, tag.name, soggetto)
        ora = datetime.now(timezone.utc)
        attesa = max(tag.cooldown_seconds, minimo)
        residuo = pausa_residua(_ultimo_uso.get(chiave), ora, attesa)
        if residuo == 0 and attesa > 0:
            _ultimo_uso.set(chiave, ora)
        return residuo

    @commands.Cog.listener()
    async def on_message_edit(self, prima: discord.Message, dopo: discord.Message) -> None:
        """Un messaggio modificato in un comando fa scattare il tag solo se il tag lo ha chiesto (anche_modificati)."""
        if dopo.author.bot or dopo.guild is None or not dopo.content or prima.content == dopo.content:
            return
        if datetime.now(timezone.utc) - dopo.created_at > timedelta(minutes=10):
            return
        if not e_nuovo_innesco(prima.content, dopo.content, await self._prefissi(dopo.guild.id)):
            return
        await self.on_message(dopo, dalla_modifica=True)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message, dalla_modifica: bool = False) -> None:
        if message.author.bot or message.guild is None or not message.content:
            return
        if not await db.is_module_active_for_guild(message.guild.id, MODULE_CUSTOM_COMMANDS):
            return
        trovato = nome_da_messaggio(message.content, await self._prefissi(message.guild.id))
        if trovato is None:
            return
        nome, argomenti = trovato
        tag = await custom_command_repo.get_tag_o_alias(message.guild.id, nome)
        if tag is None or (dalla_modifica and not tag.anche_modificati):
            return
        if self._rifiuto(tag, message.author, message.channel, message.mentions[0] if message.mentions else None) is not None \
                or await self._rifiuto_gruppo(tag, message.author, message.channel) is not None:
            return  # col prefisso si tace: niente messaggi di servizio nel canale
        if self._pausa(tag, message.guild.id, message.author.id, canale_id=message.channel.id) > 0:
            return
        bersaglio = message.mentions[0] if message.mentions else None
        testo, nota = await self._prepara(tag, message.author, message.channel, argomenti[:MAX_ARGOMENTI], bersaglio)
        dest, fuori = self._destinazione(tag, message.author, message.channel)
        if tag.cancella_messaggi:
            await self._pulisci_canale(tag, message.channel, message.id)
        try:
            await self._manda(dest.send, tag, testo, message.author, self._menzioni(tag, message.guild, message.author, bersaglio))
        except discord.HTTPException:
            logger.warning("Tag %s: invio fallito nel canale %s", nome, message.channel.id)
            return
        await self._azioni_extra(tag, message.guild, message.author, message, await lingua_server(message.guild.id))  # UTL-024
        if tag.cancella_innesco:
            try:
                await message.delete()
            except discord.HTTPException:
                pass  # al bot può mancare «Gestire i messaggi»: il tag ha risposto lo stesso
        await custom_command_repo.add_use(message.guild.id, nome)

    @staticmethod
    async def _bloccato(guild_id: int, user_id: int) -> bool:
        """Utente o server in blacklist (come i componenti di core/ui_base, ma senza interazione a cui rispondere)."""
        try:
            return await blacklist_repo.is_user_blacklisted(user_id) or await blacklist_repo.is_guild_blacklisted(guild_id)
        except Exception:
            logger.warning("Blacklist non letta per l'innesco (utente %s).", user_id, exc_info=True)
            return False

    async def controlla_innesco(self, tag, guild: discord.Guild, canale, membro: discord.Member | None) -> str | None:
        """
        I cancelli di un tag che parte da un innesco o da un bottone (un punto solo): solo NSFW, blacklist, permesso del tag,
        vietati, ruolo del gruppo, pausa. La chiave del motivo del rifiuto, o None se può partire.
        """
        if tag.solo_nsfw and not (hasattr(canale, "is_nsfw") and canale.is_nsfw()):
            return "tag_solo_nsfw"
        if membro is None:
            return None
        if await self._bloccato(guild.id, membro.id):
            return "inn_bloccato"
        rifiuto = self._rifiuto(tag, membro, canale, None) or await self._rifiuto_gruppo(tag, membro, canale)
        if rifiuto is not None:
            return rifiuto
        if self._pausa(tag, guild.id, membro.id, minimo=PAUSA_MINIMA_INNESCO, canale_id=getattr(canale, "id", 0)) > 0:
            return "inn_pausa"
        return None

    async def esegui_innesco(self, guild: discord.Guild, nome: str, canale, *, membro: discord.Member | None = None,
                             argomenti: str = "") -> str | None:
        """Fa partire il tag `nome` per un innesco (B27). `membro` è chi l'ha fatto scattare (reazione, ruolo, bottone); a tempo
        è None e parla il bot, senza toccare ruoli. Ritorna la chiave del motivo se il tag non può partire, altrimenti None."""
        tag = await custom_command_repo.get_tag(guild.id, nome)
        if tag is None:
            return "inn_tag_manca"
        if (rifiuto := await self.controlla_innesco(tag, guild, canale, membro)) is not None:
            return rifiuto
        if not canale.permissions_for(guild.me).send_messages:
            return "inn_canale_senza_permesso"
        testo, _ = await self._prepara(tag, membro or guild.me, canale, argomenti, None, ruolo=membro is not None)
        dest = self._destinazione(tag, membro, canale)[0] if membro is not None else canale
        try:
            await self._manda(dest.send, tag, testo, membro, self._menzioni(tag, guild, membro))
        except discord.HTTPException:
            logger.warning("Innesco del tag %s: invio fallito nel canale %s", nome, getattr(canale, "id", None))
            return "tag_invio_fallito"
        await custom_command_repo.add_use(guild.id, nome)
        return None

    async def _nomi_per_completamento(self, interaction: discord.Interaction, current: str):
        if interaction.guild is None:
            return []
        nomi = await custom_command_repo.search_names(interaction.guild.id, current.lower(), 25)
        return [app_commands.Choice(name=n, value=n) for n in nomi]

    async def _completa_uso(self, interaction: discord.Interaction, current: str):
        return await self._nomi_per_completamento(interaction, current)

    @autocomplete_protetto(Livello.ADMIN)
    async def _completa_admin(self, interaction: discord.Interaction, current: str):
        return await self._nomi_per_completamento(interaction, current)

    @comando_di_gruppo(
        "utility-server",
        nome="usa",
        descrizione="Usa un comando personalizzato di questo server.", sottogruppo=SOTTOGRUPPI["utility-server tag"],
    )
    @app_commands.describe(nome="Il comando da usare", argomenti="Testo da passare al comando (facoltativo)",
                           bersaglio="Il membro a cui è rivolto, se il tag lo chiede")
    @app_commands.autocomplete(nome=_completa_uso)
    async def tag(
        self,
        interaction: discord.Interaction,
        nome: app_commands.Range[str, 1, MAX_NOME],
        argomenti: app_commands.Range[str, 0, MAX_ARGOMENTI] = "",
        bersaglio: discord.Member | None = None,
    ) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return
        if not await db.is_module_active_for_guild(guild.id, MODULE_CUSTOM_COMMANDS):
            await interaction.response.send_message(
                await testo_per(interaction, "module_not_active"), ephemeral=True
            )
            return
        normalizzato = normalizza_nome(nome)
        tag = await custom_command_repo.get_tag_o_alias(guild.id, normalizzato) if normalizzato else None
        if tag is None:
            await interaction.response.send_message(
                await testo_per(interaction, "customcomman_questo_server_non_ha_un"), ephemeral=True
            )
            return
        residuo = self._pausa(tag, guild.id, interaction.user.id, canale_id=getattr(interaction.channel, "id", 0))
        if residuo > 0:
            await interaction.response.send_message(
                await testo_per(interaction, "customcomman_aspetta_ancora_secondi_prima_di", v1=int(residuo) + 1), ephemeral=True
            )
            return
        rifiuto = self._rifiuto(tag, interaction.user, interaction.channel, bersaglio) \
            or await self._rifiuto_gruppo(tag, interaction.user, interaction.channel)
        if rifiuto is not None:
            await interaction.response.send_message(await testo_per(interaction, rifiuto), ephemeral=True)
            return
        # Dare o togliere il ruolo sono chiamate a Discord che possono superare i 3 secondi
        # concessi per rispondere: si prenota la risposta prima.
        dest, fuori = self._destinazione(tag, interaction.user, interaction.channel)
        await interaction.response.defer(ephemeral=fuori)
        if tag.cancella_messaggi:
            await self._pulisci_canale(tag, interaction.channel, interaction.id)
        testo, nota = await self._prepara(tag, interaction.user, interaction.channel, argomenti, bersaglio)
        try:
            await self._manda(dest.send if fuori else interaction.followup.send, tag, testo, interaction.user,
                               self._menzioni(tag, interaction.guild, interaction.user, bersaglio))
        except discord.HTTPException:
            await interaction.followup.send(await testo_per(interaction, "tag_invio_fallito"), ephemeral=True)
            return
        if fuori:
            await interaction.followup.send(await testo_per(interaction, "tag_inviato_privato" if tag.invio == "privato" or dest is interaction.user else "tag_inviato_altro"), ephemeral=True)
        if nota:
            await interaction.followup.send(nota, ephemeral=True)
        note_azioni = await self._azioni_extra(tag, guild, interaction.user, None, await lingua_interazione(interaction))  # UTL-024
        if note_azioni:
            await interaction.followup.send(
                await testo_per(interaction, "tag_azioni_rifiutate", motivi="; ".join(note_azioni)[:500]), ephemeral=True)
        await custom_command_repo.add_use(guild.id, tag.name)

    # ================================================================
    # Gestione (admin)
    # ================================================================
    async def _pronto(self, interaction: discord.Interaction) -> bool:
        if interaction.guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return False
        if not await db.is_module_active_for_guild(interaction.guild.id, MODULE_CUSTOM_COMMANDS):
            await interaction.response.send_message(
                await testo_per(interaction, "ping_questo_modulo_non_attivo_su"),
                ephemeral=True,
            )
            return False
        return True

    @staticmethod
    async def _controlla_ruolo(interaction, ruolo, azione) -> bool:
        if (ruolo is None) != (azione == "nessuna"):
            await interaction.response.send_message(
                await testo_per(interaction, "customcomman_ruolo_azione_vanno_insieme_scegli"),
                ephemeral=True,
            )
            return False
        if ruolo is not None:
            motivo = check_role_assignable(interaction.guild, ruolo, interaction.user, self_service=True)
            if motivo is not None:
                await interaction.response.send_message(motivo, ephemeral=True)
                return False
        return True

    @comando_di_gruppo("admin-messaggi-tag", nome="crea", descrizione="Crea un comando personalizzato.")
    @app_commands.describe(
        nome=f"Il nome (lettere minuscole, cifre, - e _; massimo {MAX_NOME})",
        testo="La risposta. Segnaposto: {user} {username} {server} {channel} {args}",
        come_embed="Mandare la risposta come embed?",
        ruolo="Ruolo da dare o togliere a chi lo usa",
        azione="Cosa fare col ruolo",
        pausa_secondi="Pausa tra un uso e l'altro, per ogni utente",
    )
    @app_commands.choices(azione=_SCELTE_AZIONE)
    async def crea(
        self,
        interaction: discord.Interaction,
        nome: app_commands.Range[str, 1, MAX_NOME],
        testo: app_commands.Range[str, 1, MAX_TESTO],
        come_embed: bool = False,
        ruolo: discord.Role | None = None,
        azione: str = "nessuna",
        pausa_secondi: app_commands.Range[int, 0, MAX_PAUSA] = 0,
    ) -> None:
        if not await self._pronto(interaction):
            return
        normalizzato = normalizza_nome(nome)
        if normalizzato is None:
            await interaction.response.send_message(
                await testo_per(interaction, "forms_il_nome_puo_avere_solo"), ephemeral=True
            )
            return
        if not await self._controlla_ruolo(interaction, ruolo, azione):
            return
        esito = await custom_command_repo.create_tag(
            interaction.guild.id,
            normalizzato,
            response=testo,
            use_embed=come_embed,
            role_id=ruolo.id if ruolo else None,
            role_action=azione,
            cooldown_seconds=pausa_secondi,
            ping_ruoli=utente_puo_pingare_ruoli(interaction.user),
            created_by=interaction.user.id,
        )
        messaggi = {
            "ok": await testo_per(interaction, "customcomman_creato", nome=normalizzato),
            "esiste": await testo_per(interaction, "customcomman_esiste", nome=normalizzato),
            "pieno": await testo_per(interaction, "customcomman_pieno", massimo=MAX_TAG),
        }
        await interaction.response.send_message(messaggi[esito], ephemeral=True)

    @comando_di_gruppo("admin-messaggi-tag", nome="modifica", descrizione="Cambia un comando personalizzato.")
    @app_commands.describe(
        nome="Il comando da cambiare",
        testo="Nuova risposta",
        come_embed="Mandare la risposta come embed?",
        ruolo="Nuovo ruolo (serve anche l'azione)",
        azione="Cosa fare col ruolo (\"nessuna\" toglie il ruolo dal comando)",
        pausa_secondi="Nuova pausa tra un uso e l'altro",
        in_coda="Testo da aggiungere in fondo alla risposta, senza riscriverla",
    )
    @app_commands.choices(azione=_SCELTE_AZIONE)
    @app_commands.autocomplete(nome=_completa_admin)
    async def modifica(
        self,
        interaction: discord.Interaction,
        nome: app_commands.Range[str, 1, MAX_NOME],
        testo: app_commands.Range[str, 1, MAX_TESTO] | None = None,
        come_embed: bool | None = None,
        ruolo: discord.Role | None = None,
        azione: str | None = None,
        pausa_secondi: app_commands.Range[int, 0, MAX_PAUSA] | None = None,
        in_coda: app_commands.Range[str, 1, MAX_TESTO] | None = None,
    ) -> None:
        if not await self._pronto(interaction):
            return
        normalizzato = normalizza_nome(nome)
        if in_coda is not None and testo is not None:
            await interaction.response.send_message(await testo_per(interaction, "tag_coda_o_testo"), ephemeral=True)
            return
        campi: dict = {}
        if testo is not None:
            campi["response"] = testo
            campi["ping_ruoli"] = utente_puo_pingare_ruoli(interaction.user)
        if come_embed is not None:
            campi["use_embed"] = come_embed
        if pausa_secondi is not None:
            campi["cooldown_seconds"] = pausa_secondi
        if azione is not None:
            if not await self._controlla_ruolo(interaction, ruolo, azione):
                return
            campi["role_id"] = ruolo.id if ruolo else None
            campi["role_action"] = azione
        elif ruolo is not None:
            await interaction.response.send_message(await testo_per(interaction, "customcomman_se_scegli_un_ruolo_scegli"), ephemeral=True)
            return
        if (not campi and in_coda is None) or normalizzato is None:
            await interaction.response.send_message(await testo_per(interaction, "customcomman_non_hai_indicato_nulla_da"), ephemeral=True)
            return
        fatto = await custom_command_repo.update_tag(interaction.guild.id, normalizzato, **campi) if campi else True
        if fatto and in_coda is not None:  # UTL-003: in fondo, in un colpo solo e dentro il tetto
            fatto = await custom_command_repo.aggiungi_in_coda(
                interaction.guild.id, normalizzato, in_coda, utente_puo_pingare_ruoli(interaction.user))
            if not fatto:
                await interaction.response.send_message(await testo_per(interaction, "tag_coda_non_riuscita", massimo=MAX_TESTO), ephemeral=True)
                return
        await interaction.response.send_message(
            await testo_per(interaction, "customcomman_comando_aggiornato") if fatto else await testo_per(interaction, "customcomman_non_esiste_un_comando_con"), ephemeral=True
        )

    @comando_di_gruppo("admin-messaggi-tag", nome="elimina", descrizione="Elimina un comando personalizzato.")
    @app_commands.describe(nome="Il comando da eliminare")
    @app_commands.autocomplete(nome=_completa_admin)
    async def elimina(self, interaction: discord.Interaction, nome: app_commands.Range[str, 1, MAX_NOME]) -> None:
        if not await self._pronto(interaction):
            return
        normalizzato = normalizza_nome(nome)
        fatto = normalizzato is not None and await custom_command_repo.delete_tag(interaction.guild.id, normalizzato)
        if fatto:
            await pulisci_tag_eliminato(self.bot, interaction.guild.id, normalizzato)
        await interaction.response.send_message(
            await testo_per(interaction, "customcomman_comando_eliminato") if fatto else await testo_per(interaction, "customcomman_non_esiste_un_comando_con"), ephemeral=True
        )

    @comando_di_gruppo("admin-messaggi-tag", nome="elenco", descrizione="Mostra i comandi personalizzati del server.")
    async def elenco(self, interaction: discord.Interaction) -> None:
        if not await self._pronto(interaction):
            return
        tag = await custom_command_repo.list_tags(interaction.guild.id)
        prefissi = ", ".join(f"`{p}`" for p in await alias_servizio.prefissi_server(interaction.guild.id))
        lingua = await lingua_interazione(interaction)
        righe = [t("customcomman_riga_uso", lingua, nome=c.name, usi=c.uses) for c in tag] or [t("customcomman_nessuno", lingua)]
        testo, _ = righe_entro_limite(righe, 3800)
        piede = t("customcomman_prefisso", lingua, prefisso=prefissi)
        embed = discord.Embed(title=await testo_per(interaction, "customcomman_comandi_personalizzati", v1=len(tag), v2=MAX_TAG), description=testo + piede)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @comando_di_gruppo("admin-messaggi-tag", nome="prefisso", descrizione="Aggiunge un prefisso a «!» per usare i comandi scrivendo nel canale.")
    @app_commands.describe(simbolo="Il prefisso in più, 1-5 simboli (es. //) — vuoto = toglilo (resta «!»)")
    async def prefisso(self, interaction: discord.Interaction, simbolo: app_commands.Range[str, 0, MAX_LUNGHEZZA_PREFISSO] = "") -> None:
        if not await self._pronto(interaction):
            return
        try:
            nuovo = await alias_servizio.imposta_prefisso(interaction.guild.id, simbolo)  # vuoto = nessun extra
        except ErroreAlias as errore:
            await interaction.response.send_message(await testo_per(interaction, errore.chiave, **errore.valori), ephemeral=True)
            return
        if nuovo is None:
            await interaction.response.send_message(await testo_per(interaction, "customcomman_prefisso_extra_tolto"), ephemeral=True)
            return
        await interaction.response.send_message(
            await testo_per(interaction, "customcomman_prefisso_attivo_scrivendo_nome_parte", simbolo=nuovo), ephemeral=True
        )


async def setup(bot: commands.Bot) -> None:
    registry.register(
        PremiumModule(
            name=MODULE_CUSTOM_COMMANDS,
            display_name="Comandi personalizzati",
            category="utility",
            description="Comandi creati dal server: testo o embed, ruolo, pausa; uso con `/utility-server tag usa` o col prefisso.",
            premium_capable=False,
        )
    )
    cog = CustomCommandsCog(bot)
    await bot.add_cog(cog)
    scheduler.register_handler(AZIONE_CANCELLA_RISPOSTA, cog.handle_cancella_risposta)
