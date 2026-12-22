"""
scripts/librerie_interne.py
===========================
Le librerie C chiuse dentro i pacchetti Python (libheif, libwebp, libde265, …) aprono i file degli utenti, ma
pip-audit non le vede: qui si legge la loro versione vera e si chiede a OSV se ha falle note.
Uso: python scripts/librerie_interne.py   (esce con 1 se c'è una falla non ancora valutata)
"""

from __future__ import annotations

import json
import sys
import urllib.request

OSV = "https://api.osv.dev/v1/query"

# Falle già valutate: identificativo → perché non ci tocca. Si toglie la riga quando esce la correzione.
VALUTATE = {
    "OSV-2020-2308": "avviso automatico del 2020, mai confermato; il lavoro resta nella sandbox",
    "OSV-2023-1129": "avviso automatico del 2023, mai confermato; il lavoro resta nella sandbox",
    "OSV-2026-1068": "avviso automatico mai confermato; il lavoro resta nella sandbox",
    "OSV-2025-219": "avviso automatico mai confermato; JPEG 2000 non è tra i formati ammessi",
    "CVE-2026-6192": "OpenJPEG: solo quando si scrive JPEG 2000, che il bot non fa mai",
    "CVE-2026-147812": "OpenJPEG: riguarda il server OpenJPIP, che non c'è",
    "CVE-2026-157917": "OpenJPEG: riguarda il server OpenJPIP, che non c'è (verificato nei simboli di libopenjp2)",
    "CVE-2026-157918": "OpenJPEG: riguarda il server OpenJPIP, che non c'è (verificato nei simboli di libopenjp2)",
    "CVE-2026-50811": "FreeType: serve un carattere ostile; il bot apre solo i suoi (assets/)",
    "CVE-2026-113679": "HarfBuzz: solo con WebAssembly nei caratteri, non compilato in Pillow",
    "CVE-2026-113680": "HarfBuzz: solo con WebAssembly nei caratteri, non compilato in Pillow",
}


def versioni() -> dict[str, tuple[str, str]]:
    """Nome → (deposito git, etichetta della versione) delle librerie davvero installate."""
    import pillow_heif
    from PIL import features

    info = pillow_heif.libheif_info()
    trovate = {
        "libheif": ("https://github.com/strukturag/libheif.git", f"v{info['libheif']}"),
        "libwebp": ("https://github.com/webmproject/libwebp.git", f"v{features.version('webp')}"),
        "libavif": ("https://github.com/AOMediaCodec/libavif.git", f"v{features.version('avif')}"),
        "freetype": ("https://github.com/freetype/freetype.git", "VER-" + str(features.version("freetype2")).replace(".", "-")),
        "harfbuzz": ("https://github.com/harfbuzz/harfbuzz.git", str(features.version("harfbuzz"))),
        "libjpeg-turbo": ("https://github.com/libjpeg-turbo/libjpeg-turbo.git", str(features.version("libjpeg_turbo"))),
        "openjpeg": ("https://github.com/uclouvain/openjpeg.git", f"v{features.version('jpg_2000')}"),
        "libtiff": ("https://gitlab.com/libtiff/libtiff.git", f"v{features.version('libtiff')}"),
    }
    de265 = str(info.get("decoders", {}).get("libde265", ""))
    if "version " in de265:
        trovate["libde265"] = ("https://github.com/strukturag/libde265.git", "v" + de265.rsplit("version ", 1)[1].strip())
    return trovate


def falle(deposito: str, versione: str) -> list[dict]:
    corpo = json.dumps({"version": versione, "package": {"ecosystem": "GIT", "name": deposito}}).encode()
    richiesta = urllib.request.Request(OSV, corpo, {"Content-Type": "application/json"})
    with urllib.request.urlopen(richiesta, timeout=30) as risposta:  # noqa: S310  # nosec B310 — indirizzo fisso
        return json.load(risposta).get("vulns", [])


def main() -> int:
    nuove = 0
    for nome, (deposito, versione) in versioni().items():
        elenco = [f for f in falle(deposito, versione) if f["id"] not in VALUTATE and not set(f.get("aliases", [])) & set(VALUTATE)]
        print(f"{nome} {versione}: {'ok' if not elenco else f'{len(elenco)} da valutare'}")
        for f in elenco:
            print(f"   {f['id']}  {(f.get('summary') or f.get('details') or '').strip()[:160]}")
        nuove += len(elenco)
    return 1 if nuove else 0


if __name__ == "__main__":
    sys.exit(main())
