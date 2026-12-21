"""
tests/test_prefissi_cricchetto.py
=================================
Cricchetto sui prefissi (D146): «!» vale sempre in ogni server e l'extra si somma.
Chi legge il testo di un messaggio per alias o comandi personalizzati deve ricevere
l'elenco completo dei prefissi (`prefissi_server`), mai il solo extra.
Funzioni coperte: #167, D146
"""

import ast
from pathlib import Path

import pytest

RADICE = Path(__file__).resolve().parent.parent
LETTORI = {"estrai_alias", "nome_da_messaggio", "e_nuovo_innesco"}
ELENCO_COMPLETO = ("prefissi_server", "_prefissi")  # le uniche fonti ammesse per l'elenco
NOMI_VECCHI = ("prefisso_server", "prefisso_effettivo", "valida_prefisso")


LOGICA_PURA = {RADICE / "core" / "comandi" / "custom_command_logic.py", RADICE / "core" / "comandi" / "alias_comandi.py"}


def _file_di_produzione():
    """Tutti i file di cogs e core; la logica pura riceve l'elenco dal chiamante, i controlli stanno sui chiamanti."""
    for cartella in ("cogs", "core"):
        yield from (p for p in (RADICE / cartella).rglob("*.py") if p not in LOGICA_PURA)


def _funzioni(albero):
    return [n for n in ast.walk(albero) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]


def _nome_chiamata(nodo: ast.Call) -> str | None:
    return nodo.func.id if isinstance(nodo.func, ast.Name) else getattr(nodo.func, "attr", None)


def test_chi_legge_i_messaggi_usa_l_elenco_completo_dei_prefissi():
    chiamanti = []
    for percorso in _file_di_produzione():
        testo = percorso.read_text(encoding="utf-8")
        albero = ast.parse(testo)
        for funzione in _funzioni(albero):
            interne = {id(n) for f in _funzioni(funzione) if f is not funzione for n in ast.walk(f)}
            chiamate = [n for n in ast.walk(funzione) if isinstance(n, ast.Call) and id(n) not in interne and _nome_chiamata(n) in LETTORI]
            if not chiamate:
                continue
            chiamanti.append(f"{percorso.name}:{funzione.name}")
            corpo = ast.get_source_segment(testo, funzione) or ""
            assert any(fonte in corpo for fonte in ELENCO_COMPLETO), f"{percorso}:{funzione.name} non usa prefissi_server: «!» deve valere sempre"
    # i due cog che ascoltano i messaggi (e la modifica) ci sono: se spariscono, il cricchetto è cieco
    assert any(c.startswith("alias_comandi.py") for c in chiamanti) and any(c.startswith("custom_commands.py") for c in chiamanti)


@pytest.mark.parametrize("vecchio", NOMI_VECCHI)
def test_i_vecchi_nomi_del_prefisso_unico_non_esistono_piu(vecchio):
    trovati = [str(p) for p in _file_di_produzione() if vecchio in p.read_text(encoding="utf-8")]
    assert trovati == []


def test_il_prefisso_extra_non_puo_essere_slash_da_solo_e_non_supera_cinque_simboli():
    from core.alias_comandi import MAX_LUNGHEZZA_PREFISSO, errore_prefisso

    assert MAX_LUNGHEZZA_PREFISSO == 5
    assert errore_prefisso("/") is not None and errore_prefisso("//") is None
    assert errore_prefisso("a" * 2) is not None and errore_prefisso("!" * 6) is not None
