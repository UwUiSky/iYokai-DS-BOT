"""
cogs/leveling/_comune.py
========================
Quello che serve a più comandi dei livelli e dell'economia: controllo del modulo, limiti dei testi, tempi leggibili.
Funzioni coperte: SPEC §15
"""

from __future__ import annotations

import logging

import discord
from discord import app_commands

from core.allegati_cancello import AllegatiSottoCarico, leggi_allegato
from core.database import db
from core.i18n import testo_per
from core.repositories.leveling_repo import leveling_repo
from core.rank_card_image import (
    SfondoNonValido,
    prepara_sfondo,
)
from core.safe_image import MAX_IMAGE_BYTES, run_image_task
from core.sfondi_pronti import SFONDI_PRONTI, disegna_sfondo_pronto

logger = logging.getLogger("iyokai.leveling")

MODULE_LEVELING = "leveling"


# Limite di Discord per il motivo scritto nel registro di controllo.
LIMITE_MOTIVO = 512
LIMITE_TITOLO_EMBED = 256


async def _sfondo_pronto(allegato: discord.Attachment) -> tuple[bytes | None, str | None]:
    """
    NF-12: prepara lo sfondo con immagine (sempre nella sandbox di Pillow, fuori dal ciclo principale).
    Restituisce (immagine pronta, None) oppure (None, CHIAVE del testo d'errore): chi mostra l'errore lo traduce.
    """
    if allegato.size > MAX_IMAGE_BYTES:
        return None, "leveling_sfondo_troppo_grande"
    if not (allegato.content_type or "").startswith("image/"):
        return None, "leveling_sfondo_non_immagine"
    try:
        originale = await leggi_allegato(allegato)
        return await run_image_task(prepara_sfondo, originale), None
    except SfondoNonValido:
        return None, "leveling_sfondo_non_apribile"
    except (discord.HTTPException, AllegatiSottoCarico):
        return None, "leveling_sfondo_non_scaricato"


async def _completa_sfondo_pronto(interaction: discord.Interaction, scritto: str) -> list[app_commands.Choice[str]]:
    """LIV-053: gli sfondi pronti (a completamento: nessun peso in più nel gruppo, D56)."""
    cerca = scritto.lower()
    return [app_commands.Choice(name=nome, value=i) for i, nome in SFONDI_PRONTI.items() if cerca in nome.lower() or cerca in i][:25]


async def _sfondo_dal_catalogo(id_sfondo: str) -> bytes | None:
    """LIV-053: uno degli sfondi pronti, disegnato fuori dal ciclo principale. None se l'id non è nell'elenco."""
    if id_sfondo not in SFONDI_PRONTI:
        return None
    return await run_image_task(disegna_sfondo_pronto, id_sfondo)


async def _salva_sfondo(user_id: int, allegato: discord.Attachment) -> str | None:
    """NF-12: salva lo sfondo personale. Restituisce la chiave del testo d'errore, o None se è andato bene."""
    pronto, errore = await _sfondo_pronto(allegato)
    if pronto is not None:
        await leveling_repo.set_sfondo_card(user_id, pronto)
    return errore


async def _comando_rifiutato(interaction: discord.Interaction) -> bool:
    """
    Controllo comune, prima riga di ogni comando di questo cog (M 9.7).
    True se il comando non va eseguito, dopo aver già avvisato l'utente:
    fuori da un server, oppure con il modulo "leveling" spento su questo
    server. Il test tests/test_leveling_modulo_spento.py passa in
    rassegna tutti i comandi: uno nuovo senza questa riga lo fa fallire.
    """
    if interaction.guild is None:
        await interaction.response.send_message(
            await testo_per(interaction, "guild_only_command"), ephemeral=True
        )
        return True
    if await db.is_module_active_for_guild(interaction.guild.id, MODULE_LEVELING):
        return False
    await interaction.response.send_message(
        await testo_per(interaction, "leveling_questo_modulo_non_attivo_su"),
        ephemeral=True,
    )
    return True


def _format_seconds(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds}s"
    minutes = seconds // 60
    if minutes < 60:
        return f"{minutes}m"
    hours = minutes // 60
    remaining_minutes = minutes % 60
    return f"{hours}h {remaining_minutes}m"


# Gli ID dello shop sono interi a 32 bit nel database: oltre darebbe un errore di Postgres.
IdOggetto = app_commands.Range[int, 1, 2_147_483_647]
