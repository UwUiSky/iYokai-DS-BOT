"""
core/sicurezza/confronto_sicuro.py
==================================
L'unico confronto di un segreto, di una firma o di un token ricevuti da fuori (intestazioni, `state`, CSRF).
Si confrontano i byte con `hmac.compare_digest`: un testo con byte non UTF-8 (che aiohttp rende come surrogati) o non ASCII
non fa mai cadere la richiesta in un errore 500, vale solo «diverso».
Funzioni coperte: SPEC §25.3 (sicurezza, #150)
"""

from __future__ import annotations

import hmac


def uguali(atteso: str | None, ricevuto: str | None) -> bool:
    """Vero solo se i due testi sono identici. Mai un'eccezione, qualunque cosa contenga `ricevuto`."""
    if not isinstance(atteso, str) or not isinstance(ricevuto, str):
        return False
    return hmac.compare_digest(atteso.encode("utf-8", "surrogatepass"), ricevuto.encode("utf-8", "surrogatepass"))
