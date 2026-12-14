"""
ac_driver/tests/compilatori.py
==============================
Aiuti dei test che usano un compilatore vero, dove c'è: controllo di sintassi del driver (con lo stub del
kernel) e del servizio (con mingw), e piccoli programmi nativi che provano la logica pura dei sorgenti C.
Qui non c'è il WDK: la compilazione vera la fa il workflow su Windows.
Funzioni coperte: SPEC D.18, D187-D192.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
STUB = RADICE / "tests" / "stub_kernel"

GCC = shutil.which("gcc")
MINGW = shutil.which("x86_64-w64-mingw32-gcc")
SU_LINUX = sys.platform.startswith("linux")


def _copia_con_include_unix(dest: Path, cartella: str, radice: Path = RADICE) -> Path:
    """Copia include/ e la cartella dei sorgenti cambiando `..\\include\\` in `../include/` (i percorsi di Windows)."""
    (dest / "include").mkdir(parents=True, exist_ok=True)
    for h in (radice / "include").glob("*.h"):
        shutil.copy(h, dest / "include" / h.name)
    (dest / cartella).mkdir(parents=True, exist_ok=True)
    for f in (radice / cartella).glob("*.[ch]"):
        testo = f.read_text(encoding="utf-8").replace("..\\include\\", "../include/")
        (dest / cartella / f.name).write_text(testo, encoding="utf-8")
    return dest / cartella


def controlla_driver(nomi: list[str] | None = None) -> list[str]:
    """Errori di sintassi dei .c del driver con lo stub del kernel (lista vuota = nessun errore)."""
    errori: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        cartella = _copia_con_include_unix(Path(tmp), "driver")
        for sorgente in sorted(cartella.glob("*.c")):
            if nomi and sorgente.name not in nomi:
                continue
            r = subprocess.run(
                [GCC, "-fsyntax-only", "-std=gnu11", "-fms-extensions", "-fshort-wchar", "-Wall", "-Werror=implicit-function-declaration",
                 "-Wno-unknown-pragmas", "-Wno-multichar", f"-I{STUB}", f"-I{cartella}", str(sorgente)],
                capture_output=True, text=True, check=False,
            )
            errori += [riga for riga in r.stderr.splitlines() if re.search(r"error|warning", riga)]
    return errori


def controlla_servizio(nomi: list[str] | None = None, radice: Path = RADICE) -> list[str]:
    """Errori di sintassi dei .c del servizio con mingw (lista vuota = nessun errore). `radice`: un albero come ac_driver/."""
    errori: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        cartella = _copia_con_include_unix(Path(tmp), "servizio", radice)
        for sorgente in sorted(cartella.glob("*.c")):
            if nomi and sorgente.name not in nomi:
                continue
            r = subprocess.run(
                [MINGW, "-fsyntax-only", "-Wall", "-Wextra", "-Wno-unused-parameter", "-Wno-cast-function-type",
                 "-Wno-missing-field-initializers", "-Wno-multichar", "-D_WIN32_WINNT=0x0A00", "-DUNICODE",
                 "-DBCRYPT_SHA256_ALG_HANDLE=((BCRYPT_ALG_HANDLE)0x00000041)", str(sorgente)],
                capture_output=True, text=True, check=False,
            )
            errori += [riga for riga in r.stderr.splitlines() if re.search(r"error|warning", riga)]
    return errori


def esegui_driver(programma: str, extra: list[str] | None = None) -> str:
    """Compila e lancia `programma` (C) con lo stub del kernel e i sorgenti del driver nel percorso di include.
    Il programma include i .c che vuole provare (es. `#include "registro.c"`) e stampa il suo esito."""
    with tempfile.TemporaryDirectory() as tmp:
        cartella = _copia_con_include_unix(Path(tmp), "driver")
        principale = Path(tmp) / "prova.c"
        principale.write_text(programma, encoding="utf-8")
        eseguibile = Path(tmp) / "prova"
        r = subprocess.run(
            [GCC, "-std=gnu11", "-fms-extensions", "-fshort-wchar", "-Wall", "-Wno-unknown-pragmas", "-Wno-multichar",
             "-O1", f"-I{STUB}", f"-I{cartella}", str(principale), "-o", str(eseguibile)] + (extra or []),
            capture_output=True, text=True, check=False,
        )
        if r.returncode != 0:
            raise AssertionError("compilazione della prova fallita:\n" + r.stderr[-3000:])
        out = subprocess.run([str(eseguibile)], capture_output=True, text=True, check=False, timeout=60)
        if out.returncode != 0:
            raise AssertionError(f"la prova è fallita (codice {out.returncode}):\n{out.stdout}\n{out.stderr}")
        return out.stdout


def esegui_nativo(programma: str) -> str:
    """Compila e lancia un programma C senza stub (per funzioni pure copiate dai sorgenti del servizio)."""
    with tempfile.TemporaryDirectory() as tmp:
        principale = Path(tmp) / "prova.c"
        principale.write_text(programma, encoding="utf-8")
        eseguibile = Path(tmp) / "prova"
        r = subprocess.run([GCC, "-std=gnu11", "-fshort-wchar", "-Wall", "-O1", str(principale), "-o", str(eseguibile)],
                           capture_output=True, text=True, check=False)
        if r.returncode != 0:
            raise AssertionError("compilazione della prova fallita:\n" + r.stderr[-3000:])
        out = subprocess.run([str(eseguibile)], capture_output=True, text=True, check=False, timeout=60)
        if out.returncode != 0:
            raise AssertionError(f"la prova è fallita (codice {out.returncode}):\n{out.stdout}\n{out.stderr}")
        return out.stdout
