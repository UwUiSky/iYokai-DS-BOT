"""
core/web/panel_bridge.py
========================
Il ponte tra il pannello web e il bot. Il pannello gira nello stesso
processo del bot: legge i server dalla memoria del bot, controlla i
permessi a ogni richiesta e scrive SOLO dai punti unici dei comandi
(D16: `core.config_schema`, `core.command_access.imposta_ruolo`).
Le cache del database si svuotano a ogni scrittura: il bot vede subito
il cambio, senza riavvio.
Anche i permessi dei gruppi di comandi per ruolo (#148): stato, link di
autorizzazione, risincronizzazione e revoca, dalle funzioni di
`core/comandi/command_permissions.py`. La verifica dalla pagina web (NF-21) passa di qui: impronte, doppi, poi gli
stessi controlli e ruoli del bottone di verifica. Il bot con marchio proprio (NF-38) passa dalle
stesse funzioni di `core/backup/whitelabel_bot.py` usate da `/admin-bot premium marchio`; l'aspetto del bot per
server (CFG-030) da `core/base/bot_aspetto.py`. La pagina «I miei dati» (#46) usa le funzioni di
`/utility privacy esporta|cancella`.
Funzioni coperte: SPEC §24.1–24.4, §24.2, §24.6, §24.7, C.4, C.5, §4.2, §4.3, §23.15 (NF-20, issue #91; NF-22, #93; NF-21, #92; #148; NF-38, #109; CFG-030, #122; #46)
"""

from __future__ import annotations

import logging
import time
from collections import OrderedDict

import discord

from core.command_access import (
    Livello,
    RuoloAdminNegato,
    RuoloBotNegato,
    TipoRuolo,
    decidi_accesso,
    imposta_ruolo,
    leggi_ruolo,
)
from core import alt_detection_logic as doppi_logica, web_panel_accesso as accesso
from core.command_search_logic import ComandoInfo, raccogli_comandi
from core.config import config
from core.config_history_logic import TIPI_MODIFICA
from core.config_impostazioni import SCHEDE, campi_modulo, imposta_impostazione, valori_modulo
from core.piani import ETICHETTE, LIVELLI
from core.config_schema import ImpostazioneNonValida, imposta_lingua_server, imposta_modulo
from core.data_registry import GIORNI_DOPO_USCITA, REGISTRO
from core.database import db
from core import i18n
from core.i18n import ErroreTesto, t
from core.premium import registry
from core.repositories.blacklist_repo import blacklist_repo
from core.repositories.fingerprint_repo import fingerprint_repo
from core.web_panel_logic import pannello_configurato, voci_privacy

logger = logging.getLogger("iyokai.panel_bridge")

MAX_RUOLI_MOSTRATI = 250
MAX_STORICO = 100
_DURATA_CACHE_COMANDI = 300.0
# Membri chiesti a Discord (non nella memoria del bot): tenuti poco, così ogni
# clic non diventa una chiamata all'API, ma un permesso tolto vale entro 30 secondi.
DURATA_CACHE_MEMBRI = 30.0
MAX_CACHE_MEMBRI = 1000
_cache_membri: OrderedDict[tuple[int, int], tuple[float, discord.Member | None]] = OrderedDict()

# Le chiavi dei testi dei tre ruoli del bot (la pagina li traduce nella lingua di chi guarda).
ETICHETTE_RUOLI = {
    TipoRuolo.ADMIN: "pw_ruolo_admin",
    TipoRuolo.MOD: "pw_ruolo_mod",
    TipoRuolo.MODBAN: "pw_ruolo_ban",
}


# ---------------------------------------------------------------- permessi
async def _membro(guild: discord.Guild, user_id: int, *, chiedi_a_discord: bool) -> discord.Member | None:
    membro = guild.get_member(user_id)
    if membro is not None or not chiedi_a_discord:
        return membro
    chiave = (guild.id, user_id)
    adesso = time.monotonic()
    salvato = _cache_membri.get(chiave)
    if salvato is not None and salvato[0] > adesso:
        return salvato[1]
    try:
        membro = await guild.fetch_member(user_id)
    except (discord.NotFound, discord.Forbidden, discord.HTTPException):
        membro = None
    _cache_membri.pop(chiave, None)
    _cache_membri[chiave] = (adesso + DURATA_CACHE_MEMBRI, membro)
    while len(_cache_membri) > MAX_CACHE_MEMBRI:
        _cache_membri.popitem(last=False)
    return membro


async def membro_del_server(guild: discord.Guild, user_id: int) -> discord.Member | None:
    """Il membro com'è ADESSO (dalla memoria del bot o da Discord, con la cache breve), o None."""
    return await _membro(guild, user_id, chiedi_a_discord=True)


async def puo_gestire(guild: discord.Guild, user_id: int, *, chiedi_a_discord: bool = True) -> bool:
    """
    Stessa regola dei comandi di `admin-…` (Livello.ADMIN): «Gestisci server»,
    il ruolo admin del bot o il proprietario del server. Si controlla a ogni
    richiesta, con lo stato attuale del server.
    """
    membro = await _membro(guild, user_id, chiedi_a_discord=chiedi_a_discord)
    if membro is None:
        return False
    ruolo_admin = await leggi_ruolo(guild.id, TipoRuolo.ADMIN)
    return decidi_accesso(
        Livello.ADMIN,
        user_id=user_id,
        owner_bot_id=config.OWNER_ID,
        guild_owner_id=guild.owner_id,
        permessi=membro.guild_permissions,
        ruoli_utente_ids=[r.id for r in membro.roles],
        ruolo_configurato_id=ruolo_admin,
        ruolo_esiste=ruolo_admin is not None and guild.get_role(ruolo_admin) is not None,
    )


async def e_bloccato(user_id: int | None) -> bool:
    """Chi è nella blacklist del bot (SEC-10) non usa niente dal sito, come per i comandi. L'owner del bot non si blocca."""
    if user_id is None or user_id == config.OWNER_ID:
        return False
    return await blacklist_repo.is_user_blacklisted(user_id)


async def livello_accesso(guild: discord.Guild, user_id: int, *, chiedi_a_discord: bool = True) -> str | None:
    """
    Il livello di chi chiede il pannello di questo server, ricalcolato a ogni richiesta (CFG-002):
    «admin» (come i comandi `admin-…`), «scrittura» o «lettura» (ruoli scelti dal server), oppure None.
    Chi è nella blacklist del bot non ha nessun livello, come per i comandi (SEC-10); l'owner del bot non si blocca.
    """
    if await e_bloccato(user_id):
        return None
    if await puo_gestire(guild, user_id, chiedi_a_discord=chiedi_a_discord):
        return accesso.ADMIN
    membro = await _membro(guild, user_id, chiedi_a_discord=chiedi_a_discord)
    if membro is None:
        return None
    return accesso.livello_da_ruoli({r.id for r in membro.roles}, await accesso.leggi_ruoli(guild.id))


def e_esente_politica(guild: discord.Guild, membro, user_id: int) -> bool:
    """Come la politica dei comandi: owner del bot, proprietario del server, «Gestisci server»."""
    permessi = getattr(membro, "guild_permissions", None)
    return user_id == config.OWNER_ID or user_id == guild.owner_id or bool(permessi is not None and permessi.manage_guild)


async def server_gestibile(
    bot, guild_id: int, user_id: int, *, richiesto: str = accesso.ADMIN, percorso: str | None = None
) -> discord.Guild | None:
    """
    Il server, solo se il bot c'è e l'utente ha ADESSO il livello richiesto. Per impostazione serve essere admin;
    il pannello chiede «lettura» per le pagine e «scrittura» per salvare. Se si passa il `percorso` della pagina,
    anche la politica dei comandi del server deve consentire la scrittura (CFG-027).
    """
    guild = bot.get_guild(guild_id)
    if guild is None:
        return None
    livello = await livello_accesso(guild, user_id)
    if not accesso.basta(livello, richiesto):
        return None
    if richiesto != accesso.LETTURA and percorso is not None:
        membro = await _membro(guild, user_id, chiedi_a_discord=True)
        gruppo = accesso.percorso_comando(percorso)
        if membro is None or await accesso.policy_blocca(
            guild, membro, gruppo, esente=e_esente_politica(guild, membro, user_id)
        ):
            return None
    return guild


async def server_gestibili(bot, user_id: int, *, minimo: str = accesso.ADMIN) -> list[discord.Guild]:
    """I server dove il bot c'è e l'utente ha almeno il livello `minimo` (solo dalla memoria del bot)."""
    risultato = []
    for guild in bot.guilds:
        if accesso.basta(await livello_accesso(guild, user_id, chiedi_a_discord=False), minimo):
            risultato.append(guild)
    return sorted(risultato, key=lambda g: g.name.lower())


# ----------------------------------------------------------------- lettura
async def stato_server(guild: discord.Guild) -> dict:
    """Moduli (per categoria), ruoli del bot e lingua del server."""
    moduli = []
    lingua = await i18n.lingua_server(guild.id)  # D177: nomi e descrizioni dei moduli nella lingua del server
    for modulo in registry.all_modules():
        moduli.append(
            {
                "nome": modulo.name,
                "titolo": modulo.nome_in(lingua),
                "descrizione": modulo.descrizione_in(lingua),
                "categoria": modulo.category,
                "premium": registry.is_module_premium(modulo.name),
                "attivo": await db.is_module_active_for_guild(guild.id, modulo.name),
            }
        )
    ruoli_bot = [
        {"tipo": tipo.name.lower(), "etichetta": ETICHETTE_RUOLI[tipo], "attuale": await leggi_ruolo(guild.id, tipo)}
        for tipo in TipoRuolo
    ]
    ruoli_server = [
        {"id": r.id, "nome": r.name}
        for r in sorted(guild.roles, key=lambda r: -r.position)
        if r.id != guild.id and not r.managed
    ][:MAX_RUOLI_MOSTRATI]
    return {
        "moduli": moduli,
        "ruoli_bot": ruoli_bot,
        "ruoli_server": ruoli_server,
        "lingua": await db.get_guild_language(guild.id),
    }


async def storico(guild_id: int, tipo: str | None = None) -> list:
    """Le ultime modifiche (comandi e pannello insieme: lo storico è uno solo)."""
    tipo = tipo if tipo in TIPI_MODIFICA else None
    return await db.get_config_history_filtrato(guild_id, limit=MAX_STORICO, change_type=tipo)


async def stato_premium(bot, guild: discord.Guild) -> dict:
    """Le stesse righe di `/admin-bot premium stato`, più il link al negozio di Discord."""
    from cogs.utility.premium_server import url_negozio
    from core.premium import get_guild_premium_breakdown
    from core.premium_status_logic import righe_stato_server
    from core.repositories.module_subscription_repo import module_subscription_repo

    dettaglio = await get_guild_premium_breakdown(guild.id, bot=bot)
    scadenze = [
        f"{s.module_name} fino al {s.expires_at.date().isoformat()}"
        for s in await module_subscription_repo.list_for_guild(guild.id)
    ]
    return {
        "righe": righe_stato_server(dettaglio, scadenze),
        "alpha": bool(config.PREMIUM_ALPHA_UNLOCK_ALL),
        "negozio": url_negozio(getattr(bot, "application_id", None)),
    }


_cache_comandi: tuple[float, int, list[ComandoInfo]] | None = None


def comandi_del_bot(bot) -> list[ComandoInfo]:
    """L'albero dei comandi (la stessa fonte della ricerca dei comandi nel bot), in memoria per 5 minuti."""
    global _cache_comandi
    adesso = time.monotonic()
    if _cache_comandi is not None and _cache_comandi[1] == id(bot) and _cache_comandi[0] > adesso:
        return _cache_comandi[2]
    comandi = sorted(raccogli_comandi(bot.tree.get_commands()), key=lambda c: c.percorso)
    _cache_comandi = (adesso + _DURATA_CACHE_COMANDI, id(bot), comandi)
    return comandi


# ---------------------------------------------------------------- scrittura
async def applica_modulo(bot, guild: discord.Guild, nome: str, attivo: bool, user_id: int) -> bool:
    return await imposta_modulo(bot, guild.id, nome, attivo, user_id)


def moduli_con_impostazioni() -> set[str]:
    return {nome for nome in SCHEDE if campi_modulo(nome)}


async def stato_modulo(guild: discord.Guild, nome: str, lingua: str = "it") -> list[dict]:
    return await valori_modulo(guild, nome, lingua)


async def applica_impostazione(guild: discord.Guild, nome: str, chiave: str, testo: str, user_id: int) -> bool:
    return await imposta_impostazione(guild, nome, chiave, testo, user_id)


async def applica_lingua(guild: discord.Guild, codice: str, user_id: int) -> str:
    return await imposta_lingua_server(guild.id, codice, user_id)


async def applica_ruolo(guild: discord.Guild, tipo_nome: str, ruolo_id: int | None, user_id: int) -> None:
    """
    `tipo_nome`: admin, mod o modban. `ruolo_id` None toglie il ruolo.
    Il ruolo admin nuovo richiede «Amministratore» o il proprietario (D28).
    """
    try:
        tipo = TipoRuolo[tipo_nome.upper()]
    except KeyError:
        raise ImpostazioneNonValida("impval_tipo_ruolo") from None
    ruolo = None
    if ruolo_id is not None:
        ruolo = guild.get_role(ruolo_id)
        if ruolo is None or ruolo.managed:
            raise ImpostazioneNonValida("impval_ruolo_inesistente")
    try:
        await imposta_ruolo(
            guild, tipo, ruolo, changed_by=user_id, autore=await _membro(guild, user_id, chiedi_a_discord=True)
        )
    except (RuoloAdminNegato, RuoloBotNegato):
        raise
    except ErroreTesto as errore:  # `imposta_ruolo`: stessa chiave e stessi valori, come errore del sistema delle impostazioni
        raise ImpostazioneNonValida(errore.chiave, **errore.valori) from None


# ------------------------------------------------------- verifica web (NF-21)
METODO_WEB = "web"
MODULO_VERIFY = "verify"


def link_verifica_web(guild_id: int, user_id: int) -> str | None:
    """Il link personale della verifica web, o None se il pannello non è acceso."""
    if not pannello_configurato(
        config.OAUTH2_CLIENT_ID, config.OAUTH2_CLIENT_SECRET, config.WEB_PANEL_SECRET_KEY, config.WEB_PANEL_PUBLIC_URL
    ):
        return None
    token = doppi_logica.crea_token(config.WEB_PANEL_SECRET_KEY, guild_id, user_id)
    return doppi_logica.url_verifica(config.WEB_PANEL_PUBLIC_URL, token)


async def _verifica_aperta(bot, guild_id: int, user_id: int, lingua: str = "it"):
    """(server, membro) se il server usa la verifica web e il membro c'è; altrimenti (None, motivo nella lingua della pagina)."""
    from core.repositories.verify_repo import verify_repo

    guild = bot.get_guild(guild_id)
    if guild is None:
        return None, t("pw_verifica_bot_assente", lingua)
    if not await db.is_module_active_for_guild(guild_id, MODULO_VERIFY):
        return None, t("pw_verifica_non_attiva", lingua)
    if (await verify_repo.get_config(guild_id)).method != METODO_WEB:
        return None, t("pw_verifica_non_piu_web", lingua)
    membro = await _membro(guild, user_id, chiedi_a_discord=True)
    if membro is None:
        return None, t("pw_verifica_non_nel_server", lingua)
    return (guild, membro), None


async def testo_pagina_verifica(guild_id: int) -> list[str]:
    """VER-006: le righe che il server mostra sopra il bottone (vuoto se non ne ha scritte o la lettura fallisce)."""
    from core.database import db

    try:
        return doppi_logica.testo_pagina_pulito(await db.get_guild_setting(guild_id, "verify_testo_pagina"))
    except Exception:
        return []


async def pagina_verifica(bot, guild_id: int, user_id: int, lingua: str = "it") -> tuple[str | None, str | None]:
    """(nome del server, None) se la verifica si può fare, altrimenti (None, motivo nella lingua della pagina)."""
    trovato, motivo = await _verifica_aperta(bot, guild_id, user_id, lingua)
    return (trovato[0].name, None) if trovato else (None, motivo)


async def verifica_web(
    bot, chiave: str, guild_id: int, user_id: int, ip: str, user_agent: str | None, lingua: str | None,
    *, segnali_intestazioni: tuple[str, ...] = (), fuso: str | None = None, lingua_pagina: str = "it",
    impronta_dispositivo: str | None = None,
) -> tuple[bool, str]:
    """
    La verifica dalla pagina: salva le impronte (mai l'IP), cerca i doppi nello
    stesso server e li segnala allo staff (nessun ban automatico), poi gli
    stessi controlli e ruoli del bottone di verifica. (riuscita, testo).
    """
    trovato, motivo = await _verifica_aperta(bot, guild_id, user_id, lingua_pagina)
    if trovato is None:
        return False, motivo
    guild, membro = trovato
    cog = bot.get_cog("VerifyCog")
    if cog is None:
        return False, t("pw_verifica_non_disponibile", lingua_pagina)
    from core import verify_blocchi
    from core.verify_vpn_staff import controlla as controlla_vpn

    # D64: VPN o proxy = bloccata subito, prima di salvare qualsiasi impronta (nessuna «prima volta»).
    bloccata = await controlla_vpn(bot, guild, membro, ip, chiave, segnali_intestazioni, fuso)
    if bloccata is not None:
        return False, await verify_blocchi.dopo_blocco(guild, user_id, bloccata)
    from core import account_segnali

    await account_segnali.registra(user_id, ip, impronta_dispositivo, account_segnali.FONTE_WEB, chiave)  # D183
    from core import secondi_account

    secondo = await secondi_account.controlla(guild, membro)  # D184, D216: dispositivo = ban, IP = quarantena, solo browser = avviso
    if secondo.azione in (secondi_account.AZIONE_BAN, secondi_account.AZIONE_BAN_FALLITO):
        return False, t("secacc_esito_ban", lingua_pagina)
    if secondo.azione == secondi_account.AZIONE_QUARANTENA:
        return False, t("secacc_esito_quarantena", lingua_pagina)
    impronte = doppi_logica.impronte_richiesta(chiave, guild_id, ip, user_agent, lingua)
    uguali = await fingerprint_repo.registra(guild_id, user_id, impronte)
    doppi = doppi_logica.valuta_doppi(uguali, user_id, ipv4=doppi_logica.e_ipv4(ip))
    if doppi:
        from cogs.security.alt_detection import avvisa_staff

        nuovi = await fingerprint_repo.salva_doppi(guild_id, user_id, [(d.altro_user_id, d.livello) for d in doppi])
        if nuovi:
            await avvisa_staff(guild, membro, [d for d in doppi if d.altro_user_id in nuovi])
    from core.verify_paese_staff import valuta as valuta_paese

    # D53: il paese dall'IP (solo qui, mai salvato); se va in attesa decide lo staff.
    in_attesa = await valuta_paese(guild, membro, ip)
    if in_attesa is not None:
        return False, await verify_blocchi.dopo_blocco(guild, user_id, in_attesa)
    esito = await cog.run_checks_and_finalize(guild, membro, captcha_ok=True)
    if not esito.success:  # D65: ogni blocco invita a scrivere in privato
        return False, await verify_blocchi.dopo_blocco(guild, user_id, esito.reason)
    await verify_blocchi.dopo_riuscita(guild, user_id)
    return esito.success, esito.reason


# ------------------------------------------- comandi nascosti per ruolo (#148)
async def stato_permessi_comandi(guild: discord.Guild, user_id: int) -> dict:
    """
    Se il server ha autorizzato il bot a scrivere i permessi dei gruppi di comandi
    (OAuth2 di un admin, `core/comandi/command_permissions.py`) e il link per farlo.
    Mai il token: solo chi l'ha dato e fino a quando vale.
    """
    from core.command_permissions import link_per_admin
    from core.repositories.command_permission_token_repo import command_permission_token_repo

    try:
        link = link_per_admin(guild.id, user_id)
        token = await command_permission_token_repo.get(guild.id) if link else None
    except Exception:  # chiave di cifratura non valida: il pannello resta usabile
        logger.warning("Stato dei permessi dei comandi non leggibile nel server %s.", guild.id, exc_info=True)
        link, token = None, None
    return {
        "link": link,
        "autorizzato": token is not None,
        "da": token.user_id if token else None,
        "scade": token.scade_il.date().isoformat() if token else None,
    }


async def risincronizza_permessi(bot, guild: discord.Guild) -> str:
    """Riscrive i permessi dei gruppi dai ruoli del bot; il codice dell'esito per la pagina."""
    from cogs.utility.config_strumenti import riassumi_esiti
    from core.command_permissions import risincronizza_server

    chiave, _ = riassumi_esiti(await risincronizza_server(bot, guild))
    return {
        "cfg_sync_ok": "permessi_ok",
        "cfg_sync_nessun_ruolo": "permessi_nessun_ruolo",
        "cfg_sync_non_autorizzato": "permessi_non_autorizzato",
        "cfg_sync_token_non_valido": "permessi_non_autorizzato",
    }.get(chiave, "permessi_parziale")


async def revoca_permessi_comandi(guild: discord.Guild, user_id: int) -> None:
    """Cancella l'autorizzazione: il bot non scrive più i permessi (quelli già scritti restano su Discord)."""
    from core.repositories.command_permission_token_repo import command_permission_token_repo

    await command_permission_token_repo.cancella(guild.id)
    logger.info("Autorizzazione dei permessi dei comandi revocata dal pannello nel server %s da %s.", guild.id, user_id)


# ------------------------------------------------ marchio proprio (NF-38, #109)
ESITI_MARCHIO_OK = frozenset({"mar_testo_ok", "mar_testo_azzerato", "mar_avviato", "mar_fermato", "mar_rimosso"})
# I soli testi del marchio che la pagina mostra da un codice nell'URL (nessuno ha segnaposto).
ESITI_MARCHIO = ESITI_MARCHIO_OK | {
    "mar_richiede_premium", "mar_nessun_marchio", "mar_non_avviato", "mar_token_non_valido",
    "mar_discord_non_risponde", "mar_chiave_mancante", "mar_gia_usato", "mar_solo_proprietario",
}


def _gestore_marchio(bot):
    """Il gestore dei client del marchio, dal cog acceso. None se il cog non è caricato."""
    return getattr(bot.get_cog("MarchioCog"), "gestore", None)


async def stato_marchio(bot, guild: discord.Guild, lingua: str = "it") -> dict:
    """Cosa mostra la pagina del marchio, nella lingua della pagina. Mai il token: solo nome, stato, testo e link d'invito."""
    from core import whitelabel_bot as wl
    from core.repositories.whitelabel_repo import whitelabel_repo

    marchio = await whitelabel_repo.get(guild.id)
    return {
        "disponibile": _gestore_marchio(bot) is not None,
        "premium": await wl.ha_premium(bot, guild.id),
        "max_testo": wl.MAX_TESTO_STATO,
        "marchio": None if marchio is None else {
            "nome": marchio.bot_name,
            "stato": t(f"mar_stato_{marchio.last_state}", lingua),
            "acceso": marchio.enabled,
            "testo": marchio.status_text,
            "invito": wl.link_invito(marchio),
        },
    }


async def collega_marchio_web(bot, guild: discord.Guild, token: str, user_id: int) -> str:
    """Collega il token dal pannello (stessa funzione del comando). Il codice dell'esito per la pagina."""
    from core import whitelabel_bot as wl

    gestore = _gestore_marchio(bot)
    if gestore is None:
        return "marchio_non_disponibile"
    try:
        await wl.collega_e_avvia(gestore, bot, guild, token, user_id, config=config)
    except wl.TokenRifiutato as exc:
        return exc.motivo
    logger.info("Marchio collegato dal pannello nel server %s da %s.", guild.id, user_id)
    return "marchio_collegato"


async def applica_marchio(bot, guild: discord.Guild, azione: str, testo: str | None, user_id: int) -> str:
    """Testo di stato, accendi, spegni o scollega dal pannello (stessa funzione del comando)."""
    from core import whitelabel_bot as wl

    gestore = _gestore_marchio(bot)
    if gestore is None:
        return "marchio_non_disponibile"
    try:
        esito = await wl.applica_azione(gestore, bot, guild.id, azione, testo, autore_id=user_id)
    except ValueError:
        return "non_valido"
    logger.info("Marchio del server %s: «%s» dal pannello da %s.", guild.id, azione, user_id)
    return esito


# --------------------------------------------- aspetto del bot per server (CFG-030, #122)
ESITI_ASPETTO = frozenset({
    "asp_ok", "asp_niente", "asp_richiede_premium", "asp_attendi", "asp_errore",
    "asp_immagine_grande", "asp_immagine_non_valida", "asp_testo_lungo", "cfg_nick_permesso",
})
# I testi del bot che la pagina mostra da un codice nell'URL, e quali sono buone notizie.
ESITI_TESTI = ESITI_MARCHIO | ESITI_ASPETTO
ESITI_TESTI_OK = ESITI_MARCHIO_OK | {"asp_ok"}


async def stato_aspetto(bot, guild: discord.Guild) -> dict:
    """Nickname, avatar e banner del bot in questo server, e se il premium c'è."""
    from core import bot_aspetto
    from core.premium import guild_has_premium_access

    return {
        **bot_aspetto.stato_aspetto(guild),
        "premium": await guild_has_premium_access(guild.id, bot_aspetto.MODULO_ASPETTO, bot=bot),
        "max_nick": bot_aspetto.MAX_NICK,
        "max_bio": bot_aspetto.MAX_BIO,
    }


async def applica_aspetto(bot, guild: discord.Guild, user_id: int, **campi) -> str:
    """Cambia l'aspetto dal pannello con la stessa funzione dei comandi. Il codice dell'esito."""
    from core import bot_aspetto

    return await bot_aspetto.applica_aspetto(bot, guild, user_id, **campi)


# ------------------------------------------------ i miei dati (GDPR, #46 parte web)
async def esporta_dati(user_id: int) -> tuple[bytes, list[str], list[str]]:
    """La copia dei dati dell'utente, la stessa di `/utility privacy esporta`: file, tabelle accorciate e troncate."""
    from core import forget_user_service as servizio

    dati = await servizio.esporta_utente(db.pool, user_id)
    contenuto, accorciate = servizio.serializza_esportazione(dati)
    return contenuto, accorciate, list(dati.get("troncate") or [])


async def chiedi_cancellazione(user_id: int, motivo: str | None) -> tuple[int, bool]:
    """La richiesta di cancellazione, come `/utility privacy cancella`: numero e se è nuova."""
    from core.repositories.data_deletion_request_repo import data_deletion_request_repo

    numero, nuova = await data_deletion_request_repo.crea(user_id, motivo)
    if nuova:
        logger.info("Richiesta di cancellazione %s dal pannello.", numero)
    return numero, nuova


async def testo_richiesta(user_id: int, numero: int, lingua: str = "it") -> str | None:
    """Cosa succede e cosa resta (lo stesso testo del comando), solo per una richiesta dell'utente stesso."""
    from cogs.utility.privacy import CHIAVE_CANCELLA
    from core.repositories.data_deletion_request_repo import data_deletion_request_repo

    richiesta = await data_deletion_request_repo.get(numero)
    if richiesta is None or richiesta["user_id"] != user_id:
        return None
    return t(CHIAVE_CANCELLA, lingua, numero=numero)


# ---------------------------------------------------------------- pagine legali e dell'owner
def info_legali(lingua: str = "it") -> dict:
    """Dati per privacy e termini: categorie di dati dal registro (nella lingua della pagina), fornitori AI configurati, contatto."""
    from core.ai_servizio import servizio_ai

    try:
        fornitori = sorted({f.nome for f in servizio_ai().motore.fornitori})
    except Exception:  # noqa: BLE001 - una pagina legale non deve cadere per la configurazione AI
        logger.warning("Fornitori AI non letti per la pagina privacy.", exc_info=True)
        fornitori = []
    return {
        "voci": voci_privacy(REGISTRO, GIORNI_DOPO_USCITA, lingua),
        "giorni_dopo_uscita": GIORNI_DOPO_USCITA,
        "fornitori_ai": fornitori,
        "supporto": config.SUPPORT_SERVER_URL,
    }


def e_proprietario(user_id: int | None) -> bool:
    """Solo il proprietario del bot (`OWNER_ID`), controllato a ogni richiesta."""
    return user_id is not None and user_id == config.OWNER_ID


def codice_owner_configurato() -> bool:
    """C'è `OWNER_TOTP_SECRET`? Senza, le pagine del proprietario restano chiuse, come i comandi delicati di `/owner`."""
    return bool(config.OWNER_TOTP_SECRET)


async def codice_owner_giusto(bot, codice: str) -> bool:
    """Il secondo codice delle pagine del proprietario: stesso controllo, stesso blocco e stesso avviso dei comandi `/owner`."""
    from core import owner_totp

    return codice_owner_configurato() and await owner_totp.prova(bot, codice)


MAX_SERVER_OWNER = 50


def livelli_delle_funzioni() -> list[dict]:
    """Le funzioni con un livello di abbonamento (D59) e il livello di ora: la stessa fonte di `/owner premium piano`."""
    from core import livelli_funzione

    return [
        {"chiave": chiave, "nome": nome, "livello": livelli_funzione.livello_di(chiave)}
        for chiave, (nome, _) in livelli_funzione.FUNZIONI.items()
    ]


async def stato_proprietario(bot) -> dict:
    """Pagina dell'owner (C.4): moduli premium, server con il loro stato premium, AI in manutenzione."""
    from core.ai_servizio import servizio_ai
    from core.premium import get_guild_premium_breakdown
    from core.premium_status_logic import format_guild_status_line
    from core.repositories.ai_repo import ai_repo

    moduli = [
        {"nome": m.name, "titolo": m.display_name, "capace": m.premium_capable, "premium": m.is_premium_active}
        for m in sorted(registry.all_modules(), key=lambda m: m.name)
    ]
    guilds = sorted(bot.guilds, key=lambda g: g.member_count or 0, reverse=True)
    righe = []
    for g in guilds[:MAX_SERVER_OWNER]:
        d = await get_guild_premium_breakdown(g.id, bot=bot)
        righe.append(format_guild_status_line(
            g.id, g.name, whitelisted=d["whitelisted"], boosts_main_guild=d["boosts_main_guild"],
            cassa_active=d["cassa_active"], subscription_count=d["subscription_count"],
            discord_attivo=d.get("discord_attivo", False),
        ))
    return {
        "moduli": moduli, "server": righe, "n_server": len(guilds), "troncato": len(guilds) > MAX_SERVER_OWNER,
        "alpha": bool(config.PREMIUM_ALPHA_UNLOCK_ALL),
        "ai_fornitori": [f.nome for f in servizio_ai().motore.fornitori],
        "ai_manutenzione": await ai_repo.manutenzione(),
        "fonti_musica": [(n, f.etichetta) for n, f in __import__("core.music_sources", fromlist=["FONTI"]).FONTI.items()],
        "funzioni": livelli_delle_funzioni(),
        "livelli": [(livello, ETICHETTE[livello]) for livello in LIVELLI],
    }


async def storico_vpn_proprietario(bot, user_id: int) -> list[dict]:
    """Storico VPN/proxy con i nomi dei server (D65), stesso punto di `/owner system storico-vpn`."""
    from core.verify_vpn_staff import storico_owner

    return await storico_owner(bot, user_id)


async def ip_vpn_proprietario(bot, user_id: int) -> list[dict]:
    """Gli IP cifrati della persona (D67), in chiaro: solo per la pagina del proprietario, mai altrove."""
    from core import verify_ip

    return await verify_ip.per_proprietario(bot, user_id)


async def applica_premium_modulo(nome: str, attivo: bool, user_id: int) -> None:
    """Rende premium o gratuito un modulo (stesso punto di `/owner premium toggle`)."""
    from core.premium_flags import applica_cambio_premium

    await applica_cambio_premium(nome, attivo, user_id)


async def applica_livello_funzione(chiave: str, livello: str, user_id: int) -> bool:
    """
    Cambia il livello di una funzione (stesso punto di `/owner premium piano livello`): vale subito nel processo del
    bot, `/premium` e `/vip` si aggiornano senza riavvio. Solo il proprietario. True se è cambiato.
    `LivelloNonValido` se funzione o livello non esistono.
    """
    if not e_proprietario(user_id):
        raise PermissionError("solo il proprietario del bot")
    from core import livelli_funzione

    return await livelli_funzione.imposta_livello(chiave, livello)


async def applica_manutenzione_ai(acceso: bool, messaggio: str, user_id: int) -> None:
    """Manutenzione globale dell'AI (stesso punto di `/owner ai manutenzione`)."""
    from core.ai_servizio import imposta_manutenzione_ai

    await imposta_manutenzione_ai(acceso, messaggio, user_id)


async def applica_scelte_ai(
    user_id: int, fornitore: str | None, modello: str | None, fascia: str | None, tipi: str | None,
    tetto_token: int | None, togli_tetto: bool,
) -> bool:
    """Modello, fascia e tipi di un fornitore e tetto di lunghezza dell'AI (stesso punto di `/owner ai modello`). True se è fatto, False se i dati non vanno."""
    if not e_proprietario(user_id):
        raise PermissionError("solo il proprietario del bot")
    from core.ai_servizio import imposta_scelte_owner

    return await imposta_scelte_owner(fornitore, modello, fascia, tipi, tetto_token, user_id, togli_tetto=togli_tetto) is None


async def applica_musica_owner(user_id: int, cosa: str, valore: str, extra: str) -> bool:
    """Scelte globali sulla musica (stesso punto di `/owner-radio sorgente|blocca-parola|paese`). False se il valore non va."""
    if not e_proprietario(user_id):
        raise PermissionError("solo il proprietario del bot")
    from core import music_owner_servizio as servizio
    from core.i18n import ErroreTesto

    try:
        if cosa == "fonte":
            await servizio.imposta_stato_fonte(valore, extra, user_id)
        elif cosa == "parola":
            await servizio.cambia_parola(extra, valore, user_id)
        elif cosa == "paese":
            await servizio.imposta_paese(valore, user_id)
        else:
            return False
    except ErroreTesto:
        return False
    return True


async def applica_licenza_desktop(azione: str, user_id: int, da: int, motivo: str | None = None, numero: int | None = None, piano: str | None = None) -> dict:
    """Licenza di iYokai Desktop di una persona (stesso punto di `/owner desktop licenza`). `ErroreLicenza` se i dati non vanno."""
    from core import desktop_licenze

    return await desktop_licenze.applica(azione, user_id, da, motivo=motivo, numero=numero, piano=piano)


# ---------------------------------------------------------------- AI del server
async def stato_ai(guild: discord.Guild) -> dict:
    """Le scelte AI del server (le stesse di `/admin-ai stato`) e il testo del consenso."""
    from core.ai_cost_logic import GIORNI_PROVA, prova_attiva
    from core.ai_impostazioni import LUNGHEZZE, PRIVACY, TESTO_CONSENSO
    from core.ai_servizio import servizio_ai
    from core.repositories.ai_repo import ai_repo

    cfg = await ai_repo.get_config(guild.id)
    return {
        "cfg": cfg, "consenso": TESTO_CONSENSO.replace("**", ""), "privacy": PRIVACY, "lunghezze": LUNGHEZZE,
        "configurata": servizio_ai().configurato,
        # La prova gratuita: None (mai partita), "attiva" (con i giorni) o "finita": la pagina sceglie il testo.
        "prova": None if cfg.prova_inizio is None else ("attiva" if prova_attiva(cfg.prova_inizio) else "finita"),
        "prova_giorni": GIORNI_PROVA,
    }


async def applica_ai(guild: discord.Guild, user_id: int, azione: str, campi: dict) -> str:
    """Accende (con il consenso letto), spegne o cambia le scelte AI: stessi punti dei comandi `/admin-ai`."""
    from core.ai_impostazioni import accendi_ai, imposta_scelte, spegni_ai

    if azione == "accendi":
        return await accendi_ai(guild.id, user_id)
    if azione == "spegni":
        return await spegni_ai(guild.id, user_id)
    await imposta_scelte(guild.id, **campi)
    return "salvato"
