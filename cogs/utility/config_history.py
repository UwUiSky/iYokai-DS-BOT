"""
cogs/utility/config_history.py
==================================
Comandi /admin-bot-config: storico (con filtri, vista prima/dopo e CSV) e rollback
delle modifiche, reset, esporta/importa (con controllo dello schema prima di
scrivere) e lingua del server. È solo l'interfaccia comandi: legge e scrive con i metodi di
core/base/database.py. Nessun controllo "modulo attivo": deve funzionare
anche prima che qualunque modulo sia acceso, come /admin-bot setup attiva.
Funzioni coperte: SPEC §2.1, §2.3 (solo infrastruttura), §2.5, §2.6,
§2.7; REVIEW.md BUG-6, BUG-31, BUG-32; catalogo #122 (CFG-004, CFG-005), #128 (UTL-228: reset con «anche i dati»).
"""

from __future__ import annotations

import json
from datetime import datetime

import discord
from discord import app_commands
from discord.ext import commands

from cogs.utility.azzeramento_dati import ConfermaNomeModal, quando as quando_azz
from core.allegati_cancello import leggi_allegato
from core import azzeramento_dati_logic as azzeramento_logica
from core.command_groups import CogConGruppi, comando_di_gruppo
from core.config import config as config_bot
from core.command_access import (
    CHIAVI_RUOLI,
    TipoRuolo,
    errore_ruolo_bot,
    leggi_ruolo,
    ruolo_valido_per_server,
)
from core.database import db
from core.config_schema import (
    CHIAVI_SOLO_PROPRIETARIO,  # noqa: F401 - riesportata: lo schema della configurazione si legge da qui
    avvisa_protezioni_spente,
    imposta_lingua_server,
    proteggi_configurazione,
    proteggi_rollback,
)
from core.config_trasloco import (
    ServerNonPronto, errore_riferimenti, raccogli_riferimenti, rimappa_impostazioni,
)
from core.config_history_logic import (
    MAX_RIGHE_CSV,
    TIPI_MODIFICA,
    csv_storico,
    dettaglio_prima_dopo,
    fine_giornata,
    leggi_data,
)
from core.i18n import lingua_interazione, lingue_disponibili, t as tr, testo_per
from core.invio_file import FileTroppoGrande, invia_file_su_interazione
from core.modules_updated_logic import emetti_modules_updated, stato_moduli
from core.backup_permessi_logic import LIVELLI as LIVELLI_BACKUP
from core.premium import registry
from core.music_paese_logic import paese_valido
from core.music_sources import FONTI_DI_RICERCA
from core.moderation_opzioni import AZIONI_CON_DM, MAX_TIMEOUT, MIN_TIMEOUT
from core.spam_trap_logic import PUNIZIONI as PUNIZIONI_TRAPPOLA
from core.restore_batch_logic import MODE_CLASSIC_INVITE, MODE_ON_DEMAND_OAUTH, MODE_VERIFY_OAUTH
from core.ui_base import BaseView
from core.verify_paese_logic import paesi_validi



# Un export reale pesa pochi KB: oltre questo limite il file non è nostro.
MAX_IMPORT_BYTES = 256 * 1024

# Tipo atteso per ogni chiave di `guild_config.settings` (le chiavi sono
# le costanti SETTING_* dei cog). Una chiave nuova va aggiunta qui: un test
# controlla che non ne manchi nessuna. Le chiavi che decidono chi può fare cosa
# vanno anche in CHIAVI_SOLO_PROPRIETARIO.
SETTINGS_SCHEMA = {
    "log_channel_id": "id",
    "log_webhook": "bool",
    "log_webhook_utente": "bool",
    "progressi_attivi": "bool",
    "progressi_obiettivo_server": "int_50_100000",
    "mod_log_channel_id": "id",
    "report_channel_id": "id",
    "custom_command_requests_channel_id": "id",
    "tag_ruolo_creatori": "id",
    "inviti_eta_minima_giorni": "int_0_365",
    "inviti_rientri_finti": "bool",
    "suggestions_channel_id": "id",
    "suggestions_decided_channel_id": "id",
    "ticket_category_id": "id",
    "ticket_support_role_id": "id",
    "ticket_support_role_ids": "lista_id",
    "spam_trap_staff_role_ids": "lista_id",
    "spam_trap_canali_extra": "lista_id",
    "appelli_channel_id": "id",
    "isolamento_role_id": "id",
    "isolamento_channel_id": "id",
    "verify_unverified_role_id": "id",
    "verify_extra_role_ids": "lista_id",
    "verify_captcha_tipo": "captcha_tipo",
    "verify_alt_ruolo_id": "id",
    "verify_dm_ingresso": "bool",
    "mod_registro_chat": "bool",
    "mod_aspetto_casi": "aspetto_casi",
    "mod_storico_nomi": "bool",
    "mod_persistenza": "bool",
    "mod_avviso_canale_id": "id",
    "automod_emergenza": "automod_emergenza",
    "verify_testo_pagina": "testo_1500",
    "verify_captcha_lunghezza": "int_4_8",
    "verify_captcha_misura": "captcha_misura",
    "verify_captcha_colore": "colore",
    "appelli_timeout": "bool",
    "verify_log_compatto": "bool",
    "verify_promemoria_minuti": "int_0_1440",
    "verify_scadenza_minuti": "int_0_1440",
    "verify_azione_scadenza": "azione_verifica",
    "verify_azione_fallita": "azione_verifica",
    "verify_solo_sospetti": "bool",
    "verify_azione_eta": "azione_eta",
    "verify_sospesa_fino": "epoch",
    # VPN e proxy nella verifica web (core/verifica/verify_vpn_staff.py, D64); di base acceso
    "verify_blocca_vpn": "bool",
    "verify_condividi_nome": "bool",  # D65: farsi nominare negli avvisi degli altri server
    # Paese dell'account nella verifica web (core/verifica/verify_paese_staff.py, D53)
    "verify_paesi": "paesi_iso",
    "verify_paesi_soglia": "int_0_200",
    "verify_paesi_minuti": "int_1_1440",
    "verify_paesi_canale_id": "id",
    "mute_role_id": "id",
    "admin_role_id": "id",
    "mod_role_id": "id",
    "modban_role_id": "id",
    "backup_restore_mode": "modalita_restore",
    "backup_auto_invite_on_join": "bool",
    "backup_livello_permessi": "livello_backup",
    "logging_soundboard_watermark": "data_iso",
    "music_max_volume": "int_0_200",
    "ticket_max_per_utente": "int_1_5",
    "music_max_track_minutes": "int_0_1440",
    "music_stay_when_queue_ends": "bool",
    "music_allowed_voice_channel_id": "id",
    "music_banned_words": "testo_300",
    "music_idle_minutes": "int_0_60",
    "music_known_sites_only": "bool",
    "music_default_search": "fonte_ricerca",
    "music_queue_mode": "modo_coda",
    "music_fallback_playlist": "testo_300",
    "music_daily_playlist": "bool",
    "music_persist_queue": "bool",
    "music_audio_only": "bool",  # MUS-016
    "negozio_web": "bool",  # ECO-080
    "ticket_roblox": "bool",
    "voicetemp_scorta": "bool",
    "music_announce": "bool",
    "music_announce_channel_id": "id",
    "music_jukebox_price": "int_0_100000",
    "music_dj_mode": "bool",
    "music_dj_role_id": "id",
    "music_skip_vote_percent": "int_1_100",
    "music_empty_pause": "bool",
    "music_bot_status": "bool",
    "music_search_country": "paese_iso",
    "fun_immagini_post": "bool",
    "fun_gif_cerca": "bool",
    "fun_telefono": "bool",
    # Politica dei comandi (core/comandi/command_policy.py)
    "policy_comandi_off": "lista_comandi",
    "policy_canali_ok": "lista_id",
    "policy_canali_no": "lista_id",
    "policy_ignora_ruoli": "lista_id",
    "policy_ignora_utenti": "lista_id",
    "policy_ruoli_richiesti": "mappa_ruoli",
    # Risposte del server (core/base/risposte_server.py, CFG-013, CFG-014, CFG-033)
    "risposte_effimere": "bool",
    "risposte_cancella_secondi": "int_0_600",
    "colore_successo": "colore",
    "colore_errore": "colore",
    "risposte_canale_bot": "id",
    "risposte_canale_bot_comandi": "lista_comandi",
    # Opzioni di moderazione (core/moderazione/moderation_opzioni.py)
    "mod_ban_giorni_messaggi": "int_0_7",
    "mod_timeout_predefinito": "durata_timeout",
    "mod_dm_spenti": "azioni_dm",
    "mod_ruoli_immuni": "lista_id",
    "mod_casi_esterni": "bool",
    "mod_avviso_warn_soglia": "int_0_200",
    "mod_scadenza_automod_giorni": "int_0_200",
    "mod_avviso_rientro": "bool",
    "mod_motivo_obbligatorio": "bool",
    "mod_anonimo": "bool",
    "mod_utente_vede_casi": "bool",
    "mod_conferma": "bool",
    "mod_risposte": "modalita_risposte_mod",
    "mod_risposte_secondi": "int_5_300",
    "mod_dm_testo_warn": "testo_1500",
    "mod_dm_testo_kick": "testo_1500",
    "mod_dm_testo_ban": "testo_1500",
    "mod_dm_testo_tempban": "testo_1500",
    "mod_dm_testo_softban": "testo_1500",
    "mod_dm_testo_timeout": "testo_1500",
    "mod_dm_testo_mute": "testo_1500",
    "spam_trap_punizione": "punizione_trappola",
    # Parole vietate dell'AutoMod (core/automod/automod_parole_opzioni.py)
    "automod_parole_base": "bool",
    "automod_parole_nick": "bool",
    "automod_nomi_dehoist": "bool",
    "automod_nomi_simboli": "bool",
    "automod_parole_proprie": "lista_parole",
    "automod_parole_lecite": "lista_parole",
    # Difesa dalle parole d'odio (core/moderazione/odio_opzioni.py, D35)
    "automod_avviso_attivo": "bool",
    "automod_avviso_testo": "testo_500",
    "odio_blocco_attivo": "bool",
    "odio_blocco_messaggio": "testo_150",
    "odio_richiami_soglia": "int_1_20",
    "odio_richiami_minuti": "int_1_1440",
    "odio_timeout_minuti": "int_1_40320",
    # Filtro immagini sospette (core/immagini/immagini_opzioni.py, D62)
    "immagini_filtro_attivo": "bool",
    "immagini_azione": "azione_immagini",
    "immagini_timeout_minuti": "int_1_40320",
    "immagini_canale_log_id": "id",
    # Tempo giornaliero della sandbox per le conversioni degli allegati (core/log/allegati_copia.py, D74)
    "sandbox_secondi_giorno": "int_0_3600",
    # Difesa dagli account rubati (core/sicurezza/account_rubato_opzioni.py, D67)
    "account_rubato_attivo": "bool",
    "account_rubato_minuti_uguali": "int_1_40320",
    "account_rubato_minuti_malevole": "int_1_40320",
    # Inviti e link personali (core/utilita/invite_links_logic.py)
    "inviti_log_channel_id": "id",
    "inviti_link_role_id": "id",
    "inviti_link_mode": "modalita_link_inviti",
}


MAX_ID_DISCORD = 2**63 - 1  # gli ID stanno in un BIGINT
MAX_ID_IN_LISTA = 250  # un server non ha più di 250 ruoli
MAX_NOMI_NEL_MESSAGGIO = 5


def _e_un_id(valore) -> bool:
    # bool è sottoclasse di int: True non è un ID.
    return isinstance(valore, int) and not isinstance(valore, bool) and 0 < valore <= MAX_ID_DISCORD


def _e_una_lista_di_id(valore) -> bool:
    return (
        isinstance(valore, list)
        and len(valore) <= MAX_ID_IN_LISTA
        and all(_e_un_id(elemento) for elemento in valore)
    )


def _e_una_data_iso(valore) -> bool:
    if not isinstance(valore, str) or not valore.isascii():
        return False
    try:
        datetime.fromisoformat(valore)
    except ValueError:
        return False
    return True


def _intero_tra(minimo: int, massimo: int):
    # bool è sottoclasse di int: True non è un numero valido.
    return lambda valore: (
        isinstance(valore, int) and not isinstance(valore, bool) and minimo <= valore <= massimo
    )


class DescrizioneTipo(str):
    """
    Come si descrive il valore giusto di un tipo. È una stringa (il testo italiano, come prima) che porta
    anche la chiave: `testo(lingua)` la scrive nella lingua di chi legge.
    """

    chiave: str
    valori: dict

    def __new__(cls, chiave: str, **valori):
        oggetto = super().__new__(cls, tr(chiave, "it", **valori))
        oggetto.chiave, oggetto.valori = chiave, valori
        return oggetto

    def testo(self, lingua: str | None = None) -> str:
        return tr(self.chiave, lingua, **self.valori)


_d = DescrizioneTipo


# Per ogni tipo di SETTINGS_SCHEMA: il controllo e come descriverlo.
CONTROLLI_PER_TIPO = {
    "id": (_e_un_id, _d("cfg_desc_id")),
    "lista_id": (_e_una_lista_di_id, _d("cfg_desc_lista_id")),
    "lista_comandi": (
        lambda valore: isinstance(valore, list)
        and len(valore) <= MAX_ID_IN_LISTA
        and all(isinstance(v, str) and 0 < len(v) <= 100 for v in valore),
        _d("cfg_desc_lista_comandi"),
    ),
    "mappa_ruoli": (
        lambda valore: isinstance(valore, dict)
        and len(valore) <= 100
        and all(
            isinstance(k, str) and 0 < len(k) <= 100 and _e_una_lista_di_id(v) and 0 < len(v) <= 10
            for k, v in valore.items()
        ),
        _d("cfg_desc_mappa_ruoli"),
    ),
    "bool": (lambda valore: isinstance(valore, bool), _d("cfg_desc_scelte", prime="true", ultima="false")),
    "modalita_link_inviti": (
        lambda valore: valore in ("tutti", "crea_invito", "ruolo", "spento"),
        _d("cfg_desc_scelte", prime="tutti, crea_invito, ruolo", ultima="spento"),
    ),
    "modalita_restore": (
        lambda valore: valore in (MODE_VERIFY_OAUTH, MODE_ON_DEMAND_OAUTH, MODE_CLASSIC_INVITE),
        _d("cfg_desc_modalita_restore"),
    ),
    "livello_backup": (lambda valore: valore in LIVELLI_BACKUP, _d("cfg_desc_scelte", prime="admin_tutto, admin_crea", ultima="solo_owner")),
    "captcha_tipo": (lambda valore: valore in ("testo", "immagine"), _d("cfg_desc_scelte", prime="«testo»", ultima="«immagine»")),
    "azione_verifica": (
        lambda valore: valore in ("niente", "quarantena", "kick", "ban"), _d("cfg_desc_scelte", prime="niente, quarantena, kick", ultima="ban")
    ),
    "paesi_iso": (paesi_validi, _d("cfg_desc_paesi_iso")),
    "azione_immagini": (lambda valore: valore in ("cancella", "avvisa", "timeout"), _d("cfg_desc_scelte", prime="cancella, avvisa", ultima="timeout")),
    "azione_eta": (lambda valore: valore in ("attendi", "kick"), _d("cfg_desc_scelte", prime="attendi", ultima="kick")),
    "epoch": (_intero_tra(0, 4_102_444_800), _d("cfg_desc_epoch")),
    "data_iso": (_e_una_data_iso, _d("cfg_desc_data_iso")),
    "automod_emergenza": (
        lambda valore: isinstance(valore, dict)
        and set(valore) <= {"menzioni_soglia", "menzioni_secondi", "menzioni_minuti", "panico", "panico_utenti"}
        and all(isinstance(v, (int, bool)) for v in valore.values()),
        _d("cfg_desc_automod_emergenza"),
    ),
    "aspetto_casi": (
        lambda valore: isinstance(valore, dict)
        and len(valore) <= 12
        and all(isinstance(k, str) and isinstance(v, dict) and len(v) <= 2 for k, v in valore.items()),
        _d("cfg_desc_aspetto_casi"),
    ),
    "int_4_8": (_intero_tra(4, 8), _d("cfg_desc_intero", minimo=4, massimo=8)),
    "captcha_misura": (lambda valore: valore in ("piccola", "media", "grande"), _d("cfg_desc_scelte", prime="piccola, media", ultima="grande")),
    "int_0_200": (_intero_tra(0, 200), _d("cfg_desc_intero", minimo=0, massimo=200)),
    "int_0_365": (_intero_tra(0, 365), _d("cfg_desc_intero", minimo=0, massimo=365)),
    "int_0_3600": (_intero_tra(0, 3600), _d("cfg_desc_intero", minimo=0, massimo=3600)),
    "int_0_600": (_intero_tra(0, 600), _d("cfg_desc_intero", minimo=0, massimo=600)),
    "colore": (_intero_tra(0, 0xFFFFFF), _d("cfg_desc_colore")),
    "int_1_5": (_intero_tra(1, 5), _d("cfg_desc_intero", minimo=1, massimo=5)),
    "int_0_60": (_intero_tra(0, 60), _d("cfg_desc_intero", minimo=0, massimo=60)),
    "testo_300": (lambda valore: isinstance(valore, str) and len(valore) <= 300, _d("cfg_desc_testo", n=300)),
    "testo_1500": (lambda valore: valore is None or (isinstance(valore, str) and len(valore) <= 1500), _d("cfg_desc_testo", n=1500)),
    "testo_500": (lambda valore: valore is None or (isinstance(valore, str) and len(valore) <= 500), _d("cfg_desc_testo", n=500)),
    "testo_150": (lambda valore: isinstance(valore, str) and len(valore) <= 150, _d("cfg_desc_testo", n=150)),
    "int_1_100": (_intero_tra(1, 100), _d("cfg_desc_intero", minimo=1, massimo=100)),
    "int_1_20": (_intero_tra(1, 20), _d("cfg_desc_intero", minimo=1, massimo=20)),
    "int_1_1440": (_intero_tra(1, 1440), _d("cfg_desc_intero", minimo=1, massimo=1440)),
    "int_1_40320": (_intero_tra(1, 40320), _d("cfg_desc_intero", minimo=1, massimo=40320)),
    "int_0_1440": (_intero_tra(0, 1440), _d("cfg_desc_intero", minimo=0, massimo=1440)),
    "modalita_risposte_mod": (
        lambda valore: valore in ("normale", "compatta", "cancella-dopo"), _d("cfg_desc_scelte", prime="normale, compatta", ultima="cancella-dopo")
    ),
    "paese_iso": (lambda valore: paese_valido(valore) is not None, _d("cfg_desc_paese_iso")),
    "modo_coda": (lambda valore: valore in ("normale", "equa"), _d("cfg_desc_scelte", prime="normale", ultima="equa")),
    "fonte_ricerca": (lambda valore: valore in FONTI_DI_RICERCA, ", ".join(FONTI_DI_RICERCA)),
    "int_5_300": (_intero_tra(5, 300), _d("cfg_desc_intero", minimo=5, massimo=300)),
    "int_0_7": (_intero_tra(0, 7), _d("cfg_desc_intero", minimo=0, massimo=7)),
    "int_0_100000": (_intero_tra(0, 100_000), _d("cfg_desc_intero", minimo=0, massimo=100000)),
    "int_50_100000": (_intero_tra(50, 100_000), _d("cfg_desc_intero", minimo=50, massimo=100000)),
    "punizione_trappola": (lambda valore: valore in PUNIZIONI_TRAPPOLA, ", ".join(PUNIZIONI_TRAPPOLA)),
    "durata_timeout": (_intero_tra(MIN_TIMEOUT, MAX_TIMEOUT), _d("cfg_desc_durata_timeout", minimo=60, massimo=2419200, giorni=28)),
    "lista_parole": (
        lambda valore: isinstance(valore, list)
        and len(valore) <= 100
        and all(isinstance(v, str) and 0 < len(v) <= 60 for v in valore),
        _d("cfg_desc_lista_parole", n=100, lunghezza=60),
    ),
    "azioni_dm": (
        lambda valore: isinstance(valore, list) and all(v in AZIONI_CON_DM for v in valore),
        _d("cfg_desc_azioni_dm", elenco=", ".join(AZIONI_CON_DM)),
    ),
}


def _elenco_nomi(nomi, lingua: str = "it") -> str:
    """
    Primi nomi di un elenco, resi innocui per un messaggio Discord: solo
    ASCII (niente \\u0000 o surrogati isolati), accorciati, senza backtick.
    """
    nomi = list(nomi)
    mostrati = [
        ascii(str(nome)[:40]).replace("`", "'") for nome in nomi[:MAX_NOMI_NEL_MESSAGGIO]
    ]
    altri = len(nomi) - len(mostrati)
    return ", ".join(mostrati) + (tr("cfg_e_altri", lingua, n=altri) if altri > 0 else "")


def _errore_settings(settings: dict, lingua: str = "it") -> str | None:
    sconosciute = [chiave for chiave in settings if chiave not in SETTINGS_SCHEMA]
    if sconosciute:
        return tr("cfg_err_chiavi_sconosciute", lingua, elenco=_elenco_nomi(sconosciute, lingua))
    for chiave, valore in settings.items():
        controllo, descrizione = CONTROLLI_PER_TIPO[SETTINGS_SCHEMA[chiave]]
        if not controllo(valore):
            return tr("cfg_err_valore", lingua, chiave=chiave, descrizione=descrizione.testo(lingua) if isinstance(descrizione, DescrizioneTipo) else descrizione)
    return None


def errore_ruoli_del_bot(guild: discord.Guild, settings: dict, lingua: str = "it") -> str | None:
    """
    Le chiavi dei ruoli admin/mod/modban devono essere ruoli veri di
    QUESTO server: l'id del server (@everyone) farebbe passare tutti.
    """
    for chiave in CHIAVI_RUOLI:
        if chiave in settings and not ruolo_valido_per_server(guild, settings[chiave]):
            return tr("cfg_err_ruolo", lingua, chiave=chiave)
    return None


async def errore_cambio_ruolo_admin(guild: discord.Guild, autore, settings: dict, lingua: str = "it") -> str | None:
    """
    D28 e blocco A: un ruolo admin, mod o ban del bot nuovo lo sceglie solo chi ha già il permesso che quel
    ruolo darebbe (o il proprietario). Un ruolo assente nel file si toglie, e toglierlo non apre nulla.
    """
    for tipo in TipoRuolo:
        nuovo = settings.get(tipo.value)
        if nuovo is None:
            continue
        errore = errore_ruolo_bot(guild, tipo, autore, await leggi_ruolo(guild.id, tipo), nuovo, lingua)
        if errore:
            return errore
    return None


async def testo_rimasti(lingua: str, rimasti: list[str]) -> str:
    """Cosa è rimasto com'era perché lo cambia solo il proprietario o un extra owner (vuoto se niente)."""
    if not rimasti:
        return ""
    return tr("cfg_rimasto_protetto", lingua, elenco=_elenco_nomi(rimasti, lingua))


def errore_schema_import(dati, lingua: str = "it") -> str | None:
    """
    Controlla lo schema di un file per /admin-bot-config import PRIMA di scrivere.
    Restituisce il motivo del rifiuto in italiano, oppure None se valido.
    Moduli e chiavi sconosciuti fanno rifiutare tutto il file (non
    vengono ignorati): meglio nessuna modifica che un import a metà.
    """
    if not isinstance(dati, dict) or not {"modules", "settings", "language"} <= dati.keys():
        return tr("cfg_err_formato", lingua)
    modules, settings, language = dati["modules"], dati["settings"], dati["language"]
    if not isinstance(modules, dict) or not all(
        isinstance(attivo, bool) for attivo in modules.values()
    ):
        return tr("cfg_err_modules_tipo", lingua)
    sconosciuti = [nome for nome in modules if registry.get(nome) is None]
    if sconosciuti:
        return tr("cfg_err_modules_sconosciuti", lingua, elenco=_elenco_nomi(sconosciuti, lingua))
    if not isinstance(settings, dict):
        return tr("cfg_err_settings_tipo", lingua)
    if not isinstance(language, str) or language not in lingue_disponibili():
        return tr("cfg_err_lingua", lingua, elenco=", ".join(lingue_disponibili()))
    return _errore_settings(settings, lingua)


def _rifiuta_costante(nome: str):
    """json.loads accetta NaN e Infinity, che non sono JSON e PostgreSQL rifiuta."""
    raise ValueError(f"unsupported constant: {nome}")  # il file non è JSON: chi lo importa vede un testo generico


def leggi_json_import(grezzo: bytes):
    """
    Decodifica il file di /admin-bot-config import (UTF-8, BOM ammesso). Solleva
    ValueError o RecursionError se non è un JSON accettabile: NaN,
    interi smisurati, annidamento troppo profondo, byte non UTF-8.
    """
    return json.loads(grezzo.decode("utf-8-sig"), parse_constant=_rifiuta_costante)


# Limiti di Discord: 2000 caratteri per un messaggio, 4096 per la
# descrizione di un embed. Si resta un po' sotto.
MAX_CARATTERI_VALORE = 80
MAX_CARATTERI_CONFERMA = 1900
MAX_CARATTERI_STORICO = 3900


def _tronca(testo: str, massimo: int) -> str:
    return testo if len(testo) <= massimo else testo[: massimo - 1] + "…"


def _e_una_configurazione_intera(value) -> bool:
    """Il valore salvato nello storico da reset/import: tutta la configurazione."""
    return (
        isinstance(value, dict)
        and isinstance(value.get("modules"), dict)
        and isinstance(value.get("settings"), dict)
    )


def _format_value(value) -> str:
    """Un valore dello storico in poche parole: mai l'elenco intero."""
    if value is None:
        return "*(mai impostato)*"
    if _e_una_configurazione_intera(value):
        return f"*({len(value['modules'])} moduli, {len(value['settings'])} impostazioni)*"
    testo = str(value).replace("`", "'")  # un backtick chiuderebbe il blocco
    return f"`{_tronca(testo, MAX_CARATTERI_VALORE)}`"


def _chiavi_diverse(prima: dict, dopo: dict) -> list[str]:
    tutte = prima.keys() | dopo.keys()
    return sorted(chiave for chiave in tutte if prima.get(chiave) != dopo.get(chiave))


def _riassunto_cambi(nome: str, prima: dict, dopo: dict, lingua: str = "it") -> str:
    """Es. "32 moduli ('anti_nuke', 'automod' e altri 30)". `nome` è «moduli» o «impostazioni»."""
    diverse = _chiavi_diverse(prima, dopo)
    if not diverse:
        return tr(f"cfg_cambi_{nome}_zero", lingua)
    return tr(f"cfg_cambi_{nome}", lingua, n=len(diverse), elenco=_elenco_nomi(diverse, lingua))


def testo_conferma_rollback(entry, lingua: str = "it") -> str:
    """Domanda di conferma di /admin-bot-config rollback, sempre sotto il limite di Discord."""
    vecchio, nuovo = entry.old_value, entry.new_value
    if _e_una_configurazione_intera(vecchio) and _e_una_configurazione_intera(nuovo):
        testo = tr(
            "cfg_conferma_intera", lingua, tipo=entry.change_type,
            moduli=_riassunto_cambi("moduli", nuovo["modules"], vecchio["modules"], lingua),
            impostazioni=_riassunto_cambi("impostazioni", nuovo["settings"], vecchio["settings"], lingua),
            lingua_nuova=_format_value(nuovo.get("language")), lingua_vecchia=_format_value(vecchio.get("language")),
        )
    else:
        testo = tr(
            "cfg_conferma_voce", lingua, chiave=_tronca(entry.key_name, MAX_CARATTERI_VALORE),
            nuovo=_format_value(vecchio), vecchio=_format_value(nuovo),
        )
    return _tronca(testo, MAX_CARATTERI_CONFERMA)


def righe_storico(voci, lingua: str = "it") -> str:
    """
    Una riga per voce, dalla più recente. Se non stanno tutte nella
    descrizione di un embed ci si ferma prima e lo si dice.
    """
    righe, lunghezza = [], 0
    for voce in voci:
        autore = f"<@{voce.changed_by}>" if voce.changed_by else tr("cfg_storico_sconosciuto", lingua)
        riga = (
            f"`#{voce.id}` **{voce.change_type}** "
            f"`{_tronca(voce.key_name, MAX_CARATTERI_VALORE)}`: "
            f"{_format_value(voce.old_value)} → {_format_value(voce.new_value)} — {autore}"
        )
        if lunghezza + len(riga) + 1 > MAX_CARATTERI_STORICO:
            righe.append(tr("cfg_storico_altre", lingua, n=len(voci) - len(righe)))
            break
        righe.append(riga)
        lunghezza += len(riga) + 1
    return "\n".join(righe)


class RollbackConfirmView(BaseView):
    """
    Conferma a due passaggi (non persistente — è un'interazione breve
    legata a un singolo comando, non un pannello a vita lunga come i
    ticket o il verify: stesso ragionamento già fatto per
    AppealActionsView in cogs/security/spam_trap.py).
    """

    def __init__(self, entry_id: int, requested_by_id: int, lingua: str = "it") -> None:
        super().__init__(timeout=60)
        self.entry_id = entry_id
        self.requested_by_id = requested_by_id
        self.confirm.label = tr("cfg_btn_conferma_rollback", lingua)
        self.cancel.label = tr("cfg_btn_annulla", lingua)

    async def _errore_ruoli_da_ripristinare(self, guild, autore, lingua: str = "it") -> str | None:
        """
        Il rollback non deve rimettere un ruolo del bot non valido (vedi
        errore_ruoli_del_bot), né un ruolo admin scelto da chi non può (D28).
        """
        entry = await db.get_config_history_entry(self.entry_id)
        if entry is None or guild is None:
            return None
        if entry.change_type == "setting" and entry.old_value is not None:
            da_ripristinare = {entry.key_name: entry.old_value}
        elif entry.change_type in ("reset", "import") and isinstance(entry.old_value, dict):
            impostazioni = entry.old_value.get("settings")
            da_ripristinare = impostazioni if isinstance(impostazioni, dict) else {}
        else:
            return None
        return (
            errore_ruoli_del_bot(guild, da_ripristinare, lingua)
            or await errore_cambio_ruolo_admin(guild, autore, da_ripristinare, lingua)
        )

    async def _protetto(self, interaction: discord.Interaction) -> tuple[dict | None, list[str]]:
        entry = await db.get_config_history_entry(self.entry_id)
        if entry is None or interaction.guild is None:
            return None, []
        return await proteggi_rollback(interaction.guild, interaction.user.id, entry)

    @discord.ui.button(style=discord.ButtonStyle.danger)
    async def confirm(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        if interaction.user.id != self.requested_by_id:
            await interaction.response.send_message(
                await testo_per(interaction, "cfg_solo_chi_chiede_rollback_conferma"), ephemeral=True
            )
            return

        lingua = await lingua_interazione(interaction)
        errore = await self._errore_ruoli_da_ripristinare(interaction.guild, interaction.user, lingua)
        sostituto, rimasti = await self._protetto(interaction)
        if errore is None and rimasti and sostituto is None:
            errore = await testo_rimasti(lingua, rimasti)
        if errore is not None:
            for child in self.children:
                child.disabled = True
            self.stop()
            await interaction.response.edit_message(content=f"❌ {errore}", view=self)
            return

        # M 10.13: il rollback può cambiare più moduli (reset/import): si
        # confronta lo stato prima e dopo per emettere `modules_updated`.
        guild_id = interaction.guild.id if interaction.guild else None
        prima = await stato_moduli(db, guild_id) if guild_id else {}
        riuscito = await db.rollback_config_change(
            self.entry_id, rolled_back_by=interaction.user.id, configurazione=sostituto
        )
        if riuscito and guild_id:
            dopo = await stato_moduli(db, guild_id)
            emetti_modules_updated(interaction.client, guild_id, prima, dopo, interaction.user.id)
            await avvisa_protezioni_spente(interaction.guild, prima, dopo, interaction.user.id)
        for child in self.children:
            child.disabled = True
        self.stop()

        if riuscito:
            nota = await testo_rimasti(lingua, rimasti)
            await interaction.response.edit_message(
                content="\n".join(filter(None, [await testo_per(interaction, "cfg_rollback_fatto"), nota])), view=self
            )
        else:
            await interaction.response.edit_message(
                content=await testo_per(interaction, "cfg_rollback_impossibile"), view=self
            )

    @discord.ui.button(style=discord.ButtonStyle.secondary)
    async def cancel(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        if interaction.user.id != self.requested_by_id:
            await interaction.response.send_message(
                await testo_per(interaction, "cfg_solo_chi_chiede_rollback_annulla"), ephemeral=True
            )
            return
        for child in self.children:
            child.disabled = True
        self.stop()
        await interaction.response.edit_message(content=await testo_per(interaction, "cfg_rollback_annullato"), view=self)


class ResetConfirmView(BaseView):
    """
    SPEC.md §2.1: conferma a due passaggi, stesso schema di
    RollbackConfirmView — un reset disattiva TUTTI i moduli e
    svuota tutte le settings, non un'azione da eseguire per errore
    con un solo click.
    """

    def __init__(self, guild_id: int, requested_by_id: int, lingua: str = "it") -> None:
        super().__init__(timeout=60)
        self.guild_id = guild_id
        self.requested_by_id = requested_by_id
        self.confirm.label = tr("cfg_btn_conferma_reset", lingua)
        self.cancel.label = tr("cfg_btn_annulla", lingua)

    @discord.ui.button(style=discord.ButtonStyle.danger)
    async def confirm(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        if interaction.user.id != self.requested_by_id:
            await interaction.response.send_message(
                await testo_per(interaction, "cfg_solo_chi_chiede_reset_conferma"), ephemeral=True
            )
            return

        prima = await stato_moduli(db, self.guild_id)
        moduli, settings, rimasti = await proteggi_configurazione(
            interaction.guild, interaction.user.id, await db.get_full_config(self.guild_id), {}, {}
        )
        await db.reset_guild_config(self.guild_id, changed_by=interaction.user.id, modules=moduli, settings=settings)
        dopo = await stato_moduli(db, self.guild_id)
        emetti_modules_updated(interaction.client, self.guild_id, prima, dopo, interaction.user.id)
        await avvisa_protezioni_spente(interaction.guild, prima, dopo, interaction.user.id)
        for child in self.children:
            child.disabled = True
        self.stop()
        nota = await testo_rimasti(await lingua_interazione(interaction), rimasti)
        await interaction.response.edit_message(
            content="\n".join(filter(None, [await testo_per(interaction, "cfg_reset_fatto"), nota])),
            view=self,
        )

    @discord.ui.button(style=discord.ButtonStyle.secondary)
    async def cancel(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        if interaction.user.id != self.requested_by_id:
            await interaction.response.send_message(
                await testo_per(interaction, "cfg_solo_chi_chiede_reset_annulla"), ephemeral=True
            )
            return
        for child in self.children:
            child.disabled = True
        self.stop()
        await interaction.response.edit_message(content=await testo_per(interaction, "cfg_reset_annullato"), view=self)


class ConfigHistoryCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @comando_di_gruppo(
        "admin-bot-config",
        nome="history",
        descrizione="Mostra le ultime modifiche alla configurazione.",
    )
    @app_commands.describe(
        limit="Quante voci mostrare (default 10, massimo 25)",
        chi="Solo le modifiche fatte da questa persona",
        tipo="Solo questo tipo di modifica",
        dal="Dal giorno (es. 2026-10-01 o 01/10/2026)",
        al="Fino al giorno compreso (stesso formato)",
        voce="Numero di una voce: mostra il valore prima e dopo",
        come_csv="Scarica le voci trovate (fino a 5000) come file CSV",
    )
    @app_commands.choices(tipo=[app_commands.Choice(name=n, value=n) for n in TIPI_MODIFICA])
    async def history(
        self,
        interaction: discord.Interaction,
        limit: app_commands.Range[int, 1, 25] = 10,
        chi: discord.Member | None = None,
        tipo: app_commands.Choice[str] | None = None,
        dal: app_commands.Range[str, 1, 20] | None = None,
        al: app_commands.Range[str, 1, 20] | None = None,
        voce: app_commands.Range[int, 1, 2**53 - 1] | None = None,
        come_csv: bool = False,
    ) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "accesso_solo_server"), ephemeral=True
            )
            return

        if voce is not None:
            entry = await db.get_config_history_entry(voce)
            if entry is None or entry.guild_id != guild.id:  # mai la voce di un altro server
                await interaction.response.send_message(await testo_per(interaction, "cfg_voce_non_trovata"), ephemeral=True)
                return
            await interaction.response.send_message(dettaglio_prima_dopo(entry), ephemeral=True)
            return

        data_dal, data_al = leggi_data(dal), leggi_data(al)
        if (dal and data_dal is None) or (al and data_al is None):
            await interaction.response.send_message(
                await testo_per(interaction, "cfg_data_non_valida"), ephemeral=True
            )
            return
        voci = await db.get_config_history_filtrato(
            guild.id,
            limit=MAX_RIGHE_CSV if come_csv else limit,
            changed_by=chi.id if chi else None,
            change_type=tipo.value if tipo else None,
            dal=data_dal,
            prima_del=fine_giornata(data_al) if data_al else None,
        )
        if not voci:
            await interaction.response.send_message(
                await testo_per(interaction, "cfg_nessuna_modifica"), ephemeral=True
            )
            return

        if come_csv:
            try:
                await invia_file_su_interazione(
                    interaction,
                    csv_storico(voci),
                    f"iyokai-storico-{guild.id}.csv",
                    contenuto=f"{len(voci)} modifiche.",
                    dividi=True,
                    ephemeral=True,
                )
            except FileTroppoGrande:
                await interaction.response.send_message(
                    await testo_per(interaction, "cfg_file_troppo_grande_filtri"), ephemeral=True
                )
            return

        embed = discord.Embed(
            title=await testo_per(interaction, "confighistor_storico_configurazione"),
            description=righe_storico(voci, await lingua_interazione(interaction)),
            color=discord.Color.blurple(),
        )
        embed.set_footer(text=await testo_per(interaction, "confighistor_admin_config_rollback_id_annulla"))
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @comando_di_gruppo(
        "admin-bot-config",
        nome="rollback",
        descrizione="Ripristina il valore precedente di una modifica.",
    )
    @app_commands.describe(entry_id="ID della voce di storico (mostrato da /admin-bot-config history)")
    async def rollback(self, interaction: discord.Interaction, entry_id: int) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "accesso_solo_server"), ephemeral=True
            )
            return

        entry = await db.get_config_history_entry(entry_id)
        if entry is None or entry.guild_id != guild.id:
            await interaction.response.send_message(
                await testo_per(interaction, "cfg_voce_id_non_trovata"),
                ephemeral=True,
            )
            return

        view = RollbackConfirmView(entry_id, interaction.user.id, await lingua_interazione(interaction))
        await interaction.response.send_message(
            testo_conferma_rollback(entry, await lingua_interazione(interaction)),
            view=view,
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-bot-config",
        nome="reset",
        descrizione="Azzera la configurazione di questo server (e, a richiesta, tutti i dati dopo 30 giorni).",
    )
    @app_commands.describe(
        anche_i_dati="Solo il proprietario del server: chiede di cancellare TUTTI i dati del bot dopo 30 giorni",
        annulla_dati="Annulla la richiesta di cancellazione dei dati (proprietario del server o del bot)",
    )
    async def reset(
        self, interaction: discord.Interaction, anche_i_dati: bool = False, annulla_dati: bool = False
    ) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "accesso_solo_server"), ephemeral=True
            )
            return

        if annulla_dati or anche_i_dati:
            await self._reset_dati(interaction, guild, annulla=annulla_dati)
            return

        view = ResetConfirmView(guild.id, interaction.user.id, await lingua_interazione(interaction))
        await interaction.response.send_message(
            await testo_per(interaction, "cfg_reset_chiedi"),
            view=view,
            ephemeral=True,
        )

    async def _reset_dati(self, interaction: discord.Interaction, guild: discord.Guild, *, annulla: bool) -> None:
        """UTL-228: richiesta, stato, conferma del nuovo proprietario o annullamento dell'azzeramento dei dati."""
        corrente = await azzeramento_logica.azzeramento_repo.get(guild.id)
        if annulla:
            try:
                tolta = await azzeramento_logica.annulla(guild.id, interaction.user.id, guild.owner_id, config_bot.OWNER_ID)
            except PermissionError:
                await interaction.response.send_message(await testo_per(interaction, "az_non_puoi_annullare"), ephemeral=True)
                return
            chiave = "az_annullata" if tolta is not None else "az_nessuna_richiesta"
            await interaction.response.send_message(await testo_per(interaction, chiave), ephemeral=True)
            return
        if not azzeramento_logica.puo_chiedere(interaction.user.id, guild.owner_id):
            # Un admin può solo vedere lo stato: mai chiedere né confermare.
            if corrente is None:
                chiave = "az_solo_proprietario"
            else:
                chiave = "az_stato_sospesa" if corrente.stato == azzeramento_logica.STATO_SOSPESA else "az_stato_attiva"
            testo = await testo_per(interaction, chiave, quando=quando_azz(corrente.esegui_il) if corrente else "")
            await interaction.response.send_message(testo, ephemeral=True)
            return
        if corrente is not None and corrente.stato == azzeramento_logica.STATO_ATTIVA:
            await interaction.response.send_message(
                await testo_per(interaction, "az_stato_attiva", quando=quando_azz(corrente.esegui_il)), ephemeral=True
            )
            return
        riprendi = corrente is not None  # sospesa: il nuovo proprietario deve confermare
        modale = ConfermaNomeModal(
            await testo_per(interaction, "az_modal_titolo"),
            await testo_per(interaction, "az_modal_nome"),
            riprendi=riprendi,
        )
        await interaction.response.send_modal(modale)

    @comando_di_gruppo(
        "admin-bot-config",
        nome="export",
        descrizione="Esporta la configurazione di questo server in un file.",
    )
    async def export(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "accesso_solo_server"), ephemeral=True
            )
            return

        config = await db.get_full_config(guild.id)
        # #136: l'import rifiuta `null` (anche dentro le liste) e le chiavi
        # fuori schema: l'export le toglie, "vuota" e "assente" sono uguali.
        config["settings"] = {
            chiave: ([e for e in valore if e is not None] if isinstance(valore, list) else valore)
            for chiave, valore in config["settings"].items()
            if valore is not None and chiave in SETTINGS_SCHEMA
        }
        # CFG-043: il nome di ogni canale e ruolo citato, per ritrovarli sul server di arrivo.
        config["riferimenti"] = raccogli_riferimenti(config["settings"], guild)
        contenuto = json.dumps(config, indent=2, ensure_ascii=False)
        try:
            # Un export che non sta in un file non si divide: l'import vuole un file solo.
            await invia_file_su_interazione(
                interaction,
                contenuto.encode("utf-8"),
                f"iyokai-config-{guild.id}.json",
                contenuto=await testo_per(interaction, "cfg_export_fatto"),
                dividi=False,
                ephemeral=True,
            )
        except FileTroppoGrande:
            await interaction.response.send_message(
                await testo_per(interaction, "cfg_export_troppo_grande"),
                ephemeral=True,
            )

    @comando_di_gruppo(
        "admin-bot-config",
        nome="import",
        descrizione="Importa una configurazione da un file esportato con /admin-bot-config export.",
    )
    @app_commands.describe(file="Il file .json prodotto da /admin-bot-config export")
    async def import_config(
        self, interaction: discord.Interaction, file: discord.Attachment
    ) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "accesso_solo_server"), ephemeral=True
            )
            return

        if file.size > MAX_IMPORT_BYTES:
            await interaction.response.send_message(
                await testo_per(interaction, "cfg_import_troppo_grande"),
                ephemeral=True,
            )
            return

        grezzo = await leggi_allegato(file)
        try:
            dati = leggi_json_import(grezzo)
        except (ValueError, RecursionError):
            await interaction.response.send_message(
                await testo_per(interaction, "cfg_import_json_non_valido"),
                ephemeral=True,
            )
            return

        lingua_imp = await lingua_interazione(interaction)
        errore = errore_schema_import(dati, lingua_imp) or errore_riferimenti(dati.get("riferimenti"), lingua_imp)
        if errore is not None:
            await interaction.response.send_message(f"❌ {errore}", ephemeral=True)
            return

        # CFG-043: mai ID che qui non esistono. Si controlla DOPO la rimappa: i ruoli del bot e i permessi
        # si valutano sui valori che verrebbero scritti davvero.
        try:
            rimappa = rimappa_impostazioni(guild, dati["settings"], dati.get("riferimenti"))
        except ServerNonPronto:
            await interaction.response.send_message(await testo_per(interaction, "cfg_pulizia_non_pronto"), ephemeral=True)
            return
        # Un ruolo del bot che non si ritrova resta com'era nel file, così il controllo lo rifiuta (come prima).
        da_controllare = {
            k: rimappa.settings.get(k, v) for k, v in dati["settings"].items() if k in CHIAVI_RUOLI
        }
        errore = errore_ruoli_del_bot(guild, da_controllare, lingua_imp)
        if errore is not None:
            await interaction.response.send_message(f"❌ {errore}", ephemeral=True)
            return
        dati["modules"], dati["settings"], rimasti = await proteggi_configurazione(
            guild, interaction.user.id, await db.get_full_config(guild.id), dati["modules"], rimappa.settings
        )

        errore = (
            errore_ruoli_del_bot(guild, dati["settings"], lingua_imp)
            or await errore_cambio_ruolo_admin(guild, interaction.user, dati["settings"], lingua_imp)
        )
        if errore is not None:
            await interaction.response.send_message(f"❌ {errore}", ephemeral=True)
            return

        prima = await stato_moduli(db, guild.id)
        await db.import_full_config(
            guild.id,
            modules=dati["modules"],
            settings=dati["settings"],
            language=dati["language"],
            changed_by=interaction.user.id,
        )
        dopo = await stato_moduli(db, guild.id)
        emetti_modules_updated(interaction.client, guild.id, prima, dopo, interaction.user.id)
        await avvisa_protezioni_spente(guild, prima, dopo, interaction.user.id)
        await interaction.response.send_message(
            await testo_per(
                interaction, "cfg_import_fatto",
                moduli=len(dati["modules"]), impostazioni=len(dati["settings"]), lingua=dati["language"],
            )
            + (
                await testo_per(interaction, "cfg_import_rimappa", rimappati=rimappa.rimappati, tolti=rimappa.tolti)
                if rimappa.rimappati or rimappa.tolti
                else ""
            )
            + ("\n" + await testo_rimasti(lingua_imp, rimasti) if rimasti else ""),
            ephemeral=True,
        )

    # ================================================================
    # SPEC.md §2.3 — Lingua per server
    # ================================================================
    @comando_di_gruppo(
        "admin-bot",
        nome="show",
        descrizione="Mostra la lingua impostata per questo server.",
        sottogruppo=("lingua", "Lingua del server"),
    )
    async def language_show(self, interaction: discord.Interaction) -> None:
        if interaction.guild is None:
            return
        lingua = await db.get_guild_language(interaction.guild.id)
        mia = await lingua_interazione(interaction)
        await interaction.response.send_message(tr("lingua_attuale_server", mia, lingua=lingua), ephemeral=True)

    @comando_di_gruppo(
        "admin-bot",
        nome="set",
        descrizione="Imposta la lingua di questo server.",
        sottogruppo=("lingua", "Lingua del server"),
    )
    @app_commands.describe(language="Codice lingua")
    @app_commands.choices(
        language=[app_commands.Choice(name=n, value=v) for n, v in (("Italiano", "it"), ("English", "en"))]
    )
    async def language_set(
        self, interaction: discord.Interaction, language: app_commands.Choice[str]
    ) -> None:
        if interaction.guild is None:
            return
        await imposta_lingua_server(interaction.guild.id, language.value, interaction.user.id)
        await interaction.response.send_message(
            tr("lingua_server_impostata", language.value, lingua=language.value), ephemeral=True
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ConfigHistoryCog(bot))
