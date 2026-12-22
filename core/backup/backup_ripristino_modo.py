"""
core/backup/backup_ripristino_modo.py
=====================================
Il punto unico (D16) di «come questo server raccoglie il consenso al ripristino degli utenti» (OAuth alla verifica, OAuth al bisogno, solo
invito classico) e del DM automatico ai nuovi membri con l'invito classico. Lo usano `/admin-backup ripristino modo` e la pagina «Pagina di rientro» del pannello.
Chi chiama ha già controllato il permesso di ripristinare.
Funzioni coperte: SPEC §24.15 (WP1, #91), BKP-039
Dipende da: core/base/database.py, core/backup/restore_batch_logic.py
"""

from __future__ import annotations

from core.config_schema import ImpostazioneNonValida
from core.database import db
from core.restore_batch_logic import DEFAULT_RESTORE_MODE, MODE_CLASSIC_INVITE, MODE_ON_DEMAND_OAUTH, MODE_VERIFY_OAUTH

SETTING_RESTORE_MODE = "backup_restore_mode"
SETTING_AUTO_INVITE_ON_JOIN = "backup_auto_invite_on_join"
MODI = (MODE_VERIFY_OAUTH, MODE_ON_DEMAND_OAUTH, MODE_CLASSIC_INVITE)


async def leggi_modo(guild_id: int) -> tuple[str, bool]:
    """(modalità, DM automatico ai nuovi membri). Una modalità salvata che non esiste più vale la modalità di base."""
    modalita = await db.get_guild_setting(guild_id, SETTING_RESTORE_MODE, DEFAULT_RESTORE_MODE)
    return (modalita if modalita in MODI else DEFAULT_RESTORE_MODE), bool(await db.get_guild_setting(guild_id, SETTING_AUTO_INVITE_ON_JOIN, False))


async def imposta_modo(guild_id: int, modalita: str, auto_invito: bool, changed_by: int | None) -> None:
    """Scrive la modalità e il DM automatico (con lo storico). `ImpostazioneNonValida` se la modalità non è una delle tre."""
    if modalita not in MODI:
        raise ImpostazioneNonValida("impval_scelta")
    await db.set_guild_setting(guild_id, SETTING_RESTORE_MODE, modalita, changed_by=changed_by)
    await db.set_guild_setting(guild_id, SETTING_AUTO_INVITE_ON_JOIN, bool(auto_invito), changed_by=changed_by)
