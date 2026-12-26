"""
desktop/iyokai_desktop/tornei_punteggio.py
==========================================
Il punteggio di fine partita (D166). Fonte ufficiale: lo stato che il gioco stesso manda (es. Game State Integration di CS2) a
un ricevitore locale su 127.0.0.1, con un token segreto scelto dal programma e scritto nel file di configurazione del gioco
(lo mette il giocatore). Mai la memoria del gioco, mai file del gioco letti di nascosto. Senza fonte ufficiale: punteggio e
l'indirizzo di una schermata (allegato di Discord) scritti dal capitano, poi conferma dell'avversario (lo fa il servizio).
Funzioni coperte: SPEC D.19
Dipende da: clip.py, nativo.py
"""

from __future__ import annotations

import hmac
import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import nativo
from .clip import ErroreClip

MAX_CORPO = 256 * 1024
ATTESA_S = 5
MAX_CONNESSIONI = 8
PUNTEGGIO_MASSIMO = 999
FONTI = ("cs2_gsi",)  # i nomi delle fonti ufficiali che il servizio conosce


def token_nuovo() -> str:
    return secrets.token_urlsafe(24)


def testo_configurazione_gsi(porta: int, token: str) -> str:
    """Il file `gamestate_integration_iyokai.cfg` da mettere nella cartella cfg del gioco (lo copia la persona)."""
    if not 0 < porta < 65536:
        raise ValueError("porta")
    pulito = "".join(c for c in token if c.isalnum() or c in "-_")
    return (
        '"iYokai Desktop"\n{\n'
        f'    "uri"       "http://127.0.0.1:{int(porta)}/"\n'
        '    "timeout"   "5.0"\n    "buffer"    "0.1"\n    "throttle"  "0.5"\n    "heartbeat" "30.0"\n'
        f'    "auth"\n    {{\n        "token" "{pulito}"\n    }}\n'
        '    "data"\n    {\n        "provider"            "1"\n        "map"                 "1"\n        "player_id"           "1"\n    }\n}\n'
    )


def estrai_cs2(dati: dict) -> dict | None:
    """
    Dal JSON di CS2: `{fase, mappa, lato, mio, avversario, payload}` (`lato`: `ct` o `t`; `payload`: solo `map` ridotto, quello che serve al servizio) per la persona che gioca (non per chi guarda). `None` se manca qualcosa o se
    il giocatore dello stato non è chi ha acceso il programma. Il lato è quello di adesso: il punteggio è già di chi sta da quel lato.
    """
    mappa = dati.get("map")
    giocatore = dati.get("player")
    fornitore = dati.get("provider")
    if not isinstance(mappa, dict) or not isinstance(giocatore, dict) or not isinstance(fornitore, dict):
        return None
    if str(giocatore.get("steamid")) != str(fornitore.get("steamid")):
        return None  # sta guardando un altro: non è il suo punteggio
    squadra = giocatore.get("team")
    if squadra not in ("CT", "T"):
        return None
    mie, loro = ("team_ct", "team_t") if squadra == "CT" else ("team_t", "team_ct")
    try:
        mio, avversario = int(mappa[mie]["score"]), int(mappa[loro]["score"])
    except (KeyError, TypeError, ValueError):
        return None
    if not (0 <= mio <= PUNTEGGIO_MASSIMO and 0 <= avversario <= PUNTEGGIO_MASSIMO):
        return None
    fase, nome = str(mappa.get("phase") or "")[:30], str(mappa.get("name") or "")[:60]
    payload = {"map": {"phase": fase, "name": nome, "team_ct": {"score": int(mappa["team_ct"]["score"])}, "team_t": {"score": int(mappa["team_t"]["score"])}}}
    return {"fase": fase, "mappa": nome, "lato": "ct" if squadra == "CT" else "t", "mio": mio, "avversario": avversario, "payload": payload}


class _Server(ThreadingHTTPServer):
    """Ogni connessione nel suo filo, al massimo `MAX_CONNESSIONI` insieme: una bloccata non ferma le altre né la chiusura."""

    daemon_threads = True
    block_on_close = False

    def __init__(self, *args) -> None:
        self._posti = threading.BoundedSemaphore(MAX_CONNESSIONI)
        super().__init__(*args)

    def verify_request(self, request, client_address) -> bool:
        return self._posti.acquire(blocking=False)

    def process_request_thread(self, request, client_address) -> None:
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._posti.release()


class RicevitoreGsi:
    """
    Un piccolo server su 127.0.0.1 (mai altrove). `su_finale(dati)` parte una volta sola, quando la partita finisce (`gameover`).
    Solo POST con JSON, corpo al massimo 256 KB, token nel campo `auth` (confronto a tempo costante).
    """

    def __init__(self, token: str, su_finale, porta: int = 0) -> None:
        self.token, self._su_finale, self._finito = token, su_finale, False
        ricevitore = self

        class Gestore(BaseHTTPRequestHandler):
            timeout = ATTESA_S  # una connessione muta non resta aperta

            def do_POST(self) -> None:  # noqa: N802 - nome fisso della libreria
                if self.headers.get("Origin"):  # il gioco non lo manda mai: è una pagina web aperta nel browser
                    return self._risposta(403)
                try:
                    lunghezza = int(self.headers.get("Content-Length", "-1"))
                except ValueError:
                    lunghezza = -1
                if not 0 < lunghezza <= MAX_CORPO:
                    return self._risposta(413 if lunghezza > MAX_CORPO else 400)
                try:
                    dati = json.loads(self.rfile.read(lunghezza))
                except ValueError:
                    return self._risposta(400)
                self._risposta(200 if ricevitore.ricevi(dati) else 403)

            def do_GET(self) -> None:  # noqa: N802
                self._risposta(405)

            def _risposta(self, stato: int) -> None:
                self.send_response(stato)
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *args) -> None:  # niente righe in console
                pass

        self._server = _Server(("127.0.0.1", porta), Gestore)
        self.porta = self._server.server_address[1]
        self._filo: threading.Thread | None = None

    def ricevi(self, dati) -> bool:
        """Controlla il token e guarda lo stato. Ritorna se il token era giusto."""
        auth = dati.get("auth") if isinstance(dati, dict) else None
        dato = auth.get("token") if isinstance(auth, dict) else None
        if not isinstance(dato, str) or not hmac.compare_digest(dato.encode(), self.token.encode()):
            return False
        stato = estrai_cs2(dati)
        if stato and stato["fase"] == "gameover" and not self._finito:
            self._finito = True
            self._su_finale({"nome_fonte": "cs2_gsi", "lato": stato["lato"], "payload": stato["payload"], "mio": stato["mio"], "avversario": stato["avversario"]})
        return True

    def avvia(self) -> None:
        self._filo = threading.Thread(target=self._server.serve_forever, kwargs={"poll_interval": 0.5}, daemon=True, name="iyokai-gsi")
        self._filo.start()

    def ferma(self) -> None:
        self._server.shutdown()
        self._server.server_close()


def punteggio_valido(mio, avversario) -> tuple[int, int]:
    """I due punteggi scritti a mano: interi da 0 a 999. Errore: `punteggio_non_valido`."""
    try:
        a, b = int(mio), int(avversario)
    except (TypeError, ValueError):
        raise ErroreClip("punteggio_non_valido") from None
    if not (0 <= a <= PUNTEGGIO_MASSIMO and 0 <= b <= PUNTEGGIO_MASSIMO):
        raise ErroreClip("punteggio_non_valido")
    return a, b


nativo.usa(globals(), "testo_configurazione_gsi", "estrai_cs2", "punteggio_valido", errore=ErroreClip)
