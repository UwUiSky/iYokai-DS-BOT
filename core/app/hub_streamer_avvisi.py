"""
core/app/hub_streamer_avvisi.py
===============================
Avvisi dei preferiti dell'hub (D158, #108): quando un canale preferito passa da «non in onda» a «in diretta» chi lo ha
tra i preferiti e ha collegato iYokai Desktop riceve un avviso di tipo `streamer`. Si appoggia sui giri degli avvisi live
(Twitch 90 s, Kick 120 s): quei giri controllano anche i preferiti, senza richieste in più per lo stesso canale. La prima
volta che si vede un canale si prende solo nota (dopo un riavvio nessuna valanga di avvisi). Non solleva mai.
Funzioni coperte: SPEC D.5, D.13 (#108)
Dipende da: core/app/desktop_eventi.py, core/repositories/hub_streamer_repo.py
"""

from __future__ import annotations

import logging

from core import hub_streamer_logic as h
from core.desktop_eventi import avvisa_utente
from core.repositories.hub_streamer_repo import hub_streamer_repo

logger = logging.getLogger("iyokai.hub_streamer")

MAX_PREFERITI_SEGUITI = 300  # canali preferiti controllati in più, per piattaforma
MAX_NOTE = 20_000
_visti: dict[tuple[str, str], bool] = {}


def e_appena_andato_live(piattaforma: str, canale: str, in_diretta: bool) -> bool:
    """True solo al passaggio da «non in onda» a «in diretta» già osservato; poi ricorda lo stato."""
    chiave = (piattaforma, canale)
    prima = _visti.get(chiave)
    if len(_visti) >= MAX_NOTE and chiave not in _visti:
        _visti.pop(next(iter(_visti)))
    _visti[chiave] = in_diretta
    return in_diretta and prima is False


async def preferiti_da_seguire(piattaforma: str) -> list[str]:
    try:
        return await hub_streamer_repo.preferiti_da_seguire(piattaforma, MAX_PREFERITI_SEGUITI)
    except Exception:  # noqa: BLE001 - database fermo: gli avvisi dei server vanno avanti
        logger.warning("Preferiti dell'hub non letti.", exc_info=True)
        return []


async def avvisa_preferiti(piattaforma: str, stati: dict[str, tuple[bool, str, str]]) -> int:
    """`stati`: canale -> (in diretta, titolo, categoria) per i canali appena controllati. Dà il numero di avvisi messi in coda."""
    inviati = 0
    for canale, (in_diretta, titolo, categoria) in stati.items():
        if not e_appena_andato_live(piattaforma, canale, in_diretta):
            continue
        try:
            utenti = await hub_streamer_repo.chi_ha_come_preferito(piattaforma, canale)
        except Exception:  # noqa: BLE001
            logger.warning("Preferiti di %s non letti.", canale, exc_info=True)
            continue
        if not utenti:
            continue
        nome = "Twitch" if piattaforma == h.TWITCH else "Kick"
        dettaglio = f" · {categoria}" if categoria else ""
        testo = f"{canale} è in diretta su {nome}{dettaglio}: {h.link_canale(piattaforma, canale)}"
        for utente in utenti:
            inviati += await avvisa_utente(utente, "streamer", testo)
    return inviati
