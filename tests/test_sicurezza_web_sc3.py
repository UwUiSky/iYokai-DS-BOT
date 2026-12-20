"""
tests/test_sicurezza_web_sc3.py
===============================
Correzioni di sicurezza di pannello, API e Desktop (caccia SC3, campagna «sicurezza 10», #150).
"""
from core import desktop_staff as ds
from tests.test_desktop_staff import CANALE, G, ME, _mondo, repo  # noqa: F401 - fixture


async def test_blocca_dal_desktop_vuole_il_livello_mod(repo):
    # «Gestisci canali» nel canale ma né «Modera membri» né ruolo mod: /mod-canali lock lo rifiuta (Livello.MOD).
    m = _mondo(moderate=False, admin=False)
    for azione in ("blocca_canale", "sblocca_canale"):
        assert await ds.esegui(m.bot, ME, G, azione, {"channel_id": CANALE}) == ds.NESSUN_PERMESSO
    assert not m.canale.set_permissions.await_count


async def test_timeout_dal_desktop_vuole_il_livello_mod(repo):
    m = _mondo(moderate=False, admin=False)
    assert await ds.esegui(m.bot, ME, G, "timeout", {"target_id": 20, "minuti": 5}) == ds.NESSUN_PERMESSO
    assert not m.altro.timeout.await_count


async def test_il_ruolo_mod_basta_per_bloccare(repo, monkeypatch):
    from core import command_access
    from core.command_access import TipoRuolo

    m = _mondo(moderate=False, admin=False)
    m.io.roles = [SimpleNamespaceRuolo(5)]
    monkeypatch.setattr(command_access, "leggi_ruolo", _ruolo_mod(5))
    m.guild.get_role = lambda r: object() if r == 5 else None
    assert await ds.esegui(m.bot, ME, G, "blocca_canale", {"channel_id": CANALE}) == ds.OK
    assert TipoRuolo.MOD


def SimpleNamespaceRuolo(i):
    from types import SimpleNamespace
    return SimpleNamespace(id=i)


def _ruolo_mod(rid):
    async def _f(guild_id, tipo):
        from core.command_access import TipoRuolo
        return rid if tipo is TipoRuolo.MOD else None
    return _f
