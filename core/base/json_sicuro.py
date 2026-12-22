"""
core/base/json_sicuro.py
========================
L'unico punto per leggere un JSON che arriva da fuori (corpo di una richiesta, file caricato, testo incollato).
Ogni difetto di lettura, anche un JSON annidato oltre il limite dell'interprete (RecursionError), diventa `ValueError`:
chi chiama gestisce un solo errore e risponde 400, mai 500.
Funzioni coperte: SPEC §25.3 (sicurezza, #150)
"""

from __future__ import annotations

import json


MASSIMO_INTERO = 2**63 - 1  # il BIGINT del database: un numero più grande non è mai un id né una quantità vera


def _intero(testo: str) -> int:
    numero = int(testo)
    if abs(numero) > MASSIMO_INTERO:
        raise ValueError("intero_fuori_misura")
    return numero


def carica_json(dati: str | bytes | bytearray):
    """
    Il valore del JSON. `ValueError` per testo storto, byte non UTF-8, annidamento troppo profondo o un intero
    oltre il BIGINT (che farebbe cadere il database con un 500).
    """
    try:
        return json.loads(dati, parse_int=_intero)
    except RecursionError as errore:
        raise ValueError("json_troppo_profondo") from errore
