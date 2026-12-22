"""
core/anticheat/ac_spazio.py
===========================
Lo spazio S3 compatibile (R2, B2, MinIO, S3) che il server che ospita sceglie per le registrazioni dei tornei (D167): controlli di
ciò che l'admin scrive, credenziali cifrate (`core/oauth_crypto`, legate al server), URL firmati a tempo per caricare e leggere un
pezzo, richieste firmate del servizio (HEAD, GET con impronta in streaming, DELETE) e prova di collegamento. L'indirizzo è scelto da
un utente: solo https, mai IP né nomi interni, DNS controllato dal resolver sicuro di `core/web/safe_http.py`. Chiave e segreto non
tornano mai indietro e non finiscono in log né in errori.
Funzioni coperte: SPEC D.17 (#108, D167)
Dipende da: core/web/s3_firma.py, core/web/safe_http.py, core/web/oauth_crypto.py
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import logging
import re
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone

from core import s3_firma as firma
from core import safe_http
from core.iyokai_ac_logic import ErroreAC

logger = logging.getLogger("iyokai.ac")

SCADENZA_URL_S = 15 * 60
MAX_BYTE_PEZZO = 512 * 1024 * 1024  # un pezzo da 2 minuti pesa molto meno: oltre questo non si firma
_HOST = re.compile(r"^(?=.{4,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")
_BUCKET = re.compile(r"^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$")
_REGIONE = re.compile(r"^[a-z0-9-]{2,30}$")
_CREDENZIALE = re.compile(r"^[\x21-\x7e]{8,128}$")  # ASCII stampabile senza spazi


@dataclass(frozen=True)
class Spazio:
    host: str
    regione: str
    bucket: str
    chiave: str
    segreto: str
    vincola: bool = True  # il servizio regge Content-Length e SHA-256 nella firma

    def __repr__(self) -> str:  # mai chiave né segreto in un log
        return f"Spazio(host={self.host!r}, bucket={self.bucket!r})"


def valida_endpoint(testo: object) -> str:
    """L'host dell'indirizzo scritto dall'admin (`https://s3.esempio.org` o solo `s3.esempio.org`). Altro = `ac_spazio_endpoint`."""
    grezzo = testo.strip().lower() if isinstance(testo, str) else ""
    if grezzo.startswith("https://"):
        grezzo = grezzo[8:]
    grezzo = grezzo.rstrip("/")
    if grezzo.endswith(":443"):
        grezzo = grezzo[:-4]
    if not _HOST.match(grezzo) or grezzo.split(".")[-1].isdigit() or grezzo.endswith((".local", ".internal", ".localhost", ".lan")):
        raise ErroreAC("ac_spazio_endpoint")
    return grezzo


def valida_campi(endpoint: object, regione: object, bucket: object, chiave: object, segreto: object) -> tuple[str, str, str, str, str]:
    host = valida_endpoint(endpoint)
    regione = regione.strip().lower() if isinstance(regione, str) else ""
    bucket = bucket.strip() if isinstance(bucket, str) else ""
    if not _REGIONE.match(regione):
        raise ErroreAC("ac_spazio_regione")
    if not _BUCKET.match(bucket) or ".." in bucket:
        raise ErroreAC("ac_spazio_bucket")
    chiave = chiave.strip() if isinstance(chiave, str) else ""
    segreto = segreto.strip() if isinstance(segreto, str) else ""
    if not _CREDENZIALE.match(chiave) or not _CREDENZIALE.match(segreto):
        raise ErroreAC("ac_spazio_credenziali")
    return host, regione, bucket, chiave, segreto


def _chiave_cifratura() -> str:
    from core.config import config

    valore = getattr(config, "OAUTH_ENCRYPTION_KEY", "")
    if not valore:
        raise ErroreAC("ac_spazio_senza_cifratura")
    return valore


def _aad(guild_id: int) -> bytes:
    return f"tornei-spazio:{guild_id}".encode()


def cifra(guild_id: int, valore: str) -> str:
    from core.oauth_crypto import encrypt_token

    return encrypt_token(valore, _chiave_cifratura(), aad=_aad(guild_id))


def da_riga(riga) -> Spazio:
    """Lo spazio con le credenziali in chiaro, solo in memoria e solo per una richiesta. Cifratura rotta = `ac_spazio_illeggibile`."""
    from core.oauth_crypto import decrypt_token

    try:
        k = _chiave_cifratura()
        return Spazio(riga["endpoint"], riga["regione"], riga["bucket"], decrypt_token(riga["chiave_cifrata"], k, aad=_aad(riga["guild_id"])),
                      decrypt_token(riga["segreto_cifrato"], k, aad=_aad(riga["guild_id"])), bool(riga["vincola"]))
    except ErroreAC:
        raise
    except Exception:  # noqa: BLE001 - nessun dettaglio della cifratura esce
        raise ErroreAC("ac_spazio_illeggibile") from None


def base64_sha(esadecimale: str) -> str:
    return base64.b64encode(bytes.fromhex(esadecimale)).decode()


def sha_da_base64(testo: str) -> str | None:
    try:
        grezzo = base64.b64decode(testo, validate=True)
    except (binascii.Error, ValueError):
        return None
    return grezzo.hex() if len(grezzo) == 32 else None


# ---------------------------------------------------------------- URL e richieste firmate
def _percorso(spazio: Spazio, oggetto: str) -> str:
    return f"/{spazio.bucket}/{oggetto}"


def url_per_caricare(spazio: Spazio, oggetto: str, byte: int, sha256: str, ora: datetime | None = None) -> tuple[str, dict[str, str]]:
    """`(url, intestazioni da mandare)`: PUT di UN oggetto, 15 minuti; con `vincola` la firma lega la dimensione e l'impronta SHA-256."""
    ora = ora or datetime.now(timezone.utc)
    extra: dict[str, str] = {}
    if spazio.vincola:
        extra = {"content-length": str(int(byte)), "x-amz-checksum-sha256": base64_sha(sha256)}
    url = firma.url_firmato("PUT", "https", spazio.host, _percorso(spazio, oggetto), spazio.chiave, spazio.segreto, spazio.regione, ora,
                            SCADENZA_URL_S, firmate=extra)
    return url, {k: v for k, v in extra.items() if k != "content-length"}  # la lunghezza la manda da solo ogni client HTTP


def url_per_leggere(spazio: Spazio, oggetto: str, ora: datetime | None = None) -> str:
    return firma.url_firmato("GET", "https", spazio.host, _percorso(spazio, oggetto), spazio.chiave, spazio.segreto, spazio.regione,
                             ora or datetime.now(timezone.utc), SCADENZA_URL_S)


async def _chiama(spazio: Spazio, metodo: str, oggetto: str, *, corpo: bytes | None = None, extra: dict[str, str] | None = None,
                  calcola_sha256: bool = False, max_bytes: int = 1_000_000, timeout_s: int = 60):
    percorso = _percorso(spazio, oggetto)
    hash_corpo = hashlib.sha256(corpo or b"").hexdigest()
    intestazioni = firma.intestazioni_firmate(metodo, spazio.host, percorso, {}, spazio.chiave, spazio.segreto, spazio.regione,
                                              datetime.now(timezone.utc), hash_corpo, extra)
    url = f"https://{spazio.host}{firma._codifica(percorso, barra=True)}"
    return await safe_http.safe_richiesta_grezza(url, metodo=metodo, headers=intestazioni, corpo=corpo, max_bytes=max_bytes,
                                                 calcola_sha256=calcola_sha256, timeout_s=timeout_s)


async def endpoint_raggiungibile(spazio: Spazio) -> bool:
    """Il nome risolve solo a indirizzi pubblici (stesso controllo del download dei link)."""
    return await safe_http.url_e_sicuro(f"https://{spazio.host}/")


async def leggi_oggetto(spazio: Spazio, oggetto: str, byte_attesi: int) -> tuple[str, str]:
    """
    Controllo diretto di ciò che il giocatore ha caricato (non di ciò che dichiara). Ritorna `(esito, sha256 reale)`:
    `ok` | `dimensione` (il peso non è quello firmato) | `assente`. Con la firma vincolante si legge l'impronta che il servizio ha già
    verificato (HEAD con `x-amz-checksum-mode`); altrimenti si scarica l'oggetto in streaming con tetto e si calcola lo SHA-256.
    Rete o servizio che non rispondono = `ErroreAC("ac_verifica_non_riuscita")` (si riprova, niente decisioni).
    """
    testa = await _chiama(spazio, "HEAD", oggetto, extra={"x-amz-checksum-mode": "ENABLED"})
    if testa is None or testa.stato >= 500 or testa.stato in (401, 403, 429):
        raise ErroreAC("ac_verifica_non_riuscita")
    if testa.stato == 404:
        return "assente", ""
    if testa.stato != 200:
        raise ErroreAC("ac_verifica_non_riuscita")
    try:
        peso = int(testa.intestazioni.get("content-length", "-1"))
    except ValueError:
        peso = -1
    if peso != byte_attesi:
        return "dimensione", ""
    if spazio.vincola:
        sha = sha_da_base64(testa.intestazioni.get("x-amz-checksum-sha256", ""))
        if sha:
            return "ok", sha
    scarica = await _chiama(spazio, "GET", oggetto, calcola_sha256=True, max_bytes=byte_attesi + 1, timeout_s=600)
    if scarica is None or scarica.stato != 200:
        raise ErroreAC("ac_verifica_non_riuscita")
    return ("ok", scarica.sha256) if scarica.byte == byte_attesi else ("dimensione", "")


async def cancella_oggetto(spazio: Spazio, oggetto: str) -> bool:
    """True se l'oggetto non c'è più (cancellato o già assente). False = riprovare dopo."""
    risposta = await _chiama(spazio, "DELETE", oggetto)
    return risposta is not None and risposta.stato in (200, 202, 204, 404)


async def prova_collegamento(spazio: Spazio) -> tuple[bool, bool]:
    """
    Scrive, rilegge e cancella un oggettino di prova. Ritorna `(funziona, vincola)`. `vincola` è vero solo se il servizio accetta l'impronta
    giusta e RIFIUTA quella sbagliata: allora la firma può legare dimensione e SHA-256 e il servizio si fida dell'impronta che legge.
    """
    if not await endpoint_raggiungibile(spazio):
        return False, False
    nome = f"_prova/{secrets.token_hex(8)}"
    corpo = b"iyokai"
    sha = hashlib.sha256(corpo).hexdigest()
    giusta = {"x-amz-checksum-sha256": base64_sha(sha)}
    sbagliata = {"x-amz-checksum-sha256": base64_sha("0" * 64)}
    vincola = False
    try:
        r = await _chiama(spazio, "PUT", nome, corpo=corpo, extra=giusta)
        if r is not None and r.stato in (200, 201):
            vincola = True
            falsa = await _chiama(spazio, "PUT", nome + "x", corpo=corpo, extra=sbagliata)
            if falsa is not None and falsa.stato in (200, 201):
                vincola = False
                await _chiama(spazio, "DELETE", nome + "x")
        else:
            r = await _chiama(spazio, "PUT", nome, corpo=corpo)
            if r is None or r.stato not in (200, 201):
                return False, False
        testa = await _chiama(spazio, "HEAD", nome)
        letto = testa is not None and testa.stato == 200 and testa.intestazioni.get("content-length") == str(len(corpo))
        await _chiama(spazio, "DELETE", nome)
        return letto, vincola and letto
    except Exception:  # noqa: BLE001 - nessun dettaglio: la prova è «sì» o «no»
        logger.warning("Prova dello spazio S3 non riuscita.", exc_info=False)
        return False, False
