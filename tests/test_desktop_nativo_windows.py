"""
tests/test_desktop_nativo_windows.py
====================================
Le chiamate a Windows di iYokai Desktop in Rust (`desktop/rust/windows`) danno le stesse risposte di quelle in Python, sullo stesso PC.
Solo su Windows: nella CI le lancia `desktop-windows.yml`. Il modulo già compilato si indica con `IYOKAI_NATIVO`.
Funzioni coperte: D237 (#189)
"""

from __future__ import annotations

import ctypes
import hashlib
import os
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

import pytest

if sys.platform != "win32":
    pytest.skip("solo Windows", allow_module_level=True)

from desktop.iyokai_desktop import (
    ac_input, ac_pipe_win, ac_schermi, aggiornamenti, cartella_sicura, clip_windows, impronta_pc, nativo, registro, tornei_elevazione,
    vecchia_installazione,
)
from desktop.iyokai_desktop.ac_avvio import ErroreAc
from desktop.iyokai_desktop.gui import incolla
from tests.test_desktop_nativo import modulo  # noqa: F401 - fixture

RADICE = Path(__file__).resolve().parents[1]
UTENTE_FINTO = "S-1-5-21-1111111111-2222222222-3333333333-1001"


@pytest.fixture
def api(modulo):  # noqa: F811
    """Le due versioni delle chiamate sulle cartelle: (Python, Rust)."""
    return nativo.PYTHON["cartella_sicura", "ApiWindows"](), modulo.cartella_sicura.ApiWindows()


def _stesso_rifiuto(due, nome: str, *argomenti) -> None:
    for a in due:
        with pytest.raises(Exception):  # noqa: B017 - conta che nessuna delle due dia una risposta
            getattr(a, nome)(*argomenti)


def test_cartelle_e_utente(api):
    python, rust = api
    for nome in ("programdata", "programmi", "system32", "sid_processo", "sid_interattivo"):
        assert getattr(rust, nome)() == getattr(python, nome)(), nome
    assert rust.sid_processo().startswith("S-1-5-")


def test_permessi_di_file_e_cartelle(api, tmp_path):
    python, rust = api
    (tmp_path / "file.txt").write_bytes(b"x")
    for p in (tmp_path, tmp_path / "file.txt", python.system32(), python.programdata(), Path(sys.executable)):
        assert rust.leggi_sddl(p) == python.leggi_sddl(p), p
    _stesso_rifiuto(api, "leggi_sddl", tmp_path / "manca")


@pytest.mark.parametrize("sddl", [cartella_sicura.SDDL_SICURO, cartella_sicura.sddl_rapporti(UTENTE_FINTO)])
def test_la_cartella_nasce_con_i_suoi_permessi(api, tmp_path, sddl):
    letti = []
    for i, a in enumerate(api):
        try:
            a.crea(tmp_path / str(i), sddl)
        except Exception as e:  # noqa: BLE001 - senza diritti di amministratore Windows rifiuta il proprietario
            letti.append(type(e).__name__ and "rifiutata")
            continue
        with pytest.raises(FileExistsError):
            a.crea(tmp_path / str(i), sddl)
        letti.append([b.leggi_sddl(tmp_path / str(i)) for b in api])
    assert letti[0] == letti[1]
    if nativo.PYTHON["tornei_elevazione", "_amministratore"]():
        assert letti[0][0] == letti[0][1] != "rifiutata"
    _stesso_rifiuto(api, "crea", tmp_path / "x", "non vale")
    assert not (tmp_path / "x").exists()


def test_file_letti_senza_seguire_i_collegamenti(api, tmp_path):
    vero, vuoto, collegamento = tmp_path / "a è.bin", tmp_path / "vuoto", tmp_path / "link"
    vero.write_bytes(bytes(range(256)) * 300)
    vuoto.write_bytes(b"")
    for a in api:
        assert a.leggi_file(vero, 76_800) == vero.read_bytes() and a.leggi_file(vuoto, 0) == b""
        with a.apri_file(vero) as f:
            assert f.read(10) == vero.read_bytes()[:10] and f.seek(0) == 0
            with pytest.raises(OSError):
                vero.write_bytes(b"scambiato")   # aperto: nessuno ci scrive
        with a.apri_bloccato(vero):
            with pytest.raises(OSError):
                vero.unlink()                    # e così nemmeno si cancella
    for p, tetto in ((vero, 76_799), (tmp_path, 10), (tmp_path / "manca", 10)):
        _stesso_rifiuto(api, "leggi_file", p, tetto)
    try:
        collegamento.symlink_to(vero)
    except OSError:
        return                                   # Windows lo permette solo a certi utenti
    for nome, *resto in (("leggi_file", 100_000), ("apri_file",), ("apri_bloccato",), ("leggi_sddl",)):
        _stesso_rifiuto(api, nome, collegamento, *resto)


def test_una_giunzione_si_toglie_senza_toccare_cio_a_cui_punta(modulo, api, tmp_path):  # noqa: F811
    fuori = tmp_path / "fuori"
    fuori.mkdir()
    (fuori / "importante.txt").write_text("resta")
    for i, togli in enumerate((nativo.PYTHON["vecchia_installazione", "togli_albero"], modulo.vecchia_installazione.togli_albero)):
        albero = tmp_path / f"albero{i}"
        (albero / "sotto" / "sotto2").mkdir(parents=True)
        (albero / "sotto" / "sola_lettura.txt").write_text("x")
        os.chmod(albero / "sotto" / "sola_lettura.txt", 0o400)
        giunzione = albero / "giunzione"
        subprocess.run(["cmd", "/c", "mklink", "/J", str(giunzione), str(fuori)], capture_output=True, timeout=30, check=False)
        if giunzione.exists():
            for f in (nativo.PYTHON["vecchia_installazione", "e_collegamento"], modulo.vecchia_installazione.e_collegamento):
                assert f(giunzione) and not f(albero) and f(albero / "manca")
            _stesso_rifiuto(api, "leggi_sddl", giunzione)
        togli(albero)
        assert not albero.exists() and (fuori / "importante.txt").read_text() == "resta"


# ---------------------------------------------------------------- registro, processi, impronta
def test_avvio_con_windows_e_identificativo(modulo, monkeypatch):  # noqa: F811
    python, rust = nativo.PYTHON["registro", "Registro"](), modulo.registro.Registro()
    prima = python.leggi_run()
    try:
        for scrive, legge in ((python, rust), (rust, python)):
            scrive.togli_run()
            scrive.togli_run()                   # già spento: nessun errore
            assert scrive.leggi_run() is None and legge.leggi_run() is None
            scrive.scrivi_run('"C:\\Program Files\\iYokai è\\iYokai.exe" gui --nascosto')
            assert legge.leggi_run() == scrive.leggi_run() == '"C:\\Program Files\\iYokai è\\iYokai.exe" gui --nascosto'
            legge.togli_disinstallazione()       # non c'è: nessun errore
    finally:
        python.scrivi_run(prima) if prima else python.togli_run()
    assert rust.identificativo_pc() == python.identificativo_pc()
    assert modulo.impronta_pc._identificativo() == nativo.PYTHON["impronta_pc", "_identificativo"]()
    assert len(impronta_pc.impronta_pc()) == 64


def test_disinstallazione_della_vecchia(modulo):  # noqa: F811
    import winreg

    for r in (nativo.PYTHON["registro", "Registro"](), modulo.registro.Registro()):
        winreg.CreateKey(winreg.HKEY_CURRENT_USER, registro.CHIAVE_DISINSTALLA).Close()
        r.togli_disinstallazione()
        with pytest.raises(FileNotFoundError):
            winreg.OpenKey(winreg.HKEY_CURRENT_USER, registro.CHIAVE_DISINSTALLA)


def test_processi_e_amministratore(modulo):  # noqa: F811
    rust = modulo.tornei_elevazione
    assert rust._amministratore() == nativo.PYTHON["tornei_elevazione", "_amministratore"]()
    mio = (Path(sys.executable).name.lower(), os.getpid())
    in_rust = {(n.lower(), p) for n, p in rust._processi()}
    assert mio in in_rust
    in_python = {(n.lower(), p) for n, p in nativo.PYTHON["tornei_elevazione", "_processi"]()}
    if in_python:                                # Wine non ha tasklist
        assert mio in in_python and len(in_python & in_rust) > len(in_python) * 0.8
    assert callable(rust.esegui_da_amministratore) and tornei_elevazione.e_windows()


def test_programma_in_primo_piano(modulo):  # noqa: F811
    due = nativo.PYTHON["clip_windows", "_Api"](), modulo.clip_windows._Api()
    for a in due:
        assert a.nome_del_processo(os.getpid()).lower().endswith(Path(sys.executable).name.lower()) and a.nome_del_processo(0) is None
    assert clip_windows.gioco_a_schermo_intero(due[0], True) == clip_windows.gioco_a_schermo_intero(due[1], True)
    assert clip_windows.processo_in_primo_piano(due[0], True) == clip_windows.processo_in_primo_piano(due[1], True)


def test_firma_authenticode(modulo, tmp_path):  # noqa: F811
    finto = tmp_path / "finto.exe"
    finto.write_bytes(b"MZ" + bytes(500))
    rust = modulo.aggiornamenti.firma_authenticode_valida
    assert not rust(finto) and not rust(tmp_path / "manca.exe")
    if not (cartella_sicura.ApiWindows().system32() / "WindowsPowerShell" / "v1.0" / "powershell.exe").exists() or os.environ.get("WINEPREFIX"):
        return                                   # Wine non ha PowerShell né le autorità di Microsoft
    python = nativo.PYTHON["aggiornamenti", "firma_authenticode_valida"]
    vero = tmp_path / "vero.exe"
    vero.write_bytes(Path(sys.executable).read_bytes())
    assert rust(vero) == python(vero)
    if rust(vero):
        rotto = bytearray(vero.read_bytes())
        rotto[len(rotto) // 2] ^= 1
        vero.write_bytes(rotto)
        assert rust(vero) is python(vero) is False


# ---------------------------------------------------------------- finestre, schermi, mouse
class _Finestra:
    """Una finestra vera, con i suoi messaggi serviti da un filo a parte: esclusa dalla cattura, trasparente e sopra le altre."""

    def __init__(self, stile_ex: int, affinita: int, misure: tuple[int, int, int, int]) -> None:
        self._dati, self.hwnd, self._pronta = (stile_ex, affinita, misure), 0, threading.Event()
        self._filo = threading.Thread(target=self._vivi, daemon=True)
        self._filo.start()
        assert self._pronta.wait(20) and self.hwnd

    def _vivi(self) -> None:
        from ctypes import wintypes as w

        u = ctypes.WinDLL("user32")
        u.CreateWindowExW.restype = w.HWND
        u.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, *[ctypes.c_int] * 4, w.HWND, w.HMENU, w.HINSTANCE, ctypes.c_void_p]
        stile_ex, affinita, (x, y, larga, alta) = self._dati
        self.hwnd = u.CreateWindowExW(stile_ex, "Static", "prova", 0x90000000, x, y, larga, alta, None, None, None, None)   # WS_POPUP | WS_VISIBLE
        if stile_ex & 0x80000:
            u.SetLayeredWindowAttributes(w.HWND(self.hwnd), 0, 128, 2)
        u.SetWindowDisplayAffinity(w.HWND(self.hwnd), affinita)
        self._pronta.set()
        messaggio = w.MSG()
        while u.GetMessageW(ctypes.byref(messaggio), None, 0, 0) > 0:
            u.TranslateMessage(ctypes.byref(messaggio))
            u.DispatchMessageW(ctypes.byref(messaggio))


@pytest.mark.parametrize("cattura", [False, True])
def test_inventario_delle_finestre(modulo, monkeypatch, tmp_path, cattura):  # noqa: F811
    monkeypatch.setenv("APPDATA", str(tmp_path))
    (tmp_path / "discord").mkdir()
    (tmp_path / "discord" / "settings.json").write_text('{"overlay_attivo": true}')
    dati = (RADICE / "ac_driver" / "servizio" / "dati" / "overlay_noti.txt").read_text(encoding="utf-8")
    altro = subprocess.Popen([sys.executable, "-c", _ALTRO_PROGRAMMA], stdout=subprocess.PIPE, cwd=RADICE)
    try:
        assert altro.stdout.readline().strip() == b"pronta"
        for pid in (0, 4, os.getpid()):
            python = nativo.PYTHON["ac_overlay", "_giro"](pid, cattura, dati)
            assert modulo.ac_overlay._giro(pid, cattura, dati) == python
        nome = Path(sys.executable).name.lower().encode()
        assert python[12] >= 1 and nome in python, "la finestra di prova si deve vedere"
    finally:
        altro.kill()
        altro.wait(30)


# Un altro programma con una finestra trasparente e sopra le altre: quelle del proprio processo non si guardano.
_ALTRO_PROGRAMMA = """
import time
from tests.test_desktop_nativo_windows import _Finestra
f = _Finestra(0x80000 | 0x20 | 0x8, 0x1, (0, 0, 4000, 3000))
print("pronta", flush=True)
time.sleep(60)
"""


def test_schermi(modulo):  # noqa: F811
    assert modulo.ac_schermi.collegati() == nativo.PYTHON["ac_schermi", "collegati"]()
    assert modulo.ac_schermi.raccogli() == nativo.PYTHON["ac_schermi", "raccogli"]()


def _muovi(fermati: threading.Event) -> None:
    """Il mouse mosso da un programma: senza dispositivo."""
    while not fermati.is_set():
        ctypes.windll.user32.mouse_event(0x1, 3, 2, 0, 0)
        time.sleep(0.005)


def test_giro_del_mouse(modulo):  # noqa: F811
    fermati = threading.Event()
    filo = threading.Thread(target=_muovi, args=(fermati,), daemon=True)
    filo.start()
    try:
        python, rust = nativo.PYTHON["ac_input", "raccogli"](700), modulo.ac_input.raccogli(700)
    finally:
        fermati.set()
        filo.join(10)
    assert len(python) == len(rust) == ac_input.DIMENSIONE and python[:12] == rust[:12]
    voci = [ac_input._TESTA.unpack_from(b)[3] for b in (python, rust)]
    assert voci[0] == voci[1]
    if voci[0]:                                  # i tempi cambiano a ogni giro: chi è il dispositivo, no
        prime = [ac_input._STAT.unpack_from(b, ac_input._TESTA.size) for b in (python, rust)]
        assert prime[0][:4] == prime[1][:4] and min(p[4] for p in prime) > 20


# ---------------------------------------------------------------- la pipe del servizio
class _ServerPipe:
    """Una pipe a messaggi che risponde una volta: `risposta(richiesta)`."""

    def __init__(self, risposta) -> None:
        from ctypes import wintypes as w

        self.nome, k = rf"\\.\pipe\iyokai-prova-{uuid.uuid4().hex}", ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateNamedPipeW.restype = w.HANDLE
        k.CreateNamedPipeW.argtypes = [w.LPCWSTR, *[w.DWORD] * 6, ctypes.c_void_p]
        for f in (k.ConnectNamedPipe, k.ReadFile, k.WriteFile, k.FlushFileBuffers, k.CloseHandle):
            f.argtypes = {"ConnectNamedPipe": [w.HANDLE, ctypes.c_void_p], "FlushFileBuffers": [w.HANDLE], "CloseHandle": [w.HANDLE]}.get(
                f.__name__, [w.HANDLE, ctypes.c_void_p, w.DWORD, ctypes.POINTER(w.DWORD), ctypes.c_void_p])
        # duplex; a messaggi in scrittura e lettura; una sola istanza
        self.h = k.CreateNamedPipeW(self.nome, 0x3, 0x4 | 0x2, 1, 1 << 20, 1 << 20, 0, None)
        assert self.h not in (None, ctypes.c_void_p(-1).value)

        def servi() -> None:
            k.ConnectNamedPipe(self.h, None)
            buf, n = ctypes.create_string_buffer(1 << 16), w.DWORD(0)
            if k.ReadFile(self.h, buf, 1 << 16, ctypes.byref(n), None):
                dati = risposta(buf.raw[: n.value])
                k.WriteFile(self.h, dati, len(dati), ctypes.byref(n), None)
                k.FlushFileBuffers(self.h)
            k.CloseHandle(self.h)

        self.filo = threading.Thread(target=servi, daemon=True)
        self.filo.start()


@pytest.fixture
def due_pipe(modulo):  # noqa: F811
    return nativo.PYTHON["ac_pipe_win", "apri"], modulo.ac_pipe_win.apri


def test_si_parla_solo_col_servizio_vero(due_pipe):
    for apri in due_pipe:
        server = _ServerPipe(lambda r: r)
        with pytest.raises(OSError):             # qui il servizio iYokai AC non c'è: chi ascolta è un finto
            apri(server.nome, "r+b")
        server.filo.join(10)
        with pytest.raises(OSError):
            apri(r"\\.\pipe\iyokai-non-esiste", "r+b")


@pytest.mark.parametrize("quanti", [1, 65_536, 65_537, 300_000])
def test_messaggi_lunghi(modulo, quanti):  # noqa: F811
    risposta = bytes(i * 7 % 251 for i in range(quanti))
    for prova in (_in_python, lambda *a: _in_rust(modulo, *a)):
        for massimo in (400_000, 70_000):
            server = _ServerPipe(lambda r: r + risposta)
            assert prova(server.nome, b"ciao", massimo) == (b"ciao" + risposta)[:massimo]
            server.filo.join(10)


def _in_python(nome: str, richiesta: bytes, massimo: int) -> bytes:
    w = ac_pipe_win.Win32()
    h = w.apri(nome)
    try:
        assert w.pid_server(h) == os.getpid()
        w.modo_messaggio(h)
        w.scrivi(h, richiesta)
        return w.leggi(h, massimo)
    finally:
        w.chiudi(h)


def _in_rust(modulo, nome: str, richiesta: bytes, massimo: int) -> bytes:  # noqa: F811
    pipe = modulo.ac_pipe_win._apri_da_me(nome)
    assert pipe.write(richiesta) == len(richiesta)
    letti = pipe.read(massimo)
    pipe.close()
    with pytest.raises(OSError):
        pipe.write(b"chiusa")
    return letti


def test_gli_agganci_sono_quelli_in_rust(tmp_path):
    """Con il modulo accanto al programma, su Windows si usa davvero il Rust, e i rifiuti restano quelli che la finestra traduce."""
    if nativo.MODULO is None:
        pytest.skip("modulo non installato accanto al programma")
    for f in (aggiornamenti.firma_authenticode_valida, ac_schermi.raccogli, ac_input.raccogli, vecchia_installazione.togli_albero, ac_pipe_win.apri):
        assert type(f).__name__ == "builtin_function_or_method"
    api = cartella_sicura.ApiWindows()
    with pytest.raises(ErroreAc) as rifiuto:
        api.leggi_sddl(tmp_path / "manca")
    assert rifiuto.value.codice == "cartella_non_sicura" and cartella_sicura.percorso_shutdown().lower().endswith("system32\\shutdown.exe")
    (tmp_path / "setup.exe").write_bytes(b"MZ")
    sha = hashlib.sha256(b"MZ").hexdigest()
    with aggiornamenti.tieni_bloccato(tmp_path / "setup.exe", sha) as f:
        assert f.read() == b"MZ"
        with pytest.raises(OSError):
            (tmp_path / "setup.exe").unlink()
    with pytest.raises(aggiornamenti.ErroreAggiornamento, match="installatore_modificato"), aggiornamenti.tieni_bloccato(tmp_path / "setup.exe", "0" * 64):
        pass
    assert incolla.ApiWindows().finestre_discord() == [] and clip_windows.finestra_in_primo_piano(e_win=True) != 0
