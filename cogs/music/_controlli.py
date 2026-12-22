"""
cogs/music/_controlli.py
========================
I comandi sul brano in corso: salta, pausa, volume, ripeti, precedente, cronologia, nonstop, e l'annuncio vocale (D203).
Funzioni coperte: SPEC §9, #126, #142
"""

from __future__ import annotations

import asyncio

import discord
import wavelink
from discord import app_commands

from cogs.music._comune import (
    MODULE_MUSIC, SG_LOOP, SG_VOLUME, CANALE_VUOTO_BRANI_DEFAULT, SG_NONSTOP, MSG_ALTRO_CANALE, chiave_del_bot,
)
from core.command_groups import comando_di_gruppo, SOTTOGRUPPI
from core.config import config
from core.database import db
from core.i18n import lingua_interazione, testo_per
from core.music_announce_logic import copertina_sicura
from core.music_annuncio import prepara_annuncio, server_puo_saltare
from core.music_dj_logic import VotiSalto
from core.music_fleet import MusicFleet
from core.music_indovina_logic import in_gioco
from core.music_logic import EMBED_DESCRIPTION_LIMIT, build_progress_bar, format_duration, truncate_title
from core.music_nodes import MusicNodeManager
from core.music_queue_logic import (
    MAX_HISTORY_SHOWN, corrente_reale, e_annuncio, previous_track_position, requester_of, testo_annuncio,
)
from core.music_settings_logic import channel_not_allowed, clamp_volume, load_music_settings
from core.premium import guild_has_premium_access


class ComandiControllo:
    async def annuncio_non_saltabile(self, interaction: discord.Interaction, player) -> bool:
        """D203: vero (e risposta già data) se in onda c'è un annuncio e il server non ha un piano a pagamento."""
        if not e_annuncio(getattr(player, "current", None)) or await server_puo_saltare(interaction.guild.id):
            return False
        await interaction.response.send_message(await testo_per(interaction, "music_annuncio_non_saltabile"), ephemeral=True)
        return True

    def _cartelle_annunci(self) -> tuple[str, str]:
        """Cartella locale dei clip e come la vede il nodo (stesse della radio)."""
        return config.MAIN_RADIO_LOCAL_FOLDER, config.LAVALINK_LOCAL_ROOT or config.MAIN_RADIO_LOCAL_FOLDER

    async def prepara_annuncio_prossimo(self, player) -> bool:
        """D203: mette in attesa l'annuncio del prossimo brano (nessun errore: un annuncio in meno)."""
        cartella, radice = self._cartelle_annunci()
        if not cartella or not radice:
            return False
        return await prepara_annuncio(player, cartella, radice)

    def _annuncio_in_background(self, player) -> None:
        task = asyncio.create_task(self.prepara_annuncio_prossimo(player))
        self.task_in_background.add(task)
        task.add_done_callback(self.task_in_background.discard)

    async def voto_per_saltare(self, interaction: discord.Interaction, player) -> bool:
        """MUS-052: vero se si può saltare subito; se serve il voto lo registra, risponde e dà False.
        Condiviso da `/music skip` e dal bottone «Salta» del canale richieste (D102)."""
        if await self.annuncio_non_saltabile(interaction, player):  # D203: vale anche per DJ e staff
            return False
        # MUS-052: chi ha messo il brano, i DJ e lo staff saltano subito; gli altri votano
        impostazioni = await load_music_settings(db, interaction.guild.id)
        corrente = getattr(player, "current", None)
        if requester_of(corrente) != interaction.user.id and not await self.privilegi(interaction, impostazioni):
            canale = getattr(player, "channel", None) or getattr(interaction.user.voice, "channel", None)
            chiave_voti = (interaction.guild.id, getattr(canale, "id", 0))
            voti = self.voti_salto.setdefault(chiave_voti, VotiSalto())
            esito = voti.vota(
                id(corrente), interaction.user.id, self.ascoltatori_umani(canale), impostazioni.skip_vote_percent
            )
            if not esito.raggiunto:
                chiave = "music_voto_gia_dato" if esito.gia_votato else "music_voto_registrato"
                await interaction.response.send_message(
                    await testo_per(interaction, chiave, pubblica=True, voti=esito.voti, necessari=esito.necessari),
                    allowed_mentions=discord.AllowedMentions.none(),
                )
                return False
            voti.azzera()
        return True

    @comando_di_gruppo("music", nome="skip", descrizione="Salta la traccia in riproduzione.")
    async def skip(self, interaction: discord.Interaction) -> None:
        if not await self.controlli_base(interaction):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None or not player.playing:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_nessuna_traccia_in_riproduzione"), ephemeral=True
            )
            return

        if not await self.voto_per_saltare(interaction, player):
            return

        await interaction.response.defer()  # M 8.16: Lavalink puo' metterci piu' di 3 secondi
        await player.skip()
        await interaction.followup.send(await testo_per(interaction, "player_traccia_saltata", pubblica=True))

    @comando_di_gruppo("music", nome="stop", descrizione="Ferma la riproduzione e svuota la coda.")
    async def stop(self, interaction: discord.Interaction) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return

        await interaction.response.defer()  # M 8.16
        player.queue.clear()
        player.mescola_fisso = False  # MUS-038: una sessione nuova riparte con l'ordine normale
        await player.stop()
        await interaction.followup.send(await testo_per(interaction, "player_riproduzione_fermata_coda_svuotata", pubblica=True))

    @comando_di_gruppo("music", nome="pause", descrizione="Mette in pausa la riproduzione.")
    async def pause(self, interaction: discord.Interaction) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None or not player.playing:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_nessuna_traccia_in_riproduzione"), ephemeral=True
            )
            return

        await interaction.response.defer()  # M 8.16
        await player.pause(True)
        await interaction.followup.send(await testo_per(interaction, "player_messo_in_pausa", pubblica=True))

    @comando_di_gruppo("music", nome="resume", descrizione="Riprende la riproduzione in pausa.")
    async def resume(self, interaction: discord.Interaction) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None or not player.paused:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_nessuna_riproduzione_in_pausa"), ephemeral=True
            )
            return

        await interaction.response.defer()  # M 8.16
        await player.pause(False)
        await interaction.followup.send(await testo_per(interaction, "player_ripreso", pubblica=True))

    @comando_di_gruppo(
        "music",
        nome="track",
        descrizione="Attiva/disattiva la ripetizione della traccia corrente.",
        sottogruppo=SG_LOOP,
    )
    async def loop_track(self, interaction: discord.Interaction) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return

        # Stesso campo (player.queue.mode) usato anche da /music loop queue
        # e da /music nonstop on: attivare questo disattiva sempre l'altro, non
        # si sommano — sono due modalità mutuamente esclusive della
        # stessa coda, non due loop indipendenti.
        if player.queue.mode == wavelink.QueueMode.loop:
            player.queue.mode = wavelink.QueueMode.normal
            await interaction.response.send_message(await testo_per(interaction, "player_loop_traccia_disattivato", pubblica=True))
        else:
            player.queue.mode = wavelink.QueueMode.loop
            await interaction.response.send_message(await testo_per(interaction, "player_loop_traccia_attivato_la_traccia", pubblica=True))

    @comando_di_gruppo(
        "music",
        nome="queue",
        descrizione="Attiva/disattiva la ripetizione dell'intera coda.",
        sottogruppo=SG_LOOP,
    )
    async def loop_queue(self, interaction: discord.Interaction) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return

        if player.queue.mode == wavelink.QueueMode.loop_all:
            player.queue.mode = wavelink.QueueMode.normal
            await interaction.response.send_message(await testo_per(interaction, "player_loop_coda_disattivato", pubblica=True))
        else:
            player.queue.mode = wavelink.QueueMode.loop_all
            await interaction.response.send_message(await testo_per(interaction, "player_loop_coda_attivato_intera_coda", pubblica=True))

    @comando_di_gruppo("music", nome="nowplaying", descrizione="Mostra la traccia in riproduzione con una barra di avanzamento.")
    async def nowplaying(self, interaction: discord.Interaction) -> None:
        if not await self.controlli_base(interaction):
            return
        if in_gioco(interaction.guild.id):  # MUS-019: niente titoli durante «indovina la canzone»
            await interaction.response.send_message(await testo_per(interaction, "indovina_in_corso_no_titoli"), ephemeral=True)
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None or player.current is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_nessuna_traccia_in_riproduzione"), ephemeral=True
            )
            return

        traccia = player.current
        if e_annuncio(traccia):  # D203: l'annuncio ha il suo testo, non il nome del file
            await interaction.response.send_message(
                await testo_per(interaction, "music_coda_annuncio_in_onda", pubblica=True, testo=testo_annuncio(traccia))
            )
            return
        barra = build_progress_bar(player.position, traccia.length)
        righe = [
            f"{barra}",
            f"{format_duration(player.position)} / {format_duration(traccia.length)}",
        ]
        if player.queue.mode == wavelink.QueueMode.loop:
            righe.append(await testo_per(interaction, "music_np_loop_traccia", pubblica=True))
        elif player.queue.mode == wavelink.QueueMode.loop_all:
            righe.append(await testo_per(interaction, "music_np_loop_coda", pubblica=True))

        tracce_in_coda = len(player.queue)
        if tracce_in_coda > 0:
            righe.append(await testo_per(interaction, "music_np_altre_in_coda", pubblica=True, n=tracce_in_coda))

        embed = discord.Embed(
            title=truncate_title(f"🎵 {traccia.title}"),
            description="\n".join(righe),
            color=discord.Color.blurple(),
        )
        copertina = copertina_sicura(getattr(traccia, "artwork", None))  # MUS-060
        if copertina:
            embed.set_thumbnail(url=copertina)
        await interaction.response.send_message(embed=embed)

    @comando_di_gruppo(
        "music",
        nome="set",
        descrizione="Imposta il volume a un valore specifico (0-200).",
        sottogruppo=SG_VOLUME,
    )
    @app_commands.describe(level="Livello del volume, da 0 a 200")
    async def volume_set(
        self, interaction: discord.Interaction, level: app_commands.Range[int, 0, 200]
    ) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return

        await interaction.response.defer()  # M 8.16
        impostazioni = await load_music_settings(db, interaction.guild.id)
        livello = clamp_volume(level, impostazioni)  # MUS-047
        await player.set_volume(livello)
        await interaction.followup.send(
            await testo_per(
                interaction, "music_player_volume_limitato" if livello < level else "music_player_volume_impostato_a",
                pubblica=True, livello=livello,
            )
        )

    @comando_di_gruppo(
        "music",
        nome="up",
        descrizione="Aumenta il volume.",
        sottogruppo=SG_VOLUME,
    )
    @app_commands.describe(amount="Quanto aumentare (default 10)")
    async def volume_up(
        self, interaction: discord.Interaction, amount: app_commands.Range[int, 1, 200] = 10
    ) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return

        await interaction.response.defer()  # M 8.16
        impostazioni = await load_music_settings(db, interaction.guild.id)
        # MUS-047: mai oltre il massimo, ma "alza" non abbassa mai (volume gia' sopra il massimo)
        nuovo_volume = max(player.volume, clamp_volume(player.volume + amount, impostazioni))
        await player.set_volume(nuovo_volume)
        await interaction.followup.send(await testo_per(interaction, "player_volume_aumentato", pubblica=True, nuovo_volume=nuovo_volume))

    @comando_di_gruppo(
        "music",
        nome="down",
        descrizione="Diminuisce il volume.",
        sottogruppo=SG_VOLUME,
    )
    @app_commands.describe(amount="Quanto diminuire (default 10)")
    async def volume_down(
        self, interaction: discord.Interaction, amount: app_commands.Range[int, 1, 200] = 10
    ) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return

        await interaction.response.defer()  # M 8.16
        nuovo_volume = max(0, player.volume - amount)
        await player.set_volume(nuovo_volume)
        await interaction.followup.send(await testo_per(interaction, "player_volume_diminuito", pubblica=True, nuovo_volume=nuovo_volume))

    @comando_di_gruppo("music", nome="disconnect", descrizione="Disconnette il music bot dal canale vocale.")
    async def disconnect(self, interaction: discord.Interaction) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return

        await interaction.response.defer()  # M 8.16
        canale_id = player.channel.id if player.channel is not None else 0
        await player.disconnect()
        fleet: MusicFleet = self.bot.music_fleet
        await fleet.release_session(
            interaction.guild.id, canale_id or interaction.user.voice.channel.id
        )
        await interaction.followup.send(await testo_per(interaction, "player_disconnesso", pubblica=True))

    # ================================================================
    # Catalogo MUS (issue #126): entrare, saltare, togliere, tornare indietro
    # ================================================================
    async def _giocatore_attivo(self, interaction: discord.Interaction, dj: bool = False):
        """Controlli comuni dei comandi sulla coda: il player del canale dell'utente, o None
        (e la risposta d'errore è già partita). `dj`: vale la modalità DJ (MUS-051)."""
        if not await self.controlli_base(interaction, dj=dj):
            return None
        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return None
        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return None
        canale_player = getattr(player, "channel", None)
        canale_utente = getattr(getattr(interaction.user, "voice", None), "channel", None)
        if canale_player is not None and canale_utente is not None and canale_player.id != canale_utente.id:
            await interaction.response.send_message(await testo_per(interaction, MSG_ALTRO_CANALE), ephemeral=True)
            return None
        return player

    @comando_di_gruppo(
        "music", nome="join", descrizione="Fa entrare il music bot nel tuo canale, senza suonare."
    )
    async def join(self, interaction: discord.Interaction) -> None:
        # MUS-020
        if not await self.controlli_base(interaction):
            return
        await interaction.response.defer()
        impostazioni = await load_music_settings(db, interaction.guild.id)
        rifiuto = channel_not_allowed(
            getattr(getattr(interaction.user.voice, "channel", None), "id", 0), impostazioni, await lingua_interazione(interaction)
        )  # MUS-059
        if rifiuto:
            await interaction.followup.send(rifiuto)
            return
        worker_bot, worker_guild, errore = await self.trova_worker(
            interaction.guild.id, auto_assign=True, interaction=interaction
        )
        if errore:
            await interaction.followup.send(errore)
            return
        canale_id = interaction.user.voice.channel.id
        # Stesso blocco e stessa sessione di `accoda`: un `/music play` insieme a `/music join` non fa due connect,
        # e lo slot si libera solo se il worker non è in vocale (mai sotto un player che suona).
        async with self.bot.music_fleet.sessione(interaction.guild.id, canale_id, worker_bot, worker_guild), \
                self.blocco_canale(interaction.guild.id, canale_id):
            if worker_guild.voice_client is not None:
                await interaction.followup.send(await testo_per(interaction, "player_il_music_bot_gia_nel", pubblica=True))
                return
            gestore: MusicNodeManager | None = getattr(self.bot, "music_nodes", None)
            nodo = gestore.node_for(chiave_del_bot(worker_bot)) if gestore else None
            if nodo is None:
                await interaction.followup.send(await testo_per(interaction, "music_nessun_nodo", pubblica=True))
                return
            canale_worker = worker_guild.get_channel(canale_id)
            if canale_worker is None:
                await interaction.followup.send(
                    await testo_per(interaction, "player_non_riesco_raggiungere_il_tuo", pubblica=True)
                )
                return
            player, errore = await self.entra_in_canale(canale_worker, nodo, lingua=await lingua_interazione(interaction, pubblica=True))
            if errore:
                await interaction.followup.send(errore)
                return
            await interaction.followup.send(await testo_per(interaction, "player_sono_entrato_nel_canale_usa", pubblica=True))

    @comando_di_gruppo("music", nome="salta-a", descrizione="Salta direttamente al brano numero N della coda.", sottogruppo=SOTTOGRUPPI["music coda"])
    @app_commands.describe(numero="Posizione nella coda (1 = il prossimo brano)")
    async def skipto(
        self, interaction: discord.Interaction, numero: app_commands.Range[int, 1, 10000]
    ) -> None:
        # MUS-029
        player = await self._giocatore_attivo(interaction, dj=True)
        if player is None or await self.annuncio_non_saltabile(interaction, player):
            return
        if numero > len(player.queue):
            await interaction.response.send_message(
                await testo_per(interaction, "player_la_coda_ha_brani_il", v1=len(player.queue), numero=numero), ephemeral=True
            )
            return
        saltati = [player.queue[i] for i in range(numero - 1)]
        for _ in saltati:
            player.queue.delete(0)
        if saltati and player.queue.mode == wavelink.QueueMode.loop_all:
            player.queue.put(saltati)  # in loop-all i brani saltati vanno in fondo, non persi
        titolo = truncate_title(player.queue[0].title, 150)
        await interaction.response.defer()
        await player.skip()
        await interaction.followup.send(await testo_per(interaction, "player_salto", pubblica=True, titolo=titolo))

    @comando_di_gruppo("music", nome="previous", descrizione="Torna al brano precedente.")
    async def previous(self, interaction: discord.Interaction) -> None:
        # MUS-031
        player = await self._giocatore_attivo(interaction, dj=True)
        if player is None or await self.annuncio_non_saltabile(interaction, player):
            return
        await interaction.response.defer()  # la posizione si legge dopo: nel frattempo la coda può cambiare
        canale_id = getattr(getattr(player, "channel", None), "id", 0)
        async with self.blocco_canale(interaction.guild.id, canale_id):
            storico = player.queue.history
            posizione = (
                previous_track_position(len(storico), corrente_reale(player) is not None)
                if storico is not None
                else None
            )
            if posizione is None:
                await interaction.followup.send(
                    await testo_per(interaction, "player_non_un_brano_precedente"), ephemeral=True
                )
                return
            precedente = storico[posizione]
            if corrente_reale(player) is not None:
                # il brano in corso torna in cima alla coda e lascia lo storico: cosi' il
                # precedente di "precedente" e' ancora il brano prima, senza avanti-indietro
                player.queue.put_at(0, player.current)
                storico.delete(len(storico) - 1)
            # add_history=False: il brano ripreso e' gia' (o torna a essere) l'ultimo dello storico
            await player.play(precedente, add_history=False)
        await interaction.followup.send(await testo_per(interaction, "player_torno", pubblica=True, v1=truncate_title(precedente.title, 150)))

    @comando_di_gruppo("music", nome="history", descrizione="Mostra gli ultimi brani già suonati.")
    async def history(self, interaction: discord.Interaction) -> None:
        # MUS-032
        player = await self._giocatore_attivo(interaction)
        if player is None:
            return
        if in_gioco(interaction.guild.id):  # MUS-019: niente titoli durante «indovina la canzone»
            await interaction.response.send_message(await testo_per(interaction, "indovina_in_corso_no_titoli"), ephemeral=True)
            return
        storico = list(player.queue.history or [])
        if corrente_reale(player) is not None and storico:  # un annuncio non è nello storico
            storico = storico[:-1]  # l'ultimo è il brano in corso
        recenti = list(reversed(storico))[:MAX_HISTORY_SHOWN]
        if not recenti:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_ancora_stato_suonato_nessun"), ephemeral=True
            )
            return
        righe = [f"{i}. {truncate_title(t.title, 150)}" for i, t in enumerate(recenti, start=1)]
        embed = discord.Embed(
            title=await testo_per(interaction, "player_gia_suonati", pubblica=True),
            description="\n".join(righe)[:EMBED_DESCRIPTION_LIMIT],
            color=discord.Color.blurple(),
        )
        await interaction.response.send_message(embed=embed)

    # ================================================================
    # /music nonstop — loop 24/7 sul worker attivo (SPEC.md §9.10, parte)
    # ================================================================
    @comando_di_gruppo(
        "music",
        nome="on",
        descrizione="Attiva il loop continuo sulla coda attuale.",
        sottogruppo=SG_NONSTOP,
    )
    async def nonstop_on(self, interaction: discord.Interaction) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return

        player.queue.mode = wavelink.QueueMode.loop_all
        if not await guild_has_premium_access(interaction.guild.id, MODULE_MUSIC, bot=self.bot):
            # D30: un worker fermo in un canale vuoto è tolto a tutti i server. Senza premium
            # il loop c'è, ma a canale vuoto il bot esce come sempre.
            await interaction.response.send_message(
                await testo_per(interaction, "player_loop_continuo_attivato_sulla_coda", pubblica=True)
            )
            return
        # LIM-44: il 24/7 resta anche se il canale si svuota (come la radio).
        player.is_nonstop = True
        player.inactive_channel_tokens = None
        await interaction.response.send_message(await testo_per(interaction, "player_loop_continuo_attivato_sulla_coda_2", pubblica=True))

    @comando_di_gruppo(
        "music",
        nome="off",
        descrizione="Disattiva il loop continuo.",
        sottogruppo=SG_NONSTOP,
    )
    async def nonstop_off(self, interaction: discord.Interaction) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return

        player.queue.mode = wavelink.QueueMode.normal
        player.is_nonstop = False
        player.inactive_channel_tokens = CANALE_VUOTO_BRANI_DEFAULT
        await interaction.response.send_message(await testo_per(interaction, "player_loop_continuo_disattivato", pubblica=True))
