"""
core/app/web_push_logic.py
==========================
Regole pure delle notifiche dell'app web (Web Push): l'indirizzo dato dal browser è di un servizio conosciuto, il testo si cifra
per quel solo dispositivo (RFC 8291, aes128gcm: Apple, Google e Mozilla non lo leggono) e la richiesta si firma con la chiave del
bot (VAPID, RFC 8292), ricavata da `WEB_PANEL_SECRET_KEY`: nessun segreto in più da impostare.
Funzioni coperte: SPEC D.21 (D230)
"""

from __future__ import annotations

import base64
import binascii
import json
import os
import re
import time
from urllib.parse import urlsplit

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

# Il bot scrive solo a questi: un indirizzo qualsiasi farebbe del bot un ponte verso reti altrui.
SERVIZI = ("push.apple.com", "fcm.googleapis.com", "push.services.mozilla.com", "notify.windows.com")
MAX_INDIRIZZO = 1000
MAX_TITOLO = 60
MAX_TESTO = 140
DURATA_FIRMA = 12 * 3600  # secondi: il massimo ammesso è 24 ore
_BLOCCO = 4096
_ORDINE_P256 = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
_B64 = re.compile(r"^[A-Za-z0-9_-]+$")


def b64(dati: bytes) -> str:
    return base64.urlsafe_b64encode(dati).rstrip(b"=").decode()


def da_b64(testo: object, lunghezza: int) -> bytes | None:
    """I byte di un base64url della lunghezza giusta, altrimenti None."""
    if not isinstance(testo, str) or len(testo) > 200 or not _B64.match(testo.rstrip("=")):
        return None
    try:
        dati = base64.urlsafe_b64decode(testo.rstrip("=") + "=" * (-len(testo.rstrip("=")) % 4))
    except (binascii.Error, ValueError):
        return None
    return dati if len(dati) == lunghezza else None


def indirizzo_valido(indirizzo: object) -> bool:
    if not isinstance(indirizzo, str) or len(indirizzo) > MAX_INDIRIZZO or not indirizzo.isascii() or not indirizzo.isprintable():
        return False
    try:
        parti = urlsplit(indirizzo)
        porta = parti.port
    except ValueError:
        return False
    host = parti.hostname or ""
    if parti.scheme != "https" or porta is not None or "@" in parti.netloc or "\\" in indirizzo or " " in indirizzo:
        return False
    return any(host == s or host.endswith("." + s) for s in SERVIZI)


def _punto(dati: bytes) -> ec.EllipticCurvePublicKey:
    return ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), dati)


def iscrizione_valida(indirizzo: object, chiave: object, segreto: object) -> bool:
    """Indirizzo di un servizio conosciuto, chiave che è davvero un punto della curva e segreto di 16 byte."""
    punto = da_b64(chiave, 65)
    if not indirizzo_valido(indirizzo) or punto is None or da_b64(segreto, 16) is None:
        return False
    try:
        _punto(punto)
    except ValueError:
        return False
    return True


def chiave_del_bot(segreto_pannello: str) -> ec.EllipticCurvePrivateKey:
    """Sempre la stessa per lo stesso `WEB_PANEL_SECRET_KEY`. Se quello cambia, i telefoni si iscrivono di nuovo aprendo l'app."""
    grezzo = HKDF(hashes.SHA256(), 48, None, b"iyokai web push vapid v1").derive(segreto_pannello.encode())
    return ec.derive_private_key(int.from_bytes(grezzo, "big") % (_ORDINE_P256 - 1) + 1, ec.SECP256R1())


def punto_pubblico(chiave: ec.EllipticCurvePrivateKey) -> bytes:
    return chiave.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)


def intestazione_firma(chiave: ec.EllipticCurvePrivateKey, indirizzo: str, contatto: str, adesso: float | None = None) -> str:
    """`Authorization` per il servizio di quell'indirizzo: dice chi manda e fino a quando vale."""
    parti = urlsplit(indirizzo)
    corpo = {"aud": f"https://{parti.hostname}", "exp": int((time.time() if adesso is None else adesso) + DURATA_FIRMA), "sub": contatto}
    da_firmare = ".".join(b64(json.dumps(x, separators=(",", ":")).encode()) for x in ({"typ": "JWT", "alg": "ES256"}, corpo))
    r, s = decode_dss_signature(chiave.sign(da_firmare.encode(), ec.ECDSA(hashes.SHA256())))
    return f"vapid t={da_firmare}.{b64(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))}, k={b64(punto_pubblico(chiave))}"


def cifra(testo: bytes, chiave_telefono: str, segreto_telefono: str, *, sale: bytes | None = None, effimera=None) -> bytes:
    """Il corpo della richiesta, leggibile solo da quel dispositivo. `sale` ed `effimera` si danno solo nelle prove."""
    punto, segreto = da_b64(chiave_telefono, 65), da_b64(segreto_telefono, 16)
    if punto is None or segreto is None:
        raise ValueError("iscrizione_non_valida")
    if len(testo) > _BLOCCO - 103:  # 86 di testata, 16 di controllo, 1 di fine
        raise ValueError("notifica_troppo_lunga")
    sale = os.urandom(16) if sale is None else sale
    effimera = ec.generate_private_key(ec.SECP256R1()) if effimera is None else effimera
    mio = punto_pubblico(effimera)
    comune = effimera.exchange(ec.ECDH(), _punto(punto))
    base = HKDF(hashes.SHA256(), 32, segreto, b"WebPush: info\0" + punto + mio).derive(comune)
    chiave = HKDF(hashes.SHA256(), 16, sale, b"Content-Encoding: aes128gcm\0").derive(base)
    nonce = HKDF(hashes.SHA256(), 12, sale, b"Content-Encoding: nonce\0").derive(base)
    return sale + _BLOCCO.to_bytes(4, "big") + bytes([len(mio)]) + mio + AESGCM(chiave).encrypt(nonce, testo + b"\x02", None)


def messaggio(autore: str | None, canale: str | None, testo: str | None) -> bytes:
    """Cosa mostra la notifica: come l'app Android (`TestoNotifica`). Testo di altre persone: troncato e senza caratteri di controllo."""
    titolo = " · ".join(x for x in (autore or "iYokai", f"#{canale}" if canale else "") if x)
    pulito = "".join(c for c in testo or "" if c.isprintable() or c == "\n")
    return json.dumps({"titolo": titolo[:MAX_TITOLO], "testo": pulito[:MAX_TESTO]}, ensure_ascii=False).encode()
