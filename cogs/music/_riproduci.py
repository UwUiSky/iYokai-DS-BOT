"""
cogs/music/_riproduci.py
========================
/music play: sceglie il bot musicale, cerca, entra in canale e mette in coda. `accoda` è l'ingresso usato anche da playlist,
canale delle richieste ed effetti sonori.
Funzioni coperte: SPEC §9 (MUS-017), D111
"""

from __future__ import annotations

import asyncio
import functools
import random
from urllib.parse import urlparse

import discord
import wavelink
from discord import app_commands
from discord.ext import commands

from cogs.music._comune import logger, SCELTE_FONTE, MSG_ALTRO_CANALE, chiave_del_bot
from cogs.music._scelta_brani import _link_spotify, _PlayFermato, _scegli_brani
from core import music_sources as fonti_musicali
from core.command_groups import comando_di_gruppo
from core.config import config
from core.database import db
from core.firma_audio import link_audio_vero
from core.i18n import lingua_interazione, lingua_risposta, t as testo_tradotto, testo_per
from core.music_annuncio import annunci_accesi
from core.music_capitoli_fonti import candidato as video_con_elenco_possibile, voci_del_video
from core.music_capitoli_player import PlayerCapitoli, brani_da_voci
from core.music_capitoli_view import CapitoliView
from core.music_fleet import MusicFleet
from core.music_jukebox_logic import Esito, esegui_con_addebito
from core.music_logic import (
    MSG_QUERY_RIFIUTATA, msg_tempo_scaduto, QUERY_RIFIUTATA, QUERY_SPOTIFY, QUERY_TESTO, posti_in_coda, tetto_coda,
    classify_query, is_spotify_query, truncate_title, voice_join_problem,
)
from core.music_nodes import MusicNodeManager
from core.music_paese_logic import paese_effettivo
from core.music_queue_logic import fair_order, requester_of
from core.music_request_logic import allegato_audio
from core.music_settings_logic import (
    channel_not_allowed, idle_seconds, load_music_settings, preferisci_solo_audio, site_not_allowed,
)
from core.repositories.music_jukebox_repo import music_jukebox_repo
from core.safe_http import url_e_sicuro


class Riproduzione:
    async def _get_worker_guild(
        self,
        guild_id: int,
        *,
        auto_assign: bool,
        interaction: discord.Interaction | None = None,
        membro: discord.Member | None = None,
    ) -> tuple[discord.Guild | None, str | None]:
        """(guild_del_worker, None) o (None, messaggio_errore). Vedi `trova_worker`."""
        _bot, worker_guild, errore = await self.trova_worker(
            guild_id, auto_assign=auto_assign, interaction=interaction, membro=membro
        )
        return worker_guild, errore

    async def trova_worker(
        self,
        guild_id: int,
        *,
        auto_assign: bool,
        interaction: discord.Interaction | None = None,
        membro: discord.Member | None = None,
    ) -> tuple[commands.Bot | None, discord.Guild | None, str | None]:
        """
        (bot_del_worker, guild_del_worker, None) o (None, None, errore).

        M 8.6: la sessione è per (server, canale vocale): si cerca quella
        del canale in cui si trova l'utente. auto_assign=True (solo
        /music play) assegna un worker libero se il canale non ne ha già
        uno; auto_assign=False (tutti gli altri comandi) non assegna
        nulla. M 8.7: un utente in un canale diverso da quello del player
        non trova la sessione e viene rifiutato con un messaggio chiaro.
        `interaction` serve sempre: dà il canale dell'utente (e, con
        auto_assign, distingue admin e non admin nel messaggio di
        istanze esaurite). `membro` sostituisce l'utente dell'interazione
        quando la richiesta arriva da un messaggio (canale richieste, NF-19).
        """
        fleet: MusicFleet = self.bot.music_fleet
        utente = membro if membro is not None else getattr(interaction, "user", None)
        voce = getattr(utente, "voice", None)
        canale = getattr(voce, "channel", None)
        canale_id = getattr(canale, "id", 0) or 0

        if auto_assign:
            assegnazione = await fleet.get_or_assign_worker_for_channel(guild_id, canale_id)
            if assegnazione is None:
                errore_assenza = await self._messaggio_istanze_esaurite(
                    fleet, guild_id, interaction, membro=membro
                )
                return None, None, errore_assenza
        else:
            assegnazione = await fleet.get_worker_for_channel(guild_id, canale_id)
            if assegnazione is None:
                if await fleet.guild_has_session(guild_id):
                    return None, None, await testo_per(interaction, MSG_ALTRO_CANALE)
                return None, None, await testo_per(interaction, "music_player_non_c_e_nessuna_sessione_musicale")

        _worker_index, worker_bot = assegnazione
        worker_guild = worker_bot.get_guild(guild_id)
        if worker_guild is None:
            # Il bot è stato rimosso dal server DOPO l'assegnazione: va
            # rilasciato subito, o lo slot in music_sessions resterebbe
            # occupato per sempre.
            if auto_assign:
                await fleet.release_session(guild_id, canale_id)
            return None, None, (
                await testo_per(interaction, "music_player_il_music_bot_assegnato_a_questo")
            )
        return worker_bot, worker_guild, None

    async def _messaggio_istanze_esaurite(
        self,
        fleet: MusicFleet,
        guild_id: int,
        interaction: discord.Interaction | None,
        membro: discord.Member | None = None,
    ) -> str:
        """
        Messaggio quando NESSUN worker è assegnabile a questo server
        (SPEC §9, cap istanze concorrenti) — due scenari distinti,
        entrambi confermati esplicitamente dall'utente:

        1. Questo server non ha ancora invitato tutte le 5 istanze —
           la soluzione è invitarne altre (link generati al volo,
           solo per chi ha permessi di admin — a un non-admin si dice
           solo di chiedere all'admin, senza esporre i link).
        2. Questo server ha già tutte e 5 le istanze ma sono tutte
           occupate altrove in questo momento — non c'è nulla da
           invitare qui, serve un'estensione del limite GLOBALE:
           l'unica via è un ticket nel server ufficiale iYokai.
        """
        non_presenti = await fleet.get_missing_worker_indices(guild_id)
        # getattr con default: alcuni percorsi (es. DM, o oggetti
        # finti nei test) possono non avere permessi calcolabili —
        # trattati semplicemente come non-admin, mai un errore.
        utente = membro if membro is not None else getattr(interaction, "user", None)
        permessi = getattr(utente, "guild_permissions", None)
        è_admin = bool(permessi and permessi.manage_guild)

        if non_presenti:
            if è_admin:
                link = "\n".join(
                    f"- Istanza {i}: {fleet.build_invite_url(i, guild_id)}"
                    for i in sorted(non_presenti)[:8]  # tetto: il messaggio resta sotto i 2000 caratteri
                )
                return (
                    await testo_per(interaction, "music_player_nessuna_istanza_musicale_libera_in_2", total_workers=fleet.total_workers, link=link)
                )
            return (
                await testo_per(interaction, "music_player_nessuna_istanza_musicale_libera_in")
            )

        if è_admin:
            return (
                await testo_per(interaction, "music_player_tutte_le_istanze_musicali_di", total_workers=fleet.total_workers)
            )
        return (
            await testo_per(interaction, "music_player_tutte_le_istanze_musicali")
        )

    async def _cerca(
        self, query: str, nodo: wavelink.Node, nodo_locale: wavelink.Node | None = None,
        fonte: str | None = None, paese: str | None = None,
    ) -> tuple[wavelink.Search | None, wavelink.Node]:
        """
        LIM-42/43: la ricerca gira su un nodo SCELTO (quello del bot che
        suonerà), mai su "il meno carico di tutto il Pool". I link di
        Spotify (`spotify:`) non diventano una ricerca su YouTube Music.
        Se una query Spotify non dà nulla sui nodi pubblici, si ritenta
        UNA volta sul nodo locale del plugin LavaSrc (SPEC §9.5).
        Restituisce anche il nodo che ha risposto: il player deve nascere
        lì, perché le tracce dei plugin si suonano solo dove il plugin c'è.
        """
        risultati = await self._cerca_su(query, nodo, fonte, paese)
        if risultati or not is_spotify_query(query):
            return risultati, nodo
        if nodo_locale is None or nodo_locale is nodo:
            return risultati, nodo
        return await self._cerca_su(query, nodo_locale, None, paese), nodo_locale

    @staticmethod
    async def cerca_stazione(url: str, nodo: wavelink.Node) -> wavelink.Search | None:
        """D168: l'indirizzo di una stazione del catalogo radio (mai scritto dall'utente) va a Lavalink
        se è http/https su porta standard e il nome risolve solo a IP pubblici (`url_e_sicuro`).
        Fuori dall'elenco chiuso dei link diretti: la rete di Lavalink è isolata (docs/sviluppo/music-lavalink.md)."""
        if urlparse(url).scheme not in ("http", "https") or not await url_e_sicuro(url):
            logger.info("Stazione radio rifiutata (non pubblica): %s", url[:80])
            return None
        if not fonti_musicali.fonte_usabile("http"):
            raise fonti_musicali.FonteNonRisponde("http")
        return await fonti_musicali.cerca_link("http", lambda: wavelink.Playable.search(url, node=nodo))

    @staticmethod
    def _come_playlist(nome: str, tracce: list) -> wavelink.Search:
        """Più brani trovati da un link Deezer: una playlist. Un solo brano resta una lista."""
        if len(tracce) < 2:
            return tracce
        return wavelink.Playlist({
            "info": {"name": nome, "selectedTrack": -1},
            "tracks": [t.raw_data for t in tracce],
            "pluginInfo": {"type": "deezer"},
        })

    @staticmethod
    async def _cerca_su(
        query: str, nodo: wavelink.Node, fonte: str | None = None, paese: str | None = None
    ) -> wavelink.Search | None:
        """
        Mai una query grezza scritta da un utente: URL http(s) e URI Spotify
        validi vanno cosi' come sono; qualunque altro testo diventa SEMPRE
        `ytmsearch:<testo>`. Percorsi, `//host/...`, `local:` e simili sono
        rifiutati prima (classify_query): con `sources.local` attivo
        farebbero leggere i file di Lavalink.
        """
        tipo = classify_query(query)
        if tipo == QUERY_RIFIUTATA:
            return None
        testo = query.strip()

        def cerca_con_prefisso(completa: str):
            return wavelink.Pool.fetch_tracks(completa, node=nodo)

        if tipo == QUERY_TESTO:
            if fonte == "deezer" and fonti_musicali.fonte_usabile("deezer"):
                try:  # Deezer dà solo i metadati: i brani si cercano altrove
                    trovati = await fonti_musicali.risolvi_titolo_deezer(testo, cerca_con_prefisso, paese)
                    if trovati:
                        return trovati[:1]
                except fonti_musicali.FonteNonRisponde:
                    pass  # ripiego sul predefinito
            return await fonti_musicali.cerca_testo(testo, cerca_con_prefisso, fonte)
        link = fonti_musicali.classifica_link(testo)
        if link is not None and link.fonte == "deezer":
            # Il link non va a Lavalink: leggiamo noi i metadati, quindi niente controllo sull'indirizzo.
            id_ = fonti_musicali.id_deezer(testo)
            if id_ is None or not fonti_musicali.fonte_usabile("deezer"):
                raise fonti_musicali.FonteNonRisponde("deezer")
            tracce = await fonti_musicali.risolvi_deezer(link.tipo, id_, cerca_con_prefisso, paese)
            return Riproduzione._come_playlist("Deezer", tracce)
        spotify = tipo == QUERY_SPOTIFY or _link_spotify(testo)
        fonte = "spotify" if spotify else (link.fonte if link else "http")
        if tipo != QUERY_SPOTIFY:
            # Lavalink (sources.http) scaricherebbe da dentro la rete del
            # server: niente 127.0.0.1, 10.x, metadati cloud (SSRF).
            # Un link diretto (nessuna fonte nota) passa solo da un host
            # dell'elenco chiuso: i redirect e un DNS che cambia risposta
            # aggirerebbero qualsiasi controllo fatto qui (blocco A, voce 9).
            # Prima di fonte_usabile: la prova di una fonte non resta appesa.
            # Un link di Spotify non è un link diretto: lo risolve il plugin LavaSrc, come gli URI `spotify:`.
            if link is None and not spotify and not fonti_musicali.link_diretto_ammesso(testo):
                logger.info("Link diretto rifiutato (host non in elenco): %s", testo[:80])
                return None
            if not await url_e_sicuro(testo):
                logger.info("URL musicale rifiutato (non pubblico): %s", testo[:80])
                return None
            if link is None and not spotify and not await link_audio_vero(testo):
                logger.info("Link diretto rifiutato (non è un file audio o video): %s", testo[:80])
                return None
        if not fonti_musicali.fonte_usabile(fonte):
            raise fonti_musicali.FonteNonRisponde(fonte)
        if tipo == QUERY_SPOTIFY:
            return await fonti_musicali.cerca_link(
                fonte, lambda: wavelink.Pool.fetch_tracks(testo, node=nodo)
            )
        return await fonti_musicali.cerca_link(
            fonte, lambda: wavelink.Playable.search(testo, node=nodo)
        )

    async def entra_in_canale(
        self, canale, nodo: wavelink.Node, volume: int | None = None, sordo: bool = True, lingua: str = "it",
    ) -> tuple[wavelink.Player | None, str | None]:
        """
        Entra in un canale vocale con un player sul nodo scelto. LIM-34:
        canale palco, canale pieno e tempo scaduto hanno un messaggio
        chiaro invece di un errore muto. (player, None) o (None, errore).
        """
        me = getattr(getattr(canale, "guild", None), "me", None)
        permessi = canale.permissions_for(me) if me is not None else None
        problema = voice_join_problem(
            is_stage=isinstance(canale, discord.StageChannel),
            user_limit=getattr(canale, "user_limit", 0) or 0,
            presenti=len(getattr(canale, "members", [])),
            puo_superare_limite=bool(
                permessi and (permessi.administrator or permessi.move_members)
            ),
            lingua=lingua,
        )
        if problema:
            return None, problema
        try:
            # MUS-056: il bot entra "sordo" (non riceve l'audio degli altri);
            # non per gli effetti sonori (NF-35): un bot sordo non manda suoni.
            player = await canale.connect(
                cls=functools.partial(PlayerCapitoli, nodes=[nodo]), self_deaf=sordo
            )
        except (asyncio.TimeoutError, wavelink.exceptions.ChannelTimeoutException):
            return None, msg_tempo_scaduto(lingua)
        except discord.Forbidden:
            return None, testo_tradotto("music_player_non_ho_il_permesso_di_entrare_in", lingua)
        except (discord.ClientException, discord.HTTPException):
            logger.exception("Ingresso nel canale vocale %s non riuscito.", canale.id)
            return None, testo_tradotto("music_player_non_riesco_a_entrare_nel_canale", lingua)
        player.autoplay = wavelink.AutoPlayMode.partial
        if volume is not None:  # volume massimo del server anche all'ingresso (MUS-047)
            await player.set_volume(volume)
        return player, None

    # ================================================================
    # Comandi (instradati verso un worker)
    # ================================================================
    @comando_di_gruppo("music", nome="play", descrizione="Riproduce una canzone o playlist.")
    @app_commands.describe(
        query="Nome della canzone, URL, o termine di ricerca",
        in_cima="Metti il brano in cima alla coda, subito dopo quello in corso",
        allegato="Un file audio o video da suonare al posto della ricerca",
        fonte="Dove cercare un titolo senza link (un link vince sempre)",
    )
    @app_commands.rename(in_cima="in-cima")
    @app_commands.choices(fonte=SCELTE_FONTE)
    async def play(
        self,
        interaction: discord.Interaction,
        query: app_commands.Range[str, 1, 300] | None = None,
        in_cima: bool = False,
        allegato: discord.Attachment | None = None,
        fonte: str | None = None,
    ) -> None:
        if not await self.controlli_base(interaction):
            return
        if allegato is not None:  # MUS-009: file allegato al comando
            if not allegato_audio(allegato.content_type):
                await interaction.response.send_message(
                    await testo_per(interaction, "player_allegato_deve_essere_un_file"), ephemeral=True
                )
                return
            query = allegato.url
        if not query:
            await interaction.response.send_message(
                await testo_per(interaction, "player_scrivi_un_titolo_un_link"), ephemeral=True
            )
            return

        if fonte is not None and not fonti_musicali.fonte_di_ricerca_disponibile(fonte):
            await interaction.response.send_message(
                await fonti_musicali.messaggio_per_fonte(fonte, interaction.guild_id, interaction.user.id),
                ephemeral=True,
            )
            return

        await interaction.response.defer()
        await self.accoda(
            interaction.guild, interaction.user, query, interaction.followup.send,
            in_cima=in_cima, interaction=interaction, fonte=fonte,
            aggiunto=lambda player, traccia: self._pianifica_proposta_elenco(interaction, player, traccia),
        )

    # ------------------------------------------------------------------
    # MUS-017: video lungo con l'elenco dei brani (D111). Il video non si scarica e non si taglia.
    # ------------------------------------------------------------------
    async def _pianifica_proposta_elenco(self, interaction: discord.Interaction, player, traccia) -> None:
        """Dopo un brano singolo: se e' un video lungo, cerca l'elenco in un task a parte (la musica parte subito)."""
        if not video_con_elenco_possibile(traccia):
            return
        task = asyncio.create_task(self._proponi_elenco(interaction, player, traccia))
        self.task_in_background.add(task)
        task.add_done_callback(self.task_in_background.discard)

    async def _proponi_elenco(self, interaction: discord.Interaction, player, traccia) -> None:
        try:
            voci = await voci_del_video(traccia, config.YOUTUBE_API_KEY)
            if not voci:
                return
            lingua = await lingua_interazione(interaction)
            vista = CapitoliView(
                interaction.user.id, lingua,
                lambda: self._applica_elenco(player, traccia, voci, interaction.user.id),
            )
            vista.messaggio = await interaction.followup.send(
                testo_tradotto("music_capitoli_proposta", lingua, titolo=truncate_title(traccia.title, 150), v1=len(voci)),
                view=vista, ephemeral=True, wait=True, allowed_mentions=discord.AllowedMentions.none(),
            )
        except Exception:
            logger.exception("Proposta dell'elenco dei brani non riuscita.")

    async def _applica_elenco(self, player, video, voci, utente_id: int) -> int | None:
        """
        Mette in coda le voci al posto del video (stessa posizione). Se il video sta gia' suonando, le voci passano
        in testa e il primo brano parte subito. None se il video non c'e' piu' (tolto o gia' finito).
        """
        guild_id = getattr(getattr(player, "guild", None), "id", 0)
        canale_id = getattr(getattr(player, "channel", None), "id", 0)
        async with self.blocco_canale(guild_id, canale_id):
            brani = brani_da_voci(video, voci, utente_id)
            coda = player.queue
            posizione = next((i for i, t in enumerate(coda) if t is video), None)
            if posizione is not None:
                coda.delete(posizione)
                for k, brano in enumerate(brani):
                    coda.put_at(posizione + k, brano)
                return len(brani)
            if player.current is video:
                for k, brano in enumerate(brani):
                    coda.put_at(k, brano)
                await player.skip(force=True)
                return len(brani)
        return None

    async def accoda(
        self,
        guild: discord.Guild,
        membro: discord.Member,
        query: str,
        rispondi,
        *,
        in_cima: bool = False,
        interaction: discord.Interaction | None = None,
        cerca=None,
        fonte: str | None = None,
        gratis: bool = False,
        aggiunto=None,
    ) -> int | None:
        """
        Mette in coda `query` nel canale vocale di `membro` (worker assegnato o
        il primo libero). Usato da /music play, dal canale richieste (NF-19) e
        dal caricamento di una playlist salvata. `rispondi(testo)` manda la
        risposta; `cerca(nodo, nodo_locale)` sostituisce la ricerca (playlist
        salvate); `gratis` salta il prezzo del jukebox (il gioco «indovina la canzone»);
        `aggiunto(player, traccia)` e' chiamato dopo un brano singolo messo in coda (MUS-017, elenco dei brani).
        Restituisce il canale vocale se il brano è in coda, se no None.
        """
        impostazioni = await load_music_settings(db, guild.id)
        canale_id = getattr(getattr(membro.voice, "channel", None), "id", 0)
        lingua_chi = await lingua_risposta(guild.id, membro.id)
        rifiuto = channel_not_allowed(canale_id, impostazioni, lingua_chi)  # MUS-059
        if rifiuto:
            await rispondi(rifiuto)
            return None

        if cerca is None and classify_query(query) == QUERY_RIFIUTATA:
            await rispondi(testo_tradotto(MSG_QUERY_RIFIUTATA, lingua_chi))
            return None
        sito_no = site_not_allowed(query, impostazioni, lingua_chi) if cerca is None else None  # MUS-064
        if sito_no:
            await rispondi(sito_no)
            return None

        worker_bot, worker_guild, errore = await self.trova_worker(
            guild.id, auto_assign=True, interaction=interaction, membro=membro
        )
        if errore:
            await rispondi(errore)
            return None

        # Due richieste insieme nello stesso canale: una alla volta, cosi' la
        # seconda trova il player gia' creato dalla prima (niente doppio connect, niente
        # slot rilasciato sotto un bot che suona).
        # Lo slot preso da trova_worker si libera sempre all'uscita (anche con un errore imprevisto),
        # se il worker non è in vocale: niente «tutte le istanze occupate» dopo qualche errore.
        async with self.bot.music_fleet.sessione(guild.id, canale_id, worker_bot, worker_guild), \
                self.blocco_canale(guild.id, canale_id):
            esito = await self._con_jukebox(
                guild.id, membro.id, 0 if gratis else impostazioni.jukebox_price, rispondi,
                lambda: self._play_nel_canale(
                    guild.id, membro.id, query, in_cima, impostazioni, worker_bot, worker_guild,
                    canale_id, rispondi, cerca, fonte, aggiunto,
                ),
            )
        return canale_id if esito else None

    @staticmethod
    async def _con_jukebox(guild_id: int, utente_id: int, prezzo: int, rispondi, azione) -> bool:
        """
        MUS-065: con il jukebox acceso la richiesta costa `prezzo` monete (alla cassa del server). Il pagamento
        e' una scrittura condizionata; se il brano non entra in coda le monete tornano indietro.
        """
        esito, in_coda = await esegui_con_addebito(
            prezzo,
            lambda: music_jukebox_repo.addebita(guild_id, utente_id, prezzo),
            lambda: music_jukebox_repo.rimborsa(guild_id, utente_id, prezzo),
            azione,
        )
        chiave = {
            Esito.SENZA_MONETE: "music_jukebox_senza_monete",
            Esito.NON_IN_CODA: "music_jukebox_rimborsato",
            Esito.PAGATO: "music_jukebox_pagato",
        }.get(esito)
        if chiave is not None:
            await rispondi(testo_tradotto(chiave, await lingua_risposta(guild_id, utente_id), prezzo=prezzo))
        return in_coda

    @staticmethod
    def _applica_modo_coda(player, impostazioni) -> None:
        """MUS-037: con la coda «equa» (e senza mescola fisso) i brani vanno a giro tra gli utenti."""
        if impostazioni.queue_mode != "equa" or getattr(player, "mescola_fisso", False):
            return
        tracce = list(player.queue)
        ordine = fair_order([requester_of(t) for t in tracce])
        if ordine == list(range(len(tracce))):
            return
        # senza nessun await in mezzo: nessun altro comando vede la coda vuota
        player.queue.clear()
        player.queue.put([tracce[i] for i in ordine])

    async def _aggiungi_in_fondo(self, player, tracce, impostazioni) -> None:
        """Aggiunge in fondo alla coda; con il mescola fisso (MUS-038) ogni brano entra a caso."""
        if getattr(player, "mescola_fisso", False):
            for t in tracce:
                player.queue.put_at(random.randint(0, len(player.queue)), t)
            return
        await player.queue.put_wait(tracce if len(tracce) != 1 else tracce[0])
        self._applica_modo_coda(player, impostazioni)

    def blocco_canale(self, guild_id: int, canale_id: int) -> asyncio.Lock:
        return self._lock_canali.prendi((guild_id, canale_id))

    async def rilascia_se_libero(self, worker_guild, guild_id: int, canale_id: int) -> None:
        """Libera lo slot SOLO se il bot non e' in vocale (mai sotto un player che suona)."""
        if worker_guild.voice_client is None:
            await self.bot.music_fleet.release_session(guild_id, canale_id)

    # Lo slot non si libera qui: lo fa `MusicFleet.sessione` (chi chiama) a ogni uscita, con qualunque esito.
    async def _play_nel_canale(
        self, guild_id, utente_id, query, in_cima, impostazioni, worker_bot, worker_guild,
        canale_id, rispondi, cerca=None, fonte=None, aggiunto=None,
    ) -> bool:
        lingua = await lingua_risposta(guild_id, utente_id)  # la risposta va a chi ha chiesto il brano
        try:
            player, nodo, nodo_locale = await self._player_e_nodo(guild_id, worker_bot, worker_guild, canale_id, lingua)
            risultati, nodo = await self._trova_brani(
                guild_id, utente_id, query, impostazioni, nodo, nodo_locale, cerca, fonte, lingua
            )
            scelta = await _scegli_brani(risultati, impostazioni, lingua)
            if player is None:
                player = await self._player_nuovo(worker_guild, canale_id, nodo, impostazioni, lingua)
            await self._metti_in_coda(player, scelta, utente_id, in_cima, impostazioni, rispondi, aggiunto, lingua)
        except _PlayFermato as fermo:
            await rispondi(str(fermo))
            return False

        if not player.playing and not player.queue.is_empty:
            await self.prepara_annuncio_prossimo(player)  # D203: prima del primo brano
            prossima = await player.queue.get_wait()
            await player.play(prossima)
        elif player.playing:
            self._annuncio_in_background(player)  # D203: il brano appena messo potrebbe essere il prossimo
        return True

    async def _player_e_nodo(self, guild_id, worker_bot, worker_guild, canale_id, lingua):
        """Il player già nel canale (o None), il nodo dove cercare e, per una sessione nuova, il nodo locale."""
        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        canale_player = getattr(player, "channel", None)
        if canale_player is not None and canale_player.id != canale_id:
            # Il worker è stato spostato altrove: i brani non vanno nella coda dell'altro canale.
            raise _PlayFermato(testo_tradotto(MSG_ALTRO_CANALE, lingua))
        gestore: MusicNodeManager | None = getattr(self.bot, "music_nodes", None)
        chiave = chiave_del_bot(worker_bot)
        nodo = nodo_locale = None
        if player is not None:
            nodo = player.node  # D10: il player vive sul nodo del SUO bot; la ricerca gira sullo stesso.
        elif gestore is not None:
            # D206: con gli annunci accesi il player nuovo nasce di preferenza sul nodo locale (se pronto).
            nodo = gestore.node_for(chiave, await annunci_accesi(guild_id))
            nodo_locale = gestore.locale_di(chiave) if nodo is not None else None
        if nodo is None:
            raise _PlayFermato(testo_tradotto("music_nessun_nodo", lingua))
        return player, nodo, nodo_locale

    async def _trova_brani(self, guild_id, utente_id, query, impostazioni, nodo, nodo_locale, cerca, fonte, lingua):
        """I brani trovati (mai vuoti) e il nodo che li ha dati."""
        paese = paese_effettivo(impostazioni.search_country)  # MUS-015: di base nessun limite
        risultati = None
        try:
            if cerca is not None:
                risultati, nodo = await cerca(nodo, nodo_locale)
            else:
                # La fonte scelta nel comando vince su quella preferita dal server.
                risultati, nodo = await self._cerca(
                    query, nodo, nodo_locale, fonte or impostazioni.default_search or None,
                    **({"paese": paese} if paese else {}),
                )
        except fonti_musicali.FonteNonRisponde as exc:
            raise _PlayFermato(await fonti_musicali.messaggio_per_fonte(exc.fonte, guild_id, utente_id)) from exc
        except wavelink.exceptions.WavelinkException:
            logger.warning("Ricerca musicale fallita sul nodo %s.", nodo.identifier, exc_info=True)
        if risultati and impostazioni.audio_only and classify_query(query) == QUERY_TESTO:  # MUS-016
            risultati = preferisci_solo_audio(risultati)
        if not risultati:
            raise _PlayFermato(testo_tradotto("music_nessun_risultato", lingua))
        return risultati, nodo

    async def _player_nuovo(self, worker_guild, canale_id, nodo, impostazioni, lingua) -> wavelink.Player:
        canale_worker = worker_guild.get_channel(canale_id)
        if canale_worker is None:
            raise _PlayFermato(testo_tradotto("music_player_non_riesco_a_raggiungere_il_tuo", lingua))
        player, errore = await self.entra_in_canale(
            canale_worker, nodo, volume=min(100, impostazioni.max_volume), lingua=lingua
        )
        if errore:
            raise _PlayFermato(errore)
        attesa = idle_seconds(impostazioni)  # MUS-054
        if attesa is not None:
            player.inactive_timeout = attesa
        return player

    async def _metti_in_coda(self, player, scelta, utente_id, in_cima, impostazioni, rispondi, aggiunto, lingua) -> None:
        """Mette i brani in coda e racconta com'è andata: aggiunti, tagliati, scartati."""
        posti = posti_in_coda(len(player.queue))  # tetto alla coda intera, oltre a quello della singola playlist
        if posti <= 0:
            raise _PlayFermato(testo_tradotto("music_coda_piena", lingua, max=tetto_coda()))
        tracce = scelta.tracce[:posti]
        for traccia in tracce:
            traccia.extras = {"requester_id": utente_id}  # MUS-036/027/030
        if in_cima:  # MUS-021
            for traccia in reversed(tracce):
                player.queue.put_at(0, traccia)
        else:
            await self._aggiungi_in_fondo(player, tracce, impostazioni)
        await rispondi(scelta.messaggio_aggiunta(impostazioni, lingua))
        if scelta.playlist is None and aggiunto is not None:  # MUS-017: forse il video ha l'elenco dei brani
            try:
                await aggiunto(player, tracce[0])
            except Exception:
                logger.exception("Proposta dell'elenco dei brani non riuscita.")
        tagliate = len(scelta.tracce) - len(tracce)
        if tagliate:
            await rispondi(testo_tradotto("music_coda_tagliata", lingua, max=tetto_coda(), n=tagliate))
        if scelta.oltre_8_ore:
            await rispondi(testo_tradotto("music_video_scartati", lingua, v1=scelta.oltre_8_ore))
        if scelta.fuori_paese:
            await rispondi(testo_tradotto("music_paese_scartati", lingua, v1=scelta.fuori_paese, paese=scelta.paese))
