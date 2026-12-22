"""
core/verifica/verify_opzioni.py
===============================
I punti unici (D16) di due scelte della verifica che non sono un semplice valore: i ruoli extra dati insieme al «non verificato» e la modalità
cieca (la verifica sospesa per qualche ora). Li usano `/admin-sicurezza-verifica opzioni` e `tempi` e la pagina «Verifica» del pannello.
Funzioni coperte: VER-020, SPEC §24.15 (WP1, #91)
Dipende da: core/base/database.py, core/ruoli/role_safety.py
"""

from __future__ import annotations

import time

import discord

from core.config_schema import ImpostazioneNonValida
from core.database import db
from core.role_safety import check_role_assignable

SETTING_RUOLI_EXTRA = "verify_extra_role_ids"
SETTING_SOSPESA_FINO = "verify_sospesa_fino"  # epoch di fine della modalità cieca (0 = spenta)
MAX_RUOLI_EXTRA = 3
MAX_ORE_SOSPENSIONE = 720


async def leggi_ruoli_extra(guild_id: int) -> list[int]:
    valore = await db.get_guild_setting(guild_id, SETTING_RUOLI_EXTRA)
    return [r for r in valore if isinstance(r, int) and not isinstance(r, bool)][:MAX_RUOLI_EXTRA] if isinstance(valore, list) else []


def motivo_ruolo_non_assegnabile(guild: discord.Guild, ruoli: list[discord.Role], autore: discord.Member, lingua: str = "it") -> str | None:
    """Il motivo (già scritto) per cui il bot non può dare uno di questi ruoli a chiunque entri, o None."""
    for ruolo in ruoli:
        motivo = check_role_assignable(guild, ruolo, autore, self_service=True, lingua=lingua)
        if motivo is not None:
            return f"{ruolo.mention}: {motivo}"
    return None


async def imposta_ruoli_extra(guild: discord.Guild, ruoli: list[discord.Role], autore: discord.Member | None, changed_by: int | None, lingua: str = "it") -> list[int]:
    """Sceglie i ruoli extra della verifica (al massimo `MAX_RUOLI_EXTRA`); una lista vuota li toglie. Ritorna gli id salvati.

    `ImpostazioneNonValida` se sono troppi o se il bot non può darne uno a chiunque entri (stesso controllo di `/admin-sicurezza-verifica opzioni`).
    """
    if len(ruoli) > MAX_RUOLI_EXTRA:
        raise ImpostazioneNonValida("impval_verifica_extra_massimo", massimo=MAX_RUOLI_EXTRA)
    if ruoli:
        if autore is None:
            raise ImpostazioneNonValida("impval_membro_assente")
        motivo = motivo_ruolo_non_assegnabile(guild, ruoli, autore, lingua)
        if motivo is not None:
            raise ImpostazioneNonValida("impval_testo_pronto", testo=motivo)
    ids = [r.id for r in ruoli]
    await db.set_guild_setting(guild.id, SETTING_RUOLI_EXTRA, ids or None, changed_by=changed_by)
    return ids


async def leggi_sospensione(guild_id: int) -> int:
    valore = await db.get_guild_setting(guild_id, SETTING_SOSPESA_FINO, 0)
    return valore if isinstance(valore, int) and not isinstance(valore, bool) else 0


async def imposta_sospensione(guild_id: int, ore: int, changed_by: int | None) -> int:
    """Modalità cieca: per `ore` ore chi entra riceve subito il ruolo; 0 la spegne. Ritorna l'epoch di fine (0 = spenta)."""
    if not isinstance(ore, int) or isinstance(ore, bool) or not 0 <= ore <= MAX_ORE_SOSPENSIONE:
        raise ImpostazioneNonValida("impval_numero_intero")
    fino = int(time.time()) + ore * 3600 if ore else 0
    await db.set_guild_setting(guild_id, SETTING_SOSPESA_FINO, fino, changed_by=changed_by)
    return fino
