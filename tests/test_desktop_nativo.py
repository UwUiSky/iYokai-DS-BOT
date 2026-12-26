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
import shutil
import string
import subprocess
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from desktop.iyokai_desktop import ac_input, ac_overlay, ac_schermi, aggiornamenti, cartella_sicura, integrita, nativo  # noqa: F401

RUST = Path(__file__).resolve().parents[1] / "desktop" / "rust"
GIRI = 4000
CHIAVE = Ed25519PrivateKey.from_private_bytes(b"\x07" * 32)
PUBBLICA = base64.b64encode(CHIAVE.public_key().public_bytes_raw()).decode()


@pytest.fixture(scope="module")
def modulo(tmp_path_factory):
    if shutil.which("cargo") is None:
        if os.environ.get("CI"):
            pytest.fail("cargo non installato")
        pytest.skip("cargo non installato")
    subprocess.run(["cargo", "build", "--release", "--locked", "-p", "iyokai-modulo"], cwd=RUST, check=True, timeout=600)
    nome = "iyokai_nativo.dll" if os.name == "nt" else "libiyokai_nativo.so"
    copia = tmp_path_factory.mktemp("nativo") / ("iyokai_nativo.pyd" if os.name == "nt" else "iyokai_nativo.abi3.so")
    shutil.copyfile(RUST / "target" / "release" / nome, copia)
    spec = importlib.util.spec_from_file_location("iyokai_nativo", copia)
    caricato = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(caricato)
    return caricato


@pytest.fixture
def confronta(modulo):
    """`confronta(file, funzione, *argomenti)`: lo stesso valore, o lo stesso rifiuto. Torna il valore (None se rifiutato)."""

    def prova(funzione, argomenti):
        try:
            return "valore", funzione(*argomenti)
        except Exception as e:  # noqa: BLE001 - il rifiuto fa parte del risultato
            return "rifiuto", str(e)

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
    assert in_rust == set(nativo.PYTHON)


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
