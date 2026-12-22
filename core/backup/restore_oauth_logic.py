"""
core/backup/restore_oauth_logic.py
==================================
Logica del restore utenti via OAuth2: costruzione dell'URL di
autorizzazione e dello "state" firmato che lo accompagna, senza
chiamate di rete (quelle vivono in core/backup/restore_orchestrator.py).
I nonce dei link usati stanno nel database (tabella `restore_nonce`).
Funzioni coperte: SPEC §11.11 (SEC-3, SEC-19, BUG-21)

Lo state torna alla callback INVARIATO, quindi chiunque può leggerlo o
scriverne uno a mano. Per questo:
- è FIRMATO (HMAC-SHA256) con una chiave derivata (HKDF) da
  OAUTH_ENCRYPTION_KEY: senza la chiave non si costruisce uno state
  valido;
- ha una SCADENZA (STATE_TTL_SECONDS) e un NONCE: il link funziona una
  volta sola, e viene consumato solo quando il restore è riuscito;
- contiene l'ID del DESTINATARIO PREVISTO del link. Non è l'identità:
  quella si scopre solo dopo lo scambio del code, con `GET /users/@me`
  (core/backup/restore_orchestrator.py). Lo state dice solo "per chi era" il
  link, e la callback rifiuta se chi ha autorizzato è un altro.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from urllib.parse import urlencode

import asyncpg
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from core.json_sicuro import carica_json
from core.confronto_sicuro import uguali

logger = logging.getLogger("iyokai.restore_oauth_logic")

DISCORD_AUTHORIZE_URL = "https://discord.com/oauth2/authorize"
OAUTH_SCOPES = "identify guilds.join"

# BUG-21: il link arriva in DM e viene aperto quando l'utente lo legge,
# anche giorni dopo — unica costante per la durata.
STATE_TTL_SECONDS = 7 * 24 * 60 * 60
_HKDF_INFO = b"iyokai-restore-state-v1"

# I nonce dei link (usati o in corso) stanno nel database (tabella `restore_nonce`): dopo un riavvio un link già
# usato resta bloccato, e due bot insieme non lo usano due volte. Un link «in corso» da più di 5 minuti (il processo
# è morto a metà) si può riprendere.
RIPRESA_IN_CORSO_SECONDI = 5 * 60


class RestoreStateSigningError(RuntimeError):
    """OAUTH_ENCRYPTION_KEY non configurata o non valida — senza una
    chiave non si può firmare né verificare lo state, quindi il
    restore via OAuth2 resta disattivato (stesso principio di
    OAuthEncryptionNotConfigured in core/web/oauth_crypto.py)."""


@dataclass(frozen=True)
class RestoreState:
    source_guild_id: int
    target_guild_id: int
    # SEC-19: a chi è stato mandato il link (non è l'identità: vedi il
    # docstring del modulo).
    user_id: int
    # Compilati da decode_and_verify_state; non contano nel confronto
    # tra due state.
    nonce: str = field(default="", compare=False)
    expires_at: float = field(default=0.0, compare=False)


def _derive_signing_key(oauth_encryption_key_b64: str) -> bytes:
    """La chiave che firma i link nuovi: la prima dell'elenco (la più recente)."""
    if not oauth_encryption_key_b64:
        raise RestoreStateSigningError(
            "OAUTH_ENCRYPTION_KEY non è impostata: il restore utenti via "
            "OAuth2 (SPEC.md §11.11) resta disattivato finché non viene "
            "configurata."
        )
    prima = next((p.strip() for p in oauth_encryption_key_b64.split(",") if p.strip()), "")
    try:
        chiave_base = base64.urlsafe_b64decode(prima)
    except Exception as exc:
        raise RestoreStateSigningError("OAUTH_ENCRYPTION_KEY non è una stringa base64 valida.") from exc

    hkdf = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=_HKDF_INFO)
    return hkdf.derive(chiave_base)


def _chiavi_di_verifica(oauth_encryption_key_b64: str) -> list[bytes]:
    """Tutte le chiavi dell'elenco (come oauth_crypto): i link mandati prima di una rotazione restano validi."""
    chiavi = []
    for parte in (oauth_encryption_key_b64 or "").split(","):
        if not parte.strip():
            continue
        try:
            chiavi.append(_derive_signing_key(parte))
        except RestoreStateSigningError:
            continue  # una parte rovinata non ferma le altre
    return chiavi


async def riserva_nonce(state: RestoreState, *, now: float | None = None) -> bool:
    """
    Prenota il link per la callback che lo sta elaborando: una riga con INSERT ... ON CONFLICT, una volta sola.
    False se il link è già andato a buon fine, se un'altra callback lo sta usando adesso o se il database non
    risponde (meglio un link «già usato» che uno usato due volte). Chi riceve True DEVE poi chiamare rilascia_nonce.
    """
    from core.database import db

    adesso = datetime.fromtimestamp(now if now is not None else time.time(), timezone.utc)
    scade = datetime.fromtimestamp(max(state.expires_at, adesso.timestamp()), timezone.utc)
    try:
        preso = await db.pool.fetchval(
            """
            INSERT INTO restore_nonce (nonce, stato, preso_il, scade_il) VALUES ($1, 'in_corso', $2, $3)
            ON CONFLICT (nonce) DO UPDATE SET preso_il = EXCLUDED.preso_il
                WHERE restore_nonce.stato = 'in_corso' AND restore_nonce.preso_il < $2 - make_interval(secs => $4)
            RETURNING 1
            """,
            state.nonce, adesso, scade, float(RIPRESA_IN_CORSO_SECONDI),
        )
    except (asyncpg.PostgresError, OSError):
        logger.warning("Nonce del ripristino non prenotabile: link rifiutato.", exc_info=True)
        return False
    return preso is not None


async def rilascia_nonce(state: RestoreState, *, consumato: bool) -> None:
    """
    Chiude la prenotazione fatta da riserva_nonce. `consumato=True`
    solo se il restore è riuscito: da quel momento il link non funziona
    più. Con False (errore temporaneo, account sbagliato) il link resta
    utilizzabile (BUG-21). Se il database non risponde la riga «in corso» si libera da sola dopo 5 minuti.
    """
    from core.database import db

    try:
        if consumato:
            await db.pool.execute("UPDATE restore_nonce SET stato = 'usato' WHERE nonce = $1", state.nonce)
        else:
            await db.pool.execute("DELETE FROM restore_nonce WHERE nonce = $1 AND stato = 'in_corso'", state.nonce)
    except (asyncpg.PostgresError, OSError):
        logger.warning("Nonce del ripristino non aggiornato.", exc_info=True)


def encode_state(state: RestoreState, signing_key_b64: str, *, now: float | None = None) -> str:
    """
    `base64(payload_json) + "." + HMAC-SHA256(payload_json)`. Il
    payload contiene origine, destinazione, destinatario previsto,
    scadenza e un nonce nuovo a ogni chiamata.
    """
    ora = now if now is not None else time.time()
    nonce = base64.urlsafe_b64encode(os.urandom(16)).decode("ascii").rstrip("=")
    payload = {
        "source_guild_id": state.source_guild_id,
        "target_guild_id": state.target_guild_id,
        "user_id": state.user_id,
        "expires_at": ora + STATE_TTL_SECONDS,
        "nonce": nonce,
    }
    payload_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    payload_b64 = base64.urlsafe_b64encode(payload_bytes).decode("ascii")

    chiave = _derive_signing_key(signing_key_b64)
    firma = hmac.new(chiave, payload_bytes, hashlib.sha256).hexdigest()

    return f"{payload_b64}.{firma}"


def decode_and_verify_state(
    raw: str, signing_key_b64: str, *, now: float | None = None
) -> RestoreState | None:
    """
    None se lo state è malformato, la firma non torna o è scaduto — un
    callback con uno state così va trattato come non valido, mai
    sollevare un'eccezione: potrebbe essere un tentativo di
    manomissione o semplicemente un link vecchio. Verificare NON
    consuma il link: l'uso singolo passa da riserva_nonce e
    rilascia_nonce.
    """
    if "." not in raw:
        return None
    payload_b64, _, firma_ricevuta = raw.partition(".")

    try:
        payload_bytes = base64.urlsafe_b64decode(payload_b64 + "=" * (-len(payload_b64) % 4))
    except Exception:
        return None

    chiavi = _chiavi_di_verifica(signing_key_b64)
    if not chiavi:
        return None

    # Confronto su bytes: su str, compare_digest solleva TypeError se
    # la firma ricevuta contiene caratteri non ASCII (era un HTTP 500).
    firma_valida = False
    for chiave in chiavi:  # senza uscita anticipata: stesso lavoro a prescindere dalla chiave giusta
        firma_attesa = hmac.new(chiave, payload_bytes, hashlib.sha256).hexdigest()
        if uguali(firma_attesa, firma_ricevuta):
            firma_valida = True
    if not firma_valida:
        return None

    try:
        payload = carica_json(payload_bytes)
        source_guild_id = int(payload["source_guild_id"])
        target_guild_id = int(payload["target_guild_id"])
        user_id = int(payload["user_id"])
        expires_at = float(payload["expires_at"])
        nonce = str(payload["nonce"])
    except (KeyError, TypeError, ValueError):
        return None

    ora = now if now is not None else time.time()
    if expires_at <= ora:
        return None

    return RestoreState(
        source_guild_id=source_guild_id,
        target_guild_id=target_guild_id,
        user_id=user_id,
        nonce=nonce,
        expires_at=expires_at,
    )


def build_authorize_url(
    client_id: str,
    redirect_uri: str,
    source_guild_id: int,
    target_guild_id: int,
    user_id: int,
    signing_key_b64: str,
) -> str:
    """
    URL da mandare in DM all'utente `user_id` da ripristinare —
    cliccandolo, autorizza iYokai a: leggere la sua identità
    (`identify`) e aggiungerlo a un server (`guilds.join`, richiede che
    iYokai Main abbia i permessi di gestione membri nel server di
    destinazione). Il link funziona solo per quell'utente (SEC-19).
    """
    state = encode_state(
        RestoreState(
            source_guild_id=source_guild_id, target_guild_id=target_guild_id, user_id=user_id
        ),
        signing_key_b64,
    )
    query = urlencode(
        {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": OAUTH_SCOPES,
            "state": state,
        }
    )
    return f"{DISCORD_AUTHORIZE_URL}?{query}"
