"""
desktop/iyokai_desktop/ac_overlay.py
====================================
Inventario degli overlay per il servizio iYokai AC (D188, D197): il servizio sta nella sessione 0 e non vede il desktop, perciò in
modalità torneo lo guarda il Desktop (finestre sopra il gioco, affinità di cattura, trasparenza, copertura, cattura di prova con
`PrintWindow`, voci «overlay» del settings.json di Discord dell'utente) e lo manda con `OVERLAY <dati>`. I dati sono la struttura
fissa `IYAC_AIU_RISULTATO` di `ac_driver/servizio/overlay_analisi.h` (x64): solo flag, conteggi e nomi di eseguibili e classi,
mai immagini, mai titoli, mai memoria di altri processi. Il servizio la controlla con `IyacAiutanteConvalida`.
Funzioni coperte: SPEC D.19 (#179, D188, D197)
"""

from __future__ import annotations

import struct

MAGIC = 0x31554941               # "AIU1"
FINESTRE_MAX = 64
IMPOSTAZIONI_MAX = 8
CAMPO = 64                       # IYAC_OV_CAMPO
TESTO_IMPOSTAZIONE = 48          # IYAC_OV_IMPOSTAZIONE_TESTO
FLAG_VALIDI = 0x1F

F_ESCLUSA_CATTURA, F_COPRE_GIOCO, F_TRASPARENTE, F_IN_PRIMO_PIANO, F_PROGRAMMA_NOTO = 0x01, 0x02, 0x04, 0x08, 0x10
CATTURA_NON_PROVATA, CATTURA_FALLITA, CATTURA_CONTENUTO, CATTURA_NERA = -1, 0, 1, 2
TIPO_ALTRO, TIPO_BOOLEANO, TIPO_NUMERO, TIPO_TESTO = 0, 1, 2, 3

_VOCE = struct.Struct(f"<{TESTO_IMPOSTAZIONE}s{TESTO_IMPOSTAZIONE}si")          # 100 byte
_FINESTRA = struct.Struct(f"<QIIIIi{CAMPO}s{CAMPO}s4x")                         # 160 byte (allineata a 8)
_TESTA = struct.Struct("<IIIIIIi")                                               # 28 byte
DIMENSIONE = _TESTA.size + 8 + IMPOSTAZIONI_MAX * _VOCE.size + 4 + FINESTRE_MAX * _FINESTRA.size   # 11080


class DatiNonValidi(ValueError):
    pass


def _testo(valore, cap: int) -> bytes:
    """ASCII stampabile, chiuso dallo zero: quello che accetta il servizio. Il resto diventa «?», il troppo si taglia."""
    if not isinstance(valore, str):
        raise DatiNonValidi("testo")
    pulito = "".join(c if 0x20 <= ord(c) < 0x7F else "?" for c in valore)[: cap - 1]
    return pulito.encode("ascii")


def _intero(valore, minimo: int, massimo: int) -> int:
    if isinstance(valore, bool) or not isinstance(valore, int) or not minimo <= valore <= massimo:
        raise DatiNonValidi("numero")
    return valore


def impacchetta(gioco_visto: bool, finestre: list[dict], impostazioni: list[dict] | None = None, impostazioni_lette: bool = False,
                programma: int = -1, scartate: int = 0) -> bytes:
    """
    `finestre`: dict con `hwnd`, `pid`, `flags` (F_*), `affinita`, `copre` (0-100), `cattura` (CATTURA_*), `exe`, `classe`.
    `impostazioni`: dict con `chiave`, `valore`, `tipo` (TIPO_*). Oltre i tetti si conta in `scartate` e si tiene il resto.
    `programma`: indice dell'overlay nel file dei dati del servizio a cui appartengono le impostazioni, -1 se nessuno.
    """
    finestre = list(finestre or ())
    voci = list(impostazioni or ())
    scartate = _intero(scartate, 0, 0xFFFFFFFF) + max(0, len(finestre) - FINESTRE_MAX)
    finestre, voci_scartate, voci = finestre[:FINESTRE_MAX], max(0, len(voci) - IMPOSTAZIONI_MAX), voci[:IMPOSTAZIONI_MAX]
    parti = [_TESTA.pack(MAGIC, DIMENSIONE, 1 if gioco_visto else 0, len(finestre), min(scartate, 0xFFFFFFFF),
                         1 if impostazioni_lette else 0, _intero(programma, -1, 0x7FFFFFFF)),
             struct.pack("<II", len(voci), voci_scartate)]
    for i in range(IMPOSTAZIONI_MAX):
        if i < len(voci):
            v = voci[i]
            parti.append(_VOCE.pack(_testo(v.get("chiave"), TESTO_IMPOSTAZIONE), _testo(v.get("valore"), TESTO_IMPOSTAZIONE),
                                    _intero(v.get("tipo"), 0, 3)))
        else:
            parti.append(bytes(_VOCE.size))
    parti.append(bytes(4))
    for i in range(FINESTRE_MAX):
        if i < len(finestre):
            f = finestre[i]
            flags = _intero(f.get("flags", 0), 0, FLAG_VALIDI)
            parti.append(_FINESTRA.pack(_intero(f.get("hwnd", 0), 0, 2**64 - 1), _intero(f.get("pid", 0), 0, 0xFFFFFFFF), flags,
                                        _intero(f.get("affinita", 0), 0, 0xFFFFFFFF), _intero(f.get("copre", 0), 0, 100),
                                        _intero(f.get("cattura", CATTURA_NON_PROVATA), -1, 2),
                                        _testo(f.get("exe", ""), CAMPO), _testo(f.get("classe", ""), CAMPO)))
        else:
            parti.append(bytes(_FINESTRA.size))
    dati = b"".join(parti)
    assert len(dati) == DIMENSIONE
    return dati


__all__ = ["DIMENSIONE", "DatiNonValidi", "impacchetta"]
