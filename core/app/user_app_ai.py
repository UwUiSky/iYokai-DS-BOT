"""
core/app/user_app_ai.py
=======================
Le richieste all'AI di iYokai App (SPEC §B.2: Traduci, Spiega o riassumi) passano dallo snodo comune
(`core/ai/ai_servizio.py`). Fuori da un server l'AI usa solo fornitori gratuiti, senza quote del server: vale il
limite al minuto della persona. Il testo di un messaggio non si salva né si riusa per altri (niente cache).
Funzioni coperte: SPEC §B.2 (NF-36, #107, SC2-5)
Dipende da: core/ai/ai_servizio.py
"""

from __future__ import annotations

import logging

from core.ai_servizio import AINonDisponibile, RichiestaAI, servizio_ai
from core.user_app_messaggi import MAX_TESTO_AI

logger = logging.getLogger("iyokai.user_app_ai")


def contesto_ai_app(interaction) -> tuple[int | None, int | None, bool]:
    """
    (server, canale, solo_non_addestranti) per una richiesta AI nata da un'interazione dell'app.
    Fuori da un server (messaggi privati): nessuna regola di server. In un server dove c'è il bot principale: valgono le
    regole AI di quel server. In un server dove non si leggono (bot assente, errore): solo fornitori che non addestrano.
    """
    guild_id = getattr(interaction, "guild_id", None)
    if guild_id is None:
        return None, None, False
    try:
        cliente = interaction.client
        # l'app ha il suo client con `bot_principale`; chiamata dal bot principale, il bot è il client stesso
        principale = cliente.bot_principale if hasattr(cliente, "bot_principale") else cliente
        if principale is not None and principale.get_guild(guild_id) is not None:
            return guild_id, getattr(interaction, "channel_id", None), False
    except Exception:  # noqa: BLE001 - regole non leggibili: lato sicuro
        logger.warning("Server dell'app non riconosciuto.", exc_info=True)
    return None, None, True


async def chiedi_ai_app(
    user_id: int, funzione: str, tipo: str, testo: str, istruzioni: str, lingua: str,
    guild_id: int | None = None, channel_id: int | None = None, solo_non_addestranti: bool = False,
) -> tuple[str | None, str | None]:
    """(testo dell'AI, None) oppure (None, motivo da mostrare): ogni funzione risponde sempre.
    Con `guild_id` (testo letto da un server) valgono le regole AI di quel server; `contesto_ai_app` lo decide."""
    richiesta = RichiestaAI(
        user_id=user_id, funzione=funzione, tipo=tipo, testo=testo[:MAX_TESTO_AI], guild_id=guild_id, channel_id=channel_id,
        istruzioni=istruzioni, messaggi_utenti=True, lingua=lingua, riusa=False, solo_non_addestranti=solo_non_addestranti,
    )
    try:
        risposta = await servizio_ai().richiedi(richiesta)
    except AINonDisponibile as exc:
        return None, exc.testo_in(lingua)
    except Exception:  # noqa: BLE001 - database o fornitori in errore: si risponde senza AI
        logger.warning("Richiesta AI dell'app %s non riuscita.", funzione, exc_info=True)
        return None, AINonDisponibile("fornitori_fermi").testo_in(lingua)
    return (risposta.testo or None), (None if risposta.testo else AINonDisponibile("fornitori_fermi").testo_in(lingua))
