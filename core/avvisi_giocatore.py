"""
core/avvisi_giocatore.py
========================
D190 §8: ogni segnale (anticheat o secondo account) diventa un avviso nello storico del giocatore del server, visibile ad
admin e moderatori con le note del membro. L'avviso è una nota scritta dal bot con la fonte davanti. Lo stesso segnale non
si ripete nello stesso giorno. Gli avvisi non bannano nessuno: decide una persona.
Funzioni coperte: D190 §8 (#182)
Dipende da: core/repositories/moderation_repo.py
"""

from __future__ import annotations

from core.i18n import t

FONTE_AC = "ac"
FONTE_SECONDO_ACCOUNT = "secondo_account"
FONTI = (FONTE_AC, FONTE_SECONDO_ACCOUNT)
NOTA_MAX = 1000


async def registra(guild_id: int, user_id: int, fonte: str, dettaglio: str, *, bot_id: int, lingua: str = "it") -> int | None:
    """
    Scrive l'avviso nello storico di `user_id` nel server. Torna il numero della nota, o None se lo stesso avviso c'è già
    da meno di un giorno. `fonte` sconosciuta = errore di chi scrive il codice.
    """
    if fonte not in FONTI:
        raise ValueError(f"fonte_sconosciuta:{fonte}")  # errore di programmazione, mai mostrato agli utenti
    from core.repositories.moderation_repo import moderation_repo

    nota = t("avviso_corpo", lingua, fonte=t(f"avviso_fonte_{fonte}", lingua), dettaglio=" ".join(dettaglio.split()))[:NOTA_MAX]
    return await moderation_repo.add_nota_unica_del_giorno(guild_id, user_id, bot_id, nota)
