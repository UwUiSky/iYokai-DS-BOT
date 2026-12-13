"""
desktop/iyokai_desktop/tornei_pacchetto.py
==========================================
Il pacchetto di iYokai AC di un torneo (D197): costruito di nuovo per quel torneo e quel giocatore, si scarica da `GET /api/ac/pacchetto`
e si installa solo se il manifesto è firmato con la chiave dei rilasci, è di QUEL torneo, e ogni file ha dimensione e SHA-256 attesi
(e firma Authenticode se il manifesto la dichiara). Le impronte ricevute (`build`) restano sul PC fino alla pulizia finale: servono per
cercare sui dischi le copie dei file.
Funzioni coperte: SPEC D.19 (#179, D197)
Dipende da: ac_avvio.py, aggiornamenti.py, servizio.py
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from .aggiornamenti import (ARGOMENTI_INSTALLATORE, ErroreAggiornamento, _file_valido, firma_authenticode_valida, verifica_firma)
from .ac_avvio import ErroreAc
from .chiave_rilasci import CHIAVE_PUBBLICA

MAX_FILE_PACCHETTO = 20
_NONCE = re.compile(r"[0-9a-f]{64}")


def leggi_pacchetto(risposta, torneo: int, chiave: str | None = None) -> dict:
    """
    Il manifesto della risposta, solo se la firma vale, è di questo torneo (`torneo`), porta lo stesso `nonce` della risposta e ha da 1 a 20
    file validi. Errori: `pacchetto_non_valido`, `pacchetto_firma_non_valida`, `pacchetto_torneo_diverso`.
    """
    chiave = CHIAVE_PUBBLICA if chiave is None else chiave
    if not chiave:
        raise ErroreAggiornamento("nessuna_chiave")
    if not isinstance(risposta, dict):
        raise ErroreAggiornamento("pacchetto_non_valido")
    manifesto, firma, nonce = risposta.get("manifesto"), risposta.get("firma"), risposta.get("nonce")
    if not isinstance(manifesto, dict) or not isinstance(firma, str) or not isinstance(nonce, str) or not _NONCE.fullmatch(nonce):
        raise ErroreAggiornamento("pacchetto_non_valido")
    if not verifica_firma(manifesto, firma, chiave):
        raise ErroreAggiornamento("pacchetto_firma_non_valida")
    if manifesto.get("torneo") != torneo or isinstance(manifesto.get("torneo"), bool):
        raise ErroreAggiornamento("pacchetto_torneo_diverso")
    elenco = manifesto.get("file")
    if manifesto.get("nonce") != nonce or not isinstance(elenco, list) or not 0 < len(elenco) <= MAX_FILE_PACCHETTO or not all(_file_valido(v) for v in elenco):
        raise ErroreAggiornamento("pacchetto_non_valido")
    return manifesto


def scarica_pacchetto(servizio, ac, torneo: int, cartella: Path, chiave: str | None = None, firma_exe=firma_authenticode_valida,
                      avanzamento=None, fermati=None) -> dict:
    """Chiede il pacchetto, controlla il manifesto e scarica ogni file. Torna `{file: [percorsi], build: [sha256]}`; un file che non passa si cancella."""
    manifesto = leggi_pacchetto(ac.pacchetto(servizio, torneo), torneo, chiave)
    cartella.mkdir(parents=True, exist_ok=True)
    percorsi: list[Path] = []
    for voce in manifesto["file"]:
        destinazione = cartella / voce["nome"]
        servizio.scarica_rilascio(voce["percorso"], destinazione, voce["dimensione"], voce["sha256"], avanzamento, fermati)
        if manifesto.get("authenticode") and not firma_exe(destinazione):
            for p in percorsi + [destinazione]:
                p.unlink(missing_ok=True)
            raise ErroreAggiornamento("firma_exe_non_valida")
        percorsi.append(destinazione)
    return {"file": percorsi, "build": [v["sha256"] for v in manifesto["file"]]}


def installa(percorso: Path, lancia=subprocess.run) -> None:
    """Il primo file è l'installatore del pacchetto: in silenzio, senza shell. Il programma è già elevato (modalità torneo)."""
    try:
        r = lancia([str(percorso), *ARGOMENTI_INSTALLATORE], stdin=subprocess.DEVNULL, capture_output=True, timeout=600, check=False)
    except (OSError, subprocess.SubprocessError):
        raise ErroreAc("installazione_non_riuscita") from None
    if r.returncode != 0:
        raise ErroreAc("installazione_non_riuscita")
