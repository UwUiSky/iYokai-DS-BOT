"""
cogs/music/_radio.py
====================
/owner-radio: la radio 24/7 del bot principale. Tutti i server sentono la stessa cosa nello stesso punto (l'orologio comune è in
core/musica/main_radio_logic.py). Con la voce accesa, prima dei brani passa un clip «Ora in onda» (core/musica/voce_radio.py).
Funzioni coperte: SPEC §9.11, §14.19
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from pathlib import Path

import discord
import wavelink
from discord import app_commands
from discord.ext import commands

from cogs.music._comune import logger, MODULE_MUSIC, MSG_NESSUN_NODO
from core import music_sources as fonti_musicali, owner_totp
from core.command_groups import comando_di_gruppo
from core.config import config
from core.database import db
from core.i18n import lingua_interazione, lingua_risposta, t, t as testo_tradotto, testo_guild, testo_per
from core.main_radio_logic import RadioTrackInfo, compute_current_position, next_track_index
from core.music_logic import (
    EMBED_DESCRIPTION_LIMIT, format_duration, is_safe_local_filename, local_identifier, local_path_for_node,
    local_path_from_identifier, paginate_lines, truncate_title,
)
from core.music_nodes import MAIN_KEY, MusicNodeManager
from core.music_radio_view import RadioListView, pagina_embed
from core.owner_totp import CodiceTotp
from core.repositories.main_radio_repo import main_radio_repo
from core.voce_radio import RadioVoce, voce_della_radio


def crea_cartella_locale() -> None:
    """M 8.4 / #45: la cartella degli inediti viene creata se manca."""
    if not config.MAIN_RADIO_LOCAL_FOLDER:
        return
    try:
        Path(config.MAIN_RADIO_LOCAL_FOLDER).mkdir(parents=True, exist_ok=True)
    except OSError:
        logger.warning("Impossibile creare la cartella inediti della radio.", exc_info=True)



def _nome_dentro_cartella(cartella: str, nome: str) -> bool:
    """SEC-5 / #45: nome di file semplice e percorso risolto DENTRO la cartella. Legge il disco: si chiama in un thread (#150)."""
    radice = Path(cartella).resolve()
    return is_safe_local_filename(nome) and (radice / nome).resolve().is_relative_to(radice)


class ComandiRadio:
    # ================================================================
    # /owner-radio — radio condivisa SOLO sul bot principale,
    # playlist personale (SPEC.md §9.11). Non instradata: il bot
    # principale entra in vocale lui stesso, comando distinto da
    # tutto il resto. "Condivisa" significa che ogni server dove è
    # attiva sente la STESSA cosa nello STESSO punto — vedi core/
    # main_radio_logic.py per l'idea dell'orologio condiviso che
    # rende possibile questo senza coordinare i player tra loro in
    # tempo reale.
    # ================================================================
    def _nodo_della_radio(self, locale_richiesto: bool, lingua: str = "it") -> tuple[wavelink.Node | None, str | None]:
        """
        Il nodo del bot principale per la radio. I brani locali si
        leggono SOLO dal nodo locale (nessun nodo pubblico vede il
        filesystem di questa macchina): se la playlist ne ha, il player
        nasce lì. (nodo, None) o (None, messaggio).
        """
        gestore: MusicNodeManager | None = getattr(self.bot, "music_nodes", None)
        if gestore is None:
            return None, t(MSG_NESSUN_NODO, lingua)
        if locale_richiesto:
            nodo = gestore.locale_di(MAIN_KEY)
            if nodo is None:
                return None, (
                    t("music_player_la_playlist_ha_brani_locali_ma_il", lingua)
                )
            return nodo, None
        nodo = gestore.node_for(MAIN_KEY)
        return (nodo, None) if nodo is not None else (None, t(MSG_NESSUN_NODO, lingua))

    async def _voce_della_radio(self, guild: discord.Guild, nodo) -> RadioVoce | None:
        """La voce della radio (§14.19), solo sul nodo locale: i clip sono file di questa macchina."""
        gestore: MusicNodeManager | None = getattr(self.bot, "music_nodes", None)
        if gestore is None or nodo is None or nodo is not gestore.locale_di(MAIN_KEY):
            return None
        try:
            return await voce_della_radio(
                guild.id, config.MAIN_RADIO_LOCAL_FOLDER, config.LAVALINK_LOCAL_ROOT or config.MAIN_RADIO_LOCAL_FOLDER,
                await lingua_risposta(guild.id, pubblica=True),
            )
        except Exception:  # noqa: BLE001 - la voce è un di più: la radio parte lo stesso
            logger.warning("Voce della radio non preparata (%s).", guild.id, exc_info=True)
            return None

    async def _clip_della_radio(self, voce: RadioVoce, nodo, numero: int, titolo: str) -> list[wavelink.Playable]:
        """I clip da mettere prima del brano, già risolti dal nodo locale e segnati come voce; un errore = nessun clip."""
        try:
            clip = []
            for identificatore in await voce.identificatori_prima_di(numero, titolo):
                traccia = await self._resolve_radio_track(identificatore, nodo)
                if traccia is not None:
                    traccia.extras = {"voce_radio": True}
                    clip.append(traccia)
            return clip
        except Exception:  # noqa: BLE001
            logger.warning("Clip della radio non messi in coda.", exc_info=True)
            return []

    async def _resolve_radio_track(
        self, identifier: str, nodo: wavelink.Node | None = None
    ) -> wavelink.Playable | None:
        """
        BUG-10 / LIM-43: un identificatore "local:<percorso>" va al nodo
        locale con il percorso visto dal NODO (`Pool.fetch_tracks`, mai
        `Playable.search`, che lo trasformerebbe in una ricerca su YouTube
        Music). Tutto il resto passa dal nodo scelto per la radio.
        """
        gestore: MusicNodeManager | None = getattr(self.bot, "music_nodes", None)
        percorso = local_path_from_identifier(identifier)
        try:
            if percorso is not None:
                nodo_locale = gestore.locale_di(MAIN_KEY) if gestore else None
                if nodo_locale is None:
                    return None
                risultati = await wavelink.Pool.fetch_tracks(percorso, node=nodo_locale)
            else:
                nodo = nodo or (gestore.node_for(MAIN_KEY) if gestore else None)
                if nodo is None:
                    return None
                risultati = await self._cerca_su(identifier, nodo)
        except wavelink.exceptions.WavelinkException:
            logger.warning("Brano della radio non risolto (%s).", identifier[:80], exc_info=True)
            return None

        if not risultati:
            return None
        if isinstance(risultati, wavelink.Playlist):
            return risultati[0] if len(risultati) > 0 else None
        return risultati[0]

    @comando_di_gruppo(
        "owner-radio",
        nome="add-track",
        descrizione="Aggiunge una traccia alla playlist della radio.",
    )
    @app_commands.describe(
        query="URL o ricerca",
        label="Nome descrittivo (facoltativo)", codice="2FA"
    )
    async def nonstop_main_add_track(
        self, interaction: discord.Interaction, query: app_commands.Range[str, 1, 500],
        label: app_commands.Range[str, 1, 200] | None = None, codice: CodiceTotp | None = None
    ) -> None:
        if not await owner_totp.richiedi(interaction, codice, leggero=True):
            return
        if query.strip().startswith("local:"):
            await interaction.response.send_message(
                await testo_per(interaction, "music_player_per_i_file_della_cartella_inediti"), ephemeral=True
            )
            return

        await interaction.response.defer(ephemeral=True)

        traccia = await self._resolve_radio_track(query)
        if traccia is None:
            await interaction.followup.send(await testo_per(interaction, "player_nessun_risultato_trovato_per_questa", pubblica=True))
            return

        track_id = await main_radio_repo.add_track(
            identifier=query,
            duration_ms=traccia.length,
            label=truncate_title(label or traccia.title, 200),
            added_by=interaction.user.id,
        )
        await interaction.followup.send(
            await testo_per(interaction, "music_player_aggiunta_alla_playlist_della_radio", titolo=truncate_title(label or traccia.title, 200), track_id=track_id)
        )

    @comando_di_gruppo(
        "owner-radio",
        nome="add-local",
        descrizione="Aggiunge un file inedito alla playlist della radio.",
    )
    @app_commands.describe(
        filename="File nella cartella inediti",
        label="Nome descrittivo (facoltativo)", codice="2FA"
    )
    async def nonstop_main_add_local(
        self, interaction: discord.Interaction, filename: app_commands.Range[str, 1, 255],
        label: app_commands.Range[str, 1, 200] | None = None, codice: CodiceTotp | None = None
    ) -> None:
        if not await owner_totp.richiedi(interaction, codice, leggero=True):
            return
        if not config.MAIN_RADIO_LOCAL_FOLDER:
            await interaction.response.send_message(
                await testo_per(interaction, "music_player_main_radio_local_folder_non_e"),
                ephemeral=True,
            )
            return

        # SEC-5 / #45: il nome deve essere un nome di file semplice, e il
        # percorso risolto deve restare DENTRO la cartella inediti.
        if not await asyncio.to_thread(_nome_dentro_cartella, config.MAIN_RADIO_LOCAL_FOLDER, filename):
            await interaction.response.send_message(
                await testo_per(interaction, "music_player_nome_file_non_valido"), ephemeral=True
            )
            return

        await interaction.response.defer(ephemeral=True)

        # M 8.4: il percorso è quello che vede il NODO Lavalink (con Docker
        # è il punto di montaggio), non quello del bot.
        radice_nodo = config.LAVALINK_LOCAL_ROOT or config.MAIN_RADIO_LOCAL_FOLDER
        identificatore = local_identifier(local_path_for_node(radice_nodo, filename))

        traccia = await self._resolve_radio_track(identificatore)
        if traccia is None:
            await interaction.followup.send(
                await testo_per(interaction, "music_player_impossibile_trovare_o_leggere", filename=filename)
            )
            return

        track_id = await main_radio_repo.add_track(
            identifier=identificatore,
            duration_ms=traccia.length,
            label=label or filename,
            added_by=interaction.user.id,
        )
        await interaction.followup.send(
            await testo_per(interaction, "music_player_aggiunto_alla_playlist_della_radio", titolo=label or filename, track_id=track_id)
        )

    @comando_di_gruppo(
        "owner-radio",
        nome="remove-track",
        descrizione="Rimuove una traccia dalla playlist della radio.",
    )
    @app_commands.describe(track_id="ID della traccia", codice="2FA")
    async def nonstop_main_remove_track(
        self, interaction: discord.Interaction, track_id: int, codice: CodiceTotp | None = None
    ) -> None:
        if not await owner_totp.richiedi(interaction, codice, leggero=True):
            return
        rimossa = await main_radio_repo.remove_track(track_id)
        if rimossa:
            await interaction.response.send_message(await testo_per(interaction, "music_player_traccia_rimossa"), ephemeral=True)
        else:
            await interaction.response.send_message(
                await testo_per(interaction, "music_player_nessuna_traccia_trovata_con_questo"), ephemeral=True
            )

    @comando_di_gruppo(
        "owner-radio",
        nome="list-tracks",
        descrizione="Mostra la playlist della radio.",
    )
    async def nonstop_main_list_tracks(self, interaction: discord.Interaction) -> None:
        tracce = await main_radio_repo.list_tracks()
        if not tracce:
            await interaction.response.send_message(
                await testo_per(interaction, "music_player_la_playlist_della_radio_e_vuota"),
                ephemeral=True,
            )
            return

        righe = [
            f"`{t.id}` **{truncate_title(t.label, 150)}** ({format_duration(t.duration_ms)})"
            for t in tracce
        ]
        lingua = await lingua_interazione(interaction)
        pagine = paginate_lines(righe)  # M 8.15: descrizione entro 4096, a pagine
        view = RadioListView(pagine, interaction.user.id, lingua) if len(pagine) > 1 else None
        kwargs = {"view": view} if view is not None else {}
        await interaction.response.send_message(
            embed=pagina_embed(pagine, 0, lingua), ephemeral=True, **kwargs
        )

    @comando_di_gruppo(
        "owner-radio",
        nome="fonti",
        descrizione="Mostra lo stato delle fonti musicali (accesa, chiavi sì/no, pausa).",
    )
    async def nonstop_main_fonti(self, interaction: discord.Interaction) -> None:
        """B1 #126: una riga per fonte. Le chiavi non si mostrano mai: solo sì o no."""
        embed = discord.Embed(
            title=truncate_title(await testo_per(interaction, "music_fonti_titolo")),
            description=truncate_title(
                "\n".join(fonti_musicali.righe_stato(await lingua_interazione(interaction))), EMBED_DESCRIPTION_LIMIT
            ),
        )
        embed.set_footer(text=truncate_title(await testo_per(interaction, "music_fonti_nota"), 2048))
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @comando_di_gruppo(
        "owner-radio",
        nome="start",
        descrizione="Entra nella radio condivisa, nel punto in cui si trova ora.",
    )
    async def nonstop_main_start(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return
        if not isinstance(interaction.user, discord.Member) or interaction.user.voice is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_devi_essere_in_un_canale"), ephemeral=True
            )
            return

        if guild.voice_client is not None:
            await interaction.response.send_message(
                await testo_per(interaction, "music_player_la_radio_e_gia_attiva_su_questo"),
                ephemeral=True,
            )
            return

        if not await main_radio_repo.list_tracks():
            await interaction.response.send_message(
                await testo_per(interaction, "music_player_la_playlist_della_radio_e_vuota_2"),
                ephemeral=True,
            )
            return

        await interaction.response.defer()
        messaggio = await self._avvia_radio(guild, interaction.user.voice.channel)
        await interaction.followup.send(messaggio)

    async def _avvia_radio(self, guild: discord.Guild, canale) -> str:
        """
        Avvia la radio condivisa in `canale` dal punto in cui si trova ora
        e restituisce il messaggio per l'utente. Usata dal comando e
        dall'ingresso del bot principale in vocale (M 8.8, #45).
        """
        if guild.id in self._radio_in_avvio:
            return await testo_guild(guild, "music_player_la_radio_si_sta_gia_avviando_su")
        self._radio_in_avvio.add(guild.id)
        try:
            return await self._avvia_radio_interna(guild, canale)
        finally:
            self._radio_in_avvio.discard(guild.id)

    async def _avvia_radio_interna(self, guild: discord.Guild, canale) -> str:
        lingua = await lingua_risposta(guild.id, pubblica=True)
        tracce_db = await main_radio_repo.list_tracks()
        if not tracce_db:
            return testo_tradotto("music_player_la_playlist_della_radio_e_vuota_2", lingua)

        adesso = datetime.now(timezone.utc)
        stato = await main_radio_repo.get_state()
        if stato is None:
            # Nessuno ha mai avviato la radio - QUESTO server diventa
            # il riferimento dell'orologio condiviso, da zero.
            await main_radio_repo.set_state(track_index=0, track_started_at=adesso, is_active=True)
            indice_riferimento, inizio_riferimento = 0, adesso
        else:
            if not stato.is_active:
                await main_radio_repo.set_state(
                    track_index=stato.track_index, track_started_at=stato.track_started_at, is_active=True
                )
            indice_riferimento, inizio_riferimento = stato.track_index, stato.track_started_at

        tracce_info = [
            RadioTrackInfo(identifier=t.identifier, duration_ms=t.duration_ms) for t in tracce_db
        ]
        posizione = compute_current_position(tracce_info, indice_riferimento, inizio_riferimento, adesso)
        if posizione is None:
            return await testo_guild(guild, "music_player_stato_della_radio_incoerente")

        nodo, errore_nodo = self._nodo_della_radio(
            any(local_path_from_identifier(t.identifier) is not None for t in tracce_db), lingua,
        )
        if nodo is None:
            return errore_nodo

        traccia_corrente_db = tracce_db[posizione.track_index]
        traccia_corrente = await self._resolve_radio_track(traccia_corrente_db.identifier, nodo)
        if traccia_corrente is None:
            return (
                await testo_guild(guild, "music_player_impossibile_risolvere_la_traccia", titolo=truncate_title(traccia_corrente_db.label, 150))
            )

        player, errore = await self.entra_in_canale(canale, nodo, lingua=lingua)
        if errore:
            return errore
        # M 8.5 / LIM-44: la radio 24/7 non lascia il canale se resta vuoto
        # (né il controllo memoria né l'evento "inattivo" la toccano).
        player.is_radio = True
        player.inactive_channel_tokens = None

        # La traccia attuale parte subito, dal punto giusto: risolvere tutta una playlist lunga farebbe
        # arrivare l'inizio in ritardo di decine di secondi. Il resto della playlist, in ordine e con
        # loop (next_track_index, M 8.17), si mette in coda dopo.
        player.queue.mode = wavelink.QueueMode.loop_all
        await player.play(traccia_corrente, start=posizione.elapsed_ms_in_track)

        voce = await self._voce_della_radio(guild, nodo)  # §14.19: sigle e annunci di Yokai, solo se il server li vuole
        indice = posizione.track_index
        for numero in range(1, len(tracce_db)):
            indice = next_track_index(indice, len(tracce_db))
            traccia_futura = await self._resolve_radio_track(tracce_db[indice].identifier, nodo)
            if traccia_futura is not None:
                if voce is not None:
                    for clip in await self._clip_della_radio(voce, nodo, numero, tracce_db[indice].label):
                        await player.queue.put_wait(clip)
                await player.queue.put_wait(traccia_futura)
        if voce is not None and voce.rimasti:
            self.avvia_in_background(voce.completa())

        return testo_tradotto(
            "music_player_radio_avviata", lingua,
            titolo=truncate_title(traccia_corrente_db.label, 150), posizione=format_duration(posizione.elapsed_ms_in_track),
        )

    @commands.Cog.listener()
    async def on_voice_state_update(
        self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState
    ) -> None:
        """
        M 8.8 / #45: quando il bot PRINCIPALE si ritrova in un canale
        vocale senza un player (messo lì a mano da un admin, o rimasto
        dopo un riavvio), la radio parte da sola dal punto giusto.
        Solo il principale: i worker non caricano questo cog. Se il bot è
        entrato con /owner-radio start il player esiste già e non si
        fa nulla. Se esce, lo stato condiviso non si tocca.
        """
        if self.bot.user is None or member.id != self.bot.user.id:
            return
        if after.channel is None or member.guild.voice_client is not None:
            return
        if member.guild.id in self._radio_in_avvio:
            return
        if not await db.is_module_active_for_guild(member.guild.id, MODULE_MUSIC):
            return
        self.avvia_in_background(self._avvia_radio_da_ingresso(member.guild, after.channel))

    async def _avvia_radio_da_ingresso(self, guild: discord.Guild, canale) -> None:
        try:
            esito = await self._avvia_radio(guild, canale)
            logger.info("Radio avviata all'ingresso del bot in vocale (%s): %s", guild.id, esito)
        except Exception:
            logger.exception("Avvio automatico della radio fallito (%s).", guild.id)

    @comando_di_gruppo(
        "owner-radio",
        nome="stop",
        descrizione="Esce dalla radio su questo server.",
    )
    async def nonstop_main_stop(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return

        player: wavelink.Player | None = guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "music_player_la_radio_non_e_attiva_su_questo"), ephemeral=True
            )
            return

        # NON tocchiamo lo stato condiviso qui: la radio "continua a
        # trasmettere" concettualmente (l'orologio condiviso avanza
        # comunque col tempo reale) anche se questo server smette di
        # ascoltare — esattamente come una vera stazione radio non si
        # ferma solo perché un ascoltatore spegne la radiolina.
        player.queue.clear()
        await player.disconnect()
        await interaction.response.send_message(await testo_per(interaction, "music_player_uscito_dalla_radio", pubblica=True))
