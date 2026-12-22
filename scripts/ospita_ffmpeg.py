#!/usr/bin/env python3
"""
scripts/ospita_ffmpeg.py
========================
Scarica UNA volta la build di ffmpeg fissata in `desktop/costruzione/costruisci.ps1` e il sorgente della stessa versione,
controlla lo SHA-256 della build e li mette in `data/rilasci/ffmpeg/` con l'elenco `ffmpeg.json` (AG, D163, #108).
Il bot li serve da `/scarica/ffmpeg/<file>`; `costruisci.ps1` prova prima il nostro indirizzo, poi la copia fissa nel repository
(rilascio creato da `.github/workflows/ffmpeg-copia.yml`), poi BtbN, con lo stesso SHA. Anche qui si prova prima la copia fissa:
le build di BtbN spariscono dopo qualche settimana. Un file già messo a mano nella cartella si usa se lo SHA coincide.
La build è GPL: chi distribuisce il binario offre anche il sorgente corrispondente, per questo i due file stanno insieme.
Il sorgente è quello della copia fissa (costruito con `git archive` dal commit scritto nel nome della build), o in mancanza
l'archivio di GitHub (FFmpeg/FFmpeg) allo stesso commit; il suo SHA-256 si registra al primo scaricamento (non c'è un valore
pubblicato da confrontare) e dai successivi si confronta.
Uso: python3 scripts/ospita_ffmpeg.py [--cartella data/rilasci/ffmpeg] [--costruzione desktop/costruzione/costruisci.ps1]
Funzioni coperte: SPEC D.16 (#108)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
MAX_BYTE = 600 * 1024 * 1024


def leggi_costanti(testo_script: str) -> dict[str, str]:
    """Rilascio, nome dello zip e SHA-256 scritti nello script di costruzione (la fonte unica)."""
    risultato = {}
    for nome in ("ffmpegRilascio", "ffmpegZip", "ffmpegSha256", "ffmpegCopia"):
        m = re.search(r'^\$' + nome + r' = "([^"]+)"', testo_script, re.M)
        if not m:
            raise SystemExit(f"costruisci.ps1 non ha ${nome}")
        risultato[nome] = m.group(1)
    if not re.fullmatch(r"[0-9a-f]{64}", risultato["ffmpegSha256"]):
        raise SystemExit("SHA-256 di ffmpeg non valido nello script")
    if not re.fullmatch(r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/releases/download/ffmpeg-[0-9a-f]{7,40}", risultato["ffmpegCopia"]):
        raise SystemExit("Indirizzo della copia fissa di ffmpeg non valido nello script")
    return risultato


def prova_fonti(fonti: list[str], destinazione: Path, scarica_file, sha_atteso: str | None = None) -> str | None:
    """Prova le fonti in ordine; torna lo SHA-256 del primo file arrivato (e uguale a `sha_atteso`, se c'è), altrimenti None."""
    for url in fonti:
        try:
            trovato = scarica_file(url, destinazione)
        except (OSError, urllib.error.URLError) as errore:
            print(f"{url}: non riuscito ({errore}).", file=sys.stderr)
            continue
        if sha_atteso is None or trovato == sha_atteso:
            return trovato
        destinazione.unlink(missing_ok=True)
        print(f"{url}: SHA-256 diverso dal previsto, file buttato.", file=sys.stderr)
    return None


def commit_dal_nome(zip_nome: str) -> str:
    """`ffmpeg-n8.1.4-3-gdda796fddf-win64-gpl-8.1.zip` -> `dda796fddf`."""
    m = re.search(r"-g([0-9a-f]{7,40})-", zip_nome)
    if not m:
        raise SystemExit("Nel nome dello zip non c'è il commit di ffmpeg")
    return m.group(1)


def scarica(url: str, destinazione: Path) -> str:
    """Scarica a pezzi in un file `.part`, torna lo SHA-256 e lo rinomina solo a fine lavoro. Solo https."""
    if not url.startswith("https://"):
        raise SystemExit("Solo https")
    parziale = destinazione.with_name(destinazione.name + ".part")
    h, totale = hashlib.sha256(), 0
    richiesta = urllib.request.Request(url, headers={"User-Agent": "iyokai-ospita-ffmpeg"})
    with urllib.request.urlopen(richiesta, timeout=60) as r, open(parziale, "wb") as f:  # noqa: S310 - https controllato sopra  # nosec B310
        for pezzo in iter(lambda: r.read(1024 * 1024), b""):
            totale += len(pezzo)
            if totale > MAX_BYTE:
                parziale.unlink(missing_ok=True)
                raise SystemExit("File troppo grande")
            h.update(pezzo)
            f.write(pezzo)
    os.replace(parziale, destinazione)
    return h.hexdigest()


def main(argv=None, scarica_file=scarica) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cartella", default=str(RADICE / "data" / "rilasci" / "ffmpeg"))
    ap.add_argument("--costruzione", default=str(RADICE / "desktop" / "costruzione" / "costruisci.ps1"))
    args = ap.parse_args(argv)
    c = leggi_costanti(Path(args.costruzione).read_text(encoding="utf-8"))
    cartella = Path(args.cartella)
    cartella.mkdir(parents=True, exist_ok=True)
    elenco_file = cartella / "ffmpeg.json"
    precedente = {}
    if elenco_file.is_file():
        try:
            precedente = {v["nome"]: v for v in json.loads(elenco_file.read_text(encoding="utf-8"))["file"]}
        except (ValueError, KeyError, TypeError):
            precedente = {}
    zip_nome, commit = c["ffmpegZip"], commit_dal_nome(c["ffmpegZip"])
    sorgente_nome = f"ffmpeg-sorgente-{commit}.tar.gz"
    voci = []
    zip_file = cartella / zip_nome
    if not zip_file.is_file():
        fonti = [f"{c['ffmpegCopia']}/{zip_nome}", f"https://github.com/BtbN/FFmpeg-Builds/releases/download/{c['ffmpegRilascio']}/{zip_nome}"]
        if prova_fonti(fonti, zip_file, scarica_file, c["ffmpegSha256"]) is None:
            print(f"{zip_nome}: nessuna fonte con lo SHA-256 previsto.", file=sys.stderr)
            return 1
    elif hashlib.sha256(zip_file.read_bytes()).hexdigest() != c["ffmpegSha256"]:
        print(f"{zip_nome} già presente ma con SHA-256 diverso: toglilo e rilancia.", file=sys.stderr)
        return 1
    voci.append({"nome": zip_nome, "percorso": f"ffmpeg/{zip_nome}", "sha256": c["ffmpegSha256"], "dimensione": zip_file.stat().st_size})
    sorgente = cartella / sorgente_nome
    if not sorgente.is_file():
        sha = prova_fonti([f"{c['ffmpegCopia']}/{sorgente_nome}", f"https://github.com/FFmpeg/FFmpeg/archive/{commit}.tar.gz"], sorgente, scarica_file)
        if sha is None:
            print("Sorgente di ffmpeg non scaricato da nessuna fonte.", file=sys.stderr)
            return 1
    else:
        sha = hashlib.sha256(sorgente.read_bytes()).hexdigest()
    noto = precedente.get(sorgente_nome, {}).get("sha256")
    if noto and noto != sha:
        print("Lo SHA-256 del sorgente è cambiato rispetto alla prima volta: non lo pubblico.", file=sys.stderr)
        return 1
    voci.append({"nome": sorgente_nome, "percorso": f"ffmpeg/{sorgente_nome}", "sha256": sha, "dimensione": sorgente.stat().st_size})
    scritto = elenco_file.with_name("ffmpeg.json.part")
    scritto.write_text(json.dumps({"file": voci}, indent=1), encoding="utf-8")
    os.replace(scritto, elenco_file)
    print(f"Ospitati: {', '.join(v['nome'] for v in voci)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
