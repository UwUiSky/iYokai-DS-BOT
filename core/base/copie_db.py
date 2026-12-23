"""
core/base/copie_db.py
=====================
Le copie di ogni notte, alle 00:00 UTC (D234). Una intera di tutto il database, cifrata, sul server dell'owner: si tengono 30 giorni e
la domenica si ripristina davvero in un database di prova. Poi quelle di ogni server Discord (core/backup/copia_server.py).
Se il bot era spento, o qualcosa va storto, si riprova ogni ora; l'owner riceve un avviso quando le copie si fermano e quando tornano.
Funzioni coperte: SPEC D.22 (D234)
Dipende da: core/base/copie_db_logic.py, core/backup/copia_server.py, core/base/avvisi_owner.py
"""

from __future__ import annotations

import asyncio
import datetime as dt
import logging
import os
import shutil
from pathlib import Path
from typing import Any

import discord

from core import copie_db_logic as logica
from core.avvisi_owner import avvisi_owner
from core.config import config
from core.giro_periodico import giro_periodico

logger = logging.getLogger("iyokai.copie_db")

CARTELLA = Path(__file__).resolve().parents[2] / "data" / "copie_db"
GIORNO_PROVA = 6     # domenica
SERVIZIO, SERVIZIO_PROVA = "copia del database", "prova di ripristino del database"


def chiave() -> str:
    return os.environ.get("COPIE_DB_CHIAVE", "").strip()


async def _in_thread(funzione, *argomenti):
    try:
        return await asyncio.to_thread(funzione, *argomenti)
    except asyncio.CancelledError:
        logica.ferma_processi()  # se no lo spegnimento del bot aspetterebbe la fine della copia
        raise


def spazio_basta(cartella: Path) -> bool:
    """Serve posto per una copia grande il doppio dell'ultima (almeno 500 MB): un disco pieno ferma anche PostgreSQL."""
    ultima = max((f.stat().st_size for f in cartella.iterdir() if logica.NOME.match(f.name)), default=0)
    return shutil.disk_usage(cartella).free > max(500 * 1024 * 1024, 2 * ultima)


async def copia_intera(adesso: dt.datetime, cartella: Path) -> None:
    """La copia di oggi, se manca. Le vecchie si tolgono solo dopo che questa è riuscita."""
    cartella.mkdir(parents=True, exist_ok=True)
    file = cartella / logica.nome_del(adesso.date())
    if file.exists():
        return
    if len(chiave()) < logica.MIN_CHIAVE:
        raise logica.CopiaRotta("COPIE_DB_CHIAVE manca nel .env: nessuna copia")
    if not spazio_basta(cartella):
        raise logica.CopiaRotta("spazio su disco quasi finito")
    await _in_thread(logica.esporta, config.DATABASE_URL, chiave(), file)
    tolte = await _in_thread(logica.pulisci_cartella, cartella, adesso.date())
    logger.info("Copia del database fatta: %s, %d MB. Tolte %d copie vecchie.", file.name, file.stat().st_size >> 20, len(tolte))


async def prova_domenicale(adesso: dt.datetime, cartella: Path) -> None:
    file = cartella / logica.nome_del(adesso.date())
    segno = file.with_name(file.name + ".provata")
    if adesso.weekday() != GIORNO_PROVA or segno.exists():
        return
    tabelle = await _in_thread(logica.prova_ripristino, file, chiave(), config.DATABASE_URL)
    if tabelle is None:
        logger.warning("Prova di ripristino saltata: manca il database %s%s.", logica.nome_database(config.DATABASE_URL), logica.SUFFISSO_PROVA)
    segno.write_text(str(tabelle), encoding="utf-8")


async def giro(bot: Any, adesso: dt.datetime, cartella: Path = CARTELLA) -> None:
    from core import copia_server

    for servizio, lavoro in ((SERVIZIO, copia_intera), (SERVIZIO_PROVA, prova_domenicale)):
        try:
            await lavoro(adesso, cartella)
        except (logica.CopiaRotta, OSError) as exc:
            logger.error("%s: %s", servizio, exc)
            avvisi_owner.caduto(bot, servizio, str(exc))
            break
        avvisi_owner.tornato(bot, servizio)
    if len(chiave()) >= logica.MIN_CHIAVE:
        await copia_server.tutti(bot, adesso)


def avvia(bot: Any):
    """Solo con ENVIRONMENT=production, o se la chiave c'è: un bot di prova non deve mandare avvisi."""

    # A ogni ora piena: a mezzanotte le copie nuove, poi si riprova solo ciò che manca (bot spento, rete, disco).
    @giro_periodico(time=[dt.time(ora) for ora in range(24)])
    async def _copie_della_notte() -> None:
        await bot.wait_until_ready()
        await giro(bot, discord.utils.utcnow())

    from core.copia_server import VistaCopia

    bot.add_view(VistaCopia())  # i bottoni sotto le copie già caricate
    if config.is_production or chiave():
        _copie_della_notte.start()
    return _copie_della_notte
