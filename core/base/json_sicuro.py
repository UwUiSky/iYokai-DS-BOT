"""
core/base/json_sicuro.py
========================
L'unico punto per leggere un JSON che arriva da fuori (corpo di una richiesta, file caricato, testo incollato).
Ogni difetto di lettura, anche un JSON annidato oltre `MASSIMA_PROFONDITA`, diventa `ValueError`:
chi chiama gestisce un solo errore e risponde 400, mai 500.
Funzioni coperte: SPEC §25.3 (sicurezza, #150)
"""

from __future__ import annotations

import json
import re


MASSIMO_INTERO = 2**63 - 1  # il BIGINT del database: un numero più grande non è mai un id né una quantità vera


# Un limite nostro: quello dell'interprete (RecursionError) cambia con la versione di Python, dalla 3.12 è molto più alto.
MASSIMA_PROFONDITA = 100


def _intero(testo: str) -> int:
    numero = int(testo)
    if abs(numero) > MASSIMO_INTERO:
        raise ValueError("intero_fuori_misura")
    return numero


def _costante(_nome: str):
    raise ValueError("costante_non_json")  # NaN e Infinity non sono JSON e PostgreSQL li rifiuta


# «\\u0000» e i mezzi caratteri (surrogati): JSON li ammette, PostgreSQL e UTF-8 no. Si cercano solo se il testo ne ha traccia.
_SOSPETTI = re.compile(r"\\u0000|\\ud[89a-f]|[\ud800-\udfff]", re.IGNORECASE)
_VIETATI = re.compile("[\x00\ud800-\udfff]")


def _solo_testo_vero(valore) -> None:
    da_vedere = [valore]
    while da_vedere:
        v = da_vedere.pop()
        if isinstance(v, str):
            if _VIETATI.search(v):
                raise ValueError("carattere_non_ammesso")
        elif isinstance(v, dict):
            da_vedere += [*v.keys(), *v.values()]
        elif isinstance(v, list):
            da_vedere += v


def controlla_profondita(valore) -> None:
    """`ValueError` se elenchi e oggetti sono annidati oltre `MASSIMA_PROFONDITA`: chi li percorre dopo non deve cadere."""
    livello = [valore]
    for _ in range(MASSIMA_PROFONDITA):
        livello = [
            figlio for v in livello if isinstance(v, (dict, list))
            for figlio in (v.values() if isinstance(v, dict) else v) if isinstance(figlio, (dict, list))
        ]
        if not livello:
            return
    raise ValueError("json_troppo_profondo")


def carica_json(dati: str | bytes | bytearray):
    """
    Il valore del JSON. `ValueError` per testo storto, byte non UTF-8, annidamento troppo profondo, `NaN`, caratteri che il
    database rifiuta (nullo e surrogati) o un intero oltre il BIGINT: farebbero cadere il database con un 500.
    """
    testo = dati if isinstance(dati, str) else bytes(dati).decode("utf-8-sig")
    try:
        valore = json.loads(testo, parse_int=_intero, parse_constant=_costante)
    except RecursionError as errore:
        raise ValueError("json_troppo_profondo") from errore
    if testo.count("[") + testo.count("{") > MASSIMA_PROFONDITA:  # con meno parentesi non può essere troppo profondo
        controlla_profondita(valore)
    if _SOSPETTI.search(testo):
        _solo_testo_vero(valore)
    return valore


async def json_da_risposta(risposta, massimo: int = 2 * 1024 * 1024):
    """
    Il JSON di una risposta HTTP di un servizio esterno. Conta i byte già decompressi mentre arrivano: oltre `massimo`
    si smette (`ValueError`), così una risposta enorme non riempie la memoria.
    """
    corpo = bytearray()
    async for pezzo in risposta.content.iter_chunked(65536):
        corpo += pezzo
        if len(corpo) > massimo:
            raise ValueError("risposta_troppo_grande")
    return carica_json(corpo)
