"""
tests/test_desktop_aggiornamenti_costruzione.py
===============================================
AG (#108, D163): la costruzione di iYokai Desktop. costruisci.ps1 prova prima il nostro indirizzo e poi BtbN con lo stesso SHA,
firma l'elenco dei file dopo la firma dell'exe e prima dell'installatore; l'installatore mostra la licenza del programma e le
licenze di terzi (ffmpeg GPL con il sorgente, PySide6 LGPL), chiude il programma in esecuzione e lo riapre dopo un aggiornamento
silenzioso. Nessuna chiave privata nel repository.
"""

import importlib.util
import re
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.test_desktop_rilasci import firma_rilascio

RADICE = Path(__file__).resolve().parent.parent
COSTRUZIONE = RADICE / "desktop" / "costruzione"
PS1 = (COSTRUZIONE / "costruisci.ps1").read_text(encoding="utf-8")
ISS = (COSTRUZIONE / "iyokai-desktop.iss").read_text(encoding="utf-8")


def test_ffmpeg_prima_il_nostro_indirizzo_poi_la_copia_fissa_poi_btbn_con_lo_stesso_sha():
    assert "IYOKAI_RILASCI_URL" in PS1 and "-match '^https://'" in PS1  # il nostro indirizzo solo se https
    assert PS1.index("/scarica/ffmpeg/$ffmpegZip") < PS1.index('"$ffmpegCopia/$ffmpegZip"') < PS1.index("github.com/BtbN/FFmpeg-Builds")
    assert PS1.count("$ffmpegSha256") >= 3 and PS1.count("Get-FileHash") == 1  # un controllo solo, valido per ogni fonte
    assert PS1.index("Get-FileHash") < PS1.index("Expand-Archive")


def test_la_copia_fissa_di_ffmpeg_si_crea_dal_workflow_con_lo_sha_dello_script():
    """Le build di BtbN spariscono: il workflow mette la build fissata (SHA controllato) e il suo sorgente in un rilascio nostro."""
    wf = (RADICE / ".github" / "workflows" / "ffmpeg-copia.yml").read_text(encoding="utf-8")
    copia = re.search(r'^\$ffmpegCopia = "([^"]+)"', PS1, re.M).group(1)
    zip_nome = re.search(r'^\$ffmpegZip = "([^"]+)"', PS1, re.M).group(1)
    commit = re.search(r"-g([0-9a-f]{7,40})-", zip_nome).group(1)
    assert copia.endswith("/releases/download/ffmpeg-" + commit) and copia.startswith("https://github.com/")
    assert "desktop/costruzione/costruisci.ps1" in wf and "sha256sum -c" in wf and "git -C src archive" in wf
    assert "contents: write" in wf and wf.index("sha256sum -c") < wf.index("gh release create")
    assert "--latest=false" in wf and "gh release view" in wf  # una copia sola, mai il rilascio «ultimo» del programma


def test_l_elenco_dei_file_si_firma_dopo_l_exe_e_prima_dell_installatore():
    firma_exe = PS1.index('firma.ps1" "build\\avvio_exe.dist\\iYokai.exe"')
    integrita = PS1.index("firma_rilascio.py\" integrita")
    assert firma_exe < integrita < PS1.index("iscc @argomenti")
    assert "IYOKAI_CHIAVE_PRIVATA" in PS1 and "$VERSIONE" not in PS1
    assert "non e' la VERSIONE del programma" in PS1  # versione dell'installatore e del programma uguali
    assert "Nuitka compila" in PS1


def test_installatore_con_licenze_chiusura_e_riapertura():
    assert re.search(r"^LicenseFile=licenze\\LICENZA-en\.txt", ISS, re.M) and "LICENZA-it.txt" in ISS
    assert "InfoBeforeFile=licenze\\LICENZE-TERZI.txt" in ISS
    assert "CloseApplications=yes" in ISS and "Check: WizardSilent" in ISS and "gui --nascosto" in ISS
    assert "[InstallDelete]" in ISS and '{app}\\*.dll' in ISS  # nessuna libreria della versione vecchia
    for nome in ("LICENZA-it.txt", "LICENZA-en.txt", "LICENZE-TERZI.txt"):
        assert (COSTRUZIONE / "licenze" / nome).stat().st_size > 400


def test_le_licenze_dicono_quello_che_devono():
    it = (COSTRUZIONE / "licenze" / "LICENZA-it.txt").read_text(encoding="utf-8")
    en = (COSTRUZIONE / "licenze" / "LICENZA-en.txt").read_text(encoding="utf-8")
    assert "Tutti i diritti riservati" in it and "All rights reserved" in en
    assert "token del tuo" in it and "token" in en
    terzi = (COSTRUZIONE / "licenze" / "LICENZE-TERZI.txt").read_text(encoding="utf-8")
    assert "GNU General Public License" in terzi and "/scarica/ffmpeg/" in terzi and "SORGENTE" in terzi  # il sorgente di ffmpeg si offre
    assert "LGPL" in terzi and "PySide6" in terzi


def test_genera_chiavi_scrive_la_pubblica_nel_programma_e_mai_la_privata(tmp_path):
    copia = tmp_path / "chiave_rilasci.py"
    shutil.copy(RADICE / "desktop" / "iyokai_desktop" / "chiave_rilasci.py", copia)
    firma_rilascio.cmd_genera(SimpleNamespace(privata=str(tmp_path / "privata.key"), scrivi_pubblica=str(copia)))
    privata = (tmp_path / "privata.key").read_text()
    testo = copia.read_text()
    assert re.search(r'^CHIAVE_PUBBLICA = "[A-Za-z0-9+/]{43}="$', testo, re.M) and privata not in testo


def test_nel_repository_non_c_nessuna_chiave_privata_e_la_pubblica_di_prova_non_c_e():
    vuota = (RADICE / "desktop" / "iyokai_desktop" / "chiave_rilasci.py").read_text(encoding="utf-8")
    assert 'CHIAVE_PUBBLICA = ""' in vuota  # la scrive l'owner: nel repository non ce n'è una finta
    for percorso in [*(RADICE / "scripts").glob("*rilascio*.py"), *(COSTRUZIONE).rglob("*")]:
        if percorso.is_file() and percorso.suffix in (".py", ".ps1", ".md", ".iss", ".txt"):
            testo = percorso.read_text(encoding="utf-8")
            assert "BEGIN PRIVATE KEY" not in testo and "BEGIN OPENSSH PRIVATE KEY" not in testo
    assert "chiave_privata*" in (RADICE / ".gitignore").read_text(encoding="utf-8")


def test_lo_script_di_firma_non_stampa_mai_la_chiave_privata():
    testo = (RADICE / "scripts" / "firma_rilascio.py").read_text(encoding="utf-8")
    for riga in testo.splitlines():
        if "print(" in riga:
            assert "privata)" not in riga.replace("file}", "") or "è in" in riga, riga
    assert "os.O_EXCL" in testo and "0o600" in testo


# ---------------------------------------------------------------- la logica in Rust (D237, #189)
def test_senza_rust_il_modulo_non_entra_e_con_rust_non_puo_mancare():
    assert '@("--nofollow-import-to=iyokai_nativo")' in PS1 and '@("--include-module=iyokai_nativo")' in PS1
    assert PS1.index("--include-module=iyokai_nativo") < PS1.index("python -m nuitka") < PS1.index("Il modulo Rust non e' come chiesto") < PS1.index("--autotest")
    assert "IYOKAI_PROVA_RUST" in PS1 and "cargo build --release --locked" in PS1 and "LICENZE-RUST.txt" in PS1
    wf = (RADICE / ".github" / "workflows" / "desktop-windows.yml").read_text(encoding="utf-8")
    assert "logica: [python, rust]" in wf and "tests/test_desktop_nativo_windows.py" in wf


def test_le_librerie_rust_si_controllano_tutte():
    spec = importlib.util.spec_from_file_location("falle_rust", RADICE / "scripts" / "falle_rust.py")
    falle_rust = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(falle_rust)
    visti = []

    def pulite(elenco):
        visti.extend(elenco)
        return [{}] * len(elenco)

    assert falle_rust.main(pulite) == 0
    nomi = {n for n, _ in visti}
    assert {"pyo3", "windows-sys", "aes-gcm", "ed25519-dalek"} <= nomi and not any(n.startswith(("iyokai", "iyac")) for n in nomi)
    assert falle_rust.main(lambda e: [{"vulns": [{"id": "RUSTSEC-2099-0001"}]}, *[{}] * (len(e) - 1)]) == 1
    assert falle_rust.main(lambda e: []) == 1  # una risposta a metà non vale come «tutto bene»
    assert "scripts/falle_rust.py" in (RADICE / ".github" / "workflows" / "bot.yml").read_text(encoding="utf-8")
