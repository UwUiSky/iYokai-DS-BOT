"""
core/sicurezza/account_segnali.py
=================================
D183: IP e impronta del dispositivo di chi si verifica dal sito o dal programma Desktop, per riconoscere i secondi
account dei bannati. Salvati CIFRATI (AES-256-GCM, chiave `VERIFY_IP_ENCRYPTION_KEY`, fuori dal database) con
un'impronta HMAC per il confronto. Li vede SOLO il proprietario del bot (`/owner system segnali-account`): mai i
server, mai i log, mai le eccezioni (nei log finisce al massimo il tipo dell'errore). Senza chiave non si salva niente.
Funzioni coperte: D183 (#182)
Dipende da: core/repositories/account_segnali_repo.py, core/web/oauth_crypto.py, core/sicurezza/alt_detection_logic.py
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import re

from core import oauth_crypto
from core.alt_detection_logic import rete
from core.verify_vpn_logic import ip_controllabile

logger = logging.getLogger("iyokai.account_segnali")

TIPO_IP = "ip"
TIPO_DISPOSITIVO = "dispositivo"  # identificativo della macchina dal Desktop: segnale forte (ban esteso, D184)
TIPO_BROWSER = "browser"  # impronta del browser dalla pagina web: debole (stesso modello = stessa impronta), vale come l'IP
FONTE_WEB = "verifica_web"
FONTE_DESKTOP = "desktop"
_DISPOSITIVO = re.compile(r"[0-9a-f]{32,128}")


def _repo():
    from core.repositories import account_segnali_repo

    return account_segnali_repo.account_segnali_repo


def _chiave_cifratura() -> str:
    from core.config import config

    return config.VERIFY_IP_ENCRYPTION_KEY


def _aad(user_id: int, tipo: str) -> bytes:
    return f"account_segnali:{user_id}:{tipo}".encode()


def impronta_globale(chiave: str, tipo: str, valore: str) -> str:
    """HMAC uguale in ogni server (serve a confrontare account diversi): mai reversibile, diverso per tipo."""
    return hmac.new(chiave.encode(), f"segnale:{tipo}:{valore}".encode(), hashlib.sha256).hexdigest()


def dispositivo_pulito(valore: object) -> str | None:
    """L'impronta del dispositivo mandata dal sito o dal Desktop: 32-128 cifre esadecimali. Altro = None."""
    if not isinstance(valore, str):
        return None
    testo = valore.strip().lower()
    return testo if _DISPOSITIVO.fullmatch(testo) else None


async def registra(user_id: int, ip: str | None, dispositivo: object, fonte: str, chiave_impronta: str) -> list[str]:
    """
    Salva l'IP (la rete: IPv4 intero, /64 per IPv6) e l'impronta del dispositivo. Torna i tipi salvati. Senza chiave,
    con IP non pubblico o con un errore non si salva (e si dice niente): la verifica non si ferma mai per questo.
    """
    chiave = _chiave_cifratura()
    if not chiave:
        return []
    valori: dict[str, str] = {}
    if ip is not None and ip_controllabile(ip) is not None and (parte_rete := rete(ip)) is not None:
        valori[TIPO_IP] = parte_rete
    if (pulito := dispositivo_pulito(dispositivo)) is not None:
        valori[TIPO_DISPOSITIVO if fonte == FONTE_DESKTOP else TIPO_BROWSER] = pulito
    salvati: list[str] = []
    for tipo, valore in valori.items():
        try:
            cifrato = oauth_crypto.encrypt_token(valore, chiave, aad=_aad(user_id, tipo))
            await _repo().salva(user_id, tipo, impronta_globale(chiave_impronta, tipo, valore), cifrato, fonte)
        except Exception as errore:  # il messaggio potrebbe contenere l'IP: se ne logga solo il tipo
            logger.warning("Segnale dell'account non salvato (%s).", type(errore).__name__)
            continue
        salvati.append(tipo)
    return salvati


async def per_proprietario(user_id: int) -> list[dict]:
    """Solo per il proprietario del bot: i valori decifrati. Uno che non si decifra (chiave cambiata) è illeggibile."""
    chiave = _chiave_cifratura()
    voci = []
    for r in await _repo().della_persona(user_id):
        try:
            valore = oauth_crypto.decrypt_token(r["cifrato"], chiave, aad=_aad(user_id, r["tipo"]))
        except Exception:
            valore = "(illeggibile)"
        voci.append({"tipo": r["tipo"], "valore": valore, "fonte": r["fonte"], "data": r["ultimo_il"].date().isoformat()})
    return voci


def righe_per_proprietario(voci: list[dict]) -> list[str]:
    return [f"{v['data']} · {v['tipo']} `{v['valore']}` · {v['fonte']}" for v in voci]
