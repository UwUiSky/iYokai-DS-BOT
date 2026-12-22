"""
core/verifica/verifica_eta_finta.py
===================================
Fornitore finto per i test della verifica dell'età (D204): l'esito si decide a mano, la firma è un segreto fisso. Non si può
scegliere da `.env`: lo usano solo i test.
Funzioni coperte: SPEC §16.10 (NF-23, D204)
Dipende da: core/verifica/verifica_eta.py
"""

from __future__ import annotations

import hashlib
import hmac
from typing import Mapping

from core.json_sicuro import carica_json
from core.confronto_sicuro import uguali
from core.verifica_eta import ErroreVerificaEta, Esito, FornitoreVerificaEta, Risultato, SessioneAvviata


class FornitoreFinto(FornitoreVerificaEta):
    nome = "finto"
    SEGRETO = b"segreto-di-prova"

    def __init__(self) -> None:
        self.risultato = Risultato(Esito.IN_ATTESA)
        self.errore: bool = False
        self.aperte: list[tuple[str, str]] = []  # (riferimento, ritorno)
        self.eliminate: list[str] = []
        self._n = 0

    async def avvia(self, riferimento: str, ritorno: str, lingua: str) -> SessioneAvviata:
        if self.errore:
            raise ErroreVerificaEta("finto: errore")
        self._n += 1
        self.aperte.append((riferimento, ritorno))
        sessione = f"00000000-0000-0000-0000-{self._n:012d}"
        return SessioneAvviata(sessione, f"https://finto.example/verifica/{sessione}")

    async def esito(self, sessione_id: str) -> Risultato:
        if self.errore:
            raise ErroreVerificaEta("finto: errore")
        return self.risultato

    async def elimina(self, sessione_id: str) -> None:
        self.eliminate.append(sessione_id)

    @classmethod
    def firma(cls, corpo: bytes) -> str:
        return hmac.new(cls.SEGRETO, corpo, hashlib.sha256).hexdigest()

    def firma_valida(self, corpo: bytes, intestazioni: Mapping[str, str]) -> bool:
        return uguali(self.firma(corpo), intestazioni.get("X-Signature", ""))

    def sessione_da_webhook(self, corpo: bytes) -> tuple[str, str] | None:
        dati = carica_json(corpo)
        return dati["sessione"], dati["riferimento"]
