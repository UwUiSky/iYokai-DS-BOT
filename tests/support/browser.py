"""
tests/support/browser.py
========================
Un Chromium vero, senza finestra, guidato con il suo protocollo (CDP) e solo aiohttp: nessuna libreria in più.
`trova()` dice dov'è il browser (o None: il test si salta, tranne nella CI).
"""

import asyncio
import json
import os
import re
import shutil

import aiohttp

_NOMI = ("google-chrome-stable", "google-chrome", "chromium", "chromium-browser")


def trova() -> str | None:
    fisso = os.environ.get("BROWSER_PROVE", "/opt/pw-browsers/chromium")
    return fisso if os.path.exists(fisso) else next((p for n in _NOMI if (p := shutil.which(n))), None)


class Browser:
    """Una sola scheda. `guai` raccoglie ciò che un utente vedrebbe rotto: errori, CSP violata, file mancanti."""

    def __init__(self, eseguibile: str, cartella) -> None:
        self._eseguibile, self._cartella = eseguibile, cartella
        self._numero = 0
        self._attese: dict[int, asyncio.Future] = {}
        self._caricata = asyncio.Event()
        self.guai: list[str] = []

    async def __aenter__(self):
        self._processo = await asyncio.create_subprocess_exec(
            self._eseguibile, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-first-run", "--disable-dev-shm-usage",
            "--no-proxy-server", "--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1",  # mai in rete
            "--remote-debugging-port=0", f"--user-data-dir={self._cartella}", "about:blank",
            stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE,
        )
        async with asyncio.timeout(30):
            while True:
                riga = (await self._processo.stderr.readline()).decode()
                assert riga or self._processo.returncode is None, "il browser non è partito"
                if trovato := re.search(r"ws://127\.0\.0\.1:(\d+)/", riga):
                    break
        self._svuota = asyncio.create_task(self._processo.stderr.read())
        self._sessione = aiohttp.ClientSession()
        async with self._sessione.get(f"http://127.0.0.1:{trovato[1]}/json/list") as r:
            pagina = next(p for p in await r.json(content_type=None) if p["type"] == "page")
        self._ws = await self._sessione.ws_connect(pagina["webSocketDebuggerUrl"], max_msg_size=0)
        self._ascolto = asyncio.create_task(self._leggi())
        for dominio in ("Page", "Runtime", "Log", "Network"):
            await self.chiedi(f"{dominio}.enable")
        return self

    async def __aexit__(self, *_):
        self._ascolto.cancel()
        await self._ws.close()
        await self._sessione.close()
        self._processo.terminate()
        await self._processo.wait()
        await self._svuota

    async def _leggi(self) -> None:
        async for messaggio in self._ws:
            dati = json.loads(messaggio.data)
            if "id" in dati:
                self._attese.pop(dati["id"]).set_result(dati)
                continue
            metodo, p = dati["method"], dati["params"]
            if metodo == "Page.loadEventFired":
                self._caricata.set()
            elif metodo == "Page.javascriptDialogOpening":
                self.guai.append("finestra aperta da uno script")
                asyncio.ensure_future(self.chiedi("Page.handleJavaScriptDialog", accept=False))
            elif metodo == "Runtime.exceptionThrown":
                self.guai.append(p["exceptionDetails"].get("exception", {}).get("description", "errore di uno script"))
            elif metodo == "Log.entryAdded" and p["entry"]["level"] in ("error", "warning"):
                self.guai.append(f"{p['entry']['text']} {p['entry'].get('url', '')}")

    async def chiedi(self, metodo: str, **parametri) -> dict:
        self._numero += 1
        attesa = self._attese[self._numero] = asyncio.get_running_loop().create_future()
        await self._ws.send_json({"id": self._numero, "method": metodo, "params": parametri})
        risposta = await asyncio.wait_for(attesa, 20)
        assert "error" not in risposta, (metodo, risposta["error"])
        return risposta["result"]

    async def schermo(self, larghezza: int, altezza: int = 800) -> None:
        await self.chiedi("Emulation.setDeviceMetricsOverride", width=larghezza, height=altezza, deviceScaleFactor=1, mobile=larghezza < 600)

    async def _dopo_il_caricamento(self, azione) -> None:
        self._caricata.clear()
        await azione
        await asyncio.wait_for(self._caricata.wait(), 20)

    async def apri(self, indirizzo: str) -> None:
        await self._dopo_il_caricamento(self.chiedi("Page.navigate", url=indirizzo))

    async def js(self, codice: str):
        """Il valore di un'espressione, letta da fuori: non passa dalla CSP della pagina."""
        r = await self.chiedi("Runtime.evaluate", expression=codice, returnByValue=True, awaitPromise=True)
        assert "exceptionDetails" not in r, r["exceptionDetails"]
        return r["result"].get("value")

    async def invia_modulo(self, selettore: str) -> None:
        """Invia il modulo come un clic vero (Origin, cookie e campi li mette il browser)."""
        await self._dopo_il_caricamento(self.js(f"void document.querySelector({json.dumps(selettore)}).requestSubmit()"))
