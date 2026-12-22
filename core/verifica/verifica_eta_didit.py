"""
core/verifica/verifica_eta_didit.py
===================================
Adattatore di Didit (https://didit.me) per la verifica dell'età con selfie (D204, #94). Scelto perché ha una quota gratuita
al mese (la verifica «Free KYC»: 500 al mese, poi a pagamento), una pagina ospitata (il selfie va dal browser a Didit, mai da
noi), i webhook firmati con HMAC-SHA256 e la cancellazione della sessione. Fonti: docs.didit.me (sessioni `POST /v3/session/`,
esito `GET /v3/session/{id}/decision/`, webhook con `X-Signature` e `X-Timestamp`). Da provare dal vivo con le chiavi vere
(VERIFICA_LIVE): la forma esatta della decisione può cambiare, per questo l'adattatore non dà mai «maggiorenne» senza un'età.
Funzioni coperte: SPEC §16.10 (NF-23, D204)
Dipende da: core/verifica/verifica_eta.py
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import re
import time
from typing import Any, Mapping

import aiohttp

from core.json_sicuro import carica_json
from core.confronto_sicuro import uguali
from core.config import config
from core.verifica_eta import ErroreVerificaEta, Esito, FornitoreVerificaEta, Risultato, SessioneAvviata, leggi_con_tetto

BASE = "https://verification.didit.me"
INDIRIZZO_VERIFICA = "https://verify.didit.me"  # pagina della verifica; deve restare in HOST_MODULI_ESTERNI
SCADENZA_SECONDI = 3600
TOLLERANZA_FIRMA = 300  # secondi: contro i rinvii di un vecchio webhook
MAX_RISPOSTA = 262144
_UUID = re.compile(r"^[0-9a-fA-F-]{36}$")
_RIFERIMENTO = re.compile(r"^[0-9a-f]{32}$")
IN_CORSO = {"not started", "in progress", "awaiting user", "resubmitted", "in review"}
FINITI_SENZA_ESITO = {"expired", "abandoned", "kyc expired"}
ETA_MINIMA = 18


def _numero(valore: Any) -> float | None:
    if isinstance(valore, bool) or not isinstance(valore, (int, float)):
        return None
    return float(valore)


def eta_dalla_decisione(decisione: Mapping[str, Any]) -> float | None:
    """La più bassa tra le età della decisione (stima del selfie e documento), `None` se non ce n'è nessuna."""
    trovate: list[float] = []
    for controllo in decisione.get("liveness_checks") or []:
        if isinstance(controllo, dict) and (v := _numero(controllo.get("age_estimation"))) is not None:
            trovate.append(v)
    for documento in decisione.get("id_verifications") or []:
        if isinstance(documento, dict) and (v := _numero(documento.get("age"))) is not None:
            trovate.append(v)
    return min(trovate) if trovate else None


def risultato_dalla_decisione(decisione: Mapping[str, Any]) -> Risultato:
    stato = str(decisione.get("status", "")).strip().lower()
    if stato in IN_CORSO:
        return Risultato(Esito.IN_ATTESA)
    eta = eta_dalla_decisione(decisione)
    if eta is not None and eta < ETA_MINIMA:  # una stima sotto i 18 vale come minorenne, anche se il flusso l'ha «approvata»
        return Risultato(Esito.MINORENNE, int(eta))
    if stato == "approved" and eta is not None:
        return Risultato(Esito.MAGGIORENNE, int(eta))
    if stato in FINITI_SENZA_ESITO or stato in ("declined", "approved"):
        return Risultato(Esito.NON_CONCLUSIVO)  # niente età = niente «maggiorenne»
    return Risultato(Esito.IN_ATTESA)


class DiditFornitore(FornitoreVerificaEta):
    nome = "didit"

    def __init__(self, chiave_api: str, workflow_id: str, segreto_webhook: str) -> None:
        self._chiave = chiave_api
        self._workflow = workflow_id
        self._segreto = segreto_webhook

    @classmethod
    def da_config(cls) -> "DiditFornitore | None":
        if not (config.DIDIT_API_KEY and config.DIDIT_WORKFLOW_ID and config.DIDIT_WEBHOOK_SECRET):
            return None
        return cls(config.DIDIT_API_KEY, config.DIDIT_WORKFLOW_ID, config.DIDIT_WEBHOOK_SECRET)

    async def _chiama(self, metodo: str, percorso: str, corpo: dict | None = None) -> dict:
        try:
            timeout = aiohttp.ClientTimeout(total=10)
            async with aiohttp.ClientSession(timeout=timeout) as sessione:
                async with sessione.request(
                    metodo, f"{BASE}{percorso}", json=corpo, headers={"x-api-key": self._chiave, "Accept": "application/json"},
                    allow_redirects=False,
                ) as risposta:
                    if risposta.status >= 300:
                        raise ErroreVerificaEta(f"risposta {risposta.status}")
                    testo = await leggi_con_tetto(risposta.content, MAX_RISPOSTA)
                    if testo is None:
                        raise ErroreVerificaEta("risposta troppo grande")
        except (aiohttp.ClientError, asyncio.TimeoutError) as errore:
            raise ErroreVerificaEta(type(errore).__name__) from None
        if not testo:
            return {}
        try:
            dati = carica_json(testo)
        except ValueError:
            raise ErroreVerificaEta("risposta non valida") from None
        return dati if isinstance(dati, dict) else {}

    async def avvia(self, riferimento: str, ritorno: str, lingua: str) -> SessioneAvviata:
        dati = await self._chiama("POST", "/v3/session/", {
            "workflow_id": self._workflow, "vendor_data": riferimento, "callback": ritorno, "callback_method": "initiator",
            "session_expiration_time": SCADENZA_SECONDI, "language": lingua.split("-")[0][:5],
        })
        sessione, url = dati.get("session_id"), dati.get("url")
        if not isinstance(sessione, str) or not _UUID.match(sessione) or not isinstance(url, str):
            raise ErroreVerificaEta("risposta senza sessione")
        if not url.startswith(INDIRIZZO_VERIFICA + "/"):  # solo la pagina del fornitore ammessa dalla CSP (form-action)
            raise ErroreVerificaEta("indirizzo non del fornitore")
        return SessioneAvviata(sessione, url)

    async def esito(self, sessione_id: str) -> Risultato:
        if not _UUID.match(sessione_id):
            raise ErroreVerificaEta("sessione non valida")
        return risultato_dalla_decisione(await self._chiama("GET", f"/v3/session/{sessione_id}/decision/"))

    async def elimina(self, sessione_id: str) -> None:
        if _UUID.match(sessione_id):
            await self._chiama("DELETE", f"/v3/session/{sessione_id}/delete/")

    def firma_valida(self, corpo: bytes, intestazioni: Mapping[str, str]) -> bool:
        if not self._segreto:
            return False
        try:
            quando = int(intestazioni.get("X-Timestamp", ""))
        except ValueError:
            return False
        if abs(time.time() - quando) > TOLLERANZA_FIRMA:
            return False
        atteso = hmac.new(self._segreto.encode(), corpo, hashlib.sha256).hexdigest()
        # `X-Signature`: HMAC-SHA256 dei byte esatti del corpo (docs.didit.me/integration/webhooks)
        return any(uguali(atteso, intestazioni.get(nome, "")) for nome in ("X-Signature", "X-Signature-Previous"))

    def sessione_da_webhook(self, corpo: bytes) -> tuple[str, str] | None:
        try:
            dati = carica_json(corpo)
        except ValueError:
            return None
        if not isinstance(dati, dict):
            return None
        sessione, riferimento = dati.get("session_id"), dati.get("vendor_data")
        if not (isinstance(sessione, str) and _UUID.match(sessione) and isinstance(riferimento, str) and _RIFERIMENTO.match(riferimento)):
            return None
        return sessione, riferimento
