"""
core/ticket/ticket_drive_logic.py
=================================
Google Drive come archivio dei transcript dei ticket (TKT-073, #157): le regole che non toccano la rete né il database.
Indirizzi fissi di Google, ambito minimo (`drive.file`: il bot vede solo i file che crea lui), cifratura del token di
rinnovo legata al server (AES-256-GCM di `core/oauth_crypto`), nome sicuro dei file e corpo della richiesta di
caricamento. Il token non compare mai in un messaggio, in un log o in un errore.
Funzioni coperte: SPEC §13.22 (TKT-073)
Dipende da: core/web/oauth_crypto.py, core/ticket/ticket_trascrizioni_logic.py
"""

from __future__ import annotations

import json
import re
import secrets

from cryptography.exceptions import InvalidTag

from core import oauth_crypto
from core.ticket_trascrizioni_logic import chiave_da_config  # noqa: F401 - la stessa chiave delle trascrizioni

URL_AUTORIZZA = "https://accounts.google.com/o/oauth2/v2/auth"
URL_TOKEN = "https://oauth2.googleapis.com/token"
URL_REVOCA = "https://oauth2.googleapis.com/revoke"
URL_FILE = "https://www.googleapis.com/drive/v3/files"
URL_CARICA = "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&fields=id"
AMBITO = "https://www.googleapis.com/auth/drive.file"
NOME_CARTELLA = "iYokai ticket"
TIPO_CARTELLA = "application/vnd.google-apps.folder"

MAX_FILE_PER_TICKET = 10      # un transcript sono 2-3 file (testo, pagina, allegati compressi)
MAX_BYTE_FILE = 25 * 1024 * 1024  # un file più grande non si carica
MAX_BYTE_TOTALI = 60 * 1024 * 1024  # tetto per ticket
MAX_RISPOSTA = 64 * 1024      # le risposte di Google sono piccole: oltre, è sbagliato
TEMPO_RETE = 20               # secondi per ogni chiamata
TEMPO_TOTALE = 90             # secondi per tutto l'invio di un ticket
MINUTI_STATO = 10


def chiavi_presenti(client_id: str, client_secret: str) -> bool:
    return bool((client_id or "").strip() and (client_secret or "").strip())


def _aad(guild_id: int) -> bytes:
    return f"ticket-drive:{int(guild_id)}".encode("ascii")


def cifra(token: str, guild_id: int, chiave_cifratura: str) -> str:
    return oauth_crypto.encrypt_token(token, chiave_cifratura, aad=_aad(guild_id))


def apri(cifrato: str, guild_id: int, chiave_cifratura: str) -> str | None:
    """Il token in chiaro, o None se il dato è alterato, di un altro server o la chiave del `.env` è cambiata."""
    try:
        return oauth_crypto.decrypt_token(cifrato, chiave_cifratura, aad=_aad(guild_id)) or None
    except (InvalidTag, oauth_crypto.OAuthEncryptionNotConfigured, ValueError, TypeError):
        return None


def nome_file_sicuro(nome: object) -> str:
    """Solo lettere, cifre, punto, trattino e sottotrattino; mai vuoto, al massimo 100 caratteri."""
    pulito = re.sub(r"[^A-Za-z0-9._-]", "_", str(nome or "")).lstrip(".")[:100]
    return pulito or "transcript"


def tipo_contenuto(nome: str) -> str:
    nome = nome.lower()
    if nome.endswith(".html"):
        return "text/html"
    if nome.endswith(".txt"):
        return "text/plain"
    if nome.endswith(".zip"):
        return "application/zip"
    return "application/octet-stream"


def scegli_file(file_pronti: list[tuple[str, bytes]]) -> list[tuple[str, bytes]]:
    """I file da caricare: al massimo MAX_FILE_PER_TICKET, ognuno entro MAX_BYTE_FILE, tutti insieme entro MAX_BYTE_TOTALI."""
    scelti: list[tuple[str, bytes]] = []
    totale = 0
    for nome, contenuto in file_pronti[:MAX_FILE_PER_TICKET]:
        if len(contenuto) > MAX_BYTE_FILE or totale + len(contenuto) > MAX_BYTE_TOTALI:
            continue
        totale += len(contenuto)
        scelti.append((nome_file_sicuro(nome), contenuto))
    return scelti


def corpo_caricamento(nome: str, cartella_id: str | None, contenuto: bytes) -> tuple[bytes, str]:
    """(corpo, intestazione Content-Type) della richiesta multipart: i dati del file in JSON, poi il contenuto."""
    confine = "iyokai" + secrets.token_hex(16)
    meta = {"name": nome_file_sicuro(nome)}
    if cartella_id:
        meta["parents"] = [cartella_id]
    corpo = (
        f"--{confine}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{json.dumps(meta)}\r\n"
        f"--{confine}\r\nContent-Type: {tipo_contenuto(nome)}\r\n\r\n"
    ).encode("utf-8") + contenuto + f"\r\n--{confine}--".encode("ascii")
    return corpo, f"multipart/related; boundary={confine}"
