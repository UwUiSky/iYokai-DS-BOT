"""
core/base/config_impostazioni.py
================================
Il punto unico (D16) per le impostazioni interne di un modulo che il pannello web mostra in una pagina per modulo:
quali chiavi di `guild_config.settings` appartengono a ogni modulo, come si leggono dal modulo, come si controllano
(gli stessi controlli di `SETTINGS_SCHEMA`) e come si scrivono (con lo storico). Le chiavi che decidono chi può fare
cosa (`CHIAVI_SOLO_PROPRIETARIO`) e le liste non sono qui: restano ai comandi.
Funzioni coperte: SPEC §24.2 (NF-20, issue #91)
Dipende da: core/base/database.py, cogs/utility/config_history.py (schema e controlli, caricati al bisogno)
"""

from __future__ import annotations

import importlib
import re
from dataclasses import dataclass

import discord

from core.config_schema import CHIAVI_SOLO_PROPRIETARIO, ImpostazioneNonValida
from core.database import db
from core.i18n import t
from core.music_sources import FONTI_DI_RICERCA
from core.role_safety import check_role_assignable, ruolo_non_dabile

BOOL, NUMERO, TESTO, SCELTA, CANALE, CANALE_VOCE, RUOLO, COLORE = (
    "bool", "numero", "testo", "scelta", "canale", "canale_voce", "ruolo", "colore",
)
# Ruoli che il bot dà da solo a chiunque entri: stesso controllo del comando (`/verify opzioni`).
RUOLI_DATI_DAL_BOT = frozenset({
    "verify_unverified_role_id", "verify_alt_ruolo_id", "mute_role_id", "isolamento_role_id",
})
# Moduli di staff e sicurezza: ogni loro impostazione la cambia solo un admin (W1).
MODULI_SOLO_ADMIN = frozenset({
    "tickets", "moderation_actions", "moderation_report", "automod", "verify", "spam_trap",
    "logging_basic", "logging_advanced", "anti_raid", "anti_nuke",
})
LUNGHEZZA_TESTO_BASE = 300  # i testi più lunghi (schema `testo_N`) hanno un campo grande nella pagina
SCELTE = {
    "captcha_tipo": ("testo", "immagine"),
    "azione_verifica": ("niente", "quarantena", "kick", "ban"),
    "azione_eta": ("attendi", "kick"),
    "azione_immagini": ("cancella", "avvisa", "timeout"),
    "modalita_risposte_mod": ("normale", "compatta", "cancella-dopo"),
    "fonte_ricerca": FONTI_DI_RICERCA,
    "modo_coda": ("normale", "equa"),
    "modalita_link_inviti": ("tutti", "crea_invito", "ruolo", "spento"),
    "captcha_misura": ("piccola", "media", "grande"),
}


# Valore che vale quando il server non ha scelto: la pagina lo mostra, non resta «non impostato».
VALORI_DI_BASE = {"verify_blocca_vpn": True}


def etichetta(chiave: str, lingua: str = "it") -> str:
    """Il nome di un'impostazione per chi la legge (pannello web, comandi): chiave `cfgimp_<chiave>` nei file delle lingue."""
    return t(f"cfgimp_{chiave}", lingua)


@dataclass(frozen=True)
class Campo:
    chiave: str
    tipo: str  # BOOL, NUMERO, TESTO, SCELTA, CANALE, CANALE_VOCE, RUOLO

    @property
    def etichetta(self) -> str:
        """Il nome in italiano (il pannello web usa questo finche' non ha la lingua di chi legge)."""
        return etichetta(self.chiave)


def _c(chiave: str, tipo: str) -> Campo:
    return Campo(chiave, tipo)


SCHEDE: dict[str, tuple[Campo, ...]] = {
    "verify": (
        _c("verify_unverified_role_id", RUOLO),
        _c("verify_captcha_tipo", SCELTA),
        _c("verify_log_compatto", BOOL),
        _c("verify_promemoria_minuti", NUMERO),
        _c("verify_scadenza_minuti", NUMERO),
        _c("verify_azione_scadenza", SCELTA),
        _c("verify_azione_fallita", SCELTA),
        _c("verify_solo_sospetti", BOOL),
        _c("verify_azione_eta", SCELTA),
        _c("verify_blocca_vpn", BOOL),
        _c("verify_paesi", TESTO),
        _c("verify_paesi_soglia", NUMERO),
        _c("verify_paesi_minuti", NUMERO),
        _c("verify_paesi_canale_id", CANALE),
        _c("verify_alt_ruolo_id", RUOLO),
        _c("verify_captcha_lunghezza", NUMERO),
        _c("verify_captcha_misura", SCELTA),
        _c("verify_captcha_colore", COLORE),
        _c("verify_dm_ingresso", BOOL),
        _c("verify_testo_pagina", TESTO),
    ),
    "music": (
        _c("music_max_volume", NUMERO),
        _c("music_max_track_minutes", NUMERO),
        _c("music_stay_when_queue_ends", BOOL),
        _c("music_allowed_voice_channel_id", CANALE_VOCE),
        _c("music_banned_words", TESTO),
        _c("music_idle_minutes", NUMERO),
        _c("music_known_sites_only", BOOL),
        _c("music_queue_mode", SCELTA),
        _c("music_fallback_playlist", TESTO),
        _c("music_daily_playlist", BOOL),
        _c("music_persist_queue", BOOL),
        _c("music_announce", BOOL),
        _c("music_announce_channel_id", CANALE),
        _c("music_default_search", SCELTA),
        _c("music_dj_mode", BOOL),
        _c("music_dj_role_id", RUOLO),
        _c("music_skip_vote_percent", NUMERO),
        _c("music_empty_pause", BOOL),
        _c("music_bot_status", BOOL),
        _c("music_search_country", TESTO),
        _c("music_jukebox_price", NUMERO),
        _c("music_audio_only", BOOL),
    ),
    "fun": (
        _c("fun_immagini_post", BOOL),
        _c("fun_gif_cerca", BOOL),
        _c("fun_telefono", BOOL),
    ),
    "tickets": (
        _c("ticket_support_role_id", RUOLO),
        _c("ticket_max_per_utente", NUMERO),
    ),
    "moderation_actions": (
        _c("mod_log_channel_id", CANALE),
        _c("mod_ban_giorni_messaggi", NUMERO),
        _c("mod_timeout_predefinito", NUMERO),
        _c("mod_casi_esterni", BOOL),
        _c("mod_avviso_warn_soglia", NUMERO),
        _c("mod_avviso_rientro", BOOL),
        _c("mod_motivo_obbligatorio", BOOL),
        _c("mod_scadenza_automod_giorni", NUMERO),
        _c("mod_utente_vede_casi", BOOL),
        _c("mod_conferma", BOOL),
        _c("mod_risposte", SCELTA),
        _c("mod_risposte_secondi", NUMERO),
        _c("mod_anonimo", BOOL),
        _c("mod_dm_testo_warn", TESTO),
        _c("mod_dm_testo_kick", TESTO),
        _c("mod_dm_testo_ban", TESTO),
        _c("mod_dm_testo_tempban", TESTO),
        _c("mod_dm_testo_softban", TESTO),
        _c("mod_dm_testo_timeout", TESTO),
        _c("mod_dm_testo_mute", TESTO),
        _c("mod_avviso_canale_id", CANALE),
        _c("mod_storico_nomi", BOOL),
        _c("mod_persistenza", BOOL),
        _c("mod_registro_chat", BOOL),
        _c("appelli_channel_id", CANALE),
        _c("appelli_timeout", BOOL),
        _c("mute_role_id", RUOLO),
        _c("isolamento_role_id", RUOLO),
        _c("isolamento_channel_id", CANALE),
    ),
    "moderation_report": (_c("report_channel_id", CANALE),),
    "custom_commands": (
        _c("custom_command_requests_channel_id", CANALE),
        _c("tag_ruolo_creatori", RUOLO),
    ),
    "suggestions": (
        _c("suggestions_channel_id", CANALE),
        _c("suggestions_decided_channel_id", CANALE),
    ),
    "spam_trap": (_c("spam_trap_punizione", SCELTA),),
    "automod": (
        _c("automod_parole_nick", BOOL),
        _c("automod_nomi_dehoist", BOOL),
        _c("automod_nomi_simboli", BOOL),
        _c("automod_avviso_attivo", BOOL),
        _c("automod_avviso_testo", TESTO),
        _c("odio_blocco_attivo", BOOL),
        _c("odio_blocco_messaggio", TESTO),
        _c("odio_richiami_soglia", NUMERO),
        _c("odio_richiami_minuti", NUMERO),
        _c("odio_timeout_minuti", NUMERO),
        _c("immagini_filtro_attivo", BOOL),
        _c("immagini_azione", SCELTA),
        _c("immagini_timeout_minuti", NUMERO),
        _c("immagini_canale_log_id", CANALE),
        _c("sandbox_secondi_giorno", NUMERO),
        _c("account_rubato_attivo", BOOL),
        _c("account_rubato_minuti_uguali", NUMERO),
        _c("account_rubato_minuti_malevole", NUMERO),
    ),
    "logging_basic": (
        _c("log_channel_id", CANALE),
        _c("log_webhook", BOOL),
    ),
    "logging_advanced": (
        _c("log_webhook", BOOL),
        _c("log_webhook_utente", BOOL),
    ),
    "leveling": (
        _c("progressi_attivi", BOOL),
        _c("progressi_obiettivo_server", NUMERO),
        _c("negozio_web", BOOL),
    ),
    "voice_temp": (_c("voicetemp_scorta", BOOL),),
    "invites": (
        _c("inviti_log_channel_id", CANALE),
        _c("inviti_link_mode", SCELTA),
    ),
}


def colore_in_testo(valore) -> str:
    """Un colore salvato (numero 0-16777215) come `#rrggbb`; vuoto se non c'è."""
    if isinstance(valore, int) and not isinstance(valore, bool) and 0 <= valore <= 0xFFFFFF:
        return f"#{valore:06x}"
    return ""


def colore_da_testo(testo: str) -> int:
    """`#rrggbb` (anche senza «#») nel numero che salva lo schema. Storto = ImpostazioneNonValida."""
    if not re.fullmatch(r"#?[0-9a-fA-F]{6}", testo):
        raise ImpostazioneNonValida("impval_colore")
    return int(testo.lstrip("#"), 16)


def lunghezza_testo(tipo_schema: str) -> int:
    """I caratteri che il campo accetta: `testo_1500` dà 1500, ogni altro tipo il valore di base."""
    trovato = re.fullmatch(r"testo_(\d+)", tipo_schema)
    return int(trovato.group(1)) if trovato else LUNGHEZZA_TESTO_BASE


def richiede_admin(nome: str, chiave: str) -> bool:
    """
    Il punto unico del livello che serve per cambiare un'impostazione dal pannello (W1): solo admin per i moduli di
    staff e sicurezza e per ogni campo che sceglie un ruolo. Il resto basta la «scrittura».
    """
    return nome in MODULI_SOLO_ADMIN or any(c.chiave == chiave and c.tipo == RUOLO for c in SCHEDE.get(nome, ()))


def _storia():
    """Lo schema e i controlli stanno nel cog della configurazione (unica fonte): si caricano al bisogno."""
    return importlib.import_module("cogs.utility.config_history")


def campi_modulo(nome: str) -> tuple[Campo, ...]:
    """I campi del modulo, senza quelli che decidono chi può fare cosa. Vuoto se il modulo non ne ha."""
    riservate = set(CHIAVI_SOLO_PROPRIETARIO)
    return tuple(c for c in SCHEDE.get(nome, ()) if c.chiave not in riservate)


def _scelte(tipo_schema: str) -> tuple[str, ...]:
    if tipo_schema == "punizione_trappola":
        return tuple(_storia().PUNIZIONI_TRAPPOLA)
    return SCELTE.get(tipo_schema, ())


def _candidati(guild: discord.Guild, tipo: str) -> list:
    """Ruoli (senza @everyone né ruoli gestiti), canali vocali o di testo: gli stessi tipi delle opzioni dei comandi."""
    if tipo == RUOLO:
        return [r for r in guild.roles if not r.is_default() and not r.managed]
    return list(guild.voice_channels if tipo == CANALE_VOCE else guild.text_channels)


def _opzioni(guild: discord.Guild, tipo: str) -> list[tuple[int, str]]:
    """Tutte le voci: la pagina web non ha il tetto di 25 dei menu di Discord."""
    return [(v.id, v.name) for v in _candidati(guild, tipo)]


async def valori_modulo(guild: discord.Guild, nome: str, lingua: str = "it") -> list[dict]:
    """Per la pagina: ogni campo con il valore attuale e le opzioni possibili."""
    schema = _storia().SETTINGS_SCHEMA
    righe = []
    for campo in campi_modulo(nome):
        riga = {"chiave": campo.chiave, "etichetta": etichetta(campo.chiave, lingua), "tipo": campo.tipo,
                "valore": await db.get_guild_setting(guild.id, campo.chiave, VALORI_DI_BASE.get(campo.chiave)),
                "solo_admin": richiede_admin(nome, campo.chiave)}
        if campo.tipo == SCELTA:
            riga["scelte"] = _scelte(schema[campo.chiave])
        elif campo.tipo == COLORE:
            riga["valore"] = colore_in_testo(riga["valore"])
        elif campo.tipo == TESTO:
            riga["lunghezza"] = lunghezza_testo(schema[campo.chiave])
        elif campo.tipo in (CANALE, CANALE_VOCE, RUOLO):
            riga["opzioni"] = _opzioni(guild, campo.tipo)
        righe.append(riga)
    return righe


def _controlla_ruolo(guild, chiave: str, ruolo, changed_by: int | None, lingua: str) -> None:
    """SICUREZZA.md E2: nessuno mette un ruolo che non potrebbe dare lui. Storto = ImpostazioneNonValida."""
    autore = guild.get_member(changed_by) if changed_by else None
    if autore is None:
        raise ImpostazioneNonValida("impval_membro_assente")
    if chiave in RUOLI_DATI_DAL_BOT:  # lo dà il bot a chiunque: tutti i controlli del comando
        motivo = check_role_assignable(guild, ruolo, autore, self_service=True, lingua=lingua)
    else:  # ruolo di staff: può stare sopra il bot, mai pari o sopra chi lo sceglie
        motivo = t("rolesafety_sopra_tuo", lingua) if ruolo_non_dabile(guild, ruolo, autore) else None
    if motivo is not None:
        raise ImpostazioneNonValida("impval_testo_pronto", testo=motivo)


def _converti(campo: Campo, testo: str, guild: discord.Guild, changed_by: int | None, lingua: str = "it"):
    """
    Dal testo del modulo al valore da salvare; None = togliere l'impostazione. Storto = ImpostazioneNonValida.
    `lingua` serve al motivo del rifiuto di un ruolo (arriva già scritto da `check_role_assignable`).
    """
    testo = (testo or "").strip()
    if campo.tipo == BOOL:
        if testo not in ("0", "1"):
            raise ImpostazioneNonValida("impval_sino")
        return testo == "1"
    if testo == "" and campo.tipo in (TESTO, CANALE, CANALE_VOCE, RUOLO, COLORE):
        return None
    if campo.tipo == COLORE:
        return colore_da_testo(testo)
    if campo.tipo == NUMERO:
        try:
            return int(testo)
        except ValueError:
            raise ImpostazioneNonValida("impval_numero_intero") from None
    if campo.tipo in (CANALE, CANALE_VOCE, RUOLO):
        try:
            identificativo = int(testo)
        except ValueError:
            raise ImpostazioneNonValida("impval_scelta") from None
        scelto = next((v for v in _candidati(guild, campo.tipo) if v.id == identificativo), None)
        if scelto is None:
            raise ImpostazioneNonValida("impval_canale_ruolo")
        if campo.tipo == RUOLO:
            _controlla_ruolo(guild, campo.chiave, scelto, changed_by, lingua)
        return identificativo
    return testo


async def imposta_impostazione(
    guild: discord.Guild, nome: str, chiave: str, testo: str, changed_by: int | None, lingua: str = "it"
) -> bool:
    """
    Scrive un'impostazione del modulo con gli stessi controlli dello schema e lo storico. True se è cambiata.
    Una chiave che non è nella scheda del modulo (o è riservata al proprietario) è rifiutata.
    """
    campo = next((c for c in campi_modulo(nome) if c.chiave == chiave), None)
    if campo is None:
        raise ImpostazioneNonValida("impval_impostazione_inesistente")
    nuovo = _converti(campo, testo, guild, changed_by, lingua)
    storia = _storia()
    if nuovo is not None:
        tipo_schema = storia.SETTINGS_SCHEMA[chiave]
        controllo, descrizione = storia.CONTROLLI_PER_TIPO[tipo_schema]
        if campo.tipo == SCELTA and nuovo not in _scelte(tipo_schema):
            raise ImpostazioneNonValida("impval_scelta")
        if not controllo(nuovo):
            raise ImpostazioneNonValida("impval_valore", descrizione=descrizione)
    attuale = await db.get_guild_setting(guild.id, chiave)
    if attuale == nuovo:
        return False
    if nuovo is None:
        await db.remove_guild_setting(guild.id, chiave, changed_by)
    else:
        await db.set_guild_setting(guild.id, chiave, nuovo, changed_by=changed_by)
    return True
