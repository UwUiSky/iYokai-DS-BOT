"""
core/tornei/tornei_sessione_servizio.py
=======================================
Registrazione cifrata dell'intera sessione di un torneo con l'AC (D197, D16): avvio e ripresa (il PC riceve la chiave, che qui resta avvolta),
pezzi in catena con firma, caricamento con tetto e riprese sul nostro server, chiusura, visione dei moderatori con controllo della catena e
pulizia alla fine della finestra di revisione. Serve il consenso valido del modulo `registrazione`. Nessuna decisione sulla persona.
Funzioni coperte: SPEC D.20 (TR1, #179)
Dipende da: core/tornei/tornei_sessione_logic.py, core/repositories/tornei_sessioni_repo.py, core/anticheat/ac_spazio_servizio.py (solo i token a tempo)
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import logging
import os
import secrets
from pathlib import Path

from core import ac_registrazioni_servizio as registrazioni
from core import ac_spazio_servizio as spazio
from core import tornei_sessione_logic as logica
from core.iyokai_ac_logic import ErroreAC
from core.repositories.tornei_repo import tornei_repo as repo
from core.repositories.tornei_sessioni_repo import sessioni_repo as sessioni

logger = logging.getLogger("iyokai.ac")


# ---------------------------------------------------------------- chiave della sessione (avvolta nel database)
def _aad(torneo_id: int, user_id: int) -> bytes:
    return f"tornei-sessione:{int(torneo_id)}:{int(user_id)}".encode()


def _chiave_servizio() -> str:
    from core.config import config

    valore = getattr(config, "OAUTH_ENCRYPTION_KEY", "")
    if not valore:
        raise ErroreAC("ac_destinazione_assente")
    return valore


def avvolgi(chiave: bytes, torneo_id: int, user_id: int) -> str:
    from core.oauth_crypto import encrypt_token

    return encrypt_token(base64.b64encode(chiave).decode(), _chiave_servizio(), aad=_aad(torneo_id, user_id))


def svolgi(riga) -> bytes:
    """La chiave in chiaro, solo in memoria e solo per una richiesta. Cifratura rotta = `ac_destinazione_assente`."""
    from core.oauth_crypto import decrypt_token

    try:
        return base64.b64decode(decrypt_token(riga["chiave_avvolta"], _chiave_servizio(), aad=_aad(riga["torneo_id"], riga["user_id"])))
    except Exception:  # noqa: BLE001 - cifrato alterato o chiave cambiata: nessun dato in chiaro, nessun dettaglio
        raise ErroreAC("ac_destinazione_assente") from None


# ---------------------------------------------------------------- tetti e percorsi
def tetto_byte(ambiente=None) -> int:
    ambiente = os.environ if ambiente is None else ambiente
    try:
        mb = int(ambiente.get("AC_SESSIONE_MB", logica.TETTO_PREDEFINITO_MB))
    except (TypeError, ValueError):
        mb = logica.TETTO_PREDEFINITO_MB
    return max(0, min(mb, 200_000)) * 1024 * 1024


def percorso_pezzo(torneo_id: int, user_id: int, numero: int, ambiente=None) -> Path:
    """Solo interi nel percorso: nessun nome scelto da fuori diventa un percorso su disco."""
    ambiente = os.environ if ambiente is None else ambiente
    base = Path(ambiente.get("AC_SESSIONE_DIR") or "data/ac_sessioni")
    return base / str(int(torneo_id)) / str(int(user_id)) / f"{int(numero):06d}.part"


def _intero(dati: object, campo: str, minimo: int = 0, massimo: int = 2**31 - 1) -> int:
    valore = dati.get(campo) if isinstance(dati, dict) else None
    if isinstance(valore, bool) or not isinstance(valore, int) or not minimo <= valore <= massimo:
        raise ErroreAC("ac_sessione_non_valida")
    return valore


async def _consenso(user_id: int, torneo) -> None:
    await registrazioni._consenso_registrazione(user_id, torneo)


async def _torneo_del_giocatore(user_id: int, torneo_id: int):
    torneo = await repo.torneo(torneo_id)
    if torneo is None or not await repo.e_iscritto(torneo_id, user_id) or await repo.e_escluso(torneo_id, user_id):
        raise ErroreAC("ac_torneo_sconosciuto")
    return torneo


# ---------------------------------------------------------------- avvio, pezzi, chiusura
async def avvia(user_id: int, dati: object) -> dict:
    """`{torneo}` -> `{sessione, chiave, ultimo_numero, ultima_catena}`. Se la sessione c'è già (dopo il riavvio del PC) riprende, con la stessa chiave."""
    torneo_id = _intero(dati, "torneo", 1)
    torneo = await _torneo_del_giocatore(user_id, torneo_id)
    if torneo["stato"] != "aperto" or not torneo["ac_richiesto"] or await repo.piattaforma_di(torneo_id, user_id) != "pc":   # D202: solo PC
        raise ErroreAC("ac_sessione_chiusa")
    await _consenso(user_id, torneo)
    riga = await sessioni.sessione(torneo_id, user_id)
    if riga is None:
        chiave = secrets.token_bytes(32)
        riga = await sessioni.crea(torneo_id, user_id, avvolgi(chiave, torneo_id, user_id))
    if riga["stato"] != "aperta":
        raise ErroreAC("ac_sessione_chiusa")
    return {"sessione": riga["id"], "chiave": base64.b64encode(svolgi(riga)).decode(), "ultimo_numero": riga["ultimo_numero"],
            "ultima_catena": riga["ultima_catena"] or logica.CATENA_INIZIALE}


async def _sessione_propria(user_id: int, dati: object):
    riga = await sessioni.sessione_per_id(_intero(dati, "sessione", 1))
    if riga is None or riga["user_id"] != user_id:
        raise ErroreAC("ac_sessione_assente")  # la stessa risposta per «non esiste» e «non è tua»
    return riga


async def _sessione_aperta(user_id: int, dati: object):
    riga = await _sessione_propria(user_id, dati)
    if riga["stato"] != "aperta":
        raise ErroreAC("ac_sessione_chiusa")
    return riga


async def registra_pezzo(user_id: int, dati: object) -> dict:
    """
    `{sessione, numero, byte, sha256, catena, firma}`: il pezzo deve essere il successivo, la catena deve tornare con quella del servizio e la
    firma deve essere fatta con la chiave della sessione. Un rinvio identico dopo un'interruzione dà `gia_presente`.
    """
    riga = await _sessione_aperta(user_id, dati)
    numero = _intero(dati, "numero", 0, logica.MAX_PEZZI - 1)
    byte = _intero(dati, "byte", 1, logica.MAX_BYTE_PEZZO)
    sha, catena, firma = dati.get("sha256"), dati.get("catena"), dati.get("firma")
    if not (logica.e_sha256(sha) and logica.e_sha256(catena) and logica.e_sha256(firma)):
        raise ErroreAC("ac_sessione_non_valida")
    torneo = await repo.torneo(riga["torneo_id"])
    await _consenso(user_id, torneo)
    esistente = await sessioni.pezzo(riga["id"], numero)
    if esistente is not None:
        if (esistente["sha256"], esistente["catena"], esistente["firma"], esistente["byte"]) == (sha, catena, firma, byte):
            return {"esito": "gia_presente"}
        raise ErroreAC("ac_sessione_catena")
    if numero != riga["ultimo_numero"] + 1:
        raise ErroreAC("ac_sessione_ordine")
    if logica.catena_successiva(riga["ultima_catena"], numero, sha) != catena:
        raise ErroreAC("ac_sessione_catena")
    if not logica.firma_valida(svolgi(riga), riga["id"], numero, catena, firma):
        raise ErroreAC("ac_sessione_firma")
    if riga["byte_totali"] + byte > tetto_byte():
        raise ErroreAC("ac_sessione_tetto")
    if not await sessioni.aggiungi_pezzo(riga["id"], numero, byte, sha, catena, firma):
        raise ErroreAC("ac_sessione_ordine")  # un'altra richiesta è arrivata prima
    return {"esito": "ok"}


async def destinazione(user_id: int, dati: object) -> dict:
    """`{sessione, numero}` -> URL a tempo (PUT) del nostro server per un pezzo già dichiarato. Riprese: si può chiedere di nuovo."""
    riga = await _sessione_propria(user_id, dati)  # anche a sessione chiusa, fino alla scadenza: i pezzi dichiarati si possono ancora caricare
    numero = _intero(dati, "numero", 0, logica.MAX_PEZZI - 1)
    pezzo = await sessioni.pezzo(riga["id"], numero)
    if pezzo is None:
        raise ErroreAC("ac_sessione_ordine")
    if spazio.quota_ripiego_byte() == 0:
        raise ErroreAC("ac_destinazione_assente")
    token = spazio.crea_token({"a": "sput", "s": riga["id"], "n": numero})
    return {"numero": numero, "metodo": "PUT", "url": f"/api/ac/sessione-reg/deposito/{token}", "byte": pezzo["byte"], "sha256": pezzo["sha256"]}


async def pezzo_del_token(token: object, azione: str):
    """La riga del pezzo e della sessione legata a un token valido, o None."""
    dati = spazio.leggi_token(token)
    if not dati or dati.get("a") != ("sput" if azione == "put" else "sget"):
        return None
    sessione = await sessioni.sessione_per_id(int(dati["s"])) if isinstance(dati.get("s"), int) else None
    pezzo = await sessioni.pezzo(sessione["id"], int(dati["n"])) if sessione and isinstance(dati.get("n"), int) else None
    return (sessione, pezzo) if pezzo else None


async def scrivi_pezzo(sessione, pezzo, blocchi, lunghezza: int | None, ambiente=None) -> str:
    """Il pezzo arriva in streaming: peso esatto e impronta uguale a quella dichiarata (D167). `ok`, `peso`, `impronta` o `tetto`."""
    if lunghezza != pezzo["byte"]:
        return "peso"
    percorso = percorso_pezzo(sessione["torneo_id"], sessione["user_id"], pezzo["numero"], ambiente)
    await asyncio.to_thread(percorso.parent.mkdir, parents=True, exist_ok=True)
    temporaneo = percorso.with_suffix(f".{secrets.token_hex(4)}.tmp")
    h, letti = hashlib.sha256(), 0
    try:
        f = await asyncio.to_thread(open, temporaneo, "wb")
        try:
            async for blocco in blocchi:
                letti += len(blocco)
                if letti > pezzo["byte"]:
                    return "peso"
                h.update(blocco)
                await asyncio.to_thread(f.write, blocco)
        finally:
            await asyncio.to_thread(f.close)
        if letti != pezzo["byte"]:
            return "peso"
        if h.hexdigest() != pezzo["sha256"]:
            return "impronta"
        await asyncio.to_thread(os.replace, temporaneo, percorso)
        await sessioni.segna_caricato(sessione["id"], pezzo["numero"])
        return "ok"
    finally:
        await asyncio.to_thread(temporaneo.unlink, missing_ok=True)


async def stato(user_id: int, torneo_id: int) -> dict | None:
    """Per il giocatore: a che punto è la sua sessione (quanti pezzi dichiarati e quanti caricati, quali mancano)."""
    riga = await sessioni.sessione(torneo_id, user_id)
    if riga is None:
        return None
    pezzi = await sessioni.pezzi(riga["id"])
    return {"sessione": riga["id"], "stato": riga["stato"], "pezzi": len(pezzi), "caricati": sum(1 for p in pezzi if p["caricato"]),
            "da_caricare": [p["numero"] for p in pezzi if not p["caricato"]][:200], "scade_il": riga["scade_il"].isoformat() if riga["scade_il"] else None}


async def chiudi(user_id: int, dati: object) -> dict:
    """Fine della sessione: da qui parte la finestra di revisione del torneo. I pezzi non ancora caricati si possono ancora caricare fino alla scadenza."""
    riga = await _sessione_propria(user_id, dati)
    torneo = await repo.torneo(riga["torneo_id"])
    await sessioni.chiudi(riga["id"], torneo["registrazione_giorni"])
    return await stato(user_id, riga["torneo_id"])


# ---------------------------------------------------------------- revisione
async def visione(bot, moderatore_id: int, torneo_id: int, giocatore_id: int, base_url: str = "") -> dict:
    """
    Solo organizzatore o moderatori di QUEL torneo (per gli altri la stessa risposta di «non esiste»). Dà la catena controllata, la chiave per
    decifrare e gli URL a tempo dei pezzi caricati. Ogni visione finisce nel log (chi, torneo, giocatore), mai chiave né URL.
    """
    torneo = await repo.torneo(torneo_id)
    if torneo is None or not registrazioni.e_moderatore(bot, torneo, moderatore_id):
        raise ErroreAC("ac_torneo_sconosciuto")
    riga = await sessioni.sessione(torneo_id, giocatore_id)
    if riga is None:
        raise ErroreAC("ac_torneo_sconosciuto")
    chiave = svolgi(riga)
    pezzi = await sessioni.pezzi(riga["id"])
    logger.info("Visione sessione AC: moderatore %s, torneo %s, giocatore %s, %d pezzi.", moderatore_id, torneo_id, giocatore_id, len(pezzi))
    controllo = logica.controlla_catena([dict(p) for p in pezzi], chiave, riga["id"])
    uscita = [{"numero": p["numero"], "byte": p["byte"], "sha256": p["sha256"],
               "url": base_url + f"/api/ac/sessione-reg/deposito/{spazio.crea_token({'a': 'sget', 's': riga['id'], 'n': p['numero']})}"}
              for p in pezzi if p["caricato"]][:2000]
    return {"sessione": riga["id"], "stato": riga["stato"], "catena": controllo, "chiave": base64.b64encode(chiave).decode(),
            "pezzi_dichiarati": len(pezzi), "pezzi": uscita}


# ---------------------------------------------------------------- chiusura dei tornei e pulizia
async def chiudi_sessioni_dei_tornei_finiti() -> int:
    """Giro periodico: le sessioni ancora aperte di un torneo chiuso si chiudono (parte la finestra di revisione). Ritorna quante."""
    n = 0
    for r in await sessioni.aperte_di_tornei_chiusi():
        n += 1 if await sessioni.chiudi(r["id"], r["registrazione_giorni"]) else 0
    return n


async def pulisci(limite: int = 100, ambiente=None) -> int:
    """Alla fine della finestra di revisione: cancella i pezzi dal disco e la sessione (con la chiave) dal database. Ritorna quante."""
    tolte = 0
    for r in await sessioni.scadute(limite):
        percorsi = [percorso_pezzo(r["torneo_id"], r["user_id"], p["numero"], ambiente) for p in await sessioni.pezzi(r["id"])]
        await asyncio.to_thread(_cancella_pezzi, percorsi)   # #150: fino a migliaia di file, mai nel ciclo degli eventi
        await sessioni.togli(r["id"])
        tolte += 1
    return tolte


def _cancella_pezzi(percorsi: list[Path]) -> None:
    """Cancella i pezzi di una sessione scaduta (quelli che mancano non contano). Legge il disco: si chiama in un thread."""
    for percorso in percorsi:
        percorso.unlink(missing_ok=True)


def _cartelle_sessioni(base: Path) -> tuple[list[Path], list[tuple[Path, Path]]]:
    """Le cartelle dei tornei e le coppie (torneo, utente) sotto `base`, solo con nomi numerici. Legge il disco: si chiama in un thread."""
    if not base.is_dir():
        return [], []
    tornei = [torneo for torneo in base.iterdir() if torneo.is_dir() and torneo.name.isdigit()]
    return tornei, [(torneo, utente) for torneo in tornei for utente in torneo.iterdir() if utente.is_dir() and utente.name.isdigit()]


def _svuota_cartella(cartella: Path) -> int:
    """Cancella i `.part` di una cartella e la cartella se resta vuota. Ritorna quanti file. Si chiama in un thread."""
    tolti = 0
    for file in cartella.glob("*.part"):
        file.unlink(missing_ok=True)
        tolti += 1
    try:
        cartella.rmdir()
    except OSError:
        pass
    return tolti


def _togli_se_vuote(cartelle: list[Path]) -> None:
    """Toglie le cartelle dei tornei rimaste vuote. Si chiama in un thread."""
    for cartella in cartelle:
        try:
            cartella.rmdir()
        except OSError:
            pass


async def pulisci_orfani(ambiente=None) -> int:
    """
    D199: i pezzi su disco di una sessione che nel database non c'è più (il torneo è sparito con i dati del server, CASCADE) si cancellano.
    Ritorna quanti file. La riga della sessione nasce prima del primo file: una cartella senza riga non è di nessuno.
    Il disco si legge in un thread (#150): molte cartelle non fermano il bot.
    """
    ambiente = os.environ if ambiente is None else ambiente
    base = Path(ambiente.get("AC_SESSIONE_DIR") or "data/ac_sessioni")
    tolti = 0
    tornei, coppie = await asyncio.to_thread(_cartelle_sessioni, base)
    for cartella_torneo, cartella_utente in coppie:
        if await sessioni.sessione(int(cartella_torneo.name), int(cartella_utente.name)) is not None:
            continue
        tolti += await asyncio.to_thread(_svuota_cartella, cartella_utente)
    await asyncio.to_thread(_togli_se_vuote, tornei)
    return tolti
