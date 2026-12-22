"""
cogs/utility/owner_premium.py
=============================
Comandi riservati al proprietario del bot: premium dei moduli (accendere, spegnere, whitelist, abbonamenti e codici),
blacklist, eval e shell, memoria, annunci, estensioni (carica, scarica, ricarica e aggiornamento a caldo da GitHub o da
file, #141). Il controllo di identità è il primo di ogni comando.
Funzioni coperte: SPEC §3 (NF-22), §17 (§17.11 aggiornamento a caldo)
Dipende da: core/abbonamenti/premium_code_service.py, core/base/hot_patch.py
"""

from __future__ import annotations

import asyncio
import contextlib
import io
import os
import signal
import subprocess
import sys
import traceback

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands

from cogs.utility._owner_pagine import invia_a_pagine
from core.allegati_cancello import leggi_allegato
from core import bot_info, hot_patch
from core import chiave_soccorso as chiave_soccorso_logic
from core.blacklist_exit import esci_dettaglio
from core.command_groups import CogConGruppi, comando_di_gruppo
from core import piani
from core.piani_comandi import AZIONI_OWNER, esegui_owner
from core.premium_posti_service import MAX_POSTI, concedi_posti
from core.config import config
from core.i18n import testo_per
from core.database import db
from core.eval_shell_logic import truncate_output
from core.premium_flags import applica_cambio_premium
from core.premium import PremiumModule, get_guild_premium_breakdown, registry
from core.premium_code_service import GIORNI_PERMANENTE, TUTTI_I_MODULI, applica_sblocco, crea_codice
from core.premium_status_logic import format_guild_status_line, format_whitelist_entry
from core.repositories.eval_shell_log_repo import eval_shell_log_repo
from core.repositories.hot_patch_log_repo import hot_patch_log_repo
from core.repositories.module_subscription_repo import module_subscription_repo
from core.ui_base import BaseView
from core import owner_totp
from core.owner_totp import CodiceTotp

# SPEC.md §3.1: "pagamento mensile|annuale per modulo" — durata in
# giorni per ciascuna scelta. Nessun gateway di pagamento reale
# integrato (vedi module_subscription_repo.py): il pagamento avviene
# fuori dal bot, l'owner concede l'abbonamento a mano dopo averlo
# incassato.
SUBSCRIPTION_DURATION_DAYS = {"monthly": 30, "yearly": 365, "permanent": GIORNI_PERMANENTE}


def _is_owner(interaction: discord.Interaction) -> bool:
    return interaction.user.id == config.OWNER_ID


SHELL_TIMEOUT_SECONDS = 30
# BUG-23: dopo aver ucciso il comando andato in timeout, quanto si
# aspetta al massimo che il processo risulti davvero terminato.
SHELL_KILL_WAIT_SECONDS = 5

SU_WINDOWS = sys.platform == "win32"


def _opzioni_nuovo_gruppo() -> dict:
    """
    Opzioni di avvio per /owner system shell: il comando parte in un gruppo
    di processi suo, così al timeout si può uccidere tutto l'albero
    (la shell E i comandi che ha lanciato), non solo la shell.
    """
    if SU_WINDOWS:
        return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}


async def _uccidi_albero(pid: int) -> None:
    """Uccide il processo `pid` e tutti i suoi discendenti."""
    if SU_WINDOWS:
        taskkill = await asyncio.create_subprocess_exec(
            "taskkill", "/T", "/F", "/PID", str(pid),
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        await taskkill.wait()
        return
    try:
        # Con start_new_session=True il pid della shell è anche l'id
        # del suo gruppo di processi.
        os.killpg(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass  # già terminato tutto da solo

# SEC-13/D7: messaggio identico per i tre comandi che ENABLE_EVAL
# può spegnere (eval, shell, cog-load) — eseguono tutti codice
# arbitrario sulla macchina che ospita il bot.
_EVAL_DISABLED_MESSAGE = (
    "Questo comando è disattivato su questa istanza "
    "(ENABLE_EVAL=false). Un amministratore del bot può riattivarlo "
    "nel file .env."
)


async def _reply_if_eval_disabled(interaction: discord.Interaction) -> bool:
    """
    True (e già risposto) se ENABLE_EVAL è spento — il chiamante deve
    fermarsi subito dopo. Va chiamato DOPO _is_owner: un comando
    disattivato non deve rivelare a un non-owner se lo è o meno.
    """
    if config.ENABLE_EVAL:
        return False
    await interaction.response.send_message(_EVAL_DISABLED_MESSAGE, ephemeral=True)
    return True


async def _richiedi_secondo_fattore(interaction: discord.Interaction, codice: str | None) -> bool:
    """Il codice TOTP dei comandi dell'owner (core/comandi/owner_totp.py): False = ha già risposto, ci si ferma."""
    return await owner_totp.richiedi(interaction, codice)


# LIM-22: una tendina tiene 25 voci. Il pannello mostra 25 moduli per pagina.
MODULI_PER_PAGINA_PANNELLO = 25


def _build_premium_panel_embed(
    modules: list[PremiumModule], pagina: int = 0, pagine: int = 1
) -> discord.Embed:
    descrizione = "Scegli un modulo dal menu qui sotto per cambiarne lo stato."
    if pagine > 1:
        descrizione += f"\nPagina {pagina + 1}/{pagine}."
    embed = discord.Embed(
        title="⚙️ Pannello moduli Premium",
        description=descrizione,
        color=discord.Color.blurple(),
    )
    for modulo in modules[:MODULI_PER_PAGINA_PANNELLO]:
        stato = "🟢 PREMIUM ATTIVO" if modulo.is_premium_active else "⚪ gratuito"
        embed.add_field(
            name=modulo.display_name[:100],
            value=f"`{modulo.name}` — {stato}"[:1024],
            inline=False,
        )
    return embed


class _PremiumConfirmView(BaseView):
    """
    Secondo step della conferma (SPEC.md §17.10: "conferma a due
    step"). Il primo step è la selezione del modulo nel menu
    (_PremiumPanelView); questo è il vero e proprio "sei sicuro?"
    prima di applicare un cambio che vale per TUTTI i server insieme
    — lo stesso motivo per cui /owner premium toggle esiste già come
    comando esplicito e non come side-effect di qualcos'altro.
    """

    def __init__(self, cog: "OwnerPremiumCog", module: PremiumModule, nuovo_stato: bool) -> None:
        super().__init__(timeout=60)
        self.cog = cog
        self.module = module
        self.nuovo_stato = nuovo_stato

    @discord.ui.button(label="Conferma", style=discord.ButtonStyle.danger)
    async def conferma(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self.cog._apply_premium_toggle(self.module.name, self.nuovo_stato, interaction.user.id)

        stato_testo = "PREMIUM" if self.nuovo_stato else "GRATUITO"
        embed = discord.Embed(
            title="✅ Modulo aggiornato",
            description=f"`{self.module.name}` è ora **{stato_testo}**.",
            color=discord.Color.green(),
        )
        await interaction.response.edit_message(embed=embed, view=None)

    @discord.ui.button(label="Annulla", style=discord.ButtonStyle.secondary)
    async def annulla(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        embed = discord.Embed(
            title="Annullato",
            description="Nessuna modifica applicata.",
            color=discord.Color.greyple(),
        )
        await interaction.response.edit_message(embed=embed, view=None)


class _PremiumPanelSelect(discord.ui.Select):
    def __init__(self, cog: "OwnerPremiumCog", modules: list[PremiumModule]) -> None:
        self.cog = cog
        self._modules_by_name = {m.name: m for m in modules}
        options = [
            discord.SelectOption(
                label=modulo.display_name[:100],
                value=modulo.name,
                description="Premium attivo" if modulo.is_premium_active else "Gratuito",
            )
            for modulo in modules[:MODULI_PER_PAGINA_PANNELLO]
        ]
        super().__init__(placeholder="Scegli un modulo da cambiare...", options=options)

    async def callback(self, interaction: discord.Interaction) -> None:
        modulo = self._modules_by_name[self.values[0]]
        nuovo_stato = not modulo.is_premium_active
        stato_testo = "PREMIUM" if nuovo_stato else "GRATUITO"

        embed = discord.Embed(
            title="Conferma richiesta",
            description=(
                f"Vuoi impostare **{modulo.display_name}** (`{modulo.name}`) "
                f"su **{stato_testo}** per tutti i server?"
            ),
            color=discord.Color.orange(),
        )
        view = _PremiumConfirmView(self.cog, modulo, nuovo_stato)
        await interaction.response.edit_message(embed=embed, view=view)


class _PremiumPanelView(BaseView):
    """Il pannello: una tendina da 25 moduli per pagina, più Indietro / Avanti se servono."""

    def __init__(
        self, cog: "OwnerPremiumCog", modules: list[PremiumModule], pagina: int = 0
    ) -> None:
        super().__init__(timeout=120)
        self.cog = cog
        self.modules = modules
        self.pagine = max(1, -(-len(modules) // MODULI_PER_PAGINA_PANNELLO))
        self.pagina = min(max(pagina, 0), self.pagine - 1)
        inizio = self.pagina * MODULI_PER_PAGINA_PANNELLO
        self.modulo_della_pagina = modules[inizio : inizio + MODULI_PER_PAGINA_PANNELLO]
        self.add_item(_PremiumPanelSelect(cog, self.modulo_della_pagina))
        if self.pagine > 1:
            self.indietro.disabled = self.pagina == 0
            self.avanti.disabled = self.pagina >= self.pagine - 1
        else:
            self.remove_item(self.indietro)
            self.remove_item(self.avanti)

    def embed(self) -> discord.Embed:
        return _build_premium_panel_embed(self.modulo_della_pagina, self.pagina, self.pagine)

    async def _vai(self, interaction: discord.Interaction, pagina: int) -> None:
        nuova = _PremiumPanelView(self.cog, self.modules, pagina)
        await interaction.response.edit_message(embed=nuova.embed(), view=nuova)

    @discord.ui.button(label="Indietro", style=discord.ButtonStyle.secondary, row=1)
    async def indietro(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self._vai(interaction, self.pagina - 1)

    @discord.ui.button(label="Avanti", style=discord.ButtonStyle.secondary, row=1)
    async def avanti(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self._vai(interaction, self.pagina + 1)


class _AnnuncioConfirmView(BaseView):
    """L'annuncio a tutti i server parte solo dopo aver visto l'anteprima."""

    def __init__(self, bot: commands.Bot, owner_id: int, embed: discord.Embed) -> None:
        super().__init__(timeout=120)
        self.bot = bot
        self.owner_id = owner_id
        self.embed = embed

    @discord.ui.button(label="Invia a tutti", style=discord.ButtonStyle.danger)
    async def invia(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if interaction.user.id != self.owner_id:
            return
        self.stop()  # un solo invio
        await interaction.response.edit_message(content="Invio in corso…", view=None)
        raggiunti = 0
        for guild in list(self.bot.guilds):
            # La stessa catena di ripiego del messaggio di benvenuto (SPEC.md §17.7).
            raggiunti += bool(await self.bot._send_embed_with_fallback(guild, self.embed, contesto="annuncio globale"))
        await interaction.followup.send(
            f"Annuncio inviato a {raggiunti} server ({len(self.bot.guilds) - raggiunti} non raggiunti).",
            ephemeral=True,
        )

    @discord.ui.button(label="Annulla", style=discord.ButtonStyle.secondary)
    async def annulla(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if interaction.user.id != self.owner_id:
            return
        self.stop()
        await interaction.response.edit_message(content="Annuncio annullato.", embed=None, view=None)


class _EvalConfirmView(BaseView):
    """
    Secondo fattore di conferma richiesto esplicitamente dallo schema
    per Eval/Exec/Shell (SPEC.md §17.3, l'unica voce genuinamente
    delicata dell'intera sezione Owner, lasciata per ultima di
    proposito). Il codice va mostrato per intero PRIMA di eseguirlo —
    un /owner system eval scritto male, o un typo, non deve poter girare
    senza che l'owner lo riveda un'ultima volta.
    """

    def __init__(self, cog: "OwnerPremiumCog", code: str) -> None:
        super().__init__(timeout=60)
        self.cog = cog
        self.code = code

    @discord.ui.button(label="Esegui", style=discord.ButtonStyle.danger)
    async def esegui(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        # SEC-13 (bug minore §5): defer PRIMA di eseguire — l'eval può
        # durare più dei 3 secondi che Discord concede per rispondere
        # a un'interazione, altrimenti l'output finale non arriva mai
        # a destinazione (interazione scaduta).
        await interaction.response.defer()

        # SEC-13 (bug minore §5): la riga di log va scritta PRIMA di
        # eseguire, non dopo — un hang non lascerebbe altrimenti
        # nessuna traccia di essere mai stato lanciato.
        log_id = await eval_shell_log_repo.log_started(interaction.user.id, "eval", self.code)
        output, success = await self.cog._run_eval(self.code, interaction)
        output = truncate_output(output)
        await eval_shell_log_repo.mark_result(log_id, success)

        embed = discord.Embed(
            title="✅ Eseguito" if success else "❌ Errore durante l'esecuzione",
            description=f"```py\n{output}\n```",
            color=discord.Color.green() if success else discord.Color.red(),
        )
        await interaction.edit_original_response(embed=embed, view=None)

    @discord.ui.button(label="Annulla", style=discord.ButtonStyle.secondary)
    async def annulla(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        embed = discord.Embed(
            title="Annullato", description="Nessun codice eseguito.", color=discord.Color.greyple()
        )
        await interaction.response.edit_message(embed=embed, view=None)


class _ShellConfirmView(BaseView):
    """Stesso principio di _EvalConfirmView, per i comandi shell —
    ancora più delicati di un eval Python, dato che agiscono
    direttamente sul sistema operativo della macchina che ospita il
    bot, non solo sul suo processo."""

    def __init__(self, cog: "OwnerPremiumCog", command: str) -> None:
        super().__init__(timeout=60)
        self.cog = cog
        self.command = command

    @discord.ui.button(label="Esegui", style=discord.ButtonStyle.danger)
    async def esegui(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        # SEC-13 (bug minore §5): defer PRIMA di eseguire — un
        # comando shell può durare fino a SHELL_TIMEOUT_SECONDS,
        # molto più dei 3 secondi che Discord concede per rispondere.
        await interaction.response.defer()

        # SEC-13 (bug minore §5): la riga di log va scritta PRIMA di
        # eseguire, non dopo.
        log_id = await eval_shell_log_repo.log_started(
            interaction.user.id, "shell", self.command
        )
        output, success = await self.cog._run_shell(self.command)
        output = truncate_output(output)
        await eval_shell_log_repo.mark_result(log_id, success)

        embed = discord.Embed(
            title="✅ Eseguito" if success else "❌ Comando terminato con errore",
            description=f"```\n{output}\n```",
            color=discord.Color.green() if success else discord.Color.red(),
        )
        await interaction.edit_original_response(embed=embed, view=None)

    @discord.ui.button(label="Annulla", style=discord.ButtonStyle.secondary)
    async def annulla(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        embed = discord.Embed(
            title="Annullato", description="Nessun comando eseguito.", color=discord.Color.greyple()
        )
        await interaction.response.edit_message(embed=embed, view=None)


def _scelte(valori: tuple[str, ...]):
    async def completa(interaction: discord.Interaction, corrente: str) -> list[app_commands.Choice[str]]:
        return [app_commands.Choice(name=v, value=v) for v in valori if corrente.lower() in v][:25]

    return completa


_scelte_azione = _scelte(AZIONI_OWNER)
_scelte_livello = _scelte(piani.LIVELLI)
_scelte_periodo = _scelte(piani.PERIODI)


class OwnerPremiumCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        piani.registra_bot(bot)

    @comando_di_gruppo(
        "owner",
        nome="list",
        descrizione="Premium dei moduli",
        sottogruppo=("premium", "Moduli e abbonamenti premium"),
    )
    async def premium_list(self, interaction: discord.Interaction) -> None:
        modules = registry.all_modules()
        lines = []
        for m in modules:
            if not m.premium_capable:
                stato = "sempre gratuito"
            elif m.is_premium_active:
                stato = "PREMIUM ATTIVO"
            else:
                stato = "gratuito (predisposto)"
            lines.append(f"`{m.name}` — {m.display_name}: **{stato}**")

        await invia_a_pagine(interaction, "Moduli premium", lines or ["Nessun modulo registrato."])

    @comando_di_gruppo(
        "owner",
        nome="piano",
        descrizione="Limiti, prezzi e sconti",
        sottogruppo=("premium", "Moduli e abbonamenti premium"),
    )
    @app_commands.describe(
        azione="Cosa fare",
        livello="Livello",
        periodo="Periodo",
        chiave="Limite o sconto",
        valore="Numero (vuoto = toglie)",
        utente="Persona",
        server="ID del server", codice="Codice TOTP"
    )
    @app_commands.autocomplete(azione=_scelte_azione, livello=_scelte_livello, periodo=_scelte_periodo)
    async def piano(
        self,
        interaction: discord.Interaction,
        azione: app_commands.Range[str, 1, 12],
        livello: app_commands.Range[str, 1, 12] | None = None,
        periodo: app_commands.Range[str, 1, 12] | None = None,
        chiave: app_commands.Range[str, 1, 40] | None = None,
        valore: app_commands.Range[int, 0, 100_000_000] | None = None,
        utente: discord.User | None = None,
        server: app_commands.Range[str, 1, 25] | None = None, codice: CodiceTotp | None = None,
    ) -> None:
        if not _is_owner(interaction):
            await interaction.response.send_message("Solo il proprietario del bot.", ephemeral=True)
            return
        if not await _richiedi_secondo_fattore(interaction, codice):
            return
        if server is not None and not server.isdigit():
            await interaction.response.send_message("ID server non valido.", ephemeral=True)
            return
        if azione not in AZIONI_OWNER or livello not in (None, *piani.LIVELLI) or periodo not in (None, *piani.PERIODI):
            await interaction.response.send_message(
                f"Azioni: {', '.join(AZIONI_OWNER)}. Livelli: {', '.join(piani.LIVELLI)}. Periodi: {', '.join(piani.PERIODI)}.",
                ephemeral=True,
            )
            return
        testo = await esegui_owner(
            azione, livello=livello, periodo=periodo, chiave=chiave, valore=valore,
            utente_id=utente.id if utente else None, server_id=int(server) if server else None, owner_id=interaction.user.id,
        )
        await interaction.response.send_message(testo, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())

    async def _apply_premium_toggle(
        self, module_name: str, active: bool, changed_by: int
    ) -> None:
        """
        Applica un cambio premium con tutte e tre le conseguenze che
        deve avere: stato in memoria (registry, letto da requires_
        module su ogni comando gated), stato persistente più recente
        (premium_module_flags, riletto all'avvio), e log persistente
        dell'intero storico (premium_toggle_history, SPEC.md §17.10
        — distinta da premium_module_flags apposta: quella tiene
        solo l'ULTIMO stato, questa ogni cambiamento mai fatto).
        Condivisa da /owner premium toggle e dal pannello interattivo
        — un solo punto che applica il cambio, mai due copie della
        stessa logica che potrebbero divergere.
        """
        await applica_cambio_premium(module_name, active, changed_by, registro=registry, database=db)

    @comando_di_gruppo(
        "owner",
        nome="toggle",
        descrizione="Rende premium un modulo, o no.",
        sottogruppo=("premium", "Moduli e abbonamenti premium"),
    )
    @app_commands.describe(
        module_name="Nome del modulo",
        active="Sì: premium; no: gratis", codice="Codice TOTP"
    )
    async def premium_toggle(
        self,
        interaction: discord.Interaction,
        module_name: app_commands.Range[str, 1, 100],
        active: bool, codice: CodiceTotp | None = None,
    ) -> None:
        if not await _richiedi_secondo_fattore(interaction, codice):
            return
        module = registry.get(module_name)
        if module is None:
            await interaction.response.send_message(
                f"Modulo `{module_name}` non trovato. "
                f"Usa /owner premium list per la lista esatta.",
                ephemeral=True,
            )
            return

        if not module.premium_capable:
            await interaction.response.send_message(
                f"`{module_name}` è marcato come sempre-gratuito "
                f"e non può diventare premium.",
                ephemeral=True,
            )
            return

        await self._apply_premium_toggle(module_name, active, interaction.user.id)

        stato = "PREMIUM" if active else "GRATUITO"
        await interaction.response.send_message(
            f"Modulo `{module_name}` impostato su **{stato}**.",
            ephemeral=True,
        )

    @comando_di_gruppo(
        "owner",
        nome="whitelist-add",
        descrizione="Aggiunge alla whitelist",
        sottogruppo=("premium", "Moduli e abbonamenti premium"),
    )
    @app_commands.describe(
        guild_id="ID del server da aggiungere",
        reason="Motivo (facoltativo)", codice="Codice TOTP"
    )
    async def whitelist_add(
        self,
        interaction: discord.Interaction,
        guild_id: app_commands.Range[str, 1, 25],
        reason: app_commands.Range[str, 1, 512] | None = None, codice: CodiceTotp | None = None,
    ) -> None:
        if not await _richiedi_secondo_fattore(interaction, codice):
            return
        try:
            gid = int(guild_id)
        except ValueError:
            await interaction.response.send_message(
                "ID server non valido.", ephemeral=True
            )
            return

        await db.add_guild_to_whitelist(gid, interaction.user.id, reason)
        await interaction.response.send_message(
            f"Server `{gid}` aggiunto alla whitelist premium.",
            ephemeral=True,
        )

    @comando_di_gruppo(
        "owner",
        nome="whitelist-remove",
        descrizione="Toglie dalla whitelist",
        sottogruppo=("premium", "Moduli e abbonamenti premium"),
    )
    @app_commands.describe(guild_id="ID del server da rimuovere", codice="Codice TOTP")
    async def whitelist_remove(
        self, interaction: discord.Interaction, guild_id: app_commands.Range[str, 1, 25], codice: CodiceTotp | None = None
    ) -> None:
        if not await _richiedi_secondo_fattore(interaction, codice):
            return
        try:
            gid = int(guild_id)
        except ValueError:
            await interaction.response.send_message(
                "ID server non valido.", ephemeral=True
            )
            return

        await db.remove_guild_from_whitelist(gid)
        await interaction.response.send_message(
            f"Server `{gid}` rimosso dalla whitelist premium.",
            ephemeral=True,
        )

    @comando_di_gruppo(
        "owner",
        nome="whitelist-list",
        descrizione="Elenca la whitelist",
        sottogruppo=("premium", "Moduli e abbonamenti premium"),
    )
    async def whitelist_list(self, interaction: discord.Interaction) -> None:
        # SPEC.md §3.2: esistevano add/remove ma non un modo per
        # ELENCARE la whitelist — l'unico modo per controllarla era
        # interrogare il database a mano.
        voci = await db.list_premium_whitelist()
        if not voci:
            await interaction.response.send_message(
                "La whitelist premium è vuota.", ephemeral=True
            )
            return

        righe = [
            format_whitelist_entry(v["guild_id"], v["added_by"], v["reason"], v["added_at"])
            for v in voci
        ]
        await invia_a_pagine(interaction, "Whitelist premium", righe)

    # ================================================================
    # Abbonamento mensile/annuale per modulo (SPEC.md §3.1 — pagamento
    # gestito FUORI dal bot, l'owner concede a mano dopo averlo
    # incassato: vedi core/repositories/module_subscription_repo.py)
    # ================================================================
    @comando_di_gruppo(
        "owner",
        nome="grant",
        descrizione="Dà premium o crea un codice",
        sottogruppo=("premium", "Moduli e abbonamenti premium"),
    )
    @app_commands.describe(
        module_name="Modulo o «tutti»",
        duration="Mensile, annuale o permanente",
        guild_id="ID server; vuoto: crea un codice",
        utente="Persona a cui dare posti premium",
        posti="Posti (1-10); 0 li toglie tutti", codice="Codice TOTP"
    )
    @app_commands.choices(
        duration=[
            app_commands.Choice(name="Mensile", value="monthly"),
            app_commands.Choice(name="Annuale", value="yearly"),
            app_commands.Choice(name="Permanente", value="permanent"),
        ]
    )
    async def premium_grant(
        self,
        interaction: discord.Interaction,
        module_name: app_commands.Range[str, 1, 100],
        duration: app_commands.Choice[str],
        guild_id: app_commands.Range[str, 1, 25] | None = None,
        utente: discord.User | None = None,
        posti: app_commands.Range[int, 0, MAX_POSTI] | None = None, codice: CodiceTotp | None = None,
    ) -> None:
        if not await _richiedi_secondo_fattore(interaction, codice):
            return
        if utente is not None or posti is not None:  # CFG-034: posti legati a una persona
            if not _is_owner(interaction):
                await interaction.response.send_message("Solo il proprietario del bot.", ephemeral=True)
                return
            if utente is None or posti is None or utente.bot:
                await interaction.response.send_message(
                    "Per i posti servono `utente` (una persona, non un bot) e `posti`.", ephemeral=True
                )
                return
            giorni_posti = None if duration.value == "permanent" else SUBSCRIPTION_DURATION_DAYS[duration.value]
            scadenza_posti = await concedi_posti(utente.id, posti, giorni_posti, interaction.user.id)
            testo = (
                f"Posti di {utente.mention} tolti."
                if posti == 0
                else f"✅ {posti} posti premium a {utente.mention} ({duration.name})"
                + (f", fino al `{scadenza_posti.date().isoformat()}`." if scadenza_posti else ", senza scadenza.")
            )
            await interaction.response.send_message(testo, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())
            return
        gid = None
        if guild_id is not None:
            try:
                gid = int(guild_id)
            except ValueError:
                await interaction.response.send_message("ID server non valido.", ephemeral=True)
                return

        tutti = module_name.strip().lower() == TUTTI_I_MODULI
        if not tutti:
            module = registry.get(module_name)
            if module is None:
                await interaction.response.send_message(
                    f"Modulo `{module_name}` non trovato. "
                    f"Usa /owner premium list per la lista esatta.",
                    ephemeral=True,
                )
                return
            if not module.premium_capable:
                await interaction.response.send_message(
                    f"`{module_name}` è marcato come sempre-gratuito "
                    f"e non può avere un abbonamento.",
                    ephemeral=True,
                )
                return

        giorni = SUBSCRIPTION_DURATION_DAYS[duration.value]
        modulo_scelto = None if tutti else module_name
        cosa = "tutti i moduli premium" if tutti else f"`{module_name}`"
        if gid is None:
            codice = await crea_codice(modulo_scelto, giorni, interaction.user.id)
            await interaction.response.send_message(
                f"Codice creato per {cosa} ({duration.name}): `{codice}`\n"
                f"Si vede solo adesso: copialo. Vale una volta sola.",
                ephemeral=True,
            )
            return
        scadenza = await applica_sblocco(gid, modulo_scelto, giorni, interaction.user.id)
        await interaction.response.send_message(
            f"✅ Premium **{duration.name}** concesso per {cosa} "
            f"al server `{gid}` — valido fino al `{scadenza.date().isoformat()}`.",
            ephemeral=True,
        )

    @comando_di_gruppo(
        "owner",
        nome="revoke",
        descrizione="Revoca un abbonamento",
        sottogruppo=("premium", "Moduli e abbonamenti premium"),
    )
    @app_commands.describe(
        guild_id="ID del server",
        module_name="Nome tecnico del modulo", codice="Codice TOTP"
    )
    async def premium_revoke(
        self, interaction: discord.Interaction, guild_id: app_commands.Range[str, 1, 25], module_name: app_commands.Range[str, 1, 100], codice: CodiceTotp | None = None
    ) -> None:
        if not await _richiedi_secondo_fattore(interaction, codice):
            return
        try:
            gid = int(guild_id)
        except ValueError:
            await interaction.response.send_message("ID server non valido.", ephemeral=True)
            return

        if await module_subscription_repo.revoke(gid, module_name):
            await interaction.response.send_message(
                f"Abbonamento `{module_name}` revocato per il server `{gid}`.",
                ephemeral=True,
            )
        else:
            await interaction.response.send_message(
                f"Il server `{gid}` non aveva un abbonamento attivo per `{module_name}`.",
                ephemeral=True,
            )

    @comando_di_gruppo(
        "owner",
        nome="subscriptions",
        descrizione="Abbonamenti attivi di un server.",
        sottogruppo=("premium", "Moduli e abbonamenti premium"),
    )
    @app_commands.describe(guild_id="ID del server")
    async def premium_subscriptions(
        self, interaction: discord.Interaction, guild_id: app_commands.Range[str, 1, 25]
    ) -> None:
        try:
            gid = int(guild_id)
        except ValueError:
            await interaction.response.send_message("ID server non valido.", ephemeral=True)
            return

        abbonamenti = await module_subscription_repo.list_for_guild(gid)
        if not abbonamenti:
            await interaction.response.send_message(
                f"Nessun abbonamento per modulo attivo sul server `{gid}`.", ephemeral=True
            )
            return

        righe = [
            f"`{s.module_name}` — fino al `{s.expires_at.date().isoformat()}`"
            for s in abbonamenti
        ]
        await invia_a_pagine(interaction, "Abbonamenti del server", righe)

    @comando_di_gruppo(
        "owner",
        nome="status-all",
        descrizione="Premium di ogni server",
        sottogruppo=("premium", "Moduli e abbonamenti premium"),
    )
    async def premium_status_all(self, interaction: discord.Interaction) -> None:
        # SPEC.md §3.2: esisteva solo l'attiva/disattiva per un
        # singolo modulo — nessuna vista d'insieme su tutti i server.
        await interaction.response.defer(ephemeral=True)

        guilds = list(interaction.client.guilds)
        righe = []
        for guild in guilds:
            dettaglio = await get_guild_premium_breakdown(guild.id, bot=interaction.client)
            righe.append(
                format_guild_status_line(
                    guild.id,
                    guild.name,
                    whitelisted=dettaglio["whitelisted"],
                    boosts_main_guild=dettaglio["boosts_main_guild"],
                    cassa_active=dettaglio["cassa_active"],
                    subscription_count=dettaglio["subscription_count"],
                    discord_attivo=dettaglio.get("discord_attivo", False),
                )
            )

        intestazione = (
            f"**{len(guilds)} server totali** — override ALPHA "
            f"{'ATTIVO (tutto sbloccato per tutti)' if config.PREMIUM_ALPHA_UNLOCK_ALL else 'non attivo'}:\n"
        )
        await invia_a_pagine(
            interaction,
            "Stato premium dei server",
            (intestazione.rstrip("\n"), *righe),
            dopo_defer=True,
        )

    async def _run_eval(self, code: str, interaction: discord.Interaction) -> tuple[str, bool]:
        """
        Esegue codice Python arbitrario nel contesto del bot —
        pattern standard di un "eval cog" (jishaku e simili). Il
        codice viene indentato e avvolto in una funzione async, così
        supporta anche 'await' al suo interno, non solo espressioni
        semplici.
        """
        ambiente = {
            "bot": self.bot,
            "interaction": interaction,
            "discord": discord,
            "db": db,
        }

        corpo = "\n".join(f"    {riga}" for riga in code.splitlines()) or "    pass"
        wrapper = f"async def __eval_wrapper():\n{corpo}"

        stdout_catturato = io.StringIO()
        try:
            # Solo OWNER_ID, ENABLE_EVAL (spento in produzione), codice TOTP, conferma e registro.
            exec(wrapper, ambiente)  # noqa: S102  # nosec B102
            funzione = ambiente["__eval_wrapper"]
            with contextlib.redirect_stdout(stdout_catturato):
                risultato = await funzione()

            output = stdout_catturato.getvalue()
            if risultato is not None:
                output += f"\n{risultato!r}"
            return output or "(nessun output)", True
        except Exception:
            return stdout_catturato.getvalue() + traceback.format_exc(), False

    async def _run_shell(self, command: str) -> tuple[str, bool]:
        """
        Esegue un comando di shell reale sulla macchina che ospita
        il bot — equivalente a un accesso terminale, non una nuova
        capacità: l'owner verificato ha già accesso diretto a questa
        stessa macchina (l'ha messa su lui). Timeout esplicito: un
        comando che resta appeso (es. in attesa di input) non deve
        tenere occupato il bot per sempre. Un errore di avvio torna
        come output del comando, non come eccezione.
        """
        try:
            processo = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
                **_opzioni_nuovo_gruppo(),
            )
        except Exception as exc:
            return f"{type(exc).__name__}: {exc}", False

        try:
            stdout_bytes, _ = await asyncio.wait_for(
                processo.communicate(), timeout=SHELL_TIMEOUT_SECONDS
            )
        except asyncio.TimeoutError:
            return await self._termina_shell_scaduta(processo), False
        except Exception as exc:
            return f"{type(exc).__name__}: {exc}", False

        output = stdout_bytes.decode(errors="replace")
        return output or "(nessun output)", processo.returncode == 0

    async def _termina_shell_scaduta(self, processo: asyncio.subprocess.Process) -> str:
        """
        BUG-23: `processo.kill()` uccideva solo la shell; il comando
        vero restava vivo con la pipe aperta e l'attesa non finiva mai.
        Qui si uccide tutto l'albero e l'attesa finale ha un suo
        timeout, così la risposta arriva in ogni caso.
        """
        messaggio = f"Timeout ({SHELL_TIMEOUT_SECONDS}s) superato"
        try:
            await asyncio.wait_for(
                _uccidi_albero(processo.pid), timeout=SHELL_KILL_WAIT_SECONDS
            )
            await asyncio.wait_for(processo.wait(), timeout=SHELL_KILL_WAIT_SECONDS)
        except asyncio.TimeoutError:
            return (
                f"{messaggio} — non sono riuscito a terminare il processo "
                f"(pid {processo.pid}), è ancora in esecuzione."
            )
        except OSError as exc:
            return f"{messaggio} — errore terminando il processo: {exc}"
        return f"{messaggio} — processo terminato."

    @comando_di_gruppo(
        "owner",
        nome="eval",
        descrizione="Esegue codice Python.",
        sottogruppo=("system", "Codice, annunci, statistiche"),
    )
    @app_commands.describe(code="Il codice Python da eseguire", codice="Codice a 6 cifre dell'app")
    async def eval_code(
        self, interaction: discord.Interaction, code: app_commands.Range[str, 1, 4000],
        codice: app_commands.Range[str, 6, 6] | None = None,
    ) -> None:
        if not _is_owner(interaction):
            await interaction.response.send_message(
                "Comando riservato al proprietario del bot.", ephemeral=True
            )
            return
        if await _reply_if_eval_disabled(interaction):
            return
        if not await _richiedi_secondo_fattore(interaction, codice):
            return

        embed = discord.Embed(
            title="⚠️ Conferma esecuzione",
            description=f"```py\n{code}\n```",
            color=discord.Color.orange(),
        )
        view = _EvalConfirmView(self, code)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @comando_di_gruppo(
        "owner",
        nome="shell",
        descrizione="Esegue un comando shell.",
        sottogruppo=("system", "Codice, annunci, statistiche"),
    )
    @app_commands.describe(command="Il comando shell da eseguire", codice="Codice a 6 cifre dell'app")
    async def shell_command(
        self, interaction: discord.Interaction, command: app_commands.Range[str, 1, 4000],
        codice: app_commands.Range[str, 6, 6] | None = None,
    ) -> None:
        if not _is_owner(interaction):
            await interaction.response.send_message(
                "Comando riservato al proprietario del bot.", ephemeral=True
            )
            return
        if await _reply_if_eval_disabled(interaction):
            return
        if not await _richiedi_secondo_fattore(interaction, codice):
            return

        embed = discord.Embed(
            title="⚠️ Conferma esecuzione shell",
            description=f"```\n{command}\n```",
            color=discord.Color.orange(),
        )
        view = _ShellConfirmView(self, command)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @comando_di_gruppo(
        "owner",
        nome="memory-status",
        descrizione="Consumo di RAM del processo.",
        sottogruppo=("system", "Codice, annunci, statistiche"),
    )
    async def memory_status(self, interaction: discord.Interaction) -> None:
        from core.memory_guard import memory_guard
        from core.memory_guard_logic import format_memory_status

        rss = memory_guard.read_rss_bytes()
        await interaction.response.send_message(
            format_memory_status(rss, config.MEMORY_ALERT_THRESHOLD_MB),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "owner",
        nome="panel",
        descrizione="Pannello dei moduli premium.",
        sottogruppo=("premium", "Moduli e abbonamenti premium"),
    )
    @app_commands.describe(codice="Codice TOTP")
    async def premium_panel(self, interaction: discord.Interaction, codice: CodiceTotp | None = None) -> None:
        if not await _richiedi_secondo_fattore(interaction, codice):
            return
        moduli_premium_capable = [m for m in registry.all_modules() if m.premium_capable]
        if not moduli_premium_capable:
            await interaction.response.send_message(
                "Nessun modulo può diventare premium al momento.", ephemeral=True
            )
            return

        view = _PremiumPanelView(self, moduli_premium_capable)
        await interaction.response.send_message(embed=view.embed(), view=view, ephemeral=True)

    # ================================================================
    # Blacklist globale (SPEC.md §17.4 utenti, §17.5 server)
    # ================================================================
    @comando_di_gruppo(
        "owner",
        nome="utente-add",
        descrizione="Blocca un utente dal bot.",
        sottogruppo=("blacklist", "Blacklist globale"),
    )
    @app_commands.describe(user_id="ID Discord dell'utente", reason="Motivo (facoltativo)", codice="Codice TOTP")
    async def blacklist_user_add(
        self,
        interaction: discord.Interaction,
        user_id: app_commands.Range[str, 1, 25],
        reason: app_commands.Range[str, 1, 512] | None = None, codice: CodiceTotp | None = None,
    ) -> None:
        if not await _richiedi_secondo_fattore(interaction, codice):
            return
        try:
            uid = int(user_id)
        except ValueError:
            await interaction.response.send_message("ID utente non valido.", ephemeral=True)
            return

        from core.repositories.blacklist_repo import blacklist_repo

        await blacklist_repo.add_user(uid, reason, added_by=interaction.user.id)
        await interaction.response.send_message(
            f"Utente `{uid}` bloccato globalmente.", ephemeral=True
        )

    @comando_di_gruppo(
        "owner",
        nome="utente-remove",
        descrizione="Toglie un utente.",
        sottogruppo=("blacklist", "Blacklist globale"),
    )
    @app_commands.describe(user_id="ID Discord dell'utente", codice="Codice TOTP")
    async def blacklist_user_remove(
        self, interaction: discord.Interaction, user_id: app_commands.Range[str, 1, 25], codice: CodiceTotp | None = None
    ) -> None:
        if not await _richiedi_secondo_fattore(interaction, codice):
            return
        try:
            uid = int(user_id)
        except ValueError:
            await interaction.response.send_message("ID utente non valido.", ephemeral=True)
            return

        from core.repositories.blacklist_repo import blacklist_repo

        rimosso = await blacklist_repo.remove_user(uid)
        if rimosso:
            await interaction.response.send_message(
                f"Utente `{uid}` rimosso dalla blacklist.", ephemeral=True
            )
        else:
            await interaction.response.send_message(
                f"Utente `{uid}` non era in blacklist.", ephemeral=True
            )

    @comando_di_gruppo(
        "owner",
        nome="utente-list",
        descrizione="Utenti bloccati.",
        sottogruppo=("blacklist", "Blacklist globale"),
    )
    async def blacklist_user_list(self, interaction: discord.Interaction) -> None:
        from core.repositories.blacklist_repo import blacklist_repo

        utenti = await blacklist_repo.list_users()
        if not utenti:
            await interaction.response.send_message("Nessun utente in blacklist.", ephemeral=True)
            return

        righe = [f"`{u['user_id']}` — {u['reason'] or 'nessun motivo'}" for u in utenti]
        await invia_a_pagine(interaction, "Utenti in blacklist", righe)

    @comando_di_gruppo(
        "owner",
        nome="server-add",
        descrizione="Blocca un server (il bot esce).",
        sottogruppo=("blacklist", "Blacklist globale"),
    )
    @app_commands.describe(guild_id="ID del server", reason="Motivo (facoltativo)", codice="Codice TOTP")
    async def blacklist_guild_add(
        self,
        interaction: discord.Interaction,
        guild_id: app_commands.Range[str, 1, 25],
        reason: app_commands.Range[str, 1, 512] | None = None, codice: CodiceTotp | None = None,
    ) -> None:
        if not await _richiedi_secondo_fattore(interaction, codice):
            return
        try:
            gid = int(guild_id)
        except ValueError:
            await interaction.response.send_message("ID server non valido.", ephemeral=True)
            return

        from core.repositories.blacklist_repo import blacklist_repo

        await blacklist_repo.add_guild(gid, reason, added_by=interaction.user.id)

        # Se il bot è già in quel server, ne esce subito — non ha
        # senso bloccare un server e restarci dentro fino al prossimo
        # riavvio o al prossimo controllo casuale.
        # M 13.2: escono il bot principale e i worker musicali.
        usciti, falliti = await esci_dettaglio(self.bot, gid)
        testo = f"Server `{gid}` bloccato globalmente."
        if usciti:
            testo += f" Sono usciti {usciti} bot."
        if falliti:
            testo += (
                f" ATTENZIONE: {falliti} bot non sono riusciti a uscire (Discord non ha risposto): "
                "sono ancora nel server, riprova o toglili a mano."
            )
        await interaction.response.send_message(testo, ephemeral=True)

    @comando_di_gruppo(
        "owner",
        nome="server-remove",
        descrizione="Toglie un server.",
        sottogruppo=("blacklist", "Blacklist globale"),
    )
    @app_commands.describe(guild_id="ID del server", codice="Codice TOTP")
    async def blacklist_guild_remove(
        self, interaction: discord.Interaction, guild_id: app_commands.Range[str, 1, 25], codice: CodiceTotp | None = None
    ) -> None:
        if not await _richiedi_secondo_fattore(interaction, codice):
            return
        try:
            gid = int(guild_id)
        except ValueError:
            await interaction.response.send_message("ID server non valido.", ephemeral=True)
            return

        from core.repositories.blacklist_repo import blacklist_repo

        rimosso = await blacklist_repo.remove_guild(gid)
        if rimosso:
            await interaction.response.send_message(
                f"Server `{gid}` rimosso dalla blacklist.", ephemeral=True
            )
        else:
            await interaction.response.send_message(
                f"Server `{gid}` non era in blacklist.", ephemeral=True
            )

    @comando_di_gruppo(
        "owner",
        nome="server-list",
        descrizione="Server bloccati.",
        sottogruppo=("blacklist", "Blacklist globale"),
    )
    async def blacklist_guild_list(self, interaction: discord.Interaction) -> None:
        from core.repositories.blacklist_repo import blacklist_repo

        server = await blacklist_repo.list_guilds()
        if not server:
            await interaction.response.send_message("Nessun server in blacklist.", ephemeral=True)
            return

        righe = [f"`{g['guild_id']}` — {g['reason'] or 'nessun motivo'}" for g in server]
        await invia_a_pagine(interaction, "Server in blacklist", righe)

    # ================================================================
    # Leave guild forzato (SPEC.md §17.9)
    # ================================================================
    @comando_di_gruppo(
        "owner",
        nome="leave-guild",
        descrizione="Il bot lascia un server.",
        sottogruppo=("system", "Codice, annunci, statistiche"),
    )
    @app_commands.describe(guild_id="ID del server da cui uscire", codice="Codice TOTP")
    async def leave_guild(self, interaction: discord.Interaction, guild_id: app_commands.Range[str, 1, 25], codice: CodiceTotp | None = None) -> None:
        if not await _richiedi_secondo_fattore(interaction, codice):
            return
        try:
            gid = int(guild_id)
        except ValueError:
            await interaction.response.send_message("ID server non valido.", ephemeral=True)
            return

        guild = self.bot.get_guild(gid)
        if guild is None:
            await interaction.response.send_message(
                f"Il bot non risulta presente nel server `{gid}`.", ephemeral=True
            )
            return

        nome_server = guild.name
        await guild.leave()
        await interaction.response.send_message(
            f"Il bot è uscito da **{nome_server}** (`{gid}`).", ephemeral=True
        )


    @comando_di_gruppo(
        "owner",
        nome="announce",
        descrizione="Annuncio a tutti i server.",
        sottogruppo=("system", "Codice, annunci, statistiche"),
    )
    @app_commands.describe(message="Il testo dell'annuncio", codice="Codice TOTP")
    async def announce(
        self, interaction: discord.Interaction, message: app_commands.Range[str, 1, 4000], codice: CodiceTotp | None = None
    ) -> None:
        if not await _richiedi_secondo_fattore(interaction, codice):
            return
        embed = discord.Embed(
            title="📢 Annuncio da iYokai",
            description=message,
            color=discord.Color.gold(),
        )
        await interaction.response.send_message(
            f"Anteprima: andrà a {len(self.bot.guilds)} server. Controlla testo e link, poi conferma.",
            embed=embed, view=_AnnuncioConfirmView(self.bot, interaction.user.id, embed), ephemeral=True,
        )

    @comando_di_gruppo(
        "owner",
        nome="stats",
        descrizione="Statistiche globali del bot.",
        sottogruppo=("system", "Codice, annunci, statistiche"),
    )
    async def stats(self, interaction: discord.Interaction) -> None:
        from core.memory_guard import memory_guard
        from core.memory_guard_logic import bytes_to_mb
        from core.bot_stats import command_counter, error_counter

        rss_mb = bytes_to_mb(memory_guard.read_rss_bytes())
        latenza_ms = round(self.bot.latency * 1000)

        embed = discord.Embed(title="📊 Statistiche globali", color=discord.Color.blurple())
        embed.add_field(name="Server", value=str(len(self.bot.guilds)), inline=True)
        embed.add_field(
            name="Membri totali (stimati)",
            value=str(sum(g.member_count or 0 for g in self.bot.guilds)),
            inline=True,
        )
        embed.add_field(name="RAM", value=f"{rss_mb:.0f} MB", inline=True)
        embed.add_field(name="Latenza", value=f"{latenza_ms} ms", inline=True)

        # Shard health: latenza per singolo shard (AutoShardedBot).
        # bot.latencies è una lista di (shard_id, latenza) — se il
        # bot non è ancora sharded del tutto (avvio in corso) può
        # essere vuota, gestito senza sollevare.
        if self.bot.latencies:
            righe_shard = [
                f"Shard {shard_id}: {round(lat * 1000)} ms" for shard_id, lat in self.bot.latencies
            ]
            embed.add_field(name="Shard", value="\n".join(righe_shard), inline=False)

        embed.add_field(
            name="Comandi (ultimo minuto)", value=str(command_counter.count_in_window()), inline=True
        )
        embed.add_field(
            name="Errori (ultimo minuto)", value=str(error_counter.count_in_window()), inline=True
        )

        await interaction.response.send_message(embed=embed, ephemeral=True)

    # ================================================================
    # Forced cog load/unload/reload (SPEC.md §17.6)
    # ================================================================
    @comando_di_gruppo(
        "owner",
        nome="load",
        descrizione="Carica un'estensione.",
        sottogruppo=("cog", "Carica, scarica, ricarica estensioni"),
    )
    @app_commands.describe(extension="Percorso del modulo", codice="Codice a 6 cifre dell'app")
    async def owner_cog_load(
        self, interaction: discord.Interaction, extension: app_commands.Range[str, 1, 100],
        codice: app_commands.Range[str, 6, 6] | None = None,
    ) -> None:
        if await _reply_if_eval_disabled(interaction):
            return
        if not await _richiedi_secondo_fattore(interaction, codice):
            return

        try:
            await self.bot.load_extension(extension)
        except commands.ExtensionError as exc:
            await interaction.response.send_message(
                f"Impossibile caricare `{extension}`: {exc}", ephemeral=True
            )
            return
        except Exception as exc:
            # bot.load_extension() può sollevare eccezioni Python
            # NON derivate da commands.ExtensionError — verificato
            # con una prova diretta: un percorso di modulo con un
            # pacchetto intermedio inesistente (es. typo dell'owner)
            # fa arrivare un ModuleNotFoundError grezzo da
            # importlib.util.find_spec(), che ExtensionError da solo
            # non intercetta. Un typo dell'owner deve restare un
            # messaggio d'errore, non un crash del comando.
            await interaction.response.send_message(
                f"Impossibile caricare `{extension}`: {type(exc).__name__}: {exc}",
                ephemeral=True,
            )
            return

        await interaction.response.send_message(f"Caricato `{extension}`.", ephemeral=True)

    @comando_di_gruppo(
        "owner",
        nome="unload",
        descrizione="Scarica un'estensione.",
        sottogruppo=("cog", "Carica, scarica, ricarica estensioni"),
    )
    @app_commands.describe(extension="Percorso completo del modulo", codice="Codice TOTP")
    async def owner_cog_unload(self, interaction: discord.Interaction, extension: app_commands.Range[str, 1, 100], codice: CodiceTotp | None = None) -> None:
        if not await _richiedi_secondo_fattore(interaction, codice):
            return
        try:
            await self.bot.unload_extension(extension)
        except commands.ExtensionError as exc:
            await interaction.response.send_message(
                f"Impossibile scaricare `{extension}`: {exc}", ephemeral=True
            )
            return
        except Exception as exc:
            await interaction.response.send_message(
                f"Impossibile scaricare `{extension}`: {type(exc).__name__}: {exc}",
                ephemeral=True,
            )
            return

        await interaction.response.send_message(f"Scaricato `{extension}`.", ephemeral=True)

    @comando_di_gruppo(
        "owner",
        nome="reload",
        descrizione="Ricarica o aggiorna un'estensione.",
        sottogruppo=("cog", "Carica, scarica, ricarica estensioni"),
    )
    @app_commands.describe(
        extension="Percorso del modulo",
        commit="GitHub: «main» o SHA di un commit",
        file="Un .py o uno .zip",
        registro="Sì: ultimi aggiornamenti",
        codice="Codice a 6 cifre dell'app",
    )
    async def owner_cog_reload(
        self,
        interaction: discord.Interaction,
        extension: app_commands.Range[str, 1, 100] | None = None,
        commit: app_commands.Range[str, 4, 40] | None = None,
        file: discord.Attachment | None = None,
        registro: bool = False,
        codice: app_commands.Range[str, 6, 6] | None = None,
    ) -> None:
        if registro:
            await self._mostra_registro_aggiornamenti(interaction)
            return
        if commit is not None or file is not None:
            await self._aggiorna_a_caldo(interaction, extension, commit, file, codice)
            return
        if extension is None:
            await interaction.response.send_message("Indica il modulo da ricaricare.", ephemeral=True)
            return
        if not await _richiedi_secondo_fattore(interaction, codice):
            return
        try:
            await self.bot.reload_extension(extension)
        except commands.ExtensionError as exc:
            await interaction.response.send_message(
                f"Impossibile ricaricare `{extension}`: {exc}", ephemeral=True
            )
            return
        except Exception as exc:
            await interaction.response.send_message(
                f"Impossibile ricaricare `{extension}`: {type(exc).__name__}: {exc}",
                ephemeral=True,
            )
            return

        await interaction.response.send_message(f"Ricaricato `{extension}`.", ephemeral=True)

    async def _mostra_registro_aggiornamenti(self, interaction: discord.Interaction) -> None:
        voci = await hot_patch_log_repo.ultimi(10)
        if not voci:
            await interaction.response.send_message("Nessun aggiornamento a caldo registrato.", ephemeral=True)
            return
        righe = [
            f"`#{v.id}` <t:{int(v.created_at.timestamp())}:f> <@{v.applied_by}> {v.source}"
            f"{f' `{v.commit_sha[:7]}`' if v.commit_sha else ''} → **{v.outcome}**"
            f"{' (serve il riavvio)' if v.restart_needed else ''}: {', '.join(v.files)[:150]}"
            for v in voci
        ]
        await invia_a_pagine(interaction, "Aggiornamenti a caldo", righe)

    async def _aggiorna_a_caldo(
        self,
        interaction: discord.Interaction,
        extension: str | None,
        commit: str | None,
        file: discord.Attachment | None,
        codice: str | None = None,
    ) -> None:
        """#141: aggiorna da GitHub o da file. Spento senza ENABLE_HOT_PATCH=1; solo OWNER_ID; con il codice TOTP."""
        if interaction.user.id != config.OWNER_ID:
            await interaction.response.send_message("Solo il proprietario del bot può farlo.", ephemeral=True)
            return
        if not config.ENABLE_HOT_PATCH:
            await interaction.response.send_message(
                "L'aggiornamento a caldo è spento: nel `.env` manca `ENABLE_HOT_PATCH=1`.", ephemeral=True
            )
            return
        if commit is not None and file is not None:
            await interaction.response.send_message("Scegli una sola sorgente: GitHub oppure un file.", ephemeral=True)
            return
        if not await _richiedi_secondo_fattore(interaction, codice):
            return
        await interaction.response.defer(ephemeral=True)
        try:
            if file is not None:
                pacchetto, sorgente, sha, nota = await self._pacchetto_da_allegato(extension, file), "allegato", None, ""
            else:
                pacchetto, sha, ignorati = await self._pacchetto_da_github(commit, extension)
                sorgente = "github"
                nota = f" ({ignorati} file fuori da cogs/ e core/ ignorati)" if ignorati else ""
        except hot_patch.PatchRifiutata as exc:
            await hot_patch_log_repo.registra(
                interaction.user.id, "github" if file is None else "allegato", None, [], "rifiutato", False, str(exc)
            )
            await interaction.followup.send(f"Aggiornamento rifiutato: {exc}", ephemeral=True)
            return
        esito = await hot_patch.applica_patch(
            self.bot, pacchetto, sorgente=sorgente, applicato_da=interaction.user.id, commit=sha
        )
        await interaction.followup.send(testo_esito_aggiornamento(esito, sha) + nota, ephemeral=True)

    async def _pacchetto_da_allegato(self, extension: str | None, file: discord.Attachment) -> dict[str, bytes]:
        if file.size > hot_patch.MAX_BYTE_ZIP_DECOMPRESSO:
            raise hot_patch.PatchRifiutata("L'allegato è troppo grande.")
        nome = file.filename.lower()
        if not nome.endswith((".py", ".zip")):
            raise hot_patch.PatchRifiutata("Allega un file .py (con il modulo indicato) oppure uno .zip.")
        dati = await leggi_allegato(file)
        if nome.endswith(".zip"):
            return hot_patch.pacchetto_da_zip(dati)
        if extension is None:
            raise hot_patch.PatchRifiutata("Con un file .py indica anche il modulo (es. cogs.utility.ping).")
        return hot_patch.pacchetto_da_file(extension, dati)

    async def _pacchetto_da_github(self, commit: str | None, extension: str | None):
        async with aiohttp.ClientSession() as sessione:
            cliente = hot_patch.ClienteGitHub(sessione, config.HOT_PATCH_REPO, config.HOT_PATCH_GITHUB_TOKEN)
            solo = hot_patch.modulo_a_percorso(extension) if extension else None
            return await hot_patch.pacchetto_da_github(cliente, commit, bot_info.commit_completo(), solo)

    @comando_di_gruppo(
        "owner",
        nome="chiave-soccorso",
        descrizione="Chiave di soccorso",
        sottogruppo=("system", "Codice, annunci, statistiche"),
    )
    @app_commands.describe(
        azione="Che cosa fare con la chiave",
        sostituisci="Sì: sostituisce la chiave", codice="Codice TOTP"
    )
    @app_commands.choices(azione=[
        app_commands.Choice(name="crea", value="crea"),
        app_commands.Choice(name="stato", value="stato"),
        app_commands.Choice(name="revoca", value="revoca"),
    ])
    async def chiave_soccorso(
        self, interaction: discord.Interaction, azione: app_commands.Choice[str], sostituisci: bool = False, codice: CodiceTotp | None = None
    ) -> None:
        """SIC-021. Solo l'owner (controllo del gruppo). Il codice esce una sola volta e solo in privato."""
        if azione.value != "stato" and not await _richiedi_secondo_fattore(interaction, codice):
            return
        if azione.value == "crea":
            try:
                codice = await chiave_soccorso_logic.crea(sostituisci=sostituisci)
            except chiave_soccorso_logic.GiaPresente:
                await interaction.response.send_message(await testo_per(interaction, "soccorso_gia_presente"), ephemeral=True)
                return
            await interaction.response.send_message(
                await testo_per(interaction, "soccorso_creata", codice=codice), ephemeral=True
            )
            return
        if azione.value == "revoca":
            chiave = "soccorso_revocata" if await chiave_soccorso_logic.revoca() else "soccorso_assente"
            await interaction.response.send_message(await testo_per(interaction, chiave), ephemeral=True)
            return
        st = await chiave_soccorso_logic.stato()
        if not st.presente:
            await interaction.response.send_message(await testo_per(interaction, "soccorso_assente"), ephemeral=True)
            return
        uso = discord.utils.format_dt(st.ultimo_uso, "R") if st.ultimo_uso else "mai"
        await interaction.response.send_message(
            await testo_per(interaction, "soccorso_stato", creata=discord.utils.format_dt(st.creata_at, "R"), uso=uso,
                            bloccata="sì" if st.bloccata else "no"),
            ephemeral=True,
        )


def testo_esito_aggiornamento(esito, sha: str | None) -> str:
    """Il messaggio per l'owner dopo un aggiornamento a caldo."""
    elenco = ", ".join(f"`{f}`" for f in esito.file)[:900]
    if esito.esito == "rifiutato":
        return f"Aggiornamento rifiutato: {esito.nota}"
    if esito.esito == "ripristinato":
        errori = "\n".join(f"- `{m}`: {e}" for m, e in esito.errori.items())[:900]
        return f"{esito.nota}\n{errori}"
    testo = f"Aggiornati {len(esito.file)} file{f' dal commit `{sha[:7]}`' if sha else ''}: {elenco}."
    if esito.ricaricati:
        testo += f"\nCog ricaricati: {', '.join(f'`{m}`' for m in esito.ricaricati)[:600]}."
    if esito.riavvio_necessario:
        testo += "\n**Serve il riavvio**: i file di `core/` e dei bot separati (NSFW, App) si caricano solo ripartendo."
    return testo


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(OwnerPremiumCog(bot))
