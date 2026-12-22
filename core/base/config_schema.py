"""
core/base/config_schema.py
==========================
Il punto unico (D16) per le impostazioni che comandi e pannello web
cambiano allo stesso modo: accendere o spegnere un modulo e la lingua
del server. Valida, scrive (con lo storico) e avvisa il bot.
I ruoli del bot hanno già il loro punto unico: `core.command_access.imposta_ruolo`.
Funzioni coperte: SPEC §24.3 (NF-20, issue #91)
Dipende da: core/base/database.py, core/abbonamenti/premium.py (registro dei moduli), core/base/i18n.py
"""

from __future__ import annotations

import logging

import discord

from core.database import db
from core.backup_permessi_logic import SETTING_LIVELLO as SETTING_LIVELLO_BACKUP
from core.i18n import ErroreTesto, lingua_valida, lingue_disponibili, testo_guild
from core.moderation_opzioni import SETTING_RUOLI_IMMUNI
from core.premium import registry

logger = logging.getLogger("iyokai.config_schema")

# Moduli che difendono il server: accenderli o spegnerli è una mossa da livello SECURITY, e il proprietario
# del server ne viene avvisato. Un helper con la sola «Gestisci server» non deve poterli spegnere dal pannello.
MODULI_SICUREZZA = frozenset({"anti_nuke", "anti_raid", "verify", "spam_trap", "global_ban", "lockdown"})

# Chiavi che decidono chi può fare cosa: le cambia solo il proprietario del server (o un extra owner).
CHIAVI_SOLO_PROPRIETARIO = (SETTING_LIVELLO_BACKUP, SETTING_RUOLI_IMMUNI, "automod_parole_base")
# Impostazioni dei moduli di sicurezza in guild_config: senza, il modulo resta acceso ma non protegge.
PREFISSI_PROTETTI = ("verify_", "spam_trap_")


class ImpostazioneNonValida(ErroreTesto):
    """
    Valore rifiutato. Porta la chiave del testo (prefisso `impval_`) e i suoi valori: chi la mostra la traduce con
    `testo_errore(errore, lingua)` (i comandi nella lingua di chi legge, il pannello web in italiano, D152).
    """


def valida_modulo(nome: str) -> str:
    """Il nome di un modulo registrato. Rifiuta i nomi sconosciuti."""
    if not isinstance(nome, str) or registry.get(nome) is None:
        raise ImpostazioneNonValida("impval_modulo_inesistente")
    return nome


def valida_lingua(codice: str) -> str:
    """Una delle lingue del bot con testi tradotti."""
    if not lingua_valida(codice):
        raise ImpostazioneNonValida("impval_lingua", elenco=", ".join(lingue_disponibili()))
    return codice


async def imposta_modulo(client, guild_id: int, nome: str, attivo: bool, changed_by: int | None) -> bool:
    """
    Accende o spegne un modulo. Scrive solo se lo stato cambia davvero
    (lo storico non si riempie di rumore) ed emette `modules_updated`.
    Restituisce True se ha cambiato qualcosa.
    Per i moduli di sicurezza (`MODULI_SICUREZZA`) chi cambia deve avere il livello SECURITY nel server in questo
    momento, altrimenti `ImpostazioneNonValida` e non si scrive niente; se il cambio riesce, il proprietario del
    server riceve un avviso. `changed_by` None = il sistema (nessun controllo).
    """
    valida_modulo(nome)
    attivo = bool(attivo)
    if await db.is_module_active_for_guild(guild_id, nome) == attivo:
        return False
    guild = None
    if nome in MODULI_SICUREZZA and changed_by is not None:
        guild = client.get_guild(guild_id) if client is not None else None
        if guild is None or not await _ha_livello_sicurezza(guild, changed_by):
            raise ImpostazioneNonValida("impval_sicurezza_admin")
    await db.set_module_active_for_guild(guild_id, nome, attivo, changed_by=changed_by)
    if client is not None:
        client.dispatch("modules_updated", guild_id, nome, attivo, changed_by)
    if guild is not None:
        await _avvisa_proprietario(guild, nome, attivo, changed_by)
    return True


async def _ha_livello_sicurezza(guild: discord.Guild, user_id: int) -> bool:
    from core.command_access import ha_livello_sicurezza
    from core.panel_bridge import membro_del_server

    return await ha_livello_sicurezza(guild, await membro_del_server(guild, user_id))


async def _avvisa_proprietario(guild: discord.Guild, nome: str, attivo: bool, changed_by: int) -> None:
    """Un messaggio al proprietario del server per ogni modulo di sicurezza cambiato da un altro. Mai un errore."""
    if changed_by == guild.owner_id:
        return
    try:
        proprietario = guild.owner or await guild.fetch_member(guild.owner_id)
        stato = await testo_guild(guild, "sicurezza_modulo_acceso" if attivo else "sicurezza_modulo_spento")
        await proprietario.send(
            await testo_guild(guild, "sicurezza_modulo_cambiato", modulo=nome, stato=stato, utente=f"<@{changed_by}>", server=discord.utils.escape_markdown(guild.name)),
            allowed_mentions=discord.AllowedMentions.none(),
        )
    except (discord.HTTPException, AttributeError):
        logger.warning("Avviso al proprietario del server %s non consegnato.", guild.id)


async def imposta_lingua_server(guild_id: int, codice: str, changed_by: int | None) -> str:
    """Salva la lingua del server (con lo storico) e la restituisce."""
    valida_lingua(codice)
    await db.set_guild_language(guild_id, codice, changed_by=changed_by)
    return codice


# ----------------------------------------------------------------------
# Reset, import e rollback: scrivono in blocco, ma non spengono le protezioni
# ----------------------------------------------------------------------
async def puo_togliere_protezioni(guild: discord.Guild, user_id: int) -> bool:
    """Solo il proprietario del server o un extra owner: un account admin rubato non deve bastare."""
    if user_id == guild.owner_id:
        return True
    from core.repositories.security_repo import security_repo
    from core.security_logic import is_extra_owner

    return is_extra_owner(user_id, (await security_repo.get_settings(guild.id)).anti_nuke)


def _tieni(prima: dict, dopo: dict, chiavi, normale) -> list[str]:
    """Rimette in `dopo` il valore di `prima` per le `chiavi` che cambierebbero; restituisce quali."""
    rimaste = []
    for chiave in sorted(chiavi):
        if normale(prima.get(chiave)) == normale(dopo.get(chiave)):
            continue
        rimaste.append(chiave)
        if chiave in prima:
            dopo[chiave] = prima[chiave]
        else:
            dopo.pop(chiave, None)
    return rimaste


async def proteggi_configurazione(guild, user_id: int, prima: dict, moduli: dict, settings: dict) -> tuple[dict, dict, list[str]]:
    """
    Moduli e impostazioni che `user_id` può davvero scrivere sopra la configurazione `prima`, e i nomi di ciò che
    resta com'era (vuoto per proprietario ed extra owner).
    """
    nuovi_moduli, nuove = dict(moduli), dict(settings)
    attuali = prima.get("settings", {})
    protette = {k for k in {*attuali, *nuove} if k in CHIAVI_SOLO_PROPRIETARIO or k.startswith(PREFISSI_PROTETTI)}
    rimasti = _tieni(prima.get("modules", {}), nuovi_moduli, MODULI_SICUREZZA, bool)
    rimasti += _tieni(attuali, nuove, protette, lambda valore: valore)
    if not rimasti or await puo_togliere_protezioni(guild, user_id):
        return moduli, settings, []
    return nuovi_moduli, nuove, rimasti


async def proteggi_rollback(guild, user_id: int, voce) -> tuple[dict | None, list[str]]:
    """
    Lo stesso controllo per il rollback della voce di storico `voce`. Restituisce (configurazione da ripristinare,
    nomi rimasti com'erano). La configurazione c'è solo per reset e import; per una voce singola, se l'elenco dei
    rimasti non è vuoto il rollback non va fatto.
    """
    attuale = await db.get_full_config(guild.id)
    moduli, settings = dict(attuale["modules"]), dict(attuale["settings"])
    vecchio = voce.old_value
    if voce.change_type == "module":
        moduli[voce.key_name] = bool(vecchio)
    elif voce.change_type == "setting" and voce.key_name != "language":
        settings.pop(voce.key_name, None)
        if vecchio is not None:
            settings[voce.key_name] = vecchio
    elif voce.change_type in ("reset", "import") and isinstance(vecchio, dict):
        if not (isinstance(vecchio.get("modules"), dict) and isinstance(vecchio.get("settings"), dict)):
            return None, []
        moduli, settings, rimasti = await proteggi_configurazione(
            guild, user_id, attuale, vecchio["modules"], vecchio["settings"]
        )
        return {**vecchio, "modules": moduli, "settings": settings}, rimasti
    return None, (await proteggi_configurazione(guild, user_id, attuale, moduli, settings))[2]


async def avvisa_protezioni_spente(guild, prima: dict, dopo: dict, changed_by: int) -> None:
    """DM al proprietario per ogni modulo di sicurezza spento da un altro (`prima` e `dopo`: stato dei moduli)."""
    for nome in sorted(MODULI_SICUREZZA):
        if prima.get(nome) and not dopo.get(nome):
            await _avvisa_proprietario(guild, nome, False, changed_by)


async def avvisa_copie_eliminate(guild, quante: int, changed_by: int) -> None:
    """DM al proprietario quando un altro (un extra owner) mette delle copie di backup nel cestino."""
    if changed_by == guild.owner_id or quante < 1:
        return
    try:
        proprietario = guild.owner or await guild.fetch_member(guild.owner_id)
        await proprietario.send(
            await testo_guild(guild, "backup_avviso_copie_eliminate", n=quante, utente=f"<@{changed_by}>", server=discord.utils.escape_markdown(guild.name)),
            allowed_mentions=discord.AllowedMentions.none(),
        )
    except (discord.HTTPException, AttributeError):
        logger.warning("Avviso al proprietario del server %s non consegnato.", guild.id)
