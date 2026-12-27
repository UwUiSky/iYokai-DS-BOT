"""
desktop/prova_finestra/misura.py
================================
Misura su Windows i prototipi della finestra e il programma di oggi: tempo fino alla prima pagina dipinta, memoria, processi,
processore a riposo, finestra nella barra, lettore video, peso e che cosa vede un lettore di schermo (UI Automation).
Uso: python misura.py uscita.json nome=eseguibile|titolo|argomenti …
Funzioni coperte: D237 (#189)
"""

import ctypes
import http.server
import json
import lzma
import statistics
import subprocess
import sys
import threading
import time
from pathlib import Path

import psutil
from PIL import ImageGrab

U = ctypes.windll.user32
GIRI = 6
CINABRI = ((0xC2, 0x4A, 0x3A), (0xB0, 0x3F, 0x30))  # tema scuro e chiaro


def finestra(titolo: str) -> int:
    h = U.FindWindowW(None, titolo)
    return h if h and U.IsWindowVisible(h) else 0


def riquadro(h: int) -> tuple[int, int, int, int]:
    r = (ctypes.c_long * 4)()
    U.GetWindowRect(h, r)
    return tuple(r)


def dipinta(h: int) -> bool:
    """La pagina è sullo schermo quando si vede il cinabro (la voce scelta o il pulsante principale)."""
    x0, y0, x1, y1 = riquadro(h)
    if x1 - x0 < 200:
        return False
    foto = ImageGrab.grab((max(x0, 0), max(y0, 0), x1, y1)).convert("RGB")
    foto = foto.resize((foto.width // 4, foto.height // 4), 0)
    return sum(1 for p in foto.getdata() if any(all(abs(a - b) < 14 for a, b in zip(p, c, strict=True)) for c in CINABRI)) > 60


def famiglia(p: psutil.Popen) -> list[psutil.Process]:
    return [p, *p.children(recursive=True)]


def misura(p) -> dict:
    """Memoria solo sua (USS) di tutti i processi, e quanto processore usano in 8 secondi."""
    tutti = famiglia(p)
    prima = sum(sum(q.cpu_times()[:2]) for q in tutti)
    time.sleep(8)
    dopo = sum(sum(q.cpu_times()[:2]) for q in tutti if q.is_running())
    return {
        "mb": round(sum(q.memory_full_info().uss for q in tutti if q.is_running()) / 2**20, 1),
        "processi": len(tutti),
        "cpu_percento_di_un_core": round((dopo - prima) / 8 * 100, 2),
    }


def scorri(p, h: int) -> dict:
    """La rotella sull'elenco, 60 scatti al secondo per 5 secondi: quanto processore costa."""
    x0, y0, x1, y1 = riquadro(h)
    U.SetForegroundWindow(h)
    U.SetCursorPos((x0 + x1) // 2, (y0 + y1) // 2)
    tutti = famiglia(p)
    prima, t0 = sum(sum(q.cpu_times()[:2]) for q in tutti), time.time()
    for i in range(300):
        U.mouse_event(0x0800, 0, 0, ctypes.c_uint32(-120 if i % 100 < 50 else 120), 0)
        time.sleep(max(0, t0 + (i + 1) / 60 - time.time()))
    return {"cpu_percento_di_un_core": round((sum(sum(q.cpu_times()[:2]) for q in tutti) - prima) / (time.time() - t0) * 100, 1)}


def ferma(p) -> None:
    for q in reversed(famiglia(p)):
        try:
            q.kill()
        except psutil.NoSuchProcess:
            pass
    psutil.wait_procs([p], timeout=10)
    time.sleep(1)


def avvia(exe: str, titolo: str, argomenti: list[str]) -> tuple[psutil.Popen, int, float]:
    t0 = time.perf_counter()
    p = psutil.Popen([exe, *argomenti], cwd=str(Path(exe).parent), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    while time.perf_counter() - t0 < 60:
        h = finestra(titolo)
        if h and dipinta(h):
            return p, h, time.perf_counter() - t0
        time.sleep(0.005)
    ImageGrab.grab().save("misure/fermo.png")
    ferma(p)
    raise TimeoutError(f"{exe}: la finestra «{titolo}» non si è vista in 60 secondi")


def letto_ad_alta_voce(h: int) -> dict:
    """Ruoli e nomi che un lettore di schermo trova nella finestra."""
    import uiautomation as uia

    ruoli: dict[str, int] = {}
    esempi: dict[str, str] = {}
    for c, _ in uia.WalkControl(uia.ControlFromHandle(h), maxDepth=40):
        ruoli[c.ControlTypeName] = ruoli.get(c.ControlTypeName, 0) + 1
        if c.Name and c.ControlTypeName not in esempi:
            esempi[c.ControlTypeName] = c.Name[:80]
    return {"ruoli": ruoli, "esempi": esempi}


def peso(exe: str) -> dict:
    cartella = Path(exe).parent
    e_nostro = (cartella / "_internal").exists() or any(cartella.glob("*.dll"))
    file = [f for f in cartella.rglob("*") if f.is_file() and "ffmpeg" not in f.parts] if e_nostro else [Path(exe)]
    dati = b"".join(f.read_bytes() for f in file)
    return {"mb": round(len(dati) / 2**20, 1), "mb_compresso": round(len(lzma.compress(dati, preset=1)) / 2**20, 1), "file": len(file)}


class Pagina(http.server.BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"<body style='margin:0;background:#C24A3A;color:#fff;font:40px sans-serif'>Lettore</body>")

    def log_message(self, *a):
        pass


def prova(nome: str, exe: str, titolo: str, argomenti: list[str], lettore: str | None) -> dict:
    esito = {"peso": peso(exe)}
    tempi = []
    for giro in range(GIRI):
        p, h, t = avvia(exe, titolo, argomenti)
        tempi.append(round(t * 1000))
        if giro < GIRI - 1:
            ferma(p)
    esito["avvio_ms"] = {"primo": tempi[0], "mediana_dopo": round(statistics.median(tempi[1:])), "tutti": tempi}
    time.sleep(6)
    esito["aperta"] = misura(p)
    ImageGrab.grab(riquadro(h)).save(f"misure/{nome}.png")
    try:
        esito["lettore_di_schermo"] = letto_ad_alta_voce(h)
    except Exception as e:  # la misura continua: si scrive perché manca
        esito["lettore_di_schermo"] = repr(e)
    esito["scorrendo"] = scorri(p, h)
    ImageGrab.grab(riquadro(h)).save(f"misure/{nome}_scorso.png")
    U.PostMessageW(h, 0x10, 0, 0)  # WM_CLOSE: va nella barra
    time.sleep(8)
    esito["nella_barra"] = misura(p) | {"finestra_nascosta": not finestra(titolo)} if p.is_running() else "si è chiuso"
    ferma(p)
    if lettore:
        p, _, _ = avvia(exe, titolo, [*argomenti, "--lettore", f"http://127.0.0.1:{PORTA}/"])
        fine = time.time() + 25
        while time.time() < fine and not ((h := finestra(lettore)) and dipinta(h)):
            time.sleep(0.2)
        time.sleep(8)  # i processi di WebView2 nascono dopo la finestra
        h = finestra(lettore)
        esito["con_il_lettore"] = misura(p) | {"video_visibile": bool(h and dipinta(h))}
        if h:
            ImageGrab.grab(riquadro(h)).save(f"misure/{nome}_lettore.png")
        ferma(p)
    return esito


if __name__ == "__main__":
    U.SetProcessDPIAware()
    Path("misure").mkdir(exist_ok=True)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Pagina)
    PORTA = server.server_port
    threading.Thread(target=server.serve_forever, daemon=True).start()
    esiti = {}
    for voce in sys.argv[2:]:
        nome, resto = voce.split("=", 1)
        exe, titolo, argomenti, lettore = (resto + "|||").split("|")[:4]
        try:
            esiti[nome] = prova(nome, exe, titolo, argomenti.split(), lettore or None)
        except (OSError, psutil.Error) as e:  # TimeoutError compreso: gli altri si misurano lo stesso
            esiti[nome] = repr(e)
        print(nome, json.dumps(esiti[nome], ensure_ascii=False), flush=True)
        Path(sys.argv[1]).write_text(json.dumps(esiti, ensure_ascii=False, indent=1), encoding="utf-8")
