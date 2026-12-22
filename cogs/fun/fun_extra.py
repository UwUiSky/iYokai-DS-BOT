"""
cogs/fun/fun_extra.py
=====================
Voci piccole di /fun (#131, FUN-023..048, 058..064): scegli, numero, testo
in stili, contenuti a caso, scherzi verso un utente, effetti sull'avatar.
Tutto SFW, nessuna rete. Sotto il gruppo esistente /fun (6 figli nuovi).
Funzioni coperte: SPEC §16 (16.1, 16.2, 16.8).
"""

from __future__ import annotations

import random

import discord
from discord import app_commands
from discord.ext import commands

from cogs.fun.entertainment import MODULE_FUN, EntertainmentCog
from core import fun_extra_logic as logica
from core import fun_piccoli_logic as piccoli
from core import image_effects_logic as effetti
from core.testo_pubblicato import testo_ammesso, testo_ripubblicato
from core.ui_base import BaseView
from core.command_groups import CogConGruppi, comando_di_gruppo
from core.database import db
from core.i18n import testo_per
from core.repositories.gif_privacy_repo import gif_privacy_repo

NESSUNA_MENZIONE = discord.AllowedMentions.none()

_CASUALI = {
    "preferiresti": ("🤔", logica.preferiresti),
    "argomento": ("💭", logica.argomento),
    "consiglio": ("💡", logica.consiglio),
    "oggetto-magico": ("✨", logica.oggetto_magico),
}
_EFFETTI = {
    "arcobaleno": ("arcobaleno.png", effetti.effetto_arcobaleno, False),
    "rip": ("rip.png", effetti.effetto_rip, True),
    "ricercato": ("ricercato.png", effetti.effetto_ricercato, True),
    "triggered": ("triggered.gif", effetti.effetto_triggered, False),
    "pingato": ("pingato.png", effetti.effetto_pingato, True),
    "specchio": ("specchio.png", effetti.effetto_specchio, False),
    "seppia": ("seppia.png", effetti.effetto_seppia, False),
    "pixel": ("pixel.png", effetti.effetto_pixel, False),
    "cornice": ("cornice.png", effetti.effetto_cornice, False),
    "vignetta": ("vignetta.png", effetti.effetto_vignetta, False),
    "neon": ("neon.png", effetti.effetto_neon, False),
}


async def _completa_gioco(interaction: discord.Interaction, digitato: str) -> list[app_commands.Choice[str]]:
    """Solo dati locali: il completamento ha 3 secondi e non vincola il valore."""
    return [app_commands.Choice(name=n, value=v) for n, v in piccoli.suggerisci_giochi(digitato)]


class PreferireView(BaseView):
    """FUN-027: due bottoni con il conteggio dei voti; ognuno ha un voto (cambiabile); i bot non votano; si chiude dopo 10 minuti."""

    def __init__(self, a: str, b: str) -> None:
        super().__init__(timeout=600)
        self.voci = {0: a, 1: b}
        self.voti: dict[int, int] = {}
        for n in (0, 1):
            bottone = discord.ui.Button(label=f"{n + 1}: {self.voci[n]}"[:80], style=discord.ButtonStyle.primary if n == 0 else discord.ButtonStyle.secondary)
            bottone.callback = self._vota(n)
            self.add_item(bottone)

    def conteggio(self) -> tuple[int, int]:
        return sum(1 for v in self.voti.values() if v == 0), sum(1 for v in self.voti.values() if v == 1)

    def testo(self) -> str:
        a, b = self.conteggio()
        return f"🤔 Preferiresti…\n**1** {self.voci[0]} — {a} voti\n**2** {self.voci[1]} — {b} voti"

    def _vota(self, n: int):
        async def _cb(interaction: discord.Interaction) -> None:
            if interaction.user.bot or len(self.voti) >= 5000 and interaction.user.id not in self.voti:
                await interaction.response.send_message("…", ephemeral=True)
                return
            self.voti[interaction.user.id] = n  # un voto per persona, cambiabile
            await interaction.response.edit_message(content=self.testo(), view=self, allowed_mentions=NESSUNA_MENZIONE)
        return _cb


class FunExtraCog(CogConGruppi, commands.Cog):
    # Stessi controlli e stesso percorso immagini di EntertainmentCog.
    _allegato_accettabile = EntertainmentCog._allegato_accettabile
    _scarica_immagine = EntertainmentCog._scarica_immagine
    _rispondi_con_immagine = EntertainmentCog._rispondi_con_immagine

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._rng = random.SystemRandom()

    async def _modulo_attivo(self, interaction: discord.Interaction) -> bool:
        if interaction.guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return False
        if not await db.is_module_active_for_guild(interaction.guild.id, MODULE_FUN):
            await interaction.response.send_message(
                await testo_per(interaction, "ping_questo_modulo_non_attivo_su"),
                ephemeral=True,
            )
            return False
        return True

    async def _scrivi(self, interaction: discord.Interaction, testo: str, **kw) -> None:
        await interaction.response.send_message(
            testo[: logica.MAX_MESSAGGIO], allowed_mentions=NESSUNA_MENZIONE, **kw
        )

    @comando_di_gruppo("fun", nome="scegli", descrizione="Scelgo a caso tra le opzioni che scrivi.")
    @app_commands.describe(opzioni="Opzioni separate da virgola (da 2 a 20)")
    async def scegli(self, interaction: discord.Interaction, opzioni: app_commands.Range[str, 3, 500]) -> None:
        if not await self._modulo_attivo(interaction):
            return
        if (opzioni := await testo_ammesso(interaction, opzioni)) is None:
            return
        esito = logica.scegli_tra(opzioni, self._rng)
        if esito.errore:
            await self._scrivi(interaction, esito.errore, ephemeral=True)
            return
        await self._scrivi(interaction, f"🎯 Scelgo: **{esito.scelta}**")

    @comando_di_gruppo("fun", nome="numero", descrizione="Un numero a caso in un intervallo.")
    @app_commands.describe(minimo="Estremo più basso", massimo="Estremo più alto")
    async def numero(
        self,
        interaction: discord.Interaction,
        minimo: app_commands.Range[int, -1_000_000, 1_000_000] = 1,
        massimo: app_commands.Range[int, -1_000_000, 1_000_000] = 100,
    ) -> None:
        if not await self._modulo_attivo(interaction):
            return
        valore = logica.numero_casuale(minimo, massimo, self._rng)
        if valore is None:
            await self._scrivi(interaction, "Il minimo non può superare il massimo.", ephemeral=True)
            return
        await self._scrivi(interaction, f"🔢 Da {minimo} a {massimo}: **{valore}**")

    @comando_di_gruppo("fun", nome="testo", descrizione="Scrivi un testo in uno stile speciale.")
    @app_commands.describe(
        stile="Come trasformare il testo", testo="Il testo (massimo 500 caratteri)",
        separatore="Solo per lo stile Separato: carattere o emoji tra le parole",
    )
    @app_commands.choices(
        stile=[app_commands.Choice(name=n.replace("-", " ").capitalize(), value=n) for n in logica.STILI_TESTO]
    )
    async def testo(
        self,
        interaction: discord.Interaction,
        stile: app_commands.Choice[str],
        testo: app_commands.Range[str, 1, 500],
        separatore: app_commands.Range[str, 1, 10] = " ",
    ) -> None:
        if not await self._modulo_attivo(interaction):
            return
        # Si guarda anche il risultato: un link scritto al contrario torna dritto con lo stile «rovesciato».
        nuovo = logica.trasforma_testo(stile.value, testo, separatore)
        if await testo_ammesso(interaction, f"{testo}\n{nuovo}") is not None:
            await self._scrivi(interaction, await testo_ripubblicato(nuovo) or "\u200b")

    @comando_di_gruppo("fun", nome="casuale", descrizione="Preferiresti, argomento, consiglio, oggetto magico, classe.")
    @app_commands.describe(
        tipo="Cosa vuoi",
        ruolo="Solo per «Membro a caso»: pesca tra chi ha questo ruolo",
        gioco="Solo per «Classe di un gioco»: quale gioco",
    )
    @app_commands.autocomplete(gioco=_completa_gioco)
    @app_commands.choices(
        tipo=[
            app_commands.Choice(name="Preferiresti…?", value="preferiresti"),
            app_commands.Choice(name="Argomento di conversazione", value="argomento"),
            app_commands.Choice(name="Consiglio", value="consiglio"),
            app_commands.Choice(name="Oggetto magico", value="oggetto-magico"),
            app_commands.Choice(name="Membro a caso", value="membro"),
            app_commands.Choice(name="Classe di un gioco", value="classe"),
        ]
    )
    async def casuale(
        self,
        interaction: discord.Interaction,
        tipo: app_commands.Choice[str],
        ruolo: discord.Role | None = None,
        gioco: app_commands.Range[str, 1, 100] | None = None,
    ) -> None:
        if not await self._modulo_attivo(interaction):
            return
        if tipo.value == "classe":
            classe = piccoli.classe_a_caso(gioco or "", self._rng)
            if classe is None:
                await interaction.response.send_message(
                    await testo_per(interaction, "fun_classe_scegli_gioco"), ephemeral=True
                )
                return
            await self._scrivi(interaction, f"🎮 **{piccoli.GIOCHI_CLASSI[gioco]['nome']}**: {classe}")
            return
        if tipo.value == "membro":
            # Solo membri veri (niente bot). Il nome compare come menzione ma `allowed_mentions` vuoto: nessun ping.
            candidati = [m for m in (ruolo.members if ruolo else interaction.guild.members) if not m.bot]
            if not candidati:
                await interaction.response.send_message(
                    await testo_per(interaction, "fun_membro_nessuno"), ephemeral=True
                )
                return
            await self._scrivi(interaction, f"🎲 <@{self._rng.choice(candidati).id}>")
            return
        if tipo.value == "preferiresti":  # FUN-027: due bottoni con il conteggio
            a, b = self._rng.choice(logica.PREFERIRESTI)
            vista = PreferireView(a, b)
            await interaction.response.send_message(vista.testo(), view=vista, allowed_mentions=NESSUNA_MENZIONE)
            return
        emoji, genera = _CASUALI[tipo.value]
        await self._scrivi(interaction, f"{emoji} {genera(self._rng)}")

    @comando_di_gruppo("fun", nome="scherzo", descrizione="Uno scherzo innocuo verso un utente.")
    @app_commands.describe(
        tipo="Che scherzo", utente="Chi riceve lo scherzo",
        testo="Per Google e Tutto in spoiler: il testo (massimo 100 caratteri)",
    )
    @app_commands.choices(
        tipo=[
            app_commands.Choice(name="Lancia un oggetto", value="lancia"),
            app_commands.Choice(name="Presa in giro", value="presa-in-giro"),
            app_commands.Choice(name="Cercalo su Google", value="google"),
            app_commands.Choice(name="Tutto in spoiler", value="spoiler"),
            app_commands.Choice(name="Barra di caricamento", value="caricamento"),
            app_commands.Choice(name="Brindisi", value="brindisi"),
        ]
    )
    async def scherzo(
        self,
        interaction: discord.Interaction,
        tipo: app_commands.Choice[str],
        utente: discord.Member,
        testo: app_commands.Range[str, 1, 100] | None = None,
    ) -> None:
        if not await self._modulo_attivo(interaction):
            return
        if await gif_privacy_repo.e_bloccato(utente.id, interaction.user.id):  # FUN-031/032/037: rispetta il blocco personale (FUN-137)
            await self._scrivi(interaction, await testo_per(interaction, "gif_bloccata"), ephemeral=True)
            return
        if tipo.value == "spoiler":
            if not testo:
                await self._scrivi(interaction, await testo_per(interaction, "fun_scherzo_serve_testo"), ephemeral=True)
                return
            if (testo := await testo_ammesso(interaction, testo)) is None:
                return
            frase = f"🤫 {utente.mention} {logica.tutto_in_spoiler(testo)}"
        elif tipo.value == "caricamento":
            frase = await testo_per(
                interaction, "fun_scherzo_caricamento", pubblica=True, utente=utente.mention, barra=logica.barra_caricamento()
            )
        elif tipo.value == "brindisi":
            frase = await testo_per(
                interaction, "fun_scherzo_brindisi", pubblica=True, autore=interaction.user.mention, utente=utente.mention,
                frase=logica.brindisi(self._rng),
            )
        elif tipo.value == "google":
            if not testo:
                await self._scrivi(interaction, "Scrivi cosa cercare nel campo `testo`.", ephemeral=True)
                return
            frase = f"🔎 {utente.mention}, forse ti serve questo: <{logica.google_link(testo)}>"
        elif tipo.value == "lancia":
            frase = f"🎯 {interaction.user.mention} lancia {logica.lancia_oggetto(self._rng)} a {utente.mention}!"
        else:
            frase = f"😏 {logica.presa_in_giro(self._rng, utente.mention)}"
        await self._scrivi(interaction, frase)

    @comando_di_gruppo("immagini", nome="effetto", descrizione="Effetto sull'avatar: arcobaleno, R.I.P., ricercato, pingato, sepia, neon...")
    @app_commands.describe(
        tipo="Che effetto", image="Immagine (facoltativa: senza, usa l'avatar)",
        utente="Usa l'avatar di questo utente", nome="Nome sul manifesto o sulla lapide (massimo 40)",
    )
    @app_commands.choices(
        tipo=[
            app_commands.Choice(name="Arcobaleno", value="arcobaleno"),
            app_commands.Choice(name="Lapide R.I.P.", value="rip"),
            app_commands.Choice(name="Ricercato", value="ricercato"),
            app_commands.Choice(name="Triggered (GIF)", value="triggered"),
            app_commands.Choice(name="Pingato tutti", value="pingato"),
            app_commands.Choice(name="Specchio", value="specchio"),
            app_commands.Choice(name="Seppia", value="seppia"),
            app_commands.Choice(name="Pixel art", value="pixel"),
            app_commands.Choice(name="Cornice", value="cornice"),
            app_commands.Choice(name="Vignetta", value="vignetta"),
            app_commands.Choice(name="Neon", value="neon"),
        ]
    )
    async def effetto(
        self,
        interaction: discord.Interaction,
        tipo: app_commands.Choice[str],
        image: discord.Attachment | None = None,
        utente: discord.Member | None = None,
        nome: app_commands.Range[str, 1, effetti.MAX_NOME] | None = None,
    ) -> None:
        if not await self._modulo_attivo(interaction):
            return
        nome_file, funzione, vuole_nome = _EFFETTI[tipo.value]
        argomenti = ()
        if vuole_nome:
            argomenti = (nome or (utente or interaction.user).display_name,)
        await self._rispondi_con_immagine(interaction, image, utente, nome_file, funzione, *argomenti)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(FunExtraCog(bot))
