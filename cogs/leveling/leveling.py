"""
cogs/leveling/leveling.py
============================
XP testuale (on_message) e vocale (task periodico ogni 60s), livelli,
economia (daily/work/pay/balance, shop, drop, giveaway), cassa del
server, gilde/clan, classifiche mensili e di sempre, impostazioni dei
livelli. Modulo sempre gratuito.
Funzioni coperte: SPEC §15, §22.14, §23.6; LIV-013 (classifiche XP da messaggi e da vocale), LIV-053 (sfondi pronti), LIV-061 (top 10 settimanale), LIV-046 (ruolo premio con livello vocale)

Message Content Intent: è attivo (vedi main.py). L'XP però non guarda
mai il testo: gli basta sapere CHE un messaggio è stato inviato.

L'XP vocale usa un task periodico (tasks.loop) e non l'evento
on_voice_state_update: l'XP si accumula minuto per minuto per tutta
la permanenza in vocale, non solo quando si entra o si esce.
"""

from __future__ import annotations

import asyncio
import io
import logging
import random
import time
from datetime import datetime, timedelta, timezone
from typing import Literal

import discord
from discord import app_commands
from discord.ext import commands

from core.allegati_cancello import leggi_allegato
from core.moderation_shadowban import add_roles_se_libero
from core.voce_eventi_logic import lancia_evento_vocale
from core.command_groups import CogConGruppi, SOTTOGRUPPI, comando_di_gruppo, togli_comandi_del_cog
from core.database import db
from core import livelli_funzione
from core.bounded_cache import BoundedCache
from core.i18n import lingua_interazione, lingua_risposta, lingua_server, t, testo_errore, testo_guild, testo_per
from core.role_safety import check_role_assignable
from core.lore_nomi_logic import titolo_livello
from core.repositories.ai_repo import ai_repo
from core.repositories.blacklist_repo import blacklist_repo
from core.repositories.leveling_repo import TettoSaldoRaggiunto, leveling_repo
from core.repositories.rischio_repo import rischio_repo
from core.repositories.potenziamenti_repo import potenziamenti_repo
from core.repositories.sociale_repo import BONUS_PRESTIGIO, sociale_repo
from core.anti_automazione import serve_controllo
from core.repositories.animali_repo import animali_repo
from core.rischio_logic import lavoro_per_turni, paga_con_lavoro
from core.repositories.level_reward_repo import level_reward_repo
from core.repositories.leveling_settings_repo import (
    RegolaPiena,
    leveling_settings_repo,
)
from core.monthly_winners_logic import MEDALS, previous_period_key
# I due aiuti con il trattino servono al bottone degli inviti in gilda:
# un bottone "dinamico" non passa dalla BaseView, quindi il controllo
# blacklist e la risposta agli errori vanno chiamati a mano.
from core.ui_base import BaseView, _rispondi_con_errore, _utente_o_server_in_blacklist
from cogs.leveling._pagine import elenco_entro_2000, invia_lista, taglia
from core.repositories.monthly_winners_repo import monthly_winners_repo
from core.clan_leaderboard_logic import previous_period_key as clan_previous_period_key
from core.repositories.clan_leaderboard_config_repo import clan_leaderboard_config_repo
from core.negozio_logic import prezzo_con_sconto
from core.repositories.negozio_repo import negozio_repo
from core.repositories.mondo_repo import mondo_repo
from core.repositories.shop_repo import (
    EsitoAcquisto,
    MAX_CATEGORIA,
    MAX_ORE_RUOLO,
    MAX_POSIZIONE,
    MAX_RISPOSTA,
    MAX_TENTATIVI_SCADENZA,
    righe_valide,
    shop_repo,
)
from core.rank_card_image import (
    COLORE_DI_BASE,
    TEMA_DI_BASE,
    DatiRankCard,
    SfondoNonValido,
    colore_medio,
    prepara_sfondo,
    render_levelup_card,
    render_rank_card,
)
from core.moneta_server import MonetaNonValida, aggiungi_moneta, prepara_moneta
from core.safe_image import MAX_IMAGE_BYTES, SandboxNonDisponibile, run_image_task
from core.greetings_embed_logic import embed_con_segnaposto
from core.repositories.saved_embed_repo import saved_embed_repo
from core.drop_logic import DEFAULT_DROP_CHANCE, DEFAULT_MAX_COINS, DEFAULT_MIN_COINS, should_trigger_drop
from core.channel_access import PERMESSI_DI_SCRITTURA, motivo_se_il_bot_non_puo
from core import economia_autolavoro, economia_registro
from core.economia_autolavoro import paga_lavoro
from core.giveaway_immagine import conserva_allegato, file_annuncio
from core.giveaway_logic import (
    MAX_INGRESSI_EXTRA,
    MAX_MESSAGGI_RICHIESTI,
    MAX_PREMIO_GIVEAWAY,
    biglietti_di,
    embed_annuncio,
    motivo_immagine_non_valida,
    motivo_ruolo_non_assegnabile,
    motivo_ruolo_per_attore,
    riempi,
    ruoli_esclusi_di,
    requisiti_mancanti,
)
from core.repositories.giveaway_repo import ModelloPieno, giveaway_repo
from core.premium_pricing_logic import TIER_MONTHS_REQUIRED
from core.premium_purchase_service import PurchaseOutcome, purchase_premium_tier
from core.repositories.guild_chest_repo import (
    REASON_EVENT_LOBBY_PRIZE,
    REASON_EVENT_WINNER_PRIZE,
    guild_chest_repo,
)
from core.guild_clan_logic import (
    CREATION_DEFICIT,
    CREATION_GRACE_HOURS,
    MAX_ADMINS_PER_CLAN,
    MAX_MODS_PER_CLAN,
    TAG_MAX_LENGTH,
    TAG_MIN_LENGTH,
    is_creation_deficit_covered,
    next_channel_unlock_cost,
    next_channel_voice_hours_requirement,
    validate_guild_tag,
    voice_ticks_to_hours,
)
from core.repositories.guild_clan_repo import (
    EsitoIngresso,
    EsitoRuolo,
    ROLE_ADMIN,
    ROLE_CO_OWNER,
    ROLE_MEMBER,
    ROLE_MOD,
    ROLE_OWNER,
    guild_clan_repo,
)
from core.gilda_nome_logic import MAX_GILDE_PER_SERVER, PAUSA_CREAZIONE_ORE, nome_categoria, valida_gilda
from core.guild_clan_role_service import (
    clear_clan_officers_presence,
    clear_member_clan_presence,
    MAX_GILDE_CORRETTE_PER_GIRO,
    grant_officer_channel,
    membri_con_gestione_sulla_categoria,
    ripara_gilda,
    sync_member_clan_role,
)
from core.guild_clan_boost_logic import (
    BOOST_DURATION_HOURS,
    BOOST_MULTIPLIER,
    GUILD_BOOST_COSTS,
    INDIVIDUAL_BOOST_COSTS,
    Beneficio,
    StatoBoost,
    TipoBoost,
    benefici_attivi,
    tipi_acquistabili,
)
from core.leveling_azzera_logic import rifiutato_dal_blocco
from core.repositories.top_settimanale_repo import top_settimanale_repo
from core.top_settimanale_logic import settimana_precedente
from core.sfondi_pronti import SFONDI_PRONTI, disegna_sfondo_pronto
from core.leveling_logic import (
    attesa_daily_secondi,
    attesa_work_secondi,
    level_for_xp,
    bonus_serie,
    con_potenziamento,
    ConfigLivelli,
    DAILY_COOLDOWN_SECONDS,
    LIVELLO_MASSIMO,
    FATTORE_MASSIMO,
    FATTORE_MINIMO,
    LIMITI_IMPOSTAZIONI,
    LevelingSettings,
    MAX_NOME_MONETA,
    MAX_REGOLE_PER_TIPO,
    MAX_RUOLI_PER_LIVELLO,
    MAX_TESTO_ANNUNCIO,
    rendi_annuncio,
    colore_valido,
    id_canali_per_le_regole,
    deve_annunciare,
    scegli_premi,
    tassa_su_pagamento,
    week_key,
    MAX_REAZIONI_AL_GIORNO,
    contesto_con_xp,
    ha_prefisso_ignorato,
    xp_con_moltiplicatore,
    xp_messaggio,
    WORK_COOLDOWN_SECONDS,
    is_eligible_for_voice_xp,
    period_key,
    seconds_until_next_claim,
    stima_per_livello,
    xp_for_level,
)
from core.premium import PremiumModule, registry
from core.config import config as app_config
from core.repositories.voto_repo import voto_repo
from core.voto_logic import segreto_valido
from core.giro_periodico import giro_periodico
from core.motivi_salvati import motivo_registro

logger = logging.getLogger("iyokai.leveling")

MODULE_LEVELING = "leveling"

# LIV-043: un membro si ricontrolla al massimo ogni 10 minuti; i lavori su molti membri vanno a lotti.
SECONDI_PAUSA_SINCRONIA = 600
LOTTO_SINCRONIA = 50
SECONDI_TRA_LOTTI = 2
# LIV-038: una prova dell'annuncio ogni 5 minuti per server.
SECONDI_PAUSA_PROVA = 300

# Solo questi tipi di messaggio danno XP: quelli scritti da una persona.
TIPI_DI_MESSAGGIO_CON_XP = (discord.MessageType.default, discord.MessageType.reply)


# Limite di Discord per il motivo scritto nel registro di controllo.
LIMITE_MOTIVO = 512

# Chi può gestire la gilda: invitare, espellere, comprare canali e boost.
RUOLI_UFFICIALI = (ROLE_OWNER, ROLE_CO_OWNER, ROLE_ADMIN)

# LIM-18: lunghezza massima dei testi liberi e dei titoli degli embed.
MAX_NOME_CLAN = 64
MAX_NOME_OGGETTO = 80
MAX_DESCRIZIONE_OGGETTO = 200
MAX_NOME_CANALE = 100
LIMITE_TITOLO_EMBED = 256
LIMITE_RIGA_NEGOZIO = 380
RUOLI_PREMIO_PER_PAGINA = 20
MEMBRI_PER_PAGINA = 20


async def _sfondo_pronto(allegato: discord.Attachment) -> tuple[bytes | None, str | None]:
    """
    NF-12: prepara lo sfondo con immagine (sempre nella sandbox di Pillow, fuori dal ciclo principale).
    Restituisce (immagine pronta, None) oppure (None, CHIAVE del testo d'errore): chi mostra l'errore lo traduce.
    """
    if allegato.size > MAX_IMAGE_BYTES:
        return None, "leveling_sfondo_troppo_grande"
    if not (allegato.content_type or "").startswith("image/"):
        return None, "leveling_sfondo_non_immagine"
    try:
        originale = await leggi_allegato(allegato)
        return await run_image_task(prepara_sfondo, originale), None
    except SfondoNonValido:
        return None, "leveling_sfondo_non_apribile"
    except discord.HTTPException:
        return None, "leveling_sfondo_non_scaricato"


async def _completa_sfondo_pronto(interaction: discord.Interaction, scritto: str) -> list[app_commands.Choice[str]]:
    """LIV-053: gli sfondi pronti (a completamento: nessun peso in più nel gruppo, D56)."""
    cerca = scritto.lower()
    return [app_commands.Choice(name=nome, value=i) for i, nome in SFONDI_PRONTI.items() if cerca in nome.lower() or cerca in i][:25]


async def _sfondo_dal_catalogo(id_sfondo: str) -> bytes | None:
    """LIV-053: uno degli sfondi pronti, disegnato fuori dal ciclo principale. None se l'id non è nell'elenco."""
    if id_sfondo not in SFONDI_PRONTI:
        return None
    return await run_image_task(disegna_sfondo_pronto, id_sfondo)


async def _salva_sfondo(user_id: int, allegato: discord.Attachment) -> str | None:
    """NF-12: salva lo sfondo personale. Restituisce la chiave del testo d'errore, o None se è andato bene."""
    pronto, errore = await _sfondo_pronto(allegato)
    if pronto is not None:
        await leveling_repo.set_sfondo_card(user_id, pronto)
    return errore


def tipo_di_canale(canale) -> str:
    """LIV-014/015/016: "forum" (post), "thread", "chat_vocale" (canali vocali e stage) o "testo"."""
    if isinstance(canale, discord.Thread):
        return "forum" if isinstance(getattr(canale, "parent", None), discord.ForumChannel) else "thread"
    if isinstance(canale, (discord.VoiceChannel, discord.StageChannel)):
        return "chat_vocale"
    return "testo"


async def _fattore_voto(guild_id: int, user_id: int) -> float:
    """LIV-019: +N% di XP per qualche ora dopo aver votato il bot. Senza chiave del voto vale 1 e non tocca il database."""
    if not segreto_valido(app_config.VOTO_SEGRETO):
        return 1.0
    try:
        return await voto_repo.fattore_xp(guild_id, user_id)
    except Exception:
        return 1.0


async def _comando_rifiutato(interaction: discord.Interaction) -> bool:
    """
    Controllo comune, prima riga di ogni comando di questo cog (M 9.7).
    True se il comando non va eseguito, dopo aver già avvisato l'utente:
    fuori da un server, oppure con il modulo "leveling" spento su questo
    server. Il test tests/test_leveling_modulo_spento.py passa in
    rassegna tutti i comandi: uno nuovo senza questa riga lo fa fallire.
    """
    if interaction.guild is None:
        await interaction.response.send_message(
            await testo_per(interaction, "guild_only_command"), ephemeral=True
        )
        return True
    if await db.is_module_active_for_guild(interaction.guild.id, MODULE_LEVELING):
        return False
    await interaction.response.send_message(
        await testo_per(interaction, "leveling_questo_modulo_non_attivo_su"),
        ephemeral=True,
    )
    return True


# Storico della tesoreria in /monete-clan info: quante righe e come chiamarle.
MOVIMENTI_IN_CLAN_INFO = 5
# Causale del registro -> chiave del testo (si traduce dove si mostra).
NOMI_DEI_MOVIMENTI = {
    "donation": "leveling_mov_donazione",
    "creation_deficit": "leveling_mov_deficit_creazione",
    "channel_unlock": "leveling_mov_canale_extra",
    "channel_unlock_refund": "leveling_mov_rimborso_canale",
    "monthly_decay": "leveling_mov_decadimento",
    "treasury_transfer_in": "leveling_mov_trasferimento_entrata",
    "treasury_transfer_out": "leveling_mov_trasferimento_uscita",
    "guild_boost": "leveling_mov_boost_gilda",
}


def _scelte_boost(prezzi: dict) -> list[app_commands.Choice[str]]:
    """Le tre scelte fisse dell'opzione `tipo` di /monete-clan boost (D23)."""
    return [
        app_commands.Choice(
            name=f"Exp: ×{BOOST_MULTIPLIER} ai punti esperienza ({prezzi[TipoBoost.EXP]} coin)",
            value=TipoBoost.EXP.value,
        ),
        app_commands.Choice(
            name=f"Coin: ×{BOOST_MULTIPLIER} alle coin ({prezzi[TipoBoost.COIN]} coin)",
            value=TipoBoost.COIN.value,
        ),
        app_commands.Choice(
            name=f"Super: exp e coin insieme ({prezzi[TipoBoost.SUPER]} coin)",
            value=TipoBoost.SUPER.value,
        ),
    ]


def _tipo_da_scelta(scelta) -> TipoBoost:
    return TipoBoost(getattr(scelta, "value", scelta))


def _righe_boost_attivi(attivi: dict, lingua: str = "it") -> list[str]:
    """Una riga per boost attivo: il super (stessa scadenza su exp e
    coin) vale una riga sola."""
    if not attivi:
        return []
    exp, coin = attivi.get(Beneficio.EXP), attivi.get(Beneficio.COIN)
    if exp is not None and exp == coin:
        return [t("leveling_boost_riga_super", lingua, moltiplicatore=BOOST_MULTIPLIER, scadenza=int(exp.timestamp()))]
    chiavi = {Beneficio.EXP: "leveling_boost_riga_exp", Beneficio.COIN: "leveling_boost_riga_coin"}
    return [
        t(chiavi[b], lingua, moltiplicatore=BOOST_MULTIPLIER, scadenza=int(scad.timestamp()))
        for b, scad in attivi.items()
    ]


def _testo_boost_gia_attivo(attivi, scad_exp, scad_coin, now, tu: bool, lingua: str = "it") -> str:
    """Messaggio preciso quando un boost è rifiutato perché già attivo.

    `tu` vero: parla la persona ("Hai già..."); falso: parla la gilda ("La gilda ha già...").
    """
    attivi = dict(attivi)
    exp, coin = attivi.get(Beneficio.EXP), attivi.get(Beneficio.COIN)
    if exp is not None and exp == coin:
        descrizione = t("leveling_boost_desc_super", lingua, scadenza=int(exp.timestamp()))
    else:
        pezzi = [
            t("leveling_boost_desc_uno", lingua, tipo=b.value, scadenza=int(scad.timestamp()))
            for b, scad in attivi.items()
        ]
        descrizione = t("leveling_boost_unione", lingua).join(pezzi)
    possibili = [
        t.value for t in tipi_acquistabili(scad_exp, scad_coin, now)
        if t is not TipoBoost.SUPER
    ] if len(attivi) == 1 else []
    if possibili:
        coda = t("leveling_boost_coda_solo", lingua, tipo=possibili[0])
    else:
        coda = t("leveling_boost_coda_nessuno", lingua)
    soggetto = t("leveling_boost_soggetto_tu" if tu else "leveling_boost_soggetto_gilda", lingua)
    return t("leveling_boost_gia_attivo", lingua, soggetto=soggetto, descrizione=descrizione, coda=coda)


_CHIAVI_RUOLO_GILDA = {
    "owner": "leveling_clan_ruolo_owner", "co_owner": "leveling_clan_ruolo_co_owner", "member": "leveling_clan_ruolo_member",
}


def _nome_ruolo_gilda(ruolo: str, lingua: str = "it") -> str:
    """Il ruolo di un membro in gilda (codice del database) nella lingua di chi legge; un codice nuovo si mostra com'è."""
    chiave = _CHIAVI_RUOLO_GILDA.get(ruolo)
    return t(chiave, lingua) if chiave else ruolo


def _riga_movimento(movimento, lingua: str = "it") -> str:
    """Una riga dello storico: data, importo con il segno, causale, autore."""
    segno = "+" if movimento.amount > 0 else ""
    chiave_causale = NOMI_DEI_MOVIMENTI.get(movimento.reason)
    causale = t(chiave_causale, lingua) if chiave_causale else movimento.reason
    autore = f" — <@{movimento.user_id}>" if movimento.user_id is not None else ""
    return f"<t:{int(movimento.created_at.timestamp())}:d> {segno}{movimento.amount} {causale}{autore}"


def _format_seconds(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds}s"
    minutes = seconds // 60
    if minutes < 60:
        return f"{minutes}m"
    hours = minutes // 60
    remaining_minutes = minutes % 60
    return f"{hours}h {remaining_minutes}m"


# Per quanto resta valido un invito in gilda.
VALIDITA_INVITO_ORE = 24


class BottoneInvitoClan(
    discord.ui.DynamicItem[discord.ui.Button],
    template=(
        r"clan_invito:(?P<azione>accetta|rifiuta):"
        r"(?P<clan_id>\d+):(?P<user_id>\d+):(?P<scadenza>\d+)"
    ),
):
    """
    Bottone "Accetta" o "Rifiuta" di un invito in gilda (M 9.8). Gilda,
    invitato e scadenza stanno nel custom_id: dopo un riavvio del bot
    discord.py ricostruisce il bottone da lì, senza una tabella degli
    inviti. Va registrato all'avvio con bot.add_dynamic_items (setup).
    L'invito non scrive nulla: nella gilda si entra solo accettando.
    """

    def __init__(self, azione: str, clan_id: int, user_id: int, scadenza: int, lingua: str = "it") -> None:
        accetta = azione == "accetta"
        super().__init__(
            discord.ui.Button(
                label=t("telefono_accetta", lingua) if accetta else t("verify_paese_bottone_rifiuta", lingua),
                style=discord.ButtonStyle.success if accetta else discord.ButtonStyle.secondary,
                custom_id=f"clan_invito:{azione}:{clan_id}:{user_id}:{scadenza}",
            )
        )
        self.azione = azione
        self.clan_id = clan_id
        self.user_id = user_id
        self.scadenza = scadenza

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(
            match["azione"], int(match["clan_id"]), int(match["user_id"]), int(match["scadenza"])
        )

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        # SEC-10: un bottone dinamico non ha una BaseView sopra di sé,
        # quindi il controllo blacklist si fa qui.
        if await _utente_o_server_in_blacklist(interaction):
            return False
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_questo_invito_non_per_te"), ephemeral=True
            )
            return False
        return True

    async def callback(self, interaction: discord.Interaction) -> None:
        try:
            await self._rispondi(interaction)
        except Exception:
            logger.exception("Errore nel bottone di un invito in gilda")
            await _rispondi_con_errore(interaction)

    async def _rispondi(self, interaction: discord.Interaction) -> None:
        if datetime.now(timezone.utc).timestamp() > self.scadenza:
            await interaction.response.edit_message(
                content=await testo_per(interaction, "leveling_questo_invito_scaduto", pubblica=True), view=None
            )
            return
        if self.azione == "rifiuta":
            await interaction.response.edit_message(
                content=await testo_per(interaction, "leveling_ha_rifiutato_invito", pubblica=True, mention=interaction.user.mention), view=None
            )
            return

        esito = await guild_clan_repo.add_member(self.clan_id, interaction.user.id)
        if esito == EsitoIngresso.GILDA_INESISTENTE:
            await interaction.response.edit_message(
                content=await testo_per(interaction, "leveling_questa_gilda_non_esiste_piu", pubblica=True), view=None
            )
            return
        if esito == EsitoIngresso.GIA_IN_UNA_GILDA:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_fai_gia_parte_di_una"),
                ephemeral=True,
            )
            return
        if esito == EsitoIngresso.GILDA_PIENA:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_la_gilda_al_completo_riprova"), ephemeral=True
            )
            return

        guild = interaction.guild
        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        nome = taglia(clan.name, MAX_NOME_CLAN) if clan is not None else await testo_per(interaction, "leveling_gilda_generica", pubblica=True)
        # Prima la risposta (entro 3 secondi), poi ruoli e permessi.
        await interaction.response.edit_message(
            content=await testo_per(interaction, "leveling_entrato_in", pubblica=True, mention=interaction.user.mention, nome=nome), view=None
        )
        if clan is not None:
            categoria = guild.get_channel(clan.category_id) if clan.category_id is not None else None
            await sync_member_clan_role(guild, categoria, interaction.user, ROLE_MEMBER)


_SG_RUOLI = ("ruoli", "Ruoli: ruoli-premio per livello e menu di ruoli")
_SG_SHOP = ("shop", "Negozio: spendi i tuoi coin su oggetti o ruoli.")
_SG_BACHECA = ("bacheca", "Annuncio automatico della top 3 gilde a fine mese.")
_SG_TESORERIA = ("tesoreria", "Tesoreria della tua gilda.")
_SG_IMPOSTAZIONI = ("impostazioni", "Impostazioni dei livelli: XP, annunci, ruoli-premio, esclusioni.")

_SCELTE_AZIONE_XP = [
    app_commands.Choice(name="Aggiungi XP", value="aggiungi"),
    app_commands.Choice(name="Togli XP", value="togli"),
    app_commands.Choice(name="Imposta il livello", value="livello"),
    app_commands.Choice(name="Imposta gli XP dentro il livello", value="xp_nel_livello"),
    app_commands.Choice(name="Azzera XP e livello", value="azzera"),
]
_SCELTE_AZIONE_MONETE = [
    app_commands.Choice(name="Aggiungi coin", value="aggiungi"),
    app_commands.Choice(name="Togli coin", value="togli"),
    app_commands.Choice(name="Imposta il saldo", value="imposta"),
    app_commands.Choice(name="Azzera il saldo", value="azzera"),
]

_SCELTE_AZIONE_PROGRAMMATI = [
    app_commands.Choice(name="Elenca", value="elenco"),
    app_commands.Choice(name="Annulla", value="annulla"),
]

_SCELTE_AZIONE_MODELLO = [
    app_commands.Choice(name="Salva (o aggiorna)", value="salva"),
    app_commands.Choice(name="Elenca", value="elenco"),
    app_commands.Choice(name="Elimina", value="elimina"),
    app_commands.Choice(name="Avvia un giveaway dal modello", value="avvia"),
]

_SCELTE_ANNUNCIO = [
    app_commands.Choice(name="Spento", value="spento"),
    app_commands.Choice(name="Nel canale in cui scrive", value="canale_corrente"),
    app_commands.Choice(name="Messaggio privato", value="dm"),
    app_commands.Choice(name="In un canale scelto", value="canale_scelto"),
]
_SCELTE_PREMI = [
    app_commands.Choice(name="Accumula (tieni tutti i ruoli)", value="accumula"),
    app_commands.Choice(name="Sostituisci (togli i precedenti)", value="sostituisci"),
]
_SCELTE_MOLTIPLICATORI = [
    app_commands.Choice(name="Si sommano", value="somma"),
    app_commands.Choice(name="Vale solo il più alto", value="massimo"),
]
_SCELTE_TEMA = [
    app_commands.Choice(name="Scuro", value="scuro"),
    app_commands.Choice(name="Chiaro", value="chiaro"),
    app_commands.Choice(name="Notte", value="notte"),
]


# Le parole dei riepiloghi stanno in locales/<lingua>/testi.json: qui solo la chiave di ogni valore.
_CHIAVI_AZZERA_SU = {
    "nessuno": "lvl_imp_azzera_nessuno", "uscita": "lvl_imp_azzera_uscita", "ban": "lvl_imp_azzera_ban",
    "entrambi": "lvl_imp_azzera_entrambi",
}
_CHIAVI_ANNUNCIO = {
    "spento": "lvl_imp_annuncio_spento", "canale_corrente": "lvl_imp_annuncio_canale_corrente",
    "dm": "lvl_imp_annuncio_dm", "canale_scelto": "lvl_imp_annuncio_canale_scelto",
}
_CHIAVI_PREMI = {"accumula": "lvl_imp_premi_accumula", "sostituisci": "lvl_imp_premi_sostituisci"}
_CHIAVI_MOLTIPLICATORI = {"somma": "lvl_imp_molt_somma", "massimo": "lvl_imp_molt_massimo"}


def _embed_impostazioni(config: ConfigLivelli, lingua: str = "it") -> discord.Embed:
    """Il riepilogo delle impostazioni dei livelli, nella lingua di chi legge."""
    i = config.impostazioni

    def sn(v) -> str:
        return t("lvl_imp_si" if v else "lvl_imp_no", lingua)

    def tetto(v, chiave: str) -> str:
        return str(v) if v else t(chiave, lingua)

    annuncio = t(_CHIAVI_ANNUNCIO[i.levelup_mode], lingua)
    if i.levelup_mode == "canale_scelto" and i.levelup_channel_id:
        annuncio += f" (<#{i.levelup_channel_id}>)"
    filtri = []
    if i.levelup_min_level:
        filtri.append(t("lvl_imp_dal_livello", lingua, livello=i.levelup_min_level))
    if i.levelup_every > 1:
        filtri.append(t("lvl_imp_ogni_livelli", lingua, quanti=i.levelup_every))
    if i.levelup_only_rewards:
        filtri.append(t("lvl_imp_solo_ruolo_premio", lingua))
    embed = discord.Embed(title=t("lvl_imp_titolo", lingua), color=discord.Color.blurple())
    embed.add_field(
        name=t("lvl_imp_xp_coin", lingua),
        value=t(
            "lvl_imp_xp_coin_testo", lingua,
            xp=f"{i.text_xp}{'-' + str(i.text_xp_max) if i.text_xp_max > i.text_xp else ''}",
            cooldown=i.text_cooldown_seconds, velocita=i.xp_percentuale,
            voce_xp=i.voice_xp_per_minute, voce_coin=i.voice_coins_per_minute,
            daily=i.daily_coins, work_min=i.work_min, work_max=i.work_max, moneta=i.currency_name,
            tassa=i.pay_tax_pct, minimo=tetto(i.pay_min, "lvl_imp_nessuno_m"),
            massimo=tetto(i.pay_max, "lvl_imp_nessun_tetto"), livello_max=tetto(i.max_level, "lvl_imp_nessun_tetto"),
            conferma=sn(i.shop_confirm), sfondi=sn(i.card_images),
            azzera=t(_CHIAVI_AZZERA_SU[i.azzera_su], lingua),
            copia=t("lvl_imp_con_copia", lingua) if i.copia_su_uscita else "",
            blocca_xp=sn(i.blocca_xp), blocca_azzera=sn(i.blocca_azzeramento),
        ),
        inline=False,
    )
    # LIV-073: il riepilogo comprende anche come si guadagna XP (/admin-livelli-guadagno).
    canali_modo = t("lvl_imp_canali_elenco" if i.canali_modo == "solo_questi" else "lvl_imp_canali_tutti", lingua)
    prefissi = " ".join("`" + p.replace("`", "") + "`" for p in i.prefissi_ignorati)
    messaggi = (
        t("lvl_imp_messaggi_parola", lingua, xp=i.xp_per_parola, massimo=i.parole_max)
        if i.xp_modo == "parola" else t("lvl_imp_messaggi_fisso", lingua)
    )
    impegno = (
        t("lvl_imp_impegno_si", lingua, xp=i.bonus_impegno, caratteri=i.impegno_caratteri)
        if i.bonus_impegno else t("lvl_imp_impegno_no", lingua)
    )
    embed.add_field(
        name=t("lvl_imp_guadagno_titolo", lingua),
        value=t(
            "lvl_imp_guadagno_testo", lingua,
            formula=i.formula, messaggi=messaggi, impegno=impegno,
            comandi=sn(i.xp_comandi), thread=sn(i.xp_thread), forum=sn(i.xp_forum), vocale_chat=sn(i.xp_chat_vocale),
            persone=i.voce_min_persone, antifarm=sn(i.anti_farm), canali=canali_modo,
            prefissi=t("lvl_imp_prefissi", lingua, prefissi=prefissi) if prefissi else "",
        ),
        inline=False,
    )
    embed.add_field(
        name=t("lvl_imp_annuncio_titolo", lingua),
        value=annuncio + (f" — {', '.join(filtri)}" if filtri else ""),
        inline=False,
    )
    embed.add_field(name=t("lvl_imp_ruoli_premio", lingua), value=t(_CHIAVI_PREMI[i.reward_mode], lingua), inline=True)
    embed.add_field(
        name=t("lvl_imp_moltiplicatori", lingua), value=t(_CHIAVI_MOLTIPLICATORI[i.multiplier_mode], lingua), inline=True
    )

    def elenco(righe: list[str]) -> str:
        if not righe:
            return t("lvl_imp_nessuno", lingua)
        testo = ", ".join(righe[:15])
        return testo + (t("lvl_imp_e_altri", lingua, quanti=len(righe) - 15) if len(righe) > 15 else "")

    embed.add_field(
        name=t("lvl_imp_senza_xp", lingua),
        value=elenco([f"<#{c}>" for c in sorted(config.canali_esclusi)]
                     + [f"<@&{r}>" for r in sorted(config.ruoli_esclusi)]),
        inline=False,
    )
    embed.add_field(
        name=t("lvl_imp_moltiplicatori_attivi", lingua),
        value=elenco([f"<#{c}> ×{f:g}" for c, f in sorted(config.mult_canali.items())]
                     + [f"<@&{r}> ×{f:g}" for r, f in sorted(config.mult_ruoli.items())]),
        inline=False,
    )
    return embed
_SG_BOOST = ("boost", "Boost XP/coin del Sistema Gilde/Clan.")


# Gli ID dello shop sono interi a 32 bit nel database: oltre darebbe un errore di Postgres.
IdOggetto = app_commands.Range[int, 1, 2_147_483_647]


class ConfermaAcquistoView(BaseView):
    """
    «Confermi?» prima di un acquisto nel negozio (ECO-069). Solo chi ha dato il
    comando può premere; il bottone vale una volta sola. L'acquisto passa dallo
    stesso codice di /monete shop buy, quindi resta una scrittura atomica.
    """

    def __init__(
        self, cog, interazione_comando: discord.Interaction, item_id: int, prezzo: int, lingua: str = "it"
    ) -> None:
        super().__init__(timeout=60)
        self.conferma.label = t("leveling_btn_conferma", lingua)
        self.annulla.label = t("leveling_btn_annulla", lingua)
        self.cog = cog
        self.interazione_comando = interazione_comando
        self.item_id = item_id
        self.prezzo = prezzo  # quello mostrato a chi conferma
        self.autore_id = interazione_comando.user.id
        self._usata = False

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        if interaction.user.id != self.autore_id:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_solo_chi_ha_usato_il"), ephemeral=True
            )
            return False
        return True

    @discord.ui.button(style=discord.ButtonStyle.success)
    async def conferma(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if self._usata:  # nessun await tra controllo e segno: due clic non passano insieme
            await interaction.response.send_message(await testo_per(interaction, "leveling_gia_fatto"), ephemeral=True)
            return
        self._usata = True
        self.stop()
        try:
            await self.interazione_comando.edit_original_response(content=await testo_per(interaction, "leveling_acquisto_in_corso"), view=None)
        except discord.HTTPException:
            pass
        await self.cog._acquista(interaction, self.item_id, prezzo_atteso=self.prezzo)

    @discord.ui.button(style=discord.ButtonStyle.secondary)
    async def annulla(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        self._usata = True
        self.stop()
        await interaction.response.edit_message(content=await testo_per(interaction, "leveling_acquisto_annullato", pubblica=True), view=None)


MAX_FILE_RIGHE_SHOP = 64 * 1024


async def _leggi_righe_shop(allegato: discord.Attachment) -> tuple[list[str], str | None]:
    """Righe di un file di testo per un oggetto «a elenco»; o la chiave del testo del rifiuto."""
    if allegato.size > MAX_FILE_RIGHE_SHOP:
        return [], "leveling_shop_file_troppo_grande"
    try:
        contenuto = (await leggi_allegato(allegato)).decode("utf-8")
    except (UnicodeDecodeError, discord.HTTPException):
        return [], "leveling_shop_file_illeggibile"
    return contenuto.splitlines(), None


async def _rispondi(interaction: discord.Interaction, testo: str) -> None:
    """Risposta effimera: dopo un defer() va nel followup, se no nella risposta."""
    if interaction.response.is_done():
        await interaction.followup.send(testo, ephemeral=True)
    else:
        await interaction.response.send_message(testo, ephemeral=True)


async def _rispondi_shop(
    interaction: discord.Interaction, testo: str, differita: bool = False
) -> None:
    """Risponde in privato; `differita` = il comando aveva già fatto il defer."""
    if differita:
        await interaction.followup.send(testo, ephemeral=True)
    else:
        await interaction.response.send_message(testo, ephemeral=True)


async def _codice_in_privato(
    utente: discord.abc.User, nome: str, server: discord.Guild, riga: str | None
) -> None:
    """ECO-067: la riga comprata anche in DM (il messaggio effimero sparisce). DM chiusi: pazienza."""
    if riga is None:
        return
    try:
        await utente.send(await testo_guild(server, "leveling_il_tuo_codice_per_server", nome=nome, server_nome=taglia(server.name, 100), riga=riga))
    except discord.HTTPException:
        logger.info("Codice dello shop non mandato in DM a %s: DM chiusi.", utente.id)


class LevelingCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._colori_icona: BoundedCache[tuple, str] = BoundedCache(max_size=500)
        self._ultimo_drop: dict[int, float] = {}  # ECO-053: pausa tra due drop, per server
        self._voice_xp_tick.start()
        self._scadenza_ruoli_shop.start()
        self._ripara_gilde.start()

    def cog_unload(self) -> None:
        self._voice_xp_tick.cancel()
        self._scadenza_ruoli_shop.cancel()
        self._ripara_gilde.cancel()
        togli_comandi_del_cog(self)

    # ================================================================
    # XP testuale
    # ================================================================
    async def _config(self, guild_id: int) -> ConfigLivelli:
        """
        Le impostazioni dei livelli del server. Se il database non risponde
        valgono i valori di sempre: un guasto qui non deve fermare l'XP.
        """
        try:
            return await leveling_settings_repo.get_config(guild_id)
        except Exception:
            logger.warning("Impostazioni dei livelli non lette per %s: uso quelle di base.", guild_id)
            return ConfigLivelli()

    async def _con_moneta(self, embed: discord.Embed, guild_id: int) -> discord.File:
        """D38: miniatura della moneta del server sull'embed; il file va passato a `file=`."""
        try:
            immagine = await leveling_settings_repo.get_immagine_moneta(guild_id)
        except Exception:
            logger.warning("Immagine della moneta non letta per %s: uso quella di iYokai.", guild_id)
            immagine = None
        return aggiungi_moneta(embed, immagine)

    async def _moneta(self, guild_id: int) -> str:
        """ECO-001: come questo server chiama la moneta (di base «coin»)."""
        return (await self._config(guild_id)).impostazioni.currency_name

    @staticmethod
    async def _xp_totale(guild_id: int, user_id: int) -> int:
        """LIV-031: gli XP totali per il segnaposto {xp} dell'annuncio."""
        return (await leveling_repo.get_totals(guild_id, user_id)).xp_total

    async def _annuncia_level_up(
        self,
        member: discord.Member,
        guild: discord.Guild,
        canale_corrente,
        new_level: int,
        impostazioni: LevelingSettings,
        livello_precedente: int | None = None,
    ) -> None:
        """
        Dice del level-up dove ha scelto il server (spento, canale in cui
        è successo, DM, canale scelto). Un errore di Discord non ferma mai
        l'assegnazione dei ruoli.
        """
        try:
            await leveling_repo.registra_level_up(guild.id, member.id, new_level)  # LIV-039
        except Exception:
            logger.warning("Level-up di %s non registrato nel server %s.", member.id, guild.id)
        ha_premio = False
        ruoli_premio: list[str] = []
        if impostazioni.levelup_only_rewards or impostazioni.levelup_testo:
            premi = await level_reward_repo.get_rewards_up_to_level(guild.id, new_level)
            # Con un salto di più livelli conta il premio di qualunque livello saltato.
            prima = new_level - 1 if livello_precedente is None else min(livello_precedente, new_level - 1)
            dati = [r for r in premi if prima < r.level_threshold <= new_level]
            ha_premio = bool(dati)
            ruoli_premio = [f"<@&{r.role_id}>" for r in dati]
        if not deve_annunciare(new_level, impostazioni, ha_premio, livello_precedente):
            return

        if impostazioni.levelup_testo:  # LIV-034
            testo = rendi_annuncio(
                impostazioni.levelup_testo, utente=member.mention, livello=new_level,
                server=guild.name, ruoli_premio=ruoli_premio,
                xp=await self._xp_totale(guild.id, member.id) if "{xp}" in impostazioni.levelup_testo else 0,
            )
        else:
            testo = t(
                "leveling_levelup_annuncio", await lingua_risposta(guild.id, pubblica=True),
                mention=member.mention, livello=new_level,
            )
        if impostazioni.levelup_mode == "dm":
            destinazione = member
        elif impostazioni.levelup_mode == "canale_scelto":
            destinazione = guild.get_channel(impostazioni.levelup_channel_id or 0)
        else:
            destinazione = canale_corrente
        if destinazione is None:
            return
        extra: dict = {}
        embed = await self._embed_annuncio(guild, member, impostazioni, testo, new_level, ruoli_premio)  # LIV-032
        file = await self._immagine_annuncio(member, impostazioni, new_level)  # LIV-033
        if file is not None:
            extra["file"] = file
            if embed is not None:
                embed.set_image(url=f"attachment://{file.filename}")
        if embed is not None:
            extra["embed"] = embed
        try:
            # Si menziona solo chi è salito di livello: mai ruoli, mai @everyone.
            await destinazione.send(
                testo, allowed_mentions=discord.AllowedMentions(users=[member], roles=False, everyone=False), **extra
            )
        except discord.HTTPException:
            return
        if isinstance(destinazione, discord.TextChannel):  # voce facoltativa del server (solo in un canale, mai nei privati)
            lancia_evento_vocale(guild.id, "livello", destinazione, [member.display_name], livello=new_level)

    async def _embed_annuncio(self, guild, member, impostazioni, testo: str, new_level: int, ruoli_premio: list[str]) -> discord.Embed | None:
        """LIV-032: l'embed salvato scelto dal server, con i segnaposto; None se non c'è o non è valido."""
        if not impostazioni.levelup_embed:
            return None
        try:
            salvato = await saved_embed_repo.get(guild.id, impostazioni.levelup_embed)
            if salvato is None:
                return None
            xp = await self._xp_totale(guild.id, member.id)
            return embed_con_segnaposto(
                salvato.data,
                lambda t: rendi_annuncio(t, utente=member.mention, livello=new_level, server=guild.name, ruoli_premio=ruoli_premio, xp=xp),
            )
        except Exception:
            logger.warning("Embed dell'annuncio non pronto nel server %s.", guild.id, exc_info=True)
            return None

    async def _immagine_annuncio(self, member, impostazioni, new_level: int) -> discord.File | None:
        """LIV-033: la piccola card del level-up; Pillow fuori dal ciclo principale, se fallisce l'annuncio parte senza."""
        if not impostazioni.levelup_immagine:
            return None
        try:
            try:
                avatar = await member.display_avatar.read()
            except Exception:
                avatar = None
            png = await run_image_task(render_levelup_card, member.display_name, new_level, avatar)
            return discord.File(io.BytesIO(png), filename="level-up.png")
        except (SandboxNonDisponibile, Exception):
            logger.warning("Immagine del level-up non disegnata per %s.", member.id, exc_info=True)
            return None

    async def _grant_level_rewards(
        self,
        member: discord.Member,
        guild: discord.Guild,
        new_level: int,
        modo: str = "accumula",
        togli_superiori: bool = False,
        esecutore: discord.Member | None = None,
        avvisa: bool = False,
    ) -> bool:
        """
        Vero se i ruoli sono a posto, falso se Discord ha rifiutato la modifica.
        Condiviso tra XP testuale e vocale (SPEC.md §15.13) — un
        solo punto che assegna i ruoli-premio, non due copie della
        stessa logica. Salta i ruoli che il membro ha già (un
        re-invio ripetuto non deve fallire né generare richieste
        Discord inutili).

        `modo` (NF-15): "accumula" tiene tutti i ruoli dei livelli
        raggiunti; "sostituisci" dà solo quello del livello più alto e
        toglie gli altri ruoli-premio.

        SEC-4/SEC-17: l'assegnazione è automatica (self_service=True),
        quindi ogni ruolo viene ricontrollato con check_role_assignable
        prima di assegnarlo — il ruolo può aver preso permessi
        pericolosi dopo la configurazione del ruolo-premio.

        `esecutore` (modifica a mano dello staff): chi ha lanciato il comando
        non può far dare o togliere ruoli più in alto del suo (a meno che
        non sia il proprietario del server): vale per assegnare e togliere.

        `avvisa` (LIV-047): manda il DM ai ruoli dati che lo chiedono; si usa quando si sale di
        livello, non nel ricontrollo. Un DM chiuso si ignora. Senza il permesso «Gestisci ruoli»
        il bot salta tutto e lo scrive nel registro una volta sola per server.
        """
        def fuori_gerarchia(ruolo: discord.Role) -> bool:
            return (
                esecutore is not None
                and esecutore.id != guild.owner_id
                and ruolo.position >= esecutore.top_role.position
            )

        ricompense = await level_reward_repo.get_rewards_up_to_level(guild.id, new_level)
        non_piu_raggiunti = []
        if togli_superiori:
            non_piu_raggiunti = [
                r.role_id
                for r in await level_reward_repo.list_rewards(guild.id)
                if r.level_threshold > new_level
            ]
        if any(r.livello_vocale for r in ricompense):  # LIV-046: serve anche il livello vocale
            impostazioni_voce = (await self._config(guild.id)).impostazioni
            livello_vocale = level_for_xp(
                await leveling_repo.xp_vocale(guild.id, member.id), impostazioni_voce.max_level, impostazioni_voce.formula
            )
            mancanti = [r for r in ricompense if r.livello_vocale > livello_vocale]
            ricompense = [r for r in ricompense if r.livello_vocale <= livello_vocale]
            if togli_superiori:
                non_piu_raggiunti += [r.role_id for r in mancanti]
        if not ricompense and not non_piu_raggiunti:
            return True

        id_da_dare, id_da_togliere = scegli_premi(ricompense, modo)
        id_ruoli_posseduti = {ruolo.id for ruolo in member.roles}
        da_assegnare = []
        for role_id in id_da_dare:
            if role_id in id_ruoli_posseduti:
                continue
            ruolo = guild.get_role(role_id)
            if ruolo is None:
                continue
            if check_role_assignable(guild, ruolo, guild.me, self_service=True) is not None:
                self._avvisa_una_volta(guild.id, ruolo.id, "Ruolo-premio %s non assegnabile (gerarchia o permessi).")
                continue
            if fuori_gerarchia(ruolo):
                continue
            da_assegnare.append(ruolo)

        da_togliere = []
        for role_id in id_da_togliere:
            if role_id not in id_ruoli_posseduti:
                continue
            ruolo = guild.get_role(role_id)
            # Si tolgono solo i ruoli che il bot può gestire (gerarchia).
            if ruolo is None or ruolo.managed or ruolo.position >= guild.me.top_role.position:
                continue
            if fuori_gerarchia(ruolo):
                continue
            da_togliere.append(ruolo)

        da_togliere_sempre = []
        for role_id in non_piu_raggiunti:
            ruolo = guild.get_role(role_id) if role_id in id_ruoli_posseduti else None
            if ruolo is None or ruolo.managed or ruolo.position >= guild.me.top_role.position:
                continue
            if fuori_gerarchia(ruolo):
                continue
            da_togliere_sempre.append(ruolo)

        if (da_assegnare or da_togliere or da_togliere_sempre) and not guild.me.guild_permissions.manage_roles:
            self._avvisa_una_volta(guild.id, 0, "Al bot manca «Gestisci ruoli»: ruoli-premio %s saltati.")
            return False

        # "Sostituisci": i vecchi ruoli si tolgono SOLO se il nuovo è arrivato
        # (o c'era già). Un ruolo nuovo non assegnabile non lascia il membro
        # senza nessun ruolo-premio.
        nuovo_assicurato = all(
            r in id_ruoli_posseduti or r in {x.id for x in da_assegnare} for r in id_da_dare
        )
        try:
            if da_assegnare:
                await add_roles_se_libero(member, 
                    *da_assegnare, reason=await motivo_registro(guild, "reg_leveling_ruolo_premio_per_aver_raggiunto", new_level=new_level)
                )
            if da_togliere and nuovo_assicurato:
                await member.remove_roles(
                    *da_togliere, reason=await motivo_registro(guild, "reg_leveling_ruolo_premio_sostituito_al_livello", new_level=new_level)
                )
            if da_togliere_sempre:
                await member.remove_roles(
                    *da_togliere_sempre,
                    reason=await motivo_registro(guild, "reg_leveling_livello_sceso_ruolo_premio_non", new_level=new_level),
                )
        except discord.HTTPException:
            logger.warning(
                "Impossibile aggiornare i ruoli-premio di %s nel server %s.", member.id, guild.id
            )
            return False
        if avvisa and da_assegnare:
            await self._avvisa_in_dm(member, guild, da_assegnare, ricompense)
        return True

    def _avvisa_una_volta(self, guild_id: int, ruolo_id: int, messaggio: str) -> None:
        """Un problema di ruoli (gerarchia, permesso) si scrive nel registro una volta sola per server e ruolo."""
        visti = self.__dict__.setdefault("_problemi_ruoli", BoundedCache(max_size=5_000))
        if (guild_id, ruolo_id) in visti:
            return
        visti.set((guild_id, ruolo_id), True)
        logger.warning(messaggio + " Server %s.", ruolo_id or guild_id, guild_id)

    async def _avvisa_in_dm(self, member, guild, dati: list, ricompense: list) -> None:
        """LIV-047: DM per i ruoli appena dati che lo chiedono. DM chiusi: si ignora, mai un secondo tentativo."""
        vogliono = {r.role_id for r in ricompense if r.avvisa_dm}
        nomi = [ruolo.name for ruolo in dati if ruolo.id in vogliono]
        if not nomi:
            return
        testo = await testo_guild(guild, "premi_dm", server=taglia(guild.name, 100), ruoli=", ".join(nomi))
        try:
            await member.send(testo[:2000])
        except discord.HTTPException:
            logger.info("Avviso del ruolo-premio non mandato a %s: DM chiusi.", member.id)

    async def _ha_premi_vocali(self, guild_id: int) -> bool:
        """LIV-046: il server ha ruoli premio con livello vocale? Si rilegge ogni 5 minuti, non a ogni minuto vocale."""
        memoria = self.__dict__.setdefault("_premi_vocali", BoundedCache(max_size=5_000))
        adesso = time.monotonic()
        noto = memoria.get(guild_id)
        if noto is not None and adesso - noto[0] < 300:
            return noto[1]
        valore = await level_reward_repo.ha_requisiti_vocali(guild_id)
        memoria.set(guild_id, (adesso, valore))
        return valore

    async def sincronizza_premi(self, guild, member, forza: bool = False):
        """
        LIV-043: rimette a posto i ruoli-premio di un membro in base al suo livello (dà quelli
        raggiunti, toglie gli altri). Al massimo una volta ogni 10 minuti per membro, salvo `forza`.
        None = in pausa o bot; altrimenti l'esito di `_grant_level_rewards`.
        """
        if getattr(member, "bot", False):
            return None
        visti = self.__dict__.setdefault("_sincronia", BoundedCache(max_size=20_000))
        chiave = (guild.id, member.id)
        adesso = time.monotonic()
        ultima = visti.get(chiave)
        if not forza and ultima is not None and adesso - ultima < SECONDI_PAUSA_SINCRONIA:
            return None
        visti.set(chiave, adesso)
        impostazioni = (await self._config(guild.id)).impostazioni
        livello = (await leveling_repo.get_totals(guild.id, member.id)).level
        return await self._grant_level_rewards(
            member, guild, livello, impostazioni.reward_mode, togli_superiori=True
        )

    async def sincronizza_server(self, guild, user_ids=()) -> int:
        """
        LIV-043: ricontrolla i premi di chi tiene un ruolo-premio e delle persone indicate (dopo un
        azzeramento o un ripristino). A lotti di 50 con pausa: niente raffiche verso Discord.
        Restituisce quanti membri ha controllato.
        """
        membri: dict[int, discord.Member] = {}
        for premio in await level_reward_repo.list_rewards(guild.id):
            ruolo = guild.get_role(premio.role_id)
            for m in getattr(ruolo, "members", []) or []:
                membri[m.id] = m
        for uid in user_ids:
            if uid not in membri and (m := guild.get_member(uid)) is not None:
                membri[uid] = m
        elenco = list(membri.values())
        for inizio in range(0, len(elenco), LOTTO_SINCRONIA):
            for m in elenco[inizio:inizio + LOTTO_SINCRONIA]:
                try:
                    await self.sincronizza_premi(guild, m, forza=True)
                except Exception:
                    logger.warning("Premi di %s non ricontrollati nel server %s.", m.id, guild.id, exc_info=True)
            if inizio + LOTTO_SINCRONIA < len(elenco):
                await asyncio.sleep(SECONDI_TRA_LOTTI)
        return len(elenco)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        """LIV-043: chi rientra riprende i suoi ruoli-premio (se il modulo è acceso)."""
        try:
            if member.bot or not await db.is_module_active_for_guild(member.guild.id, MODULE_LEVELING):
                return
            await self.sincronizza_premi(member.guild, member)
        except Exception:
            logger.warning("Premi di %s non ricontrollati all'ingresso.", member.id, exc_info=True)

    class DropClaimView(BaseView):
        """
        "Primo che clicca vince" — self.claimed_by è lo stato
        condiviso in memoria per QUESTO drop specifico (un'istanza
        per drop, non persistita: se il bot si riavvia mentre un
        drop è ancora aperto, va semplicemente perso, accettabile
        per una piccola sorpresa occasionale).
        """

        def __init__(self, guild_id: int, amount: int, lingua: str = "it") -> None:
            super().__init__(timeout=120)
            self.guild_id = guild_id
            self.amount = amount
            self.lingua = lingua  # lingua del server: il drop è un messaggio pubblico
            self.claimed_by: int | None = None
            self.raccogli.label = t("leveling_drop_raccogli", lingua)

        @discord.ui.button(emoji="💰", style=discord.ButtonStyle.success)
        async def raccogli(
            self, interaction: discord.Interaction, button: discord.ui.Button
        ) -> None:
            # BUG-17: nessun await tra controllo e assegnazione: è atomico.
            if self.claimed_by is not None:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_questo_drop_gia_stato_raccolto"), ephemeral=True
                )
                return

            self.claimed_by = interaction.user.id
            await leveling_repo.add_coins(self.guild_id, interaction.user.id, self.amount)

            button.disabled = True
            button.label = t("leveling_drop_raccolto_da", self.lingua, nome=interaction.user.display_name)
            await interaction.response.edit_message(view=self)

    async def _colore_server(self, guild: discord.Guild, impostazioni: LevelingSettings) -> str | None:
        """LIV-056: il colore predefinito delle card del server; «auto» è il colore medio dell'icona."""
        scelto = impostazioni.card_colore
        if scelto.startswith("#"):
            return scelto
        if scelto != "auto" or guild.icon is None:
            return None
        chiave = (guild.id, guild.icon.key)
        noto = self._colori_icona.get(chiave)
        if noto is not None:
            return noto or None  # "" = icona già provata e non leggibile
        try:
            colore = await run_image_task(colore_medio, await guild.icon.read())
        except (SandboxNonDisponibile, Exception):
            colore = None
        self._colori_icona.set(chiave, colore or "")
        return colore

    async def _xp_testuale(
        self, message: discord.Message, config: ConfigLivelli, id_ruoli: list[int], id_canale: list[int]
    ) -> None:
        # Chi è escluso (canale, categoria o ruolo) non dà XP nemmeno alla
        # gilda: questo metodo non viene chiamato (vedi on_message).
        impostazioni = config.impostazioni
        # LIV-018: i comandi di altri bot (prefisso) non danno XP.
        if ha_prefisso_ignorato(message.content, impostazioni.prefissi_ignorati):
            return
        clan = await guild_clan_repo.get_member_clan_in_guild(message.guild.id, message.author.id)
        if clan is not None and clan.officialized:
            # Lato TESTUALE del guadagno ×2 di gilda (SPEC.md
            # §15.14) — indipendente dall'XP personale sotto: stesso
            # cooldown del testo normale, nessuna coin, nessun boost
            # (scoped al solo vocale, Fase 54). Un fallimento qui non
            # deve mai impedire l'XP personale.
            await guild_clan_repo.apply_text_tick(clan.id, message.author.id)

        await self._assegna_xp_testo(
            message.author, message.guild, message.channel, config, id_ruoli, id_canale,
            xp_messaggio(
                impostazioni, message.content,
                any((a.content_type or "").startswith("image/") for a in message.attachments),
            ),
        )

    async def _assegna_xp_testo(
        self, utente, guild, canale, config: ConfigLivelli, id_ruoli: list[int], id_canale: list[int], base: int
    ) -> None:
        """Dà l'XP testuale (stessa attesa per messaggi e comandi) e annuncia il level-up."""
        impostazioni = config.impostazioni
        importo = xp_con_moltiplicatore(base, config.moltiplicatore(id_canale, id_ruoli) * await _fattore_voto(guild.id, utente.id))
        risultato = await leveling_repo.add_text_xp(
            guild.id,
            utente.id,
            amount=importo,
            cooldown_seconds=impostazioni.text_cooldown_seconds,
            max_level=impostazioni.max_level,
            formula=impostazioni.formula,
        )
        if risultato.granted and risultato.leveled_up:
            await self._annuncia_level_up(
                utente, guild, canale, risultato.new_level, impostazioni, risultato.previous_level,
            )
            await self._grant_level_rewards(
                utente, guild, risultato.new_level, impostazioni.reward_mode, avvisa=True
            )

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent) -> None:
        """
        LIV-008/009: XP a chi mette una reazione e a chi la riceve (spento di base). Mai su se stessi,
        mai da o verso un bot; stesse esclusioni dell'XP dei messaggi; attesa e tetto al giorno nel database.
        """
        membro = payload.member
        if payload.guild_id is None or membro is None or membro.bot:
            return
        guild = membro.guild
        try:
            if not await db.is_module_active_for_guild(guild.id, MODULE_LEVELING):
                return
            config = await self._config(guild.id)
            imp = config.impostazioni
            if not (imp.xp_reazione_messa or imp.xp_reazione_ricevuta):
                return
            canale = guild.get_channel_or_thread(payload.channel_id)
            id_canale = id_canali_per_le_regole(canale) if canale is not None else [payload.channel_id]
            if not contesto_con_xp(imp, tipo_di_canale(canale)):
                return
            autore_id = payload.message_author_id
            if autore_id is None or autore_id == membro.id:
                return  # autore ignoto o reazione al proprio messaggio
            autore = guild.get_member(autore_id)
            if autore is not None and autore.bot:
                return
            if imp.xp_reazione_messa:
                await self._xp_reazione(membro, canale, id_canale, config, "messa", imp.xp_reazione_messa)
            if imp.xp_reazione_ricevuta and autore is not None:
                await self._xp_reazione(autore, canale, id_canale, config, "ricevuta", imp.xp_reazione_ricevuta)
        except Exception:
            logger.warning("XP della reazione non assegnati (server %s).", guild.id, exc_info=True)

    async def _xp_reazione(
        self, utente, canale, id_canale: list[int], config: ConfigLivelli, direzione: str, base: int
    ) -> None:
        imp = config.impostazioni
        id_ruoli = [r.id for r in getattr(utente, "roles", [])]
        if config.e_escluso(id_canale, id_ruoli) or await blacklist_repo.is_user_blacklisted(utente.id):
            return
        importo = xp_con_moltiplicatore(base, config.moltiplicatore(id_canale, id_ruoli) * await _fattore_voto(utente.guild.id, utente.id))
        risultato = await leveling_repo.add_reaction_xp(
            utente.guild.id, utente.id, importo, direzione, imp.reazioni_attesa,
            max_level=imp.max_level, formula=imp.formula, tetto_giorno=MAX_REAZIONI_AL_GIORNO,
        )
        if risultato.granted and risultato.leveled_up:
            await self._annuncia_level_up(
                utente, utente.guild, canale, risultato.new_level, imp, risultato.previous_level
            )
            await self._grant_level_rewards(
                utente, utente.guild, risultato.new_level, imp.reward_mode, avvisa=True
            )

    @commands.Cog.listener()
    async def on_app_command_completion(self, interaction: discord.Interaction, command) -> None:
        """LIV-017: un comando slash riuscito dà XP, se il server lo ha acceso (di base no)."""
        utente, guild = interaction.user, interaction.guild
        if guild is None or utente is None or getattr(utente, "bot", False):
            return
        if interaction.type is not discord.InteractionType.application_command:
            return
        try:
            if not await db.is_module_active_for_guild(guild.id, MODULE_LEVELING):
                return
            config = await self._config(guild.id)
            if not config.impostazioni.xp_comandi:
                return
            if await blacklist_repo.is_user_blacklisted(utente.id):
                return
            id_ruoli = [r.id for r in getattr(utente, "roles", [])]
            id_canale = id_canali_per_le_regole(interaction.channel) if interaction.channel else []
            if config.e_escluso(id_canale, id_ruoli):
                return
            # Importo fisso (non conta parole): stessa attesa dell'XP dei messaggi, così non si somma.
            await self._assegna_xp_testo(
                utente, guild, interaction.channel, config, id_ruoli, id_canale, config.impostazioni.text_xp
            )
        except Exception:
            logger.warning("XP del comando non assegnati (server %s).", guild.id, exc_info=True)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or message.guild is None:
            return
        # I messaggi di sistema (boost, messaggio fissato, benvenuto
        # automatico) hanno un autore vero ma non li ha scritti lui.
        if message.type not in TIPI_DI_MESSAGGIO_CON_XP:
            return

        # SEC-10: un utente in blacklist non deve continuare a
        # guadagnare XP/coin scrivendo messaggi.
        if await blacklist_repo.is_user_blacklisted(message.author.id):
            return

        if not await db.is_module_active_for_guild(message.guild.id, MODULE_LEVELING):
            return

        config = await self._config(message.guild.id)
        id_ruoli = [r.id for r in getattr(message.author, "roles", [])]
        # NF-15: canali e ruoli senza XP. Il drop sotto resta indipendente.
        # Un thread o un post di forum vale come il suo canale di origine.
        id_canale = id_canali_per_le_regole(message.channel)
        if not config.e_escluso(id_canale, id_ruoli) and contesto_con_xp(
            config.impostazioni, tipo_di_canale(message.channel)
        ):
            # NF-28: i messaggi contano per i giveaway che chiedono un minimo,
            # con le stesse esclusioni e la stessa attesa dell'XP testuale.
            try:
                await giveaway_repo.count_message(
                    message.guild.id, message.author.id,
                    config.impostazioni.text_cooldown_seconds,
                )
            except Exception:
                logger.warning("Messaggi dei giveaway non contati nel server %s.", message.guild.id)
            await self._xp_testuale(message, config, id_ruoli, id_canale)

        await self._drop_casuale(message, config.impostazioni)

    async def _drop_casuale(self, message: discord.Message, impostazioni: LevelingSettings) -> None:
        """ECO-053: con la probabilità scelta dal server compare un drop (primo che clicca vince)."""
        per_mille = getattr(impostazioni, "drop_per_mille", 5)  # le impostazioni finte dei test possono non averlo
        if per_mille <= 0:
            return
        if getattr(impostazioni, "drop_canale_id", None) and impostazioni.drop_canale_id not in id_canali_per_le_regole(message.channel):
            return
        # Il tiro si riscala sulla probabilità di base (0,5%): scatta se tiro < probabilità del server.
        if not should_trigger_drop(random.random() * DEFAULT_DROP_CHANCE / (per_mille / 1000)):
            return
        adesso = time.monotonic()
        if adesso - self._ultimo_drop.get(message.guild.id, -1e9) < getattr(impostazioni, "drop_pausa", 0):
            return
        self._ultimo_drop[message.guild.id] = adesso
        importo = random.randint(getattr(impostazioni, "drop_min", DEFAULT_MIN_COINS), max(getattr(impostazioni, "drop_min", DEFAULT_MIN_COINS), getattr(impostazioni, "drop_max", DEFAULT_MAX_COINS)))
        view = self.DropClaimView(message.guild.id, importo, await lingua_risposta(message.guild.id, pubblica=True))
        try:
            await message.channel.send(
                await testo_guild(message.guild, "leveling_e_apparso_un_drop_di", importo=importo, moneta=getattr(impostazioni, 'currency_name', 'coin')),
                view=view,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except discord.HTTPException:
            pass

    # ================================================================
    # XP vocale — task periodico
    # ================================================================
    @giro_periodico(seconds=60)
    async def _voice_xp_tick(self) -> None:
        for guild in self.bot.guilds:
            try:
                if not await db.is_module_active_for_guild(guild.id, MODULE_LEVELING):
                    continue
                await self._process_guild_voice_xp(guild)
            except Exception:
                # Un errore in UN server non deve interrompere il
                # giro per tutti gli altri.
                logger.exception(
                    "Errore nel calcolo XP vocale per il server %s", guild.id
                )

    @_voice_xp_tick.before_loop
    async def _before_voice_xp_tick(self) -> None:
        await self.bot.wait_until_ready()

    # SC5-3: le gilde fatte prima della correzione perdono «Gestisci canali» sulla categoria. Lo stato si legge
    # da Discord, quindi dopo la correzione il giro non chiama più niente; a ogni giro al massimo 20 gilde.
    @giro_periodico(hours=6)
    async def _ripara_gilde(self) -> None:
        sistemate = 0
        for guild in list(self.bot.guilds):
            for clan in await guild_clan_repo.list_clans(guild.id):
                categoria = guild.get_channel(clan.category_id) if clan.category_id is not None else None
                if categoria is None or not membri_con_gestione_sulla_categoria(guild, categoria):
                    continue
                await ripara_gilda(guild, categoria)
                sistemate += 1
                if sistemate >= MAX_GILDE_CORRETTE_PER_GIRO:
                    return

    @_ripara_gilde.before_loop
    async def _before_ripara_gilde(self) -> None:
        await self.bot.wait_until_ready()

    # ECO-063: toglie i ruoli comprati nello shop che sono scaduti.
    @giro_periodico(minutes=5)
    async def _scadenza_ruoli_shop(self) -> None:
        await self.togli_ruoli_shop_scaduti()

    @_scadenza_ruoli_shop.before_loop
    async def _before_scadenza_ruoli_shop(self) -> None:
        await self.bot.wait_until_ready()

    async def togli_ruoli_shop_scaduti(self) -> None:
        """
        Per ogni ruolo comprato e scaduto: lo toglie e chiude l'acquisto (si
        potrà ricomprare). Membro o ruolo spariti: niente da togliere. Se
        Discord rifiuta, si riprova al giro dopo, al massimo 5 volte.
        """
        for acquisto in await shop_repo.list_expired_roles([g.id for g in self.bot.guilds]):
            guild = self.bot.get_guild(acquisto["guild_id"])
            if guild is None:
                continue  # bot non pronto per quel server: al prossimo giro
            ruolo = guild.get_role(acquisto["role_id"])
            membro = guild.get_member(acquisto["user_id"])
            if ruolo is not None and membro is not None and ruolo in membro.roles:
                try:
                    await membro.remove_roles(ruolo, reason=await motivo_registro(guild, "reg_leveling_ruolo_dello_shop_scaduto"))
                except discord.NotFound:
                    pass
                except discord.HTTPException:
                    falliti = await shop_repo.note_expiry_failure(acquisto["id"])
                    if falliti < MAX_TENTATIVI_SCADENZA:
                        continue
                    logger.warning(
                        "Ruolo shop %s non tolto a %s dopo %s tentativi: lascio perdere.",
                        acquisto["role_id"], acquisto["user_id"], falliti,
                    )
            await shop_repo.close_role_purchase(acquisto["id"])

    async def _process_guild_voice_xp(self, guild: discord.Guild) -> None:
        afk_channel_id = guild.afk_channel.id if guild.afk_channel else None

        # PERF-4: si raccolgono tutti i presenti del server e si scrive in
        # una volta sola (una query per la blacklist, una transazione per
        # l'XP), non una transazione per ogni persona.
        config = await self._config(guild.id)
        presenti: list[tuple[discord.Member, discord.VoiceChannel, bool]] = []
        moltiplicatori: dict[int, float] = {}
        for channel in guild.voice_channels:
            members = [m for m in channel.members if not m.bot]
            if not members:
                continue

            is_afk = channel.id == afk_channel_id
            for member in members:
                imp = config.impostazioni
                others_not_muted = sum(
                    1
                    for other in members
                    if other.id != member.id and (not imp.anti_farm or not other.voice.self_mute)
                )
                eligible = is_eligible_for_voice_xp(
                    is_self_deaf=member.voice.self_deaf,
                    is_afk_channel=is_afk,
                    other_members_not_self_muted=others_not_muted,
                    min_persone=imp.voce_min_persone,  # LIV-011
                    anti_farm=imp.anti_farm,  # LIV-012
                )
                id_ruoli = [r.id for r in getattr(member, "roles", [])]
                # NF-15: canali e ruoli senza XP valgono come non idonei.
                id_canale = id_canali_per_le_regole(channel)
                if config.e_escluso(id_canale, id_ruoli):
                    eligible = False
                moltiplicatori[member.id] = config.moltiplicatore(id_canale, id_ruoli) * await _fattore_voto(guild.id, member.id)
                presenti.append((member, channel, eligible))

        if not presenti:
            return

        # SEC-10: un utente in blacklist non deve continuare a
        # guadagnare XP vocale.
        bloccati = await blacklist_repo.blacklisted_among([m.id for m, _, _ in presenti])
        presenti = [p for p in presenti if p[0].id not in bloccati]
        if not presenti:
            return

        risultati = await leveling_repo.add_voice_minutes(
            guild.id,
            [(m.id, ch.id, ok) for m, ch, ok in presenti],
            impostazioni=config.impostazioni,
            moltiplicatori=moltiplicatori,
        )
        if risultati and await self._ha_premi_vocali(guild.id):
            # LIV-046: il livello vocale può essere salito anche senza un level-up totale: si ricontrolla (al massimo
            # ogni 10 minuti per membro).
            for member, _, _ in presenti:
                grant = risultati.get(member.id)
                if grant is not None and grant.xp_granted > 0 and not grant.leveled_up:
                    try:
                        await self.sincronizza_premi(guild, member)
                    except Exception:
                        logger.warning("Premi vocali di %s non ricontrollati.", member.id, exc_info=True)
        for member, channel, _ in presenti:
            grant = risultati.get(member.id)
            if grant is None or not grant.leveled_up:
                continue
            # Il canale "corrente" è quello VOCALE stesso: i canali vocali
            # moderni hanno la propria chat integrata, ed è l'unico posto
            # sensato per un task periodico che gira su più server insieme.
            await self._annuncia_level_up(
                member, guild, channel, grant.new_level, config.impostazioni,
                grant.previous_level,
            )
            await self._grant_level_rewards(
                member, guild, grant.new_level, config.impostazioni.reward_mode, avvisa=True
            )

    # ================================================================
    # Comandi
    # ================================================================
    @comando_di_gruppo(
        "level",
        nome="rank",
        descrizione="Mostra la rank card: livello, XP, posizione e coin.",
    )
    @app_commands.describe(
        member="Il membro di cui vedere la card (facoltativo)",
        colore="Il tuo colore, es. #FF8800 (resta salvato)",
        tema="Lo sfondo della tua card (resta salvato)",
        reimposta="Torna al colore, al tema e allo sfondo di base",
        sfondo="Un'immagine tua come sfondo di card e profilo (PNG, JPEG, WEBP; max 8 MB)",
        colore_testo="Colore del nome e dell'anello dell'avatar, es. #FFFFFF (resta salvato)",
        velo="Quanto il pannello copre lo sfondo, da 0 (si vede tutto) a 100 (resta salvato)",
        sfondo_pronto="Uno sfondo già pronto (al posto di un'immagine tua)",
    )
    @app_commands.choices(tema=_SCELTE_TEMA)
    @app_commands.autocomplete(sfondo_pronto=_completa_sfondo_pronto)
    async def rank(
        self,
        interaction: discord.Interaction,
        member: discord.Member | None = None,
        colore: app_commands.Range[str, 1, 20] | None = None,
        tema: app_commands.Choice[str] | None = None,
        reimposta: bool | None = None,
        sfondo: discord.Attachment | None = None,
        colore_testo: app_commands.Range[str, 1, 7] | None = None,
        velo: app_commands.Range[int, 0, 100] | None = None,
        sfondo_pronto: app_commands.Range[str, 1, 20] | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        # NF-12: il disegno e il download dell'avatar possono superare i 3
        # secondi, quindi si risponde subito.
        await interaction.response.defer()

        target = member or interaction.user
        nota = None
        vuole_cambiare = (
            colore is not None or tema is not None or reimposta or sfondo is not None
            or colore_testo is not None or velo is not None or sfondo_pronto is not None
        )
        if vuole_cambiare:
            if target.id != interaction.user.id:
                nota = await testo_per(interaction, "leveling_card_solo_la_tua", pubblica=True)
            elif reimposta:
                await leveling_repo.reset_rank_card_prefs(target.id)
                nota = await testo_per(interaction, "leveling_card_riportata_base", pubblica=True)
            else:
                esadecimale = None
                if colore is not None:
                    esadecimale = colore_valido(colore)
                    if esadecimale is None:
                        await interaction.followup.send(
                            await testo_per(interaction, "leveling_il_colore_deve_essere_nel"),
                            ephemeral=True,
                        )
                        return
                if sfondo is not None:
                    errore = await _salva_sfondo(target.id, sfondo)
                    if errore:
                        await interaction.followup.send(await testo_per(interaction, errore), ephemeral=True)
                        return
                elif sfondo_pronto is not None:  # LIV-053
                    disegnato = await _sfondo_dal_catalogo(sfondo_pronto)
                    if disegnato is None:
                        await interaction.followup.send(await testo_per(interaction, "sfondo_pronto_sconosciuto"), ephemeral=True)
                        return
                    await leveling_repo.set_sfondo_card(target.id, disegnato)
                await leveling_repo.set_rank_card_prefs(
                    target.id, colore=esadecimale, tema=tema.value if tema else None
                )
                if colore_testo is not None or velo is not None:  # LIV-051, LIV-054
                    esa_testo = colore_valido(colore_testo) if colore_testo is not None else None
                    if colore_testo is not None and esa_testo is None:
                        await interaction.followup.send(
                            await testo_per(interaction, "leveling_il_colore_deve_essere_nel"), ephemeral=True
                        )
                        return
                    await leveling_repo.set_card_extra(target.id, colore_testo=esa_testo, velo=velo)

        if isinstance(target, discord.Member):  # LIV-043: chi guarda la card ricontrolla i suoi premi
            try:
                await self.sincronizza_premi(interaction.guild, target)
            except Exception:
                logger.warning("Premi di %s non ricontrollati da /level rank.", target.id, exc_info=True)

        totali = await leveling_repo.get_totals(interaction.guild.id, target.id)
        posizione = await leveling_repo.get_xp_position(interaction.guild.id, target.id)
        colore_salvato, tema_salvato = await leveling_repo.get_rank_card_prefs(target.id)
        colore_testo_salvato, velo_salvato = await leveling_repo.get_card_extra(target.id)

        formula = (await self._config(interaction.guild.id)).impostazioni.formula
        xp_livello_attuale = xp_for_level(totali.level, formula)
        xp_prossimo_livello = xp_for_level(totali.level + 1, formula)
        progresso = totali.xp_total - xp_livello_attuale
        richiesti = xp_prossimo_livello - xp_livello_attuale
        impostazioni = (await self._config(interaction.guild.id)).impostazioni
        tetto = impostazioni.max_level
        if tetto and totali.level >= tetto:
            progresso, richiesti = 0, 0  # al livello massimo non c'è un prossimo livello

        try:
            avatar = await target.display_avatar.read()
        except Exception:  # anche errori di rete (aiohttp) dopo il defer: la card esce senza avatar
            avatar = None
        dati = DatiRankCard(
            nome=target.display_name,
            livello=totali.level,
            xp_nel_livello=progresso,
            xp_richiesti=richiesti,
            xp_totale=totali.xp_total,
            posizione=posizione,
            coin=totali.coins_total,
            colore=colore_salvato or await self._colore_server(interaction.guild, impostazioni) or COLORE_DI_BASE,
            tema=tema_salvato or TEMA_DI_BASE,
            colore_testo=colore_testo_salvato,
            velo=velo_salvato,
        )
        immagine_sfondo = None
        if impostazioni.card_images:  # LIV-055: senza sfondo suo, vale quello del server
            immagine_sfondo = await leveling_repo.get_sfondo_card(target.id) or await leveling_repo.get_sfondo_server(
                interaction.guild.id
            )
        try:
            png = await run_image_task(render_rank_card, dati, avatar, immagine_sfondo)
        except (SandboxNonDisponibile, Exception):
            logger.exception("Rank card non disegnata per %s: mando l'embed.", target.id)
            ai_cfg = await ai_repo.get_config(interaction.guild.id)  # nomi a tema (§25.69)
            embed = discord.Embed(
                title=await testo_per(interaction, "leveling_livello_di", display_name=target.display_name, pubblica=True), color=discord.Color.blurple()
            )
            embed.set_thumbnail(url=target.display_avatar.url)
            embed.add_field(
                name=await testo_per(interaction, "app_profilo_livello", pubblica=True),
                value=titolo_livello(ai_cfg.lore_tema, ai_cfg.prefisso_titolo, totali.level) if ai_cfg.prefisso_titolo else str(totali.level),
                inline=True,
            )
            nome_xp = await testo_per(interaction, "leveling_punti_totale", pubblica=True, nome=ai_cfg.nome_punti) if ai_cfg.nome_punti else await testo_per(interaction, "leveling_xp_totale", pubblica=True)
            embed.add_field(name=nome_xp, value=str(totali.xp_total), inline=True)
            embed.add_field(name=await testo_per(interaction, "leveling_coin", pubblica=True), value=str(totali.coins_total), inline=True)
            embed.add_field(
                name=await testo_per(interaction, "leveling_progresso_al_prossimo_livello", pubblica=True),
                value=await testo_per(interaction, "leveling_xp", progresso=progresso, richiesti=richiesti, pubblica=True) if richiesti else await testo_per(interaction, "leveling_livello_massimo", pubblica=True),
                inline=False,
            )
            await interaction.followup.send(nota, embed=embed)
            return

        await interaction.followup.send(nota, file=discord.File(io.BytesIO(png), filename="rank.png"))

    @comando_di_gruppo(
        "level",
        nome="premi",
        descrizione="Mostra i ruoli-premio dei livelli e i moltiplicatori di XP attivi.",
    )
    async def premi(self, interaction: discord.Interaction) -> None:
        """ECO-150: l'elenco dei premi di ogni livello (ruoli-premio) e dei moltiplicatori attivi."""
        """LIV-048 e LIV-027: elenco pubblico di ruoli-premio e moltiplicatori."""
        if await _comando_rifiutato(interaction):
            return
        guild = interaction.guild
        ricompense = await level_reward_repo.list_rewards(guild.id)
        config = await self._config(guild.id)
        lingua = await lingua_interazione(interaction, pubblica=True)  # elenco pubblico
        righe = [t("leveling_premi_riga_livello", lingua, livello=r.level_threshold, ruolo=f"<@&{r.role_id}>") for r in ricompense]
        moltiplicatori = [t("leveling_premi_molt_canale", lingua, fattore=f"{f:g}", canale=f"<#{c}>") for c, f in sorted(config.mult_canali.items())]
        moltiplicatori += [t("leveling_premi_molt_ruolo", lingua, fattore=f"{f:g}", ruolo=f"<@&{r}>") for r, f in sorted(config.mult_ruoli.items())]
        if moltiplicatori:
            modo = t(_CHIAVI_MOLTIPLICATORI[config.impostazioni.multiplier_mode], lingua)
            righe += ["", t("leveling_premi_molt_titolo", lingua, modo=modo), *moltiplicatori]
        if not righe:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_questo_server_non_ha_ruoli"), ephemeral=True
            )
            return
        await invia_lista(
            interaction, t("leveling_premi_titolo", lingua), righe, discord.Color.gold(),
            ephemeral=False, per_pagina=RUOLI_PREMIO_PER_PAGINA,
        )

    @comando_di_gruppo(
        "monete",
        nome="attese",
        descrizione="Quando potrai di nuovo usare daily e work.",
    )
    async def attese(self, interaction: discord.Interaction) -> None:
        """ECO-020: tutte le proprie pause attive in un colpo."""
        if await _comando_rifiutato(interaction):
            return
        totali = await leveling_repo.get_totals(interaction.guild.id, interaction.user.id)
        impostazioni = (await self._config(interaction.guild.id)).impostazioni
        adesso = datetime.now(timezone.utc)
        lingua = await lingua_interazione(interaction)
        righe = []
        for nome, ultima, pausa in (
            ("Daily", totali.last_daily_at, attesa_daily_secondi(impostazioni)),
            ("Work", totali.last_work_at, attesa_work_secondi(impostazioni)),
        ):
            attesa = seconds_until_next_claim(ultima, pausa, adesso)
            if attesa <= 0:
                righe.append(t("leveling_attese_disponibile", lingua, nome=nome))
            else:
                pronto = int(adesso.timestamp() + attesa)
                righe.append(t("leveling_attese_tra", lingua, nome=nome, tempo=_format_seconds(attesa), pronto=pronto))
        await interaction.response.send_message("\n".join(righe), ephemeral=True)

    @comando_di_gruppo(
        "level",
        nome="livelli-recenti",
        descrizione="Gli ultimi 25 level-up del server.",
    )
    async def livelli_recenti(self, interaction: discord.Interaction) -> None:
        """LIV-039: registro degli ultimi level-up (si riempie da solo)."""
        if await _comando_rifiutato(interaction):
            return
        ultimi = await leveling_repo.ultimi_level_up(interaction.guild.id)
        if not ultimi:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_nessun_level_up_registrato_finora"), ephemeral=True
            )
            return
        lingua = await lingua_interazione(interaction, pubblica=True)
        righe = [
            t("leveling_livelli_recenti_riga", lingua, utente=f"<@{utente}>", livello=livello, quando=int(quando.timestamp()))
            for utente, livello, quando in ultimi
        ]
        embed = discord.Embed(
            title=await testo_per(interaction, "leveling_livelli_recenti", pubblica=True), description="\n".join(righe), color=discord.Color.blurple()
        )
        await interaction.response.send_message(embed=embed, allowed_mentions=discord.AllowedMentions.none())

    @comando_di_gruppo(
        "monete",
        nome="balance",
        descrizione="Mostra i tuoi coin.",
    )
    @app_commands.describe(
        member="Il membro di cui vedere il saldo (facoltativo)",
        immagine="Sì: il saldo come immagine (il portafoglio)",
    )
    async def balance(
        self, interaction: discord.Interaction, member: discord.Member | None = None, immagine: bool = False
    ) -> None:
        if await _comando_rifiutato(interaction):
            return

        target = member or interaction.user
        if immagine:  # D137: era `/monete conto portafoglio`
            from cogs.leveling._portafoglio import invia_portafoglio

            await invia_portafoglio(interaction, target)
            return
        totali = await leveling_repo.get_totals(interaction.guild.id, target.id)
        posizione = await leveling_repo.get_coins_position(interaction.guild.id, target.id)
        lingua = await lingua_interazione(interaction, pubblica=True)
        in_classifica = t("leveling_saldo_in_classifica", lingua, posizione=posizione) if posizione else ""
        moneta = await self._moneta(interaction.guild.id)
        embed = discord.Embed(
            description=t("leveling_saldo_ha", lingua, mention=target.mention, saldo=totali.coins_total, moneta=moneta, in_classifica=in_classifica),
            color=discord.Color.gold(),
        )
        file = await self._con_moneta(embed, interaction.guild.id)
        await interaction.response.send_message(
            embed=embed, file=file, allowed_mentions=discord.AllowedMentions.none()
        )

    @comando_di_gruppo(
        "monete",
        nome="daily",
        descrizione="Riscuoti la ricompensa giornaliera.",
    )
    async def daily(self, interaction: discord.Interaction) -> None:
        if await _comando_rifiutato(interaction):
            return

        adesso = datetime.now(timezone.utc)
        impostazioni = (await self._config(interaction.guild.id)).impostazioni
        if await serve_controllo(interaction, impostazioni.controllo_per_mille):  # ECO-158
            return
        attesa_totale = attesa_daily_secondi(impostazioni)  # ECO-024
        extra = await self._bonus_serie_daily(interaction, impostazioni, adesso)  # ECO-025
        livelli_pot = await potenziamenti_repo.livelli(interaction.guild.id, interaction.user.id)  # ECO-081
        importo = con_potenziamento(impostazioni.daily_coins, livelli_pot["premio"]) + extra
        importo += importo * (await animali_repo.bonus(interaction.guild.id, interaction.user.id, "premio") + BONUS_PRESTIGIO * await sociale_repo.livello_prestigio(interaction.guild.id, interaction.user.id) + await mondo_repo.bonus_percento(interaction.guild.id, interaction.user.id)) // 100  # ECO-131, ECO-148, ECO-056/144
        riscosso = await leveling_repo.claim_daily(
            interaction.guild.id, interaction.user.id,
            importo, attesa_totale, adesso,
        )
        if not riscosso:
            totali = await leveling_repo.get_totals(interaction.guild.id, interaction.user.id)
            attesa = seconds_until_next_claim(totali.last_daily_at, attesa_totale)
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_hai_gia_riscosso_la_ricompensa", attesa=_format_seconds(attesa)),
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            await testo_guild(
                interaction.guild, "leveling_daily_riscosso", importo=importo, moneta=await self._moneta(interaction.guild.id),
                extra=await testo_guild(interaction.guild, "leveling_daily_extra", extra=extra) if extra else "",
            )
        )

    async def _bonus_serie_daily(self, interaction, impostazioni, adesso: datetime) -> int:
        """ECO-025: monete in più per i giorni di fila, se il server le ha scelte e la serie è attiva."""
        if impostazioni.daily_bonus_serie <= 0:
            return 0
        from core import progressi_service
        from core.progressi_logic import aggiorna_serie

        try:
            if not await progressi_service.attivo(interaction.guild.id):
                return 0
            serie, record, ultima, scudi, _ = await progressi_service.progressi_repo.serie_di(
                interaction.guild.id, interaction.user.id
            )
            esito = aggiorna_serie(serie, record, ultima, scudi, adesso)
        except Exception:
            logger.warning("Bonus della serie non calcolato (server %s)", interaction.guild.id, exc_info=True)
            return 0
        if not esito.contata:
            return 0
        return bonus_serie(esito.serie, impostazioni.daily_bonus_serie, impostazioni.daily_serie_max)

    @comando_di_gruppo(
        "monete",
        nome="work",
        descrizione="Lavora per guadagnare qualche coin.",
    )
    @app_commands.describe(automatico="Premium: sì = lavori da solo ogni 4 ore, no = smetti (senza: lavori ora)")
    async def work(self, interaction: discord.Interaction, automatico: bool | None = None) -> None:
        if await _comando_rifiutato(interaction):
            return
        if automatico is not None:  # ECO-050
            if automatico:
                ok = await economia_autolavoro.accendi(interaction.guild.id, interaction.user.id, bot=self.bot)
                chiave = "autolavoro_acceso" if ok else "autolavoro_serve_premium"
            else:
                await economia_autolavoro.spegni(interaction.guild.id, interaction.user.id)
                chiave = "autolavoro_spento"
            await interaction.response.send_message(await testo_per(interaction, chiave), ephemeral=True)
            return

        adesso = datetime.now(timezone.utc)
        impostazioni = (await self._config(interaction.guild.id)).impostazioni
        if await serve_controllo(interaction, impostazioni.controllo_per_mille):  # ECO-158
            return
        guadagno = await paga_lavoro(interaction.guild.id, interaction.user.id, impostazioni)  # ECO-029/081/131/148, punto unico (ECO-050)
        riscosso = await leveling_repo.claim_work(
            interaction.guild.id, interaction.user.id,
            guadagno, attesa_work_secondi(impostazioni), adesso,  # ECO-019, ECO-028
        )
        if not riscosso:
            totali = await leveling_repo.get_totals(interaction.guild.id, interaction.user.id)
            attesa = seconds_until_next_claim(totali.last_work_at, attesa_work_secondi(impostazioni))
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_sei_stanco_riposati_un_po", attesa=_format_seconds(attesa)),
                ephemeral=True,
            )
            return

        await rischio_repo.segna_turno(interaction.guild.id, interaction.user.id)
        moneta = await self._moneta(interaction.guild.id)
        await interaction.response.send_message(await testo_per(interaction, "leveling_hai_lavorato_guadagnato", pubblica=True, guadagno=guadagno, moneta=moneta))

    @comando_di_gruppo(
        "monete",
        nome="pay",
        descrizione="Trasferisci coin a un altro utente.",
    )
    @app_commands.describe(member="Chi riceve i coin", amount="Quanti coin trasferire")
    async def pay(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        amount: app_commands.Range[int, 1, None],
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        if member.id == interaction.user.id:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_puoi_pagare_te_stesso"), ephemeral=True
            )
            return
        if member.bot:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_puoi_pagare_un_bot"), ephemeral=True
            )
            return

        if await sociale_repo.ha_bloccato(member.id, interaction.user.id):  # ECO-155: chi ha bloccato non riceve
            await interaction.response.send_message(await testo_per(interaction, "soc_bloccato"), ephemeral=True)
            return
        impostazioni = (await self._config(interaction.guild.id)).impostazioni
        moneta = impostazioni.currency_name
        if impostazioni.pay_max and amount > impostazioni.pay_max:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_in_questo_server_si_possono", pay_max=impostazioni.pay_max, moneta=moneta),
                ephemeral=True,
            )
            return
        # ECO-154: tra amici nessuna tassa
        amici = await sociale_repo.sono_amici(interaction.guild.id, interaction.user.id, member.id)
        tassa = 0 if amici else tassa_su_pagamento(amount, impostazioni.pay_tax_pct)
        # Con la tassa per eccesso, 1 finirebbe tutto in cassa: il minimo diventa 2.
        minimo = max(impostazioni.pay_min, 2 if tassa else 0)
        if amount < minimo:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_in_questo_server_si_trasferiscono", minimo=minimo, moneta=moneta),
                ephemeral=True,
            )
            return
        try:
            riuscito = await leveling_repo.transfer_coins(
                interaction.guild.id, interaction.user.id, member.id, amount, tassa=tassa
            )
        except TettoSaldoRaggiunto:  # ECO-003
            await interaction.response.send_message(
                await testo_per(interaction, "eco_tetto_destinatario", moneta=moneta), ephemeral=True
            )
            return
        if not riuscito:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_hai_abbastanza_per_questo", moneta=moneta), ephemeral=True
            )
            return

        lingua = await lingua_interazione(interaction, pubblica=True)
        testo = t("leveling_pay_trasferito", lingua, mention=interaction.user.mention, amount=amount, moneta=moneta, mention2=member.mention)
        if tassa:
            testo += t("leveling_pay_tassa", lingua, tassa=tassa, arrivano=amount - tassa)
        await interaction.response.send_message(testo)

    # ================================================================
    # Classifiche
    # ================================================================
    @comando_di_gruppo(
        "level",
        nome="leaderboard",
        descrizione="Mostra la classifica del server.",
    )
    @app_commands.describe(
        metric="XP, XP da messaggi o vocale, coin, minuti in vocale o reazioni (questi: di sempre)",
        period="Questa settimana, questo mese o di sempre",
        posizioni="Quante posizioni mostrare, da 10 a 100 (a pagine)",
        solo_presenti="Sì = niente chi ha lasciato il server",
    )
    @app_commands.choices(
        metric=[
            app_commands.Choice(name="XP", value="xp"),
            app_commands.Choice(name="Coin", value="coins"),
            app_commands.Choice(name="XP da messaggi", value="xp_testo"),  # LIV-013
            app_commands.Choice(name="XP da vocale", value="xp_vocale"),  # LIV-013
            app_commands.Choice(name="Minuti in vocale", value="voce"),  # LIV-059
            app_commands.Choice(name="Reazioni messe", value="reazioni"),  # LIV-060
            app_commands.Choice(name="Reazioni ricevute", value="reazioni_ricevute"),  # LIV-060
        ],
        period=[
            app_commands.Choice(name="Questa settimana", value="week"),
            app_commands.Choice(name="Questo mese", value="month"),
            app_commands.Choice(name="Di sempre", value="alltime"),
        ],
    )
    async def leaderboard(
        self,
        interaction: discord.Interaction,
        metric: app_commands.Choice[str],
        period: app_commands.Choice[str],
        posizioni: app_commands.Range[int, 10, 100] = 10,
        solo_presenti: bool = False,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return

        richieste = min(300, posizioni * 3) if solo_presenti else posizioni  # ECO-013: se ne chiedono di più, poi si tolgono gli usciti
        if metric.value == "voce":
            voci = await leveling_repo.top_minuti_vocale(interaction.guild.id, richieste)
        elif metric.value in ("xp_testo", "xp_vocale"):  # LIV-013
            voci = await leveling_repo.top_xp_tipo(interaction.guild.id, metric.value[3:], richieste)
        elif metric.value in ("reazioni", "reazioni_ricevute"):
            voci = await leveling_repo.top_reazioni(
                interaction.guild.id, metric.value == "reazioni_ricevute", richieste
            )
        elif metric.value == "xp" and period.value == "alltime":
            voci = await leveling_repo.top_xp_alltime(interaction.guild.id, richieste)
        elif metric.value == "xp":
            voci = await leveling_repo.top_xp_period(
                interaction.guild.id, richieste, week_key() if period.value == "week" else None
            )
        elif metric.value == "coins" and period.value == "alltime":
            voci = await leveling_repo.top_coins_alltime(interaction.guild.id, richieste)
        else:
            voci = await leveling_repo.top_coins_period(
                interaction.guild.id, richieste, week_key() if period.value == "week" else None
            )
        if solo_presenti:  # ECO-013
            voci = [v for v in voci if interaction.guild.get_member(v.user_id) is not None][:posizioni]

        if not voci:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_nessun_dato_ancora_disponibile_per"), ephemeral=True
            )
            return

        moneta = await self._moneta(interaction.guild.id)
        config_livelli = await self._config(interaction.guild.id)
        lingua = await lingua_interazione(interaction, pubblica=True)  # la classifica è pubblica
        righe = []
        for posizione, voce in enumerate(voci, start=1):
            prefisso = MEDALS[posizione - 1] if posizione <= len(MEDALS) else f"{posizione}."
            # LIV-013: «XP (livello N)» dal solo XP di quel tipo
            unita = {
                "xp": "XP", "xp_testo": "XP", "xp_vocale": "XP",
                "voce": t("leveling_classifica_unita_minuti", lingua),
                "reazioni": t("leveling_classifica_unita_reazioni", lingua),
                "reazioni_ricevute": t("leveling_classifica_unita_reazioni", lingua),
            }.get(metric.value, moneta)
            livello_tipo = (
                t("leveling_classifica_livello_tipo", lingua, livello=level_for_xp(voce.amount, config_livelli.impostazioni.max_level, config_livelli.impostazioni.formula))
                if metric.value in ("xp_testo", "xp_vocale") else ""
            )
            righe.append(f"{prefisso} <@{voce.user_id}> — **{voce.amount}** {unita}{livello_tipo}")

        solo_sempre = metric.value in ("voce", "reazioni", "reazioni_ricevute", "xp_testo", "xp_vocale")
        titolo = t(
            "leveling_classifica_titolo", lingua,
            metrica=t(f"leveling_metrica_{metric.value}", lingua),
            periodo=t(f"leveling_periodo_{'alltime' if solo_sempre else period.value}", lingua),
        )
        if posizioni > 10:
            await invia_lista(
                interaction, titolo, righe, discord.Color.gold(), per_pagina=10
            )
            return
        embed = discord.Embed(
            title=titolo,
            description="\n".join(righe),
            color=discord.Color.gold(),
        )
        await interaction.response.send_message(embed=embed)

    @comando_di_gruppo(
        "level",
        nome="calcola",
        descrizione="Quanti messaggi o minuti in vocale mancano per arrivare a un livello.",
    )
    @app_commands.describe(
        livello="Il livello che vuoi raggiungere", member="Di chi fare il calcolo (facoltativo)"
    )
    async def calcola(
        self,
        interaction: discord.Interaction,
        livello: app_commands.Range[int, 1, 1000],
        member: discord.Member | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        impostazioni = (await self._config(interaction.guild.id)).impostazioni
        if impostazioni.max_level and livello > impostazioni.max_level:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_il_livello_massimo_di_questo", max_level=impostazioni.max_level), ephemeral=True
            )
            return
        target = member or interaction.user
        totali = await leveling_repo.get_totals(interaction.guild.id, target.id)
        stima = stima_per_livello(
            totali.xp_total, livello, impostazioni.text_xp, impostazioni.text_cooldown_seconds,
            impostazioni.voice_xp_per_minute, impostazioni.formula,
        )
        lingua = await lingua_interazione(interaction)
        if stima.xp_mancanti == 0:
            testo = t("leveling_stima_gia_raggiunto", lingua, mention=target.mention, livello=livello)
        else:
            vocale = (
                t("leveling_stima_minuti_vocale", lingua, minuti=stima.minuti_vocale)
                if stima.minuti_vocale is not None
                else t("leveling_stima_niente_vocale", lingua)
            )
            testo = t(
                "leveling_stima_mancano", lingua, mention=target.mention, livello=livello, xp_mancanti=stima.xp_mancanti,
                messaggi=stima.messaggi, tempo_minimo=_format_seconds(stima.secondi_minimi_testo),
                cooldown=impostazioni.text_cooldown_seconds, vocale=vocale,
            )
        embed = discord.Embed(
            title=await testo_per(interaction, "leveling_verso_il_livello", livello=livello), description=testo, color=discord.Color.blurple()
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # ================================================================
    # Ruoli-premio (SPEC.md §15.13)
    # ================================================================

    @comando_di_gruppo(
        "admin-livelli",
        nome="aggiungi",
        descrizione="Assegna un ruolo a chi raggiunge un livello.",
        sottogruppo=SOTTOGRUPPI["admin-livelli premi"],
    )
    @app_commands.describe(
        level="Livello richiesto",
        role="Ruolo da assegnare al raggiungimento (fino a 3 per livello)",
        avvisa_dm="Manda un messaggio privato a chi riceve il ruolo",
        livello_vocale="Serve anche questo livello vocale (0 = basta il livello)",
    )
    async def level_roles_add(
        self,
        interaction: discord.Interaction,
        level: app_commands.Range[int, 1, 1000],
        role: discord.Role,
        avvisa_dm: bool = False,
        livello_vocale: app_commands.Range[int, 0, 1000] = 0,
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        if not isinstance(interaction.user, discord.Member):
            return

        motivo_rifiuto = check_role_assignable(guild, role, interaction.user, self_service=True, lingua=await lingua_interazione(interaction))
        if motivo_rifiuto is not None:
            await interaction.response.send_message(motivo_rifiuto, ephemeral=True)
            return

        # LIV-042: il primo ruolo di un livello è libero; dal secondo vale il livello di abbonamento.
        gia = [r for r in await level_reward_repo.list_rewards(guild.id) if r.level_threshold == level]
        if gia and role.id not in {r.role_id for r in gia}:
            livello_abb = livelli_funzione.livello_di("livelli_piu_ruoli")
            if not await livelli_funzione.ha_livello(interaction, livello_abb, "livelli_piu_ruoli"):
                await interaction.response.send_message(
                    await testo_per(interaction, "premi_piu_ruoli_livello_abbonamento",
                                    livello=livelli_funzione.etichetta_livello(livello_abb, await lingua_interazione(interaction))),
                    ephemeral=True,
                )
                return
        esito = await level_reward_repo.add_reward(
            guild.id, level_threshold=level, role_id=role.id, avvisa_dm=avvisa_dm, livello_vocale=livello_vocale
        )
        if esito is None:
            await interaction.response.send_message(
                await testo_per(interaction, "premi_livello_pieno", massimo=MAX_RUOLI_PER_LIVELLO), ephemeral=True
            )
            return
        await interaction.response.send_message(
            await testo_per(interaction, "leveling_chi_raggiunge_il_livello_ricevera", level=level, mention=role.mention),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-livelli",
        nome="togli",
        descrizione="Rimuove un ruolo-premio configurato.",
        sottogruppo=SOTTOGRUPPI["admin-livelli premi"],
    )
    @app_commands.describe(reward_id="ID della ricompensa (vedi /admin-livelli premi elenco)")
    async def level_roles_remove(self, interaction: discord.Interaction, reward_id: int) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        rimossa = await level_reward_repo.remove_reward(reward_id, guild.id)
        if rimossa:
            await interaction.response.send_message(await testo_per(interaction, "leveling_ruolo_premio_rimosso"), ephemeral=True)
        else:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_nessun_ruolo_premio_trovato_con"), ephemeral=True
            )

    @comando_di_gruppo(
        "admin-livelli",
        nome="elenco",
        descrizione="Mostra i ruoli-premio configurati su questo server.",
        sottogruppo=SOTTOGRUPPI["admin-livelli premi"],
    )
    async def level_roles_list(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        ricompense = await level_reward_repo.list_rewards(guild.id)
        if not ricompense:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_nessun_ruolo_premio_configurato_su"), ephemeral=True
            )
            return

        lingua = await lingua_interazione(interaction)
        righe = [t("leveling_ruoli_premio_riga", lingua, id=r.id, livello=r.level_threshold, ruolo=f"<@&{r.role_id}>") for r in ricompense]
        await invia_lista(
            interaction, t("leveling_ruoli_premio_titolo", lingua), righe, discord.Color.gold(),
            ephemeral=True, per_pagina=RUOLI_PREMIO_PER_PAGINA,
        )


    # ================================================================
    # Annuncio vincitori mensile (SPEC.md §15.11)
    # ================================================================

    @comando_di_gruppo(
        "admin-economia",
        nome="vincitori-set",
        descrizione="Imposta il canale dove annunciare i vincitori del mese.",
        sottogruppo=SOTTOGRUPPI["admin-economia annunci"],
    )
    @app_commands.describe(
        channel="Canale dell'annuncio",
        settimanale="Sì = annuncia la top 10 di ogni settimana (il lunedì) invece dei vincitori del mese",
        registro="Sì = il canale riceve ogni minuto il riepilogo dei movimenti di monete (ECO-006)",
    )
    async def monthly_winners_set(
        self, interaction: discord.Interaction, channel: discord.TextChannel, settimanale: bool = False,
        registro: bool = False,
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        if registro:  # ECO-006
            permessi = channel.permissions_for(guild.me)
            if not (permessi.view_channel and permessi.send_messages and permessi.embed_links):
                await interaction.response.send_message(
                    await testo_per(interaction, "annuncio_prova_permessi", canale=channel.mention), ephemeral=True
                )
                return
            await economia_registro.imposta(guild.id, channel.id)
            await interaction.response.send_message(
                await testo_per(interaction, "economia_registro_attivo", mention=channel.mention), ephemeral=True
            )
            return

        if settimanale:  # LIV-061
            permessi = channel.permissions_for(guild.me)
            if not (permessi.view_channel and permessi.send_messages and permessi.embed_links):
                await interaction.response.send_message(
                    await testo_per(interaction, "annuncio_prova_permessi", canale=channel.mention), ephemeral=True
                )
                return
            await top_settimanale_repo.imposta(guild.id, channel.id, gia_coperta=settimana_precedente())
            await interaction.response.send_message(
                await testo_per(interaction, "top_settimanale_attiva", mention=channel.mention), ephemeral=True
            )
            return
        await monthly_winners_repo.set_channel(
            guild.id, channel.id, already_covered_period=previous_period_key()
        )
        await interaction.response.send_message(
            await testo_per(interaction, "leveling_vincitori_del_mese_verranno_annunciati", mention=channel.mention),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-economia",
        nome="vincitori-off",
        descrizione="Disattiva l'annuncio dei vincitori del mese.",
        sottogruppo=SOTTOGRUPPI["admin-economia annunci"],
    )
    @app_commands.describe(
        settimanale="Sì = spegne la top 10 della settimana invece dei vincitori del mese",
        registro="Sì = spegne il registro dei movimenti di monete (ECO-006)",
    )
    async def monthly_winners_disable(
        self, interaction: discord.Interaction, settimanale: bool = False, registro: bool = False
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        if registro:  # ECO-006
            chiave = "economia_registro_spento" if await economia_registro.togli(guild.id) else "economia_registro_non_era_attivo"
            await interaction.response.send_message(await testo_per(interaction, chiave), ephemeral=True)
            return

        if settimanale:  # LIV-061
            chiave = "top_settimanale_spenta" if await top_settimanale_repo.togli(guild.id) else "top_settimanale_non_era_attiva"
            await interaction.response.send_message(await testo_per(interaction, chiave), ephemeral=True)
            return
        if await monthly_winners_repo.disable(guild.id):
            await interaction.response.send_message(await testo_per(interaction, "leveling_annuncio_mensile_disattivato"), ephemeral=True)
        else:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_annuncio_mensile_non_era_attivo"), ephemeral=True
            )

    # ================================================================
    # Shop (SPEC.md §15.4)
    # ================================================================

    @comando_di_gruppo(
        "monete",
        nome="list",
        descrizione="Mostra gli oggetti disponibili nello shop.",
        sottogruppo=SOTTOGRUPPI["monete shop"],
    )
    @app_commands.describe(categoria="Mostra solo questa categoria (facoltativo)")
    async def shop_list(
        self,
        interaction: discord.Interaction,
        categoria: app_commands.Range[str, 1, MAX_CATEGORIA] | None = None,
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        oggetti = await shop_repo.list_items(guild.id, categoria=categoria)
        if not oggetti:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_lo_shop_di_questo_server") if categoria is None
                else await testo_per(interaction, "leveling_nessun_oggetto_in_questa_categoria"),
                ephemeral=True,
            )
            return

        moneta = await self._moneta(guild.id)
        in_vetrina = await negozio_repo.in_vetrina(guild.id)  # ECO-075
        offerte = await negozio_repo.offerte_attive(guild.id)  # ECO-076
        oggetti = [o for o in oggetti if in_vetrina is None or not o.a_rotazione or o.id in in_vetrina or o.id in offerte]
        if not oggetti:
            await interaction.response.send_message(await testo_per(interaction, "leveling_lo_shop_di_questo_server"), ephemeral=True)
            return
        lingua = await lingua_interazione(interaction, pubblica=True)  # lo shop si mostra a tutti
        righe = []
        categoria_corrente = object()
        con_categorie = any(o.category for o in oggetti)
        for oggetto in oggetti:
            if con_categorie and oggetto.category != categoria_corrente:
                categoria_corrente = oggetto.category
                righe.append(f"__**{taglia(oggetto.category or t('leveling_shop_senza_categoria', lingua), MAX_CATEGORIA)}**__")
            nome = taglia(oggetto.name, MAX_NOME_OGGETTO)
            offerta = offerte.get(oggetto.id)
            if offerta is not None:
                riga = f"`{oggetto.id}` **{nome}** — ~~{oggetto.price}~~ {prezzo_con_sconto(oggetto.price, offerta.sconto_pct)} {moneta} (-{offerta.sconto_pct}%, <t:{int(offerta.scade_at.timestamp())}:R>)"
            else:
                riga = f"`{oggetto.id}` **{nome}** — {oggetto.price} {moneta}"
            if oggetto.role_id is not None:
                riga += t("leveling_shop_riga_ruolo", lingua, ruolo=f"<@&{oggetto.role_id}>")
            if oggetto.list_item:
                riga += t("leveling_shop_riga_rimasti", lingua, n=oggetto.lines_left) if oggetto.lines_left else t("leveling_shop_riga_esaurito", lingua)
            elif oggetto.stock is not None:
                riga += t("leveling_shop_riga_rimasti", lingua, n=oggetto.stock) if oggetto.stock > 0 else t("leveling_shop_riga_esaurito", lingua)
            if oggetto.role_id is not None and oggetto.role_duration_hours:
                riga += t("leveling_shop_riga_dura", lingua, ore=oggetto.role_duration_hours)
            if oggetto.required_role_id is not None:
                riga += t("leveling_shop_riga_serve", lingua, ruolo=f"<@&{oggetto.required_role_id}>")
            if oggetto.description:
                riga += f"\n> {taglia(oggetto.description, MAX_DESCRIZIONE_OGGETTO)}"
            righe.append(taglia(riga, LIMITE_RIGA_NEGOZIO))

        await invia_lista(interaction, t("leveling_shop_titolo", lingua), righe, discord.Color.green())

    @comando_di_gruppo(
        "monete",
        nome="buy",
        descrizione="Acquista un oggetto dello shop.",
        sottogruppo=SOTTOGRUPPI["monete shop"],
    )
    @app_commands.describe(item_id="ID dell'oggetto (vedi /monete shop list)")
    async def shop_buy(self, interaction: discord.Interaction, item_id: IdOggetto) -> None:
        if await _comando_rifiutato(interaction):
            return
        if interaction.guild is not None and (
            await self._config(interaction.guild.id)
        ).impostazioni.shop_confirm:
            oggetto = await shop_repo.get_item(item_id, interaction.guild.id)
            if oggetto is not None:
                nome = taglia(oggetto.name, MAX_NOME_OGGETTO)
                moneta = await self._moneta(interaction.guild.id)
                prezzo_oggi, _ = await negozio_repo.prezzo_oggi(interaction.guild.id, oggetto)  # ECO-076
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_vuoi_comprare_per", nome=nome, price=prezzo_oggi, moneta=moneta),
                    ephemeral=True,
                    view=ConfermaAcquistoView(self, interaction, item_id, prezzo_oggi, await lingua_interazione(interaction)),
                )
                return
        await self._acquista(interaction, item_id)

    async def _acquista(
        self, interaction: discord.Interaction, item_id: int, prezzo_atteso: int | None = None
    ) -> None:
        """
        L'acquisto vero e proprio; chi lo chiama ha già controllato il modulo.
        `prezzo_atteso` è il prezzo che l'utente ha visto e confermato: se nel
        frattempo è cambiato, non si compra e gli si dice il prezzo nuovo.
        """
        guild = interaction.guild
        if guild is None or not isinstance(interaction.user, discord.Member):
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return

        oggetto = await shop_repo.get_item(item_id, guild.id)
        if oggetto is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_nessun_oggetto_trovato_con_questo"), ephemeral=True
            )
            return

        if oggetto.required_role_id is not None and not any(
            r.id == oggetto.required_role_id for r in interaction.user.roles
        ):
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_per_comprarlo_serve_il_ruolo", required_role_id=oggetto.required_role_id), ephemeral=True
            )
            return

        # SEC-4/SEC-17: il ruolo si ricontrolla PRIMA di far spendere i
        # coin: può essere stato cancellato o aver preso permessi
        # pericolosi dopo che è stato messo nello shop.
        ruolo_shop = None
        if oggetto.role_id is not None:
            ruolo_shop = guild.get_role(oggetto.role_id)
            if ruolo_shop is None:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_questo_oggetto_non_piu_acquistabile"),
                    ephemeral=True,
                )
                return
            motivo_rifiuto = check_role_assignable(guild, ruolo_shop, guild.me, self_service=True, lingua=await lingua_interazione(interaction))
            if motivo_rifiuto is not None:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_questo_oggetto_non_e_piu", motivo_rifiuto=motivo_rifiuto),
                    ephemeral=True,
                )
                return

        moneta = await self._moneta(guild.id)
        # Senza conferma vale il prezzo appena letto: addebito, messaggio e rimborso coincidono.
        if prezzo_atteso is None:
            prezzo_atteso, _ = await negozio_repo.prezzo_oggi(guild.id, oggetto)
        acquisto = await shop_repo.buy_item(guild.id, interaction.user.id, oggetto, prezzo_atteso=prezzo_atteso)
        if acquisto.esito == EsitoAcquisto.NON_IN_VENDITA:
            await interaction.response.send_message(await testo_per(interaction, "neg_non_in_vetrina"), ephemeral=True)
            return
        if acquisto.esito == EsitoAcquisto.PREZZO_CAMBIATO:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_il_prezzo_cambiato_mentre_confermavi", prezzo_atteso=prezzo_atteso, moneta=moneta),
                ephemeral=True,
            )
            return
        if acquisto.esito == EsitoAcquisto.GIA_ACQUISTATO:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_hai_gia_acquistato_questo_oggetto"), ephemeral=True
            )
            return
        if acquisto.esito == EsitoAcquisto.ESAURITO:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_questo_oggetto_esaurito"), ephemeral=True
            )
            return
        if acquisto.esito == EsitoAcquisto.SALDO_INSUFFICIENTE:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_hai_abbastanza_servono", moneta=moneta, price=prezzo_atteso), ephemeral=True
            )
            return

        nome = taglia(oggetto.name, 200)
        riservato = acquisto.riga is not None
        lingua = await lingua_interazione(interaction, pubblica=not riservato)  # senza codice il messaggio è pubblico
        conferma = t("leveling_buy_acquistato", lingua, nome=nome, prezzo=acquisto.prezzo, moneta=moneta)
        if acquisto.ruolo_scade_il is not None:
            conferma += t("leveling_buy_ruolo_dura", lingua, scadenza=int(acquisto.ruolo_scade_il.timestamp()))
        if oggetto.reply_text:
            testo = oggetto.reply_text.replace("{utente}", interaction.user.display_name)
            conferma += "\n" + taglia(testo.replace("{oggetto}", nome), MAX_RISPOSTA)
        # Oggetto a elenco: la riga la vede solo chi ha comprato.
        if riservato:
            conferma += t("leveling_buy_codice", lingua, riga=acquisto.riga)
        if ruolo_shop is None:
            await interaction.response.send_message(conferma, ephemeral=riservato)
            await _codice_in_privato(interaction.user, nome, guild, acquisto.riga)
            return

        # Da qui si parla con Discord: prima il defer, poi il ruolo.
        await interaction.response.defer(ephemeral=riservato)
        try:
            await add_roles_se_libero(interaction.user, 
                ruolo_shop, reason=taglia(await motivo_registro(guild, "reg_leveling_acquisto_shop", name=oggetto.name), LIMITE_MOTIVO)
            )
        except discord.HTTPException:
            # Il ruolo non è arrivato: l'acquisto si annulla e i coin
            # tornano indietro.
            await shop_repo.refund_purchase(
                acquisto.purchase_id, guild.id, interaction.user.id, acquisto.prezzo, acquisto.con_offerta
            )
            logger.warning(
                "Impossibile assegnare il ruolo shop %s a %s: acquisto rimborsato.",
                oggetto.role_id,
                interaction.user.id,
            )
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_sono_riuscito_darti_il", price=acquisto.prezzo, moneta=moneta),
                ephemeral=True,
            )
            return

        await interaction.followup.send(conferma, ephemeral=riservato)
        await _codice_in_privato(interaction.user, nome, guild, acquisto.riga)

    @comando_di_gruppo(
        "admin-economia",
        nome="shop-add",
        descrizione="Aggiunge un oggetto allo shop.",
    )
    @app_commands.describe(
        name="Nome dell'oggetto",
        price="Prezzo in coin",
        role="Ruolo da assegnare all'acquisto (facoltativo)",
        description="Descrizione (facoltativa)",
        scorte="Quanti pezzi in vendita (vuoto = illimitati)",
        ruolo_richiesto="Chi non ha questo ruolo non può comprare (facoltativo)",
        posizione="Ordine nella lista: i numeri bassi vengono prima (facoltativo)",
        categoria="Categoria dell'oggetto (facoltativa)",
        risposta="Testo detto a chi compra; {utente} e {oggetto} si sostituiscono (facoltativo)",
        durata_ruolo_ore="Il ruolo comprato si toglie dopo queste ore (facoltativo)",
        righe="File .txt con una riga per acquisto, per codici o chiavi (facoltativo)",
    )
    async def shop_add_item(
        self,
        interaction: discord.Interaction,
        name: app_commands.Range[str, 1, MAX_NOME_OGGETTO],
        price: app_commands.Range[int, 1, 1000000],
        role: discord.Role | None = None,
        description: app_commands.Range[str, 1, MAX_DESCRIZIONE_OGGETTO] | None = None,
        scorte: app_commands.Range[int, 1, 1_000_000] | None = None,
        ruolo_richiesto: discord.Role | None = None,
        posizione: app_commands.Range[int, 0, MAX_POSIZIONE] | None = None,
        categoria: app_commands.Range[str, 1, MAX_CATEGORIA] | None = None,
        risposta: app_commands.Range[str, 1, MAX_RISPOSTA] | None = None,
        durata_ruolo_ore: app_commands.Range[int, 1, MAX_ORE_RUOLO] | None = None,
        righe: discord.Attachment | None = None,
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return
        name = name.strip()
        if not name:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_il_nome_dell_oggetto_non"), ephemeral=True
            )
            return

        if role is not None and isinstance(interaction.user, discord.Member):
            motivo_rifiuto = check_role_assignable(guild, role, interaction.user, self_service=True, lingua=await lingua_interazione(interaction))
            if motivo_rifiuto is not None:
                await interaction.response.send_message(motivo_rifiuto, ephemeral=True)
                return

        if durata_ruolo_ore is not None and role is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_la_durata_serve_solo_se"), ephemeral=True
            )
            return
        righe_file = None
        if righe is not None:
            await interaction.response.defer(ephemeral=True)
            righe_file, errore = await _leggi_righe_shop(righe)
            if errore:
                await interaction.followup.send(await testo_per(interaction, errore), ephemeral=True)
                return
        try:
            if righe_file is not None:
                righe_file = righe_valide(righe_file)
            item_id = await shop_repo.add_item(
                guild.id, name=name, price=price,
                role_id=role.id if role else None, description=description,
                stock=scorte, required_role_id=ruolo_richiesto.id if ruolo_richiesto else None,
                sort_order=posizione or 0, category=categoria, reply_text=risposta,
                role_duration_hours=durata_ruolo_ore,
            )
            aggiunte = await shop_repo.add_lines(item_id, guild.id, righe_file) if righe_file else None
        except ValueError as errore:
            await _rispondi_shop(interaction, testo_errore(errore, await lingua_interazione(interaction)), righe is not None)
            return
        testo = await testo_per(interaction, "leveling_shop_aggiunto", nome=name, id=item_id)
        if aggiunte:
            testo += await testo_per(interaction, "leveling_shop_righe_da_consegnare", n=aggiunte)
        await _rispondi_shop(interaction, testo, righe is not None)

    @comando_di_gruppo(
        "admin-economia",
        nome="shop-edit",
        descrizione="Cambia un oggetto dello shop (prezzo, scorte, ruolo richiesto...).",
    )
    @app_commands.describe(
        item_id="ID dell'oggetto (vedi /monete shop list)",
        name="Nuovo nome",
        price="Nuovo prezzo",
        scorte="Nuove scorte (0 = esaurito)",
        scorte_illimitate="Togli il limite alle scorte",
        description="Nuova descrizione",
        ruolo_richiesto="Nuovo ruolo richiesto",
        senza_ruolo_richiesto="Togli il ruolo richiesto",
        posizione="Nuova posizione nella lista",
        categoria="Nuova categoria",
        senza_categoria="Togli la categoria",
        risposta="Nuovo testo detto a chi compra",
        senza_risposta="Togli il testo di risposta",
        durata_ruolo_ore="Il ruolo comprato dura queste ore",
        senza_scadenza="Il ruolo comprato non scade più",
        righe="File .txt con altre righe da consegnare (oggetto a elenco)",
    )
    async def shop_edit_item(
        self,
        interaction: discord.Interaction,
        item_id: IdOggetto,
        name: app_commands.Range[str, 1, MAX_NOME_OGGETTO] | None = None,
        price: app_commands.Range[int, 1, 1000000] | None = None,
        scorte: app_commands.Range[int, 0, 1_000_000] | None = None,
        scorte_illimitate: bool | None = None,
        description: app_commands.Range[str, 1, MAX_DESCRIZIONE_OGGETTO] | None = None,
        ruolo_richiesto: discord.Role | None = None,
        senza_ruolo_richiesto: bool | None = None,
        posizione: app_commands.Range[int, 0, MAX_POSIZIONE] | None = None,
        categoria: app_commands.Range[str, 1, MAX_CATEGORIA] | None = None,
        senza_categoria: bool | None = None,
        risposta: app_commands.Range[str, 1, MAX_RISPOSTA] | None = None,
        senza_risposta: bool | None = None,
        durata_ruolo_ore: app_commands.Range[int, 1, MAX_ORE_RUOLO] | None = None,
        senza_scadenza: bool | None = None,
        righe: discord.Attachment | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        campi = {}
        if name is not None:
            if not name.strip():
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_il_nome_dell_oggetto_non"), ephemeral=True
                )
                return
            campi["name"] = name.strip()
        if price is not None:
            campi["price"] = price
        if scorte_illimitate:
            campi["stock"] = None
        elif scorte is not None:
            campi["stock"] = scorte
        if description is not None:
            campi["description"] = description
        if senza_ruolo_richiesto:
            campi["required_role_id"] = None
        elif ruolo_richiesto is not None:
            campi["required_role_id"] = ruolo_richiesto.id
        if posizione is not None:
            campi["sort_order"] = posizione
        if senza_categoria:
            campi["category"] = None
        elif categoria is not None:
            campi["category"] = categoria
        if senza_risposta:
            campi["reply_text"] = None
        elif risposta is not None:
            campi["reply_text"] = risposta
        if senza_scadenza:
            campi["role_duration_hours"] = None
        elif durata_ruolo_ore is not None:
            campi["role_duration_hours"] = durata_ruolo_ore
        if not campi and righe is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_scegli_almeno_un_valore_da"), ephemeral=True
            )
            return
        righe_file = None
        if righe is not None:
            await interaction.response.defer(ephemeral=True)
            righe_file, errore = await _leggi_righe_shop(righe)
            if errore:
                await interaction.followup.send(await testo_per(interaction, errore), ephemeral=True)
                return
        guild_id = interaction.guild.id
        try:
            if righe_file is not None:
                righe_file = righe_valide(righe_file)
            if durata_ruolo_ore is not None:
                attuale = await shop_repo.get_item(item_id, guild_id)
                if attuale is not None and attuale.role_id is None:
                    await _rispondi_shop(
                        interaction, await testo_per(interaction, "leveling_la_durata_serve_solo_se"), righe is not None
                    )
                    return
            oggetto = (
                await shop_repo.update_item(item_id, guild_id, **campi)
                if campi else await shop_repo.get_item(item_id, guild_id)
            )
            aggiunte = None
            if oggetto is not None and righe_file:
                aggiunte = await shop_repo.add_lines(item_id, guild_id, righe_file)
        except ValueError as errore:
            await _rispondi_shop(interaction, testo_errore(errore, await lingua_interazione(interaction)), righe is not None)
            return
        if oggetto is None:
            await _rispondi_shop(interaction, await testo_per(interaction, "leveling_shop_oggetto_non_trovato"), righe is not None)
            return
        testo = await testo_per(interaction, "leveling_shop_aggiornato", nome=taglia(oggetto.name, MAX_NOME_OGGETTO))
        if aggiunte:
            testo += await testo_per(interaction, "leveling_shop_righe_aggiunte", n=aggiunte)
        await _rispondi_shop(interaction, testo, righe is not None)

    @comando_di_gruppo(
        "admin-economia",
        nome="shop-remove",
        descrizione="Rimuove un oggetto dallo shop.",
    )
    @app_commands.describe(item_id="ID dell'oggetto (vedi /monete shop list)")
    async def shop_remove_item(self, interaction: discord.Interaction, item_id: IdOggetto) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        if await shop_repo.remove_item(item_id, guild.id):
            await interaction.response.send_message(await testo_per(interaction, "leveling_oggetto_rimosso_dallo_shop"), ephemeral=True)
        else:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_nessun_oggetto_trovato_con_questo_2"), ephemeral=True
            )

    # ================================================================
    # Cassa di server (SPEC.md §15.15) — alimentata dal decadimento
    # settimanale sui coin personali e da quello mensile della
    # tesoreria di clan, usabile per premi evento e per lo sblocco
    # del bot premium (doppio cancello: tempo dal join del bot +
    # costo in coin, variabile per fascia membri).
    # ================================================================


    @comando_di_gruppo(
        "monete",
        nome="cassa",
        descrizione="Mostra il saldo della cassa del server.",
    )
    async def chest_saldo(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        saldo = await guild_chest_repo.get_balance(guild.id)
        movimenti = await guild_chest_repo.list_ledger(guild.id, limit=5)

        embed = discord.Embed(
            title=await testo_per(interaction, "leveling_cassa_del_server", pubblica=True),
            description=await testo_per(interaction, "leveling_saldo_attuale", pubblica=True, saldo=saldo, v2=await self._moneta(guild.id)),
            color=discord.Color.gold(),
        )
        file = await self._con_moneta(embed, guild.id)
        if movimenti:
            righe = []
            for m in movimenti:
                segno = "+" if m.amount > 0 else ""
                righe.append(f"`{m.created_at:%Y-%m-%d}` {segno}{m.amount} — {m.reason}")
            embed.add_field(name=await testo_per(interaction, "leveling_ultimi_movimenti", pubblica=True), value="\n".join(righe), inline=False)
        await interaction.response.send_message(embed=embed, file=file)

    @comando_di_gruppo(
        "admin-economia",
        nome="cassa-premium",
        descrizione="Sblocca un mese di bot premium spendendo dalla cassa.",
    )
    @app_commands.describe(
        tier="Quale mese sbloccare: 1° (dopo 6 mesi), 2° (dopo 1 anno) o 3° (dopo 2 anni)"
    )
    async def chest_sblocca_premium(
        self, interaction: discord.Interaction, tier: app_commands.Range[int, 1, 3]
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        risultato = await purchase_premium_tier(
            guild.id, tier=tier, member_count=guild.member_count or 0
        )

        if risultato.outcome == PurchaseOutcome.GUILD_NOT_CONFIGURED:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_configurazione_del_server_non_trovata"), ephemeral=True
            )
        elif risultato.outcome == PurchaseOutcome.ALREADY_PURCHASED:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_il_mese_di_premium_gia", tier=tier),
                ephemeral=True,
            )
        elif risultato.outcome == PurchaseOutcome.TIME_NOT_UNLOCKED:
            mesi_richiesti = TIER_MONTHS_REQUIRED[tier]
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_il_mese_di_premium_si", tier=tier, mesi_richiesti=mesi_richiesti),
                ephemeral=True,
            )
        elif risultato.outcome == PurchaseOutcome.INSUFFICIENT_FUNDS:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_la_cassa_non_basta_servono", cost=risultato.cost, tier=tier),
                ephemeral=True,
            )
        else:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_mese_di_premium_sbloccato_per", pubblica=True, tier=tier, cost=risultato.cost, new_premium_until=risultato.new_premium_until)
            )

    @comando_di_gruppo(
        "admin-economia",
        nome="assegna-lobby",
        descrizione="Premio partecipazione: assegna coin a chi è in vocale ORA, dalla cassa del server.",
    )
    @app_commands.describe(importo="Quante coin assegnare a CIASCUNO dei presenti in vocale")
    async def assegna_lobby(
        self, interaction: discord.Interaction, importo: app_commands.Range[int, 1, 1_000_000]
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        # LIM-25: con molte persone il lavoro supera i 3 secondi.
        await interaction.response.defer()

        # I presenti si leggono una volta sola, tutti insieme. SEC-21:
        # chi è in blacklist non riceve il premio e non viene contato
        # nel costo per la cassa.
        in_vocale = {
            membro.id
            for canale in guild.voice_channels
            for membro in canale.members
            if not membro.bot
        }
        presenti = [
            membro_id
            for membro_id in sorted(in_vocale)
            if not await blacklist_repo.is_user_blacklisted(membro_id)
        ]
        if not presenti:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_nessuno_in_vocale_in_questo"), ephemeral=True
            )
            return

        # LC-1: addebito e accrediti in una sola transazione.
        costo_totale = importo * len(presenti)
        riuscito = await guild_chest_repo.pay_members(
            guild.id, presenti, importo, reason=REASON_EVENT_LOBBY_PRIZE
        )
        if not riuscito:
            saldo = await guild_chest_repo.get_balance(guild.id)
            await interaction.followup.send(
                await testo_per(interaction, "leveling_la_cassa_non_basta_servono_2", costo_totale=costo_totale, v2=len(presenti), saldo=saldo),
                ephemeral=True,
            )
            return

        await interaction.followup.send(
            await testo_per(interaction, "leveling_assegnate_coin_persone_in_vocale", pubblica=True, importo=importo, v2=len(presenti), costo_totale=costo_totale)
        )

    @comando_di_gruppo(
        "admin-economia",
        nome="assegna-winner",
        descrizione="Premio vincitore: assegna coin a un membro, dalla cassa del server.",
    )
    @app_commands.describe(membro="Il membro da premiare", importo="Quante coin assegnare")
    async def assegna_winner(
        self,
        interaction: discord.Interaction,
        membro: discord.Member,
        importo: app_commands.Range[int, 1, 1_000_000],
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        # SEC-21: nessun premio a chi è in blacklist.
        if await blacklist_repo.is_user_blacklisted(membro.id):
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_questo_utente_non_puo_ricevere"), ephemeral=True
            )
            return

        # Addebito e accredito nella stessa transazione, come /admin-economia assegna-lobby.
        riuscito = await guild_chest_repo.pay_members(
            guild.id, [membro.id], importo, reason=REASON_EVENT_WINNER_PRIZE
        )
        if not riuscito:
            saldo = await guild_chest_repo.get_balance(guild.id)
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_la_cassa_non_basta_servono_3", importo=importo, saldo=saldo),
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            await testo_per(interaction, "leveling_ha_vinto_coin_dalla_cassa", pubblica=True, mention=membro.mention, importo=importo)
        )

    @comando_di_gruppo(
        "admin-livelli",
        nome="membro",
        descrizione="Modifica XP e livello di un membro.",
    )
    @app_commands.describe(
        azione="Cosa fare",
        membro="Il membro",
        valore="XP o livello (non serve per azzerare)",
    )
    @app_commands.choices(azione=_SCELTE_AZIONE_XP)
    async def gestione_xp(
        self,
        interaction: discord.Interaction,
        azione: app_commands.Choice[str],
        membro: discord.Member,
        valore: app_commands.Range[int, 0, 10_000_000] = 0,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        # LIV-071: con il blocco acceso gli XP a mano li cambia solo il proprietario del server.
        blocchi = (await leveling_settings_repo.get_config(interaction.guild.id, fresco=True)).impostazioni
        if rifiutato_dal_blocco(blocchi.blocca_xp, interaction.user.id, interaction.guild.owner_id):
            await interaction.response.send_message(
                await testo_per(interaction, "azz_solo_proprietario"), ephemeral=True
            )
            return
        if membro.bot:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_bot_non_hanno_xp"), ephemeral=True
            )
            return
        if azione.value != "azzera" and valore == 0 and azione.value in ("aggiungi", "togli"):
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_indica_quanti_xp_almeno"), ephemeral=True
            )
            return
        if azione.value == "livello" and valore > LIVELLO_MASSIMO:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_il_livello_massimo_impostabile", v1=LIVELLO_MASSIMO), ephemeral=True
            )
            return
        # Dopo la scrittura si toccano i ruoli su Discord: si risponde con defer.
        await interaction.response.defer(ephemeral=True)
        guild = interaction.guild
        config = await self._config(guild.id)
        tetto = config.impostazioni.max_level
        esito = await leveling_repo.modifica_xp(
            guild.id, membro.id, azione.value, valore, tetto
        )
        ruoli_a_posto = await self._grant_level_rewards(
            membro, guild, esito.livello_dopo, config.impostazioni.reward_mode,
            togli_superiori=True, esecutore=interaction.user,
        )
        logger.info(
            "XP modificati dallo staff: server %s, staff %s, membro %s, %s %s (%s -> %s).",
            guild.id, interaction.user.id, membro.id, azione.value, valore,
            esito.xp_prima, esito.xp_dopo,
        )
        await interaction.followup.send(
            await testo_per(interaction, "leveling_livello_xp", mention=membro.mention, livello_prima=esito.livello_prima, livello_dopo=esito.livello_dopo, xp_prima=esito.xp_prima, xp_dopo=esito.xp_dopo,
                avviso_ruoli="" if ruoli_a_posto is not False else await testo_per(interaction, "leveling_livello_xp_ruoli")),
            ephemeral=True,
            allowed_mentions=discord.AllowedMentions.none(),
        )

    @comando_di_gruppo(
        "admin-economia",
        nome="monete",
        descrizione="Modifica il saldo di un membro.",
    )
    @app_commands.describe(
        azione="Cosa fare", membro="Il membro", importo="Quante coin (non serve per azzerare)"
    )
    @app_commands.choices(azione=_SCELTE_AZIONE_MONETE)
    async def gestione_monete(
        self,
        interaction: discord.Interaction,
        azione: app_commands.Choice[str],
        membro: discord.Member,
        importo: app_commands.Range[int, 0, 1_000_000_000] | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        if membro.bot:
            await interaction.response.send_message(await testo_per(interaction, "leveling_bot_non_hanno_coin"), ephemeral=True)
            return
        if azione.value != "azzera" and not importo and not (azione.value == "imposta" and importo == 0):
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_indica_importo"), ephemeral=True
            )
            return
        guild = interaction.guild
        esito = await leveling_repo.modifica_monete(
            guild.id, membro.id, azione.value, importo or 0
        )
        logger.info(
            "Coin modificate dallo staff: server %s, staff %s, membro %s, %s %s (%s -> %s).",
            guild.id, interaction.user.id, membro.id, azione.value, importo,
            esito.prima, esito.dopo,
        )
        await interaction.response.send_message(
            await testo_per(interaction, "leveling_saldo", mention=membro.mention, prima=esito.prima, dopo=esito.dopo, v4=await self._moneta(guild.id)),
            ephemeral=True,
            allowed_mentions=discord.AllowedMentions.none(),
        )

    # ================================================================
    # Sistema Gilde/Clan (SPEC.md §15.14) — primo pezzo di comandi:
    # crea, info, membri, classifica, tesoreria/dona, sciogli. Il
    # motore economico (tick vocale, decadimento, XP) è già completo
    # a livello di repository/worker da prima — qui arrivano i primi
    # comandi Discord per usarlo davvero. Inviti/espulsioni/
    # promozioni, acquisto canali e boost restano il pezzo successivo.
    # ================================================================


    @comando_di_gruppo(
        "monete-clan",
        nome="crea",
        descrizione="Crea una nuova gilda/clan.",
    )
    @app_commands.describe(
        tag=f"Tag della gilda (1-5 caratteri, niente emoji né spazi)",
        name="Nome completo della gilda",
    )
    async def clan_crea(
        self,
        interaction: discord.Interaction,
        tag: app_commands.Range[str, TAG_MIN_LENGTH, TAG_MAX_LENGTH],
        name: app_commands.Range[str, 1, MAX_NOME_CLAN],
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return
        if guild is None or not isinstance(interaction.user, discord.Member):
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return

        # LIM-25: più chiamate a Discord, quindi defer() per primo.
        await interaction.response.defer()

        valido, motivo = validate_guild_tag(tag)
        if not valido:
            await interaction.followup.send(motivo, ephemeral=True)
            return

        if await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id):
            await interaction.followup.send(
                await testo_per(interaction, "leveling_fai_gia_parte_di_una_2"),
                ephemeral=True,
            )
            return

        # SC5-4: il nome entra nel nome della categoria e nei messaggi pubblici.
        name, errore_nome = valida_gilda(tag, name, MAX_NOME_CLAN)
        if errore_nome is not None:
            await interaction.followup.send(await testo_per(interaction, errore_nome), ephemeral=True)
            return

        if await guild_clan_repo.is_tag_taken(guild.id, tag):
            await interaction.followup.send(
                await testo_per(interaction, "leveling_il_tag_gia_usato_da", tag=tag),
                ephemeral=True,
            )
            return

        # SC5-2: tetto di gilde per server e una creazione per persona ogni 24 ore.
        if await guild_clan_repo.conta_gilde(guild.id) >= MAX_GILDE_PER_SERVER:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_gilda_troppe", v1=MAX_GILDE_PER_SERVER), ephemeral=True
            )
            return
        if not await guild_clan_repo.prenota_creazione(guild.id, interaction.user.id, PAUSA_CREAZIONE_ORE):
            await interaction.followup.send(
                await testo_per(interaction, "leveling_gilda_pausa", v1=PAUSA_CREAZIONE_ORE), ephemeral=True
            )
            return

        try:
            categoria = await guild.create_category(
                name=nome_categoria(tag, name),
                overwrites={
                    guild.default_role: discord.PermissionOverwrite(view_channel=False),
                    # SC5-3: il capo non gestisce i canali della categoria; solo quelli comprati (compra-canale).
                    interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True),
                    guild.me: discord.PermissionOverwrite(
                        view_channel=True, send_messages=True, manage_channels=True
                    ),
                },
                reason=taglia(await motivo_registro(guild, "reg_leveling_creazione_gilda_da", tag=tag, user=interaction.user), LIMITE_MOTIVO),
            )
        except discord.Forbidden:
            await guild_clan_repo.rilascia_creazione(guild.id, interaction.user.id)
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_ho_permessi_per_creare"), ephemeral=True
            )
            return
        except discord.HTTPException:
            await guild_clan_repo.rilascia_creazione(guild.id, interaction.user.id)
            await interaction.followup.send(
                await testo_per(interaction, "leveling_creazione_della_categoria_fallita_riprov"), ephemeral=True
            )
            return

        scadenza = datetime.now(timezone.utc) + timedelta(hours=CREATION_GRACE_HOURS)
        clan_id = await guild_clan_repo.create_clan(
            guild.id, tag=tag, name=name, owner_id=interaction.user.id,
            officialize_deadline=scadenza,
        )
        if clan_id is None:
            # Un'altra richiesta è arrivata un attimo prima (stesso tag,
            # oppure il fondatore è appena entrato in un'altra gilda):
            # la categoria appena creata non serve più.
            try:
                await categoria.delete(reason=await motivo_registro(guild, "reg_leveling_gilda_non_creata", tag=tag))
            except discord.HTTPException:
                logger.warning("Impossibile eliminare la categoria %s rimasta senza gilda.", categoria.id)
            await guild_clan_repo.rilascia_creazione(guild.id, interaction.user.id)
            if await guild_clan_repo.is_tag_taken(guild.id, tag):
                motivo = await testo_per(interaction, "leveling_clan_tag_gia_usato", tag=tag)
            else:
                motivo = await testo_per(interaction, "leveling_clan_gia_in_gilda")
            await interaction.followup.send(motivo, ephemeral=True)
            return
        await guild_clan_repo.set_category_id(clan_id, categoria.id)
        await sync_member_clan_role(guild, categoria, interaction.user, ROLE_OWNER)

        await interaction.followup.send(
            await testo_per(interaction, "leveling_gilda_creata_per_ufficializzarla_servono", pubblica=True, name=name, tag=tag, v3=CREATION_DEFICIT, v4=CREATION_GRACE_HOURS),
            allowed_mentions=discord.AllowedMentions.none(),
        )

    @comando_di_gruppo(
        "monete-clan",
        nome="info",
        descrizione="Mostra le informazioni di una gilda.",
    )
    @app_commands.describe(tag="Tag della gilda (facoltativo: la tua, se non specificato)")
    async def clan_info(
        self,
        interaction: discord.Interaction,
        tag: app_commands.Range[str, TAG_MIN_LENGTH, TAG_MAX_LENGTH] | None = None,
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        if tag is not None:
            clan = await guild_clan_repo.get_clan_by_tag(guild.id, tag)
        else:
            clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)

        if clan is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_nessuna_gilda_trovata") if tag else await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"),
                ephemeral=True,
            )
            return

        n_membri = await guild_clan_repo.count_members(clan.id)
        lingua = await lingua_interazione(interaction, pubblica=True)
        stato = t("leveling_clan_stato_ufficializzata", lingua) if clan.officialized else t(
            "leveling_clan_stato_attesa", lingua, scadenza=int(clan.officialize_deadline.timestamp())
        )

        embed = discord.Embed(
            title=taglia(f"🛡️ [{clan.tag}] {clan.name}", LIMITE_TITOLO_EMBED),
            color=discord.Color.blurple(),
        )
        embed.add_field(name=await testo_per(interaction, "ricerca_stato", pubblica=True), value=stato, inline=False)
        embed.add_field(name=await testo_per(interaction, "leveling_capo_clan", pubblica=True), value=f"<@{clan.owner_id}>", inline=True)
        if clan.co_owner_id is not None:
            embed.add_field(name=await testo_per(interaction, "leveling_co_owner", pubblica=True), value=f"<@{clan.co_owner_id}>", inline=True)
        embed.add_field(name=await testo_per(interaction, "leveling_membri", pubblica=True), value=f"{n_membri}/{clan.max_members}", inline=True)
        embed.add_field(name=await testo_per(interaction, "leveling_tesoreria", pubblica=True), value=await testo_per(interaction, "leveling_coin_2", treasury_balance=clan.treasury_balance, pubblica=True), inline=True)
        embed.add_field(name=await testo_per(interaction, "leveling_xp_totale", pubblica=True), value=str(clan.total_xp), inline=True)
        ore_accumulate = voice_ticks_to_hours(clan.total_voice_ticks)
        ore_richieste = next_channel_voice_hours_requirement(clan.channels_unlocked)
        prossimo_costo = next_channel_unlock_cost(clan.channels_unlocked)
        if prossimo_costo is None:
            valore_canali = t("leveling_clan_canali_massimo", lingua, n=clan.channels_unlocked)
        else:
            valore_canali = t(
                "leveling_clan_canali_prossimo", lingua, n=clan.channels_unlocked,
                costo=prossimo_costo, ore=ore_richieste, accumulate=ore_accumulate,
            )
        embed.add_field(name=await testo_per(interaction, "leveling_canali_sbloccati", pubblica=True), value=valore_canali, inline=False)

        righe_boost = _righe_boost_attivi(
            benefici_attivi(
                clan.guild_boost_exp_expires_at,
                clan.guild_boost_coin_expires_at,
                datetime.now(timezone.utc),
            ),
            lingua,
        )
        if righe_boost:
            embed.add_field(name=await testo_per(interaction, "leveling_boost_di_gilda", pubblica=True), value="\n".join(righe_boost), inline=False)

        movimenti = await guild_clan_repo.list_ledger(clan.id, limit=MOVIMENTI_IN_CLAN_INFO)
        if movimenti:
            embed.add_field(
                name=await testo_per(interaction, "leveling_ultimi_movimenti", pubblica=True),
                value="\n".join(_riga_movimento(m, lingua) for m in movimenti),
                inline=False,
            )

        file = await self._con_moneta(embed, interaction.guild.id)
        await interaction.response.send_message(embed=embed, file=file)

    @comando_di_gruppo(
        "monete-clan",
        nome="membri",
        descrizione="Mostra i membri di una gilda.",
    )
    @app_commands.describe(tag="Tag della gilda (facoltativo: la tua, se non specificato)")
    async def clan_membri(
        self,
        interaction: discord.Interaction,
        tag: app_commands.Range[str, TAG_MIN_LENGTH, TAG_MAX_LENGTH] | None = None,
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        if tag is not None:
            clan = await guild_clan_repo.get_clan_by_tag(guild.id, tag)
        else:
            clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)

        if clan is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_nessuna_gilda_trovata") if tag else await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"),
                ephemeral=True,
            )
            return

        membri = await guild_clan_repo.list_members(clan.id)
        lingua = await lingua_interazione(interaction)
        righe = [f"<@{m.user_id}> — {_nome_ruolo_gilda(m.role, lingua)}" for m in membri] or [t("leveling_clan_nessun_membro", lingua)]
        await invia_lista(
            interaction, t("leveling_clan_membri_titolo", lingua, tag=clan.tag, nome=clan.name), righe,
            discord.Color.blurple(), per_pagina=MEMBRI_PER_PAGINA,
        )

    @comando_di_gruppo(
        "monete-clan",
        nome="classifica",
        descrizione="Classifica delle gilde per XP (mensile o totale).",
    )
    @app_commands.describe(period="Questo mese o di sempre")
    @app_commands.choices(
        period=[
            app_commands.Choice(name="Questo mese", value="month"),
            app_commands.Choice(name="Di sempre", value="alltime"),
        ]
    )
    async def clan_classifica(
        self,
        interaction: discord.Interaction,
        period: app_commands.Choice[str] | None = None,
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        # Default: totale all-time (comportamento storico del
        # comando, invariato per chi lo usa senza specificare nulla).
        mensile = period is not None and period.value == "month"
        lingua = await lingua_interazione(interaction, pubblica=True)  # la classifica è pubblica

        if mensile:
            voci = await guild_clan_repo.get_monthly_clan_leaderboard(guild.id)
            if not voci:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_nessuna_gilda_ha_guadagnato_xp"),
                    ephemeral=True,
                )
                return
            righe = [
                f"**{i+1}.** [{c.tag}] {taglia(c.name, MAX_NOME_CLAN)} — {xp} XP"
                for i, (c, xp) in enumerate(voci)
            ]
            titolo = t("leveling_clan_classifica_mese", lingua)
        else:
            classifica = await guild_clan_repo.get_clan_leaderboard(guild.id)
            if not classifica:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_nessuna_gilda_in_questo_server"), ephemeral=True
                )
                return
            righe = [
                f"**{i+1}.** [{c.tag}] {taglia(c.name, MAX_NOME_CLAN)} — {c.total_xp} XP"
                for i, c in enumerate(classifica)
            ]
            titolo = t("leveling_clan_classifica_sempre", lingua)

        embed = discord.Embed(
            title=titolo, description="\n".join(righe), color=discord.Color.gold()
        )
        await interaction.response.send_message(embed=embed)


    @comando_di_gruppo(
        "admin-economia",
        nome="clan-set",
        descrizione="Imposta il canale dove annunciare la top 3 gilde del mese.",
        sottogruppo=SOTTOGRUPPI["admin-economia annunci"],
    )
    @app_commands.describe(channel="Canale dell'annuncio (la 'bacheca clan')")
    async def clan_bacheca_set(
        self, interaction: discord.Interaction, channel: discord.TextChannel
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        await clan_leaderboard_config_repo.set_channel(
            guild.id, channel.id, already_covered_period=clan_previous_period_key()
        )
        await interaction.response.send_message(
            await testo_per(interaction, "leveling_la_top_gilde_del_mese", mention=channel.mention),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-economia",
        nome="clan-off",
        descrizione="Disattiva l'annuncio automatico della top 3 gilde.",
        sottogruppo=SOTTOGRUPPI["admin-economia annunci"],
    )
    async def clan_bacheca_disable(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        if await clan_leaderboard_config_repo.disable(guild.id):
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_annuncio_della_top_gilde_disattivato"), ephemeral=True
            )
        else:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_annuncio_della_top_gilde_non"), ephemeral=True
            )

    @comando_di_gruppo(
        "monete-clan",
        nome="sciogli",
        descrizione="Sciogli la tua gilda.",
    )
    async def clan_sciogli(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        # LIM-25: più chiamate a Discord, quindi defer() per primo.
        await interaction.response.defer()

        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        if clan is None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"), ephemeral=True
            )
            return
        if clan.owner_id != interaction.user.id:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_solo_il_capo_clan_puo"), ephemeral=True
            )
            return

        categoria = None
        if clan.category_id is not None:
            categoria = guild.get_channel(clan.category_id)

        # Il Capo Clan è chi chiama il comando: si pulisce con l'oggetto
        # Member già in mano. Gli altri ufficiali (co-owner, Admin Clan)
        # perdono anche loro il ruolo condiviso; gli overwrite spariscono
        # con la categoria.
        await clear_member_clan_presence(guild, None, interaction.user)  # gli overwrite spariscono con la categoria
        altri = [
            socio for socio in await guild_clan_repo.list_members(clan.id)
            if socio.user_id != interaction.user.id
        ]
        await clear_clan_officers_presence(guild, None, altri)

        if categoria is not None:
            for canale in list(categoria.channels):
                try:
                    await canale.delete(reason=await motivo_registro(guild, "reg_leveling_gilda_sciolta", tag=clan.tag))
                except discord.HTTPException:
                    logger.warning("Impossibile eliminare il canale %s della gilda %s.", canale.id, clan.id)
            try:
                await categoria.delete(reason=await motivo_registro(guild, "reg_leveling_gilda_sciolta", tag=clan.tag))
            except discord.HTTPException:
                logger.warning("Impossibile eliminare la categoria della gilda %s.", clan.id)

        await guild_clan_repo.delete_clan(clan.id)
        await interaction.followup.send(
            await testo_per(interaction, "leveling_la_gilda_stata_sciolta", pubblica=True, name=clan.name),
            allowed_mentions=discord.AllowedMentions.none(),
        )

    @comando_di_gruppo(
        "monete-clan",
        nome="invita",
        descrizione="Invita un membro nella tua gilda.",
    )
    @app_commands.describe(membro="Il membro da invitare nella tua gilda")
    async def clan_invita(self, interaction: discord.Interaction, membro: discord.Member) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        # LIM-25: più chiamate a Discord, quindi defer() per primo.
        await interaction.response.defer()

        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        if clan is None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"), ephemeral=True
            )
            return

        chi_invita = await guild_clan_repo.get_member(clan.id, interaction.user.id)
        if chi_invita is None or chi_invita.role not in RUOLI_UFFICIALI:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_solo_il_capo_clan_il"), ephemeral=True
            )
            return

        if membro.bot:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_puoi_invitare_un_bot"), ephemeral=True
            )
            return

        if await guild_clan_repo.get_member_clan_in_guild(guild.id, membro.id) is not None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_fa_gia_parte_di_una", mention=membro.mention), ephemeral=True
            )
            return

        if await guild_clan_repo.count_members(clan.id) >= clan.max_members:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_la_gilda_ha_gia_raggiunto", max_members=clan.max_members), ephemeral=True
            )
            return

        # M 9.8: l'invitato entra solo se accetta. I controlli qui sopra
        # servono a dare subito un messaggio chiaro; quelli che contano
        # si rifanno dentro la scrittura quando preme "Accetta".
        scadenza = int(
            (datetime.now(timezone.utc) + timedelta(hours=VALIDITA_INVITO_ORE)).timestamp()
        )
        lingua = await lingua_interazione(interaction, pubblica=True)
        view = BaseView(timeout=None)
        view.add_item(BottoneInvitoClan("accetta", clan.id, membro.id, scadenza, lingua))
        view.add_item(BottoneInvitoClan("rifiuta", clan.id, membro.id, scadenza, lingua))
        await interaction.followup.send(
            await testo_per(interaction, "leveling_ti_invita_nella_gilda_invito", pubblica=True, mention=membro.mention, mention_2=interaction.user.mention, v3=taglia(clan.name, MAX_NOME_CLAN), tag=clan.tag, scadenza=scadenza),
            view=view,
            allowed_mentions=discord.AllowedMentions(users=[membro], roles=False, everyone=False),
        )

    @comando_di_gruppo(
        "monete-clan",
        nome="lascia",
        descrizione="Lascia la gilda di cui fai parte.",
    )
    async def clan_lascia(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        # LIM-25: ruoli e permessi sono più chiamate a Discord.
        await interaction.response.defer(ephemeral=True)

        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        if clan is None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"), ephemeral=True
            )
            return
        if clan.owner_id == interaction.user.id:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_il_capo_clan_non_puo"),
                ephemeral=True,
            )
            return

        await guild_clan_repo.remove_member(clan.id, interaction.user.id)

        categoria = guild.get_channel(clan.category_id) if clan.category_id is not None else None
        await clear_member_clan_presence(guild, categoria, interaction.user)

        await interaction.followup.send(
            await testo_per(interaction, "leveling_hai_lasciato_la_gilda", v1=taglia(clan.name, MAX_NOME_CLAN)), ephemeral=True
        )

    @comando_di_gruppo(
        "monete-clan",
        nome="espelli",
        descrizione="Espelli un membro dalla tua gilda.",
    )
    @app_commands.describe(membro="Il membro da espellere dalla tua gilda")
    async def clan_espelli(self, interaction: discord.Interaction, membro: discord.Member) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        # LIM-25: più chiamate a Discord, quindi defer() per primo.
        await interaction.response.defer()

        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        if clan is None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"), ephemeral=True
            )
            return

        chi_espelle = await guild_clan_repo.get_member(clan.id, interaction.user.id)
        if chi_espelle is None or chi_espelle.role not in RUOLI_UFFICIALI:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_solo_il_capo_clan_il_2"), ephemeral=True
            )
            return

        target = await guild_clan_repo.get_member(clan.id, membro.id)
        if target is None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_fa_parte_della_tua", mention=membro.mention), ephemeral=True
            )
            return

        if membro.id == clan.owner_id:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_il_capo_clan_non_puo_2"),
                ephemeral=True,
            )
            return

        if chi_espelle.role == ROLE_ADMIN and target.role in (ROLE_ADMIN, ROLE_CO_OWNER):
            await interaction.followup.send(
                await testo_per(interaction, "leveling_un_admin_clan_non_puo"),
                ephemeral=True,
            )
            return

        await guild_clan_repo.remove_member(clan.id, membro.id)

        categoria = guild.get_channel(clan.category_id) if clan.category_id is not None else None
        await clear_member_clan_presence(guild, categoria, membro)

        await interaction.followup.send(
            await testo_per(interaction, "leveling_stato_espulso_da", pubblica=True, mention=membro.mention, name=clan.name),
            allowed_mentions=discord.AllowedMentions(users=[membro], roles=False, everyone=False),
        )

    @comando_di_gruppo(
        "monete-clan",
        nome="promuovi",
        descrizione="Cambia il ruolo di un membro della tua gilda.",
    )
    @app_commands.describe(membro="Il membro a cui cambiare ruolo", ruolo="Il nuovo ruolo da assegnare")
    async def clan_promuovi(
        self,
        interaction: discord.Interaction,
        membro: discord.Member,
        ruolo: Literal["co_owner", "admin", "mod", "member"],
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        # LIM-25: più chiamate a Discord, quindi defer() per primo.
        await interaction.response.defer()

        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        if clan is None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"), ephemeral=True
            )
            return

        if clan.owner_id != interaction.user.id:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_solo_il_capo_clan_puo_2"), ephemeral=True
            )
            return

        if membro.id == clan.owner_id:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_il_capo_clan_non_puo_3"), ephemeral=True
            )
            return

        target = await guild_clan_repo.get_member(clan.id, membro.id)
        if target is None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_fa_parte_della_tua", mention=membro.mention), ephemeral=True
            )
            return

        tetti = {ROLE_ADMIN: MAX_ADMINS_PER_CLAN, ROLE_MOD: MAX_MODS_PER_CLAN}
        nomi_tetto = {ROLE_ADMIN: "leveling_ruolo_admin_clan", ROLE_MOD: "leveling_ruolo_mod_clan"}
        esito = await guild_clan_repo.set_member_role(
            clan.id, membro.id, ruolo, max_with_role=tetti.get(ruolo)
        )
        if esito == EsitoRuolo.TETTO_RAGGIUNTO:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_la_gilda_ha_gia_raggiunto_2", massimo=tetti[ruolo], ruolo=await testo_per(interaction, nomi_tetto[ruolo])),
                ephemeral=True,
            )
            return
        if esito == EsitoRuolo.NON_MEMBRO:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_fa_parte_della_tua", mention=membro.mention), ephemeral=True
            )
            return
        if esito == EsitoRuolo.CO_OWNER_GIA_PRESO:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_la_gilda_ha_gia_un"),
                ephemeral=True,
            )
            return

        categoria = guild.get_channel(clan.category_id) if clan.category_id is not None else None
        await ripara_gilda(guild, categoria)  # SC5-3: gilda fatta prima della correzione
        await sync_member_clan_role(guild, categoria, membro, ruolo)

        await interaction.followup.send(
            await testo_guild(interaction.guild, "leveling_e_ora_in", mention=membro.mention, ruolo=ruolo, name=clan.name)
        )

    @comando_di_gruppo(
        "monete-clan",
        nome="compra-canale",
        descrizione="Sblocca un nuovo canale extra per la tua gilda.",
    )
    @app_commands.describe(
        tipo="Tipo di canale da creare",
        nome="Nome del canale (facoltativo: generato dal tag della gilda se non specificato)",
    )
    async def clan_compra_canale(
        self,
        interaction: discord.Interaction,
        tipo: Literal["testuale", "vocale", "forum"],
        nome: app_commands.Range[str, 1, MAX_NOME_CANALE] | None = None,
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        # LIM-25: più chiamate a Discord, quindi defer() per primo.
        await interaction.response.defer()

        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        if clan is None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"), ephemeral=True
            )
            return

        chi_acquista = await guild_clan_repo.get_member(clan.id, interaction.user.id)
        if chi_acquista is None or chi_acquista.role not in RUOLI_UFFICIALI:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_solo_il_capo_clan_il_3"), ephemeral=True
            )
            return

        costo = next_channel_unlock_cost(clan.channels_unlocked)
        if costo is None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_la_tua_gilda_ha_gia"), ephemeral=True
            )
            return

        ore_richieste = next_channel_voice_hours_requirement(clan.channels_unlocked)
        ore_accumulate = voice_ticks_to_hours(clan.total_voice_ticks)
        if ore_accumulate < ore_richieste:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_servono_ore_vocali_accumulate_dalla", ore_richieste=ore_richieste, ore_accumulate=ore_accumulate),
                ephemeral=True,
            )
            return

        if clan.treasury_balance < costo:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_la_tesoreria_della_gilda_non", costo=costo, treasury_balance=clan.treasury_balance),
                ephemeral=True,
            )
            return

        categoria = guild.get_channel(clan.category_id) if clan.category_id is not None else None
        if categoria is None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_la_categoria_della_tua_gilda"),
                ephemeral=True,
            )
            return
        await ripara_gilda(guild, categoria)  # SC5-3: gilda fatta prima della correzione

        # Prima l'addebito (una sola UPDATE con i controlli dentro),
        # poi il canale su Discord. Se un altro acquisto è arrivato un
        # attimo prima, questo non passa.
        if not await guild_clan_repo.unlock_channel(clan.id, clan.channels_unlocked, costo):
            await interaction.followup.send(
                await testo_per(interaction, "leveling_acquisto_non_andato_buon_fine"),
                ephemeral=True,
            )
            return

        nome_canale = (nome or t("leveling_clan_canale_nome", await lingua_server(guild.id), tag=clan.tag.lower(), n=clan.channels_unlocked + 1))[:100]
        motivo = taglia(await motivo_registro(guild, "reg_leveling_canale_extra_sbloccato_per_la", tag=clan.tag), LIMITE_MOTIVO)
        try:
            if tipo == "testuale":
                nuovo = await guild.create_text_channel(nome_canale, category=categoria, reason=motivo)
            elif tipo == "vocale":
                nuovo = await guild.create_voice_channel(nome_canale, category=categoria, reason=motivo)
            else:
                nuovo = await guild.create_forum(nome_canale, category=categoria, reason=motivo)
        except discord.HTTPException as errore:
            # Il canale non è nato: la spesa si annulla.
            await guild_clan_repo.refund_channel_unlock(clan.id, costo)
            if isinstance(errore, discord.Forbidden):
                chiave = "leveling_canale_senza_permessi_rimborso"
            else:
                chiave = "leveling_canale_fallito_rimborso"
            await interaction.followup.send(await testo_per(interaction, chiave, costo=costo), ephemeral=True)
            return

        # SC5-3: la gestione del canale comprato va a capo e ufficiali (sulla categoria non ce l'hanno).
        for socio in await guild_clan_repo.list_members(clan.id):
            if socio.role in RUOLI_UFFICIALI and (ufficiale := guild.get_member(socio.user_id)) is not None:
                await grant_officer_channel(nuovo, ufficiale)

        await interaction.followup.send(
            await testo_per(interaction, "leveling_nuovo_canale_sbloccato_per_spesi", pubblica=True, tipo=tipo, name=clan.name, costo=costo),
            allowed_mentions=discord.AllowedMentions.none(),
        )


    @comando_di_gruppo(
        "monete-clan",
        nome="dona",
        descrizione="Dona coin personali alla tesoreria della tua gilda.",
        sottogruppo=SOTTOGRUPPI["monete-clan tesoreria"],
    )
    @app_commands.describe(importo="Quante coin donare (dal tuo saldo personale)")
    async def clan_tesoreria_dona(
        self, interaction: discord.Interaction, importo: app_commands.Range[int, 1, 1_000_000_000]
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        if clan is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"), ephemeral=True
            )
            return

        nuovo_saldo = await guild_clan_repo.donate_from_member(
            guild.id, clan.id, interaction.user.id, importo
        )
        if nuovo_saldo is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_hai_abbastanza_coin_personali", importo=importo), ephemeral=True
            )
            return

        lingua = await lingua_interazione(interaction, pubblica=True)  # la donazione si vede nel canale
        messaggio = t("leveling_clan_dona_ok", lingua, importo=importo, nome=clan.name, saldo=nuovo_saldo)
        # La gilda diventa ufficiale dentro la donazione stessa (repository).
        if not clan.officialized and is_creation_deficit_covered(nuovo_saldo):
            messaggio += t("leveling_clan_deficit_coperto_tua", lingua)

        await interaction.response.send_message(messaggio)

    @comando_di_gruppo(
        "monete-clan",
        nome="trasferisci",
        descrizione="Trasferisci coin dalla tesoreria a un'altra TUA gilda (anche su un altro server).",
        sottogruppo=SOTTOGRUPPI["monete-clan tesoreria"],
    )
    @app_commands.describe(
        tag_destinazione="Tag dell'altra gilda di cui sei Capo Clan (anche su un server diverso)",
        importo="Quante coin trasferire dalla tesoreria di questa gilda",
    )
    async def clan_tesoreria_trasferisci(
        self,
        interaction: discord.Interaction,
        tag_destinazione: app_commands.Range[str, TAG_MIN_LENGTH, TAG_MAX_LENGTH],
        importo: app_commands.Range[int, 1, 1_000_000_000],
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        if clan is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"), ephemeral=True
            )
            return

        if clan.owner_id != interaction.user.id:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_solo_il_capo_clan_puo_3"),
                ephemeral=True,
            )
            return

        # L'UNICA condizione per un trasferimento tra tesorerie è lo
        # stesso owner — MAI lo stesso server: un Capo Clan può avere
        # una seconda gilda su un altro server con lo stesso bot, e
        # senza questo le coin di quella gilda resterebbero bloccate
        # per sempre nel server in cui sono state guadagnate.
        proprie_gilde = await guild_clan_repo.list_clans_owned_by(interaction.user.id)
        candidate = [c for c in proprie_gilde if c.tag == tag_destinazione and c.id != clan.id]

        if not candidate:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_sei_capo_clan_di", tag_destinazione=tag_destinazione),
                ephemeral=True,
            )
            return
        if len(candidate) > 1:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_hai_piu_di_una_gilda", tag_destinazione=tag_destinazione),
                ephemeral=True,
            )
            return

        destinazione = candidate[0]
        riuscito = await guild_clan_repo.transfer_between_treasuries(clan.id, destinazione.id, importo)
        if not riuscito:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_la_tesoreria_di_non_basta", name=clan.name, importo=importo, treasury_balance=clan.treasury_balance),
                ephemeral=True,
            )
            return

        lingua = await lingua_interazione(interaction, pubblica=True)
        nota_cross_server = (
            t("leveling_clan_su_altro_server", lingua) if destinazione.guild_id != guild.id else ""
        )
        messaggio = t(
            "leveling_clan_trasferite", lingua, importo=importo, nome=clan.name,
            destinazione=destinazione.name, nota=nota_cross_server,
        )
        # BUG-15: il trasferimento può aver coperto il debito di creazione.
        aggiornata = await guild_clan_repo.get_clan_by_tag(
            destinazione.guild_id, destinazione.tag
        )
        if aggiornata is not None and aggiornata.officialized and not destinazione.officialized:
            messaggio += t("leveling_clan_deficit_coperto_altra", lingua, nome=destinazione.name)
        await interaction.response.send_message(messaggio)


    @comando_di_gruppo(
        "monete-clan",
        nome="individuale",
        descrizione=f"Acquista un boost personale ×{BOOST_MULTIPLIER} per {BOOST_DURATION_HOURS}h sul tuo tick vocale di gilda.",
        sottogruppo=SOTTOGRUPPI["monete-clan boost"],
    )
    @app_commands.describe(tipo="Cosa raddoppia: exp, coin o entrambi (super)")
    @app_commands.choices(tipo=_scelte_boost(INDIVIDUAL_BOOST_COSTS))
    async def clan_boost_individuale(
        self, interaction: discord.Interaction, tipo: app_commands.Choice[str]
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        if clan is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"), ephemeral=True
            )
            return

        tipo_boost = _tipo_da_scelta(tipo)
        costo = INDIVIDUAL_BOOST_COSTS[tipo_boost]
        adesso = datetime.now(timezone.utc)
        esito = await guild_clan_repo.buy_member_boost(
            guild.id, clan.id, interaction.user.id, tipo_boost, adesso
        )
        if esito.stato is StatoBoost.NON_MEMBRO:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_fai_piu_parte_di"), ephemeral=True
            )
            return
        if esito.stato is StatoBoost.GIA_ATTIVO:
            attivi = dict(esito.attivi)
            await interaction.response.send_message(
                _testo_boost_gia_attivo(
                    esito.attivi, attivi.get(Beneficio.EXP), attivi.get(Beneficio.COIN),
                    adesso, True, await lingua_interazione(interaction),
                ),
                ephemeral=True,
            )
            return
        if esito.stato is not StatoBoost.ACQUISTATO:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_hai_abbastanza_coin_personali_2", costo=costo),
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            await testo_guild(interaction.guild, "leveling_boost_personale_attivo_sul_tuo", value=tipo_boost.value, boost_multiplier=BOOST_MULTIPLIER, name=clan.name, scadenza=int(esito.scadenza.timestamp()))
        )

    @comando_di_gruppo(
        "monete-clan",
        nome="gilda",
        descrizione=f"Acquista un boost ×{BOOST_MULTIPLIER} per {BOOST_DURATION_HOURS}h per TUTTI i membri, dalla tesoreria.",
        sottogruppo=SOTTOGRUPPI["monete-clan boost"],
    )
    @app_commands.describe(tipo="Cosa raddoppia: exp, coin o entrambi (super)")
    @app_commands.choices(tipo=_scelte_boost(GUILD_BOOST_COSTS))
    async def clan_boost_gilda(
        self, interaction: discord.Interaction, tipo: app_commands.Choice[str]
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        if clan is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"), ephemeral=True
            )
            return

        chi_acquista = await guild_clan_repo.get_member(clan.id, interaction.user.id)
        if chi_acquista is None or chi_acquista.role not in RUOLI_UFFICIALI:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_solo_il_capo_clan_il_4"),
                ephemeral=True,
            )
            return

        tipo_boost = _tipo_da_scelta(tipo)
        costo = GUILD_BOOST_COSTS[tipo_boost]
        adesso = datetime.now(timezone.utc)
        esito = await guild_clan_repo.buy_guild_boost(clan.id, tipo_boost, adesso)
        if esito.stato is StatoBoost.ASSENTE:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_questa_gilda_non_esiste_piu"), ephemeral=True
            )
            return
        if esito.stato is StatoBoost.GIA_ATTIVO:
            attivi = dict(esito.attivi)
            await interaction.response.send_message(
                _testo_boost_gia_attivo(
                    esito.attivi, attivi.get(Beneficio.EXP), attivi.get(Beneficio.COIN),
                    adesso, False, await lingua_interazione(interaction),
                ),
                ephemeral=True,
            )
            return
        if esito.stato is not StatoBoost.ACQUISTATO:
            gilda_aggiornata = await guild_clan_repo.get_clan(clan.id)
            saldo = gilda_aggiornata.treasury_balance if gilda_aggiornata else clan.treasury_balance
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_la_tesoreria_della_gilda_non_2", costo=costo, saldo=saldo),
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            await testo_guild(interaction.guild, "leveling_boost_di_gilda_attivo_per", value=tipo_boost.value, boost_multiplier=BOOST_MULTIPLIER, name=clan.name, scadenza=int(esito.scadenza.timestamp()))
        )

    # ================================================================
    # Giveaway (SPEC.md §15.5, con requisiti di ruolo/livello)
    # ================================================================
    class GiveawayEnterView(BaseView):
        """
        PERSISTENTE (timeout=None, custom_id fisso che incorpora
        l'ID del giveaway) — un giveaway dura ore o giorni, deve
        continuare a funzionare anche dopo un riavvio del bot.
        main.py la ri-registra per ogni giveaway ancora attivo ad
        ogni avvio (bot.add_view), altrimenti i pulsanti dei
        messaggi già inviati smetterebbero di rispondere.
        """

        def __init__(self, giveaway_id: int, opzioni=None, lingua: str = "it") -> None:
            super().__init__(timeout=None)
            self._entra.label = t("leveling_giveaway_btn_partecipa", lingua)
            self._partecipanti.label = t("leveling_giveaway_btn_partecipanti", lingua)
            self._entra.custom_id = f"giveaway_enter:{giveaway_id}"
            self._partecipanti.custom_id = f"giveaway_part:{giveaway_id}"
            self.giveaway_id = giveaway_id
            if opzioni is not None:  # aspetto scelto dal server (UTL-130)
                if opzioni.bottone_testo:
                    self._entra.label = opzioni.bottone_testo[:80]
                if opzioni.bottone_emoji:
                    self._entra.emoji = opzioni.bottone_emoji

        @discord.ui.button(emoji="🎉", style=discord.ButtonStyle.primary)
        async def _entra(
            self, interaction: discord.Interaction, button: discord.ui.Button
        ) -> None:
            giveaway = await giveaway_repo.get_giveaway(self.giveaway_id)
            if (
                giveaway is None
                or giveaway.ended
                or not giveaway.started
                or giveaway.ends_at <= datetime.now(timezone.utc)
            ):
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_questo_giveaway_non_piu_attivo"), ephemeral=True
                )
                return

            totali = await leveling_repo.get_totals(giveaway.guild_id, interaction.user.id)
            ruoli_utente = {r.id for r in interaction.user.roles}
            opzioni = await giveaway_repo.get_opzioni(giveaway.guild_id)
            if ruoli_utente & ruoli_esclusi_di(giveaway, opzioni):  # l'esclusione vince anche sul ruolo che salta i requisiti
                await interaction.response.send_message(
                    await testo_per(interaction, "giveaway_ruolo_escluso"), ephemeral=True
                )
                return
            messaggi = (
                await giveaway_repo.message_count(self.giveaway_id, interaction.user.id)
                if giveaway.min_messages > 0
                else 0
            )
            salto = {giveaway.bypass_role_id} if giveaway.bypass_role_id is not None else set()
            mancanti = requisiti_mancanti(
                totali.level, ruoli_utente, giveaway.min_level, giveaway.required_role_id,
                messaggi, giveaway.min_messages, salto, await lingua_interazione(interaction),
            )
            if mancanti:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_non_soddisfi_i_requisiti_per", requisiti=', '.join(mancanti)),
                    ephemeral=True,
                )
                return

            biglietti = biglietti_di(ruoli_utente, giveaway.bonus_role_id, giveaway.bonus_entries)
            nuova = await giveaway_repo.add_entry(self.giveaway_id, interaction.user.id, biglietti)
            if nuova:
                extra = await testo_per(interaction, "leveling_giveaway_ingressi", n=biglietti) if biglietti > 1 else ""
                if opzioni.msg_conferma:  # testo scelto dal server (UTL-132)
                    conferma = riempi(
                        opzioni.msg_conferma, utente=interaction.user.display_name,
                        premio=giveaway.prize, ingressi=biglietti,
                    )[:2000]
                else:
                    conferma = await testo_per(interaction, "leveling_giveaway_partecipazione", extra=extra)
                await interaction.response.send_message(conferma, ephemeral=True)
            else:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_avevi_gia_partecipato_questo_giveaway"), ephemeral=True
                )

        @discord.ui.button(emoji="👥", style=discord.ButtonStyle.secondary)
        async def _partecipanti(
            self, interaction: discord.Interaction, button: discord.ui.Button
        ) -> None:
            from cogs.utility.giveaway_extra import mostra_partecipanti

            await mostra_partecipanti(interaction, self.giveaway_id)

    # ================================================================
    # Impostazioni dei livelli (NF-15, #86) — /admin-livelli
    # ================================================================
    @comando_di_gruppo(
        "admin-livelli",
        nome="mostra",
        descrizione="Mostra le impostazioni dei livelli di questo server.",
    )
    async def impostazioni_mostra(self, interaction: discord.Interaction) -> None:
        if await _comando_rifiutato(interaction):
            return
        config = await leveling_settings_repo.get_config(interaction.guild.id)
        await interaction.response.send_message(
            embed=_embed_impostazioni(config, await lingua_interazione(interaction)), ephemeral=True
        )

    @comando_di_gruppo(
        "admin-livelli",
        nome="annuncio",
        descrizione="Dove e quando annunciare i level-up.",
    )
    @app_commands.describe(
        modo="Dove annunciare: spento, canale in cui scrive, messaggio privato o canale scelto",
        canale="Il canale (solo con 'canale scelto')",
        livello_minimo="Non annunciare sotto questo livello",
        ogni="Annuncia solo ogni N livelli (5 = ai livelli 5, 10, 15...)",
        solo_premi="Annuncia solo i livelli che danno un ruolo-premio",
        testo="Il tuo testo: {utente} {livello} {xp} {server} {ruolo_premio} {premio:testo se c'è un ruolo}",
        testo_base="Sì = torna al testo di iYokai",
        embed="Nome di un embed salvato per l'annuncio (con gli stessi segnaposto); «-» lo toglie",
        immagine="Sì = allega una piccola card con avatar e livello",
        prova="Sì = manda subito un annuncio di prova (una prova ogni 5 minuti)",
    )
    @app_commands.choices(modo=_SCELTE_ANNUNCIO)
    async def impostazioni_annuncio(
        self,
        interaction: discord.Interaction,
        modo: app_commands.Choice[str] | None = None,
        canale: discord.TextChannel | None = None,
        livello_minimo: app_commands.Range[int, 0, 1000] | None = None,
        ogni: app_commands.Range[int, 1, 100] | None = None,
        solo_premi: bool | None = None,
        testo: app_commands.Range[str, 1, MAX_TESTO_ANNUNCIO] | None = None,
        testo_base: bool | None = None,
        embed: app_commands.Range[str, 1, 32] | None = None,
        immagine: bool | None = None,
        prova: bool | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        campi = {}
        if embed is not None:  # LIV-032
            if embed.strip() == "-":
                campi["levelup_embed"] = ""
            elif await saved_embed_repo.get(interaction.guild.id, embed.strip()) is None:
                await interaction.response.send_message(await testo_per(interaction, "levelup_embed_non_trovato"), ephemeral=True)
                return
            else:
                campi["levelup_embed"] = embed.strip()
        if immagine is not None:  # LIV-033
            campi["levelup_immagine"] = immagine
        if testo is not None:
            campi["levelup_testo"] = testo
        elif testo_base:
            campi["levelup_testo"] = ""
        if modo is not None:
            campi["levelup_mode"] = modo.value
        if canale is not None:
            campi["levelup_channel_id"] = canale.id
        if livello_minimo is not None:
            campi["levelup_min_level"] = livello_minimo
        if ogni is not None:
            campi["levelup_every"] = ogni
        if solo_premi is not None:
            campi["levelup_only_rewards"] = solo_premi
        if prova:
            await self._prova_annuncio(interaction, campi)
            return
        await self._salva_impostazioni(interaction, campi)

    async def _prova_annuncio(self, interaction: discord.Interaction, campi: dict) -> None:
        """LIV-038: salva le novità (se ci sono) e manda un annuncio finto dove andrebbe quello vero."""
        guild = interaction.guild
        prove = self.__dict__.setdefault("_prove", BoundedCache(max_size=5_000))
        ultima = prove.get(guild.id)
        if ultima is not None and time.monotonic() - ultima < SECONDI_PAUSA_PROVA:
            resto = int(SECONDI_PAUSA_PROVA - (time.monotonic() - ultima))
            await interaction.response.send_message(
                await testo_per(interaction, "annuncio_prova_pausa", secondi=resto), ephemeral=True
            )
            return
        if campi:
            try:
                await leveling_settings_repo.set_options(guild.id, **campi)
            except ValueError as errore:
                await interaction.response.send_message(f"❌ {testo_errore(errore, await lingua_interazione(interaction))}", ephemeral=True)
                return
        i = (await leveling_settings_repo.get_config(guild.id, fresco=True)).impostazioni
        if i.levelup_mode == "spento":
            await interaction.response.send_message(await testo_per(interaction, "annuncio_prova_spento"), ephemeral=True)
            return
        if i.levelup_mode == "dm":
            destinazione = interaction.user
        elif i.levelup_mode == "canale_scelto":
            destinazione = guild.get_channel(i.levelup_channel_id or 0)
        else:
            destinazione = interaction.channel
        if destinazione is None:
            await interaction.response.send_message(await testo_per(interaction, "annuncio_prova_spento"), ephemeral=True)
            return
        if not isinstance(destinazione, (discord.User, discord.Member)):
            permessi = destinazione.permissions_for(guild.me)
            if not (permessi.view_channel and permessi.send_messages):
                await interaction.response.send_message(
                    await testo_per(interaction, "annuncio_prova_permessi", canale=destinazione.mention), ephemeral=True
                )
                return
        prove.set(guild.id, time.monotonic())
        livello = max(1, i.levelup_min_level)
        premi = [p for p in await level_reward_repo.list_rewards(guild.id) if p.level_threshold <= livello]
        ruoli = [f"<@&{premi[0].role_id}>"] if premi else [await testo_per(interaction, "leveling_annuncio_ruolo_esempio", pubblica=True)]
        if i.levelup_testo:
            corpo = rendi_annuncio(
                i.levelup_testo, utente=interaction.user.mention, livello=livello,
                server=guild.name, ruoli_premio=ruoli,
            )
        else:
            corpo = await testo_per(interaction, "leveling_levelup_annuncio", mention=interaction.user.mention, livello=livello, pubblica=True)
        prefisso = await testo_guild(guild, "annuncio_prova_prefisso")
        extra: dict = {}
        embed = await self._embed_annuncio(guild, interaction.user, i, corpo, livello, [r for r in ruoli])
        file = await self._immagine_annuncio(interaction.user, i, livello)
        if file is not None:
            extra["file"] = file
            if embed is not None:
                embed.set_image(url=f"attachment://{file.filename}")
        if embed is not None:
            extra["embed"] = embed
        try:
            await destinazione.send(
                (prefisso + corpo)[:2000],
                allowed_mentions=discord.AllowedMentions(users=[interaction.user], roles=False, everyone=False), **extra,
            )
        except discord.HTTPException:
            await interaction.response.send_message(
                await testo_per(interaction, "annuncio_prova_permessi", canale=getattr(destinazione, "mention", "DM")),
                ephemeral=True,
            )
            return
        await interaction.response.send_message(
            await testo_per(interaction, "annuncio_prova_inviata", dove=getattr(destinazione, "mention", "DM")),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-livelli",
        nome="modo",
        descrizione="Ruoli-premio: tienili tutti o tieni solo quello più alto.", sottogruppo=SOTTOGRUPPI["admin-livelli premi"],
    )
    @app_commands.describe(modo="'accumula' li tiene tutti, 'sostituisci' toglie i precedenti")
    @app_commands.choices(modo=_SCELTE_PREMI)
    async def impostazioni_premi(
        self, interaction: discord.Interaction, modo: app_commands.Choice[str]
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        await self._salva_impostazioni(interaction, {"reward_mode": modo.value})

    @comando_di_gruppo(
        "admin-livelli",
        nome="xp",
        descrizione="Quanti XP e coin si guadagnano, e come si sommano i moltiplicatori.",
    )
    @app_commands.describe(
        testo="XP per ogni messaggio che conta (1-100); è il minimo se c'è anche un massimo",
        attesa="Secondi tra due messaggi che danno XP (10-3600)",
        testo_max="XP massimo per messaggio: l'XP è a sorte tra testo e questo (0 = fisso)",
        velocita="Velocità dei livelli in % su ogni guadagno (25-500; 100 = normale)",
        voce_xp="XP per ogni minuto in vocale (0-50; 0 = niente XP in vocale)",  # LIV-010
        voce_coin="Coin per ogni minuto in vocale (0-50)",
        moltiplicatori="Più moltiplicatori insieme: si sommano oppure vale solo il più alto",
        daily="Coin di /monete daily (0-10000)",
        lavoro_min="Coin minimi di /monete work (0-10000)",
        lavoro_max="Coin massimi di /monete work (0-10000)",
        livello_massimo="Livello massimo raggiungibile (0 = nessun tetto)",
        nome_moneta="Come chiamate la moneta nei messaggi (di base «coin»)",
        tassa_pay="Percentuale di /monete pay che va alla cassa del server (0-50)",
        massimo_pay="Massimo per ogni /monete pay (0 = nessun tetto)",
        minimo_pay="Minimo per ogni /monete pay (0 = nessuno)",
        immagine_moneta="Immagine della moneta, mostrata accanto al saldo (di base: la moneta di iYokai)",
        senza_immagine="Sì = togli l'immagine e torna alla moneta di iYokai",
    )
    @app_commands.choices(moltiplicatori=_SCELTE_MOLTIPLICATORI)
    async def impostazioni_xp(
        self,
        interaction: discord.Interaction,
        testo: app_commands.Range[int, 1, 100] | None = None,
        attesa: app_commands.Range[int, 10, 3600] | None = None,
        voce_xp: app_commands.Range[int, 0, 50] | None = None,
        voce_coin: app_commands.Range[int, 0, 50] | None = None,
        moltiplicatori: app_commands.Choice[str] | None = None,
        daily: app_commands.Range[int, 0, 10000] | None = None,
        lavoro_min: app_commands.Range[int, 0, 10000] | None = None,
        lavoro_max: app_commands.Range[int, 0, 10000] | None = None,
        livello_massimo: app_commands.Range[int, 0, 1000] | None = None,
        nome_moneta: app_commands.Range[str, 1, MAX_NOME_MONETA] | None = None,
        tassa_pay: app_commands.Range[int, 0, 50] | None = None,
        massimo_pay: app_commands.Range[int, 0, 1_000_000] | None = None,
        minimo_pay: app_commands.Range[int, 0, 1_000_000] | None = None,
        immagine_moneta: discord.Attachment | None = None,
        senza_immagine: bool | None = None,
        testo_max: app_commands.Range[int, 0, 100] | None = None,
        velocita: app_commands.Range[int, 25, 500] | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        campi = {}
        if testo_max is not None:  # LIV-001
            campi["text_xp_max"] = testo_max
        if velocita is not None:  # LIV-003
            campi["xp_percentuale"] = velocita
        if nome_moneta is not None:
            campi["currency_name"] = nome_moneta
        if tassa_pay is not None:
            campi["pay_tax_pct"] = tassa_pay
        if massimo_pay is not None:
            campi["pay_max"] = massimo_pay
        if minimo_pay is not None:
            campi["pay_min"] = minimo_pay
        if testo is not None:
            campi["text_xp"] = testo
        if attesa is not None:
            campi["text_cooldown_seconds"] = attesa
        if voce_xp is not None:
            campi["voice_xp_per_minute"] = voce_xp
        if voce_coin is not None:
            campi["voice_coins_per_minute"] = voce_coin
        if moltiplicatori is not None:
            campi["multiplier_mode"] = moltiplicatori.value
        for nome, valore in (
            ("daily_coins", daily), ("work_min", lavoro_min),  # ECO-024, ECO-028
            ("work_max", lavoro_max), ("max_level", livello_massimo),
        ):
            if valore is not None:
                campi[nome] = valore
        await self._salva_impostazioni_moneta(
            interaction, campi, immagine_moneta, bool(senza_immagine), nome_moneta is not None
        )

    async def _salva_impostazioni_moneta(
        self,
        interaction: discord.Interaction,
        campi: dict,
        allegato: discord.Attachment | None,
        togli: bool,
        nome_cambiato: bool,
    ) -> None:
        """D38: come _salva_impostazioni, con in più l'immagine della moneta."""
        guild_id = interaction.guild.id
        if allegato is not None and togli:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_scegli_carichi_un_immagine_la"), ephemeral=True
            )
            return
        immagine = None
        differita = False
        if allegato is not None:
            if allegato.size > MAX_IMAGE_BYTES:
                await interaction.response.send_message(
                    await testo_per(interaction, "asp_immagine_grande"), ephemeral=True
                )
                return
            if not (allegato.content_type or "").startswith("image/"):
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_la_moneta_deve_essere_un"), ephemeral=True
                )
                return
            await interaction.response.defer(ephemeral=True)
            differita = True
            try:
                immagine = await run_image_task(prepara_moneta, await leggi_allegato(allegato))
            except MonetaNonValida:
                await interaction.followup.send(
                    await testo_per(interaction, "leveling_non_riesco_ad_aprire_questa"),
                    ephemeral=True,
                )
                return
            except discord.HTTPException:
                await interaction.followup.send(
                    await testo_per(interaction, "leveling_non_sono_riuscito_scaricare_immagine"), ephemeral=True
                )
                return
        if not campi and immagine is None and not togli:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_scegli_almeno_un_valore_da"), ephemeral=True
            )
            return
        try:
            if campi:
                await leveling_settings_repo.set_options(guild_id, **campi)
        except ValueError as errore:
            testo = f"❌ {testo_errore(errore, await lingua_interazione(interaction))}"
            if differita:
                await interaction.followup.send(testo, ephemeral=True)
            else:
                await interaction.response.send_message(testo, ephemeral=True)
            return
        if immagine is not None or togli:
            await leveling_settings_repo.set_immagine_moneta(guild_id, immagine)
        config = await leveling_settings_repo.get_config(guild_id)
        nota = await testo_per(interaction, "leveling_impostazioni_salvate")
        if nome_cambiato and immagine is None and not togli:
            if await leveling_settings_repo.get_immagine_moneta(guild_id) is None:
                nota += await testo_per(interaction, "leveling_moneta_chiedi_immagine")
        embed = _embed_impostazioni(config, await lingua_interazione(interaction))
        file = aggiungi_moneta(embed, await leveling_settings_repo.get_immagine_moneta(guild_id))
        if differita:
            await interaction.followup.send(nota, embed=embed, file=file, ephemeral=True)
        else:
            await interaction.response.send_message(nota, embed=embed, file=file, ephemeral=True)

    @comando_di_gruppo(
        "admin-livelli",
        nome="negozio",
        descrizione="Chiedi conferma prima di ogni acquisto nel negozio (si può spegnere).",
    )
    @app_commands.describe(conferma="Sì = chiede «Confermi?» prima di comprare; No = compra subito")
    async def impostazioni_negozio(
        self, interaction: discord.Interaction, conferma: bool
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        await self._salva_impostazioni(interaction, {"shop_confirm": conferma})

    @comando_di_gruppo(
        "admin-livelli",
        nome="card",
        descrizione="Mostra o nascondi in questo server gli sfondi con immagine di card e profili.",
    )
    @app_commands.describe(
        sfondi="Sì = ognuno vede la sua immagine; No = solo colori e temi",
        sfondo="Sfondo di tutte le card del server per chi non ne ha uno suo (PNG, JPEG, WEBP; max 8 MB)",
        senza_sfondo="Sì = togli lo sfondo del server",
        colore="Colore di tutte le card per chi non ne ha scelto uno: #RRGGBB oppure auto (dall'icona)",
        senza_colore="Sì = togli il colore del server",
        sfondo_pronto="Sfondo già pronto",
    )
    @app_commands.autocomplete(sfondo_pronto=_completa_sfondo_pronto)
    async def impostazioni_card(
        self,
        interaction: discord.Interaction,
        sfondi: bool | None = None,
        sfondo: discord.Attachment | None = None,
        senza_sfondo: bool | None = None,
        colore: app_commands.Range[str, 1, 7] | None = None,
        senza_colore: bool | None = None,
        sfondo_pronto: app_commands.Range[str, 1, 20] | None = None,
    ) -> None:
        """NF-12, LIV-057: lo staff spegne gli sfondi con immagine. LIV-055, LIV-056: sfondo e colore del server."""
        if await _comando_rifiutato(interaction):
            return
        if not interaction.permissions.manage_guild:
            await interaction.response.send_message(
                await testo_per(interaction, "azz_serve_gestire_server"), ephemeral=True
            )
            return
        if (sfondo is not None or sfondo_pronto is not None) and senza_sfondo or (sfondo is not None and sfondo_pronto is not None) or (colore is not None and senza_colore):
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_scegli_carichi_un_immagine_la"), ephemeral=True
            )
            return
        campi = {}
        if sfondi is not None:
            campi["card_images"] = sfondi
        if colore is not None:
            scelto = "auto" if colore.strip().lower() == "auto" else colore_valido(colore)
            if scelto is None:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_il_colore_deve_essere_nel"), ephemeral=True
                )
                return
            campi["card_colore"] = scelto
        if senza_colore:
            campi["card_colore"] = ""
        if sfondo is not None:
            await interaction.response.defer(ephemeral=True)
            pronto, errore = await _sfondo_pronto(sfondo)
            if errore:
                await interaction.followup.send(await testo_per(interaction, errore), ephemeral=True)
                return
            await leveling_repo.set_sfondo_server(interaction.guild.id, pronto)
        elif sfondo_pronto is not None:  # LIV-053
            disegnato = await _sfondo_dal_catalogo(sfondo_pronto)
            if disegnato is None:
                await interaction.response.send_message(await testo_per(interaction, "sfondo_pronto_sconosciuto"), ephemeral=True)
                return
            await leveling_repo.set_sfondo_server(interaction.guild.id, disegnato)
        elif senza_sfondo:
            await leveling_repo.set_sfondo_server(interaction.guild.id, None)
        if not campi and sfondo is None and sfondo_pronto is None and not senza_sfondo:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_scegli_almeno_un_valore_da"), ephemeral=True
            )
            return
        if campi:
            try:
                await leveling_settings_repo.set_options(interaction.guild.id, **campi)
            except ValueError as errore:
                await self._rispondi_card(interaction, f"❌ {testo_errore(errore, await lingua_interazione(interaction))}")
                return
        await self._rispondi_card(interaction, await testo_per(interaction, "leveling_impostazioni_salvate"))

    @staticmethod
    async def _rispondi_card(interaction: discord.Interaction, testo: str) -> None:
        if interaction.response.is_done():
            await interaction.followup.send(testo, ephemeral=True)
        else:
            await interaction.response.send_message(testo, ephemeral=True)

    async def _salva_impostazioni(self, interaction: discord.Interaction, campi: dict) -> None:
        if not campi:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_scegli_almeno_un_valore_da"), ephemeral=True
            )
            return
        try:
            await leveling_settings_repo.set_options(interaction.guild.id, **campi)
        except ValueError as errore:
            await interaction.response.send_message(f"❌ {testo_errore(errore, await lingua_interazione(interaction))}", ephemeral=True)
            return
        config = await leveling_settings_repo.get_config(interaction.guild.id)
        await interaction.response.send_message(
            await testo_per(interaction, "leveling_impostazioni_salvate"), embed=_embed_impostazioni(config, await lingua_interazione(interaction)), ephemeral=True
        )

    @comando_di_gruppo(
        "admin-livelli",
        nome="escludi",
        descrizione="Un canale, una categoria o un ruolo non dà XP (rifallo per toglierlo).",
    )
    @app_commands.describe(
        canale="Il canale senza XP (anche vocale o forum). Una categoria vale per tutti i suoi canali",
        ruolo="Il ruolo i cui membri non prendono XP",
    )
    async def impostazioni_escludi(
        self,
        interaction: discord.Interaction,
        canale: discord.abc.GuildChannel | None = None,
        ruolo: discord.Role | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        if (canale is None) == (ruolo is None):
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_scegli_un_canale_oppure_un"), ephemeral=True
            )
            return
        tipo, bersaglio = (
            ("canale_escluso", canale) if canale is not None else ("ruolo_escluso", ruolo)
        )
        config = await leveling_settings_repo.get_config(interaction.guild.id)
        gia = bersaglio.id in (
            config.canali_esclusi if canale is not None else config.ruoli_esclusi
        )
        if gia:
            await leveling_settings_repo.remove_rule(interaction.guild.id, tipo, bersaglio.id)
            testo = await testo_per(interaction, "leveling_escludi_di_nuovo_xp", mention=bersaglio.mention)
        else:
            try:
                await leveling_settings_repo.set_rule(interaction.guild.id, tipo, bersaglio.id)
            except RegolaPiena:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_hai_gia_esclusioni_di_questo", v1=MAX_REGOLE_PER_TIPO), ephemeral=True
                )
                return
            testo = await testo_per(interaction, "leveling_escludi_niente_xp", mention=bersaglio.mention)
        await interaction.response.send_message(testo, ephemeral=True)

    @comando_di_gruppo(
        "admin-livelli",
        nome="moltiplicatore",
        descrizione="XP moltiplicati in un canale o per un ruolo (fattore 1 = toglie la regola).",
    )
    @app_commands.describe(
        fattore="Da 0.1 a 10 (2 = XP doppi); 1 toglie la regola",
        canale="Il canale (anche vocale)",
        ruolo="Il ruolo",
    )
    async def impostazioni_moltiplicatore(
        self,
        interaction: discord.Interaction,
        fattore: app_commands.Range[float, FATTORE_MINIMO, FATTORE_MASSIMO],
        canale: discord.abc.GuildChannel | None = None,
        ruolo: discord.Role | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        if (canale is None) == (ruolo is None):
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_scegli_un_canale_oppure_un"), ephemeral=True
            )
            return
        tipo, bersaglio = (
            ("mult_canale", canale) if canale is not None else ("mult_ruolo", ruolo)
        )
        if fattore == 1:
            await leveling_settings_repo.remove_rule(interaction.guild.id, tipo, bersaglio.id)
            testo = await testo_per(interaction, "leveling_molt_nessuno", mention=bersaglio.mention)
        else:
            try:
                await leveling_settings_repo.set_rule(
                    interaction.guild.id, tipo, bersaglio.id, round(fattore, 2)
                )
            except RegolaPiena:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_hai_gia_moltiplicatori_di_questo", v1=MAX_REGOLE_PER_TIPO),
                    ephemeral=True,
                )
                return
            testo = await testo_per(interaction, "leveling_molt_impostato", fattore=f"{fattore:g}", mention=bersaglio.mention)
        await interaction.response.send_message(testo, ephemeral=True)

    async def _avvia_giveaway(
        self,
        interaction: discord.Interaction,
        *,
        prize: str,
        durata_minuti: int,
        winners: int,
        min_level: int,
        required_role_id: int | None,
        min_messaggi: int,
        bypass_role_id: int | None,
        bonus_role_id: int | None,
        ingressi_extra: int,
        inizia_tra: int | None,
        ruolo_escluso_id: int | None = None,
        ruolo_premio: discord.Role | None = None,
        immagine: discord.Attachment | None = None,
        immagine_id: int | None = None,
    ) -> None:
        """Crea il giveaway (subito o programmato) e risponde. Condiviso dal comando giveaway e dai modelli."""
        guild = interaction.guild
        if ruolo_premio is not None:
            chiave = motivo_ruolo_non_assegnabile(
                posizione_ruolo=ruolo_premio.position, gestito=ruolo_premio.managed,
                di_base=ruolo_premio.is_default(), posizione_bot=guild.me.top_role.position,
                bot_puo_gestire_ruoli=guild.me.guild_permissions.manage_roles,
            )
            if chiave is not None:
                await interaction.response.send_message(await testo_per(interaction, chiave), ephemeral=True)
                return
            motivo_attore = motivo_ruolo_per_attore(guild, ruolo_premio, interaction.user, await lingua_interazione(interaction))
            if motivo_attore is not None:
                await interaction.response.send_message(motivo_attore, ephemeral=True)
                return
        if ingressi_extra > 0 and bonus_role_id is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_gli_ingressi_extra_servono_un"), ephemeral=True
            )
            return
        programmato = inizia_tra is not None
        if programmato:
            motivo = motivo_se_il_bot_non_puo(
                interaction.channel, guild.me, PERMESSI_DI_SCRITTURA, await lingua_interazione(interaction)
            )
            if motivo is not None:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_non_posso_far_partire_qui", motivo=motivo), ephemeral=True
                )
                return
        if immagine is not None:  # lavoro lento: prima si risponde «un momento», poi si annuncia nel canale
            await interaction.response.defer(ephemeral=True)
            immagine_id, errore = await conserva_allegato(immagine, guild.id)
            if errore:
                await interaction.followup.send(await testo_per(interaction, errore), ephemeral=True)
                return
            if not programmato:
                motivo = motivo_se_il_bot_non_puo(interaction.channel, guild.me, PERMESSI_DI_SCRITTURA, await lingua_interazione(interaction))
                if motivo is not None:
                    await interaction.followup.send(await testo_per(interaction, "leveling_non_posso_far_partire_qui", motivo=motivo), ephemeral=True)
                    return
        adesso = datetime.now(timezone.utc)
        inizio = adesso + timedelta(minutes=inizia_tra) if programmato else adesso
        scadenza = inizio + timedelta(minutes=durata_minuti)

        giveaway_id = await giveaway_repo.create_giveaway(
            guild.id, interaction.channel.id, prize, winners, min_level,
            required_role_id, scadenza, interaction.user.id,
            min_messages=min_messaggi, bypass_role_id=bypass_role_id,
            bonus_role_id=bonus_role_id, bonus_entries=ingressi_extra,
            starts_at=inizio if programmato else None,
            duration_seconds=durata_minuti * 60 if programmato else None,
            ruolo_escluso=ruolo_escluso_id, ruolo_premio=ruolo_premio.id if ruolo_premio else None,
            immagine_id=immagine_id,
        )
        if programmato:
            await _rispondi(
                interaction,
                await testo_per(interaction, "leveling_giveaway_programmato_parte_in_questo", v1=int(inizio.timestamp()), durata_minuti=durata_minuti),
            )
            return

        opzioni = await giveaway_repo.get_opzioni(guild.id)
        lingua = await lingua_risposta(guild.id, pubblica=True)
        embed = embed_annuncio(await giveaway_repo.get_giveaway(giveaway_id), opzioni, lingua)
        view = self.GiveawayEnterView(giveaway_id, opzioni, lingua)
        if immagine_id is not None:  # la risposta è già data (effimera): l'annuncio va nel canale, con l'immagine allegata
            try:
                messaggio = await interaction.channel.send(
                    embed=embed, view=view, file=await file_annuncio(immagine_id)
                )
            except discord.HTTPException:
                await giveaway_repo.mark_ended(giveaway_id)  # senza annuncio nessuno può partecipare
                await interaction.followup.send(await testo_per(interaction, "giveaway_annuncio_non_inviato"), ephemeral=True)
                return
            await giveaway_repo.set_message_id(giveaway_id, messaggio.id)
            await interaction.followup.send(await testo_per(interaction, "giveaway_annuncio_inviato"), ephemeral=True)
            return
        await interaction.response.send_message(embed=embed, view=view)
        messaggio = await interaction.original_response()
        await giveaway_repo.set_message_id(giveaway_id, messaggio.id)

    @comando_di_gruppo(
        "admin-giveaway",
        nome="avvia",
        descrizione="Avvia un giveaway.",
    )
    @app_commands.describe(
        prize="Cosa si vince",
        duration_minutes="Durata in minuti",
        winners="Numero di vincitori (default 1)",
        min_level="Livello minimo richiesto (facoltativo)",
        required_role="Ruolo richiesto per partecipare (facoltativo)",
        min_messaggi="Messaggi da scrivere dopo la partenza (facoltativo)",
        ruolo_bypass="Chi ha questo ruolo salta i requisiti",
        ruolo_extra="Ruolo con più ingressi",
        ingressi_extra="Ingressi in più per il ruolo extra",
        inizia_tra="Parte tra tanti minuti (facoltativo)",
        ruolo_escluso="Chi ha questo ruolo non può partecipare",
        ruolo_premio="Ruolo dato ai vincitori",
        immagine="Immagine dell'annuncio (facoltativa)",
    )
    async def giveaway(
        self,
        interaction: discord.Interaction,
        prize: app_commands.Range[str, 1, MAX_PREMIO_GIVEAWAY],
        duration_minutes: app_commands.Range[int, 1, 43200],
        winners: app_commands.Range[int, 1, 50] = 1,
        min_level: app_commands.Range[int, 0, 1000] = 0,
        required_role: discord.Role | None = None,
        min_messaggi: app_commands.Range[int, 0, MAX_MESSAGGI_RICHIESTI] = 0,
        ruolo_bypass: discord.Role | None = None,
        ruolo_extra: discord.Role | None = None,
        ingressi_extra: app_commands.Range[int, 0, MAX_INGRESSI_EXTRA] = 0,
        inizia_tra: app_commands.Range[int, 1, 43200] | None = None,
        ruolo_escluso: discord.Role | None = None,
        ruolo_premio: discord.Role | None = None,
        immagine: discord.Attachment | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        if interaction.guild is None or interaction.channel is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return
        if immagine is not None:
            errore = motivo_immagine_non_valida(immagine.content_type, immagine.width, immagine.height, immagine.size)
            if errore:
                await interaction.response.send_message(await testo_per(interaction, errore), ephemeral=True)
                return
        await self._avvia_giveaway(
            interaction, prize=prize, durata_minuti=duration_minutes, winners=winners,
            min_level=min_level, required_role_id=required_role.id if required_role else None,
            min_messaggi=min_messaggi, bypass_role_id=ruolo_bypass.id if ruolo_bypass else None,
            bonus_role_id=ruolo_extra.id if ruolo_extra else None,
            ingressi_extra=ingressi_extra, inizia_tra=inizia_tra,
            ruolo_escluso_id=ruolo_escluso.id if ruolo_escluso else None, ruolo_premio=ruolo_premio,
            immagine=immagine,
        )

    @comando_di_gruppo(
        "admin-giveaway",
        nome="modello",
        descrizione="Modelli di giveaway: salva, elenca, elimina, avvia.",
    )
    @app_commands.describe(
        azione="Cosa fare",
        nome="Nome del modello",
        premio="Cosa si vince",
        vincitori="Numero di vincitori",
        durata_minuti="Durata in minuti",
        min_livello="Livello minimo",
        ruolo_richiesto="Ruolo richiesto",
        min_messaggi="Messaggi richiesti dopo la partenza",
        ruolo_bypass="Ruolo che salta i requisiti",
        ruolo_extra="Ruolo con più ingressi",
        ingressi_extra="Ingressi in più per il ruolo extra",
        inizia_tra="Parte tra tanti minuti (solo avvia)",
        ruolo_escluso="Chi ha questo ruolo non può partecipare",
        ruolo_premio="Ruolo dato ai vincitori",
        immagine="Immagine dell'annuncio (facoltativa)",
    )
    @app_commands.choices(azione=_SCELTE_AZIONE_MODELLO)
    async def giveaway_modello(
        self,
        interaction: discord.Interaction,
        azione: app_commands.Choice[str],
        nome: app_commands.Range[str, 1, 32] | None = None,
        premio: app_commands.Range[str, 1, MAX_PREMIO_GIVEAWAY] | None = None,
        vincitori: app_commands.Range[int, 1, 50] | None = None,
        durata_minuti: app_commands.Range[int, 1, 43200] | None = None,
        min_livello: app_commands.Range[int, 0, 1000] | None = None,
        ruolo_richiesto: discord.Role | None = None,
        min_messaggi: app_commands.Range[int, 0, MAX_MESSAGGI_RICHIESTI] | None = None,
        ruolo_bypass: discord.Role | None = None,
        ruolo_extra: discord.Role | None = None,
        ingressi_extra: app_commands.Range[int, 0, MAX_INGRESSI_EXTRA] | None = None,
        inizia_tra: app_commands.Range[int, 1, 43200] | None = None,
        ruolo_escluso: discord.Role | None = None,
        ruolo_premio: discord.Role | None = None,
        immagine: discord.Attachment | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        if interaction.guild is None or interaction.channel is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return
        guild_id = interaction.guild.id
        cosa = azione.value

        if cosa == "elenco":
            modelli = await giveaway_repo.list_templates(guild_id)
            if not modelli:
                await interaction.response.send_message(await testo_per(interaction, "leveling_nessun_modello_salvato"), ephemeral=True)
                return
            lingua = await lingua_interazione(interaction)
            righe = [
                taglia(t("leveling_giveaway_modello_riga", lingua, nome=m.name, premio=m.prize, vincitori=m.winners_count, minuti=m.duration_minutes), 76)
                for m in modelli
            ]
            await interaction.response.send_message(elenco_entro_2000(righe, lingua), ephemeral=True)
            return

        if nome is None:
            await interaction.response.send_message(await testo_per(interaction, "leveling_indica_il_nome_del_modello"), ephemeral=True)
            return

        if cosa == "elimina":
            tolto = await giveaway_repo.delete_template(guild_id, nome)
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_modello_eliminato") if tolto else await testo_per(interaction, "leveling_questo_modello_non_esiste"), ephemeral=True
            )
            return

        if cosa == "salva":
            if premio is None or durata_minuti is None:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_per_salvare_servono_almeno_il"), ephemeral=True
                )
                return
            if ingressi_extra and ruolo_extra is None:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_gli_ingressi_extra_servono_un"), ephemeral=True
                )
                return
            if immagine is not None:
                errore = motivo_immagine_non_valida(immagine.content_type, immagine.width, immagine.height, immagine.size)
                if errore:
                    await interaction.response.send_message(await testo_per(interaction, errore), ephemeral=True)
                    return
            if ruolo_premio is not None:
                chiave = motivo_ruolo_non_assegnabile(
                    posizione_ruolo=ruolo_premio.position, gestito=ruolo_premio.managed,
                    di_base=ruolo_premio.is_default(), posizione_bot=interaction.guild.me.top_role.position,
                    bot_puo_gestire_ruoli=interaction.guild.me.guild_permissions.manage_roles,
                )
                if chiave is not None:
                    await interaction.response.send_message(await testo_per(interaction, chiave), ephemeral=True)
                    return
                motivo_attore = motivo_ruolo_per_attore(
                    interaction.guild, ruolo_premio, interaction.user, await lingua_interazione(interaction)
                )
                if motivo_attore is not None:
                    await interaction.response.send_message(motivo_attore, ephemeral=True)
                    return
            immagine_id = None
            if immagine is not None:
                await interaction.response.defer(ephemeral=True)
                immagine_id, errore = await conserva_allegato(immagine, guild_id)
                if errore:
                    await _rispondi(interaction, await testo_per(interaction, errore))
                    return
            try:
                await giveaway_repo.save_template(
                    guild_id, nome, prize=premio, winners_count=vincitori or 1,
                    duration_minutes=durata_minuti, min_level=min_livello or 0,
                    required_role_id=ruolo_richiesto.id if ruolo_richiesto else None,
                    min_messages=min_messaggi or 0,
                    bypass_role_id=ruolo_bypass.id if ruolo_bypass else None,
                    bonus_role_id=ruolo_extra.id if ruolo_extra else None,
                    bonus_entries=ingressi_extra or 0,
                    ruolo_escluso=ruolo_escluso.id if ruolo_escluso else None,
                    ruolo_premio=ruolo_premio.id if ruolo_premio else None,
                    immagine_id=immagine_id,
                )
            except ModelloPieno:
                await _rispondi(interaction, await testo_per(interaction, "leveling_ci_sono_gia_modelli_eliminane"))
                return
            await _rispondi(interaction, await testo_per(interaction, "leveling_modello_salvato", nome=nome))
            return

        modello = await giveaway_repo.get_template(guild_id, nome)  # cosa == "avvia"
        if modello is None:
            await interaction.response.send_message(await testo_per(interaction, "leveling_questo_modello_non_esiste"), ephemeral=True)
            return
        await self._avvia_giveaway(
            interaction, prize=modello.prize, durata_minuti=modello.duration_minutes,
            winners=modello.winners_count, min_level=modello.min_level,
            required_role_id=modello.required_role_id, min_messaggi=modello.min_messages,
            bypass_role_id=modello.bypass_role_id, bonus_role_id=modello.bonus_role_id,
            ingressi_extra=modello.bonus_entries, inizia_tra=inizia_tra,
            ruolo_escluso_id=modello.ruolo_escluso,
            ruolo_premio=interaction.guild.get_role(modello.ruolo_premio) if modello.ruolo_premio else None,
            immagine_id=modello.immagine_id,
        )

    @comando_di_gruppo(
        "admin-giveaway",
        nome="programmati",
        descrizione="Giveaway programmati: elenca (anche quelli in errore) o annulla.",
    )
    @app_commands.describe(azione="Cosa fare", numero="Numero del giveaway (solo annulla)")
    @app_commands.choices(azione=_SCELTE_AZIONE_PROGRAMMATI)
    async def giveaway_programmati(
        self,
        interaction: discord.Interaction,
        azione: app_commands.Choice[str],
        numero: app_commands.Range[int, 1, 2_147_483_647] | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        if interaction.guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return
        guild_id = interaction.guild.id
        if azione.value == "annulla":
            if numero is None:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_indica_il_numero_del_giveaway"),
                    ephemeral=True,
                )
                return
            tolto = await giveaway_repo.cancel_scheduled(guild_id, numero)
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_giveaway_annullato", numero=numero) if tolto
                else await testo_per(interaction, "leveling_nessun_giveaway_programmato_con_questo"),
                ephemeral=True,
            )
            return
        programmati = await giveaway_repo.list_scheduled(guild_id)
        if not programmati:
            await interaction.response.send_message(await testo_per(interaction, "leveling_nessun_giveaway_programmato"), ephemeral=True)
            return
        lingua = await lingua_interazione(interaction)
        righe = []
        for g in programmati:
            quando = f"<t:{int(g.starts_at.timestamp())}:R>" if g.starts_at else "?"
            stato = t("leveling_giveaway_non_partito", lingua, errore=g.errore) if g.errore else ""
            righe.append(taglia(f"• **{g.id}** — {g.prize} in <#{g.channel_id}> {quando}{stato}", 160))
        await interaction.response.send_message(
            elenco_entro_2000(righe, lingua),
            ephemeral=True,
            allowed_mentions=discord.AllowedMentions.none(),
        )


async def setup(bot: commands.Bot) -> None:
    registry.register(
        PremiumModule(
            name=MODULE_LEVELING,
            display_name="Livelli & Economia",
            category="leveling",
            description="XP, livelli, daily/work/pay, classifiche mensili e all-time.",
            premium_capable=False,
        )
    )
    registry.register(
        PremiumModule(
            name=economia_autolavoro.MODULO_AUTOLAVORO,
            display_name="Lavoro automatico",
            category="leveling",
            description="Il lavoro di `/monete work` si fa da solo ogni 4 ore per chi lo accende.",
        )
    )
    # Gli inviti in gilda devono funzionare anche dopo un riavvio.
    bot.add_dynamic_items(BottoneInvitoClan)
    await bot.add_cog(LevelingCog(bot))
