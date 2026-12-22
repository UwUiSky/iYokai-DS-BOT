"""
cogs/ai/voce.py
===============
La voce di Yokai: veri messaggi vocali di Discord scritti dal bot, con sotto «Trascrivi» e «Nella mia lingua»
(vedono la risposta solo chi preme, nella lingua del loro client); `/admin-ai voce imposta|parla`, `/ai parla`,
saluti a voce nei canali scelti, voce nei ticket (saluto all'apertura, sollecito e risposte standard; interruttore `ticket`). La voce nella radio dei canali vocali sta in core/musica/voce_radio.py (interruttore `radio`). Il menu «Trascrivi vocale» sui vocali delle persone sta nell'app (cogs/user_app/voce_app.py). Senza motore vocale il bot manda
solo il testo. Il motore si accende da `.env` (VOCE_MODELLO_DIR).
Funzioni coperte: SPEC §14.19, §25.102, §25.103, §25.104, §25.105, ticket (AI-R-109..112, D22)
"""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime, timezone

import discord
from discord import app_commands
from discord.ext import commands

from cogs.ai._comune import NESSUNA_MENZIONE, SOTTO_AI, chiedi, registra_modulo_ai, taglia
from cogs.ai.traduzione import istruzioni_traduzione
from core import altre_impostazioni_servizio as altre_servizio
from core.allegati_cancello import leggi_allegato
from core import voice_saluti_logic as saluti
from core.ai_guardrail_logic import richiesta_vietata
from core.ai_servizio import RichiestaAI
from core.ai_testi_logic import LINGUE, riconosci_lingua
from core.command_groups import CogConGruppi, comando_di_gruppo
from core.giro_periodico import giro_periodico
from core.automod_parole_opzioni import trova_nel_testo
from core.discord_raw import VocaleTroppoGrande, invia_vocale
from core.nsfw_bot import e_istanza_nsfw
from core import voce_eventi_logic as eventi
from core.voice_sintesi import LINGUE_KOKORO
from core.repositories.ai_repo import ai_repo
from core.repositories.ai_voce_repo import ai_voce_repo
from core.trascrizione import trascrittore, vocale_accettabile
from core.voice_client import servizio_voce
from core.voice_profile import TONI, profilo, tono_consentito
from core import voice_text_logic as voice_text
from core.voice_text_logic import taglia_alla_frase
from core.voice_ticket_logic import TONO_TICKET, frase_apertura
from core.ui_base import BaseView
from core.i18n import ErroreTesto, lingua_interazione, lingua_risposta, t, testo_per

logger = logging.getLogger("iyokai.ai_voce")

SOTTO_VOCE = ("voce", "La voce di Yokai: vocali del bot")
MAX_TESTO = 300
COOLDOWN_UTENTE = 30.0
MAX_AL_GIORNO = 20
# Gli eventi che si possono accendere da comando (man mano che sono agganciati).
NOMI_EVENTI = {
    "saluti": "Saluti", "benvenuto": "Benvenuto", "compleanno": "Compleanni", "livello": "Livelli",
    "giveaway": "Giveaway", "promemoria": "Promemoria", "buongiorno": "Buongiorno", "dungeon": "Dungeon", "boss": "Boss",
    "ticket": "Ticket", "radio": "Radio", "annunci": "Annunci dei brani",
}
SCELTE_EVENTI = [app_commands.Choice(name=n, value=v) for v, n in NOMI_EVENTI.items()]
SPENTA = "ai_voce_spenta"  # chiave del testo: si traduce al momento dell'uso


_RECENTI_APP: dict[int, list[float]] = {}  # il limite per utente dove il cog della voce non c'è (iYokai App)


def limite_utente(recenti: dict[int, list[float]], user_id: int, lingua: str = "it") -> str | None:
    """Una voce ogni 30 secondi e al massimo 20 al giorno per persona; None se può parlare (e lo segna)."""
    ora = time.monotonic()
    colpi = [x for x in recenti.get(user_id, []) if ora - x < 86400]
    if colpi and ora - colpi[-1] < COOLDOWN_UTENTE:
        return t("ai_voce_aspetta_secondi", lingua, secondi=int(COOLDOWN_UTENTE - (ora - colpi[-1])) + 1)
    if len(colpi) >= MAX_AL_GIORNO:
        return t("ai_voce_hai_usato_la_voce_abbastanza_per", lingua)
    recenti[user_id] = [*colpi, ora]
    return None


async def controlla_testo(guild_id: int, testo: str) -> str | None:
    """I filtri del server prima di diventare voce: parole vietate. Chiave del testo da dire, o None."""
    cfg = await ai_repo.get_config(guild_id)
    if richiesta_vietata(testo, cfg.parole_vietate) is not None:
        return "ai_voce_testo_non_trasformabile"
    return None


async def vocale_in_privato(bot, utente: discord.abc.User, testo: str, *, guild_id: int | None, lingua_ui: str) -> str:
    """Il vocale arriva nei messaggi privati di chi l'ha chiesto (mai nel canale). Torna il testo da mostrare a chi ha chiesto:
    fatto, oppure il motivo (voce spenta nel server, lingua senza voce, troppo presto, messaggi privati chiusi)."""
    if guild_id is not None and not (await ai_voce_repo.config(guild_id)).attiva:
        return t("ai_voce_la_voce_di_yokai_non_e_accesa_in", lingua_ui)
    lingua = riconosci_lingua(testo)
    if not servizio_voce().sa_fare(lingua):
        return t(SPENTA, lingua_ui)
    cog = bot.get_cog("AiVoceCog")
    errore = limite_utente(cog._recenti if cog is not None else _RECENTI_APP, utente.id, lingua_ui)
    if errore:
        return errore
    try:
        dm = await utente.create_dm()
        partito = await parla(bot, dm, testo, "PUBLIC", guild_id=guild_id, chi=utente, lingua=lingua)
    except discord.HTTPException:  # messaggi privati chiusi: nessun errore, risposta chiara
        return t("ai_voce_dm_chiuso", lingua_ui)
    return t("ai_voce_privato_fatto" if partito else SPENTA, lingua_ui)


async def leggi_ad_alta_voce(interaction: discord.Interaction, messaggio: discord.Message) -> None:
    """Menu «Leggi ad alta voce» (accessibilità): il testo del messaggio (al massimo 300 caratteri) diventa un vocale nei privati
    di chi preme. Il testo di un'altra persona è solo un dato da leggere: passa dai filtri del server e dal limite per utente."""
    testo = messaggio.content or next((e.description for e in messaggio.embeds if e.description), "")
    testo = taglia_alla_frase(testo.strip(), MAX_TESTO)
    lingua_ui = await lingua_interazione(interaction)
    if len(testo) < 3:
        await interaction.response.send_message(t("ai_voce_niente_da_leggere", lingua_ui), ephemeral=True)
        return
    if interaction.guild_id is not None:
        errore = await controlla_testo(interaction.guild_id, testo)
        if errore:
            await interaction.response.send_message(t(errore, lingua_ui), ephemeral=True)
            return
    await interaction.response.defer(ephemeral=True)
    await interaction.followup.send(
        await vocale_in_privato(interaction.client, interaction.user, testo, guild_id=interaction.guild_id, lingua_ui=lingua_ui),
        ephemeral=True, allowed_mentions=NESSUNA_MENZIONE,
    )


def lingua_del_client(interaction: discord.Interaction) -> str:
    """Il codice lingua (due lettere) del client di chi preme; se non è tra quelle note, inglese."""
    return eventi.codice_lingua(interaction.locale)


async def parla(
    bot: commands.Bot, canale: discord.abc.Messageable, testo: str, contesto: str, *, guild_id: int | None, chi: discord.abc.User | None = None,
    nomi: dict[int, str] | None = None, fisso: bool = False, risposta_a: int | None = None, tono: str | None = None,
    lingua: str | None = None, solo_voce: bool = False,
) -> bool:
    """Manda un vocale nel canale (con i bottoni sotto); se la voce non c'è manda il solo testo. True se è partito un vocale.
    Con `solo_voce` il testo è già nel canale: se il vocale non parte non si manda niente."""
    cfg = await ai_voce_repo.config(guild_id) if guild_id else None
    tono = tono or (cfg.tono if cfg else "scherzosa")
    # `piccante` solo in un canale NSFW e sul bot NSFW: altrimenti si ferma a `provocante`
    nsfw = bool(getattr(canale, "is_nsfw", lambda: False)()) and e_istanza_nsfw(bot)
    lingua = lingua or riconosci_lingua(testo)
    voce = await servizio_voce().genera(testo, profilo(contesto, tono, nsfw), nomi=nomi, fisso=fisso, lingua=lingua, tono=tono_consentito(tono, nsfw))
    if voce is None:
        if not solo_voce:
            await canale.send(taglia(testo, 1900), allowed_mentions=NESSUNA_MENZIONE)
        return False
    lingua_ui = await lingua_risposta(guild_id, pubblica=True)  # lo leggono tutti nel canale
    try:
        vocale_id = await invia_vocale(bot.http, canale.id, voce.ogg, voce.durata, voce.onda, risposta_a=risposta_a)
        sotto = await canale.send(
            t("ai_voce_vocale_di_yokai", lingua_ui)
            + (t("ai_voce_richiesto_da", lingua_ui, mention=chi.mention) if chi else ""),
            view=VocaleView(lingua_ui), reference=discord.MessageReference(message_id=vocale_id, channel_id=canale.id, fail_if_not_exists=False),
            allowed_mentions=NESSUNA_MENZIONE,
        )
    except VocaleTroppoGrande:
        if not solo_voce:
            await canale.send(taglia(testo, 1900), allowed_mentions=NESSUNA_MENZIONE)
        return False
    except discord.HTTPException:
        logger.warning("Vocale non inviato.", exc_info=True)
        if not solo_voce:
            await canale.send(taglia(testo, 1900), allowed_mentions=NESSUNA_MENZIONE)
        return False
    await ai_voce_repo.salva_vocale(sotto.id, guild_id, canale.id, voce.testo, lingua)
    return True


class VocaleView(BaseView):
    """Bottoni persistenti sotto ogni vocale: la risposta la vede solo chi preme (AI-R-110)."""

    def __init__(self, lingua: str = "it") -> None:
        super().__init__(timeout=None)
        self.trascrivi.label = t("ai_voce_trascrivi", lingua)
        self.nella_mia_lingua.label = t("ai_voce_nella_mia_lingua", lingua)

    @discord.ui.button(style=discord.ButtonStyle.secondary, custom_id="aivc:tr")
    async def trascrivi(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        v = await ai_voce_repo.vocale(interaction.message.id)
        if v is None:
            await interaction.response.send_message(await testo_per(interaction, "ai_voce_non_ho_piu_il_testo_di_questo"), ephemeral=True)
            return
        await interaction.response.send_message(taglia(v.testo, 1900), ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)

    @discord.ui.button(style=discord.ButtonStyle.secondary, custom_id="aivc:tl")
    async def nella_mia_lingua(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        v = await ai_voce_repo.vocale(interaction.message.id)
        if v is None:
            await interaction.response.send_message(await testo_per(interaction, "ai_voce_non_ho_piu_il_testo_di_questo"), ephemeral=True)
            return
        lingua = lingua_del_client(interaction)
        if lingua == v.lingua:
            await interaction.response.send_message(taglia(v.testo, 1900), ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)
            return
        gia = await ai_voce_repo.traduzione(interaction.message.id, lingua)
        if gia is not None:  # già tradotto per questa lingua: nessuna nuova chiamata
            await interaction.response.send_message(taglia(gia, 1900), ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)
            return
        await interaction.response.defer(ephemeral=True)
        risposta, locale = await chiedi(RichiestaAI(
            user_id=interaction.user.id, funzione="vocale_traduci", tipo="traduzione", testo=v.testo, guild_id=interaction.guild_id,
            channel_id=interaction.channel_id, istruzioni=istruzioni_traduzione(lingua), lingua=lingua, messaggi_utenti=True,
        ))
        if risposta:
            testo = risposta.testo
            await ai_voce_repo.salva_traduzione(interaction.message.id, lingua, v.guild_id, testo)
        else:
            testo = f"{locale}\n\nTesto originale: {v.testo}"
        await interaction.followup.send(taglia(testo, 1900), ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)


async def trascrivi_e_traduci(interaction: discord.Interaction, messaggio: discord.Message) -> None:
    """Menu «Trascrivi vocale» (AI-R-111): testo del vocale di una persona e traduzione nella lingua del client.
    Il menu è di iYokai App: la richiesta all'AI è della persona, senza server (come `/ai`)."""
    vocale = next((a for a in messaggio.attachments if a.is_voice_message()), None)
    if vocale is None:
        await interaction.response.send_message(await testo_per(interaction, "ai_voce_questo_messaggio_non_e_un_vocale"), ephemeral=True)
        return
    motivo = vocale_accettabile(vocale.duration, vocale.size, await lingua_interazione(interaction))
    if motivo:
        await interaction.response.send_message(motivo, ephemeral=True)
        return
    if not trascrittore().attivo:
        await interaction.response.send_message(await testo_per(interaction, "ai_voce_la_trascrizione_dei_vocali_non_e"), ephemeral=True)
        return
    await interaction.response.defer(ephemeral=True)
    testo = await trascrittore().trascrivi(await leggi_allegato(vocale), vocale.filename)
    if not testo:
        await interaction.followup.send(await testo_per(interaction, "ai_voce_non_sono_riuscita_a_trascrivere_il"), ephemeral=True)
        return
    lingua = lingua_del_client(interaction)
    corpo = f"**Testo**\n{taglia(testo, 900)}"
    if riconosci_lingua(testo, "?") != lingua:
        from core.user_app_ai import contesto_ai_app

        guild_id, canale_id, non_addestranti = contesto_ai_app(interaction)  # regole AI del server, o lato sicuro (SC2-5)
        risposta, _ = await chiedi(RichiestaAI(
            user_id=interaction.user.id, funzione="vocale_persona_traduci", tipo="traduzione", testo=testo, guild_id=guild_id,
            channel_id=canale_id, istruzioni=istruzioni_traduzione(lingua), lingua=lingua, messaggi_utenti=True,
            solo_non_addestranti=non_addestranti,
        ))
        if risposta:
            corpo += f"\n\n**{LINGUE[lingua].capitalize()}**\n{taglia(risposta.testo, 900)}"
    await interaction.followup.send(corpo, ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)


class AiVoceCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.raccolta = saluti.RaccoltaSaluti()
        self._recenti: dict[int, list[float]] = {}
        self.pause = eventi.PausaEventi()

        @giro_periodico(minutes=5)
        async def _giro() -> None:
            await self.dici_buongiorno(datetime.now(timezone.utc))

        @_giro.before_loop
        async def _prima() -> None:
            await self.bot.wait_until_ready()

        self._giro_buongiorno = _giro

    async def cog_load(self) -> None:
        await super().cog_load()
        eventi.registra_bot(self.bot)
        if not self._giro_buongiorno.is_running():
            self._giro_buongiorno.start()

    async def cog_unload(self) -> None:
        self._giro_buongiorno.cancel()
        await super().cog_unload()

    async def dici_buongiorno(self, adesso: datetime) -> int:
        """Il buongiorno programmato: una sola volta al giorno per server, nell'ora scelta (UTC). Torna quanti ne ha detti."""
        detti = 0
        for cfg in await ai_voce_repo.buongiorno_da_dire(adesso.hour, adesso.date()):
            try:
                if not await ai_voce_repo.segna_buongiorno(cfg.guild_id, adesso.date()):
                    continue  # un altro giro l'ha già detto
                canale = self.bot.get_channel(cfg.canale_buongiorno)
                if isinstance(canale, discord.TextChannel) and canale.guild.id == cfg.guild_id:
                    detti += bool(await self.evento_vocale(cfg.guild_id, "buongiorno", canale, []))
            except Exception:  # noqa: BLE001 - un server non ferma gli altri
                logger.warning("Buongiorno non detto nel server %s.", cfg.guild_id, exc_info=True)
        return detti
        self.bot.add_view(VocaleView())

    # ---------------------------------------------------------------- comandi
    def _limite_utente(self, user_id: int, lingua: str = "it") -> str | None:
        return limite_utente(self._recenti, user_id, lingua)

    async def _controlla_testo(self, guild_id: int, testo: str) -> str | None:
        return await controlla_testo(guild_id, testo)

    @comando_di_gruppo("admin-ai", nome="imposta", descrizione="Voce: accesa, tono, canali e momenti", sottogruppo=SOTTO_VOCE)
    @app_commands.describe(attiva="Sì: la voce è accesa nel server", tono="Tono della voce (piccante solo NSFW)",
                           saluti_canale="Aggiunge o toglie un canale dei saluti",
                           evento="Cosa dire a voce", acceso="Sì: lo dice (spento di base)",
                           canale="Canale del buongiorno", ora="Ora del buongiorno (UTC)")
    @app_commands.choices(tono=[app_commands.Choice(name=t, value=t) for t in TONI], evento=SCELTE_EVENTI)
    async def voce_imposta(self, interaction: discord.Interaction, attiva: bool | None = None, tono: str | None = None,
                           saluti_canale: discord.TextChannel | None = None,
                           evento: str | None = None, acceso: bool | None = None,
                           canale: discord.TextChannel | None = None, ora: app_commands.Range[int, 0, 23] | None = None) -> None:
        campi: dict = {k: v for k, v in {"attiva": attiva, "tono": tono}.items() if v is not None}
        if canale is not None:
            campi["canale_buongiorno"] = canale.id
        if ora is not None:
            campi["ora_buongiorno"] = ora
        if saluti_canale is not None:
            attuali = list((await ai_voce_repo.config(interaction.guild_id)).canali_saluti)
            if saluti_canale.id in attuali:
                attuali.remove(saluti_canale.id)
            elif len(attuali) >= 10:
                await interaction.response.send_message(await testo_per(interaction, "ai_voce_al_massimo_10_canali_per_i_saluti"), ephemeral=True)
                return
            else:
                attuali.append(saluti_canale.id)
            campi["canali_saluti"] = attuali
        if campi:
            await ai_voce_repo.imposta(interaction.guild_id, **campi)
        if evento is not None and acceso is not None:
            try:
                await altre_servizio.imposta_evento_voce(interaction.guild_id, evento, acceso)
            except ErroreTesto as errore:
                await interaction.response.send_message(errore.testo(await lingua_interazione(interaction)), ephemeral=True)
                return
        c = await ai_voce_repo.config(interaction.guild_id)
        testo = (
            await testo_per(interaction, "ai_voce_stato_accesa" if c.attiva else "ai_voce_stato_spenta", tono=c.tono)
            + (await testo_per(interaction, "ai_voce_tono_nei_canali_non_nsfw", tono=tono_consentito(c.tono, False)) if c.tono == "piccante" else "")
            + (
                await testo_per(interaction, "ai_voce_saluti_in", canali=", ".join(f"<#{x}>" for x in c.canali_saluti))
                if c.canali_saluti else await testo_per(interaction, "ai_voce_nessun_canale_per_i_saluti")
            )
            + await self._riga_eventi(interaction, c)
            + ("" if servizio_voce().attivo else await testo_per(interaction, "ai_voce_attenzione_il_motore_vocale_non_e"))
        )
        await interaction.response.send_message(testo, ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)

    @staticmethod
    async def _riga_eventi(interaction: discord.Interaction, c) -> str:
        if not c.eventi:
            return ""
        nomi = ", ".join([await testo_per(interaction, f"voce_ev_nome_{e}") for e in eventi.EVENTI if e in c.eventi])
        riga = await testo_per(interaction, "voce_ev_stato_accesi", eventi=nomi)
        if "buongiorno" in c.eventi:
            if c.canale_buongiorno is None or c.ora_buongiorno is None:
                riga += await testo_per(interaction, "voce_ev_buongiorno_manca")
            else:
                riga += await testo_per(interaction, "voce_ev_buongiorno_dove", canale=f"<#{c.canale_buongiorno}>", ora=c.ora_buongiorno)
        return riga

    @comando_di_gruppo("admin-ai", nome="parla", descrizione="Yokai dice un annuncio a voce", sottogruppo=SOTTO_VOCE)
    @app_commands.describe(testo="Cosa dire", canale="Dove (vuoto: qui)")
    async def voce_parla(self, interaction: discord.Interaction, testo: app_commands.Range[str, 3, MAX_TESTO], canale: discord.TextChannel | None = None) -> None:
        destinazione = canale or interaction.channel
        if not isinstance(destinazione, discord.TextChannel):
            await interaction.response.send_message(await testo_per(interaction, "embedbuilder_scegli_un_canale_di_testo"), ephemeral=True)
            return
        errore = await self._controlla_testo(interaction.guild_id, testo)
        if errore:
            await interaction.response.send_message(await testo_per(interaction, errore), ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        partito = await parla(self.bot, destinazione, testo, "ANNOUNCEMENT", guild_id=interaction.guild_id, chi=interaction.user)
        await interaction.followup.send(await testo_per(interaction, "ai_voce_vocale_in", mention=destinazione.mention) if partito else await testo_per(interaction, SPENTA), ephemeral=True)

    @comando_di_gruppo("ai", nome="parla", descrizione="Yokai dice una frase a voce, in questo canale o in privato.")
    @app_commands.describe(testo="Cosa dire", lingua="In che lingua parlare (vuoto: la riconosco dal testo)",
                           privato="Sì: il vocale arriva solo a te, nei messaggi privati")
    @app_commands.choices(lingua=[app_commands.Choice(name=LINGUE[c], value=c) for c in sorted(LINGUE_KOKORO) if c in LINGUE])
    async def utility_parla(self, interaction: discord.Interaction, testo: app_commands.Range[str, 3, MAX_TESTO],
                            lingua: str | None = None, privato: bool = False) -> None:
        if lingua is not None and lingua not in LINGUE_KOKORO:
            lingua = None
        fuori_server = interaction.guild_id is None
        if not fuori_server:
            if not (await ai_voce_repo.config(interaction.guild_id)).attiva:
                await interaction.response.send_message(await testo_per(interaction, "ai_voce_la_voce_di_yokai_non_e_accesa_in"), ephemeral=True)
                return
            if not privato and not isinstance(interaction.channel, discord.TextChannel):
                await interaction.response.send_message(await testo_per(interaction, "ai_voce_si_usa_in_un_canale_di_testo_di_un"), ephemeral=True)
                return
        errore = await self._controlla_testo(interaction.guild_id, testo) if not fuori_server else None  # fuori da un server: nessun filtro del server
        if errore:
            errore = await testo_per(interaction, errore)
        else:
            errore = self._limite_utente(interaction.user.id, await lingua_interazione(interaction))
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        destinazione = interaction.channel
        if privato or fuori_server:
            try:
                destinazione = await interaction.user.create_dm()
            except discord.HTTPException:
                await interaction.followup.send(await testo_per(interaction, "ai_voce_dm_chiuso"), ephemeral=True)
                return
        try:
            partito = await parla(self.bot, destinazione, testo, "PUBLIC", guild_id=interaction.guild_id, chi=interaction.user, lingua=lingua)
        except discord.Forbidden:  # messaggi privati chiusi: niente errore, risposta chiara
            await interaction.followup.send(await testo_per(interaction, "ai_voce_dm_chiuso"), ephemeral=True)
            return
        if privato or fuori_server:
            fatto = "ai_voce_privato_fatto"
        else:
            fatto = "invites_escluso_fatto"
        await interaction.followup.send(await testo_per(interaction, fatto if partito else SPENTA), ephemeral=True)

    # ---------------------------------------------------------------- voce nei ticket
    async def saluto_ticket(self, canale: discord.abc.Messageable, guild_id: int, utente: discord.abc.User) -> bool:
        """Vocale di benvenuto all'apertura di un ticket: solo con la voce accesa, l'interruttore `ticket` acceso e il
        motore attivo (senza motore non si aggiunge niente al ticket). Tono scherzoso; il testo sta sotto, nei bottoni."""
        try:
            if not servizio_voce().attivo or not (await ai_voce_repo.config(guild_id)).evento_acceso("ticket"):
                return False
            frase, fissa = frase_apertura(getattr(utente, "display_name", None))
            return await parla(self.bot, canale, frase, "WELCOME", guild_id=guild_id, fisso=fissa, tono=TONO_TICKET)
        except Exception:  # noqa: BLE001 - un saluto non ferma mai un ticket
            logger.warning("Saluto vocale del ticket non inviato.", exc_info=True)
            return False

    async def vocale_ticket(self, canale: discord.abc.Messageable, guild_id: int, testo: str) -> bool:
        """Il sollecito o la risposta standard già scritti nel ticket, detti anche a voce (il testo resta sopra, i bottoni
        sotto). Stessi interruttori del saluto. Nella lingua del testo: se il motore non la sa dire resta il solo testo."""
        try:
            if not servizio_voce().attivo or not (await ai_voce_repo.config(guild_id)).evento_acceso("ticket"):
                return False
            da_dire = voice_text.prepara(testo)
            lingua = riconosci_lingua(testo, "")  # senza indizi sulla lingua meglio il silenzio di una voce sbagliata
            if not da_dire or not servizio_voce().sa_fare(lingua):
                return False
            return await parla(self.bot, canale, da_dire, "PUBLIC", guild_id=guild_id, fisso=True, tono=TONO_TICKET,
                               lingua=lingua, solo_voce=True)
        except Exception:  # noqa: BLE001 - la voce è un di più: il ticket va avanti
            logger.warning("Vocale del ticket non inviato.", exc_info=True)
            return False

    # ---------------------------------------------------------------- eventi della vita del server
    async def evento_vocale(self, guild_id: int, evento: str, canale: discord.abc.Messageable, nomi: list[str],
                            lingua: str | None = None, **valori) -> bool:
        """Un momento del server detto a voce (compleanno, livello, ...). Parla solo con la voce accesa, l'interruttore
        dell'evento acceso, il motore attivo per quella lingua (ripiego: inglese) e fuori pausa. Mai un errore verso chi chiama."""
        try:
            if not (await ai_voce_repo.config(guild_id)).evento_acceso(evento) or not servizio_voce().attivo:
                return False
            lingua = lingua or await lingua_risposta(guild_id, pubblica=True)
            lingua = eventi.codice_lingua(lingua)
            if not servizio_voce().sa_fare(lingua):
                lingua = "en"
                if not servizio_voce().sa_fare(lingua):
                    return False
            if not self.pause.ammesso(guild_id, evento):
                return False
            frase, fissa = eventi.frase_evento(evento, lingua, nomi, **valori)
            return await parla(self.bot, canale, frase, "WELCOME", guild_id=guild_id, fisso=fissa, lingua=lingua)
        except Exception:  # noqa: BLE001 - la voce è un di più
            logger.warning("Vocale dell'evento %s non inviato.", evento, exc_info=True)
            return False

    # ---------------------------------------------------------------- saluti a voce
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.guild is None or message.author.bot or not message.content:
            return
        saluto = saluti.riconosci_saluto(message.content)
        if saluto is None:
            return
        try:
            cfg = await ai_voce_repo.config(message.guild.id)
            if not cfg.evento_acceso("saluti") or message.channel.id not in cfg.canali_saluti:
                return
            adesso = datetime.now(timezone.utc)
            if self.raccolta.aggiungi(message.channel.id, saluto, message.author.display_name, adesso, saluti.lingua_del_saluto(message.content)):
                asyncio.create_task(self._rispondi_ai_saluti(message.channel, message.guild.id, message.id))
        except Exception:  # noqa: BLE001 - un saluto non deve mai dare errori
            logger.warning("Saluto non gestito.", exc_info=True)

    async def _rispondi_ai_saluti(self, canale: discord.abc.Messageable, guild_id: int, primo_id: int) -> None:
        await asyncio.sleep(saluti.ATTESA_RACCOLTA)
        raccolta = self.raccolta.chiudi_con_lingua(canale.id, datetime.now(timezone.utc))
        if raccolta is None:
            return
        saluto, nomi, lingua = raccolta
        frase, fissa = saluti.frase_saluto(saluto, nomi, lingua=lingua)
        try:
            await parla(self.bot, canale, frase, "WELCOME", guild_id=guild_id, fisso=fissa, risposta_a=primo_id, lingua=lingua)
        except Exception:  # noqa: BLE001
            logger.warning("Saluto a voce non inviato.", exc_info=True)


async def setup(bot: commands.Bot) -> None:
    registra_modulo_ai()
    await bot.add_cog(AiVoceCog(bot))
