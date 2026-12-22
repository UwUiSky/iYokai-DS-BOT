"""
cogs/music/_comune.py
=====================
Costanti e piccole funzioni usate da tutti i file del cog della musica.
Funzioni coperte: SPEC §9
"""

from __future__ import annotations

import logging

from discord import app_commands

from core import music_sources as fonti_musicali
from core.command_groups import SOTTOGRUPPI
from core.config import config
from core.music_logic import LavalinkNodeConfig, parse_lavalink_nodes
from core.music_nodes import MAIN_KEY, MusicNodeManager, worker_key


logger = logging.getLogger("iyokai.music")

MODULE_MUSIC = "music"

# Sotto-gruppi di /music e di /owner (un solo livello).
SG_LOOP = ("loop", "Ripete la traccia corrente o l'intera coda.")
SG_VOLUME = ("volume", "Controlla il volume della riproduzione (0-200, come Discord).")
# Brani suonati in un canale vuoto prima di uscire (valore predefinito di wavelink).
CANALE_VUOTO_BRANI_DEFAULT = 3

SG_CODA = SOTTOGRUPPI["music coda"]
SG_NONSTOP = ("nonstop", "Riproduzione continua in loop sulla sessione musicale attiva.")
RADIO = ("radio", "Radio 24/7 condivisa del bot")


# Scelte fisse di /music play (6, il tetto è 25): le fonti spente rispondono con un messaggio.
SCELTE_FONTE = [
    app_commands.Choice(name=fonti_musicali.FONTI[nome].etichetta, value=nome)
    for nome in fonti_musicali.FONTI_DI_RICERCA
]

# Chiavi dei due messaggi: si traducono dove si mostrano (nella lingua di chi ha usato il comando).
MSG_ALTRO_CANALE = "music_player_il_music_bot_e_in_un_altro_canale"
MSG_NESSUN_NODO = "music_player_nessun_nodo_lavalink"


def crea_gestore_nodi() -> MusicNodeManager:
    """
    Nodi pubblici SOLO da LAVALINK_NODES (.env) — nel codice non ce n'è
    nessuno (LIM-54) — e il nodo locale/self-hostato (LAVALINK_HOST/
    PORT/PASSWORD), che nella scelta viene sempre per ultimo (LIM-42).
    """
    pubblici = parse_lavalink_nodes(config.LAVALINK_NODES)
    locale = LavalinkNodeConfig(
        uri=f"http://{config.LAVALINK_HOST}:{config.LAVALINK_PORT}",
        password=config.LAVALINK_PASSWORD,
    )
    return MusicNodeManager(pubblici, locale)


def chiave_del_bot(bot) -> str:
    """'main' per il bot principale, 'w<N>' per il worker N."""
    indice = getattr(bot, "worker_index", None)
    return worker_key(indice) if isinstance(indice, int) else MAIN_KEY
