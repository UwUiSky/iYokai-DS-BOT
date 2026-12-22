"""
core/anticheat/ac_varianti_logic.py
===================================
Varianti del programma iYokai AC per torneo (D172): ogni torneo ha le sue impronte SHA-256 dei file, ciascuna con una finestra
di validità. Un rapporto di un'altra variante, scaduta o non ancora valida si rifiuta. Senza varianti registrate il torneo non
controlla nulla (come prima); con almeno una, un rapporto senza variante non basta.
Funzioni coperte: SPEC D.19 (#179, D172)
Dipende da: core/anticheat/iyokai_ac_logic.py (ErroreAC)
"""

from __future__ import annotations

import re
from datetime import datetime, timezone

from core.iyokai_ac_logic import ErroreAC

MAX_VARIANTI_PER_TORNEO = 12
DURATA_MIN_ORE, DURATA_MAX_ORE, DURATA_PREDEFINITA_ORE = 1, 24 * 30, 24 * 7
_IMPRONTA = re.compile(r"[0-9a-f]{64}")


def impronta_valida(testo: object) -> str:
    """L'impronta in minuscolo, o `ac_variante_non_valida`."""
    pulita = testo.strip().lower() if isinstance(testo, str) else ""
    if not _IMPRONTA.fullmatch(pulita):
        raise ErroreAC("ac_variante_non_valida")
    return pulita


def durata_valida(ore: object) -> int:
    if isinstance(ore, bool) or not isinstance(ore, int) or not DURATA_MIN_ORE <= ore <= DURATA_MAX_ORE:
        raise ErroreAC("ac_durata_non_valida", min=DURATA_MIN_ORE, max=DURATA_MAX_ORE)
    return ore


def controlla(variante: object, righe, ora: datetime | None = None) -> None:
    """
    `righe`: le varianti registrate per il torneo (`sha256`, `valida_da`, `scade_il`). Senza righe non si controlla nulla.
    Altrimenti la variante del rapporto deve essere in elenco e valida adesso: `ac_variante_scaduta` se c'è ma fuori
    finestra, `ac_variante_sconosciuta` se manca o non c'è.
    """
    righe = list(righe)
    if not righe:
        return
    ora = ora or datetime.now(timezone.utc)
    trovate = [r for r in righe if r["sha256"] == variante] if isinstance(variante, str) else []
    if not trovate:
        raise ErroreAC("ac_variante_sconosciuta")
    if not any(r["valida_da"] <= ora < r["scade_il"] for r in trovate):
        raise ErroreAC("ac_variante_scaduta")
