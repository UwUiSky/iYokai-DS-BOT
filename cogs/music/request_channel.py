"""
cogs/music/request_channel.py
=============================
Canale delle richieste musicali: chi scrive un titolo, un link o allega un
file audio nel canale lo mette in coda; un messaggio "player" sempre
aggiornato ha i bottoni pausa, salta, stop, mescola, ripeti. I bottoni hanno
le stesse regole dei comandi (D102): pausa, stop, mescola e ripeti seguono la
modalità DJ; «salta» passa dal voto di `/music skip`.
Funzioni coperte: SPEC §23 (NF-19), M 8.19, catalogo MUS-009, MUS-089 (canale richieste con messaggio player), MUS-085 (bottone preferito)
Dipende da: cogs/music/player.py (MusicCog.accoda, ricerca del worker),
core/musica/music_request_logic.py, core/repositories/music_request_repo.py.
"""

from __future__ import annotations

import asyncio
import logging

import discord
import wavelink
from discord import app_commands
from discord.ext import commands

from core.command_groups import CogConGruppi, comando_di_gruppo
from core.database import db
from core.music_indovina_logic import in_gioco
from core.i18n import lingua_interazione, lingua_risposta, t, testo_guild, testo_per
from core.music_request_logic import (
    MODO_CODA,
    PAUSA_RICHIESTE,
    MODO_TRACCIA,
    PausaAggiornamenti,
    contenuto_player,
    modo_da_player,
    prossimo_modo_ripeti,
    query_da_messaggio,
    stato_da_player,
)
from core.music_logic import truncate_title
from core.music_playlist_logic import (
    MAX_BRANI_PER_PLAYLIST,
    MAX_PLAYLIST_PER_UTENTE,
    NOME_PREFERITI,
    brano_da_traccia,
    unisci_brani,
)
from core.music_sound_logic import PausaUtente
from core.repositories.music_playlist_repo import LimitePlaylistRaggiunto, music_playlist_repo
from core.repositories.music_request_repo import music_request_repo
from core.ui_base import BaseView

logger = logging.getLogger("iyokai.music.richieste")

SG_MUSICA = ("musica", "Musica: impostazioni del server")
MODULE_MUSIC = "music"
CANCELLA_RISPOSTE_DOPO = 15  # secondi: il canale resta pulito
_MODO_WAVELINK = {
    MODO_TRACCIA: wavelink.QueueMode.loop,
    MODO_CODA: wavelink.QueueMode.loop_all,
}


def embed_player(stato, lingua: str = "it") -> discord.Embed:
    contenuto = contenuto_player(stato, lingua)
    embed = discord.Embed(
        title=contenuto["titolo"],
        description=contenuto["descrizione"],
        color=discord.Color.blurple(),
    )
    for nome, valore in contenuto["campi"]:
        embed.add_field(name=nome, value=valore, inline=nome != t("music_player_in_coda", lingua))
    embed.set_footer(text=t("music_request_channel_scrivi_un_titolo_o_un_link_in", lingua))
    return embed


class PlayerRichiesteView(BaseView):
    """
    View persistente (timeout=None, custom_id fissi, add_view all'avvio):
    i bottoni di un messaggio player vecchio funzionano anche dopo un riavvio.
    """

    def __init__(self, cog: MusicRequestCog | None = None, lingua: str = "it") -> None:
        super().__init__(timeout=None)
        self.cog = cog
        # La view registrata all'avvio riconosce i bottoni dal custom_id: l'etichetta conta solo quando si invia.
        for bottone, chiave in (
            (self.pausa, "pausa"), (self.salta, "salta"), (self.stop_, "stop"), (self.mescola, "mescola"),
            (self.ripeti, "ripeti"), (self.preferito, "preferito"),
        ):
            bottone.label = t(f"music_player_btn_{chiave}", lingua)

    async def _premi(self, interaction: discord.Interaction, azione: str) -> None:
        if self.cog is not None:
            await self.cog.premi(interaction, azione)

    @discord.ui.button(emoji="⏯️", style=discord.ButtonStyle.secondary,
                       custom_id="iyokai_musreq_pausa", row=0)
    async def pausa(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self._premi(interaction, "pausa")

    @discord.ui.button(emoji="⏭️", style=discord.ButtonStyle.secondary,
                       custom_id="iyokai_musreq_salta", row=0)
    async def salta(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self._premi(interaction, "salta")

    @discord.ui.button(emoji="⏹️", style=discord.ButtonStyle.danger,
                       custom_id="iyokai_musreq_stop", row=0)
    async def stop_(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self._premi(interaction, "stop")

    @discord.ui.button(emoji="🔀", style=discord.ButtonStyle.secondary,
                       custom_id="iyokai_musreq_mescola", row=0)
    async def mescola(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self._premi(interaction, "mescola")

    @discord.ui.button(emoji="🔁", style=discord.ButtonStyle.secondary,
                       custom_id="iyokai_musreq_ripeti", row=0)
    async def ripeti(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self._premi(interaction, "ripeti")

    @discord.ui.button(emoji="❤️", style=discord.ButtonStyle.secondary,
                       custom_id="iyokai_musreq_preferito", row=1)
    async def preferito(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self._premi(interaction, "preferito")  # MUS-085


class MusicRequestCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.canali: dict[int, int] = {}  # server -> canale delle richieste
        self.pausa = PausaAggiornamenti()
        self.pausa_utenti = PausaUtente(pausa=PAUSA_RICHIESTE)
        self.pausa_preferiti = PausaUtente(pausa=3.0)  # MUS-085: un cuore ogni 3 secondi per utente
        self._in_attesa: dict[int, asyncio.Task] = {}
        self._task: set[asyncio.Task] = set()
        self._ascoltatori: list[tuple[commands.Bot, object]] = []

    async def cog_load(self) -> None:
        await super().cog_load()
        try:
            self.canali = {c.guild_id: c.channel_id for c in await music_request_repo.list_all()}
        except Exception:
            logger.exception("Lettura dei canali delle richieste non riuscita.")
        # Il brano cambia sul worker (i suoi eventi wavelink arrivano a lui):
        # si ascolta su ogni worker per aggiornare il messaggio player.
        for worker in getattr(getattr(self.bot, "music_fleet", None), "worker_bots", []):
            ascolto = self._su_evento_worker
            worker.add_listener(ascolto, "on_wavelink_track_start")
            worker.add_listener(ascolto, "on_wavelink_track_end")
            self._ascoltatori.append((worker, ascolto))

    async def cog_unload(self) -> None:
        await super().cog_unload()
        for worker, ascolto in self._ascoltatori:
            worker.remove_listener(ascolto, "on_wavelink_track_start")
            worker.remove_listener(ascolto, "on_wavelink_track_end")
        for task in list(self._in_attesa.values()) + list(self._task):
            task.cancel()

    def _in_background(self, coroutine) -> None:
        task = asyncio.create_task(coroutine)
        self._task.add(task)
        task.add_done_callback(self._task.discard)

    def _musica(self):
        return self.bot.get_cog("MusicCog")

    # ------------------------------------------------------------------
    # Comando di configurazione
    # ------------------------------------------------------------------
    @comando_di_gruppo(
        "admin-musica",
        nome="canale-richieste",
        descrizione="Canale dove si scrive un titolo per metterlo in coda, con il player.",
    )
    @app_commands.describe(canale="Canale testuale delle richieste", disattiva="Togli il canale")
    async def canale_richieste(
        self,
        interaction: discord.Interaction,
        canale: discord.TextChannel | None = None,
        disattiva: bool = False,
    ) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return
        if disattiva:
            await interaction.response.defer(ephemeral=True)
            vecchio = await music_request_repo.remove(guild.id)
            self.canali.pop(guild.id, None)
            self.pausa.dimentica(guild.id)
            if vecchio is not None:
                await self._cancella_player(vecchio.channel_id, vecchio.message_id)
            await interaction.followup.send(
                await testo_per(interaction, "requestchann_canale_delle_richieste_tolto") if vecchio else await testo_per(interaction, "requestchann_non_era_nessun_canale_delle"),
                ephemeral=True,
            )
            return
        if canale is None:
            attuale = self.canali.get(guild.id)
            await interaction.response.send_message(
                await testo_per(interaction, "requestchann_canale_delle_richieste", attuale=attuale) if attuale
                else await testo_per(interaction, "requestchann_nessun_canale_delle_richieste_indica"),
                ephemeral=True,
            )
            return

        permessi = canale.permissions_for(guild.me)
        if not (permessi.view_channel and permessi.send_messages and permessi.embed_links):
            await interaction.response.send_message(
                await testo_per(interaction, "requestchann_mi_servono_permessi_vedi_canale", mention=canale.mention),
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True)
        try:
            messaggio = await canale.send(embed=embed_player(None, await lingua_risposta(interaction.guild_id, pubblica=True)), view=PlayerRichiesteView(self))
        except discord.HTTPException:
            await interaction.followup.send(await testo_per(interaction, "requestchann_non_riesco_scrivere_in_quel"), ephemeral=True)
            return
        vecchio = await music_request_repo.get(guild.id)
        await music_request_repo.set_channel(guild.id, canale.id, messaggio.id, interaction.user.id)
        self.canali[guild.id] = canale.id
        if vecchio is not None and vecchio.message_id != messaggio.id:
            await self._cancella_player(vecchio.channel_id, vecchio.message_id)
        avviso = "" if permessi.manage_messages else "\n" + await testo_per(interaction, "music_request_channel_senza_gestisci_messaggi")
        await interaction.followup.send(
            await testo_per(interaction, "music_request_channel_canale_delle_richieste_scrivete_li", mention=canale.mention, avviso=avviso),
            ephemeral=True,
        )

    async def _cancella_player(self, canale_id: int, messaggio_id: int | None) -> None:
        canale = self.bot.get_channel(canale_id)
        if canale is None or not messaggio_id:
            return
        try:
            await canale.get_partial_message(messaggio_id).delete()
        except discord.HTTPException:
            pass

    # ------------------------------------------------------------------
    # Messaggi scritti nel canale
    # ------------------------------------------------------------------
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.guild is None or message.author.bot:
            return
        if self.canali.get(message.guild.id) != message.channel.id:
            return
        await self.gestisci_richiesta(message)

    async def gestisci_richiesta(self, message: discord.Message) -> None:
        query = query_da_messaggio(
            message.content, [(a.url, a.content_type) for a in message.attachments]
        )
        try:
            if query is None:
                return
            # Anti spam: le richieste troppo ravvicinate si cancellano e basta.
            if self.pausa_utenti.resta(message.guild.id, message.author.id) > 0:
                return
            self.pausa_utenti.segna(message.guild.id, message.author.id)
            canale = message.channel

            async def rispondi(testo: str) -> None:
                try:
                    await canale.send(
                        f"{message.author.mention} {testo}",
                        delete_after=CANCELLA_RISPOSTE_DOPO,
                        allowed_mentions=discord.AllowedMentions.none(),
                    )
                except discord.HTTPException:
                    pass

            if not await db.is_module_active_for_guild(message.guild.id, MODULE_MUSIC):
                await rispondi(await testo_guild(message.guild, "music_request_channel_il_modulo_musica_non_e_attivo_su"))
                return
            membro = message.author
            if not isinstance(membro, discord.Member) or membro.voice is None:
                await rispondi(await testo_guild(message.guild, "music_request_channel_entra_in_un_canale_vocale_poi"))
                return
            musica = self._musica()
            if musica is None:
                return
            canale_vocale = await musica.accoda(message.guild, membro, query, rispondi)
            if canale_vocale:
                await music_request_repo.set_voice_channel(message.guild.id, canale_vocale)
                await self.aggiorna(message.guild.id)
        finally:
            try:
                await message.delete()
            except discord.HTTPException:
                pass

    # ------------------------------------------------------------------
    # Bottoni del player
    # ------------------------------------------------------------------
    async def premi(self, interaction: discord.Interaction, azione: str) -> None:
        musica = self._musica()
        if musica is None or interaction.guild is None:
            await interaction.response.send_message(await testo_per(interaction, "soundboard_la_musica_non_disponibile_ora"), ephemeral=True)
            return
        # D102: pausa, stop, mescola e ripeti sono dei DJ come i comandi; «salta» passa dal voto di `/music skip`.
        player = await musica._giocatore_attivo(interaction, dj=azione in AZIONI_DJ)
        if player is None:
            return
        if azione == "salta" and player.playing and not await musica.voto_per_saltare(interaction, player):
            return
        await interaction.response.defer(ephemeral=True)
        if azione == "preferito":  # MUS-085: tocca la playlist di chi preme, non il player
            await interaction.followup.send(await self.salva_preferito(interaction, player), ephemeral=True)
            return
        testo = await esegui_azione(player, azione, await lingua_interazione(interaction))
        await interaction.followup.send(testo, ephemeral=True)
        canale_vocale = getattr(getattr(player, "channel", None), "id", None)
        if canale_vocale:
            await music_request_repo.set_voice_channel(interaction.guild.id, canale_vocale)
        await self.aggiorna(interaction.guild.id)

    # ------------------------------------------------------------------
    # Aggiornamento del messaggio player (al massimo uno ogni 5 secondi)
    # ------------------------------------------------------------------
    async def _su_evento_worker(self, payload) -> None:
        guild = getattr(getattr(payload, "player", None), "guild", None)
        if guild is not None and guild.id in self.canali:
            self._in_background(self.aggiorna(guild.id))

    async def aggiorna(self, guild_id: int) -> None:
        attesa = self.pausa.attesa(guild_id)
        if attesa <= 0:
            # Segnato prima di ogni await: due eventi insieme (inizio e fine brano)
            # non passano entrambi e non mandano due messaggi player nuovi.
            self.pausa.segna(guild_id)
            await self.aggiorna_ora(guild_id)
            return
        if guild_id in self._in_attesa:
            return  # un aggiornamento è già in programma: mostrerà lo stato di quel momento

        async def _dopo() -> None:
            try:
                await asyncio.sleep(attesa)
                await self.aggiorna_ora(guild_id)
            finally:
                self._in_attesa.pop(guild_id, None)

        self._in_attesa[guild_id] = asyncio.create_task(_dopo())

    async def aggiorna_ora(self, guild_id: int) -> None:
        conf = await music_request_repo.get(guild_id)
        if conf is None:
            self.canali.pop(guild_id, None)
            return
        canale = self.bot.get_channel(conf.channel_id)
        if canale is None:
            return
        self.pausa.segna(guild_id)
        embed = embed_player(
            stato_da_player(await self._player(guild_id, conf.voice_channel_id)), await lingua_risposta(guild_id, pubblica=True),
        )
        try:
            if conf.message_id:
                await canale.get_partial_message(conf.message_id).edit(embed=embed)
                return
        except discord.NotFound:
            pass
        except discord.HTTPException:
            logger.warning("Aggiornamento del player nel server %s non riuscito.", guild_id)
            return
        try:  # messaggio cancellato a mano: se ne manda uno nuovo
            nuovo = await canale.send(embed=embed, view=PlayerRichiesteView(self, await lingua_risposta(guild_id, pubblica=True)))
            await music_request_repo.set_message(guild_id, nuovo.id)
        except discord.HTTPException:
            logger.warning("Nuovo messaggio player nel server %s non riuscito.", guild_id)

    async def salva_preferito(self, interaction: discord.Interaction, player) -> str:
        """MUS-085: il brano in ascolto va nella playlist «Preferiti» di chi ha premuto il cuore."""
        if in_gioco(interaction.guild_id or 0):  # MUS-019: niente titoli durante «indovina la canzone»
            return await testo_per(interaction, "indovina_in_corso_no_titoli")
        if self.pausa_preferiti.resta(interaction.guild_id or 0, interaction.user.id) > 0:
            return await testo_per(interaction, "playlist_piano_un_attimo")
        self.pausa_preferiti.segna(interaction.guild_id or 0, interaction.user.id)
        brano = brano_da_traccia(getattr(player, "current", None))
        if brano is None:
            return await testo_per(interaction, "music_preferito_niente_in_ascolto")
        utente = interaction.user.id
        try:
            await music_playlist_repo.crea_vuota(utente, NOME_PREFERITI)
        except LimitePlaylistRaggiunto:
            if NOME_PREFERITI not in await music_playlist_repo.nomi(utente):
                return await testo_per(interaction, "music_preferito_playlist_piene", v1=MAX_PLAYLIST_PER_UTENTE)
        esito = await music_playlist_repo.aggiorna_brani(
            utente, NOME_PREFERITI, lambda esistenti: unisci_brani(esistenti, [brano])
        )
        if esito is None:
            return await testo_per(interaction, "music_preferito_niente_in_ascolto")
        aggiunti, doppioni, fuori = esito
        chiave = "music_preferito_salvato" if aggiunti else (
            "music_preferito_gia" if doppioni else "music_preferito_playlist_piena"
        )
        return await testo_per(interaction, chiave, titolo=truncate_title(brano.titolo, 100), v1=MAX_BRANI_PER_PLAYLIST)

    async def _player(self, guild_id: int, canale_vocale: int | None):
        flotta = getattr(self.bot, "music_fleet", None)
        if flotta is None or not canale_vocale:
            return None
        assegnazione = await flotta.get_worker_for_channel(guild_id, canale_vocale)
        if assegnazione is None:
            return None
        worker_guild = assegnazione[1].get_guild(guild_id)
        return getattr(worker_guild, "voice_client", None)


AZIONI_DJ = frozenset({"pausa", "stop", "mescola", "ripeti"})


async def esegui_azione(player, azione: str, lingua: str = "it") -> str:
    """Un bottone del player sul player wavelink. Restituisce il testo per l'utente."""
    if azione == "pausa":
        nuova = not player.paused
        await player.pause(nuova)
        return t("music_request_channel_in_pausa" if nuova else "music_request_channel_ripreso", lingua)
    if azione == "salta":
        if not player.playing:
            return t("music_request_channel_non_c_e_nessun_brano_in", lingua)
        await player.skip(force=True)
        return t("music_request_channel_brano_saltato", lingua)
    if azione == "stop":
        player.queue.clear()
        await player.stop()
        return t("music_request_channel_fermata", lingua)
    if azione == "mescola":
        if player.queue.is_empty:
            return t("music_request_channel_la_coda_e_vuota", lingua)
        player.queue.shuffle()
        return t("music_request_channel_mescolata", lingua)
    if azione == "ripeti":
        nuovo = prossimo_modo_ripeti(modo_da_player(player.queue.mode))
        player.queue.mode = _MODO_WAVELINK.get(nuovo, wavelink.QueueMode.normal)
        return {
            MODO_TRACCIA: t("music_request_channel_ripeto_brano", lingua),
            MODO_CODA: t("music_request_channel_ripeto_coda", lingua),
        }.get(nuovo) or t("music_request_channel_ripetizione_spenta", lingua)
    return t("music_request_channel_azione_sconosciuta", lingua)


async def setup(bot: commands.Bot) -> None:
    cog = MusicRequestCog(bot)
    await bot.add_cog(cog)
    bot.add_view(PlayerRichiesteView(cog))
