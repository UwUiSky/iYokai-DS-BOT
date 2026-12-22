"""
tests/test_sicurezza_web_ip.py
==============================
W3: i limiti per IP contano la rete /64 di un IPv6 (l'IPv4 intero) e un eccesso di codici di accoppiamento non scarta
quelli degli altri. W4: di `X-Forwarded-For` vale solo l'ultimo valore, quello scritto dal proxy fidato.
Funzioni coperte: SPEC §24.1
"""

from datetime import datetime, timezone

from aiohttp.test_utils import make_mocked_request
from multidict import CIMultiDict

from core import web_panel_logic as regole
from core.anticheat import iyokai_ac_servizio as ac
from core.repositories.desktop_repo import DesktopRepository
from core.webhook_rate_tracker import WebhookRateTracker

A, B, ALTRA = "2001:db8:1:2::1", "2001:db8:1:2:ffff:ffff:ffff:ffff", "2001:db8:1:3::1"


def test_la_stessa_64_conta_come_un_solo_indirizzo():
    for chiave in ("{}", "ip:{}", "voto-ip:{}", "patreon-ip:{}"):
        limite = regole.LimiteFrequenza(1, 60)
        assert limite.consenti(chiave.format(A))
        assert not limite.consenti(chiave.format(B)), chiave
        assert limite.consenti(chiave.format(ALTRA))
    limite = regole.LimiteFrequenza(1, 60)
    assert limite.consenti("10.0.0.1") and limite.consenti("10.0.0.2") and limite.consenti("u:12")
    assert not limite.consenti("::ffff:10.0.0.1")  # l'IPv4 scritto come IPv6 è lo stesso


def test_la_64_vale_anche_per_webhook_e_codici_torneo():
    tracker, adesso = WebhookRateTracker(), datetime.now(timezone.utc)
    assert tracker.allow(f"ip:{A}", adesso, 1, 60)
    assert not tracker.allow(f"ip:{B}", adesso, 1, 60) and tracker.count_recent(f"ip:{B}", adesso, 60) == 1
    limite = regole.LimiteFrequenza(1, 60)
    limite.consenti(A)
    assert ac._piena(limite, B)


def _richiesta(remoto, *valori):
    intestazioni = CIMultiDict([("X-Forwarded-For", v) for v in valori])
    richiesta = make_mocked_request("GET", "/", headers=intestazioni)
    return richiesta.clone(remote=remoto)


def test_vale_solo_l_ultimo_valore_scritto_dal_proxy():
    fidati = frozenset({"127.0.0.1"})
    assert regole.ip_da_richiesta(_richiesta("127.0.0.1", "9.9.9.9", "5.5.5.5"), fidati) == "5.5.5.5"
    assert regole.ip_da_richiesta(_richiesta("127.0.0.1", "9.9.9.9, 8.8.8.8", "7.7.7.7, 5.5.5.5"), fidati) == "5.5.5.5"
    assert regole.ip_da_richiesta(_richiesta("127.0.0.1", "non-un-ip"), fidati) == "127.0.0.1"
    assert regole.ip_da_richiesta(_richiesta("8.8.4.4", "5.5.5.5"), fidati) == "8.8.4.4"


async def test_i_codici_in_eccesso_non_scartano_quelli_degli_altri(clean_db):
    repo = DesktopRepository(pool_provider=lambda: clean_db)
    assert await repo.crea_accoppiamento("vittima", "v", "a" * 64, "PC", 100, rete="10.0.0.1")
    esiti = [await repo.crea_accoppiamento(f"x{i}", f"c{i}", "b" * 64, "PC", 100, rete=A if i % 2 else B) for i in range(20)]
    assert esiti.count(True) == repo.MAX_APERTI_PER_RETE  # chi esagera (una /64) viene rifiutato
    assert await repo.stato_accoppiamento("vittima") is not None
    pieno = [await repo.crea_accoppiamento(f"y{i}", f"d{i}", "c" * 64, "PC", 8, rete=f"10.0.1.{i}") for i in range(5)]
    assert False in pieno  # oltre il tetto di tutti si rifiuta, non si scarta
    assert await repo.stato_accoppiamento("vittima") is not None
