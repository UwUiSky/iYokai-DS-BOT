"""
tests/test_greetings_segnaposto.py
==================================
RUO-018..021 (#123): segnaposto in più nei messaggi di benvenuto: numero ordinale,
ID dell'utente, nome visualizzato, ID del server.
"""

from core.greetings_logic import MAX_MESSAGE_LENGTH, lunghezza_dopo_segnaposto, render_template


def _r(testo, **kw):
    base = dict(user_mention="<@5>", username="mario", server_name="S", member_count=1234)
    base.update(kw)
    return render_template(testo, **base)


def test_ordinale_con_punto_delle_migliaia():
    assert _r("sei il {ordinal}") == "sei il 1.234º"
    assert _r("{ordinal}", member_count=7) == "7º"


def test_id_utente_nome_visualizzato_e_id_server():
    out = _r("{userid} {displayname} {serverid}", user_id=5, display_name="Mario Rossi", server_id=99)
    assert out == "5 Mario Rossi 99"


def test_segnaposto_nuovi_senza_dati_restano_scritti():
    assert _r("{userid}") == "{userid}"


def test_la_lunghezza_peggiore_conta_i_segnaposto_nuovi():
    assert lunghezza_dopo_segnaposto("{userid}", "S", 1) >= 20
    assert lunghezza_dopo_segnaposto("{displayname}", "S", 1) >= 32
    assert lunghezza_dopo_segnaposto("{serverid}", "S", 1) >= 20
    assert lunghezza_dopo_segnaposto("{displayname}" * 80, "S", 1) > MAX_MESSAGE_LENGTH


def test_nome_visualizzato_con_menzioni_viene_neutralizzato():
    """Un nome visualizzato come '@everyone' non deve diventare un ping nel testo di benvenuto."""
    from unittest.mock import MagicMock
    from cogs.utility.greetings import _render_for_member
    m = MagicMock()
    m.mention, m.name, m.id = "<@5>", "x", 5
    m.display_name = "@everyone <@&123456789012345678>"
    m.guild.name, m.guild.member_count, m.guild.id = "S @here", 3, 1
    testo = _render_for_member("{displayname} / {server}", m)
    assert "@everyone" not in testo.replace("@\u200beveryone", "") and "@here" not in testo.replace("@\u200bhere", "")
    assert "<@&" not in testo


def test_RUO_022_calcoli_solo_somma_e_sottrazione_di_interi():


    # RUO-022
    from core.greetings_logic import render_template

    def r(t):
        return render_template(t, "@u", "u", "S", 100)

    assert r("{math: 3 + 4 - 2}") == "5"
    assert r("tra {math: {membercount} + 1}!") == "tra 101!"
    assert r("{math: 2 * 3}") == "{math: 2 * 3}"  # niente altro che + e -
    assert r("{math: __import__('os')}") == "{math: __import__('os')}"
    assert r("{math: " + "9" * 40 + " + 1}").startswith("{math:")  # numeri troppo grandi: resta scritto


def test_RUO_026_condizioni_semplici_nel_messaggio():


    # RUO-026
    from core.greetings_logic import lunghezza_dopo_segnaposto, render_template

    def r(t, **k):
        return render_template(t, "@u", "u", "S", 10, **k)

    modello = "Ciao{se_nuovo:7| (account nuovo!)}{se_ruolo:55|, benvenuto socio}"
    assert r(modello, eta_giorni=3, ruoli_ids=frozenset({55})) == "Ciao (account nuovo!), benvenuto socio"
    assert r(modello, eta_giorni=400, ruoli_ids=frozenset()) == "Ciao"
    assert r(modello) == modello  # senza i dati (anteprima senza membro) resta scritto
    assert r("{se_nuovo:7|{user}}", eta_giorni=1).startswith("{se_nuovo:7|")  # niente annidamenti: la condizione non scatta
    # la lunghezza si misura con le condizioni vere
    assert lunghezza_dopo_segnaposto(modello, "S", 10) >= len("Ciao (account nuovo!), benvenuto socio")
