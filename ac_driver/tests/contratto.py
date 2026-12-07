"""
ac_driver/tests/contratto.py
============================
Lettore minimo di include/iyac_ioctl.h per i test: macro numeriche, strutture con le loro dimensioni
(allineamento a 4 byte, come `#pragma pack(4)`) e controlli IYAC_STATIC_ASSERT.
Funzioni coperte: SPEC D.18, D165, D187-D192.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
INTESTAZIONE = RADICE / "include" / "iyac_ioctl.h"

TIPI_BASE = {"ULONG": 4, "LONG": 4, "UCHAR": 1, "CHAR": 1, "WCHAR": 2}


@dataclass
class Campo:
    tipo: str
    nome: str
    conteggio: int = 1


@dataclass
class Struttura:
    nome: str
    campi: list[Campo] = field(default_factory=list)
    dimensione: int = 0
    allineamento: int = 1


def senza_commenti(testo: str) -> str:
    return re.sub(r"/\*.*?\*/", "", testo, flags=re.S)


def macro(testo: str) -> dict[str, int]:
    """Macro numeriche semplici (`#define NOME 12u`, `(4u * 8u)`), risolte anche tra loro."""
    grezze = dict(re.findall(r"^#define[ \t]+(IYAC_\w+)[ \t]+([^\n]+)$", senza_commenti(testo), flags=re.M))
    risolte: dict[str, int] = {}

    def valuta(espr: str) -> int | None:
        espr = re.sub(r"\b(0x[0-9A-Fa-f]+|\d+)(?:ull|ul|u|l)?\b", r"\1", espr, flags=re.I)
        for nome, valore in risolte.items():
            espr = re.sub(rf"\b{nome}\b", str(valore), espr)
        if re.search(r"[A-Za-z_]", re.sub(r"0x[0-9A-Fa-f]+", "", espr)):
            return None
        try:
            return int(eval(espr, {"__builtins__": {}}))  # noqa: S307 - solo numeri e operatori
        except Exception:
            return None

    for _ in range(len(grezze) + 1):
        for nome, espr in grezze.items():
            if nome not in risolte:
                valore = valuta(espr.strip())
                if valore is not None:
                    risolte[nome] = valore
    return risolte


def _valuta(espr: str, numeri: dict) -> int:
    """Valuta un conteggio: numero, macro o prodotto di questi (A * B)."""
    totale = 1
    for pezzo in espr.split("*"):
        pezzo = pezzo.strip()
        totale *= numeri[pezzo] if pezzo in numeri else int(re.sub(r"[uU]$", "", pezzo), 0)
    return totale


def strutture(testo: str) -> dict[str, Struttura]:
    pulito = senza_commenti(testo)
    numeri = macro(testo)
    trovate: dict[str, Struttura] = {}
    for corpo, nome in re.findall(r"typedef struct _\w+ \{(.*?)\} (IYAC_\w+);", pulito, flags=re.S):
        s = Struttura(nome)
        for riga in [r.strip() for r in corpo.split(";") if r.strip()]:
            m = re.fullmatch(r"([A-Za-z_][\w ]*?)\s+(\w+)(?:\[([^\]]+)\])?", riga)
            if not m:
                raise ValueError(f"campo non riconosciuto in {nome}: {riga!r}")
            tipo, campo, n = m.group(1).strip(), m.group(2), m.group(3)
            conteggio = 1
            if n is not None:
                conteggio = _valuta(n, numeri)
            s.campi.append(Campo(tipo, campo, conteggio))
        trovate[nome] = s
    for s in trovate.values():
        _misura(s, trovate)
    return trovate


def _misura(s: Struttura, tutte: dict[str, Struttura]) -> None:
    if s.dimensione:
        return
    offset = 0
    massimo = 1
    for c in s.campi:
        if c.tipo in TIPI_BASE:
            dim, allin = TIPI_BASE[c.tipo], min(TIPI_BASE[c.tipo], 4)
        elif c.tipo in tutte:
            _misura(tutte[c.tipo], tutte)
            dim, allin = tutte[c.tipo].dimensione, tutte[c.tipo].allineamento
        else:
            raise ValueError(f"tipo non ammesso in {s.nome}: {c.tipo}")
        offset = (offset + allin - 1) // allin * allin
        offset += dim * c.conteggio
        massimo = max(massimo, allin)
    s.allineamento = massimo
    s.dimensione = (offset + massimo - 1) // massimo * massimo


def controlli_dimensione(testo: str, tutte: dict[str, Struttura]) -> dict[str, tuple[int, str]]:
    """IYAC_STATIC_ASSERT(sizeof(X) == espr, nome): restituisce {X: (valore atteso, espr)}."""
    numeri = macro(testo)
    risultato: dict[str, tuple[int, str]] = {}
    for struttura, espr in re.findall(r"IYAC_STATIC_ASSERT\(sizeof\((IYAC_\w+)\)\s*==\s*([^,]+),", senza_commenti(testo)):
        e = espr.strip()
        e = re.sub(r"sizeof\((IYAC_\w+)\)", lambda m: str(tutte[m.group(1)].dimensione), e)
        for nome, valore in sorted(numeri.items(), key=lambda kv: -len(kv[0])):
            e = re.sub(rf"\b{nome}\b", str(valore), e)
        e = re.sub(r"\b(0x[0-9A-Fa-f]+|\d+)(?:ull|ul|u|l)?\b", r"\1", e, flags=re.I)
        risultato[struttura] = (int(eval(e, {"__builtins__": {}})), espr.strip())  # noqa: S307
    return risultato


def ioctl(testo: str) -> list[tuple[str, int, str, str, str]]:
    """[(nome, codice funzione, accesso, ingresso, uscita)] letti dall'intestazione e dal commento che precede."""
    righe = testo.splitlines()
    elenco = []
    for i, riga in enumerate(righe):
        m = re.match(r"#define (IOCTL_IYAC_\w+)\s+IYAC_CTL\((0x[0-9A-Fa-f]+),\s*(FILE_\w+)\)", riga)
        if not m:
            continue
        # il commento che descrive l'IOCTL sta nelle righe subito sopra (fino alla riga vuota)
        sopra = []
        j = i - 1
        while j >= 0 and righe[j].strip().startswith(("/*", "*", "//")):
            sopra.insert(0, righe[j])
            j -= 1
        commento = " ".join(sopra)
        ing = re.search(r"Ingresso: (IYAC_\w+)", commento)
        usc = re.search(r"Uscita: (IYAC_\w+)", commento)
        elenco.append((m.group(1), int(m.group(2), 16), m.group(3), ing.group(1) if ing else "", usc.group(1) if usc else ""))
    return elenco


def corpo_funzione(testo: str, nome: str) -> str:
    """Testo di una funzione C (dalla sua definizione alla graffa che la chiude), senza commenti."""
    pulito = senza_commenti(testo)
    for m in re.finditer(rf"^(?:[A-Za-z_][^\n;{{}}]*\b)?{re.escape(nome)}\s*\(", pulito, flags=re.M):
        inizio = pulito.find("{", m.end())
        punto_e_virgola = pulito.find(";", m.end())
        if inizio == -1 or (0 <= punto_e_virgola < inizio and pulito[m.end():punto_e_virgola].count("(") <= pulito[m.end():punto_e_virgola].count(")")):
            continue  # dichiarazione, non definizione
        livello = 0
        for i in range(inizio, len(pulito)):
            if pulito[i] == "{":
                livello += 1
            elif pulito[i] == "}":
                livello -= 1
                if livello == 0:
                    return pulito[m.start():i + 1]
    raise AssertionError(f"funzione {nome} non trovata")


def sorgente(percorso: str) -> str:
    return (RADICE / percorso).read_text(encoding="utf-8")
