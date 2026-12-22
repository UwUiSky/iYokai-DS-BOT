"""
scripts/percorsi_nei_testi.py
=============================
Converte i percorsi dei comandi scritti a mano nei testi delle lingue (`locales/<lingua>/testi.json`) nel segnaposto
`{cmd:percorso italiano}` (vedi core/comandi/percorsi_comandi.py). Riconosce il percorso vero, quello vecchio (riordini D60 e
D137, letti dalle migrazioni 0488 e 0972) e il percorso scritto con i nomi tradotti della lingua.
Funzioni coperte: SPEC §21
Dipende da: scripts/albero_comandi.py (albero vero)

Uso (vedi scripts/albero_comandi.py per le variabili d'ambiente):
    python3 scripts/percorsi_nei_testi.py            # solo rapporto
    python3 scripts/percorsi_nei_testi.py --scrivi   # riscrive i file
Esce con codice 1 se restano percorsi non riconosciuti.
"""

from __future__ import annotations

import asyncio
import json
import re
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
from core.percorsi_comandi import PERCORSO_A_MANO as CANDIDATO  # noqa: E402
FINE_ASCII = re.compile(r"[A-Za-z0-9_-]")


def _coppie(nome_file: str, marcatore: str | None, schema: str) -> dict[str, str]:
    sql = (RADICE / "core/migrations" / nome_file).read_text(encoding="utf-8")
    if marcatore:
        sql = sql.split(marcatore, 2)[1]
    return dict(re.findall(schema, sql, re.M))


def percorsi_vecchi() -> dict[str, str]:
    """vecchio percorso -> percorso di oggi (D60 poi D137; solo le catene complete)."""
    d60 = _coppie("0488_percorsi_comandi_ruoli.sql", "WITH m(vecchio, nuovo)", r"\('([^']+)', '([^']+)'\)")
    d137 = _coppie("0972_percorsi_comandi_riordino_d137.sql", None, r"^    \('([^']+)', '([^']+)'\)")
    risultato: dict[str, str] = {}
    for vecchio, nuovo in d60.items():
        risultato[vecchio] = d137.get(nuovo, nuovo)
    for vecchio, nuovo in d137.items():
        risultato.setdefault(vecchio, nuovo)
    return risultato


def chiavi_per_lingua(lingua: str, veri: set[str], vecchi: dict[str, str]) -> dict[str, str]:
    """Come si può scrivere un percorso in questa lingua -> percorso vero italiano."""
    from core.percorsi_comandi import percorso_localizzato

    chiavi: dict[str, str] = {}
    for vecchio, nuovo in vecchi.items():
        if nuovo in veri:
            chiavi[vecchio] = nuovo
            chiavi[percorso_localizzato(vecchio, lingua)] = nuovo
    for vero in veri:
        chiavi[vero] = vero
        chiavi[percorso_localizzato(vero, lingua)] = vero
    return chiavi


def converti_testo(testo: str, chiavi: dict[str, str]) -> tuple[str, list[str]]:
    """(testo con i segnaposto, percorsi con la barra che non si sono riconosciuti)."""
    ordinate = sorted(chiavi, key=len, reverse=True)
    risultato: list[str] = []
    non_riconosciuti: list[str] = []
    i = 0
    while i < len(testo):
        m = CANDIDATO.match(testo, i)
        if not m:
            risultato.append(testo[i])
            i += 1
            continue
        inizio = m.end()
        scelta = next(
            (
                k for k in ordinate
                if testo.startswith(k, inizio)
                and not (k[-1].isascii() and testo[inizio + len(k) : inizio + len(k) + 1] and FINE_ASCII.match(testo[inizio + len(k)]))
            ),
            None,
        )
        if scelta is None:
            non_riconosciuti.append(re.match(r"/[^\s`*]*", testo[i:]).group(0))
            risultato.append("/")
            i += 1
            continue
        risultato.append("{cmd:" + chiavi[scelta] + "}")
        i = inizio + len(scelta)
    fuori = "".join(risultato)
    # Il segnaposto da solo: via gli apici inversi attorno (li mette la funzione di sostituzione).
    fuori = re.sub(r"`(\{cmd:[^{}`]+\})`", r"\1", fuori)
    return fuori, non_riconosciuti


def _converti_sezione(dati: dict, chiavi: dict[str, str], etichetta: str) -> tuple[int, int]:
    """Converte i valori di un dizionario sul posto. Restituisce (testi cambiati, percorsi non riconosciuti)."""
    cambiati = persi_tot = 0
    for chiave, testo in dati.items():
        nuovo, persi = converti_testo(testo, chiavi)
        if nuovo != testo:
            cambiati += 1
            dati[chiave] = nuovo
        for p in persi:
            persi_tot += 1
            print(f"NON RICONOSCIUTO [{etichetta}] {chiave}: {p}")
    return cambiati, persi_tot


async def main() -> int:
    from core.i18n import LINGUE, percorso_comandi, percorso_testi
    from core.percorsi_comandi import percorsi_dell_albero
    from scripts.albero_comandi import carica_radici, chiudi

    radici, bots = await carica_radici()
    try:
        veri = percorsi_dell_albero(radici)
    finally:
        await chiudi(bots)
    vecchi = percorsi_vecchi()
    scrivi = "--scrivi" in sys.argv
    mancanti = 0
    convertiti = 0
    for lingua in LINGUE:
        chiavi = chiavi_per_lingua(lingua, veri, vecchi)
        file = percorso_testi(lingua)
        dati = json.loads(file.read_text(encoding="utf-8"))
        n, m = _converti_sezione(dati, chiavi, f"{lingua} testi")
        convertiti += n
        mancanti += m
        if scrivi:
            file.write_text(json.dumps(dati, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        file = percorso_comandi(lingua)
        dati = json.loads(file.read_text(encoding="utf-8"))
        for sezione in ("descrizioni", "parametri", "aiuto"):
            n, m = _converti_sezione(dati.get(sezione, {}), chiavi, f"{lingua} comandi/{sezione}")
            convertiti += n
            mancanti += m
        if scrivi:
            rientro = 2 if lingua == "it" else 1
            file.write_text(json.dumps(dati, indent=rientro, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Testi convertiti: {convertiti}; percorsi non riconosciuti: {mancanti}")
    return 1 if mancanti else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
