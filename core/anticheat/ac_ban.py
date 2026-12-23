"""
core/anticheat/ac_ban.py
========================
Il ban dai tornei con l'anticheat (D232), in tutti i server. Il primo ban lo decide il proprietario del bot; poi è automatico: ogni
PC nuovo del bannato entra subito nei pezzi bannati e chi gioca con il PC di un bannato prende lo stesso ban. Vale finché il
proprietario non lo toglie. A chi è bannato si dice solo che l'hardware non è ammesso; il perché lo legge solo il proprietario.
L'indirizzo IP non esce mai in avvisi, eventi o log (D67, D183).
Funzioni coperte: SPEC D.19 (#179, D232)
Dipende da: core/anticheat/ac_ban_logic.py, core/repositories/ac_ban_repo.py, core/anticheat/ac_hwid_logic.py
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from core import ac_ban_logic as logica
from core import ac_confronti
from core import ac_hwid_logic
from core.ban_vita import motivo_pulito
from core.iyokai_ac_logic import ErroreAC
from core.repositories.ac_ban_repo import AcBanRepository, ac_ban_repo

logger = logging.getLogger("iyokai.ac")
MOTIVO_COLLEGATO = "hardware di un account bannato"


@dataclass(frozen=True)
class Esito:
    """`avviso`: la chiave dell'avviso al proprietario (`ac_ban_avviso_<avviso>`), o None se non c'è niente di nuovo da dire."""

    bloccato: bool = False
    avviso: str | None = None
    altri: tuple[int, ...] = ()
    pezzi: tuple[str, ...] = ()
    rete: bool = False


_ganci: list = []


def al_ban(funzione) -> None:
    """Chi ha il bot registra qui `async funzione(torneo_id, user_id, esito)`: esclusione dal torneo e avvisi. Una volta sola."""
    if funzione not in _ganci:
        _ganci.append(funzione)


def _repo(pool) -> AcBanRepository:
    return AcBanRepository(pool_provider=lambda: pool) if pool is not None else ac_ban_repo


async def e_bannato(user_id: int, pool=None) -> bool:
    return await _repo(pool).attivo(user_id) is not None


async def banna(user_id: int, motivo: str | None, da: int | None, collegato_a: int | None = None, pool=None) -> bool:
    """Banna la persona e tutti i PC con cui ha già giocato. False se era già bannata (i pezzi si aggiornano lo stesso)."""
    r = _repo(pool)
    nuovo = await r.banna(user_id, motivo_pulito(motivo), da, collegato_a)
    visti = set().union(*(logica.pezzi(v) for v in await r.storia_impronte(user_id)))
    aggiunti = await r.aggiungi_pezzi(user_id, visti)
    if nuovo:
        await r.evento(user_id, "ban", {"pezzi": aggiunti} | ({"collegato_a": str(collegato_a)} if collegato_a else {}))
    return nuovo


async def sblocca(user_id: int, da: int, pool=None) -> list[int]:
    """Toglie il ban alla persona e agli account bannati solo per colpa sua. Torna gli ID sbloccati."""
    r = _repo(pool)
    tolti = await r.sblocca(user_id)
    for u in tolti:
        await r.evento(u, "sblocco", {"da": str(da)})
    return tolti


async def controlla(user_id: int, dati: dict, pool=None) -> Esito:
    """
    Il PC di un rapporto firmato contro i ban. Un bannato resta fuori con qualunque PC, e quello nuovo viene bannato subito.
    Per gli altri decide `ac_ban_logic.decidi`. L'indirizzo IP della persona va registrato prima (core/sicurezza/account_segnali.py).
    """
    r = _repo(pool)
    ora = ac_hwid_logic.impronte(dati, ac_confronti._chiave()) or {}
    miei = logica.pezzi(ora)
    if await r.attivo(user_id) is not None:
        nuovi = await r.aggiungi_pezzi(user_id, miei)
        await r.evento(user_id, "hardware_nuovo" if nuovi else "tentativo", {"pezzi": nuovi})
        return Esito(True, "hardware_nuovo" if nuovi else None, pezzi=tuple(nuovi))

    comuni = await r.chi_ha(user_id, miei)
    rete = await r.stessa_rete(user_id)
    if not comuni and not rete:
        return Esito()
    # Il bannato con più pezzi in comune; a parità, quello con la stessa rete.
    altro = max(comuni.keys() | rete, key=lambda u: (len(comuni.get(u, ())), u in rete, -u))
    gruppi, stessa_rete = comuni.get(altro, set()), altro in rete
    persone = await r.persone_sul_pc(user_id, ora.get("scheda_seriale"), ora.get("uuid")) if gruppi else 0
    scelta = logica.decidi(gruppi, stessa_rete, persone)
    dettaglio = {"pezzi": sorted(gruppi), "con": str(altro), "stessa_rete": stessa_rete}
    if scelta == logica.COLLEGATO:
        await banna(user_id, MOTIVO_COLLEGATO, None, altro, pool)
        await r.aggiungi_pezzi(user_id, miei)
        azione = "collegato"
    else:
        azione = "tentativo" if scelta == logica.BLOCCO else "sospetto"
    gia_detto = any(e["azione"] == azione and e["dettaglio"] == dettaglio for e in await r.eventi(user_id))
    if not gia_detto:
        await r.evento(user_id, azione, dettaglio)
    return Esito(scelta != logica.SOSPETTO, None if gia_detto else scelta, (altro,), tuple(sorted(gruppi)), stessa_rete)


async def ferma_se_bannato(torneo_id: int, user_id: int, dati: dict, pool=None) -> None:
    """Controlla il PC e, se è di un bannato, fa uscire la persona dal torneo e alza `ac_hardware_bannato`. Il ban vale anche se un avviso non parte."""
    esito = await controlla(user_id, dati, pool)
    if esito.bloccato or esito.avviso:
        for funzione in list(_ganci):
            try:
                await funzione(torneo_id, user_id, esito)
            except Exception as errore:
                logger.error("Esclusione o avviso del ban AC non riusciti (torneo %s, %s).", torneo_id, type(errore).__name__)
    if esito.bloccato:
        raise ErroreAC("ac_hardware_bannato")
