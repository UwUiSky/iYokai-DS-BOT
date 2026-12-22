"""
desktop/iyokai_desktop/__main__.py
==================================
Avvio con `python -m iyokai_desktop`.
Funzioni coperte: SPEC D.1
"""

import sys

from .ambiente_pulito import pulisci

pulisci()  # prima di Qt e ssl

from .cli import main  # noqa: E402

sys.exit(main())
