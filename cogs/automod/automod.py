"""
cogs/automod/automod.py
==========================
Ponte tra la configurazione salvata (core/repositories/automod_repo.py)
e le regole AutoMod native di Discord (core/automod_sync.py per la
logica di decisione). Modulo SEMPRE GRATUITO (MODULE_AUTOMOD), come
da schema — "Filtri base" è [Free].

Ogni comando che cambia la configurazione richiama subito
`_sync_guild()`: l'esperienza voluta è "plug and play" — l'admin
aggiunge una parola e la regola Discord viene aggiornata all'istante,
senza un comando /admin-automod sync separato da ricordarsi di lanciare.

Questo file contiene ANCHE i filtri AutoMod avanzati lato bot
(SPEC.md §6.3-§6.14: anti-link, anti-spam, anti-caps, anti-zalgo,
anti-mass-mention, eccezioni per canale/ruolo, azioni configurabili,
log) — stesso modulo/stesso cog dei filtri base sopra, non uno
separato: sono entrambi "AutoMod", solo con motore diverso (native
Discord vs. `on_message` nel bot), e vivono sotto lo stesso comando
`/admin-automod`.

I filtri lato bot controllano anche i messaggi MODIFICATI (`on_message_edit`,
AMD-021): la modifica non conta come messaggio in più per l'anti-spam, e un
messaggio modificato più volte vale un solo warn per violazione.
Il blocco del phishing (NF-31, `/admin-automod-filtri phishing`) usa la lista di
core/phishing_list_fetcher.py: cancella il messaggio e mette in timeout.
Due categorie hanno un interruttore proprio (SIC-042): accorciatori di link
e inviti a server per adulti (il server dell'invito lo chiede a Discord).
Filtri in più: messaggi ripetuti, troppo corti, link e menzioni contati nel
tempo (AMD-001/004/006/007, `/admin-automod-filtri messaggi`), testo di embed (solo
per i filtri dei link, anche quando l'anteprima arriva con una modifica) e
inoltri (AMD-019/020) e tipi di file vietati (AMD-022, `/admin-automod-filtri
contenuto`), canali solo media o senza allegati (AMD-023/024, `/admin-automod
filtri canale-media`; sticker e inoltri con immagine valgono come media), azione kick (AMD-041),
parole vietate con varianti (AMD-014, core/automod_parole_logic.py: cancella e conta nella scala;
anche la parola divisa in piu' messaggi brevi di fila, che vengono cancellati tutti),
parole sospette (cognomi) giudicate dall'AI con richiami e timeout (D35, core/automod_odio_azioni.py).
Regole native: parole con gli asterischi del modo (AMD-013), inviti da lasciar
passare e quelli del server nelle eccezioni (AMD-026/027). Violazioni di un
utente a pagine e una sola da togliere (AMD-062/065). Calore delle regole (AMD-068/069/072) e soglia
per canale delle regole personali, con quiete dopo lo scatto (AMD-008).
Funzioni coperte: SPEC §6 (M 2.1-2.7, D35, AMD-001, 004, 006, 007, 008, 013, 014, 019–027, 041, 062, 065, 068, 069, 072), §23 (NF-31, SIC-042)
"""

from __future__ import annotations

import asyncio
import logging
import re
import time
from collections import OrderedDict
from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands

from core.command_groups import CogConGruppi, comando_di_gruppo
from core import bot_roles
from core import channel_router as router
from core.moderazione_traduci import traducibile
from core.i18n import lingua_interazione, lingua_risposta, t, testo_per
from core.phishing_list_fetcher import lista_phishing
from core.phishing_azione_logic import SCELTE as SCELTE_PHISHING_EXTRA, aggiungi_extra, motivo_extra
from core.phishing_logic import CATEGORIE_SITI, codici_invito, server_per_adulti
from core.repositories.output_channel_repo import output_channel_repo

from core.automod_sync import (
    MAX_KEYWORD_LENGTH,
    MAX_KEYWORD_RULES,
    DesiredRule,
    ExistingRule,
    SyncAction,
    SyncActionType,
    compute_sync_plan,
)
from core.automod_native_logic import (
    MAX_CODICI_INVITO,
    codice_da_testo,
    codici_ammessi,
    codici_da_voci,
    parola_con_modo,
    voci_per_codici,
)
from core.automod_advanced_logic import (
    AntiLinkConfig,
    AutomodAdvancedConfig,
    CapsFilterConfig,
    MAX_DOMINI_LISTA,
    MessageSignals,
    RateFilterConfig,
    ThresholdFilterConfig,
    VIOLATION_ANTI_LINK,
    VIOLATION_ATTACHMENT_SPAM,
    VIOLATION_CAPS,
    VIOLATION_MASS_MENTION,
    VIOLATION_SPAM_EMOJI,
    VIOLATION_SPAM_MESSAGES,
    VIOLATION_SPAM_STICKER,
    VIOLATION_ZALGO,
    VIOLATION_PHISHING,
    VIOLATION_A_CAPO,
    VIOLATION_LUNGHEZZA,
    VIOLATION_SPOILER,
    VIOLATION_ACCORCIATORI,
    VIOLATION_LINK_PERICOLOSI,
    VIOLATION_SITI_PERICOLOSI,
    VIOLATION_INVITI_ADULTI,
    VIOLATION_RIPETUTI,
    VIOLATION_CORTO,
    VIOLATION_LINK_TEMPO,
    VIOLATION_MENZIONI_TEMPO,
    VIOLATION_ESTENSIONI,
    VIOLATION_SOLO_MEDIA,
    VIOLATION_SENZA_ALLEGATI,
    MAX_ESTENSIONI,
    extract_domains,
    pulisci_estensioni,
    AZIONI_DI_PARTENZA,
    AZIONI_DI_PARTENZA_GENERALI,
    evaluate_message_violations,
    normalize_domain,
)
from core import automod_contesto as contesto_regole, automod_regole_service as regole_service
from core import automod_liste_service as liste_service
from core.automod_decisioni import BottoneDecisione
from core.automod_innesco_logic import innesco_scatta, parametri_soglia_canale
from core import automod_azioni as azioni_motore, automod_contatori as contatori
from core.scheduler import scheduler
from core import automod_emergenza as emergenza_logic
from core import automod_avviso
from core.automod_azioni import Bersaglio, e_protetto, esegui_azioni, registra_messaggio
from core.automod_regole_logic import azioni_dai_nomi_vecchi, condizioni_ok
from core.automod_parole_logic import MessaggiBrevi
from core.automod_parole_opzioni import VIOLATION_PAROLE_VIETATE, filtro_sospette, trova_nel_testo
from core.automod_rate_tracker import rate_tracker
from core.bounded_cache import BoundedCache
from core import automod_calore_logic as calore_logic
from core.repositories.automod_repo import automod_repo
from core.repositories.automod_advanced_repo import (
    AutomodAdvancedSettings,
    VALID_ACTIONS,
    automod_advanced_repo,
)
from core.repositories.moderation_repo import moderation_repo
from core.database import db
from core.automod_odio_azioni import controlla_sospetta
from core.invio_file import invia_file_su_interazione
from core.premium import PremiumModule, registry
from cogs.moderation._shared import ensure_module_enabled, post_to_mod_log, try_dm

logger = logging.getLogger("iyokai.automod")

MODULE_AUTOMOD = "automod"

# Oltre questa lunghezza /admin-automod parole list manda l'elenco come file
# (un messaggio Discord tiene 2000 caratteri).
MAX_ELENCO_IN_CHAT = 1900
VIOLAZIONI_PER_PAGINA = 10
PAUSA_SYNC_INVITI = 3  # secondi: raggruppa gli inviti creati o tolti insieme

# Discord accetta al massimo 60 caratteri per parola in una regola
# AutoMod: una parola più lunga farebbe fallire ogni sincronizzazione.
MAX_LUNGHEZZA_PAROLA = MAX_KEYWORD_LENGTH

# Un nome di dominio è lungo al massimo 253 caratteri.
MAX_LUNGHEZZA_DOMINIO = 253

# Finestra massima (in secondi) dei filtri anti-spam: il contatore in
# memoria tiene un valore per ogni evento dentro la finestra.
MAX_FINESTRA_SECONDI = 300

# AMD-006/007: link e menzioni contati al massimo per questo numero in un messaggio
# (la coda in memoria di ogni utente non cresce oltre il tetto per messaggio).
MAX_EVENTI_PER_MESSAGGIO = 50

# AMD-023/024: canali solo media e canali senza allegati, per tipo.
MAX_CANALI_MEDIA = 25

# Regex di riconoscimento emoji per §6.5 (anti-spam emoji): emoji
# custom di Discord (`<a?:nome:id>`) + un intervallo unicode ampio
# che copre la stragrande maggioranza delle emoji standard. Non usa
# la libreria `emoji` (non una dipendenza del progetto): un
# sotto-conteggio occasionale su emoji unicode rare è accettabile,
# le custom (le più usate per lo spam vero, tipo emoji server-specific
# ripetute) sono coperte al 100%.
_CUSTOM_EMOJI_RE = re.compile(r"<a?:\w+:\d+>")
_UNICODE_EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF]"
)

_VIOLATION_LABELS = {
    VIOLATION_ANTI_LINK: "Anti-Link",
    VIOLATION_SPAM_MESSAGES: "Anti-Spam Messaggi",
    VIOLATION_SPAM_EMOJI: "Anti-Spam Emoji",
    VIOLATION_SPAM_STICKER: "Anti-Spam Sticker",
    VIOLATION_CAPS: "Anti-Caps",
    VIOLATION_ZALGO: "Anti-Zalgo",
    VIOLATION_MASS_MENTION: "Anti-Mass-Mention",
    VIOLATION_ATTACHMENT_SPAM: "Anti-Attachment-Spam",
    VIOLATION_PHISHING: "Anti-Phishing",
    VIOLATION_A_CAPO: "Troppi a-capo",
    VIOLATION_LUNGHEZZA: "Messaggio troppo lungo",
    VIOLATION_SPOILER: "Troppi spoiler",
    VIOLATION_ACCORCIATORI: "Accorciatori di link",
    VIOLATION_SITI_PERICOLOSI: "Siti pericolosi",
    VIOLATION_LINK_PERICOLOSI: "Link pericolosi",
    VIOLATION_INVITI_ADULTI: "Inviti a server per adulti",
    VIOLATION_RIPETUTI: "Messaggi ripetuti",
    VIOLATION_CORTO: "Messaggio troppo corto",
    VIOLATION_LINK_TEMPO: "Troppi link nel tempo",
    VIOLATION_MENZIONI_TEMPO: "Troppe menzioni nel tempo",
    VIOLATION_ESTENSIONI: "Tipo di file vietato",
    VIOLATION_SOLO_MEDIA: "Canale solo media",
    VIOLATION_SENZA_ALLEGATI: "Canale senza allegati",
    VIOLATION_PAROLE_VIETATE: "Parole vietate",
}

# AMD-001: ultimo testo e quante volte di fila, per (server, utente). Tetto in memoria.
MAX_TESTI_IN_MEMORIA = 20_000
_ultimi_testi: "OrderedDict[tuple[int, int], tuple[str, int]]" = OrderedDict()


def _conta_ripetuti(guild_id: int, user_id: int, testo: str) -> int:
    """Quante volte di fila (questa compresa) l'utente ha mandato lo stesso testo."""
    chiave = (guild_id, user_id)
    pulito = " ".join(testo.lower().split())
    if not pulito:
        _ultimi_testi.pop(chiave, None)
        return 1
    prima, volte = _ultimi_testi.get(chiave, ("", 0))
    volte = volte + 1 if prima == pulito else 1
    _ultimi_testi[chiave] = (pulito, volte)
    _ultimi_testi.move_to_end(chiave)
    while len(_ultimi_testi) > MAX_TESTI_IN_MEMORIA:
        _ultimi_testi.popitem(last=False)
    return volte


def _testo_embed(embeds) -> str:
    """Titolo, descrizione e campi degli embed, uniti (AMD-019)."""
    pezzi = []
    for embed in embeds or []:
        pezzi += [embed.title or "", embed.description or ""]
        pezzi += [f"{campo.name} {campo.value}" for campo in embed.fields]
    return "\n".join(p for p in pezzi if p)


def _testo_da_controllare(message: discord.Message, config: AutomodAdvancedConfig) -> tuple[str, str]:
    """
    (testo, testo degli embed). Il testo comprende gli inoltri (AMD-020) se
    scelti; gli embed (AMD-019) restano a parte: valgono solo per i link.
    """
    pezzi = [message.content or ""]
    embed = [_testo_embed(message.embeds)] if config.controlla_embed else []
    if config.controlla_inoltrati:
        for snap in getattr(message, "message_snapshots", None) or []:
            pezzi.append(getattr(snap, "content", "") or "")
            if config.controlla_embed:
                embed.append(_testo_embed(getattr(snap, "embeds", None)))
    return "\n".join(p for p in pezzi if p), "\n".join(p for p in embed if p)


def _media_inoltrati(message: discord.Message) -> int:
    """Allegati ed embed dentro gli inoltri: un'immagine inoltrata conta come media (AMD-023)."""
    return sum(
        len(getattr(snap, "attachments", None) or []) + len(getattr(snap, "embeds", None) or [])
        for snap in getattr(message, "message_snapshots", None) or []
    )

# Le violazioni della famiglia phishing: canale di log suo e link non cliccabile.
# Azioni che gia' parlano all'utente (DM, warn, espulsione, avviso nel canale): l'avviso della cancellazione si salta (D110).
_AZIONI_CHE_AVVISANO = frozenset({"dm", "warn", "kick", "ban", "ban_tempo", "avviso_canale"})
_VIOLAZIONI_PHISHING = frozenset({VIOLATION_PHISHING, VIOLATION_ACCORCIATORI, VIOLATION_INVITI_ADULTI, VIOLATION_SITI_PERICOLOSI, VIOLATION_LINK_PERICOLOSI})
# AMD-019: le sole violazioni che il testo di un embed può far scattare.
_VIOLAZIONI_LINK = frozenset({VIOLATION_ANTI_LINK, VIOLATION_PHISHING, VIOLATION_ACCORCIATORI, VIOLATION_SITI_PERICOLOSI, VIOLATION_LINK_PERICOLOSI})

# SIC-042: esito degli inviti gia' chiesti a Discord (codice -> per adulti?). Tetto in memoria.
MAX_INVITI_IN_MEMORIA = 2000
_inviti_adulti: "OrderedDict[str, bool]" = OrderedDict()


async def _invito_per_adulti(bot, codice: str, guild_id: int) -> bool:
    """Chiede a Discord il server dell'invito (una volta per codice). Invito non valido o del server stesso: no."""
    if codice in _inviti_adulti:
        _inviti_adulti.move_to_end(codice)
        return _inviti_adulti[codice]
    try:
        invito = await bot.fetch_invite(codice, with_counts=False)
    except (discord.NotFound, discord.Forbidden):
        esito = False
    except discord.HTTPException:
        return False  # errore passeggero: non si ricorda
    else:
        server = getattr(invito, "guild", None)
        esito = (
            server is not None
            and getattr(server, "id", None) != guild_id
            and server_per_adulti(getattr(getattr(server, "nsfw_level", None), "name", ""), getattr(server, "name", ""))
        )
    _inviti_adulti[codice] = esito
    while len(_inviti_adulti) > MAX_INVITI_IN_MEMORIA:
        _inviti_adulti.popitem(last=False)
    return esito


def _count_emoji(content: str) -> int:
    return len(_CUSTOM_EMOJI_RE.findall(content)) + len(_UNICODE_EMOJI_RE.findall(content))


def _mention_count(message: discord.Message) -> int:
    # @everyone/@here contano come "molte menzioni insieme" per far
    # scattare comunque anti-mass-mention anche senza un numero
    # esplicito di utenti — scelta per inferenza, nessun dettaglio
    # più fine specificato.
    extra = 999 if message.mention_everyone else 0
    return len(message.mentions) + len(message.role_mentions) + extra


def _finestra(filtro: RateFilterConfig) -> int:
    """La finestra salvata per il filtro, tenuta tra 1 secondo e il massimo."""
    return max(1, min(filtro.window_seconds, MAX_FINESTRA_SECONDI))


def build_message_signals(
    message: discord.Message, config: AutomodAdvancedConfig, conta_nel_tempo: bool = True,
    solo_embed: bool = False,
) -> MessageSignals:
    """
    Estrae dal messaggio REALE tutto quello che serve alla logica
    pura (core/automod_advanced_logic.py) — i conteggi "nel tempo"
    (rate) passano dal tracker in memoria, mai persistiti (vedi
    core/automod_rate_tracker.py). Ogni conteggio usa la finestra in
    secondi salvata dall'admin per quel filtro.

    `solo_embed`: modifica che aggiunge solo embed (anteprima di un link
    arrivata dopo): si guarda solo il testo degli embed.
    """
    now = discord.utils.utcnow()
    guild_id = message.guild.id
    user_id = message.author.id
    testo, testo_embed = _testo_da_controllare(message, config)
    if solo_embed:
        return MessageSignals(content="", testo_embed=testo_embed, channel_id=message.channel.id)
    nomi_allegati = tuple(getattr(a, "filename", "") or "" for a in message.attachments)

    if not conta_nel_tempo:
        # Messaggio modificato (AMD-021): vale per il testo, non ai conteggi
        # nel tempo. Una modifica non è un messaggio in più.
        return MessageSignals(
            content=testo,
            testo_embed=testo_embed,
            media_inoltrati=_media_inoltrati(message),
            mention_count=_mention_count(message),
            emoji_count=_count_emoji(message.content or ""),
            attachment_count=len(message.attachments),
            sticker_count=len(message.stickers),
            recent_message_count=0,
            recent_attachment_count=0,
            recent_sticker_count=0,
            nomi_allegati=nomi_allegati,
            channel_id=message.channel.id,
        )

    recent_messages = rate_tracker.record_and_count(
        guild_id, user_id, "messages", now, window_seconds=_finestra(config.anti_spam_messages)
    )
    recent_attachments = 0
    if message.attachments:
        recent_attachments = rate_tracker.record_and_count(
            guild_id, user_id, "attachments", now,
            window_seconds=_finestra(config.anti_attachment_spam),
        )
    recent_stickers = 0
    if message.stickers:
        recent_stickers = rate_tracker.record_and_count(
            guild_id, user_id, "stickers", now,
            window_seconds=_finestra(config.anti_spam_sticker),
        )

    ripetuti = _conta_ripetuti(guild_id, user_id, message.content or "") if config.max_ripetuti else 1
    recent_links = 0
    if config.link_nel_tempo.enabled:
        for _ in extract_domains(f"{testo}\n{testo_embed}")[:MAX_EVENTI_PER_MESSAGGIO]:  # tetto come per le menzioni
            recent_links = rate_tracker.record_and_count(
                guild_id, user_id, "links", now, window_seconds=_finestra(config.link_nel_tempo)
            )
    menzioni = _mention_count(message)
    recent_mentions = 0
    if config.menzioni_nel_tempo.enabled:
        for _ in range(min(menzioni, MAX_EVENTI_PER_MESSAGGIO)):  # @everyone vale 999: tetto al conteggio
            recent_mentions = rate_tracker.record_and_count(
                guild_id, user_id, "mentions", now, window_seconds=_finestra(config.menzioni_nel_tempo)
            )

    return MessageSignals(
        content=testo,
        testo_embed=testo_embed,
        media_inoltrati=_media_inoltrati(message),
        mention_count=menzioni,
        emoji_count=_count_emoji(message.content or ""),
        attachment_count=len(message.attachments),
        sticker_count=len(message.stickers),
        recent_message_count=recent_messages,
        recent_attachment_count=recent_attachments,
        recent_sticker_count=recent_stickers,
        ripetuti=ripetuti,
        recent_link_count=recent_links,
        recent_mention_count=recent_mentions,
        nomi_allegati=nomi_allegati,
        channel_id=message.channel.id,
    )


def is_member_exempt(member: discord.Member, settings: AutomodAdvancedSettings, channel_id: int) -> bool:
    if channel_id in settings.exempt_channel_ids:
        return True
    if not hasattr(member, "roles"):  # un webhook non ha ruoli
        return False
    ruoli_membro = {role.id for role in member.roles}
    return bool(ruoli_membro & set(settings.exempt_role_ids))


def _is_safe_from_automated_action(member: discord.Member) -> bool:
    """Rete di sicurezza per le sanzioni automatiche: vedi core/automod_azioni.e_protetto."""
    return e_protetto(member)


# Messaggi già avvisati, con tetto: (id messaggio, violazione). Serve a non
# dare un warn a ogni modifica dello stesso messaggio.
def _adesso() -> float:
    return time.monotonic()


# AMD-068/069/072: calore di ogni persona e ora dell'ultimo messaggio di ogni canale (in memoria, con tetto).
termometro = calore_logic.Termometro()
canali_fermi = calore_logic.CanaliFermi()
_ETICHETTA_CALORE = "Calore"
# AMD-008: fine della quiete dopo uno scatto della soglia per canale, (server, canale, regola) -> ora.
_quiete_soglia_canale = BoundedCache(20_000)

_AVVISATI_MAX = 2000
_avvisati: "OrderedDict[tuple[int, str], None]" = OrderedDict()


def _warn_da_dare(message_id: int, violazione: str, modificato: bool) -> bool:
    """
    Registra il warn. Per un messaggio modificato è False se lo stesso
    messaggio ha già avuto un warn per la stessa violazione.
    """
    chiave = (message_id, violazione)
    gia = chiave in _avvisati
    _avvisati[chiave] = None
    _avvisati.move_to_end(chiave)
    while len(_avvisati) > _AVVISATI_MAX:
        _avvisati.popitem(last=False)
    return not (modificato and gia)


async def _esegui_regola(
    message: discord.Message,
    violation: str,
    azioni: tuple,
    modificato: bool = False,
    contatore: str | None = None,
    etichetta: str | None = None,
    canale_log_id: int | None = None,
) -> tuple[str, ...]:
    """
    Esegue le azioni della regola con il motore unico (core/automod_azioni.py). Restituisce i nomi di quelle
    DAVVERO eseguite (per il log); un'azione che non si applica non ferma le altre.
    """
    async def avvisa_staff(testo: str, ruolo_id: int | None) -> None:
        canale = await router.destinazione(message.guild, router.TIPO_AUTOMOD, None)
        if canale is not None:
            menzioni = discord.AllowedMentions(roles=[discord.Object(id=ruolo_id)]) if ruolo_id else discord.AllowedMentions.none()
            await canale.send(testo, allowed_mentions=menzioni)

    lingua = await lingua_risposta(message.guild.id, pubblica=True)
    return await esegui_azioni(
        azioni,
        Bersaglio(
            guild=message.guild,
            membro=message.author if isinstance(message.author, discord.Member) else None,
            messaggio=message,
            canale=message.channel,
            motivo=etichetta or etichetta_violazione(violation, lingua),
            regola_chiave=violation,
            regola_nome=etichetta or etichetta_violazione(violation, lingua),
            contatore=contatore,
            canale_log_id=canale_log_id,
            modificato=modificato,
            warn_consentito=lambda: _warn_da_dare(message.id, violation, modificato),
            avvisa_staff=avvisa_staff,
        ),
    )


def etichetta_violazione(violation: str, lingua: str = "it") -> str:
    """Il nome di una violazione nella lingua richiesta; per una chiave senza testo resta la chiave stessa."""
    chiave = f"amviol_{violation}"
    testo = t(chiave, lingua)
    return violation if testo == chiave else testo


ACTION_TYPE_POSSIBILI = tuple(SCELTE_PHISHING_EXTRA)


def _tipo_caso_extra(scelta: str) -> str:
    """Il tipo del caso è la scelta del server, ma solo se è tra quelle ammesse (test: ogni action_type è dichiarato)."""
    if scelta not in ACTION_TYPE_POSSIBILI:
        raise ValueError(f"azione extra sconosciuta: {scelta!r}")
    return scelta


async def _registra_caso_extra(message: discord.Message, scelta: str, durata_secondi: int) -> None:
    """SIC-041: l'azione in più sul phishing entra tra i casi di moderazione e nel log, con il motivo (massimo 512)."""
    from cogs.moderation._shared import post_to_mod_log
    from core.repositories.moderation_repo import moderation_repo

    motivo = motivo_extra("Sanzione scelta dal server per il filtro phishing.")
    try:
        numero = await moderation_repo.create_case(
            guild_id=message.guild.id, user_id=message.author.id,
            moderator_id=message.guild.me.id if message.guild.me else message.author.id,
            action_type=_tipo_caso_extra(scelta), reason=motivo, duration_seconds=durata_secondi if scelta == "timeout" else None,
            origine="automod",
        )
        lingua = await lingua_risposta(message.guild.id, pubblica=True)
        embed = discord.Embed(
            title=t("amlog_phishing_titolo", lingua, scelta=scelta),
            description=t("amlog_phishing_descr", lingua, numero=numero, motivo=motivo),
            color=discord.Color.red(),
        )
        embed.add_field(name=t("amodio_utente", lingua), value=f"<@{message.author.id}>")
        await post_to_mod_log(message.guild, embed)
    except Exception:
        logger.exception("Caso di moderazione per l'azione in più sul phishing non scritto (server %s).", message.guild.id)


async def _log_violation(
    message: discord.Message,
    violation: str,
    actions_taken: tuple[str, ...],
    settings: AutomodAdvancedSettings,
    regola=None,
) -> None:
    contenuto = (message.content or "")[:200]
    await automod_advanced_repo.log_action(
        message.guild.id, message.author.id, message.channel.id, violation, actions_taken, contenuto,
        regola_id=getattr(regola, "id", None),
        contatore=regola.contatore.nome if regola is not None and regola.contatore else None,
    )

    lingua = await lingua_risposta(message.guild.id, pubblica=True)
    nome_violazione = regola.nome if regola is not None and regola.tipo == "personale" else etichetta_violazione(violation, lingua)
    if violation in _VIOLAZIONI_PHISHING:
        # SIC-043: il phishing ha un canale suo (router, anche forum); senza scelta vale il log dell'AutoMod.
        canale = await router.destinazione(message.guild, router.TIPO_PHISHING, settings.log_channel_id)
    else:
        canale = await router.destinazione(message.guild, router.TIPO_AUTOMOD, settings.log_channel_id)
    if canale is None:
        return

    embed = discord.Embed(
        title=t("amlog_titolo", lingua, nome_violazione=nome_violazione),
        color=discord.Color.orange(),
    )
    embed.add_field(name=t("amodio_utente", lingua), value=f"{message.author.mention} ({message.author.id})", inline=False)
    embed.add_field(name=t("amodio_canale", lingua), value=message.channel.mention, inline=True)
    embed.add_field(name=t("amodio_azioni", lingua), value=", ".join(actions_taken) or t("amodio_nessuna", lingua), inline=True)
    if contenuto:
        # Nel log di phishing il link non deve restare cliccabile.
        valore = f"`{contenuto.replace('`', '')}`" if violation in _VIOLAZIONI_PHISHING else contenuto
        embed.add_field(name=t("amodio_contenuto", lingua), value=valore, inline=False)
    tipo = router.TIPO_PHISHING if violation in _VIOLAZIONI_PHISHING else router.TIPO_AUTOMOD
    await router.invia_a(canale, message.guild, tipo, **await traducibile(message.guild, embed=embed))

# Nomi delle regole che iYokai gestisce, sempre con il prefisso
# convenzionale (vedi core/automod_sync.py) così non vengono mai
# confuse con regole create a mano dall'admin.
RULE_NAME_BADWORDS = "iYokai — Parole Vietate"
RULE_NAME_INVITES = "iYokai — Anti-Invite"

# Pattern regex per riconoscere inviti Discord in ogni loro forma
# comune. Discord AutoMod applica i regex ai messaggi in arrivo.
INVITE_REGEX_PATTERNS = (
    r"discord\.gg/\S+",
    r"discord\.com/invite/\S+",
    r"discordapp\.com/invite/\S+",
)


def _build_desired_rules(
    custom_badwords: tuple[str, ...],
    block_invites: bool,
    last_synced_badwords: tuple[str, ...],
    last_synced_invite_regex: tuple[str, ...],
    inviti_ammessi: tuple[str, ...] = (),
    last_synced_invite_allow: tuple[str, ...] = (),
) -> list[DesiredRule]:
    """
    Costruisce le regole desiderate SEMPRE, anche quando il
    contenuto è vuoto (es. l'admin ha rimosso l'ultima parola): il
    merge a tre vie in core/automod_sync.py deve comunque poter
    valutare se restano parole "dell'admin" da preservare o se la
    regola va eliminata — vedi compute_sync_plan().
    """
    return [
        DesiredRule(
            name=RULE_NAME_BADWORDS,
            keywords=custom_badwords,
            previously_synced_keywords=last_synced_badwords,
        ),
        DesiredRule(
            name=RULE_NAME_INVITES,
            regex_patterns=INVITE_REGEX_PATTERNS if block_invites else (),
            previously_synced_regex=last_synced_invite_regex,
            allow_list=voci_per_codici(inviti_ammessi) if block_invites else (),
            previously_synced_allow=last_synced_invite_allow,
        ),
    ]


AVVISO_TRONCATO = (
    "Attenzione: una o più regole hanno superato il limite di "
    "Discord (1000 parole o 10 pattern regex per regola) e "
    "sono state troncate. Le voci in eccesso non sono state "
    "applicate."
)
AVVISO_TROPPE_REGOLE = (
    f"Questo server ha già {MAX_KEYWORD_RULES} regole AutoMod a parole "
    f"chiave, il massimo di Discord: non posso crearne un'altra. "
    f"Elimina una regola dal pannello di Discord (Impostazioni server → "
    f"AutoMod) e poi usa `/admin-automod sync`."
)


def _regola_esistente(rule: discord.AutoModRule) -> ExistingRule:
    return ExistingRule(
        name=rule.name,
        keywords=tuple(rule.trigger.keyword_filter or ()),
        regex_patterns=tuple(rule.trigger.regex_patterns or ()),
        allow_list=tuple(rule.trigger.allow_list or ()),
    )


def _trigger_completo(action: SyncAction) -> discord.AutoModTrigger:
    """
    Trigger con tutti i campi: Discord sostituisce il trigger intero,
    quindi un campo lasciato fuori (espressioni regolari, lista delle
    eccezioni) verrebbe cancellato.
    """
    return discord.AutoModTrigger(
        type=discord.AutoModRuleTriggerType.keyword,
        keyword_filter=list(action.final_keywords),
        regex_patterns=list(action.final_regex),
        allow_list=list(action.final_allow_list),
    )


async def _sync_guild(guild: discord.Guild) -> str | None:
    """
    Allinea le regole AutoMod di Discord alla configurazione salvata:
    legge le regole, calcola il piano (core/automod_sync.py) ed esegue
    creazioni, modifiche e cancellazioni. Dopo ogni scrittura riuscita
    salva in `automod_last_synced` la parte voluta da iYokai: serve al
    giro dopo per distinguere le nostre parole da quelle dell'admin.

    Restituisce un avviso per l'admin (limite di Discord raggiunto,
    errore di Discord), altrimenti None.
    """
    try:
        rules = await guild.fetch_automod_rules()
    except discord.Forbidden:
        return (
            "Non ho i permessi per leggere/gestire le regole AutoMod "
            "di questo server (serve Manage Server)."
        )
    except discord.HTTPException as errore:
        return f"Discord non mi ha fatto leggere le regole AutoMod: {str(errore)[:200]}"

    # Indicizzato per nome, serve per recuperare l'oggetto AutoModRule
    # vero su cui chiamare .edit()/.delete() quando il piano lo richiede.
    rules_by_name = {rule.name: rule for rule in rules}
    regole_a_parole = sum(
        1 for rule in rules if rule.trigger.type == discord.AutoModRuleTriggerType.keyword
    )

    config = await automod_repo.get_config(guild.id)
    last_synced_badwords, _ = await automod_repo.get_last_synced(guild.id, RULE_NAME_BADWORDS)
    _, last_synced_invite_regex = await automod_repo.get_last_synced(guild.id, RULE_NAME_INVITES)
    last_synced_invite_allow = await automod_repo.get_last_synced_allow(guild.id, RULE_NAME_INVITES)

    # Inviti da lasciar passare: quelli scelti e, se richiesto, quelli del server.
    propri: tuple[str, ...] = ()
    avvisi_inviti: list[str] = []
    if config.block_invites and config.invite_own:
        # L'invito personalizzato (discord.gg/nome) non è in guild.invites().
        personalizzato = getattr(guild, "vanity_url_code", None)
        try:
            propri = tuple(invito.code for invito in await guild.invites())
        except discord.HTTPException:
            # Un errore di Discord non deve togliere le eccezioni di prima:
            # si tengono quelle dell'ultimo sync riuscito.
            propri = codici_da_voci(last_synced_invite_allow)
            avvisi_inviti.append(
                "Non riesco a leggere gli inviti del server (serve Gestire server): "
                "restano le eccezioni dell'ultimo aggiornamento riuscito."
            )
        if isinstance(personalizzato, str) and personalizzato:
            propri = (personalizzato, *propri)
    inviti_ammessi, troppi_inviti = codici_ammessi(config.invite_allowed, propri)
    if troppi_inviti:
        avvisi_inviti.append(
            f"Gli inviti da lasciar passare sono più di {MAX_CODICI_INVITO}: "
            f"quelli in più non sono nelle eccezioni."
        )

    # Una parola oltre il limite farebbe rifiutare a Discord tutta la
    # regola: la si lascia fuori e lo si dice.
    parole_valide = tuple(w for w in config.custom_badwords if len(w) <= MAX_KEYWORD_LENGTH)
    parole_troppo_lunghe = len(config.custom_badwords) - len(parole_valide)

    desired = _build_desired_rules(
        parole_valide,
        config.block_invites,
        last_synced_badwords,
        last_synced_invite_regex,
        inviti_ammessi,
        last_synced_invite_allow,
    )
    plan = compute_sync_plan([_regola_esistente(rule) for rule in rules], desired)

    avvisi: list[str] = list(avvisi_inviti)
    if parole_troppo_lunghe:
        avvisi.append(
            f"{parole_troppo_lunghe} parole superano i {MAX_KEYWORD_LENGTH} caratteri "
            f"ammessi da Discord e non sono state applicate."
        )
    if any(action.truncated for action in plan):
        avvisi.append(AVVISO_TRONCATO)

    for action in plan:
        if action.action == SyncActionType.SKIP:
            continue

        try:
            if action.action == SyncActionType.DELETE:
                existing_rule = rules_by_name.get(action.name)
                if existing_rule is not None:
                    await existing_rule.delete(reason="Nessun contenuto residuo da mantenere")
                    regole_a_parole -= 1
                await automod_repo.clear_last_synced(guild.id, action.name)
                continue

            if action.action == SyncActionType.CREATE:
                if regole_a_parole >= MAX_KEYWORD_RULES:
                    avvisi.append(AVVISO_TROPPE_REGOLE)
                    continue
                await guild.create_automod_rule(
                    name=action.name,
                    event_type=discord.AutoModRuleEventType.message_send,
                    trigger=_trigger_completo(action),
                    actions=[
                        discord.AutoModRuleAction(type=discord.AutoModRuleActionType.block_message)
                    ],
                    enabled=True,
                    reason="Sincronizzazione automatica iYokai AutoMod",
                )
                regole_a_parole += 1
            else:
                await rules_by_name[action.name].edit(
                    trigger=_trigger_completo(action),
                    reason="Sincronizzazione automatica iYokai AutoMod",
                )
        except discord.HTTPException as errore:
            # last_synced resta quello vecchio: al prossimo giro si riprova.
            avvisi.append(
                f"Discord ha rifiutato la regola «{action.name}»: {str(errore)[:200]}"
            )
            continue

        await automod_repo.set_last_synced(
            guild.id, action.name, action.own_keywords, action.own_regex, action.own_allow_list
        )

    return "\n".join(dict.fromkeys(avvisi)) or None


class AutomodCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._sync_inviti_in_attesa: set[int] = set()
        self._brevi = MessaggiBrevi()  # AMD-014: parola divisa in piu' messaggi

    @comando_di_gruppo(
        "admin-automod",
        nome="add",
        descrizione="Aggiunge una parola vietata.",
        sottogruppo=("parole", "Parole vietate."),
    )
    @app_commands.describe(
        word="La parola da vietare (massimo 60 caratteri)",
        modo="Dove vale: parola intera (predefinito), dentro altre parole, a inizio o a fine parola",
    )
    @app_commands.choices(
        modo=[
            app_commands.Choice(name="parola intera", value="intera"),
            app_commands.Choice(name="anche dentro altre parole", value="dentro"),
            app_commands.Choice(name="a inizio parola", value="inizio"),
            app_commands.Choice(name="a fine parola", value="fine"),
        ]
    )
    async def badword_add(
        self,
        interaction: discord.Interaction,
        word: app_commands.Range[str, 1, MAX_LUNGHEZZA_PAROLA],
        modo: app_commands.Choice[str] | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return

        try:
            voce = parola_con_modo(word, modo.value if modo else "intera")
        except ValueError as errore:
            await interaction.response.send_message(str(errore), ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True)
        await automod_repo.add_badword(interaction.guild.id, voce)
        avviso = await _sync_guild(interaction.guild)

        messaggio = f"Parola `{voce}` aggiunta alla lista vietata."
        if avviso:
            messaggio += f"\n⚠️ {avviso}"
        await interaction.followup.send(messaggio, ephemeral=True)

    @comando_di_gruppo(
        "admin-automod",
        nome="remove",
        descrizione="Rimuove una parola vietata.",
        sottogruppo=("parole", "Parole vietate."),
    )
    @app_commands.describe(word="La parola da rimuovere (massimo 60 caratteri)")
    async def badword_remove(
        self,
        interaction: discord.Interaction,
        word: app_commands.Range[str, 1, MAX_LUNGHEZZA_PAROLA],
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return

        await interaction.response.defer(ephemeral=True)
        await automod_repo.remove_badword(interaction.guild.id, word)
        avviso = await _sync_guild(interaction.guild)

        messaggio = (
            f"Parola `{word}` rimossa: la regola AutoMod su Discord è "
            f"stata aggiornata subito. Eventuali parole aggiunte a mano "
            f"dallo staff direttamente dal pannello Discord non vengono "
            f"toccate."
        )
        if avviso:
            messaggio += f"\n⚠️ {avviso}"
        await interaction.followup.send(messaggio, ephemeral=True)

    @comando_di_gruppo(
        "admin-automod",
        nome="list",
        descrizione="Mostra le parole vietate configurate.",
        sottogruppo=("parole", "Parole vietate."),
    )
    async def badword_list(self, interaction: discord.Interaction) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return

        config = await automod_repo.get_config(interaction.guild.id)
        if not config.custom_badwords:
            await interaction.response.send_message(
                await testo_per(interaction, "automod_nessuna_parola_vietata_configurata"), ephemeral=True
            )
            return

        totale = len(config.custom_badwords)
        lista = ", ".join(f"`{w}`" for w in config.custom_badwords)
        testo = f"Parole vietate configurate ({totale}): {lista}"
        if len(testo) <= MAX_ELENCO_IN_CHAT:
            await interaction.response.send_message(testo, ephemeral=True)
            return

        # Un messaggio tiene 2000 caratteri: un elenco lungo va in un file.
        contenuto = "\n".join(config.custom_badwords).encode("utf-8")
        await invia_file_su_interazione(
            interaction,
            contenuto,
            "parole_vietate.txt",
            contenuto=f"Parole vietate configurate ({totale}): l'elenco è lungo, lo trovi nel file allegato.",
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="invites",
        descrizione="Attiva o disattiva il blocco automatico degli inviti Discord.",
    )
    @app_commands.describe(
        enabled="True per bloccare gli inviti, False per consentirli",
        permetti="Un invito da lasciar passare (link o codice)",
        togli="Un invito da non lasciar più passare (link o codice)",
        propri="True per lasciar passare gli inviti di questo server",
    )
    async def invites(
        self,
        interaction: discord.Interaction,
        enabled: bool | None = None,
        permetti: app_commands.Range[str, 2, 100] | None = None,
        togli: app_commands.Range[str, 2, 100] | None = None,
        propri: bool | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        if enabled is None and permetti is None and togli is None and propri is None:
            await interaction.response.send_message(
                await testo_per(interaction, "automod_scegli_almeno_un_opzione_enabled"), ephemeral=True
            )
            return

        guild_id = interaction.guild.id
        config = await automod_repo.get_config(guild_id)
        codici = list(config.invite_allowed)
        errori: list[str] = []
        for testo, aggiungi in ((permetti, True), (togli, False)):
            if testo is None:
                continue
            codice = codice_da_testo(testo)
            if codice is None:
                errori.append(f"`{testo[:50]}` non è un invito Discord.")
            elif aggiungi and codice.lower() not in {c.lower() for c in codici}:
                if len(codici) >= MAX_CODICI_INVITO:
                    errori.append(f"Puoi lasciar passare al massimo {MAX_CODICI_INVITO} inviti.")
                else:
                    codici.append(codice)
            elif not aggiungi:
                codici = [c for c in codici if c.lower() != codice.lower()]
        if errori and enabled is None and propri is None and tuple(codici) == config.invite_allowed:
            await interaction.response.send_message("\n".join(errori), ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True)
        if tuple(codici) != config.invite_allowed:
            await automod_repo.set_invite_allowed(guild_id, tuple(codici))
        if propri is not None:
            await automod_repo.set_invite_own(guild_id, propri)
        if enabled is not None:
            await automod_repo.set_block_invites(guild_id, enabled)
        avviso = await _sync_guild(interaction.guild)

        parti = []
        if enabled is not None:
            parti.append(f"Blocco automatico degli inviti Discord {'attivato' if enabled else 'disattivato'}.")
        if permetti is not None or togli is not None:
            parti.append(
                "Inviti lasciati passare: "
                + (", ".join(f"`{c}`" for c in codici) if codici else "nessuno")
                + "."
            )
        if propri is not None:
            parti.append(
                "Gli inviti di questo server "
                + ("passano." if propri else "non passano più.")
            )
        messaggio = " ".join(parti)
        if errori:
            messaggio += "\n" + "\n".join(errori)
        if avviso:
            messaggio += f"\n⚠️ {avviso}"
        await interaction.followup.send(messaggio, ephemeral=True)

    @comando_di_gruppo(
        "admin-automod",
        nome="sync",
        descrizione="Forza una sincronizzazione manuale delle regole AutoMod.",
    )
    async def sync(self, interaction: discord.Interaction) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return

        await interaction.response.defer(ephemeral=True)
        avviso = await _sync_guild(interaction.guild)
        await interaction.followup.send(avviso or "Sincronizzazione completata.", ephemeral=True)

    # ================================================================
    # Filtri avanzati lato bot (SPEC.md §6.3-§6.10)
    # ================================================================
    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="anti-link-mode",
        descrizione="Imposta la modalità del filtro link.",
    )
    @app_commands.describe(mode="off = spento, whitelist = solo i domini elencati, blacklist = blocca i domini elencati")
    @app_commands.choices(
        mode=[
            app_commands.Choice(name="Disattivato", value="off"),
            app_commands.Choice(name="Whitelist", value="whitelist"),
            app_commands.Choice(name="Blacklist", value="blacklist"),
        ]
    )
    async def anti_link_mode(self, interaction: discord.Interaction, mode: app_commands.Choice[str]) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        nuova = _replace_settings(settings, anti_link=AntiLinkConfig(
            mode=mode.value, whitelist=settings.config.anti_link.whitelist, blacklist=settings.config.anti_link.blacklist,
        ))
        await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(await testo_per(interaction, "automod_modalita_anti_link_impostata_su", name=mode.name), ephemeral=True)

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="anti-link-domain",
        descrizione="Aggiunge o rimuove un dominio dalla whitelist/blacklist link.",
    )
    @app_commands.describe(action="add o remove", lista="whitelist o blacklist", domain="Il dominio, es. esempio.com")
    @app_commands.choices(
        action=[app_commands.Choice(name="Aggiungi", value="add"), app_commands.Choice(name="Rimuovi", value="remove")],
        lista=[app_commands.Choice(name="Whitelist", value="whitelist"), app_commands.Choice(name="Blacklist", value="blacklist")],
    )
    async def anti_link_domain(
        self,
        interaction: discord.Interaction,
        action: app_commands.Choice[str],
        lista: app_commands.Choice[str],
        domain: app_commands.Range[str, 1, MAX_LUNGHEZZA_DOMINIO],
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        # Si salva il solo nome host: "https://www.Evil.com:443/x" e
        # "evil.com" sono la stessa voce.
        dominio = normalize_domain(domain)
        if not dominio:
            await interaction.response.send_message(
                await testo_per(interaction, "automod_non_riconosco_un_dominio_in"),
                ephemeral=True,
            )
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        attuale = settings.config.anti_link.whitelist if lista.value == "whitelist" else settings.config.anti_link.blacklist

        if action.value == "add":
            if dominio not in attuale and len(attuale) >= MAX_DOMINI_LISTA:
                await interaction.response.send_message(
                    await testo_per(interaction, "automod_la_ha_gia_domini_il", v1=lista.name.lower(), v2=MAX_DOMINI_LISTA),
                    ephemeral=True,
                )
                return
            aggiornata = tuple(attuale) if dominio in attuale else tuple(attuale) + (dominio,)
        else:
            aggiornata = tuple(d for d in attuale if d != dominio)

        nuovo_link_config = AntiLinkConfig(
            mode=settings.config.anti_link.mode,
            whitelist=aggiornata if lista.value == "whitelist" else settings.config.anti_link.whitelist,
            blacklist=aggiornata if lista.value == "blacklist" else settings.config.anti_link.blacklist,
        )
        await automod_advanced_repo.save_settings(_replace_settings(settings, anti_link=nuovo_link_config))
        await interaction.response.send_message(
            await testo_per(interaction, "automod_dominio", dominio=dominio, v2=(await testo_per(interaction, "automod_aggiunto")) if action.value == 'add' else (await testo_per(interaction, "automod_rimosso_da")), name=lista.name),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="anti-spam-messages",
        descrizione="Configura l'anti-spam messaggi (troppi messaggi in poco tempo).",
    )
    @app_commands.describe(enabled="Attiva/disattiva", max_messages="Numero massimo consentito", seconds="Finestra in secondi (da 1 a 300)")
    async def anti_spam_messages(
        self,
        interaction: discord.Interaction,
        enabled: bool,
        max_messages: int = 5,
        seconds: app_commands.Range[int, 1, MAX_FINESTRA_SECONDI] = 10,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        nuova = _replace_settings(
            settings,
            anti_spam_messages=RateFilterConfig(enabled=enabled, max_count=max_messages, window_seconds=seconds),
        )
        await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(
            await testo_per(interaction, "automod_anti_spam_messaggi_max_ogni", v1=(await testo_per(interaction, "greetings_attivato")) if enabled else (await testo_per(interaction, "greetings_disattivato")), max_messages=max_messages, seconds=seconds),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="anti-spam-emoji",
        descrizione="Configura l'anti-spam emoji (troppe emoji in un messaggio).",
    )
    @app_commands.describe(enabled="Attiva/disattiva", max_emoji="Numero massimo di emoji per messaggio")
    async def anti_spam_emoji(self, interaction: discord.Interaction, enabled: bool, max_emoji: int = 5) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        nuova = _replace_settings(settings, anti_spam_emoji=ThresholdFilterConfig(enabled=enabled, max_count=max_emoji))
        await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(
            await testo_per(interaction, "automod_anti_spam_emoji_max_per", v1=(await testo_per(interaction, "greetings_attivato")) if enabled else (await testo_per(interaction, "greetings_disattivato")), max_emoji=max_emoji),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="anti-spam-sticker",
        descrizione="Configura l'anti-spam sticker (troppi sticker in poco tempo).",
    )
    @app_commands.describe(enabled="Attiva/disattiva", max_sticker="Numero massimo consentito", seconds="Finestra in secondi (da 1 a 300)")
    async def anti_spam_sticker(
        self,
        interaction: discord.Interaction,
        enabled: bool,
        max_sticker: int = 3,
        seconds: app_commands.Range[int, 1, MAX_FINESTRA_SECONDI] = 30,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        nuova = _replace_settings(
            settings,
            anti_spam_sticker=RateFilterConfig(enabled=enabled, max_count=max_sticker, window_seconds=seconds),
        )
        await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(
            await testo_per(interaction, "automod_anti_spam_sticker_max_ogni", v1=(await testo_per(interaction, "greetings_attivato")) if enabled else (await testo_per(interaction, "greetings_disattivato")), max_sticker=max_sticker, seconds=seconds),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="anti-caps",
        descrizione="Configura l'anti-caps (troppo maiuscolo).",
    )
    @app_commands.describe(enabled="Attiva/disattiva", percent="Percentuale di lettere maiuscole per far scattare il filtro", min_length="Lunghezza minima del messaggio (in lettere) da valutare")
    async def anti_caps(
        self, interaction: discord.Interaction, enabled: bool, percent: int = 70, min_length: int = 10
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        nuova = _replace_settings(
            settings, anti_caps=CapsFilterConfig(enabled=enabled, threshold_percent=percent, min_length=min_length)
        )
        await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(
            await testo_per(interaction, "automod_anti_caps_soglia_min_lettere", v1=(await testo_per(interaction, "greetings_attivato")) if enabled else (await testo_per(interaction, "greetings_disattivato")), percent=percent, min_length=min_length),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="anti-zalgo",
        descrizione="Attiva o disattiva l'anti-zalgo (testo con segni diacritici anomali).",
    )
    @app_commands.describe(enabled="Attiva/disattiva")
    async def anti_zalgo(self, interaction: discord.Interaction, enabled: bool) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        nuova = _replace_settings(settings, anti_zalgo_enabled=enabled)
        await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(await testo_per(interaction, "automod_anti_zalgo", v1=(await testo_per(interaction, "greetings_attivato")) if enabled else (await testo_per(interaction, "greetings_disattivato"))), ephemeral=True)

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="phishing",
        descrizione="Attiva o disattiva il blocco dei link di phishing (finti regali, finti login).",
    )
    @app_commands.describe(
        enabled="Attiva/disattiva",
        canale_log="Canale o forum dove scrivere ogni link bloccato (vuoto: il log dell'AutoMod)",
        accorciatori="Blocca anche gli accorciatori di link (bit.ly, tinyurl...); vuoto: non cambia",
        inviti_adulti="Blocca anche gli inviti a server per adulti; vuoto: non cambia",
        siti="Blocca siti che catturano l'IP, per adulti o malware; «nessuno» li spegne",
        link_pericolosi="Controlla ogni link con liste e servizi di sicurezza; vuoto: non cambia",
        azione_extra="Sanzione in più oltre alla cancellazione (mai sullo staff); vuoto: non cambia",
    )
    @app_commands.choices(siti=[
        app_commands.Choice(name="Nessuno", value="nessuno"),
        app_commands.Choice(name="Cattura dell'IP", value="ip_logger"),
        app_commands.Choice(name="Per adulti", value="adulti"),
        app_commands.Choice(name="Malware", value="malware"),
        app_commands.Choice(name="Tutti", value="tutti"),
    ], link_pericolosi=[
        app_commands.Choice(name="Spento", value="0"),
        app_commands.Choice(name="Solo i pericolosi", value="1"),
        app_commands.Choice(name="Anche i sospetti", value="2"),
    ], azione_extra=[
        app_commands.Choice(name="nessuna", value="nessuna"),
        *(app_commands.Choice(name=n, value=n) for n in SCELTE_PHISHING_EXTRA),
    ])
    async def anti_phishing(
        self,
        interaction: discord.Interaction,
        enabled: bool,
        canale_log: discord.TextChannel | discord.ForumChannel | None = None,
        accorciatori: bool | None = None,
        inviti_adulti: bool | None = None,
        azione_extra: str | None = None,
        siti: app_commands.Choice[str] | None = None,
        link_pericolosi: app_commands.Choice[str] | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        if canale_log is not None:
            await output_channel_repo.imposta(interaction.guild.id, router.TIPO_PHISHING, canale_log.id)
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        cambi = {"anti_phishing_enabled": enabled}
        if accorciatori is not None:
            cambi["phishing_accorciatori"] = accorciatori
        if inviti_adulti is not None:
            cambi["phishing_inviti_adulti"] = inviti_adulti
        if siti is not None:  # AMD-031: una scelta sola per volta; «tutti» le accende tutte, «nessuno» le spegne
            cambi["phishing_siti"] = (
                () if siti.value == "nessuno" else CATEGORIE_SITI if siti.value == "tutti" else (siti.value,)
            )
        if link_pericolosi is not None:  # AMD-030
            cambi["link_pericolosi"] = int(link_pericolosi.value)
        if azione_extra is not None:
            cambi["phishing_azione_extra"] = "" if azione_extra == "nessuna" else azione_extra  # SIC-041
        nuova = _replace_settings(settings, **cambi)
        await automod_advanced_repo.save_settings(nuova)
        if enabled:
            lista_phishing.aggiorna_se_serve()
        c = nuova.config
        lingua = await lingua_interazione(interaction)
        await interaction.response.send_message(
            t(
                "amphi_riepilogo", lingua,
                stato=t("amphi_attivato" if enabled else "amphi_disattivato", lingua),
                accorciatori=t("amphi_bloccati" if c.phishing_accorciatori else "amphi_permessi", lingua),
                adulti=t("amphi_bloccati" if c.phishing_inviti_adulti else "amphi_permessi", lingua),
                siti=", ".join(c.phishing_siti) or t("amphi_permessi", lingua),
                link=t(f"amphi_link_{c.link_pericolosi}", lingua),
                extra=c.phishing_azione_extra or t("amphi_nessuna", lingua),
                canale=t("amphi_canale", lingua, canale=canale_log.mention) if canale_log is not None else "",
            ),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="forma-testo",
        descrizione="Limiti sulla forma del messaggio: a-capo, lunghezza, spoiler (0 = spento).",
    )
    @app_commands.describe(
        max_a_capo="Massimo di righe a capo (muri di testo); 0 = spento",
        max_lunghezza="Massimo di caratteri per messaggio; 0 = spento",
        max_spoiler="Massimo di pezzi ||nascosti||; 0 = spento",
    )
    async def forma_testo(
        self,
        interaction: discord.Interaction,
        max_a_capo: app_commands.Range[int, 0, 200] | None = None,
        max_lunghezza: app_commands.Range[int, 0, 4000] | None = None,
        max_spoiler: app_commands.Range[int, 0, 100] | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        c = settings.config
        nuovi = {
            "max_a_capo": c.max_a_capo if max_a_capo is None else max_a_capo,
            "max_lunghezza": c.max_lunghezza if max_lunghezza is None else max_lunghezza,
            "max_spoiler": c.max_spoiler if max_spoiler is None else max_spoiler,
        }
        await automod_advanced_repo.save_settings(_replace_settings(settings, **nuovi))
        lingua = await lingua_interazione(interaction)
        nomi = {
            "max_a_capo": t("amfil_limite_a_capo", lingua),
            "max_lunghezza": t("amfil_limite_caratteri", lingua),
            "max_spoiler": t("amfil_limite_spoiler", lingua),
        }
        righe = [f"{nomi[k]}: {v if v else t('amfil_spento', lingua)}" for k, v in nuovi.items()]
        await interaction.response.send_message(t("amfil_limiti_salvati", lingua, righe="; ".join(righe)), ephemeral=True)

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="messaggi",
        descrizione="Ripetuti, troppo corti, link e menzioni contati nel tempo (0 = spento).",
    )
    @app_commands.describe(
        max_ripetuti="Stesso testo mandato più di N volte di fila",
        min_caratteri="Messaggi di testo più corti di N caratteri",
        max_link="Più di N link nella finestra",
        finestra_link="Finestra dei link, in secondi",
        max_menzioni="Più di N menzioni nella finestra, su più messaggi",
        finestra_menzioni="Finestra delle menzioni, in secondi",
    )
    async def messaggi(
        self,
        interaction: discord.Interaction,
        max_ripetuti: app_commands.Range[int, 0, 20] | None = None,
        min_caratteri: app_commands.Range[int, 0, 2000] | None = None,
        max_link: app_commands.Range[int, 0, 50] | None = None,
        finestra_link: app_commands.Range[int, 1, MAX_FINESTRA_SECONDI] | None = None,
        max_menzioni: app_commands.Range[int, 0, 100] | None = None,
        finestra_menzioni: app_commands.Range[int, 1, MAX_FINESTRA_SECONDI] | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        c = settings.config
        cambi = {}
        if max_ripetuti is not None:
            cambi["max_ripetuti"] = max_ripetuti
        if min_caratteri is not None:
            cambi["min_caratteri"] = min_caratteri
        if max_link is not None or finestra_link is not None:
            massimo = c.link_nel_tempo.max_count if max_link is None else max_link
            cambi["link_nel_tempo"] = RateFilterConfig(
                enabled=massimo > 0 if max_link is not None else c.link_nel_tempo.enabled,
                max_count=massimo or c.link_nel_tempo.max_count,
                window_seconds=finestra_link or c.link_nel_tempo.window_seconds,
            )
        if max_menzioni is not None or finestra_menzioni is not None:
            massimo = c.menzioni_nel_tempo.max_count if max_menzioni is None else max_menzioni
            cambi["menzioni_nel_tempo"] = RateFilterConfig(
                enabled=massimo > 0 if max_menzioni is not None else c.menzioni_nel_tempo.enabled,
                max_count=massimo or c.menzioni_nel_tempo.max_count,
                window_seconds=finestra_menzioni or c.menzioni_nel_tempo.window_seconds,
            )
        nuova = _replace_settings(settings, **cambi).config
        await automod_advanced_repo.save_settings(_replace_settings(settings, **cambi))
        link = nuova.link_nel_tempo
        menz = nuova.menzioni_nel_tempo
        lingua = await lingua_interazione(interaction)
        spento = t("amfil_spento", lingua)
        await interaction.response.send_message(
            t(
                "amfil_ripetuti", lingua,
                ripetuti=nuova.max_ripetuti or spento, minimo=nuova.min_caratteri or spento,
                link=t("amfil_piu_di", lingua, max=link.max_count, sec=link.window_seconds) if link.enabled else spento,
                menzioni=t("amfil_piu_di", lingua, max=menz.max_count, sec=menz.window_seconds) if menz.enabled else spento,
            ),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="emergenza",
        descrizione="Blocco dei canali per troppe menzioni e modalità panico dell'AutoMod.",
    )
    @app_commands.describe(
        menzioni_soglia="Blocca i canali se il server riceve più di N menzioni nella finestra (0 = spento, da 5 a 500)",
        menzioni_secondi="Finestra delle menzioni, in secondi (da 5 a 300)",
        menzioni_minuti="Dopo quanti minuti il blocco si toglie da solo (da 1 a 1440)",
        panico="Panico: dopo un'ondata di violazioni, gli account sospetti che violano vanno in timeout",
        panico_utenti="Persone diverse che violano una regola in un minuto per accendere il panico (da 3 a 50)",
    )
    async def emergenza(
        self,
        interaction: discord.Interaction,
        menzioni_soglia: app_commands.Range[int, 0, 500] | None = None,
        menzioni_secondi: app_commands.Range[int, 5, 300] | None = None,
        menzioni_minuti: app_commands.Range[int, 1, 1440] | None = None,
        panico: bool | None = None,
        panico_utenti: app_commands.Range[int, 3, 50] | None = None,
    ) -> None:
        """AMD-057, AMD-071. Il blocco passa dal servizio del blocco totale (stato salvato, si riapre com'era)."""
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        guild = interaction.guild
        if menzioni_soglia and menzioni_soglia < 5:
            await interaction.response.send_message(await testo_per(interaction, "automod_emergenza_soglia_minima"), ephemeral=True)
            return
        if menzioni_soglia and not (
            interaction.user.id == guild.owner_id or interaction.user.guild_permissions.manage_guild
        ):  # il blocco chiude tutto il server: lo accende chi potrebbe farlo da sé con `/mod-canali blocco attiva`
            await interaction.response.send_message(await testo_per(interaction, "automod_emergenza_serve_gestire"), ephemeral=True)
            return
        attuale = await emergenza_logic.leggi_config(guild.id)
        for chiave, valore in (
            ("menzioni_soglia", menzioni_soglia), ("menzioni_secondi", menzioni_secondi), ("menzioni_minuti", menzioni_minuti),
            ("panico", panico), ("panico_utenti", panico_utenti),
        ):
            if valore is not None:
                attuale[chiave] = valore
        await db.set_guild_setting(guild.id, emergenza_logic.SETTING_EMERGENZA, attuale, changed_by=interaction.user.id)
        attuale = emergenza_logic.config_pulita(attuale)
        await interaction.response.send_message(
            await testo_per(
                interaction, "automod_emergenza_stato",
                menzioni=(f"più di {attuale['menzioni_soglia']} in {attuale['menzioni_secondi']}s, blocco di {attuale['menzioni_minuti']} min"
                          if attuale["menzioni_soglia"] else "spento"),
                panico=(f"acceso ({attuale['panico_utenti']} persone in un minuto)" if attuale["panico"] else "spento"),
            ),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="contenuto",
        descrizione="Embed e inoltri controllati dai filtri; tipi di file vietati.",
    )
    @app_commands.describe(
        embed="I filtri dei link leggono anche gli embed del messaggio",
        inoltrati="I filtri di testo leggono anche i messaggi inoltrati",
        estensioni_vietate="Estensioni separate da spazi (es. exe bat scr); «-» svuota la lista",
    )
    async def contenuto(
        self,
        interaction: discord.Interaction,
        embed: bool | None = None,
        inoltrati: bool | None = None,
        estensioni_vietate: app_commands.Range[str, 1, 400] | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        cambi = {}
        if embed is not None:
            cambi["controlla_embed"] = embed
        if inoltrati is not None:
            cambi["controlla_inoltrati"] = inoltrati
        if estensioni_vietate is not None:
            cambi["estensioni_vietate"] = () if estensioni_vietate.strip() == "-" else pulisci_estensioni(estensioni_vietate)
        nuova = _replace_settings(settings, **cambi)
        await automod_advanced_repo.save_settings(nuova)
        c = nuova.config
        lingua = await lingua_interazione(interaction)
        await interaction.response.send_message(
            t(
                "amfil_embed", lingua,
                embed=t("amfil_controllati" if c.controlla_embed else "amfil_ignorati", lingua),
                inoltri=t("amfil_controllati" if c.controlla_inoltrati else "amfil_ignorati", lingua),
                n=len(c.estensioni_vietate), max=MAX_ESTENSIONI,
                elenco=", ".join(c.estensioni_vietate) or t("amfil_nessuna", lingua),
            ),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="canale-media",
        descrizione="Canale solo media, senza allegati o normale.",
    )
    @app_commands.describe(canale="Il canale", modo="Cosa vale nel canale")
    @app_commands.choices(
        modo=[
            app_commands.Choice(name="Solo media: senza immagine, file o link si cancella", value="solo_media"),
            app_commands.Choice(name="Senza allegati: solo testo", value="senza_allegati"),
            app_commands.Choice(name="Normale", value="normale"),
        ]
    )
    async def canale_media(
        self, interaction: discord.Interaction, canale: discord.TextChannel, modo: app_commands.Choice[str]
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        media = [i for i in settings.config.canali_solo_media if i != canale.id]
        testo = [i for i in settings.config.canali_senza_allegati if i != canale.id]
        if modo.value == "solo_media":
            media.append(canale.id)
        elif modo.value == "senza_allegati":
            testo.append(canale.id)
        if len(media) > MAX_CANALI_MEDIA or len(testo) > MAX_CANALI_MEDIA:
            await interaction.response.send_message(
                await testo_per(interaction, "automod_al_massimo_canali_per_tipo", v1=MAX_CANALI_MEDIA), ephemeral=True
            )
            return
        await automod_advanced_repo.save_settings(
            _replace_settings(settings, canali_solo_media=tuple(media), canali_senza_allegati=tuple(testo))
        )
        await interaction.response.send_message(f"{canale.mention}: {modo.name.lower()}.", ephemeral=True)

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="anti-mention",
        descrizione="Configura l'anti-mass-mention (troppi utenti taggati in un messaggio).",
    )
    @app_commands.describe(enabled="Attiva/disattiva", max_mentions="Numero massimo di menzioni per messaggio")
    async def anti_mention(self, interaction: discord.Interaction, enabled: bool, max_mentions: int = 5) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        nuova = _replace_settings(settings, anti_mass_mention=ThresholdFilterConfig(enabled=enabled, max_count=max_mentions))
        await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(
            await testo_per(interaction, "automod_anti_mass_mention_max_per", v1=(await testo_per(interaction, "greetings_attivato")) if enabled else (await testo_per(interaction, "greetings_disattivato")), max_mentions=max_mentions),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="anti-attachment",
        descrizione="Configura l'anti-attachment-spam (troppi allegati in poco tempo).",
    )
    @app_commands.describe(enabled="Attiva/disattiva", max_attachments="Numero massimo consentito", seconds="Finestra in secondi (da 1 a 300)")
    async def anti_attachment(
        self,
        interaction: discord.Interaction,
        enabled: bool,
        max_attachments: int = 5,
        seconds: app_commands.Range[int, 1, MAX_FINESTRA_SECONDI] = 30,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        nuova = _replace_settings(
            settings,
            anti_attachment_spam=RateFilterConfig(enabled=enabled, max_count=max_attachments, window_seconds=seconds),
        )
        await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(
            await testo_per(interaction, "automod_anti_attachment_spam_max_ogni", v1=(await testo_per(interaction, "greetings_attivato")) if enabled else (await testo_per(interaction, "greetings_disattivato")), max_attachments=max_attachments, seconds=seconds),
            ephemeral=True,
        )

    # ================================================================
    # Eccezioni per canale/ruolo (SPEC.md §6.11/§6.12) — bypassano
    # TUTTI i filtri avanzati sopra, non uno specifico: un canale
    # #shitpost o il ruolo Staff pensati per essere fuori scope
    # dall'automod in generale, non filtro per filtro (altrimenti
    # servirebbero N eccezioni per N filtri, complessità non richiesta)
    # ================================================================
    @comando_di_gruppo(
        "admin-automod",
        nome="channel-add",
        descrizione="Esenta un canale da tutti i filtri AutoMod avanzati.",
        sottogruppo=("esenzioni", "Canali e ruoli esentati dai filtri."),
    )
    async def exempt_channel_add(self, interaction: discord.Interaction, channel: discord.TextChannel) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        if channel.id not in settings.exempt_channel_ids:
            nuova = _replace_settings(settings, exempt_channel_ids=settings.exempt_channel_ids + (channel.id,))
            await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(await testo_per(interaction, "automod_canale_esentato_dai_filtri_avanzati", mention=channel.mention), ephemeral=True)

    @comando_di_gruppo(
        "admin-automod",
        nome="channel-remove",
        descrizione="Rimuove l'esenzione di un canale.",
        sottogruppo=("esenzioni", "Canali e ruoli esentati dai filtri."),
    )
    async def exempt_channel_remove(self, interaction: discord.Interaction, channel: discord.TextChannel) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        nuova = _replace_settings(
            settings, exempt_channel_ids=tuple(c for c in settings.exempt_channel_ids if c != channel.id)
        )
        await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(await testo_per(interaction, "automod_esenzione_rimossa_per", mention=channel.mention), ephemeral=True)

    @comando_di_gruppo(
        "admin-automod",
        nome="role-add",
        descrizione="Esenta un ruolo da tutti i filtri AutoMod avanzati.",
        sottogruppo=("esenzioni", "Canali e ruoli esentati dai filtri."),
    )
    async def exempt_role_add(self, interaction: discord.Interaction, role: discord.Role) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        if role.id not in settings.exempt_role_ids:
            nuova = _replace_settings(settings, exempt_role_ids=settings.exempt_role_ids + (role.id,))
            await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(await testo_per(interaction, "automod_ruolo_esentato_dai_filtri_avanzati", mention=role.mention), ephemeral=True)

    @comando_di_gruppo(
        "admin-automod",
        nome="role-remove",
        descrizione="Rimuove l'esenzione di un ruolo.",
        sottogruppo=("esenzioni", "Canali e ruoli esentati dai filtri."),
    )
    async def exempt_role_remove(self, interaction: discord.Interaction, role: discord.Role) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        nuova = _replace_settings(
            settings, exempt_role_ids=tuple(r for r in settings.exempt_role_ids if r != role.id)
        )
        await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(await testo_per(interaction, "automod_esenzione_rimossa_per", mention=role.mention), ephemeral=True)

    # ================================================================
    # Azioni configurabili + log (SPEC.md §6.13/§6.14)
    # ================================================================
    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="actions-set",
        descrizione="Configura quali azioni eseguire quando un filtro avanzato scatta.",
    )
    @app_commands.describe(
        violation="Quale filtro", delete="Cancella il messaggio", warn="Assegna un warn",
        mute="Timeout temporaneo (durata: /admin-automod mute-duration)", ban="Banna l'utente",
        kick="Espelle l'utente",
    )
    @app_commands.choices(
        violation=[app_commands.Choice(name=label, value=key) for key, label in _VIOLATION_LABELS.items()]
    )
    async def actions_set(
        self,
        interaction: discord.Interaction,
        violation: app_commands.Choice[str],
        delete: bool = True,
        warn: bool = False,
        mute: bool = False,
        ban: bool = False,
        kick: bool = False,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        scelte = tuple(
            nome
            for nome, attiva in (("delete", delete), ("warn", warn), ("mute", mute), ("kick", kick), ("ban", ban))
            if attiva
        )
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        await regole_service.imposta_azioni_filtro(
            interaction.guild.id, violation.value, scelte, settings.mute_duration_seconds, interaction.user.id
        )
        lingua = await lingua_interazione(interaction)
        await interaction.response.send_message(
            t("amfil_azioni_impostate", lingua, name=violation.name, azioni=", ".join(scelte) or t("amfil_nessuna", lingua)),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod",
        nome="mute-duration",
        descrizione="Imposta la durata del timeout usato dall'azione 'mute' dell'AutoMod.",
    )
    @app_commands.describe(seconds="Durata in secondi (max 28 giorni, limite di Discord)")
    async def mute_duration(self, interaction: discord.Interaction, seconds: int) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        limite = 28 * 24 * 3600
        if seconds <= 0 or seconds > limite:
            await interaction.response.send_message(
                await testo_per(interaction, "automod_la_durata_deve_essere_tra", limite=limite),
                ephemeral=True,
            )
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        await automod_advanced_repo.save_settings(_replace_settings(settings, mute_duration_seconds=seconds))
        await regole_service.cambia_durata_mute(interaction.guild.id, settings.mute_duration_seconds, seconds)
        await interaction.response.send_message(await testo_per(interaction, "automod_durata_del_mute_automod_impostata", seconds=seconds), ephemeral=True)

    @comando_di_gruppo(
        "admin-automod",
        nome="violazioni",
        descrizione="Mostra le violazioni AutoMod di un utente, a pagine.",
    )
    @app_commands.describe(utente="L'utente", pagina="Numero di pagina (10 violazioni per pagina)")
    async def violazioni(
        self,
        interaction: discord.Interaction,
        utente: discord.User,
        pagina: app_commands.Range[int, 1, 1000] = 1,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        righe, totale = await automod_advanced_repo.get_user_actions(
            interaction.guild.id, utente.id, VIOLAZIONI_PER_PAGINA, (pagina - 1) * VIOLAZIONI_PER_PAGINA
        )
        if not righe:
            testo = (await testo_per(interaction, "amfil_nessuna_violazione") if totale == 0
                     else await testo_per(interaction, "amfil_no_pagina", pagina=pagina))
            await interaction.response.send_message(testo, ephemeral=True)
            return
        pagine = -(-totale // VIOLAZIONI_PER_PAGINA)
        lingua = await lingua_interazione(interaction)
        elenco = "\n".join(
            t(
                "amfil_riga_violazione", lingua, id=r["id"], data=discord.utils.format_dt(r["created_at"], "f"),
                etichetta=etichetta_violazione(r["violation"], lingua), canale=r["channel_id"],
                azioni=", ".join(r["actions_taken"]) or t("amfil_nessuna_azione", lingua),
            )
            for r in righe
        )
        await interaction.response.send_message(
            t("amfil_violazioni_di", lingua, utente=discord.utils.escape_markdown(str(utente)), totale=totale,
              pagina=pagina, pagine=pagine, elenco=elenco),
            ephemeral=True,
            allowed_mentions=discord.AllowedMentions.none(),
        )

    @comando_di_gruppo(
        "admin-automod",
        nome="violazione-togli",
        descrizione="Toglie una violazione dal registro AutoMod.",
    )
    @app_commands.describe(numero="Il numero della violazione (quello dopo # in /admin-automod violazioni)")
    async def violazione_togli(
        self, interaction: discord.Interaction, numero: app_commands.Range[int, 1, 2_147_483_647]
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        tolta = await automod_advanced_repo.delete_action(interaction.guild.id, numero)
        await interaction.response.send_message(
            await testo_per(interaction, "automod_violazione_tolta_dal_registro_il", numero=numero)
            if tolta
            else await testo_per(interaction, "automod_non_nessuna_violazione_in_questo", numero=numero),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod",
        nome="log-channel",
        descrizione="Imposta il canale dove pubblicare il log delle azioni AutoMod avanzate.",
    )
    async def log_channel(self, interaction: discord.Interaction, channel: discord.TextChannel) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        await automod_advanced_repo.save_settings(_replace_settings(settings, log_channel_id=channel.id))
        await interaction.response.send_message(await testo_per(interaction, "automod_canale_di_log_automod_impostato", mention=channel.mention), ephemeral=True)

    @comando_di_gruppo(
        "admin-automod",
        nome="status",
        descrizione="Mostra la configurazione attuale dei filtri AutoMod avanzati.",
    )
    async def status(self, interaction: discord.Interaction) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        c = settings.config
        righe = [
            f"**Anti-Link**: {c.anti_link.mode}",
            f"**Anti-Spam Messaggi**: {'ON' if c.anti_spam_messages.enabled else 'OFF'} (max {c.anti_spam_messages.max_count}/{c.anti_spam_messages.window_seconds}s)",
            f"**Anti-Spam Emoji**: {'ON' if c.anti_spam_emoji.enabled else 'OFF'} (max {c.anti_spam_emoji.max_count})",
            f"**Anti-Spam Sticker**: {'ON' if c.anti_spam_sticker.enabled else 'OFF'} (max {c.anti_spam_sticker.max_count}/{c.anti_spam_sticker.window_seconds}s)",
            f"**Anti-Caps**: {'ON' if c.anti_caps.enabled else 'OFF'} (soglia {c.anti_caps.threshold_percent}%)",
            f"**Anti-Zalgo**: {'ON' if c.anti_zalgo_enabled else 'OFF'}",
            f"**Anti-Phishing**: {'ON' if c.anti_phishing_enabled else 'OFF'} (accorciatori "
            f"{'ON' if c.phishing_accorciatori else 'OFF'}, inviti per adulti {'ON' if c.phishing_inviti_adulti else 'OFF'})",
            f"**Forma del testo**: a-capo {c.max_a_capo or 'spento'}, caratteri {c.max_lunghezza or 'spento'}, "
            f"spoiler {c.max_spoiler or 'spento'}",
            f"**Anti-Mass-Mention**: {'ON' if c.anti_mass_mention.enabled else 'OFF'} (max {c.anti_mass_mention.max_count})",
            f"**Anti-Attachment-Spam**: {'ON' if c.anti_attachment_spam.enabled else 'OFF'} (max {c.anti_attachment_spam.max_count}/{c.anti_attachment_spam.window_seconds}s)",
            f"**Ripetuti**: {c.max_ripetuti or 'spento'} · **Minimo caratteri**: {c.min_caratteri or 'spento'}",
            f"**Link nel tempo**: {'ON' if c.link_nel_tempo.enabled else 'OFF'} (max {c.link_nel_tempo.max_count}/{c.link_nel_tempo.window_seconds}s) · "
            f"**Menzioni nel tempo**: {'ON' if c.menzioni_nel_tempo.enabled else 'OFF'} (max {c.menzioni_nel_tempo.max_count}/{c.menzioni_nel_tempo.window_seconds}s)",
            f"**Embed**: {'sì' if c.controlla_embed else 'no'} · **Inoltrati**: {'sì' if c.controlla_inoltrati else 'no'} · "
            f"**Estensioni vietate**: {', '.join(c.estensioni_vietate) or 'nessuna'}",
            f"**Canali solo media**: {len(c.canali_solo_media)} · **Canali senza allegati**: {len(c.canali_senza_allegati)}",
            f"**Canali esenti**: {len(settings.exempt_channel_ids)}",
            f"**Ruoli esenti**: {len(settings.exempt_role_ids)}",
            f"**Canale di log**: {'<#' + str(settings.log_channel_id) + '>' if settings.log_channel_id else 'non impostato'}",
        ]
        await interaction.response.send_message("\n".join(righe), ephemeral=True)

    @commands.Cog.listener()
    async def on_invite_create(self, invite: discord.Invite) -> None:
        await self._aggiorna_inviti_propri(invite.guild)

    @commands.Cog.listener()
    async def on_invite_delete(self, invite: discord.Invite) -> None:
        await self._aggiorna_inviti_propri(invite.guild)

    async def _aggiorna_inviti_propri(self, guild) -> None:
        """AMD-027: con «propri» acceso, un invito nuovo o tolto cambia le eccezioni."""
        if not isinstance(guild, discord.Guild):
            return
        if not await db.is_module_active_for_guild(guild.id, MODULE_AUTOMOD):
            return
        config = await automod_repo.get_config(guild.id)
        if not (config.block_invites and config.invite_own):
            return
        # Più inviti in pochi secondi (o la cancellazione dopo un uso) valgono un solo sync.
        if guild.id in self._sync_inviti_in_attesa:
            return
        self._sync_inviti_in_attesa.add(guild.id)
        try:
            await asyncio.sleep(PAUSA_SYNC_INVITI)
        finally:
            self._sync_inviti_in_attesa.discard(guild.id)
        await _sync_guild(guild)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        """
        Motore dei filtri avanzati (SPEC.md §6.3-§6.10): a differenza
        di §6.1/§6.2 (regole native, valutate da Discord stesso prima
        che il bot veda il messaggio), questi filtri esistono solo
        qui — un messaggio bloccato da una regola nativa non arriva
        comunque mai a on_message, quindi non c'è doppia valutazione.
        """
        await self._controlla(message, modificato=False)

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message) -> None:
        """
        AMD-021: chi modifica un messaggio per far passare ciò che era
        bloccato viene controllato di nuovo. Se il testo è uguale ma sono
        arrivati embed nuovi (l'anteprima di un link arriva così), si
        controllano solo gli embed (AMD-019).
        """
        if before.content != after.content:
            await self._controlla(after, modificato=True)
        elif (nuovi := _testo_embed(getattr(after, "embeds", None))) and nuovi != _testo_embed(
            getattr(before, "embeds", None)
        ):
            await self._controlla(after, modificato=True, solo_embed=True)

    async def _parola_vietata(self, message: discord.Message, testo: str, modificato: bool) -> list[int] | None:
        """
        AMD-014: None se non c'e' parola vietata. Altrimenti gli id dei
        messaggi brevi di prima che insieme a questo la formano ([] se basta
        questo messaggio). I messaggi modificati non entrano nella serie.
        """
        chiave = (message.guild.id, message.channel.id, message.author.id)
        if await trova_nel_testo(message.guild.id, testo, db) is not None:
            self._brevi.svuota(chiave)
            return []
        if modificato:
            return None
        serie = self._brevi.aggiungi(chiave, time.monotonic(), message.id, testo)
        if len(serie) < 2 or await trova_nel_testo(message.guild.id, "\n".join(t for _, t in serie), db) is None:
            return None
        self._brevi.svuota(chiave)
        return [m for m, _ in serie[:-1]]

    async def _personali_scattate(self, message: discord.Message, regole: tuple, testo: str, modificato: bool) -> tuple[str, ...]:
        """Le chiavi delle regole personali (evento messaggio o modifica) il cui innesco scatta su questo testo."""
        candidate = [
            r for r in regole
            if r.tipo == "personale" and r.attiva and r.innesco and (r.evento == "messaggio" or (r.evento == "modifica" and modificato))
        ]
        if not candidate:
            return ()
        liste = await liste_service.voci_per_regole(message.guild.id)
        return tuple(r.chiave for r in candidate if self._innesco_messaggio(r, message, testo, liste, modificato))

    @staticmethod
    def _innesco_messaggio(regola, message: discord.Message, testo: str, liste: dict, modificato: bool) -> bool:
        """Il testo fa scattare l'innesco; la soglia per canale (AMD-008) conta i messaggi di tutti, bot esclusi,
        e dopo uno scatto resta quieta per i secondi della soglia."""
        if regola.innesco.get("tipo") != "soglia_canale":
            return innesco_scatta(regola.innesco, testo, liste)
        if modificato or message.author.bot or isinstance(getattr(message, "webhook_id", None), int):
            return False
        numero, secondi = parametri_soglia_canale(regola.innesco)
        categoria = f"canale:{regola.chiave}"
        conta = rate_tracker.record_and_count(message.guild.id, message.channel.id, categoria, datetime.now(timezone.utc), secondi)
        if conta < numero:
            return False
        rate_tracker.forget(message.guild.id, message.channel.id, (categoria,))  # lo scatto vale una volta, poi si riparte
        chiave, adesso = (message.guild.id, message.channel.id, regola.chiave), _adesso()
        fine_quiete = _quiete_soglia_canale.get(chiave)
        if fine_quiete is not None and adesso < fine_quiete:
            return False  # niente scatti a raffica: dopo uno scatto il canale resta quieto per la finestra
        _quiete_soglia_canale.set(chiave, adesso + secondi)
        return True

    async def _scalda(self, message: discord.Message, regola, settings, modificato: bool, ultimo: float | None) -> None:
        """AMD-068/069/072: la regola dà punti di calore; alla soglia scattano le azioni del server e il calore riparte."""
        c = settings.config.calore
        if not c.attivo or modificato or regola.calore <= 0 or not isinstance(message.author, discord.Member):
            return
        adesso = _adesso()
        totale = termometro.aggiungi(message.guild.id, message.author.id, calore_logic.punti(regola.calore, c, ultimo, adesso),
                                     adesso, c.calo_per_minuto)
        if totale < c.soglia:
            return
        termometro.azzera(message.guild.id, message.author.id)
        await _esegui_regola(message, "calore", calore_logic.azioni_calore(c), etichetta=_ETICHETTA_CALORE,
                             canale_log_id=settings.log_channel_id)

    async def _controlla_soglia(self, message: discord.Message, violazione: str, regola, modificato: bool) -> tuple[str, ...]:
        """AMD-058/059/060: se l'utente ha raggiunto una soglia del contatore, scattano le sue azioni e il contatore riparte."""
        soglia = await contatori.soglia_scattata(message.guild.id, message.author.id, regola.contatore)
        if soglia is None:
            return ()
        if not await contatori.consuma(message.guild.id, message.author.id, regola.contatore):
            return ()  # un altro messaggio arrivato insieme ha già consumato il contatore: la soglia scatta una volta
        return await _esegui_regola(message, violazione, soglia.azioni, modificato, regola.contatore.nome,
                                    regola.nome if regola.tipo == "personale" else None)

    async def fine_ruolo_a_tempo(self, guild_id: int, user_id: int, payload: dict) -> None:
        await azioni_motore.gestisci_ruolo_fine(self.bot, guild_id, user_id, payload)

    async def fine_slowmode_a_tempo(self, guild_id: int, user_id: int, payload: dict) -> None:
        await azioni_motore.gestisci_slowmode_fine(self.bot, guild_id, user_id, payload)

    async def fine_permessi_a_tempo(self, guild_id: int, user_id: int, payload: dict) -> None:
        await azioni_motore.gestisci_permessi_fine(self.bot, guild_id, user_id, payload)

    def _e_nostro(self, user_id: int) -> bool:
        return bot_roles.e_un_nostro_bot(user_id, self.bot) if self.bot is not None else False

    async def _controlla(self, message: discord.Message, modificato: bool, solo_embed: bool = False) -> None:
        if message.guild is None or self._e_nostro(message.author.id):
            return  # il bot, Mod e i suoi worker non si giudicano mai
        if not isinstance(message.author, discord.Member) and not isinstance(getattr(message, "webhook_id", None), int):
            return  # un utente fuori dal server: niente da giudicare (i webhook sì, AMD-040)

        if not await db.is_module_active_for_guild(message.guild.id, MODULE_AUTOMOD):
            return

        regole = await regole_service.regole_del_server(message.guild.id)
        if (message.author.bot or isinstance(getattr(message, "webhook_id", None), int)) and not contesto_regole.serve_chi_non_e_persona(regole):
            return

        if not modificato and any(a.t == "cancella_ultimi" for r in regole for a in r.azioni):
            registra_messaggio(message.guild.id, message.author.id, message.channel.id, message.id)

        settings = await automod_advanced_repo.get_settings(message.guild.id)
        ultimo_nel_canale = None
        if settings.config.calore.attivo and not modificato:
            ultimo_nel_canale = canali_fermi.segna(message.guild.id, message.channel.id, _adesso())
        esente = is_member_exempt(message.author, settings, message.channel.id)
        if esente and all(r.condizioni.esenzioni_globali for r in regole):
            return

        if solo_embed and not settings.config.controlla_embed:
            return
        emergenza_config = await emergenza_logic.leggi_config(message.guild.id)
        if not modificato and not solo_embed and not esente:
            await emergenza_logic.dopo_messaggio(message, emergenza_config)  # AMD-057
        segnali = build_message_signals(
            message, settings.config, conta_nel_tempo=not modificato, solo_embed=solo_embed
        )
        if settings.config.anti_phishing_enabled or settings.config.link_pericolosi:
            lista_phishing.aggiorna_se_serve()
        violazioni = evaluate_message_violations(segnali, settings.config, lista_phishing.domini)
        if solo_embed:
            # Il testo è già stato controllato: dagli embed contano solo i link.
            violazioni = tuple(v for v in violazioni if v in _VIOLAZIONI_LINK)
        elif settings.config.phishing_inviti_adulti and self.bot is not None:
            for codice in codici_invito(message.content):
                if await _invito_per_adulti(self.bot, codice, message.guild.id):
                    violazioni = (*violazioni, VIOLATION_INVITI_ADULTI)
                    break
        if settings.config.link_pericolosi:  # AMD-030: punto di aggancio per le regole del giro r3automod (condizioni, azioni)
            if await _link_pericolosi(message, segnali, settings.config):
                violazioni = (*violazioni, VIOLATION_LINK_PERICOLOSI)
        frammenti: list[int] = []
        if not solo_embed:
            trovata = await self._parola_vietata(message, segnali.content, modificato)
            if trovata is not None:
                frammenti = trovata
                violazioni = (VIOLATION_PAROLE_VIETATE, *violazioni)  # AMD-014
            elif not esente and not message.author.bot and isinstance(message.author, discord.Member):
                # D35: parola sospetta (anche cognome) da sola: la giudica l'AI. Esenti, bot e webhook mai, come prima.
                sospette, _ = await filtro_sospette(message.guild.id, db)
                if await controlla_sospetta(message, segnali.content, sospette, db):
                    return
        if not solo_embed:  # AMD-011/012/016/025: le regole personali con un innesco sul testo
            violazioni = (*violazioni, *await self._personali_scattate(message, regole, segnali.content, modificato))
        if violazioni and not modificato and not solo_embed:
            await emergenza_logic.dopo_violazione(message, emergenza_config, esente)  # AMD-071
        if not violazioni:
            return

        livello = None
        if contesto_regole.serve_il_livello(regole):
            livello = await regole_service.livello_di(message.guild.id, message.author.id)
        contesto = contesto_regole.contesto_da_messaggio(
            message, nostro_bot=self._e_nostro, id_applicazione=getattr(self.bot, "application_id", None) if isinstance(getattr(self.bot, "application_id", None), int) else None,
            livello=livello,
        )
        motivi: list[tuple[str, str | None]] = []  # #116: le regole non rispettate, per l'avviso all'utente
        cancellato = False
        avvisato = False
        for indice, violazione in enumerate(violazioni):
            regola = await regole_service.regola_effettiva(message.guild.id, violazione)
            if not regola.attiva:
                continue
            if esente and regola.condizioni.esenzioni_globali:
                continue
            if not condizioni_ok(regola.condizioni, contesto):
                continue
            motivi.append((violazione, regola.nome if regola.tipo == "personale" else None))
            azioni = regola.azioni if regola.id is not None else azioni_dai_nomi_vecchi(
                AZIONI_DI_PARTENZA.get(violazione, AZIONI_DI_PARTENZA_GENERALI), settings.mute_duration_seconds
            )
            extra = settings.config.phishing_azione_extra if violazione in _VIOLAZIONI_PHISHING else ""
            con_extra = aggiungi_extra(azioni, extra, settings.mute_duration_seconds)  # SIC-041
            extra_nuova = len(con_extra) > len(azioni)
            azioni = con_extra
            eseguite = await _esegui_regola(
                message, violazione, azioni, modificato=modificato, contatore=regola.contatore.nome if regola.contatore else None,
                etichetta=regola.nome if regola.tipo == "personale" else None, canale_log_id=settings.log_channel_id,
            )
            await _log_violation(message, violazione, eseguite, settings, regola)
            if extra_nuova and ("mute" if extra == "timeout" else extra) in eseguite:
                await _registra_caso_extra(message, extra, settings.mute_duration_seconds)
            await self._scalda(message, regola, settings, modificato, ultimo_nel_canale)
            if regola.contatore and regola.contatore.soglie and isinstance(message.author, discord.Member):
                eseguite_soglia = await self._controlla_soglia(message, violazione, regola, modificato)
                if "delete" in eseguite_soglia:
                    eseguite = (*eseguite, "delete")
            if violazione == VIOLATION_PAROLE_VIETATE:
                if "delete" in eseguite:
                    await _cancella_frammenti(message, frammenti)
                if self.bot is not None:
                    self.bot.dispatch("automod_parole_vietate", message)  # la scala la conta escalation.py
            # Se il messaggio è stato cancellato dalla prima
            # violazione, le successive (stesso messaggio, altri
            # filtri scattati insieme) non hanno più nulla da
            # cancellare né senso di valutare per azioni aggiuntive
            # sullo stesso contenuto — esce dal ciclo.
            avvisato = avvisato or any(a in eseguite for a in _AZIONI_CHE_AVVISANO)
            if "delete" in eseguite:
                cancellato = True
                for dopo in violazioni[indice + 1:]:  # le altre regole scattate insieme, solo per elencarle
                    altra = await regole_service.regola_effettiva(message.guild.id, dopo)
                    if altra.attiva and not (esente and altra.condizioni.esenzioni_globali) and condizioni_ok(altra.condizioni, contesto):
                        motivi.append((dopo, altra.nome if altra.tipo == "personale" else None))
                break
        if cancellato and not avvisato:
            await automod_avviso.avvisa(message, motivi, db)


async def _link_pericolosi(message: discord.Message, segnali, config) -> bool:
    """AMD-030: True se un link del messaggio (o dell'embed) è pericoloso per controllo_link; con livello 2 anche se sospetto."""
    from core import controllo_link

    testo = f"{segnali.content}\n{segnali.testo_embed}" if segnali.testo_embed else segnali.content
    try:
        esito = await controllo_link.primo_pericoloso(
            testo, anche_sospetti=config.link_pericolosi >= 2, consentiti=tuple(config.anti_link.whitelist)
        )
    except Exception:  # noqa: BLE001  # un guasto del controllo non deve fermare l'AutoMod
        logger.warning("Controllo dei link non riuscito (server %s).", message.guild.id)
        return False
    return esito is not None


async def _cancella_frammenti(message: discord.Message, frammenti: list[int]) -> None:
    """Cancella i messaggi brevi di prima che formavano la parola vietata (AMD-014)."""
    for messaggio_id in frammenti:
        try:
            await bot_roles.cancella_messaggio(message.channel.get_partial_message(messaggio_id))
        except (discord.NotFound, discord.Forbidden):
            pass  # gia' cancellato o permesso tolto: il log dice gia' cosa e' successo


def _replace_settings(settings: AutomodAdvancedSettings, **overrides) -> AutomodAdvancedSettings:
    dati = {
        "guild_id": settings.guild_id,
        "config": settings.config,
        "exempt_channel_ids": settings.exempt_channel_ids,
        "exempt_role_ids": settings.exempt_role_ids,
        "actions": settings.actions,
        "mute_duration_seconds": settings.mute_duration_seconds,
        "log_channel_id": settings.log_channel_id,
    }
    # Le sotto-chiavi di AutomodAdvancedConfig (anti_link, anti_caps...)
    # vanno sostituite DENTRO config, non a livello di settings —
    # separate le une dalle altre qui, per non dover ripetere la
    # stessa dance in ogni singolo comando sopra.
    config_overrides = {}
    settings_overrides = {}
    config_fields = set(AutomodAdvancedConfig.__dataclass_fields__.keys())
    for chiave, valore in overrides.items():
        if chiave in config_fields:
            config_overrides[chiave] = valore
        else:
            settings_overrides[chiave] = valore

    nuova_config = settings.config
    if config_overrides:
        nuova_config = AutomodAdvancedConfig(
            **{**{f: getattr(settings.config, f) for f in config_fields}, **config_overrides}
        )

    dati.update(settings_overrides)
    dati["config"] = nuova_config
    return AutomodAdvancedSettings(**dati)


async def setup(bot: commands.Bot) -> None:
    registry.register(
        PremiumModule(
            name=MODULE_AUTOMOD,
            display_name="AutoMod",
            category="automod",
            description="Filtri base: parole vietate e blocco inviti, sincronizzati con l'AutoMod nativo di Discord.",
            premium_capable=False,
        )
    )
    cog = AutomodCog(bot)
    await bot.add_cog(cog)
    bot.add_dynamic_items(BottoneDecisione)
    scheduler.register_handler(azioni_motore.AZIONE_RUOLO_FINE, cog.fine_ruolo_a_tempo)
    scheduler.register_handler(azioni_motore.AZIONE_SLOWMODE_FINE, cog.fine_slowmode_a_tempo)
    scheduler.register_handler(azioni_motore.AZIONE_PERMESSI_FINE, cog.fine_permessi_a_tempo)
