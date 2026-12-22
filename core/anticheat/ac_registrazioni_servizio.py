"""
core/anticheat/ac_registrazioni_servizio.py
===========================================
Registrazioni integrali delle partite (D164, #108): il video resta sul PC del giocatore, il servizio tiene solo l'impronta SHA-256 di ogni
pezzo chiuso durante il match. Se un moderatore (o il regolamento) chiede la registrazione, il giocatore carica i pezzi e il servizio
controlla che ognuno coincida con l'impronta ricevuta in partita; pezzo mancante, diverso o fuori tempo = segnalazione ai moderatori, che
decidono. Nessuna decisione automatica sulla persona. Serve il consenso valido del modulo `registrazione`, anche per il caricamento.
Funzioni coperte: SPEC D.17 (#108, D167)
Dipende da: core/anticheat/iyokai_ac_logic.py, core/repositories/tornei_repo.py, core/anticheat/ac_spazio_servizio.py (controllo dell'oggetto caricato)
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timezone

import discord

from core import iyokai_ac_logic as logica
from core.i18n import lingua_risposta, t
from core.iyokai_ac_logic import ErroreAC
from core.repositories.tornei_repo import tornei_repo as repo

logger = logging.getLogger("iyokai.ac")

MAX_PEZZI = 5000
GIORNI_PREDEFINITI, GIORNI_MASSIMI = 7, 30
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _pezzo(dati: object) -> tuple[int, int, str]:
    """`{match, numero, sha256}` controllato: interi veri (non bool) e impronta di 64 caratteri esadecimali minuscoli."""
    if not isinstance(dati, dict):
        raise ErroreAC("ac_impronta_non_valida")
    match, numero, sha = dati.get("match"), dati.get("numero"), dati.get("sha256")
    if any(isinstance(v, bool) or not isinstance(v, int) for v in (match, numero)) or not 0 <= numero <= MAX_PEZZI \
            or not isinstance(sha, str) or not _SHA256.match(sha):
        raise ErroreAC("ac_impronta_non_valida")
    return match, numero, sha


async def _consenso_registrazione(user_id: int, torneo) -> None:
    riga = await repo.ultimo_consenso(user_id, torneo["id"], logica.MODULO_REGISTRAZIONE)
    if not logica.consenso_valido(riga, torneo["versione_informativa"]):
        raise ErroreAC("ac_consenso_mancante")


async def registra_impronta(user_id: int, dati: object) -> str:
    """Durante il match: salva l'impronta di un pezzo appena chiuso. Solo match in corso, solo un giocatore del match, solo con il consenso."""
    match_id, numero, sha = _pezzo(dati)
    match = await repo.match(match_id)
    if match is None or match["stato"] != "in_corso" or user_id not in await repo.giocatori_match(match_id):
        raise ErroreAC("ac_match_non_attivo")
    torneo = await repo.torneo(match["torneo_id"])
    if torneo is None or torneo["stato"] != "aperto":
        raise ErroreAC("ac_match_non_attivo")
    await _consenso_registrazione(user_id, torneo)
    esito = await repo.salva_impronta(match_id, user_id, numero, sha)
    if esito == "diversa":
        raise ErroreAC("ac_impronta_diversa")
    return esito


# ---------------------------------------------------------------- richiesta del moderatore
def e_moderatore(bot, torneo, user_id: int) -> bool:
    """L'organizzatore del torneo, oppure chi nel server può gestire il server o moderare i membri."""
    if torneo["organizzatore_id"] == user_id:
        return True
    guild = bot.get_guild(torneo["guild_id"])
    membro = guild.get_member(user_id) if guild else None
    return bool(membro and (membro.guild_permissions.administrator or membro.guild_permissions.manage_guild
                            or membro.guild_permissions.moderate_members))


async def _torneo_e_match(bot, user_id: int, match_id: int):
    match = await repo.match(match_id)
    torneo = await repo.torneo(match["torneo_id"]) if match else None
    if torneo is None or not e_moderatore(bot, torneo, user_id):
        raise ErroreAC("ac_match_sconosciuto")  # la stessa risposta per «non esiste» e «non sei moderatore»
    return match, torneo


async def richiedi_registrazione(bot, moderatore_id: int, match_id: int, giocatore_id: int, motivo: object):
    """Il moderatore chiede la registrazione di un giocatore per un match, con il motivo scritto (resta nel registro)."""
    match, torneo = await _torneo_e_match(bot, moderatore_id, match_id)
    motivo = logica.pulisci(motivo if isinstance(motivo, str) else "", 500)
    if not motivo:
        raise ErroreAC("ac_motivo_richiesta_mancante")
    if giocatore_id not in await repo.giocatori_match(match_id):
        raise ErroreAC("ac_giocatore_non_iscritto", utente=str(giocatore_id))
    if match["stato"] == "programmato":
        raise ErroreAC("ac_match_stato")
    riga = await repo.crea_richiesta_registrazione(match_id, giocatore_id, moderatore_id, motivo, torneo["registrazione_giorni"])
    return riga or await repo.richiesta_registrazione(match_id, giocatore_id)


async def imposta_regola(bot, moderatore_id: int, torneo_id: int, da_turno: object, giorni: object) -> None:
    """La regola del torneo: dal turno indicato in poi la registrazione di ogni giocatore si chiede da sola a fine match (vuoto = mai)."""
    torneo = await repo.torneo(torneo_id)
    if torneo is None or not e_moderatore(bot, torneo, moderatore_id):
        raise ErroreAC("ac_torneo_sconosciuto")
    if da_turno is not None and (isinstance(da_turno, bool) or not isinstance(da_turno, int) or not 1 <= da_turno <= 1000):
        raise ErroreAC("ac_regola_non_valida")
    if isinstance(giorni, bool) or not isinstance(giorni, int) or not 1 <= giorni <= GIORNI_MASSIMI:
        raise ErroreAC("ac_regola_non_valida")
    await repo.imposta_regola_registrazione(torneo_id, da_turno, giorni)


async def richieste_del_regolamento(match, torneo) -> int:
    """A fine match, se il regolamento lo chiede per questo turno, crea la richiesta per ogni giocatore. Ritorna quante ne ha create."""
    if torneo["registrazione_da_turno"] is None or match["turno"] < torneo["registrazione_da_turno"]:
        return 0
    create = 0
    for g in await repo.giocatori_match(match["id"]):
        if await repo.crea_richiesta_registrazione(match["id"], g, None, "regolamento", torneo["registrazione_giorni"]):
            create += 1
    return create


# ---------------------------------------------------------------- stato e caricamento
def _esito(attese: dict[int, str], caricati: dict[int, bool]) -> str:
    """`completata` (ogni pezzo atteso c'è e coincide), `diverso` (almeno un pezzo non coincide), `mancanti` (nessuna impronta ricevuta
    in partita) o `scaduta` (mancano dei pezzi: vale solo a scadenza avvenuta)."""
    if not all(caricati.values()):
        return "diverso"
    if not attese:
        return "mancanti"
    return "completata" if set(attese) <= set(caricati) else "scaduta"


async def stato_richiesta(match_id: int, user_id: int) -> dict | None:
    """Per il giocatore: la sua richiesta (o None), con quanti pezzi sono attesi, caricati e quanti non coincidono."""
    richiesta = await repo.richiesta_registrazione(match_id, user_id)
    if richiesta is None:
        return None
    attese = await repo.impronte(match_id, user_id)
    caricati = await repo.caricamenti(richiesta["id"])
    return {"match": match_id, "stato": richiesta["stato"], "problema": richiesta["problema"], "scade_il": richiesta["scade_il"].isoformat(),
            "motivo": richiesta["motivo"], "pezzi_attesi": len(attese), "pezzi_caricati": len(caricati),
            "pezzi_diversi": sorted(n for n, ok in caricati.items() if not ok),
            "pezzi_mancanti": sorted(n for n in attese if n not in caricati)[:200]}


async def registra_caricamento(user_id: int, dati: object):
    """Il giocatore ha caricato un pezzo: si confronta con l'impronta di partita. Rifiutato oltre la scadenza e senza consenso valido."""
    match_id, numero, sha = _pezzo(dati)
    richiesta = await repo.richiesta_registrazione(match_id, user_id)
    if richiesta is None:
        raise ErroreAC("ac_nessuna_richiesta")
    if richiesta["stato"] != "in_attesa":
        raise ErroreAC("ac_richiesta_chiusa")
    if richiesta["scade_il"] <= datetime.now(timezone.utc):
        raise ErroreAC("ac_richiesta_scaduta")
    match = await repo.match(match_id)
    await _consenso_registrazione(user_id, await repo.torneo(match["torneo_id"]))
    attese = await repo.impronte(match_id, user_id)
    reale = sha
    if numero in attese:  # D167: si guarda l'oggetto caricato davvero (peso e impronta), non solo ciò che dichiara il client
        from core import ac_spazio_servizio as spazio

        reale = await spazio.verifica_oggetto(match_id, user_id, numero)
    coincide = attese.get(numero) == sha == reale
    await repo.salva_caricamento(richiesta["id"], numero, reale or sha, coincide)
    if not coincide:
        return richiesta, "diverso"
    if _esito(attese, await repo.caricamenti(richiesta["id"])) == "completata":
        await repo.segna_richiesta(richiesta["id"], "completata")
        return richiesta, "completata"
    return richiesta, "in_corso"


async def segnala(bot, richiesta, problema: str) -> bool:
    """Una sola volta per richiesta: la porta allo stato «segnalata» e avvisa chi organizza il torneo. Decidono i moderatori."""
    if not await repo.segna_richiesta(richiesta["id"], "segnalata", problema):
        return False
    match = await repo.match(richiesta["match_id"])
    torneo = await repo.torneo(match["torneo_id"])
    organizzatore = torneo["organizzatore_id"]
    testo = t("ac_avviso_registrazione", await lingua_risposta(None, organizzatore), torneo=torneo["nome"][:80], match=match["nome"][:80],
              utente=str(richiesta["user_id"]), problema=t(f"ac_problema_{problema}", await lingua_risposta(None, organizzatore)))
    try:
        utente = await bot.fetch_user(organizzatore)
        await utente.send(testo[:1900], allowed_mentions=discord.AllowedMentions.none())
    except discord.HTTPException:
        logger.info("Avviso di registrazione non recapitato all'organizzatore del torneo %s.", torneo["id"])
    return True


async def controlla_scadute(bot) -> int:
    """Ogni minuto: le richieste scadute con pezzi mancanti vanno ai moderatori; quelle complete si chiudono. Ritorna quante ne ha segnalate."""
    segnalate = 0
    for r in await repo.richieste_scadute():
        esito = _esito(await repo.impronte(r["match_id"], r["user_id"]), await repo.caricamenti(r["id"]))
        if esito == "completata":
            await repo.segna_richiesta(r["id"], "completata")
        elif await segnala(bot, r, esito):
            segnalate += 1
    return segnalate
