"""
core/anticheat/ac_dettagli_servizio.py
======================================
Quello che il programma iYokai Desktop chiede sul match e sulla classifica (D167): avversari e squadre con il nome visibile, orario
previsto, regola del microfono, fine della finestra di revisione, classifica con i nomi e il suo ETag. I nomi vengono dal server
Discord (con ripiego sulla persona e poi su un numero breve), puliti prima di uscire. Vede il match chi ci gioca, chi organizza il torneo
e i moderatori; per tutti gli altri la stessa risposta di «non esiste».
Funzioni coperte: SPEC D.17 (#108, D167)
Dipende da: core/anticheat/ac_registrazioni_servizio.py, core/tornei/tornei_punteggi_servizio.py
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone

from core import ac_registrazioni_servizio as registrazioni
from core import tornei_punteggi_servizio as punteggi
from core.iyokai_ac_logic import ErroreAC, pulisci
from core.repositories.tornei_repo import tornei_repo as repo

MAX_NOME = 40


def nome_visibile(bot, guild_id: int, user_id: int) -> str:
    """Il nome mostrato nel server; se la persona non c'è, il suo nome utente; altrimenti `#` e le ultime 4 cifre del suo numero."""
    guild = bot.get_guild(guild_id) if bot is not None else None
    membro = guild.get_member(user_id) if guild is not None else None
    utente = membro or (bot.get_user(user_id) if bot is not None else None)
    nome = pulisci(getattr(membro, "display_name", None) or getattr(utente, "global_name", None) or getattr(utente, "name", None) or "", MAX_NOME)
    return nome or f"#{str(user_id)[-4:]}"


def fine_revisione(torneo, ora: datetime | None = None) -> tuple[datetime, bool]:
    """`(quando, definitiva)`: a torneo chiuso la data vera (chiusura + giorni, quella a cui cancella il servizio); prima, una data che scorre."""
    ora = ora or datetime.now(timezone.utc)
    giorni = timedelta(days=torneo["revisione_giorni"])
    if torneo["stato"] == "chiuso" and torneo["chiuso_il"] is not None:
        return torneo["chiuso_il"] + giorni, True
    return ora + giorni, False


async def dettagli_match(bot, user_id: int, match_id: int) -> dict:
    match = await repo.match(match_id)
    torneo = await repo.torneo(match["torneo_id"]) if match else None
    squadre = await repo.squadre_match(match_id) if match else {}
    if torneo is None or not (user_id in squadre or registrazioni.e_moderatore(bot, torneo, user_id)):
        raise ErroreAC("ac_match_sconosciuto")
    guild_id = torneo["guild_id"]

    def voce(uid: int) -> dict:
        return {"id": str(uid), "nome": nome_visibile(bot, guild_id, uid)}

    numeri = sorted({n for n in squadre.values() if n is not None})
    fine, definitiva = fine_revisione(torneo)
    return {
        "match": match["id"], "nome": match["nome"], "stato": match["stato"], "turno": match["turno"],
        "torneo": {"id": torneo["id"], "nome": torneo["nome"], "gioco": torneo["gioco"]},
        "previsto_il": match["previsto_il"].isoformat() if match["previsto_il"] else None,
        "avversari": [voce(u) for u, sq in squadre.items() if u != user_id and (squadre.get(user_id) is None or sq != squadre[user_id])],
        "squadre": [{"numero": n, "giocatori": [voce(u) for u, s in squadre.items() if s == n]} for n in numeri],
        "microfono": torneo["microfono"],
        "revisione": {"giorni": torneo["revisione_giorni"], "fine": fine.isoformat(), "definitiva": definitiva},
    }


async def classifica_con_nomi(bot, torneo) -> dict:
    """La classifica del torneo con il nome visibile di ogni riga (`nome`), più l'`etag` del contenuto."""
    dati = await punteggi.classifica_torneo(torneo["id"])
    for riga in dati["righe"]:
        riga["nome"] = nome_visibile(bot, torneo["guild_id"], int(riga["giocatore"]))
    dati["etag"] = etag_di(dati)
    return dati


def etag_di(dati: dict) -> str:
    """Un'impronta breve del contenuto (senza l'etag stesso): cambia solo se cambia la classifica."""
    grezzo = json.dumps({k: v for k, v in dati.items() if k != "etag"}, sort_keys=True, ensure_ascii=False).encode()
    return hashlib.sha256(grezzo).hexdigest()[:20]
