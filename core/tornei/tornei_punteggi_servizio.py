"""
core/tornei/tornei_punteggi_servizio.py
=======================================
Punteggi e classifiche dei tornei (D164, D16): calendario (girone all'italiana, eliminazione diretta), risultato a fine partita da tre
fonti in quest'ordine (ufficiale del gioco; dichiarazione di un giocatore con screenshot, confermata dall'avversario; contestazione che
decidono i moderatori), classifica dai soli risultati confermati o decisi e diretta (chi ascolta riceve ogni cambio). Nessuna decisione
automatica su una persona: il sistema somma punti, non punisce.
Funzioni coperte: SPEC D.17 (#108)
Dipende da: core/tornei/tornei_punteggi_logic.py, core/anticheat/iyokai_ac_servizio.py
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Awaitable, Callable

from core import ac_registrazioni_servizio as registrazioni
from core import iyokai_ac_servizio as base
from core import tornei_punteggi_logic as P
from core.iyokai_ac_logic import ErroreAC, pulisci
from core.repositories.tornei_repo import tornei_repo as repo  # noqa: F401 - sostituito nei test

logger = logging.getLogger("iyokai.ac")

MAX_MOTIVO = 500
MAX_ASCOLTATORI = 200
MAX_PER_UTENTE = 3  # connessioni in tempo reale per persona

# Chi vuole sapere quando cambia la classifica di un torneo: `async def f(torneo_id)` (il messaggio del canale, la diretta).
ascoltatori: list[Callable[[int], Awaitable[None]]] = []


class Diretta:
    """Le connessioni aperte per la classifica in tempo reale (SSE): una coda per ascoltatore, tetto sul numero e per persona."""

    def __init__(self) -> None:
        self._code: dict[int, set[asyncio.Queue]] = {}
        self._di: dict[asyncio.Queue, int | None] = {}

    def iscriviti(self, torneo_id: int, utente: int | None = None) -> asyncio.Queue | None:
        if len(self._di) >= MAX_ASCOLTATORI:
            return None
        if utente is not None and sum(1 for u in self._di.values() if u == utente) >= MAX_PER_UTENTE:
            return None  # chi apre troppe connessioni non toglie il posto agli altri
        coda: asyncio.Queue = asyncio.Queue(maxsize=8)
        self._code.setdefault(torneo_id, set()).add(coda)
        self._di[coda] = utente
        return coda

    def togli(self, torneo_id: int, coda: asyncio.Queue) -> None:
        self._code.get(torneo_id, set()).discard(coda)
        self._di.pop(coda, None)

    def pubblica(self, torneo_id: int, dati: dict) -> None:
        for coda in list(self._code.get(torneo_id, ())):
            if coda.full():  # un ascoltatore lento perde i vecchi aggiornamenti, non blocca gli altri
                coda.get_nowait()
            coda.put_nowait(dati)


diretta = Diretta()


async def _avvisa(torneo_id: int) -> None:
    diretta.pubblica(torneo_id, await classifica_torneo(torneo_id))
    for ascoltatore in list(ascoltatori):
        try:
            await ascoltatore(torneo_id)
        except Exception:  # noqa: BLE001 - un messaggio che non si modifica non ferma il risultato
            logger.warning("Ascoltatore della classifica non riuscito.", exc_info=True)


def _punteggi(riga) -> dict[int, int]:
    grezzo = json.loads(riga["punteggi"]) if isinstance(riga["punteggi"], str) else riga["punteggi"]
    return {int(k): int(v) for k, v in grezzo.items()}


async def classifica_torneo(torneo_id: int) -> dict:
    torneo = await repo.torneo(torneo_id)
    if torneo is None:
        raise ErroreAC("ac_torneo_sconosciuto")
    iscritti = await repo.iscritti(torneo_id)
    righe = P.classifica(iscritti, [_punteggi(r) for r in await repo.risultati_validi(torneo_id)])
    return {"torneo": torneo["nome"], "formato": torneo["formato"], "righe": [
        {"giocatore": str(r.giocatore), "giocati": r.giocati, "vittorie": r.vittorie, "pareggi": r.pareggi, "sconfitte": r.sconfitte,
         "punti": r.punti, "differenza": r.differenza} for r in righe]}


# ---------------------------------------------------------------- calendario
async def genera_calendario(torneo_id: int, guild_id: int, formato: str) -> int:
    """Crea i match dagli iscritti. Solo a torneo aperto, senza match già fatti, con almeno 2 iscritti. Ritorna quanti match ha creato."""
    torneo = await base.torneo_del_server(torneo_id, guild_id)
    if formato not in P.FORMATI:
        raise ErroreAC("ac_formato_sconosciuto")
    if torneo["stato"] != "aperto":
        raise ErroreAC("ac_torneo_non_aperto")
    iscritti = await repo.iscritti(torneo_id)
    if len(iscritti) < 2:
        raise ErroreAC("ac_pochi_iscritti")
    if await repo.conta_match(torneo_id):
        raise ErroreAC("ac_calendario_esiste")
    await repo.imposta_formato(torneo_id, formato)
    if formato == "girone":
        incontri = P.calendario_girone(iscritti)
    else:
        primo, _ = P.primo_turno_eliminazione(iscritti)
        incontri = [(1, a, b) for a, b in primo]
    if len(incontri) > base.logica.MAX_MATCH_PER_TORNEO:
        raise ErroreAC("ac_troppi_match", massimo=base.logica.MAX_MATCH_PER_TORNEO)
    for turno, a, b in incontri:
        await repo.crea_match_turno(torneo_id, f"T{turno}", turno, [a, b])
    return len(incontri)


async def _avanza_eliminazione(torneo) -> None:
    """Se tutti i match dell'ultimo turno hanno un risultato valido, crea il turno dopo con i vincitori (e chi è passato di diritto)."""
    match = await repo.match_del_torneo(torneo["id"])
    if not match:
        return
    ultimo = max(m["turno"] for m in match)
    del_turno = [m for m in match if m["turno"] == ultimo]
    valide = {r["match_id"]: _punteggi(r) for r in await repo.risultati_validi(torneo["id"])}
    if any(m["id"] not in valide for m in del_turno):
        return
    vincitori = []
    for m in del_turno:
        v = P.vincitore(valide[m["id"]])
        if v is None:
            return  # un pareggio a eliminazione non esiste: serve la decisione dei moderatori
        vincitori.append(v)
    if ultimo == 1:
        in_gioco = {g for m in del_turno for g in await repo.giocatori_match(m["id"])}
        vincitori = [g for g in await repo.iscritti(torneo["id"]) if g not in in_gioco] + vincitori
    for a, b in P.turno_successivo(vincitori):
        await repo.crea_match_turno(torneo["id"], f"T{ultimo + 1}", ultimo + 1, [a, b])


async def _dopo_risultato(match) -> None:
    torneo = await repo.torneo(match["torneo_id"])
    if match["stato"] == "in_corso":
        await repo.cambia_stato_match(match["id"], "in_corso", "chiuso")  # il match è finito: iYokai AC si ferma
    await registrazioni.richieste_del_regolamento(match, torneo)  # se il regolamento chiede la registrazione per questo turno
    if torneo["formato"] == "eliminazione":
        await _avanza_eliminazione(torneo)
    await _avvisa(torneo["id"])


# ---------------------------------------------------------------- risultato
async def _match_e_giocatori(match_id: int, guild_id: int | None):
    match = await repo.match(match_id)
    torneo = await repo.torneo(match["torneo_id"]) if match else None
    if match is None or (guild_id is not None and torneo["guild_id"] != guild_id):
        raise ErroreAC("ac_match_sconosciuto")
    return match, torneo, await repo.giocatori_match(match_id)


async def dichiara_risultato(user_id: int, match_id: int, punteggi: object, fonte: str, screenshot: object = "",
                             guild_id: int | None = None):
    """
    Un giocatore del match dichiara il risultato. `fonte` `capitano`: serve uno screenshot (allegato di Discord) e l'avversario deve
    confermare; `ufficiale`: lo manda il programma dalla fonte del gioco, e vale subito solo se l'altro giocatore ha mandato lo stesso.
    """
    if fonte not in ("capitano", "ufficiale"):
        raise ErroreAC("ac_fonte_sconosciuta")
    match, torneo, giocatori = await _match_e_giocatori(match_id, guild_id)
    if user_id not in giocatori:
        raise ErroreAC("ac_match_non_attivo")
    if match["stato"] == "programmato" or torneo["stato"] != "aperto":
        raise ErroreAC("ac_match_stato")
    try:
        validi = P.punteggi_validi(giocatori, punteggi, ammesso_pareggio=torneo["formato"] != "eliminazione")
    except ValueError:
        raise ErroreAC("ac_punteggi_non_validi") from None
    link = ""
    if fonte == "capitano":
        link = P.screenshot_valido(screenshot)
        if link is None:
            raise ErroreAC("ac_screenshot_mancante")
    esistente = await repo.risultato(match_id)
    if esistente is not None and esistente["stato"] in ("confermato", "deciso"):
        raise ErroreAC("ac_risultato_gia_chiuso")
    riga = await repo.salva_risultato(match_id=match_id, fonte=fonte, stato="in_attesa", punteggi={str(k): v for k, v in validi.items()},
                                      dichiarato_da=user_id, screenshot=link)
    if riga is None:  # chiuso da un altro tra la lettura e la scrittura: l'UPSERT non tocca un risultato confermato o deciso
        raise ErroreAC("ac_risultato_gia_chiuso")
    if fonte == "ufficiale" and esistente is not None and esistente["stato"] == "in_attesa" and esistente["fonte"] == "ufficiale" \
            and esistente["dichiarato_da"] != user_id and _punteggi(esistente) == validi:
        # due rapporti ufficiali indipendenti, uno per giocatore, che coincidono: confermato senza altri passaggi
        await repo.conferma_risultato(match_id, esistente["dichiarato_da"])
        await _dopo_risultato(match)
    return await repo.risultato(match_id)


async def risultato_ufficiale(user_id: int, match_id: int, nome_fonte: str, payload: object, squadre: object):
    """Il programma manda il JSON della fonte ufficiale del gioco: si legge con la fonte e si dichiara come `ufficiale`."""
    fonte = P.FONTI_UFFICIALI.get(nome_fonte)
    if fonte is None:
        raise ErroreAC("ac_fonte_sconosciuta")
    if not isinstance(squadre, dict):
        raise ErroreAC("ac_punteggi_non_validi")
    letti = fonte.leggi(payload, squadre)
    if letti is None:
        raise ErroreAC("ac_punteggi_non_validi")
    return await dichiara_risultato(user_id, match_id, {str(k): v for k, v in letti.items()}, "ufficiale")


async def conferma_risultato(user_id: int, match_id: int, guild_id: int | None = None) -> None:
    match, _, giocatori = await _match_e_giocatori(match_id, guild_id)
    if user_id not in giocatori:
        raise ErroreAC("ac_match_non_attivo")
    if not await repo.conferma_risultato(match_id, user_id):
        raise ErroreAC("ac_niente_da_confermare")  # nessun risultato in attesa, o l'ha dichiarato lui stesso
    await _dopo_risultato(match)


async def contesta_risultato(user_id: int, match_id: int, motivo: str, guild_id: int | None = None) -> None:
    match, _, giocatori = await _match_e_giocatori(match_id, guild_id)
    motivo = pulisci(motivo, MAX_MOTIVO)
    if user_id not in giocatori or not motivo:
        raise ErroreAC("ac_contestazione_non_valida")
    if not await repo.contesta_risultato(match_id, user_id, motivo):
        raise ErroreAC("ac_niente_da_contestare")
    await _avvisa(match["torneo_id"])


async def decidi_risultato(moderatore_id: int, match_id: int, punteggi: object, motivo: str, guild_id: int) -> None:
    """La decisione dei moderatori: sostituisce qualunque risultato, con un motivo che resta scritto. Chi chiama controlla il permesso."""
    match, torneo, giocatori = await _match_e_giocatori(match_id, guild_id)
    motivo = pulisci(motivo, MAX_MOTIVO)
    if not motivo:
        raise ErroreAC("ac_motivo_mancante")
    try:
        validi = P.punteggi_validi(giocatori, punteggi, ammesso_pareggio=torneo["formato"] != "eliminazione")
    except ValueError:
        raise ErroreAC("ac_punteggi_non_validi") from None
    await repo.decidi_risultato(match_id, {str(k): v for k, v in validi.items()}, moderatore_id, motivo)
    await _dopo_risultato(match)
