"""
core/web/safe_http.py
=====================
`safe_get(url)`: scarica un URL scelto da un utente (feed RSS/Atom
custom, e in futuro ogni altro fetch di un URL non fidato) senza
essere usato come proxy verso indirizzi interni — SSRF (SEC-8,
SEC-18). `url_e_sicuro(url)`: lo stesso controllo senza scaricare.
Funzioni coperte: SPEC §10.8 (SEC-8, SEC-18)
"""

from __future__ import annotations

import asyncio
import ipaddress
import logging
import re
import socket
from dataclasses import dataclass
from urllib.parse import urljoin

import aiohttp
from aiohttp.abc import AbstractResolver, ResolveResult
from aiohttp.resolver import DefaultResolver
from yarl import URL

from core.codifiche import codifica_da_web

logger = logging.getLogger("iyokai.safe_http")


def _per_log(url: str) -> str:
    """L'URL senza query né frammento: nei log non finiscono mai chiavi o token passati come parametri."""
    return str(url).split("?", 1)[0].split("#", 1)[0]

ALLOWED_SCHEMES = {"http", "https"}
ALLOWED_PORTS = {80, 443}
DEFAULT_MAX_BYTES = 2_000_000
MAX_REDIRECTS = 3
REQUEST_TIMEOUT_SECONDS = 15
_REDIRECT_STATUS = {301, 302, 303, 307, 308}

# M 11.9 (LIM-51): i servizi esterni (feed, MET Norway, Wikimedia) chiedono di sapere chi li scarica,
# con un contatto. Nessuna e-mail personale: l'indirizzo del progetto.
USER_AGENT = "iYokai-bot/1.0 (+https://github.com/UwUiSky/iYokai-DS-BOT)"

# <?xml version="1.0" encoding="ISO-8859-1"?> in testa a un feed.
_ENCODING_PROLOGO_XML = re.compile(rb"""\s*<\?xml[^>]*encoding=["']([A-Za-z0-9._-]+)["']""")

# Intervalli che Python 3.11 considera ancora "globali" ma che non
# sono Internet pubblica: relay 6to4 e site-local IPv6 (deprecati).
_RETI_BLOCCATE_IN_PIU = (
    ipaddress.ip_network("192.88.99.0/24"),
    ipaddress.ip_network("fec0::/10"),
)


def _analizza(url: str) -> URL | None:
    """
    Analizza l'URL con yarl, lo stesso parser che usa aiohttp per
    connettersi: così l'host che controlliamo è proprio quello a cui
    aiohttp si collegherà. None se l'URL è malformato (BUG-20: porta
    fuori intervallo, IPv6 senza parentesi, ...).
    """
    try:
        return URL(url)
    except (ValueError, TypeError):
        return None


def _schema_e_porta_ammessi(url: str) -> bool:
    parsed = _analizza(url)
    if parsed is None or parsed.scheme not in ALLOWED_SCHEMES or not parsed.raw_host:
        return False
    return parsed.port in ALLOWED_PORTS


def _ip_e_bloccato(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    """
    Vero se l'IP non deve mai essere raggiunto da un fetch scelto da
    un utente esterno: tutto ciò che non è instradabile su Internet
    (privato, loopback, link-local con 169.254.169.254 dei metadati
    cloud, CGNAT 100.64.0.0/10, documentazione, riservato, non
    specificato) più il multicast. Un IPv4 scritto dentro un IPv6
    (::ffff:a.b.c.d) viene giudicato come l'IPv4 che contiene.
    """
    ipv4_contenuto = getattr(ip, "ipv4_mapped", None)
    if ipv4_contenuto is not None:
        ip = ipv4_contenuto
    if any(ip in rete for rete in _RETI_BLOCCATE_IN_PIU):
        return True
    return not ip.is_global or ip.is_multicast


def _indirizzo_e_bloccato(indirizzo: str) -> bool:
    """Come _ip_e_bloccato, partendo dal testo; se non è un IP valido è bloccato."""
    try:
        ip = ipaddress.ip_address(indirizzo)
    except ValueError:
        return True
    return _ip_e_bloccato(ip)


def _sembra_un_ip(host: str) -> bool:
    """
    Stesso criterio con cui aiohttp decide che un host è un IP scritto
    per esteso e quindi NON passa dal resolver: contiene ":" (IPv6) o
    è fatto solo di cifre e punti (anche forme come "2130706433" o
    "127.1", che il sistema operativo leggerebbe come 127.0.0.1).
    """
    return ":" in host or host.replace(".", "").isdigit()


def _destinazione_ammessa(url: str) -> URL | None:
    """
    Controlli che non richiedono il DNS: schema, porta e — se l'host è
    un IP scritto per esteso — che non sia un indirizzo bloccato.
    Restituisce l'URL già analizzato, o None se va rifiutato. Per i
    nomi host il controllo sugli IP lo fa _ResolverSicuro, al momento
    della connessione.
    """
    if not _schema_e_porta_ammessi(url):
        return None
    parsed = _analizza(url)
    if parsed is None or not parsed.raw_host:
        return None
    if _sembra_un_ip(parsed.raw_host) and _indirizzo_e_bloccato(parsed.raw_host):
        return None
    return parsed


class _ResolverSicuro(AbstractResolver):
    """
    SEC-18 (DNS rebinding): il resolver che aiohttp usa per
    connettersi. Risolve il nome UNA volta, scarta gli IP bloccati e
    restituisce solo quelli ammessi: il controllo e la connessione
    usano la stessa risposta DNS, quindi un nome che "cambia IP" tra
    una risoluzione e l'altra non può portare a un indirizzo interno.
    """

    def __init__(self) -> None:
        self._di_sistema = DefaultResolver()

    async def resolve(
        self, host: str, port: int = 0, family: socket.AddressFamily = socket.AF_INET
    ) -> list[ResolveResult]:
        try:
            risultati = await self._di_sistema.resolve(host, port, family)
        except ValueError as exc:
            # BUG-20: UnicodeError (sottoclasse di ValueError) per un
            # nome con un'etichetta vuota o più lunga di 63 caratteri.
            raise OSError(f"nome host non valido: {host!r}") from exc

        ammessi = [r for r in risultati if not _indirizzo_e_bloccato(r["host"])]
        if not ammessi:
            raise OSError(f"{host!r} non risolve a nessun indirizzo pubblico")
        return ammessi

    async def close(self) -> None:
        await self._di_sistema.close()


async def url_e_sicuro(url: str) -> bool:
    """
    Lo stesso controllo che safe_get applica prima di connettersi,
    senza scaricare nulla: schema, porta e almeno un IP pubblico a cui
    il nome host risolve. Un URL malformato vale False, non solleva
    mai (BUG-20). Usato da /admin-alert piattaforme feed per rifiutare subito un URL che
    non verrebbe mai scaricato.
    """
    parsed = _destinazione_ammessa(url)
    if parsed is None:
        return False
    if _sembra_un_ip(parsed.raw_host):
        return True  # IP scritto per esteso: già controllato sopra

    resolver = _ResolverSicuro()
    try:
        await resolver.resolve(parsed.raw_host, parsed.port)
    except OSError:
        return False
    finally:
        await resolver.close()
    return True


def _decodifica(corpo: bytes, charset_header: str | None) -> str:
    """
    Decodifica il corpo con la codifica dichiarata dalla risposta:
    quella dell'header Content-Type, altrimenti quella del prologo XML,
    altrimenti UTF-8. Una codifica sconosciuta o non da web ripiega su UTF-8; i byte
    non validi vengono sostituiti, mai un'eccezione.
    """
    dichiarata = charset_header
    if dichiarata is None:
        prologo = _ENCODING_PROLOGO_XML.match(corpo[:200])
        dichiarata = prologo.group(1).decode("ascii") if prologo else "utf-8"
    try:
        return corpo.decode(codifica_da_web(dichiarata), errors="replace")
    except (LookupError, UnicodeError):
        return corpo.decode("utf-8", errors="replace")


@dataclass(frozen=True)
class Scaricamento:
    """Esito di safe_get_con_etag. `testo` e' None se il server ha risposto 304."""

    testo: str | None
    etag: str | None = None
    non_modificato: bool = False


# Sessione unica per tutti gli scarichi (M 11.9): evita una connessione
# TLS nuova per ogni feed. E' legata al loop in cui e' nata: se il loop
# cambia (test, riavvio) se ne crea una nuova.
_sessione: aiohttp.ClientSession | None = None
_resolver: _ResolverSicuro | None = None
_loop_sessione: asyncio.AbstractEventLoop | None = None


async def _sessione_condivisa() -> aiohttp.ClientSession:
    global _sessione, _resolver, _loop_sessione
    ciclo = asyncio.get_running_loop()
    if _sessione is not None and not _sessione.closed and _loop_sessione is not ciclo:
        # Il loop e' cambiato: la sessione vecchia non serve piu', si chiude
        # (altrimenti resta aperta fino alla fine del processo).
        await chiudi_sessione_condivisa()
    if _sessione is None or _sessione.closed:
        _resolver = _ResolverSicuro()
        _sessione = aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(resolver=_resolver),
            headers={"User-Agent": USER_AGENT},
        )
        _loop_sessione = ciclo
    return _sessione


async def chiudi_sessione_condivisa() -> None:
    """Da chiamare allo spegnimento del bot (e nei test che la usano)."""
    global _sessione, _resolver, _loop_sessione
    sessione, resolver = _sessione, _resolver
    _sessione = _resolver = _loop_sessione = None
    if sessione is not None and not sessione.closed:
        try:
            await sessione.close()
        except RuntimeError:  # loop di un altro ciclo gia' chiuso
            sessione.detach()
    if resolver is not None:
        try:
            await resolver.close()
        except RuntimeError:
            pass


async def safe_get_con_etag(
    url: str, etag: str | None = None, *, max_bytes: int = DEFAULT_MAX_BYTES
) -> Scaricamento | None:
    """
    Come safe_get, ma con la sessione condivisa e l'ETag: se `etag` e'
    quello che il server ha ancora, risponde 304 e il risultato ha
    `non_modificato=True` e nessun testo. None = rifiuto o errore.
    """
    try:
        return await _scarica(await _sessione_condivisa(), url, max_bytes, etag)
    except RuntimeError:  # sessione chiusa mentre la si usava
        return None


async def safe_get(url: str, *, max_bytes: int = DEFAULT_MAX_BYTES) -> str | None:
    """
    Scarica il testo di `url` con protezioni SSRF: redirect Discord-
    style disattivati e seguiti a mano (al massimo MAX_REDIRECTS,
    ricontrollando ogni nuova destinazione da zero), lettura a blocchi
    con un tetto di `max_bytes` (una risposta più grande interrompe
    subito il download, non lo tronca), timeout totale sulla singola
    richiesta. Restituisce None per qualunque motivo di rifiuto o
    errore di rete — il chiamante tratta "None" come "salta questo
    giro", mai come "server risponde vuoto".
    """
    esito = await safe_get_con_etag(url, max_bytes=max_bytes)
    return None if esito is None else esito.testo


async def _scarica(
    session: aiohttp.ClientSession, url: str, max_bytes: int, etag: str | None = None
) -> Scaricamento | None:
    url_corrente = url

    for _ in range(MAX_REDIRECTS + 1):
        destinazione = _destinazione_ammessa(url_corrente)
        if destinazione is None:
            logger.warning("URL rifiutato (SSRF/schema/porta non ammessi): %s", _per_log(url_corrente))
            return None

        try:
            async with session.get(
                destinazione,
                allow_redirects=False,
                headers={"If-None-Match": etag} if etag else None,
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT_SECONDS),
            ) as risposta:
                if risposta.status in _REDIRECT_STATUS:
                    location = risposta.headers.get("Location")
                    if not location:
                        return None
                    url_corrente = urljoin(url_corrente, location)
                    continue

                if risposta.status == 304 and etag:
                    return Scaricamento(testo=None, etag=etag, non_modificato=True)

                if risposta.status != 200:
                    logger.warning("%s ha risposto con status %d.", _per_log(url_corrente), risposta.status)
                    return None

                corpo = bytearray()
                async for blocco in risposta.content.iter_chunked(8192):
                    corpo.extend(blocco)
                    if len(corpo) > max_bytes:
                        logger.warning(
                            "%s ha superato il limite di %d byte, scarico interrotto.",
                            _per_log(url_corrente),
                            max_bytes,
                        )
                        return None
                return Scaricamento(
                    testo=_decodifica(bytes(corpo), risposta.charset),
                    etag=risposta.headers.get("ETag"),
                )
        except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
            # ClientError copre anche il rifiuto di _ResolverSicuro
            # (nessun IP pubblico). ValueError (BUG-20): un Location
            # malformato fa sollevare urljoin.
            logger.warning("Impossibile scaricare %s: %s", _per_log(url_corrente), type(exc).__name__)
            return None

    logger.warning("Troppi redirect (oltre %d) per %s.", MAX_REDIRECTS, _per_log(url))
    return None


async def safe_inizio(url: str, *, max_bytes: int) -> bytes | None:
    """
    Solo i primi `max_bytes` di un file, per riconoscerne il tipo senza scaricarlo. Stessi controlli di `safe_get`,
    nessun redirect. Chiede l'intervallo con `Range`; se il server lo ignora si smette comunque al tetto e la
    connessione si chiude: il resto non entra mai in memoria. None per qualunque rifiuto o errore.
    """
    destinazione = _destinazione_ammessa(url)
    if destinazione is None:
        logger.warning("URL rifiutato (SSRF/schema/porta non ammessi): %s", _per_log(url))
        return None
    try:
        sessione = await _sessione_condivisa()
        async with sessione.request(
            "GET", destinazione, allow_redirects=False, headers={"Range": f"bytes=0-{max_bytes - 1}"},
            timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT_SECONDS),
        ) as risposta:
            if risposta.status not in (200, 206):
                logger.warning("%s ha risposto con status %d.", _per_log(url), risposta.status)
                return None
            corpo = bytearray()
            async for blocco in risposta.content.iter_chunked(8192):
                corpo.extend(blocco)
                if len(corpo) >= max_bytes:
                    break
            return bytes(corpo[:max_bytes])
    except (aiohttp.ClientError, TimeoutError, ValueError, RuntimeError) as exc:
        logger.warning("Impossibile scaricare %s: %s", _per_log(url), type(exc).__name__)
        return None


async def safe_richiesta(
    url: str,
    *,
    metodo: str = "GET",
    headers: dict[str, str] | None = None,
    json_corpo: dict | None = None,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> str | None:
    """
    GET o POST (corpo JSON) verso un servizio con chiave o intestazioni proprie (osu!, Fortnite, AniList,
    Scryfall). Stessi controlli di `safe_get` su schema, porta e indirizzi; nessun redirect, così le credenziali
    non seguono un altro indirizzo; tetto di byte e timeout. Nel log finiscono solo l'indirizzo senza query,
    lo stato e il tipo dell'errore, mai il testo dell'eccezione. None per qualunque rifiuto o errore.
    """
    destinazione = _destinazione_ammessa(url)
    if destinazione is None:
        logger.warning("URL rifiutato (SSRF/schema/porta non ammessi): %s", _per_log(url))
        return None
    try:
        sessione = await _sessione_condivisa()
        async with sessione.request(
            metodo, destinazione, allow_redirects=False, headers=headers, json=json_corpo,
            timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT_SECONDS),
        ) as risposta:
            if risposta.status != 200:
                logger.warning("%s ha risposto con status %d.", _per_log(url), risposta.status)
                return None
            corpo = bytearray()
            async for blocco in risposta.content.iter_chunked(8192):
                corpo.extend(blocco)
                if len(corpo) > max_bytes:
                    logger.warning("%s ha superato il limite di %d byte, scarico interrotto.", _per_log(url), max_bytes)
                    return None
            return _decodifica(bytes(corpo), risposta.charset)
    except (aiohttp.ClientError, TimeoutError, ValueError, RuntimeError) as exc:
        logger.warning("Impossibile scaricare %s: %s", _per_log(url), type(exc).__name__)
        return None


async def safe_richiesta_con_stato(
    url: str, *, headers: dict[str, str] | None = None, max_bytes: int = DEFAULT_MAX_BYTES, timeout_s: int = REQUEST_TIMEOUT_SECONDS,
) -> tuple[int, str | None] | None:
    """
    Come `safe_richiesta` (GET), ma dice anche lo stato: (stato, corpo) con corpo solo se lo stato è 200. Serve a chi deve
    distinguere una chiave rifiutata (401/403) da un errore passeggero. None per rifiuto dell'indirizzo, errore di rete,
    tempo scaduto o corpo oltre `max_bytes`. Nel log solo indirizzo senza query, stato e tipo dell'errore.
    """
    destinazione = _destinazione_ammessa(url)
    if destinazione is None:
        logger.warning("URL rifiutato (SSRF/schema/porta non ammessi): %s", _per_log(url))
        return None
    try:
        sessione = await _sessione_condivisa()
        async with sessione.request(
            "GET", destinazione, allow_redirects=False, headers=headers, timeout=aiohttp.ClientTimeout(total=timeout_s),
        ) as risposta:
            if risposta.status != 200:
                logger.warning("%s ha risposto con status %d.", _per_log(url), risposta.status)
                return risposta.status, None
            corpo = bytearray()
            async for blocco in risposta.content.iter_chunked(8192):
                corpo.extend(blocco)
                if len(corpo) > max_bytes:
                    logger.warning("%s ha superato il limite di %d byte, scarico interrotto.", _per_log(url), max_bytes)
                    return None
            return 200, _decodifica(bytes(corpo), risposta.charset)
    except (aiohttp.ClientError, TimeoutError, ValueError, RuntimeError) as exc:
        logger.warning("Impossibile scaricare %s: %s", _per_log(url), type(exc).__name__)
        return None


async def safe_segui_redirect(url: str, *, max_salti: int = MAX_REDIRECTS) -> str | None:
    """
    AMD-030: l'indirizzo a cui porta un accorciatore, senza leggere il corpo. Segue a mano al massimo `max_salti`
    redirect, ricontrollando ogni destinazione come `safe_get`. Restituisce l'ultimo URL (anche quello di partenza
    se non c'è redirect); None se una destinazione è rifiutata o la richiesta fallisce.
    """
    corrente = url
    try:
        sessione = await _sessione_condivisa()
        for _ in range(max_salti + 1):
            destinazione = _destinazione_ammessa(corrente)
            if destinazione is None:
                return None
            async with sessione.get(
                destinazione, allow_redirects=False, timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT_SECONDS)
            ) as risposta:
                if risposta.status not in _REDIRECT_STATUS:
                    return corrente
                dove = risposta.headers.get("Location")
                if not dove:
                    return corrente
                corrente = urljoin(corrente, dove)
        return corrente
    except (aiohttp.ClientError, TimeoutError, ValueError, RuntimeError) as exc:
        logger.warning("Redirect di %s non seguito: %s", _per_log(url), type(exc).__name__)
        return None


async def safe_primi_byte(url: str, quanti: int) -> bytes | None:
    """I primi `quanti` byte di un file, senza scaricare il resto. Nessun redirect. None per rifiuto o errore."""
    destinazione = _destinazione_ammessa(url)
    if destinazione is None:
        logger.warning("URL rifiutato (SSRF/schema/porta non ammessi): %s", _per_log(url))
        return None
    try:
        sessione = await _sessione_condivisa()
        async with sessione.get(
            destinazione, allow_redirects=False, headers={"Range": f"bytes=0-{quanti - 1}", "Accept-Encoding": "identity"},
            timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT_SECONDS),
        ) as risposta:
            if risposta.status not in (200, 206):
                logger.warning("%s ha risposto con status %d.", _per_log(url), risposta.status)
                return None
            corpo = bytearray()
            async for pezzo in risposta.content.iter_chunked(quanti):
                corpo.extend(pezzo)
                if len(corpo) >= quanti:
                    break
            return bytes(corpo[:quanti])
    except (aiohttp.ClientError, TimeoutError, ValueError, RuntimeError) as exc:
        logger.warning("Impossibile leggere %s: %s", _per_log(url), type(exc).__name__)
        return None


async def safe_richiesta_byte(url: str, *, max_bytes: int = DEFAULT_MAX_BYTES, tipo_prefisso: str = "image/") -> tuple[bytes, str] | None:
    """
    GET di un file binario (un'immagine) con gli stessi controlli di `safe_richiesta`: schema, porta e indirizzi,
    nessun redirect, tetto di byte, timeout. Restituisce (byte, tipo) solo se il tipo comincia con `tipo_prefisso`.
    """
    destinazione = _destinazione_ammessa(url)
    if destinazione is None:
        logger.warning("URL rifiutato (SSRF/schema/porta non ammessi): %s", _per_log(url))
        return None
    try:
        sessione = await _sessione_condivisa()
        async with sessione.get(
            destinazione, allow_redirects=False, timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT_SECONDS)
        ) as risposta:
            tipo = (risposta.content_type or "").lower()
            if risposta.status != 200 or not tipo.startswith(tipo_prefisso):
                logger.warning("%s ha risposto con status %d.", _per_log(url), risposta.status)
                return None
            corpo = bytearray()
            async for blocco in risposta.content.iter_chunked(8192):
                corpo.extend(blocco)
                if len(corpo) > max_bytes:
                    logger.warning("%s ha superato il limite di %d byte, scarico interrotto.", _per_log(url), max_bytes)
                    return None
            return bytes(corpo), tipo
    except (aiohttp.ClientError, TimeoutError, ValueError, RuntimeError) as exc:
        logger.warning("Impossibile scaricare %s: %s", _per_log(url), type(exc).__name__)
        return None


@dataclass(frozen=True)
class RispostaGrezza:
    stato: int
    intestazioni: dict[str, str]  # chiavi in minuscolo
    sha256: str  # impronta esadecimale del corpo letto ("" se non richiesta)
    byte: int  # byte letti


async def safe_richiesta_grezza(
    url: str, *, metodo: str = "GET", headers: dict[str, str] | None = None, corpo: bytes | None = None,
    max_bytes: int = DEFAULT_MAX_BYTES, calcola_sha256: bool = False, timeout_s: int = 60,
) -> RispostaGrezza | None:
    """
    Per gli spazi S3 scelti dagli admin (D167): HEAD/GET/PUT/DELETE firmati. Stessi controlli di `safe_richiesta` (schema, porta,
    indirizzi pubblici dal resolver sicuro), nessun redirect (la firma non segue un altro indirizzo), corpo letto a pezzi con tetto
    (oltre `max_bytes` = None) e, se chiesto, impronta SHA-256 calcolata in streaming. Nel log solo l'indirizzo senza query.
    """
    import hashlib

    destinazione = _destinazione_ammessa(url) if url.lower().startswith("https://") else None  # le firme viaggiano solo cifrate
    if destinazione is None:
        logger.warning("URL rifiutato (SSRF/schema/porta non ammessi): %s", _per_log(url))
        return None
    try:
        sessione = await _sessione_condivisa()
        async with sessione.request(
            metodo, destinazione, allow_redirects=False, headers=headers, data=corpo,
            timeout=aiohttp.ClientTimeout(total=timeout_s),
        ) as risposta:
            h = hashlib.sha256()
            letti = 0
            if metodo != "HEAD":
                async for blocco in risposta.content.iter_chunked(65536):
                    letti += len(blocco)
                    if letti > max_bytes:
                        logger.warning("%s ha superato il limite di %d byte.", _per_log(url), max_bytes)
                        return None
                    if calcola_sha256:
                        h.update(blocco)
            return RispostaGrezza(risposta.status, {k.lower(): v for k, v in risposta.headers.items()},
                                  h.hexdigest() if calcola_sha256 else "", letti)
    except (aiohttp.ClientError, TimeoutError, ValueError, RuntimeError) as exc:
        logger.warning("Richiesta non riuscita verso %s: %s", _per_log(url), type(exc).__name__)
        return None
