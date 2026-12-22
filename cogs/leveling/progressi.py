"""
cogs/leveling/progressi.py
==========================
/level progressi: una finestra con un menu (missioni del giorno, della settimana e del server, traguardi,
serie di giorni con protezione, pass di 90 giorni con traccia premium, profilo globale). /admin-livelli
progressi: lo staff li accende e sceglie l'obiettivo del server. Le monete le accredita
core/economia/progressi_service.py in modo atomico.
Funzioni coperte: SPEC §23.17 (NF-41, D49, D51), ECO-143 (registro delle missioni attive),
ECO-151 (traguardi come medaglie), ECO-157 (promemoria della serie)
Dipende da: core/economia/progressi_service.py, core/economia/progressi_logic.py
"""

from __future__ import annotations


import io

import discord
from discord import app_commands
from discord.ext import commands

from cogs.leveling.leveling import _comando_rifiutato
from core import progressi_service as servizio
from core.command_groups import CogConGruppi, comando_di_gruppo
from core.i18n import lingua_interazione, t, testo_per
from core.profile_logic import PER_ID, nome_oggetto
from core.rank_card_image import DatiProfilo, render_profile_card
from core.repositories.leveling_repo import leveling_repo
from core.safe_image import run_image_task
from core.progressi_logic import (
    TRAGUARDI,
    MISSIONI_GIORNO,
    MISSIONI_SERVER,
    MISSIONI_SETTIMANA,
    OBIETTIVO_SERVER_MAX,
    OBIETTIVO_SERVER_MIN,
    PASS_PREZZO_PREMIUM,
    PREMI_SERIE,
    SCUDI_MAX,
    SCUDO_PREZZO,
    SERIE_LIMITE_ORE,
    TRAGUARDO_PER_CHIAVE,
    ProfiloGlobale,
    lunedi_di,
    minimo_partecipazione,
    prossima_tappa,
    scade_tra_ore,
    serie_attuale,
    stagione_di,
    stato_missione,
    stato_missione_server,
    testo_pass,
    testo_profilo_globale,
    testo_traguardi,
)
from core.ui_base import BaseView

# (sezione, chiave del suo nome): il nome si traduce dove si mostra.
MENU = (
    ("missioni", "progressi_menu_missioni"),
    ("traguardi", "progressi_menu_traguardi"),
    ("serie", "progressi_menu_serie"),
    ("pass", "progressi_menu_pass"),
    ("globale", "progressi_menu_globale"),
)
TITOLI = dict(MENU)
CHIAVE_SPENTO = "progressi_spento"  # «Missioni, serie, traguardi e pass sono spenti su questo server...»


def _testo_nuovi(nuovi: tuple[str, ...], lingua: str = "it") -> str:
    if not nuovi:
        return ""
    return t("progressi_nuovi_traguardi", lingua, elenco=", ".join(
        f"{TRAGUARDO_PER_CHIAVE[c].emoji} {t(f'progressi_traguardo_{c}', lingua)}" for c in nuovi if c in TRAGUARDO_PER_CHIAVE
    ))


def _testo_oggetti(oggetti: tuple[str, ...], lingua: str = "it") -> str:
    if not oggetti:
        return ""
    return t("progressi_nuovi_oggetti", lingua, elenco=", ".join(
        f"{PER_ID[i].emoji or '🎨'} {nome_oggetto(PER_ID[i], lingua)}" for i in oggetti if i in PER_ID
    ))


# ---------------------------------------------------------------- le schede
async def _scheda_missioni(guild_id: int, user_id: int, lingua: str = "it") -> tuple[str, bool]:
    """(testo, c'è qualcosa da riscuotere)."""
    repo = servizio.progressi_repo
    await servizio.svuota(guild_id, user_id)
    oggi = servizio._oggi()
    lunedi = lunedi_di(oggi)
    giorno = await repo.missioni_di(guild_id, user_id, oggi)
    settimana = await repo.missioni_di(guild_id, user_id, lunedi)
    base = await servizio.obiettivo_server_base(guild_id)
    fatte = await repo.server_riscattate(guild_id, user_id, lunedi)
    pronto = any(
        giorno.get(m.chiave, (0, False))[0] >= m.obiettivo and not giorno.get(m.chiave, (0, False))[1]
        for m in MISSIONI_GIORNO
    ) or any(
        settimana.get(m.chiave, (0, False))[0] >= m.obiettivo and not settimana.get(m.chiave, (0, False))[1]
        for m in MISSIONI_SETTIMANA
    )
    righe_server = []
    for ms in MISSIONI_SERVER:
        totale, _ = await repo.totale_server(guild_id, lunedi, ms.personale, minimo_partecipazione(ms))
        mio = settimana.get(ms.personale, (0, False))[0]
        righe_server.append(stato_missione_server(ms, base, totale, mio, ms.chiave in fatte, lingua))
        if "🎁" in righe_server[-1]:
            pronto = True
    testo = (
        t("progressi_sezione_oggi", lingua) + "\n"
        + "\n".join(stato_missione(m, *giorno.get(m.chiave, (0, False)), lingua) for m in MISSIONI_GIORNO)
        + "\n\n" + t("progressi_sezione_settimana", lingua) + "\n"
        + "\n".join(stato_missione(m, *settimana.get(m.chiave, (0, False)), lingua) for m in MISSIONI_SETTIMANA)
        + "\n\n" + t("progressi_sezione_server", lingua) + "\n"
        + "\n".join(righe_server)
    )
    return testo, pronto


async def _scheda_serie(guild_id: int, user_id: int, lingua: str = "it") -> tuple[str, bool]:
    """(testo, promemoria acceso)."""
    serie, record, ultima, scudi, promemoria = await servizio.progressi_repo.serie_di(guild_id, user_id)
    adesso = servizio._adesso()
    attuale = serie_attuale(serie, ultima, scudi, adesso)
    righe = [
        t("progressi_serie_attuale", lingua, attuale=attuale, record=record),
        t("progressi_serie_regola", lingua, ore=SERIE_LIMITE_ORE),
        t("progressi_serie_scudi", lingua, scudi=scudi, massimo=SCUDI_MAX, prezzo=SCUDO_PREZZO),
    ]
    resta = scade_tra_ore(ultima, scudi, adesso) if attuale else None
    if resta is not None:
        righe.append(t("progressi_serie_azzera", lingua, ore=int(resta)))
    tappa = prossima_tappa(attuale)
    righe.append(t(
        "progressi_serie_premi", lingua,
        elenco=", ".join(f"{giorni} {PER_ID[o].emoji or '🎨'}" for giorni, o in sorted(PREMI_SERIE.items())),
        seguito=t("progressi_serie_prossimo", lingua, n=tappa - attuale) if tappa else t("progressi_serie_tutti", lingua),
    ))
    righe.append(t("progressi_serie_promemoria_acceso" if promemoria else "progressi_serie_promemoria_spento", lingua))
    return "\n".join(righe), promemoria


async def _scheda_pass(guild_id: int, user_id: int, booster: bool, lingua: str = "it") -> tuple[str, int, bool]:
    """(testo, livelli da riscuotere, traccia premium aperta)."""
    chiave, _, fine = stagione_di(servizio._oggi())
    await servizio.svuota(guild_id, user_id)
    xp, liberi, premium_riscossi, premium = await servizio.progressi_repo.stato_pass(guild_id, user_id, chiave)
    from core.progressi_logic import livelli_raggiunti

    da_riscuotere = max(0, livelli_raggiunti(xp) - liberi) + (
        max(0, livelli_raggiunti(xp) - premium_riscossi) if premium else 0
    )
    return testo_pass(xp, liberi, premium_riscossi, premium, fine, booster, lingua), da_riscuotere, premium


# ---------------------------------------------------------------- la finestra
class VistaProgressi(BaseView):
    """Un menu per le sezioni e i bottoni di quella aperta. Lo usa solo chi l'ha aperta."""

    def __init__(
        self, autore_id: int, sezione: str, *, riscuotibile=False, premium=True, promemoria=False, lingua: str = "it"
    ) -> None:
        super().__init__(timeout=300)
        self.autore_id = autore_id
        self.sezione = sezione
        menu = discord.ui.Select(
            placeholder=t("progressi_cosa_vuoi_vedere", lingua),
            options=[discord.SelectOption(label=t(chiave_nome, lingua), value=chiave, default=chiave == sezione) for chiave, chiave_nome in MENU],
        )
        menu.callback = self._scelta
        self.add_item(menu)
        if sezione in ("missioni", "pass"):
            self._bottone(t("progressi_btn_riscuoti", lingua), discord.ButtonStyle.success, self._riscuoti, disabled=not riscuotibile)
        if sezione == "pass" and not premium:
            self._bottone(t("progressi_btn_apri_premium", lingua), discord.ButtonStyle.primary, self._apri_premium)
        if sezione == "serie":
            self._bottone(t("progressi_btn_scudo", lingua, prezzo=SCUDO_PREZZO), discord.ButtonStyle.primary, self._scudo)
            self._bottone(
                t("progressi_btn_promemoria_spegni" if promemoria else "progressi_btn_promemoria_accendi", lingua),
                discord.ButtonStyle.secondary,
                self._promemoria,
            )

    def _bottone(self, etichetta: str, stile, callback, disabled: bool = False) -> None:
        bottone = discord.ui.Button(label=etichetta, style=stile, disabled=disabled)
        bottone.callback = callback
        self.add_item(bottone)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        return interaction.user.id == self.autore_id

    async def _aggiorna(self, interaction: discord.Interaction, sezione: str, avviso: str | None = None) -> None:
        embed, vista = await costruisci(interaction.guild, interaction.user, sezione, await lingua_interazione(interaction))
        await interaction.response.edit_message(embed=embed, view=vista)
        if avviso:
            await interaction.followup.send(avviso, ephemeral=True)

    async def _scelta(self, interaction: discord.Interaction) -> None:
        await self._aggiorna(interaction, interaction.data["values"][0])

    async def _riscuoti(self, interaction: discord.Interaction) -> None:
        guild, utente = interaction.guild, interaction.user
        lingua = await lingua_interazione(interaction)
        if not await servizio.attivo(guild.id):
            await interaction.response.send_message(t(CHIAVE_SPENTO, lingua), ephemeral=True)
            return
        if self.sezione == "missioni":
            esito = await servizio.riscatta_missioni(guild.id, utente.id)
            testo = t("progressi_riscossi_missioni", lingua, monete=esito.monete, n=esito.quanti) + _testo_nuovi(esito.traguardi_nuovi, lingua)
            vuoto = esito.quanti == 0
        else:
            esito, nuovi = await servizio.riscatta_pass(guild.id, utente.id)
            livelli = esito.livelli_liberi + esito.livelli_premium
            testo = (
                t("progressi_riscossi_pass", lingua, monete=esito.monete, n=livelli)
                + _testo_oggetti(esito.oggetti, lingua) + _testo_nuovi(nuovi, lingua)
            )
            vuoto = esito.vuoto
        if vuoto:
            await interaction.response.send_message(await testo_per(interaction, "progressi_non_c_e_niente_da"), ephemeral=True)
            return
        await self._aggiorna(interaction, self.sezione, testo)

    async def _apri_premium(self, interaction: discord.Interaction) -> None:
        guild, utente = interaction.guild, interaction.user
        lingua = await lingua_interazione(interaction)
        if not await servizio.attivo(guild.id):
            await interaction.response.send_message(t(CHIAVE_SPENTO, lingua), ephemeral=True)
            return
        booster = getattr(utente, "premium_since", None) is not None
        esito, nuovi = await servizio.sblocca_premium(guild.id, utente.id, booster)
        if esito == "saldo":
            await interaction.response.send_message(
                await testo_per(interaction, "progressi_servono_coin_oppure_il_boost", prezzo=PASS_PREZZO_PREMIUM), ephemeral=True
            )
            return
        if esito == "gia":
            await interaction.response.send_message(await testo_per(interaction, "progressi_la_traccia_premium_e_gia"), ephemeral=True)
            return
        await self._aggiorna(
            interaction, "pass",
            t("progressi_premium_aperta_boost" if booster else "progressi_premium_aperta", lingua) + _testo_nuovi(nuovi, lingua),
        )

    async def _scudo(self, interaction: discord.Interaction) -> None:
        guild, utente = interaction.guild, interaction.user
        lingua = await lingua_interazione(interaction)
        if not await servizio.attivo(guild.id):
            await interaction.response.send_message(t(CHIAVE_SPENTO, lingua), ephemeral=True)
            return
        esito = await servizio.compra_scudo(guild.id, utente.id)
        if esito == "pieno":
            await interaction.response.send_message(await testo_per(interaction, "progressi_hai_gia_scudi_e_il", massimo=SCUDI_MAX), ephemeral=True)
        elif esito == "saldo":
            await interaction.response.send_message(await testo_per(interaction, "progressi_servono_coin", prezzo=SCUDO_PREZZO), ephemeral=True)
        else:
            await self._aggiorna(interaction, "serie", t("progressi_scudo_comprato", lingua, prezzo=SCUDO_PREZZO))

    async def _promemoria(self, interaction: discord.Interaction) -> None:
        guild, utente = interaction.guild, interaction.user
        *_, acceso = await servizio.progressi_repo.serie_di(guild.id, utente.id)
        await servizio.imposta_promemoria(guild.id, utente.id, not acceso)
        await self._aggiorna(
            interaction, "serie",
            await testo_per(interaction, "progressi_promemoria_acceso_ok" if not acceso else "progressi_promemoria_spento_ok"),
        )


async def costruisci(guild: discord.Guild, utente: discord.abc.User, sezione: str, lingua: str = "it") -> tuple[discord.Embed, VistaProgressi]:
    """L'embed della sezione e la finestra con i suoi bottoni."""
    colore = discord.Color.gold()
    if sezione == "globale":
        server, massimo, record, traguardi = await servizio.progressi_repo.profilo_globale(utente.id)
        xp_totale, livello_globale = await servizio.progressi_repo.xp_globale(utente.id)
        testo = testo_profilo_globale(ProfiloGlobale(server, massimo, record, traguardi, xp_totale, livello_globale), lingua)
        return discord.Embed(title=t(TITOLI[sezione], lingua), description=testo, color=colore), VistaProgressi(utente.id, sezione, lingua=lingua)
    if not await servizio.attivo(guild.id):
        return discord.Embed(title=t(TITOLI[sezione], lingua), description=t(CHIAVE_SPENTO, lingua), color=colore), VistaProgressi(utente.id, sezione, lingua=lingua)
    riscuotibile, premium, promemoria = False, True, False
    if sezione == "missioni":
        testo, riscuotibile = await _scheda_missioni(guild.id, utente.id, lingua)
    elif sezione == "traguardi":
        await servizio.valuta_traguardi(guild.id, utente.id)
        testo = testo_traguardi(await servizio.progressi_repo.traguardi_di(guild.id, utente.id), lingua)
    elif sezione == "serie":
        testo, promemoria = await _scheda_serie(guild.id, utente.id, lingua)
    else:
        booster = getattr(utente, "premium_since", None) is not None
        testo, da_riscuotere, premium = await _scheda_pass(guild.id, utente.id, booster, lingua)
        riscuotibile = da_riscuotere > 0
    embed = discord.Embed(title=t(TITOLI[sezione], lingua), description=testo[:4000], color=colore)
    return embed, VistaProgressi(
        utente.id, sezione, riscuotibile=riscuotibile, premium=premium, promemoria=promemoria, lingua=lingua
    )


async def carta_globale(utente: discord.abc.User, lingua: str = "it") -> bytes:
    """LIV-089: la card del profilo con i dati di tutti i server (livello da XP sommati, monete, traguardi). Pillow fuori dal ciclo."""
    repo = servizio.progressi_repo
    server, massimo, record, traguardi = await repo.profilo_globale(utente.id)
    xp_totale, livello = await repo.xp_globale(utente.id)
    try:
        avatar = await utente.display_avatar.read()
    except Exception:  # anche errori di rete: la card esce senza avatar
        avatar = None
    dati = DatiProfilo(
        nome=utente.display_name, presentazione=t("progressi_carta_presentazione", lingua, server=server, massimo=massimo, record=record), livello=livello,
        xp_totale=xp_totale, posizione=None, coin=await repo.monete_globali(utente.id), collezione=traguardi, collezione_totale=len(TRAGUARDI),
    )
    return await run_image_task(render_profile_card, dati, avatar, await leveling_repo.get_sfondo_card(utente.id))


class ProgressiCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        await super().cog_load()
        servizio.avvia(self.bot)

    async def cog_unload(self) -> None:
        await servizio.ferma()
        await super().cog_unload()

    @comando_di_gruppo(
        "level",
        nome="progressi",
        descrizione="Missioni, serie, traguardi e pass di 90 giorni, in un menu.",
    )
    @app_commands.describe(carta="Sì = il tuo profilo globale come immagine, uguale in tutti i server")
    async def progressi(self, interaction: discord.Interaction, carta: bool = False) -> None:
        if await _comando_rifiutato(interaction):
            return
        if carta:  # LIV-089
            await interaction.response.defer(ephemeral=True)
            png = await carta_globale(interaction.user, await lingua_interazione(interaction))
            await interaction.followup.send(file=discord.File(io.BytesIO(png), filename="profilo-globale.png"), ephemeral=True)
            return
        embed, vista = await costruisci(interaction.guild, interaction.user, "missioni", await lingua_interazione(interaction))
        await interaction.response.send_message(embed=embed, view=vista, ephemeral=True)

    @comando_di_gruppo(
        "admin-livelli",
        nome="progressi",
        descrizione="Accende o spegne missioni, serie, traguardi e pass, e fissa l'obiettivo del server.",
    )
    @app_commands.describe(
        attivo="Sì per accenderli (i premi sono monete e oggetti), no per spegnerli",
        obiettivo_server=f"Messaggi della settimana per la missione di tutto il server ({OBIETTIVO_SERVER_MIN}-{OBIETTIVO_SERVER_MAX})",
    )
    async def progressi_staff(
        self,
        interaction: discord.Interaction,
        attivo: bool | None = None,
        obiettivo_server: app_commands.Range[int, OBIETTIVO_SERVER_MIN, OBIETTIVO_SERVER_MAX] | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        guild = interaction.guild
        righe = []
        if attivo is not None:
            await servizio.imposta_attivo(guild.id, attivo, interaction.user.id)
            righe.append(await testo_per(interaction, "progressi_staff_accesi" if attivo else "progressi_staff_spenti"))
        if obiettivo_server is not None:
            await servizio.imposta_obiettivo_server(guild.id, obiettivo_server, interaction.user.id)
            righe.append(await testo_per(interaction, "progressi_staff_obiettivo", n=obiettivo_server))
        if not righe:
            righe.append(await testo_per(
                interaction, "progressi_staff_stato_acceso" if await servizio.attivo(guild.id) else "progressi_staff_stato_spento",
                n=await servizio.obiettivo_server_base(guild.id),
            ))
        await interaction.response.send_message("\n".join(righe), ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ProgressiCog(bot))
