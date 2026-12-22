"""
tests/support/owner_finto.py
============================
`totp_concesso`: il codice TOTP dell'owner sempre buono, per i test che provano il lavoro di un comando e non la sua
porta (la porta ha test_secondo_fattore e test_owner_comandi_totp). Si importa nel file e si chiede per nome.
"""

import pytest


@pytest.fixture
def totp_concesso(monkeypatch):
    from core import owner_totp

    async def _si(*_, **_altro):
        return True

    monkeypatch.setattr(owner_totp, "richiedi", _si)
