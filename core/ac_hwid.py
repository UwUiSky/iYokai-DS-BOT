"""
core/ac_hwid.py
===============
Il punto unico di TPM e HWID nel rapporto di iYokai AC (D205): segnali della quote (valida solo con la AIK attivata nella
sessione), del certificato EK e del tipo di TPM,
poi confronto degli identificativi con l'ultima sessione e con la prima della stessa installazione di Windows, punti di
D205-bis che coincidono (con le tracce del PC) e salvataggio delle impronte (HMAC con la chiave `AC_CONFRONTI_CHIAVE`; senza
chiave il confronto degli HWID si salta). Solo segnali per lo staff, mai ban.
Funzioni coperte: SPEC D.19 (#179, D205, D205-bis)
Dipende da: core/ac_tpm_logic.py, core/ac_hwid_logic.py, core/repositories/ac_hwid_repo.py
"""

from __future__ import annotations

from core import ac_confronti
from core import ac_hwid_logic as logica
from core import ac_tpm_logic
from core.repositories.ac_hwid_repo import HwidRepository
from core.repositories.ac_hwid_repo import hwid_repo as repo


def _repo(pool) -> HwidRepository:
    return HwidRepository(pool_provider=lambda: pool) if pool is not None else repo


async def segnali(dati: dict, user_id: int, pool=None, legata: ac_tpm_logic.Legame | None = None) -> list[str]:
    """
    I nomi dei segnali di TPM e HWID per questo rapporto (già ripulito). Ricorda le impronte della sessione. `legata`: la AIK
    attivata nella sessione (core/ac_tpm_attivazione.py).
    """
    tpm = ac_tpm_logic.valuta(dati, legame=legata)
    trovati = set(tpm.segnali)
    if "tpm" not in dati and "hwid" not in dati:
        return sorted(trovati)                      # rapporto vecchio: niente da confrontare
    ora = logica.impronte(dati, ac_confronti._chiave())
    if ora is not None:
        r = _repo(pool)
        prima = await r.ultimo(user_id)
        stessa = await r.prima_di_installazione(user_id, ora["installazione"]) if ora.get("installazione") else None
        trovati |= set(logica.confronta(prima, ora, tpm.tipo))
        trovati |= set(logica.coincidenze(logica.punti(prima, ora, stessa, tpm.tipo, dati.get("hwid"))))
        await r.salva(user_id, ora | {"tpm_tipo": tpm.tipo}, tpm.tipo)
    return sorted(trovati)
