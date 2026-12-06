"""
desktop/iyokai_desktop/servizio.py
==================================
Chiamate al servizio iYokai con il codice del dispositivo (`Authorization: Bearer`; solo l'accoppiamento non ne ha).
Solo https (http sul proprio PC), risposte al massimo di 1 MB, nessun reindirizzamento seguito, nessun invio del codice
altrove.
Funzioni coperte: SPEC D.1, D.5-D.10, D.13, D.14
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request

from .impostazioni import indirizzo_valido

MAX_RISPOSTA = 1024 * 1024
MAX_RISPOSTA_INDICE = 4 * 1024 * 1024  # l'indice dei comandi e la wiki: ~1000 comandi (il bot ne tiene la metà)
TEMPO_MASSIMO = 30
MAX_ANTEPRIMA = 512 * 1024  # un'immagine d'anteprima di una diretta
SITI_ANTEPRIMA = ("jtvnw.net", "twitch.tv", "kick.com")


class ErroreServizio(Exception):
    """`codice`: la parola del servizio (es. token_non_valido) o rete_non_raggiungibile; `stato`: HTTP (0 = rete)."""

    def __init__(self, codice: str, stato: int = 0, extra: dict | None = None) -> None:
        super().__init__(f"{codice} ({stato})")
        self.codice, self.stato, self.extra = codice, stato, extra or {}


class _NessunReindirizzamento(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # noqa: D102
        return None


def _apri_normale(richiesta: urllib.request.Request, tempo: float):
    return urllib.request.build_opener(_NessunReindirizzamento).open(richiesta, timeout=tempo)


def scarica_anteprima(url: str, apri=_apri_normale) -> bytes:
    """
    L'immagine d'anteprima di una diretta. Solo https dei siti delle due piattaforme, nessun reindirizzamento e MAI il
    codice del dispositivo (non è una chiamata al servizio). Errori: `anteprima_non_valida`, `risposta_troppo_grande`.
    """
    parti = urllib.parse.urlsplit(url or "")
    host = (parti.hostname or "").lower()
    if parti.scheme != "https" or parti.username or not any(host == s or host.endswith("." + s) for s in SITI_ANTEPRIMA):
        raise ErroreServizio("anteprima_non_valida")
    try:
        with apri(urllib.request.Request(url, headers={"User-Agent": "iyokai-desktop"}), 15) as risposta:
            grezzo = risposta.read(MAX_ANTEPRIMA + 1)
    except (urllib.error.URLError, OSError, TimeoutError):
        raise ErroreServizio("rete_non_raggiungibile") from None
    if len(grezzo) > MAX_ANTEPRIMA:
        raise ErroreServizio("risposta_troppo_grande")
    return grezzo


class Servizio:
    def __init__(self, base: str, codice: str, apri=_apri_normale) -> None:
        self.base = indirizzo_valido(base)
        self._codice = codice
        self._apri = apri

    def _chiama(
        self, metodo: str, percorso: str, query: dict | None = None, corpo: dict | None = None, pubblico: bool = False,
        extra: dict | None = None, ricevute: dict | None = None, massimo: int = MAX_RISPOSTA,
    ):
        """`extra`: intestazioni in più. `ricevute`: se c'è, ci si scrive l'ETag della risposta."""
        url = self.base + percorso + ("?" + urllib.parse.urlencode({k: v for k, v in query.items() if v is not None}) if query else "")
        intestazioni = {"Accept": "application/json", "User-Agent": "iyokai-desktop"}
        intestazioni.update(extra or {})
        if not pubblico:
            intestazioni["Authorization"] = f"Bearer {self._codice}"
        dati = None
        if corpo is not None:
            dati = json.dumps(corpo).encode("utf-8")
            intestazioni["Content-Type"] = "application/json"
        richiesta = urllib.request.Request(url, data=dati, method=metodo, headers=intestazioni)
        try:
            with self._apri(richiesta, TEMPO_MASSIMO + float(query.get("attesa", 0) if query else 0)) as risposta:
                grezzo = risposta.read(massimo + 1)
                if ricevute is not None:
                    ricevute["etag"] = risposta.headers.get("ETag") if getattr(risposta, "headers", None) else None
        except urllib.error.HTTPError as errore:
            grezzo, stato = errore.read(MAX_RISPOSTA + 1), errore.code
            try:
                extra = json.loads(grezzo)
            except ValueError:
                extra = {}
            codice = extra.get("errore") or extra.get("esito") or f"http_{stato}"
            raise ErroreServizio(str(codice), stato, extra if isinstance(extra, dict) else {}) from None
        except (urllib.error.URLError, OSError, TimeoutError):
            raise ErroreServizio("rete_non_raggiungibile") from None
        if len(grezzo) > massimo:
            raise ErroreServizio("risposta_troppo_grande")
        try:
            risultato = json.loads(grezzo)
        except ValueError:
            raise ErroreServizio("risposta_non_valida") from None
        if not isinstance(risultato, dict):
            raise ErroreServizio("risposta_non_valida")
        return risultato

    # ------------------------------------------------ accoppiamento (senza codice) e dispositivi
    def accoppia(self, impronta: str, nome: str) -> dict:
        """Chiede il codice breve. Il servizio riceve solo l'impronta del codice del dispositivo, mai il codice."""
        return self._chiama("POST", "/api/desktop/accoppia", corpo={"impronta": impronta, "nome": nome}, pubblico=True)

    def ritira_accoppiamento(self, id_: str, attesa: int = 0) -> dict:
        """`{"stato": "in_attesa"}` o `{"stato": "collegato", "nome": …}` (una volta sola)."""
        percorso = "/api/desktop/accoppia/" + urllib.parse.quote(id_, safe="")
        return self._chiama("GET", percorso, {"attesa": attesa}, pubblico=True)

    def dispositivi(self) -> list[dict]:
        return self._chiama("GET", "/api/desktop/dispositivi").get("dispositivi", [])

    def revoca_dispositivo(self, numero: int) -> None:
        self._chiama("DELETE", f"/api/desktop/dispositivi/{int(numero)}")

    def riepilogo(self, etag: str | None = None) -> tuple[dict | None, str | None]:
        """
        (riepilogo, etag). Con l'ETag dell'ultima volta il servizio risponde «non cambiato»: il riepilogo è None e
        va tenuto quello di prima. Costa meno e non conta nel limite di richieste.
        """
        ricevute: dict = {}
        try:
            dati = self._chiama("GET", "/api/desktop/riepilogo", extra={"If-None-Match": etag} if etag else None, ricevute=ricevute)
        except ErroreServizio as errore:
            if errore.stato == 304:
                return None, etag
            raise
        return dati, ricevute.get("etag")

    def io(self) -> dict:
        return self._chiama("GET", "/api/desktop/io")

    def server(self) -> list[dict]:
        return self._chiama("GET", "/api/desktop/server").get("server", [])

    def eventi(self, dopo: int = 0, tipo: str | None = None, attesa: int = 0, limite: int = 50) -> list[dict]:
        risposta = self._chiama("GET", "/api/desktop/eventi", {"dopo": dopo, "tipo": tipo, "attesa": attesa, "limite": limite})
        return risposta.get("eventi", [])

    def storico(self) -> dict:
        return self._chiama("GET", "/api/desktop/storico")

    def risposte(self) -> list[dict]:
        return self._chiama("GET", "/api/desktop/risposte").get("risposte", [])

    def traduci(self, testo: str, lingua: str) -> str:
        return str(self._chiama("POST", "/api/desktop/traduci", corpo={"testo": testo, "lingua": lingua}).get("testo", ""))

    def radio(self) -> dict:
        return self._chiama("GET", "/api/desktop/radio")

    def staff_azioni(self, server: int) -> list[dict]:
        return self._chiama("GET", "/api/desktop/staff/azioni", {"server": server}).get("azioni", [])

    def staff_azione(self, server: int, azione: str, **dati) -> str:
        """Ritorna il codice dell'esito (ok o il motivo del rifiuto). Il servizio controlla i permessi veri."""
        try:
            return str(self._chiama("POST", "/api/desktop/staff/azione", corpo={"server": server, "azione": azione, **dati}).get("esito"))
        except ErroreServizio as errore:
            if "esito" in errore.extra:
                return str(errore.extra["esito"])
            raise

    # ------------------------------------------------ hub degli streamer (D158)
    def streamer(self, piattaforma: str, categoria: str = "", pagina: int = 1) -> dict:
        """Le dirette (a pagine da 24); alla prima pagina senza categoria anche `iyokai`."""
        return self._chiama("GET", "/api/desktop/streamer", {"piattaforma": piattaforma, "categoria": categoria or None, "pagina": pagina})

    def streamer_categorie(self, piattaforma: str) -> list[dict]:
        return self._chiama("GET", "/api/desktop/streamer/categorie", {"piattaforma": piattaforma}).get("categorie", [])

    def streamer_cerca(self, testo: str) -> list[dict]:
        return self._chiama("GET", "/api/desktop/streamer/cerca", {"q": testo}).get("risultati", [])

    def streamer_preferiti(self) -> list[dict]:
        return self._chiama("GET", "/api/desktop/streamer/preferiti").get("preferiti", [])

    def streamer_aggiungi_preferito(self, piattaforma: str, canale: str) -> str:
        """«ok» o «gia». Con 50 preferiti il servizio risponde `preferiti_pieni`."""
        return str(self._chiama("POST", "/api/desktop/streamer/preferiti", corpo={"piattaforma": piattaforma, "canale": canale}).get("esito"))

    def streamer_togli_preferito(self, piattaforma: str, canale: str) -> None:
        self._chiama("DELETE", "/api/desktop/streamer/preferiti", corpo={"piattaforma": piattaforma, "canale": canale})

    def streamer_guarda(self, piattaforma: str, canale: str) -> dict:
        """`pagina` (la pagina nostra del pannello da aprire) e `apri` (il canale sul sito della piattaforma)."""
        return self._chiama("GET", "/api/desktop/streamer/guarda", {"piattaforma": piattaforma, "canale": canale})

    # ------------------------------------------------ indice dei comandi e wiki (D159)
    def _con_etag(self, percorso: str, query: dict, etag: str | None) -> tuple[dict | None, str | None]:
        """(dati, etag). Con l'ETag di prima il servizio può dire «non cambiato»: i dati sono None e si tiene la copia in mano."""
        ricevute: dict = {}
        try:
            dati = self._chiama("GET", percorso, query, extra={"If-None-Match": etag} if etag else None, ricevute=ricevute, massimo=MAX_RISPOSTA_INDICE)
        except ErroreServizio as errore:
            if errore.stato == 304:
                return None, etag
            raise
        return dati, ricevute.get("etag")

    def comandi(self, server: int | str, canale: int | str | None = None, lingua: str | None = None, etag: str | None = None) -> tuple[dict | None, str | None]:
        """L'indice dei comandi per questa persona nel server (e nel canale, se dato): `puoi` o i `motivi` per ognuno."""
        return self._con_etag("/api/desktop/comandi", {"server": server, "canale": canale, "lingua": lingua}, etag)

    def wiki(self, lingua: str | None = None, etag: str | None = None) -> tuple[dict | None, str | None]:
        """Le pagine della wiki nella lingua (una per comando)."""
        return self._con_etag("/api/desktop/wiki", {"lingua": lingua}, etag)
