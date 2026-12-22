"""
cogs/automod/_comune.py
=======================
Costanti, etichette e azioni sulle violazioni usate da tutti i file di AutoMod.
Funzioni coperte: SPEC §6.13, §6.14
"""

from __future__ import annotations

import logging
import time
from collections import OrderedDict

import discord

from core import channel_router as router, automod_file_service as file_service, automod_calore_logic as calore_logic
from core.automod_advanced_logic import (
    AutomodAdvancedConfig, VIOLATION_ANTI_LINK, VIOLATION_ATTACHMENT_SPAM, VIOLATION_CAPS, VIOLATION_MASS_MENTION,
    VIOLATION_SPAM_EMOJI, VIOLATION_SPAM_MESSAGES, VIOLATION_SPAM_STICKER, VIOLATION_ZALGO, VIOLATION_PHISHING,
    VIOLATION_A_CAPO, VIOLATION_LUNGHEZZA, VIOLATION_SPOILER, VIOLATION_ACCORCIATORI, VIOLATION_LINK_PERICOLOSI,
    VIOLATION_SITI_PERICOLOSI, VIOLATION_INVITI_ADULTI, VIOLATION_RIPETUTI, VIOLATION_CORTO, VIOLATION_LINK_TEMPO,
    VIOLATION_MENZIONI_TEMPO, VIOLATION_ESTENSIONI, VIOLATION_SOLO_MEDIA, VIOLATION_SENZA_ALLEGATI,
    VIOLATION_FILE_PERICOLOSI,
)
from core.automod_azioni import Bersaglio, e_protetto, esegui_azioni
from core.automod_parole_opzioni import VIOLATION_PAROLE_VIETATE
from core.automod_rate_tracker import AutomodRateTracker
from core.automod_sync import MAX_KEYWORD_LENGTH
from core.bounded_cache import BoundedCache
from core.i18n import lingua_risposta, t
from core.moderazione_traduci import traducibile
from core.phishing_azione_logic import SCELTE as SCELTE_PHISHING_EXTRA, motivo_extra
from core.repositories.automod_advanced_repo import AutomodAdvancedSettings, automod_advanced_repo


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

# AMD-023/024: canali solo media e canali senza allegati, per tipo.
MAX_CANALI_MEDIA = 25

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
    VIOLATION_FILE_PERICOLOSI: "File pericolosi",
    VIOLATION_PAROLE_VIETATE: "Parole vietate",
}

# Le violazioni della famiglia phishing: canale di log suo e link non cliccabile.
# Azioni che gia' parlano all'utente (DM, warn, espulsione, avviso nel canale): l'avviso della cancellazione si salta (D110).
_AZIONI_CHE_AVVISANO = frozenset({"dm", "warn", "kick", "ban", "ban_tempo", "avviso_canale"})
_VIOLAZIONI_PHISHING = frozenset({VIOLATION_PHISHING, VIOLATION_ACCORCIATORI, VIOLATION_INVITI_ADULTI, VIOLATION_SITI_PERICOLOSI, VIOLATION_LINK_PERICOLOSI})
# AMD-019: le sole violazioni che il testo di un embed può far scattare.
_VIOLAZIONI_LINK = frozenset({VIOLATION_ANTI_LINK, VIOLATION_PHISHING, VIOLATION_ACCORCIATORI, VIOLATION_SITI_PERICOLOSI, VIOLATION_LINK_PERICOLOSI})

# B5: modifiche di messaggi fuori dalla cache controllate al minuto, per persona e per server (tetto in memoria).
MAX_MODIFICHE_UTENTE = 30
MAX_MODIFICHE_SERVER = 300
MODIFICA_RECENTE_S = 600  # più vecchia: l'evento non è una modifica del testo (puntina, anteprima, thread)
_modifiche = AutomodRateTracker()


# SIC-042: esito degli inviti gia' chiesti a Discord (codice -> per adulti?). Tetto in memoria.
MAX_INVITI_IN_MEMORIA = 2000
_inviti_adulti: "OrderedDict[str, bool]" = OrderedDict()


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
    Esegue le azioni della regola con il motore unico (core/automod/automod_azioni.py). Restituisce i nomi di quelle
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
    from cogs.moderation._shared import post_to_mod_log  # noqa: F811 - letto alla chiamata: i test sostituiscono il modulo
    from core.repositories.moderation_repo import moderation_repo  # noqa: F811 - letto alla chiamata: i test sostituiscono il modulo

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
    file_trovati: list | None = None,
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
    if violation == VIOLATION_FILE_PERICOLOSI and file_trovati:
        embed.add_field(
            name=t("amfile_campo_file", lingua), value=file_service.righe(file_trovati, lingua, "amfile_motivo_"), inline=False
        )
    tipo = router.TIPO_PHISHING if violation in _VIOLAZIONI_PHISHING else router.TIPO_AUTOMOD
    await router.invia_a(canale, message.guild, tipo, **await traducibile(message.guild, embed=embed))

# Nomi delle regole che iYokai gestisce, sempre con il prefisso
# convenzionale (vedi core/automod/automod_sync.py) così non vengono mai
# confuse con regole create a mano dall'admin.
RULE_NAME_BADWORDS = "iYokai — Parole Vietate"
RULE_NAME_INVITES = "iYokai — Anti-Invite"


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
