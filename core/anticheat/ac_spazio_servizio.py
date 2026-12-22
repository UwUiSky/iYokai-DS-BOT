"""
core/anticheat/ac_spazio_servizio.py
====================================
Dove vanno le registrazioni dei tornei (D167, D16): lo spazio S3 del server che ospita (impostazione unica per `/admin-torneo spazio` e
pannello), gli URL firmati per i pezzi richiesti (solo con una richiesta aperta, il consenso del modulo registrazione e l'impronta già
ricevuta in partita), il controllo diretto dell'oggetto caricato, il ripiego sul nostro server con quota per torneo, la visione a tempo
per i moderatori e la cancellazione alla fine della finestra di revisione.
Funzioni coperte: SPEC D.17 (#108, D167)
Dipende da: core/anticheat/ac_spazio.py, core/anticheat/ac_registrazioni_servizio.py, core/repositories/tornei_repo.py
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import logging
import os
import secrets
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from core.json_sicuro import carica_json
from core.confronto_sicuro import uguali
from core import ac_registrazioni_servizio as registrazioni
from core import ac_spazio as spazio_s3
from core.iyokai_ac_logic import ErroreAC
from core.repositories.tornei_repo import tornei_repo as repo

logger = logging.getLogger("iyokai.ac")

MAX_PEZZI_PER_RICHIESTA = 50
MAX_PEZZI_VISIONE = 200
RIPIEGO_MB_PREDEFINITO = 200  # per torneo; 0 = ripiego spento (variabile `AC_RIPIEGO_MB`)
SCADENZA_RIPIEGO_S = 15 * 60


# ---------------------------------------------------------------- impostazione dello spazio (comando e pannello)
async def stato_spazio(guild_id: int) -> dict:
    """Quello che si può mostrare: se c'è, dove, e se la prova è riuscita. Chiave e segreto non escono mai."""
    riga = await repo.spazio(guild_id)
    if riga is None:
        return {"impostato": False}
    return {"impostato": True, "endpoint": riga["endpoint"], "regione": riga["regione"], "bucket": riga["bucket"],
            "provato_ok": riga["provato_ok"], "vincola": riga["vincola"]}


async def imposta_spazio(guild_id: int, user_id: int, endpoint: object, regione: object, bucket: object, chiave: object, segreto: object) -> dict:
    """Controlla, prova il collegamento (scrive, rilegge e cancella un oggettino) e solo se funziona salva con le credenziali cifrate."""
    host, regione, bucket, chiave, segreto = spazio_s3.valida_campi(endpoint, regione, bucket, chiave, segreto)
    spazio_s3._chiave_cifratura()  # senza cifratura non si fa nemmeno la prova in rete
    prova = spazio_s3.Spazio(host, regione, bucket, chiave, segreto)
    funziona, vincola = await spazio_s3.prova_collegamento(prova)
    if not funziona:
        raise ErroreAC("ac_spazio_prova_fallita")
    await repo.salva_spazio(guild_id, host, regione, bucket, spazio_s3.cifra(guild_id, chiave), spazio_s3.cifra(guild_id, segreto),
                            vincola, True, user_id)
    return {"impostato": True, "endpoint": host, "regione": regione, "bucket": bucket, "provato_ok": True, "vincola": vincola}


async def togli_spazio(guild_id: int) -> bool:
    """Si toglie solo se nello spazio non restano pezzi da cancellare: senza le credenziali il bot non potrebbe più farlo (D167)."""
    if await repo.conta_oggetti_s3(guild_id):
        raise ErroreAC("ac_spazio_oggetti_presenti")
    return await repo.togli_spazio(guild_id)


# ---------------------------------------------------------------- ripiego sul nostro server
def quota_ripiego_byte(ambiente=None) -> int:
    ambiente = os.environ if ambiente is None else ambiente
    try:
        mb = int(ambiente.get("AC_RIPIEGO_MB", RIPIEGO_MB_PREDEFINITO))
    except (TypeError, ValueError):
        mb = RIPIEGO_MB_PREDEFINITO
    return max(0, min(mb, 100_000)) * 1024 * 1024


def cartella_ripiego(ambiente=None) -> Path:
    ambiente = os.environ if ambiente is None else ambiente
    return Path(ambiente.get("AC_RIPIEGO_DIR") or "data/ac_ripiego")


def percorso_ripiego(torneo_id: int, match_id: int, user_id: int, numero: int, ambiente=None) -> Path:
    """Solo interi nel percorso: nessun nome scelto da fuori diventa un percorso su disco."""
    return cartella_ripiego(ambiente) / str(int(torneo_id)) / str(int(match_id)) / f"{int(user_id)}-{int(numero)}.part"


def _chiave_token() -> bytes | None:
    from core.config import config

    segreto = getattr(config, "OAUTH_ENCRYPTION_KEY", "")
    return hashlib.sha256(b"ac-ripiego:" + segreto.encode()).digest() if segreto else None


def crea_token(dati: dict, scadenza_s: int = SCADENZA_RIPIEGO_S, ora: float | None = None) -> str:
    chiave = _chiave_token()
    if chiave is None:
        raise ErroreAC("ac_destinazione_assente")
    corpo = base64.urlsafe_b64encode(json.dumps({**dati, "e": int((ora or time.time()) + scadenza_s)}, separators=(",", ":")).encode()).decode().rstrip("=")
    return corpo + "." + hmac.new(chiave, corpo.encode(), hashlib.sha256).hexdigest()


def leggi_token(token: object, ora: float | None = None) -> dict | None:
    """I dati del token se la firma è giusta e non è scaduto, altrimenti None (mai un motivo: stessa risposta per tutto)."""
    chiave = _chiave_token()
    if chiave is None or not isinstance(token, str) or token.count(".") != 1 or len(token) > 600:
        return None
    corpo, firma = token.split(".")
    if not uguali(hmac.new(chiave, corpo.encode(), hashlib.sha256).hexdigest(), firma):
        return None
    try:
        dati = carica_json(base64.urlsafe_b64decode(corpo + "=" * (-len(corpo) % 4)))
    except (ValueError, TypeError):
        return None
    if not isinstance(dati, dict) or not isinstance(dati.get("e"), int) or dati["e"] < (ora or time.time()):
        return None
    return dati


def percorso_url_ripiego(token: str) -> str:
    return f"/api/ac/registrazione/deposito/{token}"


async def riga_del_token(dati: dict, azione: str):
    """La riga `ac_oggetti` a cui il token dà diritto (e solo quella), oppure None."""
    if dati.get("a") != azione or any(isinstance(dati.get(k), bool) or not isinstance(dati.get(k), int) for k in ("m", "u", "n")):
        return None
    riga = await repo.oggetto(dati["m"], dati["u"], dati["n"])
    return riga if riga is not None and riga["dove"] == "ripiego" else None


async def scrivi_ripiego(riga, blocchi, lunghezza: int | None, ambiente=None) -> str:
    """
    Riceve il pezzo in streaming: peso esatto (quello firmato), impronta calcolata mentre scrive e confrontata con quella di partita.
    Il file non si apre né si legge: si scrive e basta. Ritorna `ok`; `peso` o `impronta` se non torna (e il file non resta).
    """
    if lunghezza != riga["byte"]:
        return "peso"
    percorso = percorso_ripiego(riga["torneo_id"], riga["match_id"], riga["user_id"], riga["numero"], ambiente)
    await asyncio.to_thread(percorso.parent.mkdir, parents=True, exist_ok=True)
    temporaneo = percorso.with_suffix(f".{secrets.token_hex(4)}.tmp")
    h, letti = hashlib.sha256(), 0
    try:
        f = await asyncio.to_thread(open, temporaneo, "wb")
        try:
            async for blocco in blocchi:
                letti += len(blocco)
                if letti > riga["byte"]:
                    return "peso"
                h.update(blocco)
                await asyncio.to_thread(f.write, blocco)
        finally:
            await asyncio.to_thread(f.close)
        if letti != riga["byte"]:
            return "peso"
        if h.hexdigest() != riga["sha256"]:
            return "impronta"
        await asyncio.to_thread(os.replace, temporaneo, percorso)
        await repo.segna_oggetto(riga["match_id"], riga["user_id"], riga["numero"], "caricato", h.hexdigest())
        return "ok"
    finally:
        await asyncio.to_thread(temporaneo.unlink, missing_ok=True)


# ---------------------------------------------------------------- URL firmati per il giocatore
def _chiave_oggetto(torneo_id: int, match_id: int, user_id: int, numero: int) -> str:
    return f"ac/{int(torneo_id)}/{int(match_id)}/{int(user_id)}/{int(numero):05d}-{secrets.token_hex(6)}.part"


def _pezzi_chiesti(dati: object) -> tuple[int, list[tuple[int, int, str]]]:
    if not isinstance(dati, dict) or isinstance(dati.get("match"), bool) or not isinstance(dati.get("match"), int):
        raise ErroreAC("ac_impronta_non_valida")
    grezzi = dati.get("pezzi")
    if not isinstance(grezzi, list) or not 1 <= len(grezzi) <= MAX_PEZZI_PER_RICHIESTA:
        raise ErroreAC("ac_impronta_non_valida")
    pezzi = []
    for g in grezzi:
        match, numero, sha = registrazioni._pezzo({"match": dati["match"], "numero": g.get("numero") if isinstance(g, dict) else None,
                                                   "sha256": g.get("sha256") if isinstance(g, dict) else None})
        byte = g.get("byte")
        if isinstance(byte, bool) or not isinstance(byte, int) or not 1 <= byte <= spazio_s3.MAX_BYTE_PEZZO:
            raise ErroreAC("ac_impronta_non_valida")
        pezzi.append((numero, byte, sha))
    if len({p[0] for p in pezzi}) != len(pezzi):
        raise ErroreAC("ac_impronta_non_valida")
    return dati["match"], pezzi


async def destinazioni(user_id: int, dati: object, ambiente=None) -> dict:
    """
    `{match, pezzi: [{numero, byte, sha256}]}` -> URL firmati (PUT, 15 minuti) per i pezzi richiesti. Solo con una richiesta aperta per
    QUEL giocatore e QUEL match, il consenso del modulo registrazione valido adesso, e solo per pezzi di cui il servizio ha già l'impronta
    di partita (uguale a quella dichiarata): non si firma mai un posto per un file qualunque.
    """
    match_id, pezzi = _pezzi_chiesti(dati)
    richiesta = await repo.richiesta_registrazione(match_id, user_id)
    if richiesta is None:
        raise ErroreAC("ac_nessuna_richiesta")
    if richiesta["stato"] != "in_attesa":
        raise ErroreAC("ac_richiesta_chiusa")
    if richiesta["scade_il"] <= datetime.now(timezone.utc):
        raise ErroreAC("ac_richiesta_scaduta")
    match = await repo.match(match_id)
    torneo = await repo.torneo(match["torneo_id"])
    await registrazioni._consenso_registrazione(user_id, torneo)
    attese = await repo.impronte(match_id, user_id)
    if any(attese.get(n) != sha for n, _, sha in pezzi):
        raise ErroreAC("ac_impronta_diversa")
    riga_spazio = await repo.spazio(torneo["guild_id"])
    spazio = spazio_s3.da_riga(riga_spazio) if riga_spazio is not None and riga_spazio["provato_ok"] else None
    quota = quota_ripiego_byte(ambiente)
    if spazio is None:
        if quota <= 0 or _chiave_token() is None:
            raise ErroreAC("ac_destinazione_assente")
        gia = {n: (await repo.oggetto(match_id, user_id, n)) for n, _, _ in pezzi}
        liberi = sum(r["byte"] for r in gia.values() if r is not None and r["dove"] == "ripiego")
        if await repo.byte_ripiego(torneo["id"]) - liberi + sum(b for _, b, _ in pezzi) > quota:
            raise ErroreAC("ac_quota_ripiego")
    scade = datetime.now(timezone.utc) + timedelta(seconds=spazio_s3.SCADENZA_URL_S)
    uscita = []
    for numero, byte, sha in pezzi:
        dove, chiave = ("s3", _chiave_oggetto(torneo["id"], match_id, user_id, numero)) if spazio else ("ripiego", f"{numero}")
        if not await repo.prenota_oggetto(match_id, user_id, numero, torneo["id"], dove, chiave, byte, sha):
            raise ErroreAC("ac_pezzo_gia_verificato")
        if spazio:
            url, intestazioni = spazio_s3.url_per_caricare(spazio, chiave, byte, sha)
        else:
            url = percorso_url_ripiego(crea_token({"a": "put", "m": match_id, "u": user_id, "n": numero}))
            intestazioni = {}
        uscita.append({"numero": numero, "url": url, "metodo": "PUT", "intestazioni": intestazioni})
    return {"match": match_id, "dove": "s3" if spazio else "ripiego", "scade_il": scade.isoformat(), "pezzi": uscita}


# ---------------------------------------------------------------- controllo diretto dell'oggetto caricato
async def verifica_oggetto(match_id: int, user_id: int, numero: int) -> str:
    """
    L'impronta REALE del pezzo caricato (non quella che dichiara il client). `""` se il peso non torna. Senza un posto firmato per quel
    pezzo `ac_oggetto_non_trovato`; spazio che non risponde `ac_verifica_non_riuscita` (si riprova: niente è deciso).
    """
    riga = await repo.oggetto(match_id, user_id, numero)
    if riga is None:
        raise ErroreAC("ac_oggetto_non_trovato")
    if riga["stato"] == "verificato":
        return riga["sha_reale"]
    if riga["dove"] == "ripiego":
        if riga["stato"] != "caricato":
            raise ErroreAC("ac_oggetto_non_trovato")
        reale = riga["sha_reale"]
    else:
        torneo = await repo.torneo(riga["torneo_id"])
        riga_spazio = await repo.spazio(torneo["guild_id"])
        if riga_spazio is None:
            raise ErroreAC("ac_verifica_non_riuscita")
        esito, reale = await spazio_s3.leggi_oggetto(spazio_s3.da_riga(riga_spazio), riga["chiave"], riga["byte"])
        if esito == "assente":
            raise ErroreAC("ac_oggetto_non_trovato")
    await repo.segna_oggetto(match_id, user_id, numero, "verificato", reale)
    return reale


# ---------------------------------------------------------------- visione dei moderatori
async def visione(bot, moderatore_id: int, match_id: int, giocatore_id: int, base_url: str = "") -> list[dict]:
    """URL firmati in lettura (15 minuti) dei pezzi caricati da un giocatore. Solo organizzatore o moderatori di QUEL torneo: per gli
    altri la stessa risposta di «non esiste». Ogni visione finisce nel log (chi, match, giocatore), mai gli URL."""
    match, torneo = await registrazioni._torneo_e_match(bot, moderatore_id, match_id)
    righe = [r for r in await repo.oggetti_giocatore(match["id"], giocatore_id, MAX_PEZZI_VISIONE) if r["stato"] in ("caricato", "verificato")]
    logger.info("Visione AC: moderatore %s, match %s, giocatore %s, %d pezzi.", moderatore_id, match_id, giocatore_id, len(righe))
    riga_spazio = await repo.spazio(torneo["guild_id"])
    spazio = spazio_s3.da_riga(riga_spazio) if riga_spazio is not None and any(r["dove"] == "s3" for r in righe) else None
    uscita = []
    for r in righe:
        if r["dove"] == "s3":
            if spazio is None:
                continue
            url = spazio_s3.url_per_leggere(spazio, r["chiave"])
        else:
            url = base_url + percorso_url_ripiego(crea_token({"a": "get", "m": match["id"], "u": giocatore_id, "n": r["numero"]}))
        uscita.append({"numero": r["numero"], "byte": r["byte"], "stato": r["stato"], "url": url})
    return uscita


# ---------------------------------------------------------------- fine della revisione
async def pulisci_oggetti(limite: int = 100, ambiente=None) -> int:
    """Giro periodico: cancella gli oggetti dei tornei chiusi la cui finestra di revisione è finita. Ritorna quanti ne ha tolti."""
    tolti = 0
    spazi: dict[int, spazio_s3.Spazio | None] = {}
    for r in await repo.oggetti_da_cancellare(limite):
        if r["dove"] == "ripiego":
            percorso_ripiego(r["torneo_id"], r["match_id"], r["user_id"], r["numero"], ambiente).unlink(missing_ok=True)
        else:
            if r["guild_id"] not in spazi:
                riga = await repo.spazio(r["guild_id"])
                try:
                    spazi[r["guild_id"]] = spazio_s3.da_riga(riga) if riga is not None else None
                except ErroreAC:
                    spazi[r["guild_id"]] = None
            spazio = spazi[r["guild_id"]]
            if spazio is not None and not await spazio_s3.cancella_oggetto(spazio, r["chiave"]):
                logger.info("Oggetto del torneo %s non cancellato: si riprova al prossimo giro.", r["torneo_id"])
                continue
            # senza lo spazio (tolto dal server) non c'è più modo di cancellare: la riga non serve più
        await repo.togli_oggetto(r["match_id"], r["user_id"], r["numero"])
        tolti += 1
    return tolti
