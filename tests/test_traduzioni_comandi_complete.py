"""
tests/test_traduzioni_comandi_complete.py
=========================================
Cricchetto D1/#77: ogni comando, gruppo e menu dell'albero VERO ha in tutte le 9 lingue tradotte (en-US, de, es-ES, fr,
ja, ko, ru, uk, zh-CN) il suo nome (anche uguale all'italiano, ma scritto: così si sa che qualcuno l'ha guardato),
la descrizione, e ogni opzione la sua descrizione; i nomi sono validi per Discord; nessun gruppo supera gli 8.000
caratteri con il margine D137 (+30%).
Anche i NOMI delle opzioni (sezione `opzioni`) e delle scelte (sezione `scelte`) sono tradotti, validi e senza doppioni
dentro lo stesso comando; il peso D137 li conta. Nessuna voce delle due sezioni resta senza opzione o scelta vera.
"""

import collections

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


def _comandi_foglia(nodi):
    return [n for n in nodi if not isinstance(n, (app_commands.ContextMenu, app_commands.Group))]


async def test_ogni_nome_di_opzione_e_di_scelta_e_tradotto_in_tutte_le_lingue():
    """Chiave presente e valida per Discord in tutte le 9 lingue; nessuna traduzione scartata per un doppione."""
    nodi, _ = await _radici_di_tutti()
    foglie = _comandi_foglia(nodi)
    assert sum(len(f.parameters) for f in foglie) > 2000  # l'albero vero, non uno vuoto
    problemi: list[str] = []
    for lingua in LINGUE_TRADOTTE:
        dati = tr.carica_traduzioni(lingua=lingua)
        for nodo in foglie:
            percorso = percorso_vero(nodo)
            mostrati = tr.nomi_opzioni_del_comando(nodo, lingua)
            for param in nodo.parameters:
                if param.name not in dati["opzioni"] and f"{percorso}:{param.name}" not in dati["opzioni"]:
                    problemi.append(f"{lingua} opzione senza traduzione {percorso}:{param.name}")
                elif tr._nome_opzione_grezzo(percorso, param.name, lingua) is None:
                    problemi.append(f"{lingua} nome opzione non valido {percorso}:{param.name}")
                elif tr._nome_opzione_grezzo(percorso, param.name, lingua) != mostrati[param.name]:
                    problemi.append(f"{lingua} nome opzione doppio dentro il comando {percorso}:{param.name}")
                for scelta in param.choices:
                    if tr.scelta_tradotta(scelta.name, lingua) is None:
                        problemi.append(f"{lingua} scelta {percorso}:{param.name}={scelta.name!r}")
                nomi_scelte = [tr.scelta_tradotta(c.name, lingua) or c.name for c in param.choices]
                doppi = [n for n, q in collections.Counter(nomi_scelte).items() if q > 1]
                if doppi:
                    problemi.append(f"{lingua} scelte doppie {percorso}:{param.name}: {doppi}")
    assert problemi == [], f"{len(problemi)} problemi: {problemi[:15]}"


async def test_le_sezioni_opzioni_e_scelte_non_hanno_voci_orfane():
    """Ogni chiave punta a un'opzione o a una scelta che esiste (nome generale, o «percorso:nome» di un comando vero)."""
    nodi, _ = await _radici_di_tutti()
    foglie = _comandi_foglia(nodi)
    nomi_opzioni = {p.name for f in foglie for p in f.parameters}
    percorsi_opzioni = {f"{percorso_vero(f)}:{p.name}" for f in foglie for p in f.parameters}
    nomi_scelte = {c.name for f in foglie for p in f.parameters for c in p.choices}
    orfane = []
    for lingua in LINGUE_TRADOTTE:
        dati = tr.carica_traduzioni(lingua=lingua)
        orfane += [f"{lingua} opzioni {k}" for k in dati["opzioni"] if k not in nomi_opzioni and k not in percorsi_opzioni]
        orfane += [f"{lingua} scelte {k}" for k in dati["scelte"] if k not in nomi_scelte]
    assert orfane == [], f"Voci senza opzione o scelta: {orfane[:15]}"


async def test_il_peso_con_i_nomi_di_opzioni_e_scelte_resta_sotto_il_limite():
    """Discord conta anche i nomi delle opzioni e delle scelte (e le loro traduzioni): ogni gruppo sotto 8.000."""
    _, peso = await _radici_di_tutti()
    sopra = {n: p for n, p in peso.items() if p > MAX_CARATTERI_COMANDO}
    assert sopra == {}, f"Oltre {MAX_CARATTERI_COMANDO} con i nomi di opzioni e scelte: {sopra}"
    assert max(peso.values()) < 8000
