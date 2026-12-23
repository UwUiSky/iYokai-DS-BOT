"""
core/anticheat/ac_hwid.py
=========================
Il punto unico di TPM e HWID nel rapporto di iYokai AC (D205): segnali della quote (valida solo con la AIK attivata nella
sessione), del certificato EK e del tipo di TPM,
poi confronto degli identificativi con l'ultima sessione e con la prima della stessa installazione di Windows, punti di
D205-bis che coincidono (con le tracce del PC) e salvataggio delle impronte (HMAC con la chiave `AC_CONFRONTI_CHIAVE`; senza
chiave il confronto degli HWID si salta). D231: confronto con tutte le sessioni ricordate e con i PC degli esclusi.
Solo segnali per lo staff, mai ban (il ban dell'hardware è in core/anticheat/ac_ban.py).
`cambi_in_torneo`: EK o HWID cambiati durante il torneo (W5, segnale per lo staff).
Funzioni coperte: SPEC D.19 (#179, D205, D205-bis, D210, D231)
Dipende da: core/anticheat/ac_tpm_logic.py, core/anticheat/ac_hwid_logic.py, core/repositories/ac_hwid_repo.py
"""

from __future__ import annotations

from core import ac_confronti
from core import ac_hwid_logic as logica
from core import ac_tpm_logic
from core.repositories.ac_hwid_repo import HwidRepository
from core.repositories.ac_hwid_repo import hwid_repo as repo


def _repo(pool) -> HwidRepository:
    return HwidRepository(pool_provider=lambda: pool) if pool is not None else repo


CAMPI_IN_TORNEO = ("ek",) + logica.SMBIOS + ("machine_guid", "installazione")   # W5: dischi e MAC si collegano e staccano


async def cambi_in_torneo(dati: dict, user_id: int, dal, pool=None) -> list[str]:
    """
    W5: gli identificativi (EK, SMBIOS, MachineGuid, installazione) diversi da quelli dell'ultima sessione, se quella è stata vista
    dopo `dal` (la prima build del torneo scaricata). Va chiamata prima di `segnali`, che salva le impronte nuove.
    """
    ora = logica.impronte(dati, ac_confronti._chiave())
    if ora is None or dal is None:
        return []
    prima = await _repo(pool).ultimo_visto(user_id)
    if prima is None or prima["visto"] < dal:
        return []
    return [c for c in CAMPI_IN_TORNEO if c in prima["valori"] and prima["valori"][c] != ora.get(c)]


async def segnali(dati: dict, user_id: int, pool=None, legata: ac_tpm_logic.Legame | None = None) -> list[str]:
    """
    I nomi dei segnali di TPM e HWID per questo rapporto (già ripulito). Ricorda le impronte della sessione. `legata`: la AIK
    attivata nella sessione (core/anticheat/ac_tpm_attivazione.py).
    """
    tpm = ac_tpm_logic.valuta(dati, legame=legata)
    trovati = set(tpm.segnali) | set(logica.pezzi_incoerenti(dati))
    if "tpm" not in dati and "hwid" not in dati:
        return sorted(trovati)                      # rapporto vecchio: niente da confrontare
    chiave = ac_confronti._chiave()
    ora = logica.impronte(dati, chiave)
    if ora is not None:
        r = _repo(pool)
        prima = await r.ultimo(user_id)
        stessa = await r.prima_di_installazione(user_id, ora["installazione"]) if ora.get("installazione") else None
        trovati |= set(logica.confronta(prima, ora, tpm.tipo))
        contaore = logica.contatori(dati, chiave)
        trovati |= set(logica.coincidenze(logica.punti(prima, ora, stessa, tpm.tipo, dati.get("hwid"), tpm.ore,
                                                       max((d["ore"] for d in contaore), default=None))))
        trovati |= set(logica.confronta_storico(await r.storico(user_id), ora, contaore))        # D231
        trovati |= set(logica.confronta_esclusi(await r.esclusi(user_id), ora, contaore))
        await r.salva(user_id, ora | {"tpm_tipo": tpm.tipo}, tpm.tipo, contaore)
    return sorted(trovati)
