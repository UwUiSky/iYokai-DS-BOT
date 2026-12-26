"""
tests/test_desktop_nativo.py
============================
La logica di iYokai Desktop in Rust (`desktop/rust`) dà gli stessi risultati di quella in Python, su dati veri e rotti apposta. Il
Python resta il metro finché l'owner non prova il Rust dal vivo. Senza cargo la prova si salta sul PC, non nella CI.
Funzioni coperte: D237 (#189)
"""

from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import os
import random
import re
import shutil
import string
import subprocess
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from desktop.iyokai_desktop import (  # noqa: F401 - ogni file registra qui le sue funzioni
    ac_input, ac_overlay, ac_pipe_win, ac_schermi, aggiornamenti, cartella_sicura, clip, clip_editor, clip_galleria, clip_windows, impostazioni,
    impronta_pc, integrita, libreria, nativo, notifiche, presenza, registro, tasti, tornei, tornei_elevazione, tornei_pacchetto, tornei_punteggio,
    tornei_sessione, vecchia_installazione,
)
from desktop.iyokai_desktop.gui import incolla  # noqa: F401

RUST = Path(__file__).resolve().parents[1] / "desktop" / "rust"
GIRI = 4000
CHIAVE = Ed25519PrivateKey.from_private_bytes(b"\x07" * 32)
PUBBLICA = base64.b64encode(CHIAVE.public_key().public_bytes_raw()).decode()


CAMPI = (("inizio", "fine"), ("primo", "ultimo", "scarto", "durata"), ("azione", "kbps_video", "altezza", "fps", "durata_massima", "alternative"))


@pytest.fixture(scope="module")
def modulo(tmp_path_factory):
    """Il modulo appena compilato, o quello indicato da `IYOKAI_NATIVO`."""
    pronto = os.environ.get("IYOKAI_NATIVO")
    if not pronto and shutil.which("cargo") is None:
        if os.environ.get("CI"):
            pytest.fail("cargo non installato")
        pytest.skip("cargo non installato")
    if not pronto:
        subprocess.run(["cargo", "build", "--release", "--locked", "-p", "iyokai-modulo"], cwd=RUST, check=True, timeout=600)
        pronto = RUST / "target" / "release" / ("iyokai_nativo.dll" if os.name == "nt" else "libiyokai_nativo.so")
    copia = tmp_path_factory.mktemp("nativo") / ("iyokai_nativo.pyd" if os.name == "nt" else "iyokai_nativo.abi3.so")
    shutil.copyfile(pronto, copia)
    spec = importlib.util.spec_from_file_location("iyokai_nativo", copia)
    caricato = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(caricato)
    return caricato


@pytest.fixture
def confronta(modulo):
    """`confronta(file, funzione, *argomenti)`: lo stesso valore, o lo stesso rifiuto. Torna il valore (None se rifiutato)."""

    def semplice(v):
        """Gli oggetti a campi (`Selezione`, `Decisione`…) diventano elenchi: le due versioni hanno classi diverse."""
        campi = next((c for c in CAMPI if all(hasattr(v, n) for n in c)), None)
        if campi:
            return [list(c) if isinstance(c, tuple) else c for c in (getattr(v, n) for n in campi)]
        return type(v)(semplice(x) for x in v) if type(v) in (list, tuple) else v

    def prova(funzione, argomenti):
        try:
            return "valore", semplice(funzione(*argomenti))
        except Exception as e:  # noqa: BLE001 - il rifiuto fa parte del risultato
            return "rifiuto", f"{e.codice}:{e.opzione}" if hasattr(e, "opzione") else str(e).removesuffix(" (0)")

    def lavora(file: str, nome: str, *argomenti):
        python = prova(nativo.PYTHON[file, nome], argomenti)
        rust = prova(getattr(getattr(modulo, file), nome), argomenti)
        assert rust == python, (file, nome, argomenti)
        return python[1] if python[0] == "valore" else None

    return lavora


def _rovina(r: random.Random, testo: str, alfabeto: str) -> str:
    """Lo stesso testo con qualche carattere tolto, cambiato, aggiunto o ripetuto."""
    c = list(testo)
    for _ in range(r.randrange(4)):
        i = r.randrange(len(c) + 1)
        c[i:i + r.randrange(3)] = r.choices(alfabeto, k=r.randrange(3))
    return "".join(c)


def test_ogni_funzione_in_rust_ha_la_sua_in_python(modulo):
    for (file, nome) in nativo.PYTHON:
        assert hasattr(getattr(modulo, file), nome), (file, nome)
    in_rust = {(f, n) for f in dir(modulo) if not f.startswith("_") and f != "Errore" for n in dir(getattr(modulo, f)) if not n.startswith("__")}
    di_servizio = {("ac_pipe_win", "PipeServizio"), ("ac_pipe_win", "_apri_da_me")}   # la classe che dà `apri` e la porta per le prove
    assert in_rust - di_servizio == set(nativo.PYTHON)


def test_permessi_delle_cartelle(confronta):
    r = random.Random(1)
    sid = "S-1-5-21-1111111111-222222222-3333-1001"
    diritti = ["FA", "0x1f01ff", "0x1200a9", "FR", "FRFX", "GW", "0x130089", "KA", "ZZ", "0x", "", "GRGWGX", "0xfffffffff", "F"]
    sidi = ["SY", "BA", "BU", "S-1-5-18", "S-1-5-32-544", sid, cartella_sicura.TRUSTED_INSTALLER, "WD", ""]
    sicuri = [0, 0, 0]
    for giro in range(GIRI):
        if giro % 4 == 0:                                # uno quasi giusto ogni quattro, perché si provino anche i sì
            diritti_giro, sidi_giro = ["FA", "0x1f01ff"], ["SY", "BA", "S-1-5-18"]
        else:
            diritti_giro, sidi_giro = diritti, sidi
        ace = "".join(f"({r.choice(['A', 'A', 'A', 'A', 'D', 'OA', 'AU', 'XA'])};{r.choice(['OICI', '', 'OICIIO', 'ID'])};{r.choice(diritti_giro)};;;{r.choice(sidi_giro)})"
                      for _ in range(r.randrange(4)))
        testo = f"O:{r.choice(sidi_giro)}{r.choice(['', 'G:SY', 'G:'])}D:{r.choice(['PAI', 'P', '', 'AI', 'PS'])}{ace}{r.choice(['', '', 'S:AI(AU;;FA;;;WD)', 'S:'])}"
        if r.random() < 0.4:
            testo = _rovina(r, testo, "OGDSAPI:;()0x \nBY")
        sicuri[0] += bool(confronta("cartella_sicura", "sddl_sicuro", testo))
        sicuri[1] += bool(confronta("cartella_sicura", "sddl_non_scrivibile_dagli_utenti", testo))
        sicuri[2] += bool(confronta("cartella_sicura", "sddl_rapporti_sicuro", testo, sid))
    assert all(20 < n < GIRI for n in sicuri), sicuri
    for testo in (cartella_sicura.SDDL_SICURO, "O:BAD:" + "P" * 1990, "O:BAD:" + "P" * 2000, None, 5, "O:SYD:NO_ACCESS_CONTROL"):
        for nome in ("sddl_sicuro", "sddl_non_scrivibile_dagli_utenti"):
            confronta("cartella_sicura", nome, testo)
    for s in (sid, "S-1-5-18", "", None, sid + "-1-2", "S-1-5-21-1-2-3", "S-1-5-21-1-2", "S-1-5-21-12345678901-2-3", sid + "\n"):
        assert (confronta("cartella_sicura", "sddl_rapporti", s) is not None) == (s in (sid, "S-1-5-21-1-2-3"))


def test_cio_che_python_capiva_male_ora_vale_non_sicuro(modulo):
    """`int("0x1_0", 16)` e i numeri enormi in Python passano: Windows non li scrive mai così, il Rust li rifiuta."""
    for diritti in ("0x1_0", "0x100000000"):
        testo = f"O:BAD:P(A;;{diritti};;;BU)"
        assert nativo.PYTHON["cartella_sicura", "sddl_non_scrivibile_dagli_utenti"](testo) is (diritti == "0x100000000")
        assert modulo.cartella_sicura.sddl_non_scrivibile_dagli_utenti(testo) is False


def _json_a_caso(r: random.Random, fondo: int = 3):
    scelta = r.randrange(7 if fondo else 5)
    if scelta == 5:
        return [_json_a_caso(r, fondo - 1) for _ in range(r.randrange(4))]
    if scelta == 6:
        return {_testo(r): _json_a_caso(r, fondo - 1) for _ in range(r.randrange(5))}
    return [None, r.random() < 0.5, r.randrange(-2**63, 2**64), r.randrange(100), _testo(r)][scelta]


def _testo(r: random.Random) -> str:
    return "".join(r.choices(string.ascii_letters + "\"\\/\x00\x1f\x7f\n\té€\u2028\ue000😀", k=r.randrange(8)))


def test_forma_che_si_firma_e_firma(confronta):
    r = random.Random(2)
    for _ in range(GIRI):
        dati = {"a": _json_a_caso(r), "b": _json_a_caso(r)}
        firmato = confronta("aggiornamenti", "canonico", dati)
        confronta("aggiornamenti", "build_dei_file", dati)
        if r.random() < 0.1:
            firma = base64.b64encode(CHIAVE.sign(firmato)).decode()
            assert confronta("aggiornamenti", "verifica_firma", dati, f" {firma}\n", PUBBLICA) is True
            assert confronta("aggiornamenti", "verifica_firma", {**dati, "c": 1}, firma, PUBBLICA) is False
            rotta = _rovina(r, firma, string.ascii_letters + "=+/ é")
            if rotta[:85] != firma[:85]:                 # gli ultimi bit di base64 si possono scrivere in più modi: il Rust ne vuole uno
                assert confronta("aggiornamenti", "verifica_firma", dati, rotta, PUBBLICA) is False
    for storto in (None, 5, "", "x", PUBBLICA[:-2], base64.b64encode(bytes(32)).decode()):
        assert confronta("aggiornamenti", "verifica_firma", {}, base64.b64encode(bytes(64)).decode(), storto) is False
        assert confronta("aggiornamenti", "verifica_firma", {}, storto, PUBBLICA) is False


def test_i_numeri_con_la_virgola_non_si_firmano(modulo):
    with pytest.raises(modulo.Errore, match="numero_con_virgola"):
        modulo.aggiornamenti.canonico({"x": [1.5]})
    assert modulo.aggiornamenti.verifica_firma({"x": 1.5}, "", PUBBLICA) is False


def _manifesto(r: random.Random) -> dict:
    numero = lambda: r.choice(["1.2.3", "1.2.4", "1.10.0", "0.9.9", "2.0.0"])  # noqa: E731
    file = {"percorso": "stabile/iYokai-Setup.exe", "sha256": "a" * 64, "dimensione": 1234, "nome": "iYokai-Setup.EXE"}
    m = {"canale": "stabile", "versione": numero(), "minima": numero(), "firmato_il": r.randrange(1, 40), "file": [file],
         "note": r.choice([{}, None, {"it": "ciao è 😀" * 100, "en": "hello"}, {"en": ""}, {"pt": "olá"}])}
    if r.random() < 0.5:
        dove = r.choice([m, file])
        chiave = r.choice([k for k in dove if k != "note"])
        dove[chiave] = r.choice([None, "", 0, -1, True, [], {}, "1.2", "1.2.3\n", "../x/y.exe", "a/b/c/d", "a//b", "prova", "A" * 64, 2**31, "x.txt",
                                 "1.2.3.4", "12345.1.1", "1.2.٣", "a/" + "b" * 121])
    return m


def test_manifesto_del_rilascio(confronta):
    r = random.Random(3)
    accettati = 0
    for _ in range(GIRI // 4):
        m = _manifesto(r)
        firma = base64.b64encode(CHIAVE.sign(aggiornamenti.canonico(m))).decode()
        confronta("aggiornamenti", "_controlla_manifesto", m, firma, "stabile", PUBBLICA)
        try:
            aggiornamenti.leggi_manifesto({"manifesto": m, "firma": firma}, "stabile", PUBBLICA)
        except aggiornamenti.ErroreAggiornamento:
            continue
        accettati += 1
        for corrente in ("1.2.3", "0.0.1", "9.9.9", "boh"):
            confronta("aggiornamenti", "_giudica", m, corrente, r.choice(["it", "en", "pt-BR", "de"]), r.randrange(40), r.random() < 0.3)
    assert accettati > 300
    m = _manifesto(random.Random(0))
    for argomenti in ((m, None, "stabile", PUBBLICA), (None, "x", "stabile", PUBBLICA), (m, "x", "stabile", ""), (m, "x", "stabile", "boh")):
        confronta("aggiornamenti", "_controlla_manifesto", *argomenti)
    for v in ("1.2.3", "1.2", "", None, 5, "1.2.3\n", " 1.2.3", "01.2.3", "1.2.-3", "1..3", "12345.0.0"):
        confronta("aggiornamenti", "versione_tupla", v)


def test_integrita_e_ffmpeg(confronta, tmp_path):
    r = random.Random(4)
    motivi = set()
    for giro in range(150):
        posto = tmp_path / str(giro)
        (posto / "ffmpeg").mkdir(parents=True)
        file = {"iYokai.exe": b"programma", "lib/a.dll": b"a" * 5000, "ffmpeg/ffmpeg.exe": b"ff", "è.txt": b""}
        for rel, dati in file.items():
            (posto / rel).parent.mkdir(exist_ok=True)
            (posto / rel).write_bytes(dati)
        installati = {rel: hashlib.sha256(d).hexdigest() for rel, d in file.items()}
        guaio = r.randrange(12)
        if guaio == 0:
            (posto / r.choice(list(file))).write_bytes(b"cambiato")
        elif guaio == 1:
            (posto / r.choice(list(file))).unlink()
        elif guaio == 2:
            for k in range(r.randrange(1, 30)):
                (posto / r.choice(["", "ffmpeg", "lib"]) / f"{r.choice(['extra', 'unins', '.x'])}{k}{r.choice(['.DLL', '.txt', '.exe', ''])}").write_bytes(b"")
        elif guaio == 3:
            installati[r.choice(["../fuori", "C:/x", "a\\b", "/etc/x", ""])] = "0" * 64
        elif guaio == 4:
            installati["iYokai.exe"] = r.choice([5, None, "0" * 64])
        elif guaio == 5:
            installati = r.choice([{}, [], None])
        dati = {"versione": "1.0.0" if guaio != 6 else "2.0.0", "build": aggiornamenti.build_dei_file(installati) if guaio != 7 else "x", "installati": installati}
        grezzo = aggiornamenti.canonico(dati)
        firma = base64.b64encode(CHIAVE.sign(grezzo)).decode() if guaio != 8 else r.choice(["", "x", "è"])
        if guaio != 9:
            (posto / "integrita.json").write_bytes(grezzo if guaio != 10 else grezzo[:-3])
        if guaio != 11:
            (posto / "integrita.sig").write_text(firma + "\n", encoding="utf-8")
        esito = confronta("integrita", "_controlla_file", posto, PUBBLICA, "1.0.0")
        motivi.add((guaio, esito is None, bool(esito and esito[1])))
        (posto / "copia").mkdir()
        copia = confronta("integrita", "_copia_ffmpeg", posto, posto / "copia", PUBBLICA)
        assert copia is None or Path(copia).read_bytes() == b"ff"
        assert (copia is not None) == (posto / "copia" / "ffmpeg.exe").exists()
    assert len({m[0] for m in motivi}) == 12
    for rel in ("a", "a/b", "", "/a", "\\a", "a\\b", "..", "a/..", "a/..b", "c:x", "a/../b"):
        confronta("integrita", "_percorso_sicuro", rel)


def test_movimento_di_mouse_e_controller(confronta, modulo):
    r = random.Random(5)
    for giro in range(300):
        due, us = (nativo.PYTHON["ac_input", "Movimento"](), modulo.ac_input.Movimento()), r.randrange(10**6)
        passo = r.choice([125, 1000, 8000])
        dritto = (r.randrange(-60, 60), r.randrange(-60, 60))
        for _ in range(r.randrange(400)):
            us = max(0, us + r.choice([passo, passo, passo, passo + r.randrange(200), 0, -50, 40_000, 200_000]) if r.random() < 0.3 else us + passo)
            dx, dy = dritto if giro % 3 == 0 else r.choice([(0, 0), (r.randrange(-90, 90), r.randrange(-90, 90)), (3, 0), (-3, 0), (200_000, 0), (-45, 1)])
            for m in due:
                m.aggiungi(us, dx, dy)
        assert due[0].stat() == due[1].stat()
        for m in due:
            m.chiudi()
        assert due[0].stat() == due[1].stat()
        voci = [{"vid": 1, "pid": 0xFFFF, "id": r.randrange(2**32), "tipo": 1, **due[0].stat()}] * r.randrange(10)
        confronta("ac_input", "impacchetta", r.choice([10_000, 0, -1, 60_000, 60_001]), voci, r.randrange(5))


def test_nomi_dei_dispositivi_e_monitor(confronta):
    r = random.Random(6)
    for _ in range(GIRI):
        nome = _rovina(r, r"\\?\HID#VID_046D&PID_C08B&MI_00#7&1a2b&0&0000#{378de44c}", "VIDP_#&0aFé٣ß")
        confronta("ac_input", "vid_pid_id", nome)
        ident = _rovina(r, r"\\?\DISPLAY#GSM5B7F#5&2c&0&UID4352#{e6f07b5f}", "DISPLAY#gG5é")
        confronta("ac_schermi", "modello_da_id", ident)
        capacita = _rovina(r, "(prot(monitor)type(lcd) MODEL (LG  Ultra)cmds(01 02)vcp(02 C8))", "model()( \x0b\t").encode()
        voce = confronta("ac_schermi", "voce", ident, r.choice([capacita, capacita, None, b""]), r.choice([None, 0, 9, 0x1FF, 256]))
        if voce:
            confronta("ac_schermi", "impacchetta", [voce] * r.randrange(12))
    for dati in (b"", b"abc", bytes(range(256))):
        confronta("ac_input", "fnv", dati)
        confronta("ac_input", "fnv", dati, 7)


NOTI = """# commento
programma|Discord|Discord.exe,discord*.exe
impostazioni|Discord|discord,discordcanary
programma|Steam|gameoverlayui.exe
oggetto|Steam|mutex|x
programma|Uno?|a?c.exe
"""


def test_regole_degli_overlay(confronta):
    r = random.Random(7)
    programmi = confronta("ac_overlay", "carica_dati", NOTI)
    vero = (RUST.parents[1] / "ac_driver" / "dati" / "overlay_noti.txt")
    if vero.exists():
        assert confronta("ac_overlay", "carica_dati", vero.read_text(encoding="utf-8"))
    for _ in range(GIRI):
        confronta("ac_overlay", "programma_noto", programmi, _rovina(r, r.choice(["discordptb.exe", "GameOverlayUI.exe", "abc.exe"]), "*?aA.x"))
        rett = lambda: tuple(r.choice([r.randrange(-3000, 5000), 0, 1920]) for _ in range(4))  # noqa: E731
        copre = confronta("ac_overlay", "copertura", rett(), rett())
        campioni = r.randrange(385)
        confronta("ac_overlay", "esito_cattura", r.random() < 0.8, campioni, r.randrange(campioni + 1))
        flags = confronta("ac_overlay", "flag_finestra", r.choice([0, 1, 0x11]), copre, r.choice([0, 8, 0x80020, 0x80000, 0x80028, -20]), r.random() < 0.5)
        confronta("ac_overlay", "interessa", flags)


def test_impostazioni_di_discord(confronta, tmp_path):
    r = random.Random(8)

    def nodo(fondo=3):
        valori = [True, False, None, 5, -3, 1.5, "ciao", "è", "x" * 60, 10**50]
        if not fondo or r.random() < 0.4:
            return r.choice(valori[:-1])
        if r.random() < 0.3:
            return [nodo(fondo - 1) for _ in range(r.randrange(4))]
        return {r.choice(["a", "OVERLAY", "overlayEnabled", "gameOverlay2", "x", "Över"]) + str(r.randrange(9)): nodo(fondo - 1) for _ in range(r.randrange(6))}

    for _ in range(GIRI // 4):
        testo = json.dumps(nodo(), ensure_ascii=r.random() < 0.5)
        confronta("ac_overlay", "impostazioni_overlay", testo if r.random() < 0.8 else testo[:-1])
    confronta("ac_overlay", "impostazioni_overlay", "[" * 100_000)
    programmi = ac_overlay.carica_dati(NOTI)
    assert confronta("ac_overlay", "leggi_impostazioni", programmi, str(tmp_path)) == ([], False, -1)
    (tmp_path / "discordcanary").mkdir()
    (tmp_path / "discordcanary" / "settings.json").write_bytes(b'{"OVERLAY_ON": false, "x": "\xff"}')
    assert confronta("ac_overlay", "leggi_impostazioni", programmi, str(tmp_path))[1:] == (True, 0)


def test_struttura_degli_overlay(confronta):
    r = random.Random(9)
    for _ in range(500):
        finestre = [{"hwnd": r.randrange(2**64), "pid": r.randrange(2**32), "flags": r.randrange(32), "affinita": 17, "copre": r.randrange(101),
                     "cattura": r.randrange(-1, 3), "exe": "discord.exe" * r.randrange(9), "classe": "Classe è 😀"} for _ in range(r.randrange(5))]
        voci = [{"chiave": "overlay" * r.randrange(9), "valore": "true", "tipo": r.randrange(4)} for _ in range(r.randrange(11))]
        guaio = r.randrange(8)                           # uno alla volta: con due, il primo che si trova dipende dall'ordine
        if finestre and guaio in (0, 1, 2):
            f = r.choice(finestre)
            f[r.choice(list(f))] = r.choice([-2, 101, 32, 2**64, None, True, "x", 1.5])
            if r.random() < 0.3:
                f.clear()
        if voci and guaio == 3:
            v = r.choice(voci)
            v[r.choice(list(v))] = r.choice([-1, 4, None, "x"])
        confronta("ac_overlay", "impacchetta", r.random() < 0.5, finestre * r.choice([1, 1, 30]), voci, True,
                  r.choice([-2, True, 2**31]) if guaio == 4 else r.randrange(-1, 4), r.choice([-1, 2**32]) if guaio == 5 else r.choice([0, 7, 2**32 - 1]))
    confronta("ac_overlay", "impacchetta", True, None)


# ---------------------------------------------------------------- clip
FFMPEG_I = """  Duration: 01:02:03.45, start: 0.000000, bitrate: 8000 kb/s
  Stream #0:0[0x1](und): Video: h264 (High), yuv420p(tv, bt709), 1920x1080 [SAR 1:1], 7871 kb/s, 59.94 fps, 60 tbr
  Stream #0:1[0x2](und): Audio: aac (LC), 48000 Hz, stereo
  Stream #0:2[0x3](und): Audio: aac (LC), 48000 Hz, stereo
"""
FFMPEG_CODIFICATORI = " V....D h264_nvenc  NVIDIA\n V..... libx264\n A....D aac\n V....D h264_amf  AMD\n"
FFMPEG_AUDIO = '[dshow @ 0] "Microfono (USB)" (audio)\n[dshow @ 0] "Camera" (video)\n[dshow @ 0] "Missaggio" (audio)\n'


def test_comandi_di_ffmpeg(confronta):
    r = random.Random(10)
    codificatori = ["h264_nvenc", "h264_amf", "h264_qsv", "libx264", "boh"]
    for _ in range(GIRI // 4):
        disponibili = set(r.sample(codificatori, r.randrange(5)))
        confronta("clip", "scegli_codificatore", disponibili, r.choice([*codificatori, "auto"]), frozenset(r.sample(codificatori, r.randrange(3))))
        cod, kbps, fps = r.choice(codificatori), r.randrange(60_000), r.choice([1, 24, 30, 60, 144])
        confronta("clip", "argomenti_video", cod, kbps, fps)
        dispositivo = r.choice([None, "", "Microfono (USB)", ' con "virgolette"', "è" * 201, "\t", " bordo "])
        confronta("clip", "dispositivo_valido", dispositivo)
        confronta("clip", "filtro_cattura", r.choice(["schermo", "finestra"]), r.randrange(-2, 5), fps, r.choice([None, 0, 131_234]))
        ingressi = r.choice([None, [], [["-i", "a"]], [["-i", "a"], ["-i", "b"], ["-i", "c"]]])
        confronta("clip", "comando_a_segmenti", "ffmpeg", r.choice(["C:/x/", "C:/x"]), cod, kbps, fps, r.choice(["schermo", "finestra"]), r.randrange(3), dispositivo,
                  r.choice([None, "Mic"]), r.choice([None, 7]), r.randrange(1, 121), "seg", r.choice([None, 0, 720]), r.choice([None, ["-i", "v"]]), ingressi)
        inizio, fine, durata = (r.choice([r.uniform(-2, 900), float(r.randrange(900)), 0.0]) for _ in range(3))
        confronta("clip", "taglio_valido", inizio, fine, durata)
        confronta("clip", "comando_taglio", "f", "a", "b", inizio, fine)
        confronta("clip", "comando_miniatura", "f", "a", "b", inizio)
        percorsi = [_rovina(r, r"C:\Clip d'oro\seg_000001.ts", "'\\/ é") for _ in range(r.randrange(4))]
        confronta("clip", "testo_lista_concatenazione", percorsi)
        confronta("clip", "dispositivi_audio_dal_testo", _rovina(r, FFMPEG_AUDIO, '"() audio\n'))
        confronta("clip", "codificatori_dal_testo", _rovina(r, FFMPEG_CODIFICATORI, "V .\nh264"))
        confronta("clip", "comando_unisci", "f", "a", "b")
        testo = _rovina(r, FFMPEG_I, "0123456789:x, fps")
        if not any(t.count(".") > 1 for t in testo.replace("fps", " ").split()):           # «59.9.4 fps»: il Python si ferma, il Rust dice 0
            confronta("clip", "info_dal_testo", testo)
    for nome in ("dispositivi_audio_dal_testo", "codificatori_dal_testo", "info_dal_testo", "nome_cartella_gioco"):
        confronta("clip", nome, None)


def test_buffer_e_spazio(confronta):
    r = random.Random(11)
    for _ in range(GIRI // 2):
        nomi = [r.choice([f"seg_{r.randrange(40):06d}.ts", f"seg_{r.randrange(40):06d}.ts", "seg_1.ts", "x", "seg_000001.ts\n", "seg_00000١.ts"]) for _ in range(r.randrange(30))]
        confronta("clip", "segmenti_completi", nomi)
        confronta("clip", "segmenti_da_unire", nomi, r.randrange(80))
        confronta("clip", "segmenti_da_cancellare", nomi, r.randrange(80))
        fps, altezza, tracce, durata = r.choice([24, 30, 60, 120]), r.choice([480, 720, 999, 1000, 1080, 2160]), r.randrange(3), r.choice(clip.DURATE)
        kbps = confronta("clip", "kbps_buffer", fps, altezza)
        confronta("clip", "byte_al_secondo", kbps, tracce)
        stima = confronta("clip", "stima_buffer", durata, fps, tracce, altezza)["byte"]
        confronta("clip", "_spazio_mancante", r.randrange(4 * stima), stima)
        sessioni = [{"id": str(i), "creata": 1_000_000 - r.randrange(9) * 86_400.0 - r.random(), "byte": r.randrange(1000), "nome": "x"} for i in range(r.randrange(9))]
        confronta("clip", "sessioni_da_cancellare", sessioni, 1_000_000.0, r.randrange(1, 9), r.randrange(3000), {str(r.randrange(9)), "0"})
    assert confronta("clip", "numero_segmento", "seg_000012.ts") == 12


def test_compressione_per_discord(confronta):
    r = random.Random(12)
    azioni = set()
    for _ in range(GIRI):
        dimensione, durata = r.choice([0, r.randrange(80, 120) * 2**20, r.randrange(2**32)]), r.choice([0.0, r.uniform(1, 90), r.uniform(1, 1500)])
        altezza, fps, tracce = r.choice([0, 480, 720, 1080, 1440, 2160]), r.choice([0.0, 0.5, 24.0, 29.97, 30.0, 59.94, 60.0, 144.0]), r.randrange(4)
        confronta("clip", "kbps_disponibili", durata, tracce)
        d = confronta("clip", "decidi", dimensione, durata, altezza, fps, tracce)
        azioni.add(d and d[0])
        if d and d[0] == "comprimi":
            decisione = clip.Decisione("comprimi", kbps_video=d[1], altezza=d[2], fps=d[3])
            confronta("clip", "comandi_comprimi", "f", "a", "b", decisione, r.choice(["libx264", "h264_nvenc"]), tracce, altezza, "NUL", "reg")
            confronta("clip", "prossimo_tentativo", decisione, r.choice([1, r.randrange(99, 300) * 2**20]), r.randrange(3))
            confronta("clip", "scala_filtro", altezza, d[2], d[3])
    assert azioni == {None, "invia", "comprimi", "oltre_limite"}


def test_nomi_di_giochi_e_clip(confronta):
    r = random.Random(13)
    for _ in range(GIRI):
        nome = r.choice(["Counter-Strike 2.exe", "C:\\Giochi/x.EXE", "con", "LPT1.exe", "COM0", "python.exe", "è.exe", ".exe", "game.exe\n", "a" * 70])
        confronta("clip", "nome_cartella_gioco", _rovina(r, nome, r"""exE.:*?"<>|\/ é""" + "\x01\n"))
        titolo = _rovina(r, r.choice(["Che  colpo!!", "日本語 clip", "a" * 60, "", "__x__", "-é-"]), " _-!é\n\t😀")
        confronta("clip", "_coda_del_nome", titolo)
        confronta("clip_galleria", "titolo_valido", titolo * r.choice([1, 1, 3]))
    confronta("clip_galleria", "titolo_valido", None)
    for byte in (b"", b"\0\0\0\x18ftypmp42", b"\0\0\0\x18ftyp", b"\x1a\x45\xdf\xa3", b"\x1a\x45\xdf", b"RIFF" * 4):
        confronta("clip", "tipo_video_dai_byte", byte)


def test_editor_dei_momenti_salienti(confronta):
    r = random.Random(14)
    for _ in range(GIRI):
        durata = r.choice([1.0, 2.0, 60.0, r.uniform(1, 900)])
        punto = lambda: r.choice([r.uniform(-3, durata + 3), float(r.randrange(int(durata) + 1)), r.randrange(1800) / 2])  # noqa: B023, E731
        confronta("clip_editor", "selezione_predefinita", punto(), durata)
        tratti = [clip_editor.Selezione(*(sorted((punto(), punto())) if r.random() < 0.95 else (punto(), punto()))) for _ in range(r.choice([0, 1, 2, 3, 5, 21]))]
        confronta("clip_editor", "selezioni_valide", tratti, durata)
        confronta("clip_editor", "unisci_sovrapposte", tratti)
        totale, buoni = r.randrange(1, 451), [clip_editor.Selezione(abs(t.inizio), abs(t.inizio) + abs(t.fine) + 1) for t in tratti]
        confronta("clip_editor", "indici_per_unione", totale, buoni)
        for t in buoni[:2]:
            confronta("clip_editor", "selezione_valida", t.inizio, t.fine, durata)
            i = confronta("clip_editor", "intervallo_segmenti", totale, t, r.random() < 0.5)
            confronta("clip_editor", "comando_taglio_preciso", "f", "a", "b", clip_editor.Intervallo(*i), "libx264", 8000, 60, r.random() < 0.5)
        confronta("clip_editor", "segmento_del_secondo", totale, punto())
        confronta("clip_editor", "passo_miniature", durata)
        confronta("clip_editor", "secondi_delle_miniature", durata)


# ---------------------------------------------------------------- impostazioni, avvisi, stato personalizzato
INDIRIZZI = ["https://bot.iyokai.it", "HTTPS://Bot.iYokai.it:8443/base/", "http://localhost:8080", "http://127.0.0.1/", "https://chi@bot.iyokai.it", "ftp://x.it",
             "https://[::1]:80/", "https://[x", "https://bot.iyokai.it/hub/guarda/twitch/a", "https://bot.iyokai.it/hub/griglia?c=twitch%3Aa",
             "https://bot.iyokai.it/hub/guarda/%2e%2e/x", "https://www.twitch.tv/a", "https://kick.com", "https://TWITCH.TV.evil.it/", "", "javascript:alert(1)",
             "https:///x", "//bot.iyokai.it/x"]


def _senza_trucchi(testo: str) -> bool:
    """Spazi, controlli, barre rovesciate, utenti e quadre fuori posto il Rust li rifiuta sempre: il Python qualcuno lo lascia passare."""
    return not any(c <= " " or c in "\\\x7f@[]" for c in testo) and testo.isascii()


def test_indirizzi_web(confronta, modulo):
    r = random.Random(15)
    si = 0
    for _ in range(GIRI):
        base, url = r.choice(INDIRIZZI[:7]), _rovina(r, r.choice(INDIRIZZI), "/:.?#%2e@ \\ahtps")
        if not _senza_trucchi(url):
            if any(c <= " " or c in "\\\x7f" for c in url):
                assert modulo.libreria.link_esterno_valido(url) is None
            continue
        if "://" in url:                                 # senza «://» il rifiuto è lo stesso, ma il Python a volte lo chiama «non sicuro»
            confronta("impostazioni", "indirizzo_valido", url)
        confronta("libreria", "origine_del_pannello", url)
        for b in (base, r.choice(INDIRIZZI[:1])):
            if _senza_trucchi(b):
                si += confronta("libreria", "pagina_del_pannello", b, url) is not None
                si += confronta("libreria", "navigazione_consentita", b, url)
        confronta("libreria", "link_esterno_valido", url)
        confronta("libreria", "link_piattaforma_valido", url)
    assert si > 200
    for storto in (None, "", " https://bot.iyokai.it/ ", "https://[x"):
        confronta("impostazioni", "indirizzo_valido", storto)
    for storto in (None, 5, "", "x" * 2001, "https://x.it/" + "a" * 2000):
        confronta("libreria", "link_esterno_valido", storto)
        confronta("libreria", "link_piattaforma_valido", storto)
        confronta("libreria", "navigazione_consentita", INDIRIZZI[0], storto)
    for percorso in ("Musica Play", " /x", "", "a  b", "giochi-sala dado", "../x", "è", "a" * 61, "a/b"):
        confronta("libreria", "url_wiki", INDIRIZZI[0], percorso)
    for canali in ([], [("twitch", "a b&c")], [("twitch", "a"), ("twitch", "a"), ("kick", "è~")], [("x", "a")], [("kick", "")], [("kick", str(i)) for i in range(7)]):
        confronta("libreria", "url_griglia", INDIRIZZI[0] + "/", canali)


def test_impostazioni_delle_clip(confronta):
    r = random.Random(16)
    valori = [True, False, 0, 1, 7, 8, -1, 30, 60, 120, 3, 100, 60.0, None, "", "auto", "editor", "schermo", "finestra", "libx264", "x" * 201, 'a"b', "a\nb", [], {}, 2**70]
    for _ in range(GIRI):
        salvate = {c: r.choice(valori) for c in [*impostazioni.CLIP_PREDEFINITE, "altro"] if r.random() < 0.7}
        confronta("impostazioni", "pulisci_clip", salvate)


def test_avvisi(confronta):
    r = random.Random(17)
    for _ in range(GIRI):
        link = _rovina(r, r.choice(["https://discord.com/channels/123/456/789", "https://discord.com/channels/@me/1/2"]), "/0123@me.\n")
        confronta("notifiche", "link_valido", link)
        testo = _rovina(r, r.choice(["x è in diretta: https://www.twitch.tv/Pippo_1", "https://kick.com/a-b https://twitch.tv/c", "https://kick.com/" + "a" * 51]), "/ .-_aé")
        confronta("notifiche", "canale_dall_avviso", {"tipo": r.choice(["streamer", "streamer", "menzione", None]), "testo": testo})
    for e in ({}, {"tipo": "streamer"}, {"tipo": "streamer", "testo": None}):
        confronta("notifiche", "canale_dall_avviso", e)
    confronta("notifiche", "link_valido", None)


def test_stato_personalizzato(confronta):
    r = random.Random(18)
    testi = [None, "", "a", "ab", "  ab  ", "è" * 128, "è" * 129, 5, 12]
    for _ in range(GIRI):
        a = {c: r.choice(testi) for c in ("details", "state", "large_text", "small_text") if r.random() < 0.4}
        for c in ("large_image", "small_image"):
            if r.random() < 0.3:
                a[c] = r.choice([None, "", "logo", "https://x.it/a.png", "http://x.it", "con spazio", "a" * 301])
        if r.random() < 0.4:
            a["bottoni"] = r.choice([None, [], [("Sito", "https://x.it")], [["Sito", "http://x.it"]], [("a", "https://x.it"), ("b" * 32, "https://y.it")], [("a",)],
                                     [("a" * 33, "https://x.it")], [("a", "https://x.it")] * 3])
        if r.random() < 0.4:
            a["timer"] = r.choice([None, "", 0, "avvio", 60, "60", " 60 ", "boh", -5, 7 * 24 * 3600, 7 * 24 * 3600 + 1])
        confronta("presenza", "_costruisci", a, 1_700_000_000)


# ---------------------------------------------------------------- regole del programma
def test_codice_e_nome_del_dispositivo(confronta, modulo):
    codice = modulo.libreria.nuovo_codice_dispositivo()
    assert codice != modulo.libreria.nuovo_codice_dispositivo()
    vecchio = nativo.PYTHON["libreria", "nuovo_codice_dispositivo"]()
    assert codice.startswith("dsk_") and len(codice) == len(vecchio) and set(codice) <= set(string.ascii_letters + string.digits + "_-")
    confronta("libreria", "impronta", codice)
    r = random.Random(19)
    for _ in range(GIRI):
        confronta("libreria", "nome_valido", _rovina(r, r.choice(["PC di casa (2)", "è", "_x", "a" * 40]), " _.()-é\n😀!"))
    confronta("libreria", "nome_valido", None)


def test_da_quanto_e_in_onda(confronta, modulo):
    r = random.Random(20)
    adesso = 1_790_000_000_000_000
    for _ in range(GIRI):
        testo = r.choice(["2026-09-21T12:34:56Z", "2026-09-21T12:34:56.789+02:00", "2024-02-29 00:00:00", "2026-09-21", "2026-09-21T12:34-05:30", "1999-12-31T23:59:59.123456Z"])
        testo = _rovina(r, testo, "0123456789") if r.random() < 0.7 else testo
        if re.fullmatch(r"\d{4}-\d\d-\d\d([T ]\d\d:\d\d(:\d\d(\.\d+)?)?(Z|[+-]\d\d:\d\d)?)?", testo):
            confronta("libreria", "_minuti_in_onda", testo, adesso)
        else:                                            # «12:34:566»: il Python a volte ci legge qualcosa lo stesso
            assert modulo.libreria._minuti_in_onda(testo, adesso) is None
    for testo in ("", "None", "boh", "2023-02-29", "2026-13-01", "2026-00-10", "0000-01-01", "2026-09-21T25:00", "2026-09-21T12:60"):
        assert confronta("libreria", "_minuti_in_onda", testo, adesso) is None


def test_testo_dei_comandi(confronta):
    r = random.Random(21)
    tipi = list(libreria.TIPI_OPZIONE)
    for _ in range(GIRI):
        opzioni = []
        for n in range(r.randrange(4)):
            o = {"nome": f"op{n}", "tipo": r.choice(tipi), "obbligatoria": r.random() < 0.5}
            if r.random() < 0.3:
                o["scelte"] = r.choice([[], [{"nome": "Uno", "valore": 1}, {"nome": "è", "valore": "due"}]])
            if r.random() < 0.3:
                o |= {"minimo": 1, "massimo": r.choice([5, 10.5])}
            opzioni.append(o)
        testi = ["", None, "ciao\nmondo", "3", "-2", "7", "2,5", "2.50", "1e20", "0.00001", "True", "si", "1", "due", "x" * 600, " a\u200b b\u2028c ", "\x07"]
        confronta("libreria", "testo_del_comando", {"nome": "gioca dado", "opzioni": opzioni}, {f"op{n}": r.choice(testi) for n in range(3)})
    lunga = {"nome": "x", "opzioni": [{"nome": f"o{n}", "tipo": "string"} for n in range(9)]}
    confronta("libreria", "testo_del_comando", lunga, {f"o{n}": "y" * 500 for n in range(9)})


def test_ricerca_dei_comandi(confronta):
    r = random.Random(22)
    parole = ["musica", "play", "Però", "dado", "banda", "Ban"]
    for _ in range(GIRI // 4):
        comando = lambda: {"nome": r.choice(parole), "percorso": r.choice(parole), "descrizione": " ".join(r.choices(parole, k=2)),  # noqa: E731
                           "alias": r.choices(parole, k=r.randrange(2)), "opzioni": [{"nome": r.choice(parole)}], **({} if r.random() < 0.3 else {"puoi": r.random() < 0.7})}
        famiglie = [{"nome": f"f{i}", "comandi": [comando() for _ in range(r.randrange(4))]} for i in range(3)]
        confronta("libreria", "cerca_comandi", famiglie, r.choice(["", "PER", " ban  dado", "zzz", "p"]), r.random() < 0.5, r.choices(parole, k=2), r.random() < 0.3)


# ---------------------------------------------------------------- tornei
def _guasta(r: random.Random, dati):
    """Cambia un valore a caso, a qualunque profondità."""
    storti = [None, "", " ", 0, -1, True, 2**53, 1.5, [], {}, "x" * 200, "2026-01-02T03:04:05Z", "2026-01-02", "ieri", [1]]
    if not isinstance(dati, dict | list) or not dati or r.random() < 0.2:
        return r.choice(storti)
    copia = dict(dati) if isinstance(dati, dict) else list(dati)
    chiave = r.choice(list(copia) if isinstance(copia, dict) else range(len(copia)))
    if isinstance(copia, dict) and r.random() < 0.2:
        del copia[chiave]
    else:
        copia[chiave] = _guasta(r, copia[chiave])
    return copia


def test_risposte_del_servizio_sui_tornei(confronta):
    r = random.Random(23)
    dichiarazione = {"versione": "v1.2", "documenti": {"privacy": "Testo", "vuoto": " "}, "partner": ["A", 5, "b" * 70], "giorni": 30}
    torneo = {"id": 7, "nome": "Coppa", "gioco": "CS2", "regole": "Niente trucchi", "match_attivo": {"id": 3}, "dichiarazione": dichiarazione, "ac_richiesto": True,
              "inizio_previsto": "2026-12-26T19:00:00+00:00", "fine_prevista": None, "riavvio_alle": "2026-12-26 18:00", "consenso_entro": "2026-12-26T17:00:00.5Z",
              "consenso": {"anticheat": {"stato": "valido"}}}
    flusso = {"esclusi": [{"torneo": 1, "nome": "Uno", "con_la_squadra": True, "motivo": "-"}, 5], "chiusi": [{"id": 2, "nome": "Due"}], "ora_server": "2026-12-26T19:00:00Z"}
    accettati = 0
    for _ in range(GIRI):
        d, t, f = dichiarazione, torneo, flusso
        for _ in range(r.randrange(3)):
            d, t, f = _guasta(r, d), _guasta(r, t), _guasta(r, f)
        confronta("tornei", "dichiarazione_valida", d)
        accettati += confronta("tornei", "torneo_valido", t) is not None
        confronta("tornei", "flusso_valido", f)
    assert GIRI // 4 < accettati < GIRI
    assert confronta("tornei", "epoca", "2026-12-26T19:00:00Z") == 1_798_311_600.0
    for storto in ("", "boh", None):
        confronta("tornei", "epoca", storto)


def test_pacchetto_del_torneo(confronta):
    r = random.Random(24)
    sha = "a" * 64
    contenuto = {"installa.ps1": sha, "iyac.sys": "b" * 64, "dati/x.txt": sha}
    buono = {"torneo": 7, "file": [{"percorso": "ac/iyac-ac.zip", "sha256": sha, "dimensione": 10, "nome": "iyac-ac.zip"}], "installati": {"iyac.sys": "b" * 64},
             "contenuto": contenuto}
    accettati = 0
    for _ in range(GIRI // 2):
        m = buono
        for _ in range(r.randrange(3)):
            m = _guasta(r, m)
        if isinstance(m, dict) and r.random() < 0.2:
            m = {**m, "contenuto": {**contenuto, r.choice(["../x", "a/b/c/d/e", "a//b", "è", "ok.txt"]): r.choice([sha, "A" * 64])}}
        if "1.5" in json.dumps(m):                       # i numeri con la virgola il Rust non li considera mai firmati
            continue
        try:
            firma = base64.b64encode(CHIAVE.sign(aggiornamenti.canonico(m))).decode()
        except Exception:  # noqa: BLE001 - non si firma: basta una firma qualunque
            firma = "x"
        risposta = {"manifesto": m, "firma": firma, "nonce": "0" * 64}
        if r.random() < 0.1:
            risposta = _guasta(r, risposta)
        esito = nativo.PYTHON["tornei_pacchetto", "_controlla_pacchetto"]
        confronta("tornei_pacchetto", "_controlla_pacchetto", risposta, r.choice([7, 7, 7, 7, 8]), r.choice([PUBBLICA] * 9 + [""]))
        try:
            esito(risposta, 7, PUBBLICA)
            accettati += 1
        except Exception:  # noqa: BLE001, S110 - conta solo i sì
            pass
    assert GIRI // 10 < accettati < GIRI // 2


def test_solo_il_programma_installato(confronta):
    r = random.Random(25)
    si = 0
    for _ in range(GIRI):
        exe = _rovina(r, r"C:\Program Files\iYokai\iYokai.exe", "\\/. ") if r.random() < 0.8 else r.choice([None, "", r"c:/program files//IYOKAI\.\iyokai.EXE", "python.exe"])
        programmi = r.choice([r"C:\Program Files", "C:\\Program Files\\", "D:\\", ""])
        si += confronta("tornei_pacchetto", "_desktop_installato", exe, programmi) is not None
    assert si > 200


def test_punteggi(confronta):
    r = random.Random(26)
    stato = {"provider": {"steamid": "1"}, "player": {"steamid": "1", "team": "CT"},
             "map": {"phase": "gameover", "name": "de_dust2", "team_ct": {"score": 13}, "team_t": {"score": 9}}, "auth": {"token": "x"}}
    visti = set()
    for _ in range(GIRI):
        d = {**stato, "player": {"steamid": "1", "team": r.choice(["CT", "T", "SPEC"])}}
        for _ in range(r.randrange(3)):
            d = _guasta(r, d)
        if isinstance(d, dict) and not any(isinstance(((d.get("map") or {}).get(t) or {}).get("score"), bool) for t in ("team_ct", "team_t") if isinstance(d.get("map"), dict)
                                           and isinstance(d["map"].get(t), dict)):         # `true` non è un punto: il Python lo conta 1
            visti.add((confronta("tornei_punteggio", "estrai_cs2", d) or {}).get("lato"))
        confronta("tornei_punteggio", "punteggio_valido", *(r.choice([0, 13, "13", " 9 ", "x", None, -1, 999, 1000, 2.7, "", [], "2.5"]) for _ in range(2)))
    assert visti == {None, "ct", "t"}
    confronta("tornei_punteggio", "testo_configurazione_gsi", 3000, 'abc"-_\n{è}')


def test_registrazione_cifrata(confronta, modulo, tmp_path):
    r = random.Random(27)
    chiave, python = bytes(range(32)), nativo.PYTHON
    anello = tornei_sessione.CATENA_INIZIALE
    for numero in range(50):
        sha = r.randbytes(32).hex()
        anello = confronta("tornei_sessione", "catena_successiva", r.choice([anello, anello, ""]), numero, sha)
        confronta("tornei_sessione", "firma_catena", chiave, 7, numero, anello)
    origine, dati = tmp_path / "pezzo.ts", r.randbytes(100_000)
    origine.write_bytes(dati)
    for cifra, apre in ((python["tornei_sessione", "cifra_file"], modulo.tornei_sessione.decifra_bytes),
                        (modulo.tornei_sessione.cifra_file, python["tornei_sessione", "decifra_bytes"])):       # ognuno apre ciò che chiude l'altro
        uscita = tmp_path / "pezzo.iys"
        assert cifra(chiave, 7, 3, origine, uscita) == uscita.stat().st_size == len(dati) + 32
        cifrato = uscita.read_bytes()
        assert apre(chiave, 7, 3, cifrato) == dati and origine.exists() and not (tmp_path / "pezzo.tmp").exists()
        rotto = bytearray(cifrato)
        rotto[r.randrange(4, len(rotto))] ^= 1
        for argomenti in ((chiave, 7, 4, cifrato), (chiave, 8, 3, cifrato), (bytes(32), 7, 3, cifrato), (chiave, 7, 3, bytes(rotto)), (chiave, 7, 3, b"IYS1x"), (chiave, 7, 3, b"")):
            assert confronta("tornei_sessione", "decifra_bytes", *argomenti) is None
    with pytest.raises(FileNotFoundError):
        modulo.tornei_sessione.cifra_file(chiave, 7, 3, tmp_path / "manca", tmp_path / "x")


# ---------------------------------------------------------------- processi, tasti, vecchia installazione
def test_riga_di_comando_e_processo_del_gioco(confronta):
    r = random.Random(41)
    for _ in range(GIRI):
        argomenti = [_rovina(r, r.choice(["", "gui", "a b", "C:\\Program Files\\x\\", 'di "lui"', "\\\\"]), '\\" \tabè') for _ in range(r.randrange(5))]
        assert confronta("tornei_elevazione", "riga_di_comando", argomenti) == subprocess.list2cmdline(argomenti)
    nomi = ["cs2.exe", "CS2.EXE", "Counter-Strike 2", "RocketLeague.exe", "League of Legends.exe", "ab.exe", "", "Ünder.exe", "x.exe.exe", "svchost.exe"]
    for _ in range(GIRI):
        processi = [(_rovina(r, r.choice(nomi), "aeE.x 2-") if r.random() < 0.5 else r.choice(nomi), r.randrange(1, 99_999)) for _ in range(r.randrange(8))]
        confronta("tornei_elevazione", "_pid_del_gioco", r.choice(["CS2", "Counter-Strike CS2", "Rocket League", "ab", "", "League", "ünder"]), processi)
    assert confronta("impronta_pc", "_impronta", "9f544063-è") != confronta("impronta_pc", "_impronta", "")


def test_tasti_rapidi(confronta):
    r = random.Random(42)
    pezzi = ["Ctrl", "control", "ALT", "shift", "Meta", "win", "F1", "f12", "F24", "F25", "F0", "F01", "T", "7", "è", "Space", "space", "", " ", "Esc", "FF"]
    valide = 0
    for _ in range(GIRI):
        testo = "+".join(r.choice(["", " "]) + r.choice(pezzi) + r.choice(["", " "]) for _ in range(r.randrange(1, 5)))
        valide += confronta("tasti", "analizza_tasto", testo, r.random() < 0.5) is not None
    assert valide > 100 and confronta("tasti", "analizza_tasto", None) is None
    assert confronta("tasti", "analizza_tasto", "Ctrl+Alt+T") == (3, ord("T")) and confronta("tasti", "analizza_tasto", "F9", True) == (0, 0x78)


def test_si_toglie_solo_la_vecchia_installazione(modulo, tmp_path):
    for versione in ("python", "rust"):
        def f(nome, versione=versione):
            return nativo.PYTHON["vecchia_installazione", nome] if versione == "python" else getattr(modulo.vecchia_installazione, nome)

        base, fuori = tmp_path / versione, tmp_path / f"{versione}-fuori"
        (base / "sotto" / "vuota").mkdir(parents=True)
        (fuori / "dentro").mkdir(parents=True)
        (fuori / "dentro" / "resta.txt").write_text("x")
        assert not f("e_la_vecchia_di_iyokai")(base) and not f("e_la_vecchia_di_iyokai")(tmp_path / "manca")
        for nome in ("iYokai.exe", "sotto/sola_lettura.txt", "unins000.exe"):
            assert not f("e_la_vecchia_di_iyokai")(base)
            (base / nome).write_text("x")
        os.chmod(base / "sotto" / "sola_lettura.txt", 0o400)
        assert f("e_la_vecchia_di_iyokai")(base) and not f("e_collegamento")(base) and f("e_collegamento")(tmp_path / "manca")
        if os.name != "nt":                      # su Windows i collegamenti li prova `test_desktop_nativo_windows.py`
            (base / "a_cartella").symlink_to(fuori / "dentro")
            (base / "sotto" / "a_file").symlink_to(fuori / "dentro" / "resta.txt")
            (tmp_path / f"{versione}-link").symlink_to(base)
            assert f("e_collegamento")(base / "a_cartella") and not f("e_la_vecchia_di_iyokai")(tmp_path / f"{versione}-link")
        f("togli_albero")(base)
        assert not base.exists() and (fuori / "dentro" / "resta.txt").read_text() == "x"
