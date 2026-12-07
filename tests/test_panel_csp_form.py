"""
tests/test_panel_csp_form.py
============================
Caccia al pannello (#177, WB1) voce 3: `form-action` ammette ogni host verso cui un modulo del pannello rimanda
(Discord, Twitch, Patreon); i browser controllano `form-action` anche sui redirect.
"""

from urllib.parse import urlsplit

from core import patreon_service, ruoli_collegati_logic, web_panel_logic as logica


def _form_action(csp: str) -> str:
    return next(p for p in csp.split(";") if p.strip().startswith("form-action"))


def test_csp_ammette_gli_host_oauth_usati_davvero():
    azione = _form_action(logica.CSP)
    for url in (logica.DISCORD_AUTORIZZA, ruoli_collegati_logic.URL_TWITCH_AUTORIZZA, patreon_service.URL_AUTORIZZA):
        parti = urlsplit(url)
        assert f"{parti.scheme}://{parti.netloc}" in azione, url


def test_le_csp_derivate_hanno_lo_stesso_form_action():
    for csp in (logica.CSP_CLIP, logica.CSP_TICKET, logica.CSP_VERIFICA):
        assert _form_action(csp) == _form_action(logica.CSP)


def test_form_action_non_e_un_jolly():
    assert "*" not in _form_action(logica.CSP) and "unsafe" not in logica.CSP
