"""
tests/test_backup_creator_bot_smoke.py
==========================================
Smoke test di BackupCreatorBot — un'istanza si crea correttamente,
non ha comandi propri (esiste solo per creare/clonare server).
"""

from core.backup_creator_bot import BackupCreatorBot


def test_backup_creator_bot_si_istanzia_senza_comandi_propri():
    creator = BackupCreatorBot()

    assert list(creator.tree.get_commands()) == []


def test_backup_creator_bot_ha_allowed_mentions_sicuro():
    # SEC-7
    creator = BackupCreatorBot()
    am = creator.allowed_mentions
    assert am.everyone is False
    assert am.roles is False
    assert am.users is True
    assert am.replied_user is False


def test_backup_creator_bot_ha_solo_gli_intent_che_servono():
    # LIM-49 (#173): niente messaggi (quelli del mirror non sono suoi), niente membri, niente presenze, niente cache dei messaggi.
    creator = BackupCreatorBot()
    intents = creator.intents
    assert intents.guilds and intents.expressions  # server, canali, ruoli, emoji, sticker e suoni
    for spento in ("messages", "guild_messages", "dm_messages", "members", "presences", "message_content",
                   "reactions", "typing", "voice_states", "invites", "webhooks", "guild_scheduled_events"):
        assert getattr(intents, spento) is False, spento
    assert creator._connection.max_messages is None
