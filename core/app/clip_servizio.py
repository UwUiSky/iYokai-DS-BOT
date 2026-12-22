"""
core/app/clip_servizio.py
=========================
Le operazioni sulle clip di iYokai Desktop (CL2, D159, #108), un solo punto per l'API del Desktop e per la pagina /clip:
archiviazione nel canale «archivio clip» del SERVER DEL BOT (il disco non si usa: si salvano solo gli ID), elenco dei
server dove si può condividere, condivisione (inoltro ufficiale, o il file ripubblicato se non si può; mai il link CDN
grezzo), link fresco per la pagina pubblica, rimozione, segnalazione «qualità troppo bassa».
Il link cdn.discordapp.com scade: si legge il messaggio d'archivio a ogni apertura e si usa il link che torna.
Funzioni coperte: SPEC D.14 (#108, D159)
Dipende da: core/app/clip_logic.py, core/app/clip_contenitore.py, core/repositories/clip_repo.py, core/log/allegati_cancello.py
Il canale archivio lo dà `id_archivio()`: il .env vince, altrimenti quello che il bot trova o crea da solo (AU, D161).
"""

from __future__ import annotations

import asyncio
import logging
import os
from urllib.parse import urlsplit

import aiohttp
import discord

from core import clip_contenitore
from core import clip_logic as L
from core.allegati_cancello import cancello
from core.repositories.blacklist_repo import blacklist_repo
from core.bot_ready import attendi_bot_pronto
from core.config import config as config_bot
from core.repositories.clip_repo import clip_repo
from core.motivi_salvati import motivo_registro

logger = logging.getLogger("iyokai.clip")

NESSUNA_MENZIONE = discord.AllowedMentions.none()
HOST_CDN = ("cdn.discordapp.com", "media.discordapp.net")
PERCORSO_POLITICA = "desktop"  # la politica dei comandi del server vale anche per le clip del Desktop
MAX_CANALI_PER_SERVER = 50
MEMORIA_IN_VOLO = 1024 * 1024  # i byte che il cancello conta: il video va su file, in memoria passano solo pezzi

# codici degli esiti (l'API li traduce in errori, il programma in testi)
ARCHIVIO_SPENTO = "archivio_spento"
ARCHIVIO_NON_RAGGIUNGIBILE = "archivio_non_raggiungibile"
CLIP_SCONOSCIUTA = "clip_sconosciuta"
SERVER_SCONOSCIUTO = "server_sconosciuto"
CANALE_SCONOSCIUTO = "canale_sconosciuto"
NESSUN_PERMESSO = "nessun_permesso"
BOT_SENZA_PERMESSI = "bot_senza_permessi"
POLITICA = "politica_comandi"
BLOCCATO = "bloccato"
NON_RIMOSSA = "non_rimossa"
SOTTO_CARICO = "sotto_carico"


class ErroreClip(Exception):
    def __init__(self, codice: str) -> None:
        super().__init__(codice)
        self.codice = codice


def pagina_clip(url_pannello: str, codice: str) -> str:
    return f"{url_pannello.rstrip('/')}/clip/{codice}" if url_pannello else ""


CHIAVE_ARCHIVIO = "clip_archivio_channel_id"
NOME_ARCHIVIO = "archivio-clip"
_creato_dal_bot = 0  # l'ID del canale trovato o creato all'avvio (se il .env non ne dà uno)
_compito_preparazione: asyncio.Task | None = None


def id_archivio() -> int:
    """L'ID del canale archivio: il .env vince, altrimenti quello che il bot ha creato. 0 = clip spente."""
    return int(config_bot.CLIP_ARCHIVIO_CHANNEL_ID or 0) or _creato_dal_bot


def permessi_archivio(guild) -> dict:
    """@everyone non vede il canale; il bot sì, con solo i permessi che servono."""
    return {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True, read_message_history=True),
    }


async def prepara_archivio(bot) -> int:
    """Se il .env non dà il canale: ritrova quello salvato nel database o ne crea uno. Mai un errore verso chi chiama."""
    global _creato_dal_bot
    if config_bot.CLIP_ARCHIVIO_CHANNEL_ID:
        return int(config_bot.CLIP_ARCHIVIO_CHANNEL_ID)
    try:
        guild = bot.get_guild(config_bot.MAIN_GUILD_ID)
        if guild is None:
            logger.warning("Archivio clip: il server principale non è raggiungibile, le clip restano spente fino al prossimo avvio.")
            return 0
        salvato = await clip_repo.valore_bot(CHIAVE_ARCHIVIO)
        if salvato and salvato.isdigit():
            canale = guild.get_channel(int(salvato))
            if isinstance(canale, discord.TextChannel):
                _creato_dal_bot = canale.id
                return canale.id
        if not guild.me.guild_permissions.manage_channels:
            logger.warning("Archivio clip: manca il permesso «Gestire i canali» nel server principale, le clip restano spente.")
            return 0
        canale = await guild.create_text_channel(
            NOME_ARCHIVIO, overwrites=permessi_archivio(guild), reason=await motivo_registro(guild, "reg_clip_servizio_archivio_delle_clip_di_iyokai"),
            topic="Qui il bot tiene i video delle clip. Non scrivere e non cancellare.")
        await clip_repo.salva_valore_bot(CHIAVE_ARCHIVIO, str(canale.id))
        _creato_dal_bot = canale.id
        logger.info("Archivio clip: creato il canale %s.", canale.id)
        return canale.id
    except Exception:
        logger.warning("Archivio clip: preparazione non riuscita, le clip restano spente fino al prossimo avvio.", exc_info=True)
        return 0


async def _prepara_dopo_avvio(bot) -> None:
    from core.giro_periodico import leadership

    await attendi_bot_pronto(bot)
    try:
        leader = await leadership.sono_leader(config_bot.DATABASE_URL)
    except Exception:
        logger.warning("Archivio clip: leadership non verificabile, leggo solo il canale salvato.")
        leader = False
    if leader:
        await prepara_archivio(bot)
        return
    await _leggi_archivio_salvato()


async def _leggi_archivio_salvato(tentativi: int = 10, attesa: float = 30.0) -> None:
    """Un processo che non è il leader non crea niente: legge l'ID che il leader ha salvato (anche se arriva dopo)."""
    global _creato_dal_bot
    if config_bot.CLIP_ARCHIVIO_CHANNEL_ID:
        return
    for numero in range(tentativi):
        try:
            salvato = await clip_repo.valore_bot(CHIAVE_ARCHIVIO)
        except Exception:
            salvato = None
        if salvato and salvato.isdigit():
            _creato_dal_bot = int(salvato)
            return
        if numero + 1 < tentativi:
            await asyncio.sleep(attesa)


def avvia_preparazione(bot) -> None:
    """Una volta sola, dopo che il bot è pronto (e solo dal processo leader)."""
    global _compito_preparazione
    if _compito_preparazione is None or _compito_preparazione.done():
        _compito_preparazione = asyncio.create_task(_prepara_dopo_avvio(bot))


def canale_archivio(bot, canale_id: int):
    """Il canale d'archivio, solo se è un canale di testo di un server del bot."""
    if not canale_id:
        return None
    canale = bot.get_channel(canale_id)
    return canale if isinstance(canale, discord.TextChannel) else None


def _didascalia_archivio(titolo: str, gioco: str, user_id: int) -> str:
    gioco_testo = f" ({gioco})" if gioco else ""
    return f"{titolo}{gioco_testo} - <@{user_id}>"[:1900]


async def limiti_utente(user_id: int) -> str | None:
    """Il codice del tetto raggiunto (al giorno per persona, al giorno per tutti, clip tenute), o None."""
    return L.controlla_limiti(
        utente_oggi=await clip_repo.conta_ultime_24_ore(user_id), totale_oggi=await clip_repo.conta_ultime_24_ore(),
        utente_totale=await clip_repo.conta_utente(user_id),
    )


async def _pulisci(percorso: str, tipo: str) -> None:
    """La clip esce solo se il contenitore è davvero quello, senza metadati né dati estranei (B8)."""
    try:
        await asyncio.to_thread(clip_contenitore.pulisci_file, percorso, tipo)
    except clip_contenitore.ContenitoreNonValido as errore:
        raise ErroreClip(L.ERR_TIPO) from errore


async def archivia(bot, canale_id: int, user_id: int, percorso: str, dimensione: int, tipo: str, titolo: str, gioco: str, durata_s: int):
    """
    Carica il file nel canale d'archivio e salva gli ID. Controlla i tetti (dimensione del server, numero per persona e
    al giorno). Solleva `ErroreClip`. Il file temporaneo lo toglie chi lo ha creato.
    """
    canale = canale_archivio(bot, canale_id)
    if canale is None:
        raise ErroreClip(ARCHIVIO_SPENTO if not canale_id else ARCHIVIO_NON_RAGGIUNGIBILE)
    errore = L.controlla_dimensione(dimensione, canale.guild.filesize_limit)
    if errore:
        raise ErroreClip(errore)
    errore = await limiti_utente(user_id)
    if errore:
        raise ErroreClip(errore)
    await _pulisci(percorso, tipo)
    codice = L.nuovo_codice()
    nome = L.nome_file(codice, tipo)
    try:
        messaggio = await canale.send(
            _didascalia_archivio(titolo, gioco, user_id), file=discord.File(percorso, filename=nome), allowed_mentions=NESSUNA_MENZIONE
        )
    except discord.HTTPException as exc:
        logger.warning("Clip: caricamento nell'archivio fallito (%s)", getattr(exc, "status", "?"))
        raise ErroreClip(L.ERR_TROPPO_GRANDE if getattr(exc, "status", 0) == 413 else ARCHIVIO_NON_RAGGIUNGIBILE) from exc
    allegato = messaggio.attachments[0]
    return await clip_repo.crea(
        codice=codice, user_id=user_id, titolo=titolo, gioco=gioco, durata_s=durata_s, dimensione=dimensione, tipo=tipo,
        channel_id=canale.id, message_id=messaggio.id, attachment_id=allegato.id, filename=nome,
    )


# ------------------------------------------------------------------ dove si può condividere
async def _membro(guild, user_id: int):
    membro = guild.get_member(user_id)
    if membro is not None:
        return membro
    try:
        return await guild.fetch_member(user_id)
    except discord.HTTPException:
        return None


def _scrivibile(canale) -> bool:
    return isinstance(canale, (discord.TextChannel, discord.Thread))


def _puo(canale, chi) -> bool:
    p = canale.permissions_for(chi)
    invia = p.send_messages_in_threads if isinstance(canale, discord.Thread) else p.send_messages
    return bool(p.view_channel and invia and p.attach_files)


async def _server_consentito(guild, membro, archivio_id: int) -> str | None:
    """Il motivo per cui la persona non può condividere in questo server, o None. Nel dubbio: no."""
    from core import panel_bridge, web_panel_accesso

    try:
        if await blacklist_repo.is_guild_blacklisted(guild.id) or await blacklist_repo.is_user_blacklisted(membro.id):
            return BLOCCATO
        if await web_panel_accesso.policy_blocca(
            guild, membro, PERCORSO_POLITICA, esente=panel_bridge.e_esente_politica(guild, membro, membro.id)
        ):
            return POLITICA
    except Exception:  # noqa: BLE001 - un controllo che non si riesce a fare non è un via libera
        logger.warning("Clip: controlli del server %s non eseguibili", guild.id, exc_info=True)
        return NESSUN_PERMESSO
    return None


async def destinazioni(bot, user_id: int, archivio_id: int) -> list[dict]:
    """I server dove c'è il bot e la persona può scrivere (con permessi veri), con i canali dove può mandare un file."""
    risultato = []
    for guild in sorted(bot.guilds, key=lambda g: g.name.lower()):
        membro = guild.get_member(user_id)
        if membro is None or await _server_consentito(guild, membro, archivio_id) is not None:
            continue
        canali = [
            {"id": str(c.id), "nome": c.name}
            for c in sorted(guild.text_channels, key=lambda c: (c.position, c.id))
            if c.id != archivio_id and _puo(c, membro) and _puo(c, guild.me)
        ][:MAX_CANALI_PER_SERVER]
        if canali:
            risultato.append({"id": str(guild.id), "nome": guild.name, "canali": canali})
    return risultato


# ------------------------------------------------------------------ link fresco
def link_cdn_valido(url: str) -> bool:
    parti = urlsplit(url or "")
    return parti.scheme == "https" and parti.hostname in HOST_CDN


async def messaggio_archivio(bot, clip):
    canale = bot.get_channel(clip["channel_id"])
    if canale is None:
        try:
            canale = await bot.fetch_channel(clip["channel_id"])
        except discord.HTTPException:
            return None
    try:
        return await canale.fetch_message(clip["message_id"])
    except discord.HTTPException:
        return None


async def link_fresco(bot, clip) -> str | None:
    """Il link valido adesso dell'allegato (letto dal messaggio), o None. Mai un link che non sia della CDN di Discord."""
    messaggio = await messaggio_archivio(bot, clip)
    if messaggio is None:
        return None
    for allegato in messaggio.attachments:
        if allegato.id == clip["attachment_id"] and link_cdn_valido(allegato.url):
            return allegato.url
    return None


# ------------------------------------------------------------------ condivisione
async def _scarica_in_file(url: str, percorso: str, massimo: int) -> None:
    """Il video dalla CDN di Discord su un file temporaneo, a pezzi (mai tutto in memoria)."""
    if not link_cdn_valido(url):
        raise ErroreClip(ARCHIVIO_NON_RAGGIUNGIBILE)
    async with cancello.posto(MEMORIA_IN_VOLO) as posto:
        if not posto:
            raise ErroreClip(SOTTO_CARICO)
        totale = 0
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=300)) as sessione:
            async with sessione.get(url) as risposta:
                if risposta.status != 200:
                    raise ErroreClip(ARCHIVIO_NON_RAGGIUNGIBILE)
                f = await asyncio.to_thread(open, percorso, "wb")  # #150: disco lento = bot fermo, si scrive in un thread
                try:
                    async for pezzo in risposta.content.iter_chunked(65536):
                        totale += len(pezzo)
                        if totale > massimo:
                            raise ErroreClip(L.ERR_TROPPO_GRANDE)
                        await asyncio.to_thread(f.write, pezzo)
                finally:
                    await asyncio.to_thread(f.close)


async def condividi(bot, clip, user_id: int, guild_id: int, channel_id: int, *, archivio_id: int, didascalia: str, vista=None, scarica=None) -> dict:
    """
    Condivide la clip nel canale scelto. Prima i permessi VERI della persona (e del bot) e la politica del server, poi
    l'inoltro ufficiale del messaggio d'archivio con sotto il messaggio col bottone; se l'inoltro non si può, si ripubblica
    il file. Ritorna {"link": ...}. Solleva `ErroreClip`.
    """
    guild = bot.get_guild(guild_id)
    if guild is None:
        raise ErroreClip(SERVER_SCONOSCIUTO)
    membro = await _membro(guild, user_id)
    if membro is None:
        raise ErroreClip(NESSUN_PERMESSO)
    motivo = await _server_consentito(guild, membro, archivio_id)
    if motivo:
        raise ErroreClip(motivo)
    canale = guild.get_channel_or_thread(channel_id)
    if canale is None or not _scrivibile(canale) or canale.id == archivio_id:
        raise ErroreClip(CANALE_SCONOSCIUTO)
    if not _puo(canale, membro):
        raise ErroreClip(NESSUN_PERMESSO)
    if not _puo(canale, guild.me):
        raise ErroreClip(BOT_SENZA_PERMESSI)
    sorgente = await messaggio_archivio(bot, clip)
    if sorgente is None:
        raise ErroreClip(CLIP_SCONOSCIUTA)
    inviati = []
    try:
        inoltrato = await sorgente.forward(canale)
        inviati.append(inoltrato)
        didascalia_msg = await canale.send(didascalia, view=vista, reference=inoltrato, allowed_mentions=NESSUNA_MENZIONE, mention_author=False)
        inviati.append(didascalia_msg)
    except (discord.HTTPException, AttributeError, TypeError):
        # L'inoltro non si può (ha fallito o il messaggio non lo permette): si ripubblica il file, con il bottone.
        for messaggio in inviati:
            try:
                await messaggio.delete()
            except discord.HTTPException:
                pass
        inviati = [await _ripubblica(canale, sorgente, clip, didascalia, vista, scarica or _scarica_in_file)]
    for messaggio in inviati:
        await clip_repo.aggiungi_condivisione(clip["id"], guild.id, canale.id, messaggio.id)
    return {"link": inviati[-1].jump_url}


async def _ripubblica(canale, sorgente, clip, didascalia: str, vista, scarica):
    import tempfile

    allegato = next((a for a in sorgente.attachments if a.id == clip["attachment_id"]), None)
    if allegato is None:
        raise ErroreClip(CLIP_SCONOSCIUTA)
    descrittore, percorso = tempfile.mkstemp(suffix="." + clip["tipo"], prefix="iyokai-clip-")
    os.close(descrittore)
    try:
        await scarica(allegato.url, percorso, L.MAX_BYTE)
        await _pulisci(percorso, clip["tipo"])  # l'archivio può avere clip di prima del controllo
        try:
            return await canale.send(
                didascalia, file=discord.File(percorso, filename=clip["filename"]), view=vista, allowed_mentions=NESSUNA_MENZIONE
            )
        except discord.Forbidden as exc:
            raise ErroreClip(BOT_SENZA_PERMESSI) from exc
        except discord.HTTPException as exc:
            raise ErroreClip(ARCHIVIO_NON_RAGGIUNGIBILE) from exc
    finally:
        _togli(percorso)


def _togli(percorso: str) -> None:
    try:
        os.remove(percorso)
    except OSError:
        pass


# ------------------------------------------------------------------ rimozione e segnalazioni
async def rimuovi(bot, clip) -> bool:
    """
    Toglie il messaggio d'archivio e i messaggi condivisi nei server, poi la riga. Un messaggio già sparito non è un errore;
    se Discord rifiuta la cancellazione dell'archivio la riga resta (si può riprovare).
    """
    messaggio = await messaggio_archivio(bot, clip)
    if messaggio is not None:
        try:
            await messaggio.delete()
        except discord.NotFound:
            pass
        except discord.HTTPException:
            return False
    for c in await clip_repo.condivisioni(clip["id"]):
        canale = bot.get_channel(c["channel_id"])
        if canale is None:
            continue
        try:
            await canale.get_partial_message(c["message_id"]).delete()
        except discord.HTTPException:
            pass  # già sparito o senza permesso: il bot non insiste
    await clip_repo.elimina(clip["id"])
    return True


async def segnala_qualita(clip_id: int, user_id: int) -> tuple[bool, int] | None:
    """(nuova, totale), oppure None se la clip non c'è più."""
    if await clip_repo.per_id(clip_id) is None:
        return None
    return await clip_repo.segnala_qualita(clip_id, user_id)
