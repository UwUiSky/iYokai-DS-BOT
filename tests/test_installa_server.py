"""
tests/test_installa_server.py
=============================
L'installatore del server (AU, D161): sintassi, elenco dei passi in `--prova`, e la parte del .env (generazione dei segreti,
unione senza sovrascrivere, nessun segreto stampato).
"""

import base64
import importlib.util
import os
import shutil
import subprocess
import sys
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
    for passo in ("Passo 1: pacchetti", "Passo 2: Python", "Passo 3: utente", "Passo 4: cartelle", "Passo 5: file .env",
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
    tutti = "".join(f"{n}=x\n" for n in pe.DA_COMPILARE)
    assert pe.mancanti(tutti) == []
    assert pe.mancanti(tutti + "YOKAI_BOT_TOKEN=\nOWNER_ID=7\nMAIN_GUILD_ID=0\n") == ["YOKAI_BOT_TOKEN", "MAIN_GUILD_ID"]
    assert pe.password_database("DATABASE_URL=postgresql://iyokai:CAMBIAMI@h/db\n") is None
    assert pe.password_database("") is None


def test_da_compilare_e_cio_che_ferma_il_bot(monkeypatch, capsys):
    """Senza uno di questi il bot si ferma: se l'installatore non lo dice, accende un servizio che muore a ogni avvio."""
    from core import config as cfg

    for nome in list(os.environ):
        if nome.endswith("_TOKEN") or nome.startswith("MUSIC_TOKEN_"):
            monkeypatch.delenv(nome)
    base = {n: str(100 + i) for i, n in enumerate(pe.DA_COMPILARE)}
    base |= {"ENVIRONMENT": "development", "DATABASE_URL": "postgresql://a:b@127.0.0.1/c"}
    for nome, valore in base.items():
        monkeypatch.setenv(nome, valore)
    cfg._load_config()  # con tutti parte
    for nome in pe.DA_COMPILARE:
        monkeypatch.setenv(nome, "")
        with pytest.raises(SystemExit):
            cfg._load_config()
        assert nome in "".join(capsys.readouterr())
        monkeypatch.setenv(nome, base[nome])
    installa = SCRIPT.read_text(encoding="utf-8")
    for nome in pe.DA_COMPILARE:
        assert nome in installa or nome.startswith("MUSIC_TOKEN_") and "MUSIC_TOKEN_{1..5}" in installa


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


# --- A2 e B13: root non esegue mai codice scrivibile dal bot -------------------------------------------------
SOLO_ROOT = pytest.mark.skipif(not hasattr(os, "geteuid") or os.geteuid() != 0, reason="serve root per cambiare padrone")


def _passo_ambiente(cartella: Path, finti: Path) -> subprocess.CompletedProcess:
    """Il vero `passo_ambiente_python` di installa.sh, con un Python finto che crea un .venv finto."""
    testo = SCRIPT.read_text(encoding="utf-8")
    passo = testo[testo.index("passo_ambiente_python() {"):testo.index("passo_ospita_ffmpeg() {")]
    finti.mkdir()
    falso = finti / "python-finto"
    falso.write_text('#!/bin/sh\nmkdir -p "$3/bin"\n[ -e "$3/bin/python" ] || { printf \'#!/bin/sh\\nexit 0\\n\' > "$3/bin/python"; chmod 755 "$3/bin/python"; }\n')
    falso.chmod(0o755)
    programma = f"""set -euo pipefail
CARTELLA='{cartella}'; PYTHON=python-finto; PROVA=0; UTENTE=nobody
. '{RADICE}/scripts/permessi.sh'
info() {{ :; }}; avviso() {{ :; }}; fatto() {{ :; }}; esegui() {{ "$@"; }}
{passo}
passo_ambiente_python
"""
    ambiente = {**os.environ, "PATH": f"{finti}:{os.environ['PATH']}"}
    return subprocess.run(["bash", "-c", programma], capture_output=True, text=True, env=ambiente, timeout=60)


@SOLO_ROOT
@pytest.mark.parametrize("guasto", ["padrone", "scrivibile"])
def test_un_venv_toccabile_dal_bot_si_rifa_prima_di_eseguirlo(tmp_path, guasto):
    cartella, segno = tmp_path / "bot", tmp_path / "eseguito"
    (cartella / ".venv" / "bin").mkdir(parents=True)
    (cartella / "requirements.lock").write_text("x\n")
    trappola = cartella / ".venv" / "bin" / "python"
    trappola.write_text(f"#!/bin/sh\ntouch '{segno}'\n")
    trappola.chmod(0o755)
    if guasto == "padrone":
        shutil.chown(trappola, user="nobody")
    else:
        trappola.chmod(0o777)
    r = _passo_ambiente(cartella, tmp_path / "finti")
    assert r.returncode == 0, r.stderr
    assert not segno.exists()
    assert (cartella / ".venv" / "bin" / "python").stat().st_uid == 0


def _trova_python(tmp_path, versioni: dict[str, str]) -> str:
    """`trova_python` di installa.sh con dei Python finti: {nome del comando: versione}."""
    testo = SCRIPT.read_text(encoding="utf-8")
    funzione = testo[testo.index("trova_python() {"):testo.index("passo_python() {")]
    for nome in ("python3", "python3.14", "python3.13", "python3.12"):
        falso = tmp_path / nome
        versione = versioni.get(nome)
        prova = f"import sys; sys.version_info = ({versione.replace('.', ', ')}, 0)" if versione else ""
        falso.write_text(f"#!{sys.executable}\nimport sys\n" + (f"{prova}\nexec(sys.argv[2])\n" if versione else "sys.exit(127)\n"))
        falso.chmod(0o755)
    r = subprocess.run(["bash", "-c", f"{funzione}\ntrova_python"], capture_output=True, text=True,
                       env={**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}"}, timeout=60)
    return r.stdout


@pytest.mark.parametrize("versioni, atteso", [
    ({"python3": "3.13"}, "python3"),  # Debian 13
    ({"python3": "3.12"}, "python3"),  # Ubuntu 24.04
    ({"python3": "3.14"}, "python3"),
    ({"python3": "3.11"}, ""),  # Debian 12: troppo vecchio, l'installatore lo dice
    ({"python3": "3.15"}, ""),  # mai provato: non si usa di nascosto
    ({"python3": "3.10", "python3.13": "3.13"}, "python3.13"),  # Ubuntu 22.04 con deadsnakes
])
def test_si_usa_il_python_del_sistema_se_va_bene(tmp_path, versioni, atteso):
    """D226 e PR 184: la 3.11 non c'è più in Debian 13, quindi non si chiede una versione precisa."""
    assert _trova_python(tmp_path, versioni) == atteso


@SOLO_ROOT
def test_se_python_cambia_versione_il_venv_si_rifa(tmp_path):
    cartella = tmp_path / "bot"
    (cartella / ".venv" / "bin").mkdir(parents=True)
    (cartella / "requirements.lock").write_text("x\n")
    vecchio = cartella / ".venv" / "bin" / "python"
    vecchio.write_text("#!/bin/sh\necho Python 3.11.2\n")
    vecchio.chmod(0o755)
    r = _passo_ambiente(cartella, tmp_path / "finti")
    assert r.returncode == 0, r.stderr
    assert "3.11" not in vecchio.read_text()


def test_installa_non_da_mai_il_venv_al_bot():
    for nome in ("installa.sh", "installa_servizio.sh"):
        testo = (RADICE / "scripts" / nome).read_text(encoding="utf-8")
        assert 'chown -R "$UTENTE:$UTENTE" "$CARTELLA/.venv"' not in testo


@SOLO_ROOT
def test_blocca_codice_lascia_al_bot_solo_le_sue_cartelle(tmp_path):
    for nome in ("core", "logs", "data", "config"):
        (tmp_path / nome).mkdir()
    for nome in ("core/a.py", "logs/x.log", ".env", "config/ai_fornitori.env"):
        (tmp_path / nome).write_text("x")
        shutil.chown(tmp_path / nome, user="nobody")
    (tmp_path / "core" / "a.py").chmod(0o666)
    subprocess.run(["bash", "-c", f". '{RADICE}/scripts/permessi.sh'; blocca_codice '{tmp_path}' nogroup-inesistente || true"], check=False)
    codice = (tmp_path / "core" / "a.py").stat()
    assert codice.st_uid == 0 and not codice.st_mode & 0o022
    assert (tmp_path / "logs" / "x.log").owner() == "nobody" and (tmp_path / ".env").owner() == "nobody"


def test_unita_del_bot_in_sola_lettura():
    unita = (RADICE / "deploy" / "systemd" / "iyokai-bot.service").read_text(encoding="utf-8")
    for riga in ("ProtectSystem=strict", "UMask=0077", "ReadWritePaths=/opt/iyokai/logs /opt/iyokai/data -/var/lib/iyokai"):
        assert f"\n{riga}\n" in unita, riga
