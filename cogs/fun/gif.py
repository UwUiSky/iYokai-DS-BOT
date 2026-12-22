"""
cogs/fun/gif.py
===============
GIF di reazione e di azione (#131, D70): `/immagini gif reazione`, `/immagini gif azione` (con il bottone «Ricambia»),
`/immagini gif preferenze` (FUN-138), `/immagini gif privacy` (chi non vuole ricevere azioni) e `/immagini gif cerca` (ricerca libera: spenta di base e solo con una
chiave). Gratuite per tutti, solo SFW; la fonte e il credito sono sempre mostrati. Le azioni tra utenti si spengono con `/admin-bot politica` su `gif azione`.
Funzioni coperte: SPEC §16 (FUN-081..135, 137, 139; D70)
Dipende da: core/giochi/gif_catalogo.py, core/giochi/gif_fonti.py, core/giochi/gif_logic.py, core/repositories/gif_privacy_repo.py, core/giochi/gif_preferenze_logic.py
"""

from __future__ import annotations

import time
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

from cogs.fun.entertainment import MODULE_FUN
from core import gif_catalogo as catalogo
from core import gif_logic as logica
from core.command_groups import CogConGruppi, comando_di_gruppo, SOTTOGRUPPI
from core import fun_servizi_logic as servizi
from core.database import db
from core import gif_preferenze_logic as pref_logica
from core.gif_fonti import Gif, servizio_gif
from core.repositories.gif_preferenze_repo import gif_preferenze_repo
from core.i18n import da_locale_discord, t, testo_per
from core.repositories.gif_privacy_repo import MAX_BLOCCHI, gif_privacy_repo
from core.ui_base import BaseView

NESSUNA_MENZIONE = discord.AllowedMentions.none()
SCADENZA_BOTTONE_SECONDI = 600
PAUSA_RICERCA_SECONDI = 5
MAX_UTENTI_NELLA_PAUSA = 500


async def _completa_reazione(interaction: discord.Interaction, digitato: str) -> list[app_commands.Choice[str]]:
    return _scelte("reazione", interaction, digitato)


async def _completa_azione(interaction: discord.Interaction, digitato: str) -> list[app_commands.Choice[str]]:
    return _scelte("azione", interaction, digitato)


def _scelte(tipo: str, interaction: discord.Interaction, digitato: str) -> list[app_commands.Choice[str]]:
    """Solo dati locali: nessuna rete e nessun database (il completamento ha 3 secondi)."""
    lingua = da_locale_discord(getattr(interaction, "locale", None))
    return [app_commands.Choice(name=n, value=v) for n, v in catalogo.suggerimenti(tipo, digitato, lingua)]


async def _completa_personaggio(interaction: discord.Interaction, digitato: str) -> list[app_commands.Choice[str]]:
    """Solo dati locali: il catalogo dei personaggi, al massimo 25 voci."""
    return [app_commands.Choice(name=n, value=v) for n, v in pref_logica.suggerimenti(digitato)]


async def _preferenze_di(utente_id: int) -> pref_logica.Preferenze:
    """Le preferenze della persona; se il database non risponde, nessuna preferenza (le GIF restano come prima)."""
    try:
        return await gif_preferenze_repo.leggi(utente_id)
    except Exception:  # noqa: BLE001 - una preferenza in più non deve fermare la GIF
        return pref_logica.Preferenze()


def _embed(gif: Gif, lingua: str, descrizione: str | None = None) -> discord.Embed:
    embed = discord.Embed(description=descrizione, color=discord.Color.blurple())
    embed.set_image(url=gif.url)
    if gif.dettaglio:
        credito = t("gif_credito_dettaglio", lingua, fonte=gif.fonte, dettaglio=gif.dettaglio)
    else:
        credito = t("gif_credito", lingua, fonte=gif.fonte)
    embed.set_footer(text=credito[:2000])
    if gif.link:
        riga = f"-# [{credito}]({gif.link})"
        embed.description = f"{descrizione}\n{riga}" if descrizione else riga
    return embed


class RicambiaView(BaseView):
    """Il bottone «Ricambia»: lo preme solo chi ha ricevuto l'azione, una volta sola."""

    def __init__(self, cog: "GifCog", voce: catalogo.Voce, autore_id: int, bersaglio_id: int, etichetta: str) -> None:
        super().__init__(timeout=SCADENZA_BOTTONE_SECONDI)
        self._cog = cog
        self._voce = voce
        self._autore_id = autore_id
        self._bersaglio_id = bersaglio_id
        self.bottone = discord.ui.Button(
            label=etichetta[:80], style=discord.ButtonStyle.secondary,
            custom_id=f"gif:ric:{voce.id}:{autore_id}:{bersaglio_id}"[:100],
        )
        self.bottone.callback = self._premuto
        self.add_item(self.bottone)

    async def _premuto(self, interaction: discord.Interaction) -> None:
        if interaction.user.id != self._bersaglio_id:
            await interaction.response.send_message(
                await testo_per(interaction, "gif_ricambia_solo_bersaglio", bersaglio=f"<@{self._bersaglio_id}>"),
                ephemeral=True, allowed_mentions=NESSUNA_MENZIONE,
            )
            return
        if not await self._cog.azione_permessa(interaction):
            await interaction.response.send_message(await testo_per(interaction, "gif_modulo_spento"), ephemeral=True)
            return
        self.bottone.disabled = True  # un solo clic: la risposta è una sola
        await interaction.response.edit_message(view=self)
        autore = interaction.guild.get_member(self._autore_id) if interaction.guild else None
        if autore is None:
            return
        motivo = await self._cog.controlla_azione(interaction.user, autore)
        if motivo:
            await interaction.followup.send(await testo_per(interaction, motivo), ephemeral=True)
            return
        await self._cog.manda_azione(interaction, self._voce, interaction.user, autore, con_bottone=False)


class GifCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._ultima_ricerca: dict[int, float] = {}

    def _pausa_ricerca(self, utente_id: int) -> int:
        ora = time.monotonic()
        resta = PAUSA_RICERCA_SECONDI - (ora - self._ultima_ricerca.get(utente_id, -1e9))
        if resta > 0:
            return int(resta) + 1
        if len(self._ultima_ricerca) >= MAX_UTENTI_NELLA_PAUSA:
            self._ultima_ricerca = {u: t for u, t in self._ultima_ricerca.items() if ora - t < PAUSA_RICERCA_SECONDI}
        self._ultima_ricerca[utente_id] = ora
        return 0

    async def _modulo_attivo(self, interaction: discord.Interaction) -> bool:
        if interaction.guild is None:
            await interaction.response.send_message(await testo_per(interaction, "gif_solo_server"), ephemeral=True)
            return False
        if not await db.is_module_active_for_guild(interaction.guild.id, MODULE_FUN):
            await interaction.response.send_message(await testo_per(interaction, "gif_modulo_spento"), ephemeral=True)
            return False
        return True

    async def azione_permessa(self, interaction: discord.Interaction) -> bool:
        """Modulo acceso e `gif azione` non spenta dalla politica del server (il bottone non passa dai controlli del comando)."""
        from core.command_policy import valuta_percorso

        if interaction.guild is None or not await db.is_module_active_for_guild(interaction.guild.id, MODULE_FUN):
            return False
        return await valuta_percorso(interaction, "immagini gif azione") is None

    async def controlla_azione(self, autore: discord.abc.User, bersaglio: discord.abc.User) -> str | None:
        return await logica.esito_azione(gif_privacy_repo, autore.id, bersaglio.id, bool(bersaglio.bot))

    async def _niente_gif(self, interaction: discord.Interaction, dopo_defer_pubblico: bool) -> None:
        testo = await testo_per(interaction, "gif_non_trovata")
        if dopo_defer_pubblico:
            await interaction.delete_original_response()
        await interaction.followup.send(testo, ephemeral=True)

    async def manda_azione(
        self, interaction: discord.Interaction, voce: catalogo.Voce, autore: discord.abc.User,
        bersaglio: discord.abc.User, *, con_bottone: bool, dopo_defer_pubblico: bool = False,
    ) -> None:
        """Manda la GIF e la frase; la risposta all'interazione è già stata data (defer o bottone)."""
        gif = await servizio_gif.prendi(voce, await _preferenze_di(autore.id))
        if gif is None:
            await self._niente_gif(interaction, dopo_defer_pubblico)
            return
        lingua = await _lingua_pubblica(interaction)
        testo = logica.frase(voce, lingua, autore.mention, bersaglio.mention)
        vista = RicambiaView(self, voce, autore.id, bersaglio.id, t("gif_ricambia", lingua)) if con_bottone else None
        extra = {"view": vista} if vista else {}
        await interaction.followup.send(
            content=testo, embed=_embed(gif, lingua),
            allowed_mentions=discord.AllowedMentions(users=[discord.Object(id=bersaglio.id)], everyone=False, roles=False),
            **extra,
        )

    @comando_di_gruppo("immagini", nome="reazione", descrizione="Una GIF di reazione: piangi, balli, ridi...", sottogruppo=SOTTOGRUPPI["immagini gif"])
    @app_commands.describe(nome="Quale reazione", testo="Un testo da mettere accanto alla GIF (massimo 200 caratteri)")
    @app_commands.autocomplete(nome=_completa_reazione)
    async def reazione(
        self, interaction: discord.Interaction, nome: app_commands.Range[str, 1, 100],
        testo: Optional[app_commands.Range[str, 1, logica.MAX_TESTO]] = None,
    ) -> None:
        if not await self._modulo_attivo(interaction):
            return
        voce = catalogo.trova("reazione", nome)  # il completamento non è obbligatorio: si riconvalida
        if voce is None:
            await interaction.response.send_message(await testo_per(interaction, "gif_voce_sconosciuta"), ephemeral=True)
            return
        await interaction.response.defer()
        gif = await servizio_gif.prendi(voce, await _preferenze_di(interaction.user.id))
        if gif is None:
            await self._niente_gif(interaction, True)
            return
        lingua = await _lingua_pubblica(interaction)
        frase = logica.frase(voce, lingua, interaction.user.display_name, testo=testo)
        await interaction.followup.send(embed=_embed(gif, lingua, frase), allowed_mentions=NESSUNA_MENZIONE)

    @comando_di_gruppo("immagini", nome="cerca", descrizione="Cerca una GIF con le parole (spento di base: serve una chiave del bot).", sottogruppo=SOTTOGRUPPI["immagini gif"])
    @app_commands.describe(testo="Cosa cercare (massimo 50 caratteri)", tema="Un tema da aggiungere alla ricerca")
    @app_commands.choices(
        tema=[
            app_commands.Choice(name="Anime", value="anime"),
            app_commands.Choice(name="Videogiochi", value="gaming"),
            app_commands.Choice(name="Animali", value="animali"),
            app_commands.Choice(name="Meme", value="meme"),
            app_commands.Choice(name="Cibo", value="cibo"),
        ]
    )
    async def cerca(
        self, interaction: discord.Interaction, testo: app_commands.Range[str, 1, logica.MAX_RICERCA],
        tema: Optional[app_commands.Choice[str]] = None,
    ) -> None:
        if not await self._modulo_attivo(interaction):
            return
        if not await servizi.acceso(interaction.guild.id, servizi.SETTING_GIF_CERCA) or not logica.ricerca_disponibile(
            f.nome for f in servizio_gif.fonti()
        ):
            await interaction.response.send_message(await testo_per(interaction, "gif_cerca_spento"), ephemeral=True)
            return
        voce = logica.voce_di_ricerca(testo, tema.value if tema else None)
        if voce is None:
            await interaction.response.send_message(await testo_per(interaction, "gif_cerca_non_ammessa"), ephemeral=True)
            return
        resta = self._pausa_ricerca(interaction.user.id)
        if resta:
            await interaction.response.send_message(await testo_per(interaction, "immagini_post_aspetta", secondi=resta), ephemeral=True)
            return
        await interaction.response.defer()
        gif = await servizio_gif.prendi(voce)
        if gif is None:
            await self._niente_gif(interaction, True)
            return
        lingua = await _lingua_pubblica(interaction)
        await interaction.followup.send(
            embed=_embed(gif, lingua, t("gif_cerca_frase", lingua, utente=interaction.user.display_name, testo=voce.ricerca)),
            allowed_mentions=NESSUNA_MENZIONE,
        )

    @comando_di_gruppo("immagini", nome="azione", descrizione="Una GIF di azione verso un utente: abbraccio, bacio, schiaffo...", sottogruppo=SOTTOGRUPPI["immagini gif"])
    @app_commands.describe(nome="Quale azione", utente="Verso chi")
    @app_commands.autocomplete(nome=_completa_azione)
    async def azione(
        self, interaction: discord.Interaction, nome: app_commands.Range[str, 1, 100], utente: discord.Member
    ) -> None:
        if not await self._modulo_attivo(interaction):
            return
        voce = catalogo.trova("azione", nome)
        if voce is None:
            await interaction.response.send_message(await testo_per(interaction, "gif_voce_sconosciuta"), ephemeral=True)
            return
        motivo = await self.controlla_azione(interaction.user, utente)
        if motivo:
            await interaction.response.send_message(await testo_per(interaction, motivo), ephemeral=True)
            return
        await interaction.response.defer()
        await self.manda_azione(interaction, voce, interaction.user, utente, con_bottone=True, dopo_defer_pubblico=True)

    @comando_di_gruppo("immagini", nome="preferenze", descrizione="Le tue preferenze per le GIF: genere, personaggi preferiti, anime o no.", sottogruppo=SOTTOGRUPPI["immagini gif"])
    @app_commands.describe(
        genere="Il genere dei personaggi che preferisci", tipo="Anime, non anime o entrambi",
        aggiungi="Un personaggio preferito da aggiungere (massimo 10)", togli="Un personaggio preferito da togliere",
        azzera="Cancella tutte le tue preferenze",
    )
    @app_commands.choices(
        genere=[app_commands.Choice(name=n, value=v) for n, v in (
            ("Qualsiasi", "qualsiasi"), ("Femminile", "femminile"), ("Maschile", "maschile"), ("Neutro", "neutro"))],
        tipo=[app_commands.Choice(name=n, value=v) for n, v in (
            ("Entrambi", "entrambi"), ("Solo anime", "anime"), ("Solo non anime", "non_anime"))],
    )
    @app_commands.autocomplete(aggiungi=_completa_personaggio, togli=_completa_personaggio)
    async def preferenze(
        self, interaction: discord.Interaction, genere: Optional[app_commands.Choice[str]] = None,
        tipo: Optional[app_commands.Choice[str]] = None, aggiungi: Optional[app_commands.Range[str, 1, 100]] = None,
        togli: Optional[app_commands.Range[str, 1, 100]] = None, azzera: bool = False,
    ) -> None:
        # Un diritto della persona: funziona anche con il modulo spento. Risposta sempre nascosta.
        me = interaction.user.id
        if azzera:
            await gif_preferenze_repo.azzera(me)
            await interaction.response.send_message(await testo_per(interaction, "gif_pref_azzerate"), ephemeral=True)
            return
        attuali = await gif_preferenze_repo.leggi(me)
        nuove, avvisi = attuali, []
        if genere is not None:
            nuove = pref_logica.replace(nuove, genere=genere.value)
        if tipo is not None:
            nuove = pref_logica.replace(nuove, tipo=tipo.value)
        if aggiungi is not None:
            nuove, esito = pref_logica.aggiungi_preferito(nuove, aggiungi)
            if esito != "ok":
                avvisi.append(await testo_per(interaction, f"gif_pref_{esito}", massimo=pref_logica.MAX_PREFERITI))
        if togli is not None:
            nuove, tolto = pref_logica.togli_preferito(nuove, togli)
            if not tolto:
                avvisi.append(await testo_per(interaction, "gif_pref_non_in_elenco"))
        if nuove != attuali:
            await gif_preferenze_repo.salva(me, nuove)
        elenco = ", ".join(pref_logica.catalogo()[i].nome for i in nuove.personaggi) or "-"
        testo = await testo_per(
            interaction, "gif_pref_stato", genere=nuove.genere, tipo=nuove.tipo, elenco=elenco,
            numero=len(nuove.personaggi), massimo=pref_logica.MAX_PREFERITI,
        )
        await interaction.response.send_message(
            "\n".join([*avvisi, testo])[:2000], ephemeral=True, allowed_mentions=NESSUNA_MENZIONE
        )

    @comando_di_gruppo("immagini", nome="privacy", descrizione="Scegli chi può farti le azioni con le GIF.", sottogruppo=SOTTOGRUPPI["immagini gif"])
    @app_commands.describe(modo="Cosa vuoi fare", utente="L'utente (solo per bloccare o sbloccare)")
    @app_commands.choices(
        modo=[
            app_commands.Choice(name="Consenti a tutti", value="consenti-tutti"),
            app_commands.Choice(name="Blocca tutti", value="blocca-tutti"),
            app_commands.Choice(name="Blocca un utente", value="blocca-utente"),
            app_commands.Choice(name="Sblocca un utente", value="sblocca-utente"),
            app_commands.Choice(name="Mostra l'elenco", value="elenco"),
        ]
    )
    async def privacy(
        self, interaction: discord.Interaction, modo: app_commands.Choice[str], utente: Optional[discord.User] = None
    ) -> None:
        # Un diritto della persona: funziona anche con il modulo spento. Risposta sempre nascosta.
        me = interaction.user.id
        scelta = modo.value
        if scelta in ("consenti-tutti", "blocca-tutti"):
            tutti = scelta == "blocca-tutti"
            await gif_privacy_repo.imposta_blocca_tutti(me, tutti)
            chiave = "gif_privacy_tutti_no" if tutti else "gif_privacy_tutti_ok"
            await interaction.response.send_message(await testo_per(interaction, chiave), ephemeral=True)
            return
        if scelta == "elenco":
            ids = await gif_privacy_repo.elenco(me)
            stato = await testo_per(
                interaction, "gif_stato_bloccate" if await gif_privacy_repo.blocca_tutti(me) else "gif_stato_consentite"
            )
            if ids:
                testo = await testo_per(
                    interaction, "gif_privacy_elenco", numero=len(ids), massimo=MAX_BLOCCHI, stato=stato,
                    elenco="\n".join(f"<@{i}>" for i in ids),
                )
            else:
                testo = await testo_per(interaction, "gif_privacy_elenco_vuoto", stato=stato)
            embed = discord.Embed(title=await testo_per(interaction, "gif_privacy_titolo"), description=testo[:4000])
            await interaction.response.send_message(embed=embed, ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)
            return
        if utente is None:
            await interaction.response.send_message(await testo_per(interaction, "gif_privacy_serve_utente"), ephemeral=True)
            return
        if utente.id == me:
            await interaction.response.send_message(await testo_per(interaction, "gif_te_stesso"), ephemeral=True)
            return
        nome = utente.mention
        if scelta == "blocca-utente":
            esito = await gif_privacy_repo.blocca(me, utente.id)
            chiave = {"ok": "gif_privacy_bloccato", "gia": "gif_privacy_gia", "tetto": "gif_privacy_tetto"}[esito]
        else:
            chiave = "gif_privacy_sbloccato" if await gif_privacy_repo.sblocca(me, utente.id) else "gif_privacy_non_bloccato"
        await interaction.response.send_message(
            await testo_per(interaction, chiave, utente=nome, massimo=MAX_BLOCCHI),
            ephemeral=True, allowed_mentions=NESSUNA_MENZIONE,
        )


async def _lingua_pubblica(interaction: discord.Interaction) -> str:
    from core.i18n import lingua_interazione

    return await lingua_interazione(interaction, pubblica=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(GifCog(bot))
