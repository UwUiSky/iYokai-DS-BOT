"""
cogs/user_app/desktop.py
========================
Il collegamento di iYokai Desktop dall'app (SPEC D.1, D.5): `/desktop collega` con il codice breve mostrato dal
programma (con conferma) collega un dispositivo; senza codice crea un token da incollare a mano (si vede solo nella
risposta privata che lo crea). `dispositivi` elenca e scollega, `staff` accende o spegne l'ambito staff di un dispositivo
(con conferma), `scollega` toglie tutto, `avvisi` e `parole` scelgono gli avvisi, `stato` riassume. Si carica solo sul
client dell'app (core/app/user_app_bot.py).
Funzioni coperte: SPEC D.1, D.5 (#108)
Dipende da: core/app/desktop_logic.py, core/app/desktop_dispositivi.py, core/repositories/desktop_repo.py
"""

from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

from core import desktop_logic as logica
from core.desktop_dispositivi import avvisa_nuovo_dispositivo
from core.desktop_logic import MAX_PAROLE, ErroreDesktop, impronta, normalizza_parole, nuovo_token
from core.i18n import lingua_interazione, t, testo_per
from core.repositories.desktop_repo import desktop_repo
from core.ui_base import BaseView
from core.user_app_bot import e_istanza_app
from core.web_panel_logic import LimiteFrequenza

TEMPO_VISTA = 120.0  # secondi: poi i bottoni non rispondono più

INSTALLAZIONE = app_commands.AppInstallationType(guild=False, user=True)
OVUNQUE = app_commands.AppCommandContext(guild=True, dm_channel=True, private_channel=True)


NOMI_PIATTAFORMA = {"windows": "Windows", "android": "Android"}


async def _testo_troppi(utente_id: int, lingua: str, piattaforma: str = logica.PIATTAFORMA_PREDEFINITA) -> str:
    """D179: il tetto di quella piattaforma è pieno. Dice quali dispositivi ci sono e come toglierne uno (Discord e programma)."""
    righe = await desktop_repo.dispositivi(utente_id, piattaforma)
    elenco = "\n".join(f"• **{r['nome']}**" for r in righe)
    return t("app_desktop_troppi_dispositivi", lingua, massimo=len(righe), piattaforma=NOMI_PIATTAFORMA[piattaforma], elenco=elenco)[:1900]


_LIMITE_CODICI = LimiteFrequenza(5, 60)  # codici scritti per persona al minuto: il codice breve non si indovina a tentativi


class _Conferma(BaseView):
    """Conferma o annulla, solo per chi ha lanciato il comando. `alla_conferma(interaction)` fa il lavoro e risponde."""

    def __init__(self, utente_id: int, lingua: str, alla_conferma, chiave_annullato: str) -> None:
        super().__init__(timeout=TEMPO_VISTA)
        self.utente_id, self.lingua, self._alla_conferma, self._annullato = utente_id, lingua, alla_conferma, chiave_annullato
        conferma = discord.ui.Button(label=t("app_desktop_conferma", lingua)[:80], style=discord.ButtonStyle.danger)
        annulla = discord.ui.Button(label=t("app_desktop_annulla", lingua)[:80], style=discord.ButtonStyle.secondary)
        conferma.callback, annulla.callback = self._conferma, self._annulla
        self.add_item(conferma)
        self.add_item(annulla)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):  # blacklist (SEC-10)
            return False
        if interaction.user.id == self.utente_id:
            return True
        await interaction.response.send_message(t("app_desktop_non_tuo", self.lingua), ephemeral=True)
        return False

    async def _conferma(self, interaction: discord.Interaction) -> None:
        self.stop()
        await self._alla_conferma(interaction)

    async def _annulla(self, interaction: discord.Interaction) -> None:
        self.stop()
        await interaction.response.edit_message(content=t(self._annullato, self.lingua), view=None)


class _Dispositivi(BaseView):
    """L'elenco dei dispositivi con un menu per scollegarne uno. Al massimo 25 voci (un menu non ne ha di più)."""

    def __init__(self, utente_id: int, lingua: str, righe) -> None:
        super().__init__(timeout=TEMPO_VISTA)
        self.utente_id, self.lingua = utente_id, lingua
        if righe:
            menu = discord.ui.Select(
                placeholder=t("app_desktop_revoca_segnaposto", lingua)[:150],
                options=[discord.SelectOption(label=r["nome"][:100], value=str(r["id"])) for r in righe[:25]],
            )
            menu.callback = self._revoca
            self.add_item(menu)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):  # blacklist (SEC-10)
            return False
        if interaction.user.id == self.utente_id:
            return True
        await interaction.response.send_message(t("app_desktop_non_tuo", self.lingua), ephemeral=True)
        return False

    async def _revoca(self, interaction: discord.Interaction) -> None:
        scelto = int(interaction.data["values"][0])
        nome = next((r["nome"] for r in await desktop_repo.dispositivi(self.utente_id) if r["id"] == scelto), None)
        fatto = nome is not None and await desktop_repo.revoca_dispositivo(self.utente_id, scelto)
        intro = t("app_desktop_revocato", self.lingua, nome=nome) if fatto else t("app_desktop_dispositivo_sconosciuto", self.lingua)
        testo, vista = await _elenco(self.utente_id, self.lingua)
        await interaction.response.edit_message(content=f"{intro}\n\n{testo}", view=vista)


async def _elenco(utente_id: int, lingua: str) -> tuple[str, discord.ui.View | None]:
    """Il testo dell'elenco dei dispositivi e il menu per scollegarli (None se non ce ne sono)."""
    righe = await desktop_repo.dispositivi(utente_id)
    if not righe:
        return t("app_desktop_dispositivi_vuoto", lingua), None
    linee = [t("app_desktop_dispositivi_intro", lingua, massimo=logica.MAX_DISPOSITIVI)]
    for r in righe:
        ambiti = ", ".join(t(f"app_desktop_ambito_{a}", lingua) for a in r["ambiti"])
        uso = f"<t:{int(r['last_used_at'].timestamp())}:R>" if r["last_used_at"] else t("app_desktop_mai_usato", lingua)
        linee.append(t("app_desktop_dispositivo_riga", lingua, nome=r["nome"], piattaforma=NOMI_PIATTAFORMA[r["piattaforma"]], ambiti=ambiti, uso=uso))
    return "\n".join(linee), _Dispositivi(utente_id, lingua, righe)


class DesktopCog(commands.Cog):
    desktop = app_commands.Group(
        name="desktop", description="Collega il programma iYokai Desktop e scegli gli avvisi.",
        allowed_installs=INSTALLAZIONE, allowed_contexts=OVUNQUE,
    )

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @desktop.command(name="collega", description="Collega iYokai Desktop: scrivi il codice breve che mostra il programma.")
    @app_commands.describe(
        codice="Il codice breve mostrato dal programma (ABC-DEF); vuoto: crea un codice lungo da incollare a mano",
        nome="Solo senza codice: il nome del dispositivo (predefinito: Programma)",
    )
    async def collega(
        self, interaction: discord.Interaction, codice: app_commands.Range[str, 0, 12] = "",
        nome: app_commands.Range[str, 0, 40] = "",
    ) -> None:
        if codice.strip():
            await self._collega_con_codice(interaction, codice)
            return
        nome_dispositivo = logica.nome_dispositivo(nome) if nome.strip() else logica.NOME_PREDEFINITO
        if nome_dispositivo is None:
            await interaction.response.send_message(await testo_per(interaction, "app_desktop_nome_non_valido"), ephemeral=True)
            return
        token = nuovo_token()
        if await desktop_repo.imposta_token(interaction.user.id, impronta(token), nome_dispositivo) is None:
            await interaction.response.send_message(
                await _testo_troppi(interaction.user.id, await lingua_interazione(interaction)),
                ephemeral=True, allowed_mentions=discord.AllowedMentions.none(),
            )
            return
        await interaction.response.send_message(
            await testo_per(interaction, "app_desktop_collegato", token=token, nome=nome_dispositivo), ephemeral=True
        )
        await avvisa_nuovo_dispositivo(self.bot, interaction.user.id, nome_dispositivo)

    async def _collega_con_codice(self, interaction: discord.Interaction, codice: str) -> None:
        """Il codice breve: si controlla, si mostra il nome del dispositivo e si collega solo dopo la conferma."""
        lingua = await lingua_interazione(interaction)
        utente = interaction.user.id
        normalizzato = logica.normalizza_codice(codice)
        if not _LIMITE_CODICI.consenti(str(utente)):
            await interaction.response.send_message(t("app_desktop_codice_troppi_tentativi", lingua), ephemeral=True)
            return
        accoppiamento = await desktop_repo.nome_dell_accoppiamento(logica.impronta_codice(normalizzato)) if normalizzato else None
        nome = piattaforma = None
        if accoppiamento is not None:
            nome, piattaforma = accoppiamento
        if nome is None:
            await interaction.response.send_message(t("app_desktop_codice_non_valido", lingua), ephemeral=True)
            return

        async def conferma(i: discord.Interaction) -> None:
            esito, nome_vero, _ = await desktop_repo.completa_accoppiamento(utente, logica.impronta_codice(normalizzato))
            if esito == "ok":
                await i.response.edit_message(content=t("app_desktop_collega_ok", lingua, nome=nome_vero), view=None)
            elif esito == "troppi":
                await i.response.edit_message(
                    content=await _testo_troppi(utente, lingua, piattaforma), view=None, allowed_mentions=discord.AllowedMentions.none()
                )
            else:
                await i.response.edit_message(content=t("app_desktop_codice_non_valido", lingua), view=None)

        vista = _Conferma(utente, lingua, conferma, "app_desktop_collega_annullato")
        await interaction.response.send_message(t("app_desktop_collega_chiede", lingua, nome=nome), view=vista, ephemeral=True)

    @desktop.command(name="dispositivi", description="I dispositivi collegati a iYokai Desktop: guardali e scollegali.")
    async def dispositivi(self, interaction: discord.Interaction) -> None:
        lingua = await lingua_interazione(interaction)
        testo, vista = await _elenco(interaction.user.id, lingua)
        await interaction.response.send_message(testo, view=vista or discord.utils.MISSING, ephemeral=True)

    @desktop.command(name="staff", description="Dai o togli a un dispositivo il permesso di agire sui server dove sei staff.")
    @app_commands.describe(dispositivo="Il dispositivo", acceso="Sì: può agire (con conferma); no: solo i tuoi avvisi")
    async def staff(self, interaction: discord.Interaction, dispositivo: str, acceso: bool) -> None:
        lingua = await lingua_interazione(interaction)
        utente = interaction.user.id
        scelto = next((r for r in await desktop_repo.dispositivi(utente) if str(r["id"]) == dispositivo), None)
        if scelto is None:
            await interaction.response.send_message(t("app_desktop_dispositivo_sconosciuto", lingua), ephemeral=True)
            return
        ambiti = (logica.AMBITO_BASE, logica.AMBITO_STAFF) if acceso else (logica.AMBITO_BASE,)

        async def applica() -> str:
            fatto = await desktop_repo.imposta_ambiti(utente, scelto["id"], ambiti)
            chiave = ("app_desktop_staff_acceso" if acceso else "app_desktop_staff_spento") if fatto else "app_desktop_dispositivo_sconosciuto"
            return t(chiave, lingua, nome=scelto["nome"])

        if not acceso:  # togliere un permesso non ha bisogno di conferma
            await interaction.response.send_message(await applica(), ephemeral=True)
            return

        async def conferma(i: discord.Interaction) -> None:
            await i.response.edit_message(content=await applica(), view=None)

        vista = _Conferma(utente, lingua, conferma, "app_desktop_staff_annullato")
        await interaction.response.send_message(t("app_desktop_staff_chiede", lingua, nome=scelto["nome"]), view=vista, ephemeral=True)

    @staff.autocomplete("dispositivo")
    async def _scegli_dispositivo(self, interaction: discord.Interaction, corrente: str) -> list[app_commands.Choice[str]]:
        righe = await desktop_repo.dispositivi(interaction.user.id)
        return [
            app_commands.Choice(name=r["nome"][:100], value=str(r["id"])) for r in righe if corrente.lower() in r["nome"].lower()
        ][:25]

    @desktop.command(name="scollega", description="Revoca il codice: il programma non entra più.")
    async def scollega(self, interaction: discord.Interaction) -> None:
        chiave = "app_desktop_scollegato" if await desktop_repo.revoca_token(interaction.user.id) else "app_desktop_non_collegato"
        await interaction.response.send_message(await testo_per(interaction, chiave), ephemeral=True)

    @desktop.command(name="avvisi", description="Accendi o spegni gli avvisi per menzioni e risposte sul programma.")
    @app_commands.describe(acceso="Sì: ti avviso; no: non salvo più nulla")
    async def avvisi(self, interaction: discord.Interaction, acceso: bool) -> None:
        await desktop_repo.imposta_menzioni(interaction.user.id, acceso)
        await interaction.response.send_message(
            await testo_per(interaction, "app_desktop_avvisi_accesi" if acceso else "app_desktop_avvisi_spenti"), ephemeral=True
        )

    @desktop.command(name="parole", description="Le parole chiave che ti avvisano (separate da virgole; vuoto le toglie).")
    @app_commands.describe(parole=f"Fino a {MAX_PAROLE} parole, da 2 a 30 lettere")
    async def parole(self, interaction: discord.Interaction, parole: app_commands.Range[str, 0, 400] = "") -> None:
        try:
            elenco = normalizza_parole(parole)
        except ErroreDesktop as errore:
            await interaction.response.send_message(await testo_per(interaction, errore.chiave, massimo=MAX_PAROLE), ephemeral=True)
            return
        await desktop_repo.imposta_parole(interaction.user.id, elenco)
        chiave = "app_desktop_parole_salvate" if elenco else "app_desktop_parole_tolte"
        await interaction.response.send_message(
            await testo_per(interaction, chiave, parole=", ".join(elenco)), ephemeral=True
        )

    @desktop.command(name="stato", description="Come è collegato iYokai Desktop e quali avvisi hai.")
    async def stato(self, interaction: discord.Interaction) -> None:
        pref = await desktop_repo.preferenze(interaction.user.id)
        lingua = await lingua_interazione(interaction)
        righe = [
            t("app_desktop_stato_collegato" if await desktop_repo.collegato(interaction.user.id) else "app_desktop_stato_non_collegato", lingua),
            t("app_desktop_stato_dispositivi", lingua, numero=len(await desktop_repo.dispositivi(interaction.user.id))),
            t("app_desktop_stato_avvisi_si" if pref.menzioni else "app_desktop_stato_avvisi_no", lingua),
            t("app_desktop_stato_parole", lingua, parole=", ".join(pref.parole) or "-"),
        ]
        await interaction.response.send_message("\n".join(righe), ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    """Solo sul client dell'app: il bot principale non riceve questi comandi."""
    if e_istanza_app(bot):
        await bot.add_cog(DesktopCog(bot))
