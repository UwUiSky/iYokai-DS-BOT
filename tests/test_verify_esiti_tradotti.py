"""
tests/test_verify_esiti_tradotti.py
===================================
Gli esiti della verifica escono nella lingua di chi si verifica, non in inglese fisso;
nel database resta il testo stabile (MOD1, voce 4).
Funzioni coperte: SPEC §4.1, §4.6
"""
import itertools

import pytest

from cogs.security import verify as modulo_verify
from core.i18n import LINGUE, t
from core.verify_logic import VerifyOutcome, decide_verify_outcome

CASI = {
    "verify_esito_blacklist": (False, dict(is_whitelisted=False, is_blacklisted=True, age_ok=True, mutual_ok=True, captcha_ok=True)),
    "verify_esito_whitelist": (True, dict(is_whitelisted=True, is_blacklisted=False, age_ok=False, mutual_ok=False, captcha_ok=False)),
    "verify_esito_eta": (False, dict(is_whitelisted=False, is_blacklisted=False, age_ok=False, mutual_ok=True, captcha_ok=True)),
    "verify_esito_mutui": (False, dict(is_whitelisted=False, is_blacklisted=False, age_ok=True, mutual_ok=False, captcha_ok=True)),
    "verify_esito_captcha": (False, dict(is_whitelisted=False, is_blacklisted=False, age_ok=True, mutual_ok=True, captcha_ok=False)),
    "verify_esito_ok": (True, dict(is_whitelisted=False, is_blacklisted=False, age_ok=True, mutual_ok=True, captcha_ok=True)),
}


@pytest.mark.parametrize("chiave", list(CASI))
def test_ogni_esito_ha_la_sua_chiave(chiave):
    successo, dati = CASI[chiave]
    esito = decide_verify_outcome(**dati)
    assert esito.chiave == chiave
    assert esito.success is successo


@pytest.mark.parametrize("chiave,lingua", list(itertools.product([*CASI, "verify_esito_eta_dal"], LINGUE)))
def test_ogni_esito_e_tradotto_in_tutte_le_lingue(chiave, lingua):
    testo = t(chiave, lingua, data="<t:1:D>")
    assert testo and testo != chiave
    if lingua != "en-US":
        assert testo != t(chiave, "en-US", data="<t:1:D>")


def test_il_testo_per_l_utente_e_nella_sua_lingua():
    esito = decide_verify_outcome(False, False, True, True, False)
    assert modulo_verify.testo_esito(esito, "it") == "La verifica con il captcha non è riuscita."
    assert modulo_verify.testo_esito(esito, "en-US") == "The captcha verification failed."
    # il testo salvato nel database non cambia (verify_repo lo cerca per uguaglianza)
    assert esito.reason == "Captcha verification failed."


def test_l_attesa_per_l_eta_porta_la_data():
    esito = VerifyOutcome(False, "x", "verify_esito_eta_dal", 1700000000)
    assert "<t:1700000000:D>" in modulo_verify.testo_esito(esito, "it")


def test_senza_chiave_si_mostra_il_testo_gia_pronto():
    assert modulo_verify.testo_esito(VerifyOutcome(True, "già pronto"), "de") == "già pronto"
