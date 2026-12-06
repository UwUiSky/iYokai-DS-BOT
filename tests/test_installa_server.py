"""
tests/test_installa_server.py
=============================
L'installatore del server (AU, D161): sintassi, elenco dei passi in `--prova`, e la parte del .env (generazione dei segreti,
unione senza sovrascrivere, nessun segreto stampato).
"""

import base64
import importlib.util
import shutil
import subprocess
from pathlib import Path

import pytest

RADICE = Path(__file__).resolve().parent.parent
SCRIPT = RADICE / "scripts" / "installa.sh"


def _carica():
    spec = importlib.util.spec_from_file_location("prepara_env", RADICE / "scripts" / "prepara_env.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


pe = _carica()
ESEMPIO = (RADICE / ".env.example").read_text(encoding="utf-8")


def test_sintassi_bash():
    assert subprocess.run(["bash", "-n", str(SCRIPT)], capture_output=True).returncode == 0


@pytest.mark.skipif(not shutil.which("shellcheck"), reason="shellcheck non c'è")
def test_shellcheck():
    r = subprocess.run(["shellcheck", "-S", "warning", str(SCRIPT)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_prova_elenca_i_passi_e_non_cambia_niente():
    r = subprocess.run(["bash", str(SCRIPT), "--prova", "--senza-domande"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    for passo in ("Passo 1: pacchetti", "Passo 2: Python 3.11", "Passo 3: utente", "Passo 4: cartelle", "Passo 5: file .env",
                  "Passo 6: database", "Passo 7: ambiente Python", "Passo 8: servizio", "Passo 9: Docker e Lavalink", "Riepilogo"):
        assert passo in r.stdout, passo
    assert "ffmpeg" in r.stdout and "postgresql" in r.stdout
    assert "era una prova" in r.stdout


def test_opzione_sconosciuta():
    r = subprocess.run(["bash", str(SCRIPT), "--boh"], capture_output=True, text=True)
    assert r.returncode != 0


def test_env_nuovo_ha_i_segreti_e_nessun_segnaposto():
    testo, aggiunte = pe.unisci_env(ESEMPIO, None, {"YOKAI_BOT_TOKEN": "tok", "OWNER_ID": "1"}, password_db="pw/strana")
    v = pe.variabili(testo)
    assert v["YOKAI_BOT_TOKEN"] == "tok" and v["OWNER_ID"] == "1"
    assert v["DATABASE_URL"].startswith("postgresql://iyokai:pw%2Fstrana@127.0.0.1")
    assert pe.password_database(testo) == "pw/strana"
    assert len(v["LAVALINK_PASSWORD"]) >= 24 and v["LAVALINK_PASSWORD"] != "CAMBIAMI"
    assert len(v["WEB_PANEL_SECRET_KEY"]) >= 32
    chiavi = {v[n] for n in pe.CHIAVI_CIFRATURA}
    assert len(chiavi) == 4  # diverse tra loro
    for k in chiavi:
        assert len(base64.urlsafe_b64decode(k)) == 32
    assert "CAMBIAMI" not in testo
    assert "OAUTH_ENCRYPTION_KEY" in aggiunte


def test_env_esistente_non_si_sovrascrive_e_si_aggiunge_solo_il_nuovo():
    esistente = "YOKAI_BOT_TOKEN=mio\nOWNER_ID=5\nLOG_LEVEL=DEBUG\nCOSA_MIA=1\n"
    testo, aggiunte = pe.unisci_env(ESEMPIO, esistente, {"OWNER_ID": "99"})
    assert testo.startswith(esistente)
    v = pe.variabili(testo)
    assert v["OWNER_ID"] == "5" and v["LOG_LEVEL"] == "DEBUG" and v["COSA_MIA"] == "1"
    assert "YOKAI_BOT_TOKEN" not in aggiunte and "LOG_LEVEL" not in aggiunte
    assert "LAVALINK_PASSWORD" in aggiunte and len(v["LAVALINK_PASSWORD"]) >= 24
    # secondo giro: niente di nuovo, testo identico
    di_nuovo, nuove = pe.unisci_env(ESEMPIO, testo)
    assert di_nuovo == testo and nuove == []


def test_mancanti_e_password():
    assert pe.mancanti("YOKAI_BOT_TOKEN=\nOWNER_ID=7\nMAIN_GUILD_ID=0\n") == ["YOKAI_BOT_TOKEN", "MAIN_GUILD_ID"]
    assert pe.password_database("DATABASE_URL=postgresql://iyokai:CAMBIAMI@h/db\n") is None
    assert pe.password_database("") is None


def test_cli_permessi_600_e_nessun_segreto_a_video(tmp_path, capfd, monkeypatch):
    env = tmp_path / ".env"
    monkeypatch.setenv("IYOKAI_IN_YOKAI_BOT_TOKEN", "TOKEN-SEGRETISSIMO")
    assert pe.main(["prepara", "--env", str(env), "--esempio", str(RADICE / ".env.example")]) == 0
    assert oct(env.stat().st_mode & 0o777) == "0o600"
    segreti = [pe.variabili(env.read_text())[n] for n in ("LAVALINK_PASSWORD", "WEB_PANEL_SECRET_KEY", "OAUTH_ENCRYPTION_KEY")]
    fuori = capfd.readouterr().out
    assert "TOKEN-SEGRETISSIMO" not in fuori and not any(s in fuori for s in segreti)
    assert pe.main(["prepara", "--env", str(env), "--esempio", str(RADICE / ".env.example")]) == 0
    assert "nessuna variabile nuova" in capfd.readouterr().out
