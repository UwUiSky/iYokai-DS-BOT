"""
desktop/avvio_exe.py
====================
Punto d'ingresso dell'exe costruito con Nuitka: senza argomenti apre la finestra, con argomenti funziona come la riga di
comando (`iYokaiDesktop.exe gui --nascosto`, `iYokaiDesktop.exe gui --autotest`).
Funzioni coperte: SPEC D.1
"""

import sys

from iyokai_desktop.cli import main

sys.exit(main(sys.argv[1:] or ["gui"]))
