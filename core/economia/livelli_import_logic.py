"""
core/economia/livelli_import_logic.py
=====================================
Import dei livelli da un file esportato dall'admin (JSON o CSV): ogni campo si controlla, un solo errore blocca tutto.
Mai da API di altri bot. Funzioni pure, senza Discord né database.
Funzioni coperte: LIV-072
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass

from core.json_sicuro import carica_json
from core.i18n import ErroreTesto

MAX_BYTE_FILE = 2 * 1024 * 1024
MAX_RIGHE = 50_000
MAX_XP = 1_000_000_000
MAX_ID = 2**63 - 1
MAX_ERRORI_MOSTRATI = 5
_CHIAVI_ID = ("id", "user_id", "userid", "user")
_CHIAVI_XP = ("xp", "total_xp", "totalxp", "exp")


class ImportNonValido(ErroreTesto):
    """Il file non si può importare. Porta una chiave `liv_import_err_*` (con la riga, se serve): si traduce con `testo_errore`."""


@dataclass(frozen=True)
class RigaImport:
    user_id: int
    xp: int


def _intero(valore, nome: str, riga: int, minimo: int, massimo: int) -> int:
    if isinstance(valore, bool) or valore is None:
        raise ImportNonValido("liv_import_err_non_numero", riga=riga, nome=nome)
    if isinstance(valore, float):
        if not valore.is_integer():
            raise ImportNonValido("liv_import_err_non_intero", riga=riga, nome=nome)
        valore = int(valore)
    if isinstance(valore, str):
        testo = valore.strip()
        if not testo.isascii() or not testo.lstrip("+").isdigit():
            raise ImportNonValido("liv_import_err_non_positivo", riga=riga, nome=nome)
        valore = int(testo)
    if not isinstance(valore, int) or not minimo <= valore <= massimo:
        raise ImportNonValido("liv_import_err_tra", riga=riga, nome=nome, minimo=minimo, massimo=massimo)
    return valore


def _prendi(riga: dict, chiavi: tuple[str, ...]):
    minuscole = {str(k).strip().lower(): v for k, v in riga.items()}
    for k in chiavi:
        if k in minuscole:
            return minuscole[k]
    return None


def _righe_da_json(testo: str) -> list:
    try:
        dati = carica_json(testo)
    except ValueError as errore:
        raise ImportNonValido("liv_import_err_json_non_valido") from errore
    if isinstance(dati, dict):  # formato con un elenco dentro («players», «users», «levels»)
        elenchi = [v for v in dati.values() if isinstance(v, list)]
        if len(elenchi) != 1:
            raise ImportNonValido("liv_import_err_json_elenco_chiave")
        dati = elenchi[0]
    if not isinstance(dati, list):
        raise ImportNonValido("liv_import_err_json_elenco")
    return dati


def _righe_da_csv(testo: str) -> list:
    try:
        lettore = csv.DictReader(io.StringIO(testo))
        return list(lettore)
    except csv.Error as errore:
        raise ImportNonValido("liv_import_err_csv_non_valido") from errore


def leggi_file(contenuto: bytes, nome_file: str) -> list[RigaImport]:
    """
    Le righe valide del file. Estensione `.json` o `.csv`. ImportNonValido al primo problema
    (file troppo grande, troppe righe, id o XP non validi, persona ripetuta).
    """
    if len(contenuto) > MAX_BYTE_FILE:
        raise ImportNonValido("liv_import_err_file_grande", mb=MAX_BYTE_FILE // 1024 // 1024)
    try:
        testo = contenuto.decode("utf-8-sig")
    except UnicodeDecodeError as errore:
        raise ImportNonValido("liv_import_err_utf8") from errore
    nome = nome_file.lower()
    if nome.endswith(".json"):
        grezze = _righe_da_json(testo)
    elif nome.endswith(".csv"):
        grezze = _righe_da_csv(testo)
    else:
        raise ImportNonValido("liv_import_err_estensione")
    if not grezze:
        raise ImportNonValido("liv_import_err_vuoto")
    if len(grezze) > MAX_RIGHE:
        raise ImportNonValido("liv_import_err_troppe_righe", massimo=MAX_RIGHE)
    viste: set[int] = set()
    righe: list[RigaImport] = []
    for n, riga in enumerate(grezze, 1):
        if not isinstance(riga, dict):
            raise ImportNonValido("liv_import_err_non_persona", riga=n)
        id_grezzo, xp_grezzo = _prendi(riga, _CHIAVI_ID), _prendi(riga, _CHIAVI_XP)
        user_id = _intero(id_grezzo, "id", n, 1, MAX_ID)
        xp = _intero(xp_grezzo, "xp", n, 0, MAX_XP)
        if user_id in viste:
            raise ImportNonValido("liv_import_err_doppio", riga=n, id=user_id)
        viste.add(user_id)
        righe.append(RigaImport(user_id, xp))
    return righe
