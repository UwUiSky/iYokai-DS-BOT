"""
scripts/elenco_comandi_per_lingua.py
====================================
Scrive `docs/comandi/<lingua>.md`, l'elenco dei comandi nelle 10 lingue (it, en-US, de, es-ES, fr, ja, ko, ru, uk, zh-CN),
leggendo l'albero VERO dei comandi e le traduzioni di `locales/<lingua>/comandi.json`: nomi e descrizioni sono quelli che
Discord mostra con il client in quella lingua. Le frasi fisse vengono dai file `testi.json`.
Funzioni coperte: SPEC §21
Dipende da: scripts/albero_comandi.py (albero vero)

Uso (variabili d'ambiente come in scripts/albero_comandi.py):
    python3 scripts/elenco_comandi_per_lingua.py
Un test (`tests/test_elenco_comandi_lingue.py`) fallisce se i file non sono aggiornati: si rigenerano con questo script.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
CARTELLA_DOCS = RADICE / "docs" / "comandi"


def _foglie(nodo, lingua: str, prefisso: str = ""):
    """(percorso mostrato, descrizione) di ogni comando sotto `nodo`, con i nomi e le descrizioni della lingua."""
    from discord import app_commands

    from core.command_translator import descrizione_tradotta, nome_tradotto
    from core.comandi_diretti import ComandoDiretto, percorso_vero

    if isinstance(nodo, ComandoDiretto):
        nome = nodo.name  # D137: il nome di un comando diretto è uguale in tutte le lingue
    else:
        nome = (nome_tradotto(nodo.name, lingua) if lingua != "it" else None) or nodo.name
    mostrato = f"{prefisso} {nome}".strip()
    if isinstance(nodo, app_commands.Group):
        for figlio in nodo.commands:
            yield from _foglie(figlio, lingua, mostrato)
        return
    descrizione = (descrizione_tradotta(percorso_vero(nodo), lingua) if lingua != "it" else None) or nodo.description
    yield mostrato, " ".join(str(descrizione).split())


def categorie(radici: list, app_separate: dict[int, str]) -> dict[str, list]:
    """Le radici raggruppate: nome del gruppo, `diretti`, `menu`, oppure `app:<istanza>` per le app separate."""
    from discord import app_commands

    from core.comandi_diretti import ComandoDiretto

    gruppi: dict[str, list] = {}
    for radice in radici:
        if id(radice) in app_separate:
            chiave = app_separate[id(radice)]
        elif isinstance(radice, app_commands.ContextMenu):
            chiave = "menu"
        elif isinstance(radice, ComandoDiretto):
            chiave = "diretti"
        else:
            chiave = radice.name
        gruppi.setdefault(chiave, []).append(radice)
    return gruppi


def scrivi_elenco(gruppi: dict[str, list], lingua: str) -> str:
    """Il testo Markdown dell'elenco in una lingua. Nessuna data: lo stesso albero dà sempre lo stesso file."""
    from discord import app_commands

    from core.command_translator import menu_tradotto, nome_tradotto
    from core.i18n import t

    def etichetta(chiave: str) -> str:
        speciali = {"diretti": "elenco_cmd_diretti", "menu": "elenco_cmd_menu", "app:nsfw": "elenco_cmd_app_nsfw", "app:app": "elenco_cmd_app_app"}
        if chiave in speciali:
            return t(speciali[chiave], lingua)
        return (nome_tradotto(chiave, lingua) if lingua != "it" else None) or chiave

    sezioni: list[tuple[str, list[str]]] = []
    totale = 0
    for chiave in sorted(gruppi, key=lambda c: (c.startswith("app:"), c in ("menu", "diretti"), c)):
        righe: list[str] = []
        for radice in gruppi[chiave]:
            if isinstance(radice, app_commands.ContextMenu):
                nome = (menu_tradotto(radice.name, lingua) if lingua != "it" else None) or radice.name
                righe.append(f"- **{nome}**")
                continue
            righe.extend(f"- **`/{p}`** — {d}" for p, d in _foglie(radice, lingua))
        righe.sort()
        totale += len(righe)
        sezioni.append((etichetta(chiave), righe))
    testo = [f"# {t('elenco_cmd_titolo', lingua)}", "", t("elenco_cmd_intro", lingua), "", f"**{t('elenco_cmd_totale', lingua, n=totale, g=len(sezioni))}**", ""]
    for titolo, righe in sezioni:
        testo += [f"## {titolo}", "", *righe, ""]
    return "\n".join(testo)


async def main() -> None:
    from core.i18n import LINGUE
    from core.percorsi_comandi import imposta_id_comandi
    from scripts.albero_comandi import carica_radici, chiudi

    radici, bots = await carica_radici()
    try:
        app = {id(c): f"app:{altro.istanza}" for altro in bots[1:] for c in altro.tree.get_commands()}
        gruppi = categorie(radici, app)
        imposta_id_comandi({})
        CARTELLA_DOCS.mkdir(parents=True, exist_ok=True)
        for lingua in LINGUE:
            (CARTELLA_DOCS / f"{lingua}.md").write_text(scrivi_elenco(gruppi, lingua) + "\n", encoding="utf-8")
        print(f"Scritti {len(LINGUE)} file in {CARTELLA_DOCS}")
    finally:
        await chiudi(bots)


if __name__ == "__main__":
    asyncio.run(main())
