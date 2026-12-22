"""
core/anticheat/ac_tpm_attivazione.py
====================================
Il punto unico dell'attivazione della AIK (D205). Con la SESSIONE il servizio manda l'area pubblica della AIK (IdBinding) e
l'EK pubblico: il server controlla gli attributi della AIK, fa MakeCredential con un segreto casuale monouso (si tiene solo
il suo SHA-256, scade in `SCADE_SECONDI`) e risponde con la credenziale. Il servizio la apre nel TPM (ActivateCredential) e
rimanda il segreto: solo il TPM con quell'EK può farlo, e solo per quella AIK. Dopo, la quote del rapporto è «valida» solo se
firmata da quella AIK e con lo stesso EK (`legame`). Mai ban: una AIK non legata è un segnale per lo staff. `stessa_ek`: altre
persone con la stessa EK attivata in un torneo aperto (W5).
Funzioni coperte: SPEC D.19 (#179, D205, D210)
Dipende da: core/anticheat/ac_tpm_logic.py, core/repositories/ac_tpm_repo.py
"""

from __future__ import annotations

import hashlib
import re
import secrets

from core import ac_tpm_logic as logica
from core.repositories.ac_tpm_repo import TpmRepository
from core.repositories.ac_tpm_repo import tpm_repo as repo

SCADE_SECONDI = 600
MAX_HEX = 2 * 8192                        # IdBinding (TPM2B_PUBLIC, creazione, attest, firma): tetto del servizio
_HEX = re.compile(r"(?:[0-9a-f]{2})+")
_SEGRETO = re.compile(r"[0-9a-f]{64}")


def _repo(pool) -> TpmRepository:
    return TpmRepository(pool_provider=lambda: pool) if pool is not None else repo


def _hex(valore: object, massimo: int) -> bytes | None:
    if not isinstance(valore, str) or not 0 < len(valore) <= massimo or not _HEX.fullmatch(valore):
        return None
    return bytes.fromhex(valore)


def credenziale(aik_hex: object, ek_hex: object) -> tuple[bytes, str, str, bytes] | None:
    """
    `(credenziale, nome_aik_hex, ek_sha256, segreto)` per i dati della SESSIONE, o None se la AIK o l'EK non vanno (attributi
    sbagliati, EK non RSA, blob storti). Funzione pura.
    """
    legame, ek = _hex(aik_hex, MAX_HEX), _hex(ek_hex, 2 * logica.MAX_BYTE_EK)
    if legame is None or ek is None:
        return None
    try:
        aik = logica.controlla_aik(logica.aik_da_legame(legame).area)
        nome = aik.nome()
        segreto = secrets.token_bytes(logica.BYTE_SEGRETO)
        blob = logica.crea_credenziale(ek, nome, segreto)
    except (logica.ErroreTpm, ValueError):
        return None
    return blob, nome.hex(), hashlib.sha256(ek).hexdigest(), segreto


async def prepara(torneo_id: int, user_id: int, chiave: str, dati: dict, pool=None) -> str | None:
    """La credenziale da mandare al servizio (esadecimale), o None. La sessione nuova toglie sempre la AIK di prima."""
    r = _repo(pool)
    fatta = credenziale(dati.get("aik"), dati.get("ek_pub"))
    if fatta is None:
        await r.togli(torneo_id, user_id)
        return None
    blob, nome, ek_sha, segreto = fatta
    await r.prepara(torneo_id, user_id, chiave, nome, ek_sha, hashlib.sha256(segreto).hexdigest(), SCADE_SECONDI)
    return blob.hex()


async def attiva(torneo_id: int, user_id: int, segreto: object, pool=None) -> bool:
    """Il segreto aperto dal TPM: giusto, non scaduto e mai usato. True se la AIK ora è attivata."""
    if not isinstance(segreto, str) or not _SEGRETO.fullmatch(segreto):
        return False
    impronta = hashlib.sha256(bytes.fromhex(segreto)).hexdigest()
    return await _repo(pool).consuma(torneo_id, user_id, impronta)


async def stessa_ek(torneo_id: int, user_id: int, pool=None) -> list[tuple[int, int]]:
    """W5: `(torneo, persona)` di altre persone con la stessa EK attivata in un torneo aperto. Al massimo 5."""
    return [(r["torneo_id"], r["user_id"]) for r in await _repo(pool).stessa_ek(torneo_id, user_id)]


async def legame(torneo_id: int, user_id: int, chiave: str, pool=None, corpo_sha256: str = "") -> logica.Legame | None:
    """La AIK attivata nella sessione in corso (stessa chiave del torneo), o None. W1: con la chiave e l'impronta del corpo."""
    riga = await _repo(pool).attivata(torneo_id, user_id, chiave)
    return logica.Legame(riga["aik_nome"], riga["ek_sha256"], chiave, corpo_sha256) if riga else None
