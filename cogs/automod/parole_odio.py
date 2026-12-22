"""
cogs/automod/parole_odio.py
===========================
Parole vietate con varianti (AMD-014): comandi di `/admin-automod odio` per la lista
di base, le parole proprie e quelle lecite, e controllo dei nomi (nickname e
nome visualizzato) all'ingresso e al cambio. Il controllo dei messaggi sta in
cogs/automod/automod.py; il filtro in core/automod/automod_parole_logic.py.
Il blocco preventivo con l'AutoMod nativo, i richiami e la libreria mondiale delle
parole (D35) hanno comandi qui; la parte che parla con Discord sta in
core/automod/automod_odio_azioni.py.
Funzioni coperte: SPEC §6 (AMD-014, D35)
"""

from __future__ import annotations

import asyncio

import discord
from discord import app_commands
from discord.ext import commands

from cogs.automod.automod import MODULE_AUTOMOD, is_member_exempt
from core.automod_odio_azioni import sincronizza_blocco
from cogs.moderation._shared import ensure_module_enabled
from core import automod_parole_opzioni as opzioni_parole
from core import channel_router as router
from core import automod_avviso, odio_opzioni
from core.config import config
from core.i18n import lingua_interazione, lingua_risposta, t, testo_errore, testo_per
from core.odio_libreria_logic import (
    STATI,
    STATO_APPROVATA,
    STATO_CANDIDATA,
    STATO_CONDIVISA,
    STATO_RIFIUTATA,
    pulisci_lingua,
    pulisci_variante,
)
from core.repositories.odio_libreria_repo import odio_libreria_repo
from core.odio_libreria_service import libreria_odio
from core.automod_nomi_logic import MAX_MEMBRI_GIRO, PAUSA_GIRO, pulisci_nome
from core.automod_parole_logic import Filtro, normalizza, trova
from core.command_groups import CogConGruppi, comando_di_gruppo
from core.database import db
from core.repositories.automod_advanced_repo import automod_advanced_repo
from core.motivi_salvati import motivo_registro
from core import owner_totp
from core.owner_totp import CodiceTotp

NOME_SOSTITUTIVO = "Nome rimosso"
MAX_PROVA = 400
SOTTOGRUPPO = ("odio", "Parole vietate con varianti e insulti d'odio.")

LISTE = [
    app_commands.Choice(name="parole proprie del server", value=opzioni_parole.LISTA_PROPRIE),
    app_commands.Choice(name="parole lecite", value=opzioni_parole.LISTA_LECITE),
]
AZIONI_LIBRERIA = [
    app_commands.Choice(name="elenca", value="elenca"),
    app_commands.Choice(name="approva", value="approva"),
    app_commands.Choice(name="rifiuta", value="rifiuta"),
    app_commands.Choice(name="aggiungi", value="aggiungi"),
]
AZIONI = [
    app_commands.Choice(name="aggiungi", value="aggiungi"),
    app_commands.Choice(name="rimuovi", value="rimuovi"),
]


def nuovo_nick(nick: str | None, nome_base: str, filtro: Filtro) -> tuple[bool, str | None]:
    """
    (cambiare?, nickname nuovo). `nome_base` è il nome senza nickname (nome
    visualizzato o utente). Nickname vietato: via il nickname, e se anche il
    nome di base è vietato un nome neutro. Nickname assente o pulito: si
    cambia solo se il nome di base è vietato e non c'è nickname.
    """
    base_vietato = trova(nome_base, filtro) is not None
    if nick:
        if trova(nick, filtro) is None:
            return False, None
        return True, NOME_SOSTITUTIVO if base_vietato else None
    return (True, NOME_SOSTITUTIVO) if base_vietato else (False, None)


def nome_pulito(membro: discord.Member, opz) -> str | None:
    """MOD-102: il nickname nuovo se il nome mostrato va ripulito (dehoist, simboli), altrimenti None."""
    attuale = membro.nick or membro.global_name or membro.name
    return pulisci_nome(attuale, dehoist=opz.dehoist, simboli=opz.simboli, sostitutivo=NOME_SOSTITUTIVO)


async def controlla_nome(membro: discord.Member) -> str | None:
    """
    Ripulisce il nome del membro se contiene una parola vietata. Restituisce
    cosa è stato fatto (per il log) o None. Rispetta moduli ed esenzioni.
    """
    guild = membro.guild
    if membro.bot or guild.owner_id == membro.id:
        return None
    if not await db.is_module_active_for_guild(guild.id, MODULE_AUTOMOD):
        return None
    filtro, opz = await opzioni_parole.filtro_del_server(guild.id)
    parole = opz.nick and not filtro.vuoto()
    if not parole and not (opz.dehoist or opz.simboli):
        return None
    impostazioni = await automod_advanced_repo.get_settings(guild.id)
    if is_member_exempt(membro, impostazioni, 0):
        return None
    cambia, nick = nuovo_nick(membro.nick, membro.global_name or membro.name, filtro) if parole else (False, None)
    motivo = await motivo_registro(membro, "reg_parole_odio_automod_nome_con_parola_vietata")
    if not cambia:  # MOD-102: nessuna parola vietata, si guarda la pulizia dei nomi
        nick = nome_pulito(membro, opz)
        cambia, motivo = nick is not None, await motivo_registro(membro, "reg_parole_odio_automod_pulizia_del_nome")
    if not cambia or nick == membro.nick:  # stesso nome: niente cambio, niente giro di eventi
        return None
    lingua_srv = await lingua_risposta(guild.id, pubblica=True)
    try:
        await membro.edit(nick=nick, reason=motivo)
        esito = t("amparole_nick_azzerato", lingua_srv) if nick is None else t("amparole_nick_cambiato", lingua_srv, nick=nick)
    except (discord.Forbidden, discord.HTTPException):
        esito = t("amparole_nick_fallito", lingua_srv)
    canale = await router.destinazione(guild, router.TIPO_AUTOMOD, impostazioni.log_channel_id)
    if canale is not None:
        embed = discord.Embed(title=t("amparole_nome_titolo", lingua_srv), color=discord.Color.orange())
        embed.add_field(name=t("modact_utente", lingua_srv), value=f"{membro.mention} ({membro.id})", inline=False)
        embed.add_field(name=t("traplog_azione", lingua_srv), value=esito, inline=False)
        await router.invia_a(canale, guild, router.TIPO_AUTOMOD, embed=embed)
    return esito


class ParoleOdioCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._giri: set[int] = set()  # server con un giro di pulizia in corso

    @commands.Cog.listener()
    async def on_member_join(self, membro: discord.Member) -> None:
        await controlla_nome(membro)

    @commands.Cog.listener()
    async def on_member_update(self, prima: discord.Member, dopo: discord.Member) -> None:
        if prima.nick != dopo.nick:
            await controlla_nome(dopo)

    @commands.Cog.listener()
    async def on_user_update(self, prima: discord.User, dopo: discord.User) -> None:
        if prima.global_name == dopo.global_name and prima.name == dopo.name:
            return
        for guild in dopo.mutual_guilds:
            membro = guild.get_member(dopo.id)
            if membro is not None:
                await controlla_nome(membro)

    # ================================================================
    # Comandi
    # ================================================================
    @comando_di_gruppo(
        "admin-automod", nome="stato", descrizione="Mostra come sono impostate le parole vietate.", sottogruppo=SOTTOGRUPPO
    )
    async def stato(self, interaction: discord.Interaction) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        o = await opzioni_parole.leggi(interaction.guild.id)
        od = await odio_opzioni.leggi(interaction.guild.id)
        lingua_ui = await lingua_interazione(interaction)
        righe = [
            t("amparole_st_base", lingua_ui, valore=t("amparole_st_accesa" if o.base else "amparole_st_spenta", lingua_ui)),
            t("amparole_st_proprie", lingua_ui, n=len(o.proprie)),
            t("amparole_st_lecite", lingua_ui, n=len(o.lecite)),
            t("amparole_st_nomi", lingua_ui, valore=t("amparole_st_acceso" if o.nick else "amparole_st_spento", lingua_ui)),
            t("amparole_st_blocco", lingua_ui, valore=t("amparole_st_acceso" if od.blocco else "amparole_st_spento", lingua_ui)),
            t("amparole_st_richiami", lingua_ui, soglia=od.soglia, minuti=od.minuti, timeout=od.timeout_minuti),
        ]
        await interaction.response.send_message("\n".join(righe), ephemeral=True)

    @comando_di_gruppo(
        "admin-automod", nome="base", descrizione="Accende o spegne la lista di base degli insulti d'odio.",
        sottogruppo=SOTTOGRUPPO,
    )
    @app_commands.describe(attiva="Accesa o spenta", conferma="Serve per spegnerla: scrivi true")
    async def base(self, interaction: discord.Interaction, attiva: bool, conferma: bool = False) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        try:
            await opzioni_parole.imposta_base(interaction.guild.id, attiva, conferma, interaction.user.id)
        except ValueError as errore:
            await interaction.response.send_message(await testo_per(interaction, "amparole_conferma", errore=testo_errore(errore, await lingua_interazione(interaction))), ephemeral=True)
            return
        await interaction.response.send_message(
            await testo_per(interaction, "paroleodio_lista_di_base_accesa") if attiva else await testo_per(interaction, "paroleodio_lista_di_base_spenta_gli"),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod", nome="parola", descrizione="Aggiunge o toglie una parola propria o una parola lecita.",
        sottogruppo=SOTTOGRUPPO,
    )
    @app_commands.describe(
        lista="Quale lista", azione="Aggiungi o rimuovi",
        testo="La parola (da 3 a 60 caratteri): vale anche con cifre, accenti e lettere separate",
    )
    @app_commands.choices(lista=LISTE, azione=AZIONI)
    async def parola(
        self,
        interaction: discord.Interaction,
        lista: app_commands.Choice[str],
        azione: app_commands.Choice[str],
        testo: app_commands.Range[str, 3, opzioni_parole.MAX_LUNGHEZZA_VOCE],
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        guild_id, autore = interaction.guild.id, interaction.user.id
        try:
            if azione.value == "aggiungi":
                fatto = await opzioni_parole.aggiungi_voce(guild_id, lista.value, testo, autore)
                messaggio = await testo_per(interaction, "amparole_aggiunta" if fatto else "amparole_gia_c_era")
            else:
                fatto = await opzioni_parole.rimuovi_voce(guild_id, lista.value, testo, autore)
                messaggio = await testo_per(interaction, "amparole_rimossa" if fatto else "amparole_non_in_lista")
        except ValueError as errore:
            messaggio = testo_errore(errore, await lingua_interazione(interaction))
        await interaction.response.send_message(messaggio, ephemeral=True)

    @comando_di_gruppo(
        "admin-automod", nome="nomi", descrizione="Controlla nickname e nomi visualizzati all'ingresso e al cambio.",
        sottogruppo=SOTTOGRUPPO,
    )
    @app_commands.describe(
        attiva="Controllo delle parole vietate nei nomi: acceso o spento",
        dehoist="Toglie i simboli all'inizio dei nomi (spento di base)",
        simboli="Ripulisce lettere decorative, testo impilato e caratteri invisibili (spento di base)",
        applica_ora="Ripulisce ora anche i membri già nel server (al massimo 1.000 per volta)",
    )
    async def nomi(
        self,
        interaction: discord.Interaction,
        attiva: bool,
        dehoist: bool | None = None,
        simboli: bool | None = None,
        applica_ora: bool = False,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        guild = interaction.guild
        if applica_ora and guild.id in self._giri:
            await interaction.response.send_message(await testo_per(interaction, "paroleodio_giro_in_corso"), ephemeral=True)
            return
        await opzioni_parole.imposta_nick(guild.id, attiva, interaction.user.id)
        await opzioni_parole.imposta_pulizia_nomi(guild.id, dehoist, simboli, interaction.user.id)
        messaggio = await testo_per(interaction, "paroleodio_controllo_dei_nomi_acceso") if attiva else await testo_per(interaction, "paroleodio_controllo_dei_nomi_spento")
        if not applica_ora:
            await interaction.response.send_message(messaggio, ephemeral=True)
            return
        self._giri.add(guild.id)  # segnato prima del primo await lento: due comandi insieme non fanno due giri
        await interaction.response.defer(ephemeral=True)
        try:
            fatti = await self._giro_pulizia(guild)
        finally:
            self._giri.discard(guild.id)
        await interaction.followup.send(f"{messaggio}\n" + await testo_per(interaction, "paroleodio_giro_fatto", n=fatti, tetto=MAX_MEMBRI_GIRO), ephemeral=True)

    @comando_di_gruppo(
        "admin-automod", nome="avviso", descrizione="Avvisa chi si vede cancellare un messaggio dall'AutoMod.",
    )
    @app_commands.describe(
        attivo="Acceso (di base) o spento",
        testo=f"Testo del DM (max {automod_avviso.MAX_TESTO}): {{server}} {{canale}} {{regole}} {{utente}}; «-» = predefinito",
    )
    async def avviso(
        self,
        interaction: discord.Interaction,
        attivo: bool | None = None,
        testo: app_commands.Range[str, 1, automod_avviso.MAX_TESTO] | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        guild_id = interaction.guild.id
        if attivo is not None or testo is not None:
            await automod_avviso.imposta(
                guild_id, attivo, ("" if testo.strip() == "-" else testo) if testo is not None else None, interaction.user.id
            )
        opz = await automod_avviso.leggi(guild_id)
        stato = await testo_per(interaction, "automod_avviso_stato_acceso" if opz.attivo else "automod_avviso_stato_spento")
        corpo = opz.testo or await testo_per(interaction, "automod_avviso_testo_base")
        await interaction.response.send_message(
            await testo_per(interaction, "automod_avviso_riepilogo", stato=stato, testo=corpo[:600]),
            ephemeral=True, allowed_mentions=discord.AllowedMentions.none(),
        )

    async def _giro_pulizia(self, guild: discord.Guild) -> int:
        """MOD-102: ripulisce i nomi dei membri gia' dentro, con tetto e pausa tra una modifica e l'altra."""
        opz = await opzioni_parole.leggi(guild.id)
        if not (opz.dehoist or opz.simboli):
            return 0
        me = guild.me
        if me is None or not me.guild_permissions.manage_nicknames:
            return 0  # senza il permesso ogni modifica sarebbe un rifiuto
        impostazioni = await automod_advanced_repo.get_settings(guild.id)
        fatti = tentativi = 0
        for membro in list(guild.members):
            if tentativi >= MAX_MEMBRI_GIRO:  # il tetto vale per le richieste a Discord, riuscite o no
                break
            if membro.bot or membro.id == guild.owner_id or is_member_exempt(membro, impostazioni, 0):
                continue
            if membro.top_role >= me.top_role:
                continue  # alla pari o sopra il bot: Discord rifiuterebbe
            nick = nome_pulito(membro, opz)
            if nick is None or nick == membro.nick:
                continue
            tentativi += 1
            try:
                await membro.edit(nick=nick, reason=await motivo_registro(guild, "reg_parole_odio_automod_pulizia_del_nome"))
                fatti += 1
            except discord.HTTPException:  # Forbidden compreso
                pass
            await asyncio.sleep(PAUSA_GIRO)
        return fatti

    @comando_di_gruppo(
        "admin-automod", nome="blocco", descrizione="Blocco preventivo delle frasi d'odio.",
        sottogruppo=SOTTOGRUPPO,
    )
    @app_commands.describe(
        attivo="Acceso o spento",
        messaggio="Testo del blocco (max 150); «-» = predefinito",
    )
    async def blocco(
        self,
        interaction: discord.Interaction,
        attivo: bool | None = None,
        messaggio: app_commands.Range[str, 1, odio_opzioni.MAX_MESSAGGIO] | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        await interaction.response.defer(ephemeral=True)
        testo = None if messaggio is None else ("" if messaggio.strip() == "-" else messaggio)
        await odio_opzioni.imposta_blocco(interaction.guild.id, attivo, testo, interaction.user.id)
        opz = await odio_opzioni.leggi(interaction.guild.id)
        riuscito, avviso = await sincronizza_blocco(interaction.guild, opz)
        if attivo and not riuscito:  # su Discord la regola non c'e': l'impostazione non resta accesa
            await odio_opzioni.imposta_blocco(interaction.guild.id, False, None, interaction.user.id)
            opz = await odio_opzioni.leggi(interaction.guild.id)
        lingua_ui = await lingua_interazione(interaction)
        stato = t(
            "amparole_blocco_non_acceso" if attivo and not riuscito
            else ("amparole_st_acceso" if opz.blocco else "amparole_st_spento"), lingua_ui,
        )
        riga = t("amparole_blocco_riga", lingua_ui, stato=stato, testo=opz.messaggio)
        await interaction.followup.send(f"{riga}\n{avviso}" if avviso else riga, ephemeral=True)

    @comando_di_gruppo(
        "admin-automod", nome="richiami", descrizione="Richiami per parole d'odio prima del timeout.",
        sottogruppo=SOTTOGRUPPO,
    )
    @app_commands.describe(
        richiami="Quanti (3)", minuti="In quanti minuti (60)", timeout="Minuti di timeout (60)",
    )
    async def richiami(
        self,
        interaction: discord.Interaction,
        richiami: app_commands.Range[int, 1, odio_opzioni.MAX_SOGLIA] | None = None,
        minuti: app_commands.Range[int, 1, odio_opzioni.MAX_MINUTI] | None = None,
        timeout: app_commands.Range[int, 1, odio_opzioni.MAX_TIMEOUT_MINUTI] | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        await odio_opzioni.imposta_richiami(interaction.guild.id, richiami, minuti, timeout, interaction.user.id)
        o = await odio_opzioni.leggi(interaction.guild.id)
        await interaction.response.send_message(
            await testo_per(interaction, "paroleodio_richiami_in_minuti_portano_un", soglia=o.soglia, minuti=o.minuti, timeout_minuti=o.timeout_minuti), ephemeral=True
        )

    @comando_di_gruppo(
        "owner",
        nome="parole-odio",
        descrizione="Libreria delle parole.",
    )
    @app_commands.describe(azione="Cosa fare", testo="La variante", lingua="Lingua, es. it", codice="Codice TOTP")
    @app_commands.choices(azione=AZIONI_LIBRERIA)
    async def libreria(
        self,
        interaction: discord.Interaction,
        azione: app_commands.Choice[str],
        testo: app_commands.Range[str, 3, opzioni_parole.MAX_LUNGHEZZA_VOCE] | None = None,
        lingua: app_commands.Range[str, 2, 8] | None = None, codice: CodiceTotp | None = None,
    ) -> None:
        if interaction.user.id != config.OWNER_ID:
            await interaction.response.send_message(await testo_per(interaction, "paroleodio_solo_il_proprietario_del_bot"), ephemeral=True)
            return
        if azione.value != "elenca" and not await owner_totp.richiedi(interaction, codice, leggero=True):
            return
        await interaction.response.send_message(await self._libreria(azione.value, testo, lingua), ephemeral=True)

    @staticmethod
    async def _libreria(azione: str, testo: str | None, lingua: str | None) -> str:
        if azione == "elenca":
            conti = await odio_libreria_repo.conta_per_stato()
            # Prima le condivise (da approvare per renderle certe), poi le candidate.
            condivise = await odio_libreria_repo.elenca(STATO_CONDIVISA, 15)
            candidate = await odio_libreria_repo.elenca(STATO_CANDIDATA, 10)
            righe = [f"{s}: {conti.get(s, 0)}" for s in STATI]
            righe += [
                f"[{stato}] `{p.variante.replace(chr(96), '')}` ({p.lingua or '?'}) — {p.server} server"
                for stato, elenco in (("condivisa", condivise), ("candidata", candidate)) for p in elenco
            ]
            return "\n".join(righe)[:1900]
        variante = pulisci_variante(testo or "")
        if variante is None:
            return "Serve una variante di 1 o 2 parole, da 3 a 60 caratteri."
        if azione == "aggiungi":
            await odio_libreria_repo.aggiungi_base(variante, pulisci_lingua(lingua or ""))
            libreria_odio.svuota()
            return "Aggiunta: vale subito in tutti i server."
        stato = STATO_APPROVATA if azione == "approva" else STATO_RIFIUTATA
        if not await odio_libreria_repo.imposta_stato(variante, stato):
            return "Questa variante non è in libreria."
        libreria_odio.svuota()
        return "Approvata: ora è certa in tutti i server (si cancella senza chiedere all'AI)." if stato == STATO_APPROVATA else "Rifiutata: non varrà mai in nessun server."

    @comando_di_gruppo(
        "admin-automod", nome="prova", descrizione="Prova un testo contro le parole vietate, senza agire.",
        sottogruppo=SOTTOGRUPPO,
    )
    @app_commands.describe(testo="Il testo da provare")
    async def prova(
        self, interaction: discord.Interaction, testo: app_commands.Range[str, 1, MAX_PROVA]
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        trovato = await opzioni_parole.trova_nel_testo(interaction.guild.id, testo)
        letto = normalizza(testo).replace("`", "")[:300]
        if trovato is None:
            esito = await testo_per(interaction, "amparole_nessuna")
        else:
            esito = await testo_per(interaction, "amparole_scatterebbe", voce=trovato.voce.replace("`", ""), modo=trovato.modo)
        await interaction.response.send_message(await testo_per(interaction, "amparole_letto", esito=esito, letto=letto), ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ParoleOdioCog(bot))
