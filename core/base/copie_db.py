"""
core/base/copie_db.py
=====================
La copia del database di ogni notte: cifrata nella cartella `data/copie_db` e, a pezzi, nel canale privato dell'owner
(`COPIE_DB_CANALE_ID`). Si tengono 30 giorni. La domenica la copia si ripristina davvero in un database di prova. Se il bot era
spento, o qualcosa va storto, si riprova ogni ora; l'owner riceve un avviso quando le copie si fermano e quando tornano.
Funzioni coperte: SPEC D.22 (D234)
Dipende da: core/base/copie_db_logic.py, core/base/avvisi_owner.py
"""

from __future__ import annotations

import asyncio
import datetime as dt
import io
import json
import logging
import os
import shutil
from pathlib import Path
from typing import Any

import discord

from core import copie_db_logic as logica
from core.avvisi_owner import _lingua_owner, avvisi_owner
from core.config import config
from core.giro_periodico import giro_periodico
from core.i18n import t

logger = logging.getLogger("iyokai.copie_db")

CARTELLA = Path(__file__).resolve().parents[2] / "data" / "copie_db"
ORA_UTC = 2          # le 3 o le 4 di notte in Italia
GIORNO_PROVA = 6     # domenica
MAX_PEZZO = 25 * 1024 * 1024
MAX_PEZZI = 200
SERVIZIO, SERVIZIO_CANALE = "copie del database", "canale delle copie del database"


async def _in_thread(funzione, *argomenti):
    try:
        return await asyncio.to_thread(funzione, *argomenti)
    except asyncio.CancelledError:
        logica.ferma_processi()  # se no lo spegnimento del bot aspetterebbe la fine della copia
        raise


def _leggi_stato(file: Path) -> dict:
    try:
        return json.loads(file.with_name(file.name + ".json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _scrivi_stato(file: Path, stato: dict) -> None:
    file.with_name(file.name + ".json").write_text(json.dumps(stato), encoding="utf-8")


def spazio_basta(cartella: Path) -> bool:
    """Serve posto per una copia grande il doppio dell'ultima (almeno 500 MB): un disco pieno ferma anche PostgreSQL."""
    ultima = max((f.stat().st_size for f in cartella.iterdir() if logica.NOME.match(f.name)), default=0)
    return shutil.disk_usage(cartella).free > max(500 * 1024 * 1024, 2 * ultima)


async def _crea(file: Path, segreto: str) -> dict:
    if not spazio_basta(file.parent):
        raise logica.CopiaRotta("spazio su disco quasi finito")
    await _in_thread(logica.esporta, config.DATABASE_URL, segreto, file)
    stato = {"sha256": await _in_thread(logica.impronta, file), "byte": file.stat().st_size, "caricata": False}
    _scrivi_stato(file, stato)
    await _in_thread(logica.pulisci_cartella, file.parent, logica.giorno_di(file.name))
    return stato


async def _canale(bot: Any) -> discord.TextChannel | None:
    """Il canale scelto nel .env. Se lo vedono tutti ci si ferma; se lo vede qualcun altro si carica e lo si dice all'owner."""
    ident = int(os.environ.get("COPIE_DB_CANALE_ID", "0").strip() or 0)
    if not ident:
        return None
    canale = bot.get_channel(ident) or await bot.fetch_channel(ident)
    if not isinstance(canale, discord.TextChannel):
        raise logica.CopiaRotta("COPIE_DB_CANALE_ID non è un canale di testo")
    if canale.permissions_for(canale.guild.default_role).view_channel:
        raise logica.CopiaRotta("il canale delle copie lo vedono tutti: rendilo privato")
    altri = [m for m in canale.members if m.id not in (config.OWNER_ID, bot.user.id)]
    if altri:
        avvisi_owner.caduto(bot, SERVIZIO_CANALE, f"lo vedono anche altri ({len(altri)})")
    else:
        avvisi_owner.tornato(bot, SERVIZIO_CANALE)
    return canale


async def _togli_dal_canale(bot: Any, canale: discord.TextChannel, da_togliere, **finestra) -> None:
    """Cancella i messaggi del bot con un pezzo di copia per cui `da_togliere(nome)` è vero. Mai quelli di altri."""
    async for m in canale.history(limit=None, **finestra):
        if m.author.id == bot.user.id and m.attachments and da_togliere(m.attachments[0].filename):
            await m.delete()


async def _carica(bot: Any, canale: discord.TextChannel, file: Path, stato: dict) -> None:
    adesso = discord.utils.utcnow()
    misura = min(canale.guild.filesize_limit, MAX_PEZZO) * 99 // 100
    quanti = -(-stato["byte"] // misura)
    if quanti > MAX_PEZZI:
        raise logica.CopiaRotta(f"copia troppo grande per Discord ({quanti} pezzi): serve un altro posto")
    # Un tentativo di prima rimasto a metà si toglie: i pezzi di due giri non si devono mischiare.
    await _togli_dal_canale(bot, canale, lambda n: n.startswith(file.name), after=adesso - dt.timedelta(days=3))
    lingua, n = await _lingua_owner(), 0
    lettore = logica.pezzi(file, misura)
    while (pezzo := await asyncio.to_thread(next, lettore, None)) is not None:
        nome, contenuto = pezzo
        n += 1
        testo = t("copia_db_pezzo", lingua, giorno=logica.giorno_di(file.name).isoformat(), n=n, totale=quanti, impronta=stato["sha256"])
        await canale.send(testo, file=discord.File(io.BytesIO(contenuto), nome), silent=True, allowed_mentions=discord.AllowedMentions.none())
    # Solo ora che la copia nuova è tutta al sicuro si tolgono quelle vecchie.
    oggi = logica.giorno_di(file.name)
    await _togli_dal_canale(bot, canale, lambda x: logica.scaduta(x, oggi), before=adesso - dt.timedelta(days=logica.GIORNI_TENUTI))


async def fai_copia(bot: Any, adesso: dt.datetime, cartella: Path = CARTELLA) -> bool:
    """Un giro: fa solo ciò che manca oggi (copia, prova della domenica, canale). True se ha fatto qualcosa."""
    if adesso.hour < ORA_UTC:
        return False
    segreto = os.environ.get("COPIE_DB_CHIAVE", "").strip()
    if len(segreto) < logica.MIN_CHIAVE:
        raise logica.CopiaRotta("COPIE_DB_CHIAVE manca nel .env: nessuna copia")
    cartella.mkdir(parents=True, exist_ok=True)
    file = cartella / logica.nome_del(adesso.date())
    stato, fatto = _leggi_stato(file) if file.exists() else {}, False
    if not stato:
        stato, fatto = await _crea(file, segreto), True
    # Prima il canale, poi la prova: una prova fallita non deve lasciare la copia solo su questo server.
    if not stato["caricata"] and (canale := await _canale(bot)) is not None:
        await _carica(bot, canale, file, stato)
        stato["caricata"], fatto = True, True
        _scrivi_stato(file, stato)
    if adesso.weekday() == GIORNO_PROVA and "prova" not in stato:
        tabelle = await _in_thread(logica.prova_ripristino, file, segreto, config.DATABASE_URL)
        if tabelle is None:
            logger.warning("Prova di ripristino saltata: manca il database %s%s.", logica.nome_database(config.DATABASE_URL), logica.SUFFISSO_PROVA)
        stato["prova"], fatto = tabelle, True
        _scrivi_stato(file, stato)
    return fatto


async def giro(bot: Any, adesso: dt.datetime, cartella: Path = CARTELLA) -> None:
    try:
        if await fai_copia(bot, adesso, cartella):
            logger.info("Copia del database fatta.")
    except (logica.CopiaRotta, discord.DiscordException, OSError) as exc:
        logger.error("Copia del database non riuscita: %s", exc)
        avvisi_owner.caduto(bot, SERVIZIO, str(exc))
    else:
        if adesso.hour >= ORA_UTC:
            avvisi_owner.tornato(bot, SERVIZIO)


def avvia(bot: Any):
    """Solo con ENVIRONMENT=production, o se la chiave c'è: un bot di prova non deve mandare avvisi."""

    @giro_periodico(hours=1, subito=True)
    async def _copia_del_database() -> None:
        await bot.wait_until_ready()
        await giro(bot, discord.utils.utcnow())

    if config.is_production or os.environ.get("COPIE_DB_CHIAVE", "").strip():
        _copia_del_database.start()
    return _copia_del_database
