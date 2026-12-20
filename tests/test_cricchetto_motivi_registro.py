"""
tests/test_cricchetto_motivi_registro.py
========================================
Cricchetto D176 (#180): ogni motivo fisso che il bot scrive nel registro di Discord (`reason=`, `audit_reason=`,
`motivo_audit=`) passa da `motivi_salvati.motivo_registro` (chiave `reg_*`, it o en-US secondo il server).
1. Nessun `reason="..."` o `reason=f"..."` scritto nel codice di cogs/ e core/ (nessuna voce KNOWN: sono zero).
2. Ogni chiave `reg_*` usata nel codice esiste in tutte e 10 le lingue, con gli stessi segnaposto.
I motivi scritti da una persona (per esempio quello di un /ban) arrivano da una variabile e non si toccano.
Non aggiungere mai una voce di eccezione per far passare il test: si converte il motivo.
Funzioni coperte: D176, #180
"""

import ast
import pathlib
import re

from core import i18n

RADICE = pathlib.Path(__file__).resolve().parent.parent
CARTELLE = ("cogs", "core")
PAROLE_CHIAVE = {"reason", "audit_reason", "motivo_audit"}
# Chiamate dove `reason=` e il nome di un'opzione del comando, non un motivo del registro.
NON_REGISTRO = {"describe", "rename", "Param", "Choice"}
SEGNAPOSTO = re.compile(r"\{(\w+)\}")


def _file():
    for cartella in CARTELLE:
        yield from sorted((RADICE / cartella).rglob("*.py"))


def _nome_chiamata(chiamata: ast.Call) -> str:
    f = chiamata.func
    return f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")


def _e_testo_fisso(valore: ast.AST) -> bool:
    if isinstance(valore, ast.Subscript):
        valore = valore.value
    return isinstance(valore, ast.JoinedStr) or (isinstance(valore, ast.Constant) and isinstance(valore.value, str))


def test_nessun_motivo_fisso_nel_codice():
    trovati = []
    for percorso in _file():
        albero = ast.parse(percorso.read_text(encoding="utf-8"))
        for nodo in ast.walk(albero):
            if not isinstance(nodo, ast.Call) or _nome_chiamata(nodo) in NON_REGISTRO:
                continue
            for k in nodo.keywords:
                if k.arg in PAROLE_CHIAVE and _e_testo_fisso(k.value):
                    trovati.append(f"{percorso.relative_to(RADICE)}:{k.value.lineno} {ast.unparse(k.value)[:60]}")
        for nodo in ast.walk(albero):
            # dizionari passati con ** (per esempio {"reason": "..."})
            if isinstance(nodo, ast.Dict):
                for chiave, valore in zip(nodo.keys, nodo.values):
                    if isinstance(chiave, ast.Constant) and chiave.value in PAROLE_CHIAVE and _e_testo_fisso(valore):
                        trovati.append(f"{percorso.relative_to(RADICE)}:{valore.lineno} {ast.unparse(valore)[:60]}")
    assert not trovati, "Motivi fissi nel codice (usa motivo_registro):\n" + "\n".join(trovati)


def _chiavi_usate() -> dict[str, str]:
    chiavi = {}
    for percorso in _file():
        albero = ast.parse(percorso.read_text(encoding="utf-8"))
        for nodo in ast.walk(albero):
            if isinstance(nodo, ast.Call) and _nome_chiamata(nodo) == "motivo_registro" and len(nodo.args) >= 2:
                for arg in ast.walk(nodo.args[1]):
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and arg.value.startswith("reg_"):
                        chiavi[arg.value] = f"{percorso.relative_to(RADICE)}:{nodo.lineno}"
    return chiavi


def test_le_chiavi_dei_motivi_esistono_in_tutte_le_lingue():
    catalogo = i18n.carica_catalogo(forza=True)
    usate = _chiavi_usate()
    assert usate, "nessuna chiave reg_* trovata: lo scanner non funziona"
    for chiave, dove in usate.items():
        base = set(SEGNAPOSTO.findall(catalogo["it"].get(chiave, "")))
        for lingua in i18n.LINGUE:
            testo = catalogo[lingua].get(chiave)
            assert testo, (chiave, lingua, dove)
            assert set(SEGNAPOSTO.findall(testo)) == base, (chiave, lingua, dove)
