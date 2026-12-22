"""
cogs/music/_coda.py
===================
I comandi sulla coda: mostra (MUS-043, anche come file), svuota, mescola, cerca, salta, ripristina, pulisci.
Funzioni coperte: SPEC §9, #126
"""

from __future__ import annotations

import io

import discord
import wavelink
from discord import app_commands

from cogs.music._comune import SG_CODA
from core.command_groups import comando_di_gruppo, SOTTOGRUPPI
from core.database import db
from core.i18n import lingua_interazione, testo_per
from core.music_indovina_logic import in_gioco
from core.music_logic import EMBED_DESCRIPTION_LIMIT, build_queue_display, truncate_title
from core.music_queue_logic import (
    coda_come_testo, corrente_reale, e_annuncio, format_share, own_shuffle_order, find_in_queue, indici_da_saltare,
    indici_di_assenti, requester_of, share_by_user, testo_annuncio,
)
from core.music_settings_logic import load_music_settings
from core.repositories.music_playlist_repo import music_saved_queue_repo


class ComandiCoda:
    @comando_di_gruppo("music", nome="mostra", descrizione="Mostra la coda di riproduzione.", sottogruppo=SOTTOGRUPPI["music coda"])
    @app_commands.describe(file="Sì = la coda come file di testo, con gli indirizzi dei brani")
    async def queue_command(self, interaction: discord.Interaction, file: bool = False) -> None:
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
        corrente = player.current if player else None
        annuncio_in_onda = testo_annuncio(corrente) if e_annuncio(corrente) else None
        in_attesa = player.queue.annuncio_in_attesa() if player and hasattr(player.queue, "annuncio_in_attesa") else None
        titolo_attuale = corrente.title if corrente is not None and annuncio_in_onda is None else None
        titoli_in_coda = [truncate_title(t.title, 150) for t in player.queue] if player else []

        embed = discord.Embed(
            title=await testo_per(interaction, "player_coda_di_riproduzione", pubblica=True),
            description=build_queue_display(
                titolo_attuale, titoli_in_coda, lingua=await lingua_interazione(interaction),
                annuncio_in_onda=annuncio_in_onda, annuncio_prossimo=testo_annuncio(in_attesa) if in_attesa else None,
            )[
                :EMBED_DESCRIPTION_LIMIT
            ],
            color=discord.Color.blurple(),
        )
        if player and len(player.queue) > 0:  # MUS-036
            quote = share_by_user([requester_of(t) for t in player.queue])
            if quote:
                embed.add_field(name=await testo_per(interaction, "player_chi_ha_messo_cosa", pubblica=True), value=format_share(quote, lingua=await lingua_interazione(interaction)), inline=False)
        if player and getattr(player, "mescola_fisso", False):  # MUS-038
            embed.set_footer(text=await testo_per(interaction, "player_mescola_fisso_acceso_riga", pubblica=True))
        if file:  # MUS-043
            def voce(t) -> tuple[str, str, str]:
                return (getattr(t, "title", "") or "", getattr(t, "author", "") or "", getattr(t, "uri", "") or "")

            testo_file = coda_come_testo(
                voce(corrente_reale(player)) if player and corrente_reale(player) else None,
                [voce(t) for t in player.queue] if player else [],
                await lingua_interazione(interaction),
            )
            await interaction.response.send_message(
                embed=embed, file=discord.File(io.BytesIO(testo_file.encode("utf-8")), filename="coda.txt")
            )
            return
        await interaction.response.send_message(embed=embed)

    @comando_di_gruppo("music", nome="svuota", descrizione="Svuota la coda, senza toccare la traccia in riproduzione.", sottogruppo=SOTTOGRUPPI["music coda"])
    async def clear_queue(self, interaction: discord.Interaction) -> None:
        # NON "clear": nome già usato da /mod-canali clear (cancella
        # messaggi) — un doppione avrebbe fatto fallire la REGISTRAZIONE
        # dell'intero MusicCog in silenzio (bug reale trovato qui:
        # core/cog_manager.load_all_cogs cattura e LOGGA ogni eccezione
        # di setup() per singolo cog, non la fa mai risalire — un
        # comando musicale con nome duplicato avrebbe disattivato
        # l'intero modulo Music senza che nessuno lo notasse finché
        # qualcuno non avesse controllato i log).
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

        if player.queue.is_empty:
            await interaction.response.send_message(await testo_per(interaction, "player_la_coda_gia_vuota"), ephemeral=True)
            return

        tracce_rimosse = len(player.queue)
        player.queue.clear()
        await interaction.response.send_message(
            await testo_per(interaction, "player_coda_svuotata_tracce_rimosse_la", pubblica=True, tracce_rimosse=tracce_rimosse)
        )

    @comando_di_gruppo("music", nome="shuffle", descrizione="Mescola l'ordine delle tracce in coda.")
    @app_commands.describe(
        solo_miei="Mescola soltanto i brani che hai messo tu",
        resta="Sì: ogni brano nuovo entra in un posto a caso; no: torna l'ordine normale",
    )
    @app_commands.rename(solo_miei="solo-miei")
    async def shuffle(
        self, interaction: discord.Interaction, solo_miei: bool = False, resta: bool | None = None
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

        if resta is False:  # MUS-038: spegne e basta
            player.mescola_fisso = False
            await interaction.response.send_message(await testo_per(interaction, "player_mescola_fisso_spento", pubblica=True))
            return

        if len(player.queue) < 2:
            if resta:  # con 0-1 brani si accende lo stesso: vale per quelli che arrivano
                player.mescola_fisso = True
                await interaction.response.send_message(await testo_per(interaction, "player_mescola_fisso_acceso", pubblica=True))
                return
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_abbastanza_in_coda_da"), ephemeral=True
            )
            return

        if solo_miei:  # MUS-039
            tracce = list(player.queue)
            ordine = own_shuffle_order([requester_of(t) for t in tracce], interaction.user.id)
            if ordine == list(range(len(tracce))):
                await interaction.response.send_message(
                    await testo_per(interaction, "player_non_hai_abbastanza_brani_tuoi"), ephemeral=True
                )
                return
            # senza nessun await in mezzo: nessun altro comando vede la coda vuota
            player.queue.clear()
            player.queue.put([tracce[i] for i in ordine])
            if resta:  # si accende solo a mescola riuscito, e lo si dice
                player.mescola_fisso = True
            chiave = "player_coda_mescolata_resta" if resta else "player_ho_mescolato_tuoi_brani_in"
            await interaction.response.send_message(await testo_per(interaction, chiave, pubblica=True))
            return

        player.queue.shuffle()
        if resta:
            player.mescola_fisso = True
        chiave = "player_coda_mescolata_resta" if resta else "player_coda_mescolata"
        await interaction.response.send_message(await testo_per(interaction, chiave, pubblica=True))

    @comando_di_gruppo(
        "music", nome="cerca", descrizione="Cerca un brano nella coda per titolo.", sottogruppo=SG_CODA
    )
    @app_commands.describe(testo="Parte del titolo da cercare")
    async def coda_cerca(
        self, interaction: discord.Interaction, testo: app_commands.Range[str, 1, 100]
    ) -> None:
        # MUS-035: solo lettura, risposta visibile solo a chi chiede
        player = await self._giocatore_attivo(interaction)
        if player is None:
            return
        trovati = find_in_queue([t.title for t in player.queue], testo)
        if not trovati:
            await interaction.response.send_message(
                await testo_per(interaction, "player_coda_cerca_nessun_risultato"), ephemeral=True
            )
            return
        righe = [f"**{n}.** {truncate_title(titolo, 150)}" for n, titolo in trovati]
        embed = discord.Embed(
            title=await testo_per(interaction, "player_coda_cerca_titolo"),
            description="\n".join(righe)[:EMBED_DESCRIPTION_LIMIT],
            color=discord.Color.blurple(),
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @staticmethod
    def _puo_gestire_coda(interaction: discord.Interaction) -> bool:
        permessi = getattr(interaction.user, "guild_permissions", None)
        return bool(permessi and permessi.manage_guild)

    @staticmethod
    def _togli_dalla_coda(player, indici: list[int], di_chi=None) -> int:
        """
        Toglie gli indici senza nessun await in mezzo: nessun altro comando vede la coda vuota.
        `di_chi(richiedente)`: quando si toglie per persona. Con il loop della coda i brani già
        suonati tornerebbero al giro dopo: si tolgono anche dallo storico (mai quello in corso).
        Restituisce quanti brani ha tolto.
        """
        tracce = list(player.queue)
        togliere = set(indici)
        if togliere:
            player.queue.clear()
            player.queue.put([t for i, t in enumerate(tracce) if i not in togliere])
        tolti = len(togliere)
        storico = getattr(player.queue, "history", None)
        if di_chi is None or storico is None or getattr(player.queue, "mode", None) != wavelink.QueueMode.loop_all:
            return tolti
        in_corso = getattr(player, "current", None)
        for posizione in range(len(storico) - 1, -1, -1):
            brano = storico[posizione]
            if brano is not in_corso and di_chi(requester_of(brano)):
                storico.delete(posizione)
                tolti += 1
        return tolti

    @comando_di_gruppo(
        "music",
        nome="salta",
        descrizione="Toglie dalla coda un intervallo di posizioni e/o i brani di un utente.",
        sottogruppo=SG_CODA,
    )
    @app_commands.describe(
        da="Prima posizione da togliere (da 1)",
        a="Ultima posizione da togliere (compresa)",
        utente="Togli solo i brani messi da questo utente",
    )
    async def coda_salta(
        self,
        interaction: discord.Interaction,
        da: app_commands.Range[int, 1, 10000] | None = None,
        a: app_commands.Range[int, 1, 10000] | None = None,
        utente: discord.Member | None = None,
    ) -> None:
        # MUS-030: serve «Gestisci server»
        if not self._puo_gestire_coda(interaction):
            await interaction.response.send_message(
                await testo_per(interaction, "player_coda_serve_gestisci_server"), ephemeral=True
            )
            return
        if da is None and a is None and utente is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_coda_salta_serve_un_opzione"), ephemeral=True
            )
            return
        player = await self._giocatore_attivo(interaction)
        if player is None:
            return
        indici = indici_da_saltare(
            [requester_of(t) for t in player.queue], da, a, utente.id if utente is not None else None
        )
        # solo «utente» (senza posizioni): vale anche per i brani già suonati che il loop riporterebbe
        solo_utente = utente is not None and da is None and a is None
        tolti = self._togli_dalla_coda(player, indici, (lambda chi: chi == utente.id) if solo_utente else None)
        await interaction.response.send_message(
            await testo_per(interaction, "player_coda_tolti", pubblica=True, quanti=tolti)
        )

    @comando_di_gruppo(
        "music",
        nome="ripristina",
        descrizione="Rimette in coda i brani salvati del tuo canale vocale (dopo un riavvio).",
        sottogruppo=SG_CODA,
    )
    async def coda_ripristina(self, interaction: discord.Interaction) -> None:
        # MUS-042: la coda salvata e' quella del canale vocale in cui sei; solo se il server l'ha accesa
        if not await self.controlli_base(interaction):
            return
        canale_id = getattr(getattr(interaction.user.voice, "channel", None), "id", 0)
        impostazioni = await load_music_settings(db, interaction.guild.id)
        if not impostazioni.persist_queue:
            await interaction.response.send_message(await testo_per(interaction, "player_coda_salvata_spenta"), ephemeral=True)
            return
        brani = await music_saved_queue_repo.leggi(interaction.guild.id, canale_id)
        if not brani:
            await interaction.response.send_message(await testo_per(interaction, "player_coda_salvata_nessuna"), ephemeral=True)
            return
        await interaction.response.defer()
        from cogs.music.playlist import decodifica_brani

        async def cerca(nodo, _nodo_locale):
            return await decodifica_brani(nodo, "Coda salvata", brani, impostazioni), nodo

        await self.accoda(
            interaction.guild, interaction.user, await testo_per(interaction, "music_player_coda_salvata"), interaction.followup.send,
            interaction=interaction, cerca=cerca,
        )

    @comando_di_gruppo(
        "music",
        nome="pulisci",
        descrizione="Toglie dalla coda i brani di chi non e' piu' nel canale vocale.",
        sottogruppo=SG_CODA,
    )
    async def coda_pulisci(self, interaction: discord.Interaction) -> None:
        # MUS-027: serve «Gestisci server»; la pulizia automatica all'uscita non c'e' (domanda all'owner)
        if not self._puo_gestire_coda(interaction):
            await interaction.response.send_message(
                await testo_per(interaction, "player_coda_serve_gestisci_server"), ephemeral=True
            )
            return
        player = await self._giocatore_attivo(interaction)
        if player is None:
            return
        canale = getattr(player, "channel", None)
        presenti = {m.id for m in getattr(canale, "members", [])}
        if not presenti:  # canale non leggibile: senza l'elenco di chi c'è si svuoterebbe tutta la coda
            await interaction.response.send_message(
                await testo_per(interaction, "player_coda_presenti_non_leggibili"), ephemeral=True
            )
            return
        indici = indici_di_assenti([requester_of(t) for t in player.queue], presenti)
        tolti = self._togli_dalla_coda(player, indici, lambda chi: chi is not None and chi not in presenti)
        await interaction.response.send_message(
            await testo_per(interaction, "player_coda_tolti", pubblica=True, quanti=tolti)
        )
