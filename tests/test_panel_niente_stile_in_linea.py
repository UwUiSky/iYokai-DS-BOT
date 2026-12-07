"""
tests/test_panel_niente_stile_in_linea.py
=========================================
Caccia al pannello (#177, WB1) voce 6: la CSP ha `style-src 'self'`, quindi nei template niente attributo `style=`
(il browser lo scarta). Si usano classi del foglio di stile o presentation attribute di un <svg>.
"""

import pathlib
import re

from core import web_panel_logic as logica

TEMPLATE = pathlib.Path(__file__).resolve().parent.parent / "pannello_web" / "templates"
CSS = (TEMPLATE.parent / "static" / "pannello.css").read_text(encoding="utf-8")


def test_nessun_template_ha_style_in_linea():
    trovati = [f"{f.name}:{n}" for f in sorted(TEMPLATE.glob("*.html")) for n, riga in enumerate(f.read_text(encoding="utf-8").splitlines(), 1)
               if re.search(r"\sstyle\s*=", riga)]
    assert not trovati, trovati


def test_la_csp_resta_senza_unsafe_inline():
    for csp in (logica.CSP, logica.CSP_CLIP, logica.CSP_TICKET, logica.CSP_VERIFICA):
        assert "unsafe-inline" not in csp


def test_le_classi_usate_al_posto_dello_stile_esistono():
    for classe in (".video-clip", ".barra-colore", ".msg"):
        assert classe in CSS, classe
