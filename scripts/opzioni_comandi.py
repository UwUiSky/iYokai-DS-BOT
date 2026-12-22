"""
scripts/opzioni_comandi.py
==========================
Aiuta a tradurre i NOMI delle opzioni e delle scelte dei comandi (sezioni `opzioni` e `scelte` di
locales/<lingua>/comandi.json, vedi core/comandi/command_translator.py).
Funzioni coperte: SPEC §21
Dipende da: scripts/albero_comandi.py (albero vero)

Uso (variabili d'ambiente come in scripts/albero_comandi.py):
    python3 scripts/opzioni_comandi.py mancanti [FILE]   # scrive «sezione<TAB>italiano» per ogni nome senza traduzione valida
    python3 scripts/opzioni_comandi.py applica FILE      # aggiunge ai 9 comandi.json le righe tradotte

Il file di `applica` ha una riga per voce, campi separati da tabulazione:
    sezione  it  en-US  de  es-ES  fr  ja  ko  ru  uk  zh-CN
con sezione `opzioni` o `scelte`. Una riga con meno di 11 campi o con un nome non valido ferma tutto senza scrivere
niente. Le voci già presenti non si toccano (una correzione si fa a mano nel file della lingua).
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
sys.path.insert(0, str(RADICE / "scripts"))

ORDINE_LINGUE = ("en-US", "de", "es-ES", "fr", "ja", "ko", "ru", "uk", "zh-CN")


def nomi_dell_albero(radici: list) -> tuple[list[str], list[str]]:
    """(nomi di opzioni, nomi di scelte) distinti di tutto l'albero, in ordine alfabetico."""
    from discord import app_commands

    def nodi(n):
        yield n
        if isinstance(n, app_commands.Group):
            for c in n.commands:
                yield from nodi(c)

    opzioni: set[str] = set()
    scelte: set[str] = set()
    for radice in radici:
        if isinstance(radice, app_commands.ContextMenu):
            continue
        for nodo in nodi(radice):
            if isinstance(nodo, app_commands.Group):
                continue
            for par in nodo.parameters:
                opzioni.add(par.name)
                scelte.update(c.name for c in par.choices)
    return sorted(opzioni), sorted(scelte)


def _leggi(lingua: str) -> dict:
    return json.loads((RADICE / "locales" / lingua / "comandi.json").read_text(encoding="utf-8"))


def scrivi_lingua(lingua: str, dati: dict) -> None:
    (RADICE / "locales" / lingua / "comandi.json").write_text(
        json.dumps(dati, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )


def mancanti(opzioni: list[str], scelte: list[str]) -> list[tuple[str, str]]:
    """Le voci (sezione, italiano) che almeno una lingua non ha, o ha non valide."""
    from core.command_translator import MAX_NOME_SCELTA, nome_valido

    dati = {l: _leggi(l) for l in ORDINE_LINGUE}
    risultato = []
    for sezione, nomi in (("opzioni", opzioni), ("scelte", scelte)):
        for nome in nomi:
            for lingua in ORDINE_LINGUE:
                testo = dati[lingua].get(sezione, {}).get(nome, "")
                buono = nome_valido(testo) if sezione == "opzioni" else 1 <= len(testo) <= MAX_NOME_SCELTA and testo.strip() == testo
                if not buono:
                    risultato.append((sezione, nome))
                    break
    return risultato


def applica(file: Path) -> int:
    """Aggiunge le righe del file ai comandi.json. Scrive solo se tutte le righe sono valide. Torna quante voci nuove."""
    from core.command_translator import MAX_NOME_SCELTA, nome_valido

    righe = [r.split("\t") for r in file.read_text(encoding="utf-8").splitlines() if r.strip() and not r.startswith("#")]
    errori = []
    for campi in righe:
        if len(campi) != 11 or campi[0] not in ("opzioni", "scelte"):
            errori.append(f"riga malformata: {campi[:2]}")
            continue
        for lingua, testo in zip(ORDINE_LINGUE, campi[2:]):
            if campi[0] == "opzioni" and not nome_valido(testo):
                errori.append(f"{lingua} {campi[1]!r} -> {testo!r}: nome opzione non valido")
            if campi[0] == "scelte" and not (1 <= len(testo) <= MAX_NOME_SCELTA and testo.strip() == testo):
                errori.append(f"{lingua} {campi[1]!r} -> {testo!r}: nome scelta non valido")
    if errori:
        raise SystemExit("\n".join(errori[:40]) + f"\n({len(errori)} errori, non scritto niente)")
    nuove = 0
    for indice, lingua in enumerate(ORDINE_LINGUE):
        dati = _leggi(lingua)
        for sezione in ("opzioni", "scelte"):
            dati.setdefault(sezione, {})
        for campi in righe:
            sezione, italiano = campi[0], campi[1]
            if italiano not in dati[sezione]:
                dati[sezione][italiano] = campi[2 + indice]
                if indice == 0:
                    nuove += 1
        for sezione in ("opzioni", "scelte"):
            dati[sezione] = dict(sorted(dati[sezione].items()))
        # l'ordine delle sezioni nel file: prima le vecchie, poi le nuove, `aiuto` in fondo non c'è nelle lingue tradotte
        scrivi_lingua(lingua, dati)
    return nuove


async def _albero() -> tuple[list[str], list[str]]:
    from albero_comandi import carica_radici, chiudi

    radici, bots = await carica_radici()
    try:
        return nomi_dell_albero(radici)
    finally:
        await chiudi(bots)


def main(argv: list[str]) -> None:
    if len(argv) >= 2 and argv[0] == "applica":
        print(f"Voci nuove scritte: {applica(Path(argv[1]))}")
        return
    if argv and argv[0] == "mancanti":
        opzioni, scelte = asyncio.run(_albero())
        testo = "".join(f"{s}\t{n}\n" for s, n in mancanti(opzioni, scelte))
        if len(argv) > 1:
            Path(argv[1]).write_text(testo, encoding="utf-8")
        else:
            print(testo, end="")
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
