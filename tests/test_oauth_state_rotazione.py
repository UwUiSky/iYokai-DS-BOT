"""
tests/test_oauth_state_rotazione.py
===================================
Rotazione di OAUTH_ENCRYPTION_KEY: i link già mandati (state firmato con la chiave vecchia) valgono ancora;
i nuovi si firmano con la prima chiave dell'elenco (#173 voce 6).
"""
from core.oauth_crypto import generate_key
from core.restore_oauth_logic import RestoreState, decode_and_verify_state, encode_state

STATO = RestoreState(source_guild_id=1, target_guild_id=2, user_id=3)


def test_un_link_firmato_con_la_chiave_vecchia_vale_dopo_la_rotazione():
    vecchia, nuova = generate_key(), generate_key()
    link = encode_state(STATO, vecchia)
    letto = decode_and_verify_state(link, f"{nuova},{vecchia}")
    assert letto is not None and letto.user_id == 3


def test_i_link_nuovi_si_firmano_con_la_prima_chiave():
    vecchia, nuova = generate_key(), generate_key()
    link = encode_state(STATO, f"{nuova},{vecchia}")
    assert decode_and_verify_state(link, nuova) is not None
    assert decode_and_verify_state(link, vecchia) is None


def test_una_chiave_non_nell_elenco_non_firma():
    a, b, estranea = generate_key(), generate_key(), generate_key()
    assert decode_and_verify_state(encode_state(STATO, estranea), f"{a},{b}") is None


def test_una_parte_rovinata_dell_elenco_non_rompe_la_verifica():
    vecchia = generate_key()
    link = encode_state(STATO, vecchia)
    assert decode_and_verify_state(link, f"@@@,{vecchia}") is not None


def test_chiave_singola_come_prima():
    k = generate_key()
    assert decode_and_verify_state(encode_state(STATO, k), k) is not None
