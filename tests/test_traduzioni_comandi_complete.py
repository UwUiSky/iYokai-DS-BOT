"""
tests/test_traduzioni_comandi_complete.py
=========================================
Cricchetto D1/#77: ogni comando, gruppo e menu dell'albero VERO ha in tutte le 9 lingue tradotte (en-US, de, es-ES, fr,
ja, ko, ru, uk, zh-CN) il suo nome (anche uguale all'italiano, ma scritto: così si sa che qualcuno l'ha guardato),
la descrizione, e ogni opzione la sua descrizione; i nomi sono validi per Discord; nessun gruppo supera gli 8.000
caratteri con il margine D137 (+30%).
Non coperti: i NOMI delle opzioni e delle scelte (Discord li può tradurre, ma il traduttore non li gestisce ancora).
"""

import pytest
from discord import app_commands

from core import command_translator as tr
from core.comandi_diretti import ComandoDiretto, percorso_vero
from core.i18n import LINGUE
from tests.support.full_tree import build_separate_trees
from tests.test_command_tree_invariants import MAX_CARATTERI_COMANDO, _albero_vero, _chiudi, _radici, _tutti_i_nodi

pytestmark = pytest.mark.asyncio
LINGUE_TRADOTTE = [l for l in LINGUE if l != "it"]


async def _radici_di_tutti():
    creato_qui, bot = await _albero_vero()
    try:
        radici = _radici(bot)
        altri = await build_separate_trees()
        for altro in altri:
            radici += altro.tree.get_commands()
            await altro.close()
        nodi = list(_tutti_i_nodi(radici))
        peso = {r.name: tr.caratteri_con_traduzioni(r) for r in radici if not isinstance(r, app_commands.ContextMenu)}
    finally:
        await _chiudi(creato_qui, bot)
    return nodi, peso


async def test_ogni_nome_descrizione_opzione_e_menu_e_tradotto_in_tutte_le_lingue():
    nodi, _ = await _radici_di_tutti()
    mancanti: list[str] = []
    for lingua in LINGUE_TRADOTTE:
        dati = tr.carica_traduzioni(lingua=lingua)
        for nodo in nodi:
            if isinstance(nodo, app_commands.ContextMenu):
                if tr.menu_tradotto(nodo.name, lingua) is None:
                    mancanti.append(f"{lingua} menu {nodo.name}")
                continue
            percorso = percorso_vero(nodo)
            if not isinstance(nodo, ComandoDiretto) and nodo.name not in dati["nomi"]:
                mancanti.append(f"{lingua} nome {nodo.name}")
            elif not isinstance(nodo, ComandoDiretto) and tr.nome_tradotto(nodo.name, lingua) is None:
                mancanti.append(f"{lingua} nome non valido {nodo.name}")
            if tr.descrizione_tradotta(percorso, lingua) is None:
                mancanti.append(f"{lingua} descrizione {percorso}")
            for param in getattr(nodo, "parameters", ()):
                if tr.parametro_tradotto(percorso, param.name, lingua) is None:
                    mancanti.append(f"{lingua} opzione {percorso}:{param.name}")
    assert mancanti == [], f"Traduzioni mancanti ({len(mancanti)}): {mancanti[:15]}"


async def test_nessun_gruppo_supera_8000_con_il_margine_delle_traduzioni():
    _, peso = await _radici_di_tutti()
    sopra = {n: p for n, p in peso.items() if p > MAX_CARATTERI_COMANDO}
    assert sopra == {}, f"Oltre {MAX_CARATTERI_COMANDO} caratteri con il margine D137: {sopra}"
