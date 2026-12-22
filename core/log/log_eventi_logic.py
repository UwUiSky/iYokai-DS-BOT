"""
core/log/log_eventi_logic.py
============================
Interruttori dei singoli eventi di log (LOG-017): ogni interruttore
raccoglie uno o più eventi. Senza scelte del server sono tutti accesi.
Le scelte rapide sono «tutto», «niente» e «predefinito» (tutto tranne
microfono e audio spenti da soli, gli eventi più rumorosi).
Funzioni coperte: SPEC §8.19 (LOG-017)
Già coperte da altro codice: LOG-014 (`/admin-log canale tipo:` in basic_logs.py, un canale per gruppo);
LOG-010 e LOG-011 (scadenza di mute e tempban, lock, slowmode, clear: righe del log di moderazione scritte
dai comandi e dallo scheduler, M 1.8; i timeout di Discord scadono senza evento e non lasciano riga).
"""

from __future__ import annotations

from core.i18n import t

# interruttore → (chiave dell'etichetta nei testi, eventi). Massimo 25: entrano in un solo menu.
# L'etichetta nella lingua di chi legge: `etichetta_interruttore(chiave, lingua)`.
INTERRUTTORI: dict[str, tuple[str, tuple[str, ...]]] = {
    "ingressi": ("log_int_ingressi", ("member_join",)),
    "uscite": ("log_int_uscite", ("member_remove",)),
    "ban": ("log_int_ban", ("member_ban", "member_unban")),
    "ruoli_membri": ("log_int_ruoli_membri", ("role_update",)),
    "nickname": ("log_int_nickname", ("nickname_update",)),
    "timeout": ("log_int_timeout", ("timeout_update",)),
    "profilo": ("log_int_profilo", ("username_update", "display_name_update", "avatar_update")),
    "messaggi_cancellati": ("log_int_messaggi_cancellati", ("message_delete", "message_bulk_delete")),
    "messaggi_modificati": ("log_int_messaggi_modificati", ("message_edit",)),
    "inviti_scritti": ("log_int_inviti_scritti", ("invite_posted",)),
    "fissati": ("log_int_fissati", ("message_pin", "message_unpin")),
    "ruoli": ("log_int_ruoli", ("role_create", "role_delete", "role_edit")),
    "canali": ("log_int_canali", ("channel_create", "channel_delete", "channel_update", "channel_move")),
    "inviti": ("log_int_inviti", ("invite_create", "invite_delete", "invite_use")),
    "webhook": ("log_int_webhook", ("webhook_create", "webhook_update", "webhook_delete")),
    "emoji": ("log_int_emoji", (
        "emoji_create", "emoji_delete", "emoji_update", "sticker_create", "sticker_delete", "sticker_update",
    )),
    "thread": ("log_int_thread", ("thread_create", "thread_delete", "thread_update")),
    "soundboard": ("log_int_soundboard", (
        "soundboard_sound_create", "soundboard_sound_update", "soundboard_sound_delete",
    )),
    "server": ("log_int_server", ("guild_update",)),
    "palchi": ("log_int_palchi", ("voice_stage_create", "voice_stage_update", "voice_stage_delete")),
    "voce": ("log_int_voce", ("voice_join", "voice_leave", "voice_move")),
    "voce_server": ("log_int_voce_server", ("voice_mute", "voice_unmute", "voice_deafen", "voice_undeafen")),
    "voce_propri": ("log_int_voce_propri", (
        "voice_self_mute", "voice_self_unmute", "voice_self_deafen", "voice_self_undeafen",
    )),
    "voce_forzati": ("log_int_voce_forzati", ("voice_force_disconnect", "voice_force_move")),
    "comandi_staff": ("log_int_comandi_staff", ("staff_command",)),
}

def etichetta_interruttore(chiave: str, lingua: str = "it") -> str:
    """Il nome di un interruttore nella lingua richiesta."""
    return t(INTERRUTTORI[chiave][0], lingua)


PREDEFINITO_SPENTI: frozenset[str] = frozenset({"voce_propri"})

_DI_EVENTO = {evento: chiave for chiave, (_, eventi) in INTERRUTTORI.items() for evento in eventi}


def interruttore_di(evento: str) -> str | None:
    """L'interruttore che comanda l'evento, o None se l'evento non ne ha (resta sempre acceso)."""
    return _DI_EVENTO.get(evento)


def acceso(evento: str, spenti: frozenset[str]) -> bool:
    chiave = interruttore_di(evento)
    return chiave is None or chiave not in spenti


def spenti_da_scelta(scelta: str, accesi: list[str] | None = None) -> frozenset[str]:
    """Gli interruttori spenti dopo una scelta: «tutto», «niente», «predefinito» o l'elenco degli accesi."""
    if scelta == "tutto":
        return frozenset()
    if scelta == "niente":
        return frozenset(INTERRUTTORI)
    if scelta == "predefinito":
        return PREDEFINITO_SPENTI
    return frozenset(INTERRUTTORI) - frozenset(accesi or ())
