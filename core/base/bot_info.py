"""
core/base/bot_info.py
=====================
Informazioni sul bot per `/utility info` (CFG-046, #122): versione del codice e link di
invito, anche di iYokai Mod (D15).
Funzioni coperte: SPEC §20 (NF-05), catalogo #122, parte E (D15)
"""

from __future__ import annotations

import functools
import subprocess
from pathlib import Path

import discord

RADICE = Path(__file__).resolve().parent.parent.parent
# Permessi chiesti nell'invito: il bot ha moduli di sicurezza e moderazione, che ne richiedono molti.
PERMESSI_INVITO = discord.Permissions(administrator=True)
# iYokai Mod: solo ciò che serve a log, AutoMod, anti-raid, anti-nuke e spam-trap.
PERMESSI_MOD = discord.Permissions(
    view_channel=True, send_messages=True, send_messages_in_threads=True, create_public_threads=True,
    embed_links=True, attach_files=True, read_message_history=True, manage_messages=True,
    kick_members=True, ban_members=True, moderate_members=True, manage_roles=True,
)
# iYokai NSFW: risponde ai suoi comandi e pubblica nei canali vietati ai minori.
PERMESSI_NSFW = discord.Permissions(
    view_channel=True, send_messages=True, send_messages_in_threads=True, embed_links=True, attach_files=True,
    read_message_history=True,
)


@functools.cache
def versione_codice() -> str:
    """Il commit in uso (7 caratteri) o «sconosciuta» se la cartella non è un repository git."""
    try:
        uscita = subprocess.run(
            ["git", "-C", str(RADICE), "rev-parse", "--short=7", "HEAD"],
            capture_output=True, text=True, timeout=5, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return "sconosciuta"
    testo = uscita.stdout.strip()
    return testo if uscita.returncode == 0 and testo else "sconosciuta"


@functools.cache
def commit_completo() -> str | None:
    """Lo SHA intero del commit in uso, o None se la cartella non è un repository git."""
    try:
        uscita = subprocess.run(
            ["git", "-C", str(RADICE), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=5, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return None
    testo = uscita.stdout.strip()
    return testo if uscita.returncode == 0 and len(testo) == 40 else None


def url_invito(application_id: int | None, guild_id: int | None = None) -> str | None:
    """
    Il link per aggiungere il bot a un server, o None se l'ID dell'applicazione non c'è ancora.
    Con `guild_id` il server è già scelto nella pagina di invito.
    """
    if not application_id:
        return None
    extra = {"guild": discord.Object(id=guild_id)} if guild_id else {}
    return discord.utils.oauth_url(
        application_id, permissions=PERMESSI_INVITO, scopes=("bot", "applications.commands"), **extra
    )


def url_invito_nsfw(application_id: int | None, guild_id: int | None = None) -> str | None:
    """Il link per aggiungere iYokai NSFW: solo i permessi per pubblicare (lo mostra la pagina dell'età, a chi l'ha verificata)."""
    if not application_id:
        return None
    extra = {"guild": discord.Object(id=guild_id)} if guild_id else {}
    return discord.utils.oauth_url(application_id, permissions=PERMESSI_NSFW, scopes=("bot", "applications.commands"), **extra)


def url_invito_mod(application_id: int | None, guild_id: int | None = None) -> str | None:
    """Il link per aggiungere iYokai Mod (niente comandi propri, solo lo scope `bot`)."""
    if not application_id:
        return None
    extra = {"guild": discord.Object(id=guild_id)} if guild_id else {}
    return discord.utils.oauth_url(application_id, permissions=PERMESSI_MOD, scopes=("bot",), **extra)
