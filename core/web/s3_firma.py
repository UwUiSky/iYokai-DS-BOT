"""
core/web/s3_firma.py
====================
Firma AWS Signature Version 4 scritta a mano (solo la libreria standard) per parlare con uno spazio S3 compatibile (R2, B2, MinIO,
S3): intestazione `Authorization` per le richieste del servizio (HEAD, GET, DELETE, PUT di prova) e URL firmati a tempo (query string)
per il PUT del giocatore e il GET del moderatore. I vettori di prova ufficiali di AWS stanno in `tests/test_s3_firma.py`.
Funzioni coperte: SPEC D.17 (#108, D167)
"""

from __future__ import annotations

import hashlib
import hmac
from datetime import datetime, timezone
from urllib.parse import quote

ALGORITMO = "AWS4-HMAC-SHA256"
PAYLOAD_NON_FIRMATO = "UNSIGNED-PAYLOAD"
SHA_VUOTO = hashlib.sha256(b"").hexdigest()
SCADENZA_MASSIMA_S = 7 * 86400  # il tetto di AWS per un URL firmato


def _hmac(chiave: bytes, messaggio: str) -> bytes:
    return hmac.new(chiave, messaggio.encode("utf-8"), hashlib.sha256).digest()


def _codifica(testo: str, *, barra: bool = False) -> str:
    """Codifica percentuale di AWS: solo `A-Za-z0-9-_.~` restano com'è (la barra solo nei percorsi)."""
    return quote(testo, safe="/-_.~" if barra else "-_.~")


def data_amz(ora: datetime) -> tuple[str, str]:
    """`(AAAAMMGGTHHMMSSZ, AAAAMMGG)` in UTC."""
    ora = ora.astimezone(timezone.utc)
    return ora.strftime("%Y%m%dT%H%M%SZ"), ora.strftime("%Y%m%d")


def chiave_di_firma(segreto: str, giorno: str, regione: str, servizio: str = "s3") -> bytes:
    k = _hmac(("AWS4" + segreto).encode("utf-8"), giorno)
    for parte in (regione, servizio, "aws4_request"):
        k = _hmac(k, parte)
    return k


def _query_canonica(query: dict[str, str]) -> str:
    coppie = sorted((_codifica(str(k)), _codifica(str(v))) for k, v in query.items())
    return "&".join(f"{k}={v}" for k, v in coppie)


def _intestazioni_canoniche(intestazioni: dict[str, str]) -> tuple[str, str]:
    """`(blocco, nomi firmati)`: nomi minuscoli ordinati, valori senza spazi doppi né ai bordi."""
    voci = sorted((k.strip().lower(), " ".join(str(v).split())) for k, v in intestazioni.items())
    return "".join(f"{k}:{v}\n" for k, v in voci), ";".join(k for k, _ in voci)


def richiesta_canonica(metodo: str, percorso: str, query: dict[str, str], intestazioni: dict[str, str], payload_hash: str) -> tuple[str, str]:
    blocco, firmate = _intestazioni_canoniche(intestazioni)
    testo = "\n".join((metodo.upper(), _codifica(percorso, barra=True), _query_canonica(query), blocco, firmate, payload_hash))
    return testo, firmate


def firma(metodo: str, percorso: str, query: dict[str, str], intestazioni: dict[str, str], payload_hash: str, segreto: str,
          regione: str, ora: datetime, servizio: str = "s3") -> tuple[str, str]:
    """`(firma esadecimale, nomi delle intestazioni firmate)`."""
    canonica, firmate = richiesta_canonica(metodo, percorso, query, intestazioni, payload_hash)
    amz, giorno = data_amz(ora)
    ambito = f"{giorno}/{regione}/{servizio}/aws4_request"
    da_firmare = "\n".join((ALGORITMO, amz, ambito, hashlib.sha256(canonica.encode("utf-8")).hexdigest()))
    return hmac.new(chiave_di_firma(segreto, giorno, regione, servizio), da_firmare.encode("utf-8"), hashlib.sha256).hexdigest(), firmate


def intestazioni_firmate(metodo: str, host: str, percorso: str, query: dict[str, str], chiave: str, segreto: str, regione: str,
                         ora: datetime, payload_hash: str = SHA_VUOTO, extra: dict[str, str] | None = None) -> dict[str, str]:
    """Le intestazioni da mandare per una richiesta del servizio: `Host`, `x-amz-date`, `x-amz-content-sha256`, le `extra` e `Authorization`."""
    amz, giorno = data_amz(ora)
    tutte = {**(extra or {}), "host": host, "x-amz-content-sha256": payload_hash, "x-amz-date": amz}
    firma_esadecimale, firmate = firma(metodo, percorso, query, tutte, payload_hash, segreto, regione, ora)
    tutte["Authorization"] = (f"{ALGORITMO} Credential={chiave}/{giorno}/{regione}/s3/aws4_request,"
                              f"SignedHeaders={firmate},Signature={firma_esadecimale}")
    return tutte


def url_firmato(metodo: str, schema: str, host: str, percorso: str, chiave: str, segreto: str, regione: str, ora: datetime,
                scadenza_s: int, firmate: dict[str, str] | None = None, query: dict[str, str] | None = None) -> str:
    """
    URL con la firma nella query (`X-Amz-Signature`), valido `scadenza_s` secondi (1-7 giorni al massimo). `firmate` sono intestazioni
    che chi usa l'URL deve mandare uguali (es. `content-length`, `x-amz-checksum-sha256`): nella firma entrano con `host`.
    """
    scadenza_s = max(1, min(int(scadenza_s), SCADENZA_MASSIMA_S))  # mai oltre il tetto di AWS
    amz, giorno = data_amz(ora)
    intestazioni = {**(firmate or {}), "host": host}
    _, nomi = _intestazioni_canoniche(intestazioni)
    q = {**(query or {}), "X-Amz-Algorithm": ALGORITMO, "X-Amz-Credential": f"{chiave}/{giorno}/{regione}/s3/aws4_request",
         "X-Amz-Date": amz, "X-Amz-Expires": str(int(scadenza_s)), "X-Amz-SignedHeaders": nomi}
    firma_esadecimale, _ = firma(metodo, percorso, q, intestazioni, PAYLOAD_NON_FIRMATO, segreto, regione, ora)
    return f"{schema}://{host}{_codifica(percorso, barra=True)}?{_query_canonica(q)}&X-Amz-Signature={firma_esadecimale}"
