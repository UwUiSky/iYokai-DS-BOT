"""
desktop/iyokai_desktop/servizio.py
==================================
Chiamate al servizio iYokai con il codice del dispositivo (`Authorization: Bearer`; solo l'accoppiamento non ne ha).
Solo https (http sul proprio PC), risposte al massimo di 1 MB, nessun reindirizzamento seguito, nessun invio del codice
altrove.
Anche iYokai AC e i tornei (D164, D166, rotte `/api/ac/`): il consenso lo tiene il servizio per torneo e modulo; i pezzi delle
registrazioni vanno solo a indirizzi firmati dal servizio (https, senza il codice del dispositivo).
Funzioni coperte: SPEC D.1, D.5-D.10, D.13, D.14, D.15, D.17
"""

from __future__ import annotations

import hashlib
import http.client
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
MAX_RAPPORTO_INVIO = 1024 * 1024  # il rapporto di iYokai AC: il bot ne accetta fino a 1 MB
MAX_RISPOSTA_INDICE = 4 * 1024 * 1024  # l'indice dei comandi e la wiki: ~1000 comandi (il bot ne tiene la metà)
TEMPO_MASSIMO = 30
MAX_ANTEPRIMA = 512 * 1024  # un'immagine d'anteprima di una diretta
_ERRORI_RETE = (urllib.error.URLError, OSError, TimeoutError, http.client.HTTPException)  # anche risposte troncate e righe di stato storte
SITI_ANTEPRIMA = ("jtvnw.net", "twitch.tv", "kick.com")


MAX_CLIP_BYTE = 100 * 1024 * 1024  # il limite del bot per una clip
MAX_CLIP_ESTERNA_BYTE = 2 * 1024 ** 3  # oltre il limite di Discord, su una piattaforma (D181)
TEMPO_CARICAMENTO = 600  # secondi senza dati da un lato o dall'altro prima di rinunciare al caricamento
_LINK_ESTERNO = re.compile(r"^https://[^\s\x00-\x1f]{1,490}$")
_CODICE_CLIP = re.compile(r"^[A-Za-z0-9_-]{4,40}$")
_CODICE_TORNEO = re.compile(r"^[A-Za-z0-9-]{4,40}$")
_HOST_ALLEGATI = ("cdn.discordapp.com", "media.discordapp.net")
_MODULI = ("tornei", "registrazione", "anticheat")
TEMPO_DIRETTA = 70  # il servizio manda un battito ogni 25 secondi: dopo 70 senza niente la connessione è morta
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


MAX_ELENCO = 70 * 1024   # l'elenco firmato è al massimo 64 KB (vedi strumenti/elenco.py del servizio)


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
    except _ERRORI_RETE:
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
        massimo: int = MAX_RISPOSTA, come_testo: bool = False,
    ):
        """`extra`: intestazioni in più. `ricevute`: se c'è, ci si scrive l'ETag della risposta. `come_testo`: la risposta è testo ASCII, non JSON."""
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
            stato = errore.code
            try:
                grezzo = errore.read(MAX_RISPOSTA + 1)
            except _ERRORI_RETE:  # il corpo dell'errore arriva troncato: vale il solo numero
                grezzo = b""
            try:
                extra = json.loads(grezzo)
            except ValueError:
                extra = {}
            if not isinstance(extra, dict):  # `null`, una lista, un numero: non è un errore del servizio che conosciamo
                extra = {}
            codice = extra.get("errore") or extra.get("esito") or f"http_{stato}"
            raise ErroreServizio(str(codice)[:80], stato, extra) from None
        except _ERRORI_RETE:
            raise ErroreServizio("rete_non_raggiungibile") from None
        if len(grezzo) > massimo:
            raise ErroreServizio("risposta_troppo_grande")
        if come_testo:
            try:
                return grezzo.decode("ascii")
            except UnicodeDecodeError:
                raise ErroreServizio("risposta_non_valida") from None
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
        if destinazione.is_file() and destinazione.stat().st_size == dimensione:
            h0 = hashlib.sha256()  # già scaricato e controllato (es. «Più tardi»): se dimensione e SHA-256 tornano non si riscarica
            with open(destinazione, "rb") as f0:
                for pezzo0 in iter(lambda: f0.read(1024 * 1024), b""):
                    h0.update(pezzo0)
            if h0.hexdigest() == sha256:
                if avanzamento:
                    avanzamento(dimensione, dimensione)
                return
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
                except _ERRORI_RETE:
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
        return self._chiama("POST", "/api/desktop/accoppia", corpo={"impronta": impronta, "nome": nome, "piattaforma": "windows"}, pubblico=True)

    def ritira_accoppiamento(self, id_: str, attesa: int = 0) -> dict:
        """`{"stato": "in_attesa"}` (con `avviso: troppi_dispositivi` se il tetto è pieno) o `{"stato": "collegato", "nome": …}` (una volta sola)."""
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

    def invia_impronta(self, impronta: str) -> None:
        """L'impronta di questo PC (D183): il servizio la salva cifrata, la vede solo il proprietario del bot."""
        self._chiama("POST", "/api/desktop/segnali", corpo={"impronta": impronta})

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

    def clip_opzioni_esterne(self) -> list[dict]:
        """D181: dove si può caricare una clip oltre il limite di Discord, `[{"piattaforma", "chi"}]` (vuoto finché le piattaforme non sono approvate)."""
        from .clip import CHI_ESTERNA, PIATTAFORME_ESTERNE

        dati = self._chiama("GET", "/api/desktop/clip/social").get("opzioni", [])
        return [
            {"piattaforma": o["piattaforma"], "chi": o["chi"]} for o in (dati if isinstance(dati, list) else [])[:20]
            if isinstance(o, dict) and o.get("piattaforma") in PIATTAFORME_ESTERNE and o.get("chi") in CHI_ESTERNA
        ]

    def clip_carica_esterna(self, percorso: str, titolo: str, piattaforma: str, chi: str, avanzamento=None) -> dict:
        """
        Manda la clip ORIGINALE (fino a 2 GiB, letta a pezzi dal disco) al bot, che la pubblica sulla piattaforma e torna il link.
        Ritorna `{"link": …}` (https). Errori: `piattaforma_non_valida`, `clip_troppo_grande`, `clip_formato_non_valido`, `file_mancante`;
        quelli del servizio (`piattaforma_non_disponibile`, `non_collegato`…) arrivano com'è.
        """
        from .clip import CHI_ESTERNA, PIATTAFORME_ESTERNE, tipo_video_dai_byte

        if piattaforma not in PIATTAFORME_ESTERNE or chi not in CHI_ESTERNA:
            raise ErroreServizio("piattaforma_non_valida")
        try:
            dimensione = os.path.getsize(percorso)
            with open(percorso, "rb") as f:
                tipo = tipo_video_dai_byte(f.read(16))
                f.seek(0)
                if dimensione > MAX_CLIP_ESTERNA_BYTE:
                    raise ErroreServizio("clip_troppo_grande")
                if tipo is None:
                    raise ErroreServizio("clip_formato_non_valido")
                corpo = _CorpoMultipart({"titolo": titolo[:100]}, "clip", "clip." + tipo, "video/" + tipo, f, dimensione, avanzamento)
                risposta = self._chiama("POST", "/api/desktop/clip/esterna", {"piattaforma": piattaforma, "chi": chi}, grezzo_in=corpo)
        except FileNotFoundError:
            raise ErroreServizio("file_mancante") from None
        link = risposta.get("link")
        if not isinstance(link, str) or not _LINK_ESTERNO.match(link):
            raise ErroreServizio("risposta_non_valida")
        return {"link": link}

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

    # ------------------------------------------------ iYokai AC: tornei, consensi, registrazioni, punteggi (D164, D166)
    # Rotte `/api/ac/` del bot (contratto: revisione/02-piano/CONTRATTO_API_AC.md). Il consenso lo registra e lo controlla il
    # servizio per torneo e modulo: qui non c'è nessuna intestazione in più, solo il codice del dispositivo di sempre.
    @staticmethod
    def _id(valore, regola=_CODICE_TORNEO) -> str:
        testo = str(valore)
        assert regola.match(testo), testo
        return testo

    @staticmethod
    def _numero(valore) -> int:
        assert isinstance(valore, int) and not isinstance(valore, bool) and 0 <= valore < 2 ** 53, valore
        return valore

    def ac_tornei(self) -> list[dict]:
        """I tornei della persona: `id, nome, gioco, regole, consenso{modulo: {stato, scade_il}}, match_attivo, dichiarazione`."""
        return self._chiama("GET", "/api/ac/tornei").get("tornei", [])

    def ac_tornei_completo(self) -> dict:
        """Come `ac_tornei`, con anche `esclusi` (uscite per l'AC), `chiusi` (tornei finiti da poco) e `ora_server` (D197)."""
        return self._chiama("GET", "/api/ac/tornei")

    def ac_codice(self, codice: str) -> dict:
        """Il codice del briefing: iscrive e dà `torneo{id, nome, gioco, privato}` e la `dichiarazione` (documenti da accettare)."""
        return self._chiama("POST", "/api/ac/codice", corpo={"codice": self._id(codice, _CODICE_TORNEO)})

    def ac_consenso(self, torneo: int, versione: str, modulo: str, durata_minuti: int, invio_partner: bool = False) -> dict:
        """Accende un modulo per quel torneo: `{cosa, scade_il}`. La `versione` è quella della dichiarazione letta (altrimenti 409)."""
        assert modulo in _MODULI, modulo
        corpo = {"torneo": self._numero(torneo), "versione": str(versione)[:80], "invio_partner": bool(invio_partner), "modulo": modulo, "durata_minuti": int(durata_minuti)}
        return self._chiama("POST", "/api/ac/consenso", corpo=corpo)

    def ac_revoca(self, torneo: int, modulo: str) -> bool:
        """Spegne subito il modulo anche per il servizio."""
        assert modulo in _MODULI, modulo
        return bool(self._chiama("DELETE", f"/api/ac/consenso/{self._numero(torneo)}", {"modulo": modulo}).get("revocato"))

    def ac_classifica(self, torneo: int, etag: str | None = None) -> dict | None:
        """La classifica con i nomi visibili e il suo `etag`. Con l'ETag già visto, `None` se non è cambiata (304)."""
        extra = {"If-None-Match": etag} if etag else None
        try:
            return self._chiama("GET", f"/api/ac/classifica/{self._numero(torneo)}", extra=extra)
        except ErroreServizio as errore:
            if errore.stato == 304:
                return None
            raise

    def ac_match(self, match: int) -> dict:
        """
        I dettagli del match: `avversari [{id, nome}]`, `squadre`, `previsto_il`, `microfono` (richiesto/vietato/facoltativo) e
        `revisione{giorni, fine, definitiva}`. Chi non gioca quel match riceve 404 `ac_match_sconosciuto`.
        """
        return self._chiama("GET", f"/api/ac/match/{self._numero(match)}")

    def ac_diretta(self, torneo: int, alla_classifica, ultimo: str | None = None, fermati=None) -> None:
        """
        La classifica in tempo reale (SSE): a ogni evento chiama `alla_classifica(dati)`. `ultimo`: l'id dell'ultimo evento visto (il
        servizio non rimanda la stessa classifica). Torna quando `fermati` (un Event) è acceso o quando il servizio chiude; chi chiama
        ripiega sul polling con ETag. Errori: `rete_non_raggiungibile`, quelli del servizio (429 `troppe_connessioni`).
        """
        intestazioni = {"Accept": "text/event-stream", "User-Agent": "iyokai-desktop", "Authorization": f"Bearer {self._codice}", **integrita.intestazioni()}
        if ultimo:
            intestazioni["Last-Event-ID"] = ultimo
        richiesta = urllib.request.Request(self.base + f"/api/ac/classifica/{self._numero(torneo)}/diretta", headers=intestazioni)
        try:
            with self._apri(richiesta, TEMPO_DIRETTA) as risposta:
                dati: list[str] = []
                while fermati is None or not fermati.is_set():
                    riga = risposta.readline(MAX_RISPOSTA + 1)
                    if not riga:
                        return  # il servizio ha chiuso
                    if len(riga) > MAX_RISPOSTA:
                        raise ErroreServizio("risposta_troppo_grande")
                    testo = riga.decode("utf-8", "replace").rstrip("\r\n")
                    if testo.startswith("data:"):
                        dati.append(testo[5:].lstrip())
                    elif not testo and dati:  # riga vuota: l'evento è completo
                        try:
                            evento = json.loads("\n".join(dati))
                        except ValueError:
                            raise ErroreServizio("risposta_non_valida") from None
                        dati = []
                        if not isinstance(evento, dict):
                            raise ErroreServizio("risposta_non_valida")
                        alla_classifica(evento)
        except urllib.error.HTTPError as errore:
            raise ErroreServizio("troppe_connessioni" if errore.code == 429 else f"http_{errore.code}", errore.code) from None
        except _ERRORI_RETE:
            raise ErroreServizio("rete_non_raggiungibile") from None

    def ac_nonce(self) -> str:
        """Un nonce monouso dal bot (10 minuti) da dare al servizio AC con `RAPPORTO <nonce>`: così un rapporto vecchio non si può rimandare."""
        dati = self._chiama("GET", "/api/ac/nonce")
        nonce = dati.get("nonce") if isinstance(dati, dict) else None
        if not isinstance(nonce, str) or len(nonce) != 64 or any(c not in "0123456789abcdef" for c in nonce):
            raise ErroreServizio("risposta_non_valida")
        impronta = dati.get("elenco")   # l'elenco firmato che il bot serve ora (SHA-256), se ne serve uno
        valida = isinstance(impronta, str) and len(impronta) == 64 and all(c in "0123456789abcdef" for c in impronta)
        self.elenco_impronta = impronta if valida else None
        return nonce

    def ac_elenco(self) -> str:
        """L'elenco firmato di iYokai AC (`GET /api/ac/elenco`), testo ASCII da dare al servizio così com'è: lo controlla il servizio."""
        return self._chiama("GET", "/api/ac/elenco", massimo=MAX_ELENCO, come_testo=True)

    def ac_rapporto(self, match: int, risposta: str, versione_client: str) -> dict:
        """
        Il rapporto firmato del servizio iYokai AC, mandato TALE E QUALE (le 4 righe di `RAPPORTO`: la firma vale sul testo grezzo).
        Torna `{esito, abi, mancanti, scartati}` oppure `{esito: "non_firmato", motivo}`. Errori del bot: `ac_variante_scaduta`, `ac_rapporto_non_valido`…
        """
        if not isinstance(risposta, str):
            raise ErroreServizio("rapporto_non_valido")
        corpo = {"match": self._numero(match), "versione_client": str(versione_client)[:20], "risposta": risposta}
        if len(json.dumps(corpo)) > MAX_RAPPORTO_INVIO:
            raise ErroreServizio("rapporto_troppo_grande")
        return self._chiama("POST", "/api/ac/rapporto", corpo=corpo)

    def ac_risultato_ufficiale(self, match: int, nome_fonte: str, payload: dict, squadre: dict) -> dict:
        """Il punteggio dalla fonte ufficiale del gioco (es. `cs2_gsi`): `{stato, fonte}`. Corpo al massimo 8 KB."""
        corpo = {"match": self._numero(match), "fonte": "ufficiale", "nome_fonte": str(nome_fonte)[:30], "payload": payload, "squadre": squadre}
        assert len(json.dumps(corpo)) < 8000
        return self._chiama("POST", "/api/ac/risultato", corpo=corpo)

    def ac_risultato_capitano(self, match: int, punteggi: dict, screenshot: str) -> dict:
        """Punteggio del capitano `{id: punti}` con l'indirizzo della schermata (un allegato di Discord): l'avversario poi conferma."""
        corpo = {"match": self._numero(match), "fonte": "capitano", "punteggi": {str(k): int(v) for k, v in punteggi.items()}, "screenshot": self._allegato_discord(screenshot)}
        return self._chiama("POST", "/api/ac/risultato", corpo=corpo)

    @staticmethod
    def _allegato_discord(url) -> str:
        """Solo l'indirizzo di un allegato di Discord (https, uno dei due host in `_HOST_ALLEGATI`): il programma non carica niente su Discord."""
        parti = urllib.parse.urlsplit(url.strip() if isinstance(url, str) else "")
        if not isinstance(url, str) or len(url) > 500 or parti.scheme != "https" or parti.hostname not in _HOST_ALLEGATI or parti.username or parti.password:
            raise ErroreServizio("screenshot_non_valido")
        return url.strip()

    def ac_risultato_conferma(self, match: int) -> dict:
        return self._chiama("POST", f"/api/ac/risultato/{self._numero(match)}/conferma", corpo={})

    def ac_risultato_contesta(self, match: int, motivo: str) -> dict:
        return self._chiama("POST", f"/api/ac/risultato/{self._numero(match)}/contesta", corpo={"motivo": str(motivo)[:200]})

    def ac_impronta(self, match: int, numero: int, sha256: str) -> str:
        """L'impronta SHA-256 di un pezzo appena chiuso (dati minuscoli). Ritorna `nuova` o `uguale`."""
        assert re.fullmatch(r"[0-9a-f]{64}", sha256), sha256
        return str(self._chiama("POST", "/api/ac/registrazione/impronta", corpo={"match": self._numero(match), "numero": self._numero(numero), "sha256": sha256}).get("esito"))

    def ac_richiesta(self, match: int) -> dict | None:
        """La richiesta di registrazione per questo match (di un moderatore o del regolamento), o None se non c'è."""
        try:
            return self._chiama("GET", f"/api/ac/registrazione/richiesta/{self._numero(match)}")
        except ErroreServizio as errore:
            if errore.stato == 404 and errore.codice == "ac_nessuna_richiesta":
                return None
            raise

    def ac_destinazione(self, match: int, numero: int, byte: int, sha256: str) -> dict:
        """
        Dove caricare un pezzo (D167): `{url, intestazioni}`, PUT a tempo, peso e impronta legati alla firma. Le credenziali del deposito non
        arrivano mai al programma. L'indirizzo del ripiego sul nostro server è relativo e si completa con quello del servizio.
        Errori: `ac_nessuna_richiesta`, `ac_consenso_mancante`, `ac_impronta_diversa`, `ac_destinazione_assente`, `ac_quota_ripiego`.
        """
        assert re.fullmatch(r"[0-9a-f]{64}", sha256), sha256
        pezzo = {"numero": self._numero(numero), "byte": self._numero(byte), "sha256": sha256}
        try:
            risposta = self._chiama("POST", "/api/ac/registrazione/destinazione", corpo={"match": self._numero(match), "pezzi": [pezzo]})
        except ErroreServizio as errore:
            if errore.stato in (404, 405) and errore.codice.startswith("http_"):  # un servizio vecchio, senza la rotta
                raise ErroreServizio("destinazione_non_disponibile", errore.stato) from None
            raise
        voci = risposta.get("pezzi")
        voce = next((v for v in voci if isinstance(v, dict) and v.get("numero") == numero), None) if isinstance(voci, list) else None
        if voce is None or voce.get("metodo", "PUT") != "PUT":
            raise ErroreServizio("risposta_non_valida")
        url = voce.get("url")
        if isinstance(url, str) and url.startswith("/"):
            url = self.base + url
        intestazioni = voce.get("intestazioni") if isinstance(voce.get("intestazioni"), dict) else {}
        pulite = {str(k): str(v)[:200] for k, v in intestazioni.items() if str(k).lower().startswith("x-amz-") and len(str(k)) < 60}
        return {"url": self._url_firmato(url), "intestazioni": pulite}

    def ac_caricamento(self, match: int, numero: int, sha256: str) -> str:
        """Il pezzo è stato caricato: il servizio lo confronta con l'impronta di partita. Ritorna `in_corso`, `completata` o `diverso`."""
        assert re.fullmatch(r"[0-9a-f]{64}", sha256), sha256
        return str(self._chiama("POST", "/api/ac/registrazione/caricamento", corpo={"match": self._numero(match), "numero": self._numero(numero), "sha256": sha256}).get("esito"))

    # ------------------------------------------------ registrazione cifrata dell'intera sessione (D197)
    def ac_sessione_avvia(self, torneo: int) -> dict:
        """
        Avvia o riprende la sessione di registrazione del torneo: `{sessione, chiave (base64, 32 byte), ultimo_numero, ultima_catena}`. La chiave
        resta solo in memoria. Errori: `ac_consenso_mancante`, `ac_sessione_chiusa`, `ac_torneo_sconosciuto`.
        """
        r = self._chiama("POST", "/api/ac/sessione-reg/avvia", corpo={"torneo": self._numero(torneo)})
        if not (isinstance(r.get("sessione"), int) and isinstance(r.get("chiave"), str) and isinstance(r.get("ultimo_numero"), int)
                and isinstance(r.get("ultima_catena"), str) and re.fullmatch(r"[0-9a-f]{64}", r["ultima_catena"])):
            raise ErroreServizio("risposta_non_valida")
        return r

    def ac_sessione_pezzo(self, dati: dict) -> str:
        """Dichiara un pezzo cifrato (numero, peso, impronta, anello della catena, firma). Ritorna `ok` o `gia_presente`."""
        corpo = {k: dati[k] for k in ("sessione", "numero", "byte", "sha256", "catena", "firma")}
        assert all(re.fullmatch(r"[0-9a-f]{64}", corpo[k]) for k in ("sha256", "catena", "firma")), corpo
        return str(self._chiama("POST", "/api/ac/sessione-reg/pezzo", corpo={k: (self._numero(v) if k in ("sessione", "numero", "byte") else v) for k, v in corpo.items()}).get("esito"))

    def ac_sessione_destinazione(self, sessione: int, numero: int) -> dict:
        """Dove caricare un pezzo già dichiarato: `{url, intestazioni}` (PUT a tempo sul nostro server)."""
        r = self._chiama("POST", "/api/ac/sessione-reg/destinazione", corpo={"sessione": self._numero(sessione), "numero": self._numero(numero)})
        url = r.get("url")
        if isinstance(url, str) and url.startswith("/"):
            url = self.base + url
        return {"url": self._url_firmato(url), "intestazioni": {}}

    def ac_sessione_chiudi(self, sessione: int) -> dict:
        """Fine della sessione: parte la finestra di revisione del torneo."""
        return self._chiama("POST", "/api/ac/sessione-reg/chiudi", corpo={"sessione": self._numero(sessione)})

    @staticmethod
    def _url_firmato(url) -> str:
        parti = urllib.parse.urlsplit(url if isinstance(url, str) else "")
        if parti.scheme != "https" or not parti.hostname or parti.username or parti.password or len(url) > 4096:
            raise ErroreServizio("risposta_non_valida")
        return url

    def carica_a_url_firmato(self, url: str, percorso: str, avanzamento=None, intestazioni: dict | None = None) -> None:
        """
        Carica un pezzo (PUT, letto a pezzi dal disco) a un indirizzo firmato. NIENTE codice del dispositivo né intestazioni del
        programma: l'indirizzo non è del servizio. Nessun reindirizzamento. `intestazioni`: le `x-amz-*` firmate (l'impronta). Errori: `file_mancante`, `caricamento_fallito`.
        """
        self._url_firmato(url)
        try:
            dimensione = os.path.getsize(percorso)
            with open(percorso, "rb") as f:
                richiesta = urllib.request.Request(
                    url, data=_CorpoFile(f, dimensione, avanzamento), method="PUT",
                    headers={**(intestazioni or {}), "Content-Type": "application/octet-stream", "Content-Length": str(dimensione), "User-Agent": "iyokai-desktop"},
                )
                with self._apri(richiesta, TEMPO_PEZZO) as risposta:
                    risposta.read(MAX_RISPOSTA)
        except FileNotFoundError:
            raise ErroreServizio("file_mancante") from None
        except urllib.error.HTTPError as errore:
            raise ErroreServizio("caricamento_fallito", errore.code) from None
        except _ERRORI_RETE:
            raise ErroreServizio("rete_non_raggiungibile") from None
