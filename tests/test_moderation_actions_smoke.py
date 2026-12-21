"""
tests/test_moderation_actions_smoke.py
==========================================
"Smoke test": verifica che il cog si carichi davvero dentro un
discord.ext.commands.Bot reale, senza però connettersi al gateway
Discord (bot.load_extension() non richiede login — chiama solo
setup(bot) del modulo, esattamente come farebbe core/base/cog_manager.py
in produzione).

Cosa verifica per davvero:
- il modulo si importa senza errori
- setup(bot) viene eseguito senza eccezioni
- il cog risulta caricato nel bot
- si registra nel PremiumRegistry con i parametri attesi
  (premium_capable=False, com'è nello schema: le azioni base
  restano sempre gratis)
- registra l'handler del tempban nello scheduler

Cosa NON verifica (richiede una connessione Discord vera, quindi va
controllato sul server di test): che /warn, /kick, /ban ecc.
rispondano correttamente a un'interazione reale.

Usa il registry e lo scheduler GLOBALI (non istanze isolate) perché
è esattamente il percorso che main.py segue in produzione tramite
core/base/cog_manager.py — è quello il comportamento da verificare.
Per questo questo file contiene UN SOLO test: registry.register()
solleva un errore se lo stesso nome modulo viene registrato due
volte, quindi setup() per questo cog deve girare una volta sola
nell'intera sessione di test.
"""

import discord
from discord import app_commands
from discord.ext import commands

from core.premium import registry
from core.scheduler import scheduler
from cogs.moderation.actions import MODULE_ACTIONS, setup as actions_setup
from cogs.moderation.actions import SCHEDULED_TEMPBAN_EXPIRE


async def test_actions_cog_si_carica_e_si_registra_correttamente():
    intents = discord.Intents.default()
    bot = commands.Bot(command_prefix="!", intents=intents)

    await actions_setup(bot)

    # Il cog risulta caricato nel bot.
    assert bot.get_cog("ModerationActionsCog") is not None

    # Registrato nel sistema premium, e coerente con lo schema:
    # le azioni base sono SEMPRE gratuite.
    module = registry.get(MODULE_ACTIONS)
    assert module is not None
    assert module.premium_capable is False
    assert module.is_premium_active is False

    # L'handler del tempban è agganciato allo scheduler: se in futuro
    # qualcuno lo rimuove per errore, questo test lo segnala subito
    # invece di scoprirlo mesi dopo con un tempban che non scade mai.
    assert SCHEDULED_TEMPBAN_EXPIRE in scheduler._handlers

    # Motivo (SPEC.md §5.9, MOD-065): nel comando è facoltativo, perché l'obbligo lo decide il server
    # (`mod_motivo_obbligatorio`, di base sì). Per questo ogni azione punitiva deve passare da
    # `risolvi_motivo`, che rifiuta il comando senza motivo quando il server lo vuole. Se qualcuno
    # usa `reason` senza quel passaggio, l'obbligo del server salterebbe: questo test lo blocca.
    # /untimeout non ha reason (è una revoca, non un'azione punitiva) e resta fuori apposta.
    import inspect

    comandi_con_motivo = {"warn", "kick", "ban", "tempban", "unban", "timeout"}
    for command in bot.tree.walk_commands():
        if not isinstance(command, app_commands.Command) or command.name not in comandi_con_motivo:
            continue
        assert any(p.name == "reason" for p in command.parameters), f"/{command.qualified_name}: manca reason"
        sorgente = inspect.getsource(command.callback)
        assert "risolvi_motivo(" in sorgente or "self._prepara_massa(" in sorgente, (
            f"/{command.qualified_name}: il motivo deve passare da risolvi_motivo (obbligo deciso dal server)"
        )
    from cogs.moderation.actions import ModerationActionsCog

    assert "risolvi_motivo(" in inspect.getsource(ModerationActionsCog._prepara_massa)
