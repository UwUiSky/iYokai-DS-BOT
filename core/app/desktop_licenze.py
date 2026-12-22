"""
core/app/desktop_licenze.py
===========================
La licenza di iYokai Desktop, legata all'account Discord (AG, D163, #108): un solo punto del codice, usato dall'API del
programma, dal comando dell'owner e dal pannello (D16). Un account senza riga ha la licenza di base (gratis, attiva,
2 dispositivi per piattaforma). Account in blacklist o licenza revocata = nessun dispositivo funziona. Nessuna impronta del PC: il
dispositivo è il codice casuale già esistente.
Funzioni coperte: SPEC D.16 (#108)
Dipende da: core/repositories/desktop_repo.py
"""

from __future__ import annotations

from core.desktop_logic import MAX_DISPOSITIVI_LICENZA, PIANI
from core.repositories.desktop_repo import desktop_repo

MAX_MOTIVO = 200


class ErroreLicenza(Exception):
    def __init__(self, codice: str) -> None:
        super().__init__(codice)
        self.codice = codice


async def motivo_di_blocco(user_id: int) -> str | None:
    """None se l'account può usare il servizio, altrimenti la parola: `account_bloccato` (blacklist) o `licenza_revocata`."""
    return await desktop_repo.motivo_di_blocco(user_id)


async def revoca(user_id: int, da: int, motivo: str | None = None) -> dict:
    """Revoca la licenza e toglie tutti i dispositivi della persona."""
    return await desktop_repo.imposta_licenza(user_id, da, stato="revocata", motivo=(motivo or "").strip()[:MAX_MOTIVO] or None)


async def ripristina(user_id: int, da: int) -> dict:
    return await desktop_repo.imposta_licenza(user_id, da, stato="attiva", motivo=None)


async def imposta_limite(user_id: int, da: int, limite: int) -> dict:
    if type(limite) is not int or not 1 <= limite <= MAX_DISPOSITIVI_LICENZA:
        raise ErroreLicenza("limite_non_valido")
    return await desktop_repo.imposta_licenza(user_id, da, max_dispositivi=limite)


async def imposta_piano(user_id: int, da: int, piano: str) -> dict:
    if piano not in PIANI:
        raise ErroreLicenza("piano_non_valido")
    return await desktop_repo.imposta_licenza(user_id, da, piano=piano)


AZIONI = ("stato", "revoca", "ripristina", "limite", "piano")


async def applica(azione: str, user_id: int, da: int, *, motivo: str | None = None, numero: int | None = None, piano: str | None = None) -> dict:
    """
    L'unico punto che il comando dell'owner e il pannello chiamano (D16). Torna la licenza (`piano`, `stato`, `max_dispositivi`,
    `motivo`) con `dispositivi` (quanti ne ha adesso). Errori: `ErroreLicenza` (`azione_non_valida`, `limite_non_valido`, `piano_non_valido`).
    """
    if azione == "revoca":
        lic = await revoca(user_id, da, motivo)
    elif azione == "ripristina":
        lic = await ripristina(user_id, da)
    elif azione == "limite":
        lic = await imposta_limite(user_id, da, numero if numero is not None else 0)
    elif azione == "piano":
        lic = await imposta_piano(user_id, da, piano or "")
    elif azione == "stato":
        lic = await desktop_repo.licenza(user_id)
    else:
        raise ErroreLicenza("azione_non_valida")
    return {**lic, "dispositivi": len(await desktop_repo.dispositivi(user_id))}
