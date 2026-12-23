"""
scripts/rifiuti_comandi.py
==========================
Quando un comando dice di no: legge il codice vero del comando (e dei metodi della stessa classe o dello stesso file che chiama) e
raccoglie i testi delle uscite anticipate, cioè gli `if` che rispondono e si fermano. Lo usa la wiki: così limiti e requisiti
scritti lì sono quelli del codice e si aggiornano da soli.
Funzioni coperte: wiki dei comandi (#147)
"""

from __future__ import annotations

import ast
import functools
import inspect
import re
import sys
import textwrap

PROFONDITA = 2
FUNZIONI_TESTO = {"testo_per", "t", "TestoConChiave", "ErroreTesto"}


@functools.lru_cache(maxsize=None)
def _albero(funzione) -> ast.AST | None:
    try:
        return ast.parse(textwrap.dedent(inspect.getsource(funzione)))
    except (OSError, TypeError, SyntaxError):
        return None


def _chiavi(nodo: ast.AST) -> list[str]:
    """Le chiavi dei testi scritte per intero in un pezzo di codice."""
    trovate = []
    for n in ast.walk(nodo):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in FUNZIONI_TESTO:
            trovate += [a.value for a in n.args if isinstance(a, ast.Constant) and isinstance(a.value, str) and re.fullmatch(r"[a-z0-9_]+", a.value)]
    return trovate


def _ferma(corpo: list[ast.stmt]) -> bool:
    return bool(corpo) and isinstance(corpo[-1], (ast.Return, ast.Raise))


def _chiamate(albero: ast.AST) -> list[str]:
    """`self.metodo(...)` e `funzione(...)`."""
    nomi = []
    for n in ast.walk(albero):
        if isinstance(n, ast.Call):
            if isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.value.id == "self":
                nomi.append(n.func.attr)
            elif isinstance(n.func, ast.Name):
                nomi.append(n.func.id)
    return nomi


def chiavi_dei_rifiuti(funzione, classe: type | None = None, profondita: int = PROFONDITA) -> list[str]:
    funzione = inspect.unwrap(funzione)
    albero = _albero(funzione)
    if albero is None:
        return []
    trovate: list[str] = []
    for n in ast.walk(albero):
        if isinstance(n, ast.If) and _ferma(n.body) and len(n.body) <= 4:
            trovate += [c for passo in n.body if not isinstance(passo, ast.If) for c in _chiavi(passo)]
        elif isinstance(n, ast.ExceptHandler):
            trovate += _chiavi(n)
    if profondita > 1:
        modulo = sys.modules.get(funzione.__module__)
        for nome in dict.fromkeys(_chiamate(albero)):
            altra = getattr(classe, nome, None) if classe else None
            altra = altra or getattr(modulo, nome, None)
            if inspect.isfunction(altra) and altra.__module__.startswith("cogs.") and not nome.startswith("vista"):
                trovate += chiavi_dei_rifiuti(altra, classe, profondita - 1)
    return list(dict.fromkeys(trovate))


# Testi che dicono «non hai ancora niente» o «errore generico» non spiegano un limite.
_INUTILI = {"guild_only_command", "errore_generico"}


def pulisci(testo: str, lingua: str = "it") -> str:
    """Una riga sola, senza segnaposto né icone in testa."""
    from core.percorsi_comandi import percorso_localizzato

    testo = re.sub(r"\{cmd:([^}]*)\}", lambda m: "/" + (m[1] if lingua == "it" else percorso_localizzato(m[1], lingua)), testo.split("\n\n")[0].replace("\n", " "))
    testo = re.sub(r"\{[^}]*\}", "…", testo)
    return re.sub(r"^[^\w«/`*…(]+", "", testo).strip()


def rifiuti(comando, lingua: str = "it") -> dict[str, str]:
    """{testo italiano: testo nella lingua}: chi li filtra guarda sempre l'italiano, così le due lingue mostrano le stesse righe."""
    from core.i18n import t

    lega = getattr(comando, "binding", None)
    testi = {}
    for chiave in chiavi_dei_rifiuti(comando.callback, type(lega) if lega is not None else None):
        italiano = pulisci(t(chiave, "it")) if chiave not in _INUTILI and t(chiave, "it") != chiave else ""
        if len(italiano) > 8:
            testi.setdefault(italiano, pulisci(t(chiave, lingua), lingua))
    return testi
