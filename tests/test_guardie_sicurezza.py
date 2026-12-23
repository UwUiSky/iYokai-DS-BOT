"""
tests/test_guardie_sicurezza.py
===============================
Regole di sicurezza che valgono per tutto il codice, controllate leggendo i file: chi può aprire un'immagine,
funzioni vietate, caratteri invisibili nel sorgente, pacchetti con impronta, azioni della CI fissate.
"""

import ast
import re
import subprocess
from pathlib import Path

import pytest

RADICE = Path(__file__).resolve().parent.parent
FILE = subprocess.run(["git", "ls-files"], cwd=RADICE, capture_output=True, text=True, check=True).stdout.split("\n")
PRODUZIONE = [f for f in FILE if f.endswith(".py") and f.startswith(("core/", "cogs/", "desktop/", "scripts/", "main.py"))]
WORKFLOW = [f for f in FILE if f.startswith(".github/workflows/")]

# Solo la sandbox apre i byte di un utente (SICUREZZA.md §2). Un file nuovo qui va deciso, non aggiunto per abitudine.
APRONO_IMMAGINI = {"core/immagini/immagini_decodifica.py", "core/immagini/immagini_worker.py"}


def _nomi_usati(percorso: str) -> set[str]:
    """Moduli importati e attributi letti, es. {'PIL.ImageMath', 'Image.open'}."""
    nomi: set[str] = set()
    for nodo in ast.walk(ast.parse((RADICE / percorso).read_text(encoding="utf-8"))):
        if isinstance(nodo, ast.Import):
            nomi |= {a.name for a in nodo.names}
        elif isinstance(nodo, ast.ImportFrom):
            nomi |= {f"{nodo.module}.{a.name}" for a in nodo.names} | {nodo.module or ""}
        elif isinstance(nodo, ast.Attribute) and isinstance(nodo.value, ast.Name):
            nomi.add(f"{nodo.value.id}.{nodo.attr}")
    return nomi


def test_nessuno_usa_le_parti_di_pillow_che_eseguono_espressioni():
    """CVE-2026-137940 (ImageMath) e simili: finché nessuno le usa, quelle falle non ci toccano."""
    vietati = {"PIL.ImageMath", "ImageMath.eval", "ImageMath.unsafe_eval", "ImageMath.lambda_eval", "PIL.ImageShow", "PIL.EpsImagePlugin"}
    assert {f: _nomi_usati(f) & vietati for f in PRODUZIONE if _nomi_usati(f) & vietati} == {}


def test_solo_la_sandbox_apre_immagini_e_heic():
    aprono = {f for f in PRODUZIONE if "Image.open" in _nomi_usati(f)}
    heic = {f for f in PRODUZIONE if any(n.startswith("pillow_heif") for n in _nomi_usati(f)) and not f.startswith("scripts/")}
    assert aprono == APRONO_IMMAGINI
    assert heic == {"core/immagini/immagini_worker.py"}


def test_niente_pickle_marshal_o_shelve():
    vietati = {"pickle", "marshal", "shelve", "dill", "yaml.load"}
    assert {f for f in PRODUZIONE if _nomi_usati(f) & vietati} == set()


def test_nessun_carattere_che_nasconde_il_codice():
    """«Trojan source»: con i caratteri di inversione il codice che si legge non è quello che gira."""
    inversioni = re.compile("[\u202a-\u202e\u2066-\u2069]")
    estensioni = (".py", ".c", ".h", ".kt", ".kts", ".js", ".ps1", ".sh", ".yml", ".yaml", ".html", ".sql", ".toml")
    colpevoli = [f for f in FILE if f.endswith(estensioni) and inversioni.search((RADICE / f).read_text(encoding="utf-8", errors="replace"))]
    assert colpevoli == []


@pytest.mark.parametrize("elenco, almeno", [("requirements.lock", 20), ("desktop/requisiti-costruzione.lock", 8)])
def test_ogni_pacchetto_del_lock_ha_la_sua_impronta(elenco, almeno):
    """Con le impronte pip rifiuta un pacchetto sostituito, anche se nome e versione sono giusti."""
    testo = (RADICE / elenco).read_text(encoding="utf-8")
    voci = re.split(r"\n(?=[a-z0-9][\w.\-]*(?:\[[\w,]+\])?==)", testo)[1:]
    assert len(voci) > almeno
    assert [v.split("==")[0] for v in voci if "--hash=sha256:" not in v] == []


@pytest.mark.parametrize("percorso", WORKFLOW)
def test_la_ci_non_si_puo_dirottare(percorso):
    testo = (RADICE / percorso).read_text(encoding="utf-8")
    azioni = re.findall(r"uses:\s*(\S+)", testo)
    assert [a for a in azioni if not a.startswith("./") and not re.search(r"@[0-9a-f]{40}$", a)] == []
    assert "pull_request_target" not in testo  # girerebbe il codice di chiunque con i nostri permessi
    assert "\npermissions:" in testo
    assert "self-hosted" not in testo  # deposito pubblico: una PR eseguirebbe codice sul PC dell'owner


# Dove il generatore di Python basta: musica, abbellimenti, tempi dei giri. Niente monete, premi o codici.
CASO_SEMPLICE = {
    "core/comandi/gruppo_logic.py", "core/musica/voce_radio.py", "core/base/giro_periodico.py", "core/backup/retention_worker.py",
    "cogs/ai/boss.py", "cogs/music/indovina.py", "cogs/music/_riproduci.py", "cogs/music/eventi.py",
}


def test_premi_e_monete_non_si_prevedono():
    """Il generatore di Python si ricostruisce dai numeri già usciti (il codice è pubblico): per ciò che vale serve SystemRandom."""
    usa = re.compile(r"\brandom\.(?!SystemRandom\b)[A-Za-z]+\(")
    trovati = {
        f for f in PRODUZIONE if f.startswith(("core/", "cogs/"))
        and any(usa.search(r.split("#")[0]) for r in (RADICE / f).read_text(encoding="utf-8").splitlines())
    }
    assert trovati <= CASO_SEMPLICE | {"core/giochi/drop_logic.py", "core/giochi/fun_logic.py"}  # questi due solo nella docstring


def test_le_automazioni_che_scrivono_nel_repository_sono_due_e_mai_da_una_pr():
    """Un'automazione che scrive è una porta: l'elenco cambia solo con una decisione. La copia della wiki parte solo da main."""
    scrive = re.compile(r"^\s*[\w-]+:\s*write\b|write-all", re.M)
    testi = {f: (RADICE / f).read_text("utf-8") for f in WORKFLOW}
    che_scrivono = {f for f, testo in testi.items() if re.search(scrive, testo)}
    assert che_scrivono == {".github/workflows/ffmpeg-copia.yml", ".github/workflows/wiki.yml"}
    assert [f for f in che_scrivono if "pull_request" in testi[f]] == []
    wiki = testi[".github/workflows/wiki.yml"]
    assert "if: github.ref == 'refs/heads/main'" in wiki and "persist-credentials: false" in wiki
