"""
desktop/iyokai_desktop/servizio.py
==================================
Chiamate al servizio iYokai con il codice del dispositivo (`Authorization: Bearer`; solo l'accoppiamento non ne ha).
Solo https (http sul proprio PC), risposte al massimo di 1 MB, nessun reindirizzamento seguito, nessun invio del codice
altrove.
Anche i moduli e i tornei (D166): ogni chiamata dei moduli porta `X-Iyokai-Consenso`; i pezzi delle registrazioni vanno solo
a indirizzi firmati dal servizio (https, senza il codice del dispositivo).
Funzioni coperte: SPEC D.1, D.5-D.10, D.13, D.14, D.15, D.17
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import urllib.error
import urllib.parse
import urllib.request

from pathlib import Path

from . import integrita
from .impostazioni import indirizzo_valido

MAX_RISPOSTA = 1024 * 1024
MAX_RISPOSTA_INDICE = 4 * 1024 * 1024  # l'indice dei comandi e la wiki: ~1000 comandi (il bot ne tiene la metà)
TEMPO_MASSIMO = 30
MAX_ANTEPRIMA = 512 * 1024  # un'immagine d'anteprima di una diretta
SITI_ANTEPRIMA = ("jtvnw.net", "twitch.tv", "kick.com")


MAX_CLIP_BYTE = 100 * 1024 * 1024  # il limite del bot per una clip
TEMPO_CARICAMENTO = 600  # secondi senza dati da un lato o dall'altro prima di rinunciare al caricamento
_CODICE_CLIP = re.compile(r"^[A-Za-z0-9_-]{4,40}$")
_ID_TORNEO = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_CODICE_TORNEO = re.compile(r"^[A-Za-z0-9-]{4,40}$")
_MODULI = ("tornei", "registrazione", "anticheat")
MAX_SCREENSHOT = 5 * 1024 * 1024
TEMPO_PEZZO = 1800  # secondi senza dati prima di rinunciare a un pezzo di registrazione
_PERCORSO_RILASCIO = re.compile(r"^[A-Za-z0-9._\-]{1,120}(/[A-Za-z0-9._\-]{1,120}){1,2}$")


class _CorpoMultipart:
    """Il corpo di un caricamento: intestazione, file letto a pezzi dal disco (mai tutto in memoria), chiusura. `avanzamento(inviati, totale)`."""

    def __init__(self, campi: dict[str, str], nome_campo: str, nome_file: str, tipo: str, file, dimensione: int, avanzamento=None) -> None:
        self.confine = "iyokai" + secrets.token_hex(16)
        testa = "".join(f'--{self.confine}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k, v in campi.items())
        testa += f'--{self.confine}\r\nContent-Disposition: form-data; name="{nome_campo}"; filename="{nome_file}"\r\nContent-Type: {tipo}\r\n\r\n'
        self._testa, self._coda = testa.encode("utf-8"), f"\r\n--{self.confine}--\r\n".encode()
        self._file, self._dimensione, self._avanzamento = file, dimensione, avanzamento
        self._letti, self._posizione, self._inviata_coda = 0, 0, 0
        self.lunghezza = len(self._testa) + dimensione + len(self._coda)
        self.tipo = f"multipart/form-data; boundary={self.confine}"

    def read(self, n: int = -1) -> bytes:
        n = 65536 if n is None or n < 0 else min(n, 1024 * 1024)
        if self._posizione < len(self._testa):
            pezzo = self._testa[self._posizione:self._posizione + n]
            self._posizione += len(pezzo)
            return pezzo
        if self._letti < self._dimensione:
            pezzo = self._file.read(min(n, self._dimensione - self._letti))
            if not pezzo:
                raise OSError("file_accorciato")
            self._letti += len(pezzo)
            if self._avanzamento:
                self._avanzamento(self._letti, self._dimensione)
            return pezzo
        pezzo = self._coda[self._inviata_coda:self._inviata_coda + n]
        self._inviata_coda += len(pezzo)
        return pezzo


class _CorpoFile:
    """Un file letto a pezzi dal disco come corpo di una richiesta (mai tutto in memoria). `avanzamento(inviati, totale)`."""

    def __init__(self, file, dimensione: int, avanzamento=None) -> None:
        self._file, self.lunghezza, self._avanzamento, self._letti = file, dimensione, avanzamento, 0

    def read(self, n: int = -1) -> bytes:
        n = 65536 if n is None or n < 0 else min(n, 1024 * 1024)
        if self._letti >= self.lunghezza:
            return b""
        pezzo = self._file.read(min(n, self.lunghezza - self._letti))
        if not pezzo:
            raise OSError("file_accorciato")
        self._letti += len(pezzo)
        if self._avanzamento:
            self._avanzamento(self._letti, self.lunghezza)
        return pezzo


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
        extra: dict | None = None, ricevute: dict | None = None, grezzo_in: _CorpoMultipart | None = None,
        massimo: int = MAX_RISPOSTA,
    ):
        """`extra`: intestazioni in più. `ricevute`: se c'è, ci si scrive l'ETag della risposta."""
        url = self.base + percorso + ("?" + urllib.parse.urlencode({k: v for k, v in query.items() if v is not None}) if query else "")
        intestazioni = {"Accept": "application/json", "User-Agent": "iyokai-desktop"}
        intestazioni.update(integrita.intestazioni())  # versione e build: il servizio rifiuta le vecchie e le sconosciute (AG, D163)
        intestazioni.update(extra or {})
        if not pubblico:
            intestazioni["Authorization"] = f"Bearer {self._codice}"
        dati = None
        if corpo is not None:
            dati = json.dumps(corpo).encode("utf-8")
            intestazioni["Content-Type"] = "application/json"
        tempo = TEMPO_MASSIMO + float(query.get("attesa", 0) if query else 0)
        if grezzo_in is not None:
            dati, tempo = grezzo_in, TEMPO_CARICAMENTO
            intestazioni["Content-Type"], intestazioni["Content-Length"] = grezzo_in.tipo, str(grezzo_in.lunghezza)
        richiesta = urllib.request.Request(url, data=dati, method=metodo, headers=intestazioni)
        try:
            with self._apri(richiesta, tempo) as risposta:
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

    # ------------------------------------------------ aggiornamenti (AG, D163)
    def versione(self, canale: str = "stabile") -> dict:
        """Il manifesto firmato del canale: `{"manifesto": …, "firma": …}`. Pubblico: serve anche a chi deve aggiornarsi."""
        assert canale in ("stabile", "prova")
        return self._chiama("GET", "/api/desktop/versione", {"canale": canale}, pubblico=True, massimo=256 * 1024)

    def scarica_rilascio(self, percorso: str, destinazione: Path, dimensione: int, sha256: str, avanzamento=None, fermati=None) -> None:
        """
        Scarica un file dei rilasci (`/scarica/<percorso>`) in `destinazione`, riprendendo da un `.part` rimasto. MAI il codice del
        dispositivo. A fine lavoro dimensione e SHA-256 devono essere quelli del manifesto: altrimenti il file si butta
        (`file_non_valido`). `avanzamento(scaricati, totale)`; `fermati` è un Event (`annullato`).
        """
        assert _PERCORSO_RILASCIO.match(percorso) and ".." not in percorso, percorso
        parziale = destinazione.with_name(destinazione.name + ".part")
        url = self.base + "/scarica/" + percorso
        for tentativo in range(2):
            gia = parziale.stat().st_size if parziale.exists() else 0
            if gia > dimensione:
                parziale.unlink()
                gia = 0
            if gia < dimensione:
                intestazioni = {"User-Agent": "iyokai-desktop", "Accept": "application/octet-stream", **integrita.intestazioni()}
                if gia:
                    intestazioni["Range"] = f"bytes={gia}-"
                try:
                    with self._apri(urllib.request.Request(url, headers=intestazioni), TEMPO_MASSIMO) as r:
                        riprende = getattr(r, "status", 200) == 206 and gia > 0
                        with open(parziale, "ab" if riprende else "wb") as f:
                            scaricati = gia if riprende else 0
                            while True:
                                if fermati is not None and fermati.is_set():
                                    raise ErroreServizio("annullato")
                                pezzo = r.read(256 * 1024)
                                if not pezzo:
                                    break
                                scaricati += len(pezzo)
                                if scaricati > dimensione:  # più di quanto dice il manifesto: non è il file giusto
                                    f.close()
                                    parziale.unlink(missing_ok=True)
                                    raise ErroreServizio("file_non_valido")
                                f.write(pezzo)
                                if avanzamento:
                                    avanzamento(scaricati, dimensione)
                except urllib.error.HTTPError as errore:
                    if errore.code == 416 and tentativo == 0:
                        parziale.unlink(missing_ok=True)  # il pezzo che avevamo non vale più: si riparte da capo
                        continue
                    raise ErroreServizio(f"http_{errore.code}", errore.code) from None
                except (urllib.error.URLError, OSError, TimeoutError):
                    raise ErroreServizio("rete_non_raggiungibile") from None
            break
        if not parziale.exists() or parziale.stat().st_size != dimensione:
            if parziale.exists() and parziale.stat().st_size > dimensione:
                parziale.unlink(missing_ok=True)
            raise ErroreServizio("file_incompleto" if parziale.exists() else "file_non_valido")
        h = hashlib.sha256()
        with open(parziale, "rb") as f:
            for pezzo in iter(lambda: f.read(1024 * 1024), b""):
                h.update(pezzo)
        if h.hexdigest() != sha256:
            parziale.unlink(missing_ok=True)
            raise ErroreServizio("file_non_valido")
        os.replace(parziale, destinazione)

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

    # ------------------------------------------------ clip (blocco CL2 del bot)
    def clip_destinazioni(self) -> list[dict]:
        """I server dove c'è il bot e dove si può scrivere, con i canali: `[{id, nome, canali: [{id, nome}]}]`."""
        return self._chiama("GET", "/api/desktop/clip/destinazioni").get("server", [])

    def clip_carica(self, percorso: str, titolo: str, gioco: str, durata: float, avanzamento=None) -> dict:
        """
        Carica una clip nell'archivio del bot (multipart, letta a pezzi dal disco). Prima del caricamento: dimensione (al massimo
        100 MB) e tipo dai byte (mp4 o webm). Ritorna `{"codice": …}`. Errori: `clip_troppo_grande`, `clip_formato_non_valido`,
        `file_mancante`; quelli del servizio (`clip_spenta`, `clip_limite`…) arrivano com'è.
        """
        from .clip import tipo_video_dai_byte

        try:
            dimensione = os.path.getsize(percorso)
            with open(percorso, "rb") as f:
                tipo = tipo_video_dai_byte(f.read(16))
                f.seek(0)
                if dimensione > MAX_CLIP_BYTE:
                    raise ErroreServizio("clip_troppo_grande")
                if tipo is None:
                    raise ErroreServizio("clip_formato_non_valido")
                corpo = _CorpoMultipart(
                    {"titolo": titolo[:100], "gioco": gioco[:60], "durata": str(int(durata))}, "clip", "clip." + tipo, "video/" + tipo, f, dimensione, avanzamento
                )
                risposta = self._chiama("POST", "/api/desktop/clip", grezzo_in=corpo)
        except FileNotFoundError:
            raise ErroreServizio("file_mancante") from None
        codice = str(risposta.get("codice") or "")
        if not _CODICE_CLIP.match(codice):
            raise ErroreServizio("risposta_non_valida")
        return {"codice": codice}

    def clip_condividi(self, codice: str, server: int, canale: int) -> dict:
        """Il bot inoltra la clip nel canale scelto (solo se l'utente può scriverci davvero). Ritorna `{"esito": "ok", …}`."""
        assert _CODICE_CLIP.match(codice), codice
        return self._chiama("POST", f"/api/desktop/clip/{codice}/condividi", corpo={"server": int(server), "canale": int(canale)})

    # ------------------------------------------------ indice dei comandi e wiki (D160)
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

    # ------------------------------------------------ moduli e tornei (D166)
    @staticmethod
    def _id(valore, regola=_ID_TORNEO) -> str:
        testo = str(valore)
        assert regola.match(testo), testo
        return testo

    @staticmethod
    def _consenso(consenso: str | None) -> dict | None:
        """L'intestazione del consenso (solo l'id che ci ha dato il servizio)."""
        if consenso is None:
            return None
        return {"X-Iyokai-Consenso": Servizio._id(consenso)}

    def moduli_documenti(self, modulo: str) -> list[dict]:
        """I documenti da leggere e accettare per accendere il modulo: `[{tipo, versione, titolo, testo}]` (versione scelta dal servizio)."""
        assert modulo in _MODULI, modulo
        return self._chiama("GET", f"/api/moduli/{modulo}/documenti").get("documenti", [])

    def moduli_consenso(self, modulo: str, documenti: list[dict], durata_s: int, torneo_id: str | None = None) -> dict:
        """Registra il consenso (documenti e versioni accettati) per la durata scelta. Ritorna `{consenso_id, scadenza}` (scadenza in secondi Unix)."""
        assert modulo in _MODULI, modulo
        corpo = {"modulo": modulo, "documenti": [{"tipo": str(d["tipo"]), "versione": str(d["versione"])} for d in documenti], "durata_s": int(durata_s)}
        if torneo_id is not None:
            corpo["torneo_id"] = self._id(torneo_id)
        return self._chiama("POST", "/api/moduli/consenso", corpo=corpo)

    def torneo_codice(self, codice: str, consenso: str) -> dict:
        """Il torneo dal codice del briefing: dati, `documenti` del server e del torneo, `regolamento`, `dashboard`."""
        return self._chiama("POST", "/api/tornei/codice", corpo={"codice": self._id(codice, _CODICE_TORNEO)}, extra=self._consenso(consenso))

    def torneo_match(self, torneo_id: str, consenso: str) -> dict:
        """Il match corrente: avversari, orari, stato, regolamento della registrazione e del punteggio."""
        return self._chiama("GET", f"/api/tornei/{self._id(torneo_id)}/match/corrente", extra=self._consenso(consenso))

    def torneo_classifica(self, torneo_id: str, consenso: str, etag: str | None = None) -> tuple[dict | None, str | None]:
        """Risultati e classifica (polling con ETag: se non cambia, i dati sono None)."""
        extra = {**self._consenso(consenso), **({"If-None-Match": etag} if etag else {})}
        ricevute: dict = {}
        try:
            dati = self._chiama("GET", f"/api/tornei/{self._id(torneo_id)}/classifica", extra=extra, ricevute=ricevute)
        except ErroreServizio as errore:
            if errore.stato == 304:
                return None, etag
            raise
        return dati, ricevute.get("etag")

    def _match(self, match_id: str, coda: str) -> str:
        return f"/api/tornei/match/{self._id(match_id)}/{coda}"

    def registrazione_avvia(self, match_id: str, consenso: str, dati: dict) -> dict:
        """Dice al servizio che la registrazione parte (qualità, tracce). Ritorna `{finestra_fino, carica_entro?, ...}` se il servizio le conosce."""
        return self._chiama("POST", self._match(match_id, "registrazione/avvia"), corpo=dati, extra=self._consenso(consenso))

    def registrazione_impronta(self, match_id: str, consenso: str, indice: int, sha256: str, byte: int) -> dict:
        """L'impronta SHA-256 di un pezzo appena chiuso (dati minuscoli): il file caricato dopo deve coincidere."""
        assert re.fullmatch(r"[0-9a-f]{64}", sha256), sha256
        return self._chiama("POST", self._match(match_id, "registrazione/impronta"), corpo={"indice": int(indice), "sha256": sha256, "byte": int(byte)}, extra=self._consenso(consenso))

    def registrazione_richiesta(self, match_id: str, consenso: str) -> dict:
        """C'è una richiesta di un moderatore (o una fase che il regolamento vuole sempre)? `{richiesta: {id, scadenza, motivo} | null}`."""
        return self._chiama("GET", self._match(match_id, "registrazione/richiesta"), extra=self._consenso(consenso))

    def registrazione_url_pezzo(self, match_id: str, consenso: str, indice: int) -> str:
        """L'indirizzo firmato (a tempo) dove caricare un pezzo: le credenziali del deposito non arrivano mai al programma."""
        url = self._chiama("POST", self._match(match_id, "registrazione/parte"), corpo={"indice": int(indice)}, extra=self._consenso(consenso)).get("url")
        return self._url_firmato(url)

    def registrazione_completa(self, match_id: str, consenso: str, pezzi: list[dict]) -> dict:
        """Tutti i pezzi sono stati caricati: `[{indice, sha256, byte}]`. Il servizio confronta con le impronte avute durante la partita."""
        corpo = {"pezzi": [{"indice": int(p["indice"]), "sha256": str(p["sha256"]), "byte": int(p["byte"])} for p in pezzi]}
        return self._chiama("POST", self._match(match_id, "registrazione/completa"), corpo=corpo, extra=self._consenso(consenso))

    @staticmethod
    def _url_firmato(url) -> str:
        parti = urllib.parse.urlsplit(url if isinstance(url, str) else "")
        if parti.scheme != "https" or not parti.hostname or parti.username or parti.password or len(url) > 4096:
            raise ErroreServizio("risposta_non_valida")
        return url

    def carica_a_url_firmato(self, url: str, percorso: str, avanzamento=None) -> None:
        """
        Carica un pezzo (PUT, letto a pezzi dal disco) a un indirizzo firmato. NIENTE codice del dispositivo né intestazioni del
        programma: l'indirizzo non è del servizio. Nessun reindirizzamento. Errori: `file_mancante`, `caricamento_fallito`.
        """
        self._url_firmato(url)
        try:
            dimensione = os.path.getsize(percorso)
            with open(percorso, "rb") as f:
                richiesta = urllib.request.Request(
                    url, data=_CorpoFile(f, dimensione, avanzamento), method="PUT",
                    headers={"Content-Type": "application/octet-stream", "Content-Length": str(dimensione), "User-Agent": "iyokai-desktop"},
                )
                with self._apri(richiesta, TEMPO_PEZZO) as risposta:
                    risposta.read(MAX_RISPOSTA)
        except FileNotFoundError:
            raise ErroreServizio("file_mancante") from None
        except urllib.error.HTTPError as errore:
            raise ErroreServizio("caricamento_fallito", errore.code) from None
        except (urllib.error.URLError, OSError, TimeoutError):
            raise ErroreServizio("rete_non_raggiungibile") from None

    def punteggio_ufficiale(self, match_id: str, consenso: str, dati: dict) -> dict:
        """Il punteggio dalla fonte ufficiale (es. lo stato del gioco): `{fonte, mio, avversario}`."""
        corpo = {"fonte": str(dati["fonte"])[:20], "mio": int(dati["mio"]), "avversario": int(dati["avversario"])}
        return self._chiama("POST", self._match(match_id, "punteggio"), corpo=corpo, extra=self._consenso(consenso))

    def punteggio_manuale(self, match_id: str, consenso: str, mio: int, avversario: int, screenshot: str) -> dict:
        """Punteggio e schermata del capitano (png o jpeg, al massimo 5 MB, tipo dai byte); l'avversario poi conferma."""
        try:
            dimensione = os.path.getsize(screenshot)
            with open(screenshot, "rb") as f:
                testa = f.read(16)
                tipo = "png" if testa.startswith(b"\x89PNG\r\n\x1a\n") else "jpeg" if testa.startswith(b"\xff\xd8\xff") else None
                if tipo is None:
                    raise ErroreServizio("screenshot_non_valido")
                if dimensione > MAX_SCREENSHOT:
                    raise ErroreServizio("screenshot_troppo_grande")
                f.seek(0)
                corpo = _CorpoMultipart({"fonte": "manuale", "mio": str(int(mio)), "avversario": str(int(avversario))}, "screenshot", "schermata." + tipo, "image/" + tipo, f, dimensione)
                return self._chiama("POST", self._match(match_id, "punteggio"), grezzo_in=corpo, extra=self._consenso(consenso))
        except FileNotFoundError:
            raise ErroreServizio("file_mancante") from None

    def punteggio_conferma(self, match_id: str, consenso: str, esito: str) -> dict:
        """L'avversario conferma («conferma») o contesta («contesta») il punteggio proposto."""
        assert esito in ("conferma", "contesta"), esito
        return self._chiama("POST", self._match(match_id, "punteggio/conferma"), corpo={"esito": esito}, extra=self._consenso(consenso))
