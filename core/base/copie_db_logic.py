"""
core/base/copie_db_logic.py
===========================
Copie del database del bot: cifratura a blocchi (AES-256-GCM), `pg_dump` e `pg_restore`, prova di ripristino, pezzi per
Discord e pulizia delle copie vecchie. La copia non tocca mai il disco in chiaro. Codice sincrono, senza Discord e senza
`core.config`: serve anche a `scripts/copia_db.py`, quando il bot non c'è più.
Funzioni coperte: SPEC D.22 (D234)
"""

from __future__ import annotations

import asyncio
import datetime as dt
import glob
import hashlib
import os
import re
import shutil
import subprocess  # nosec B404
import tempfile
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import BinaryIO
from urllib.parse import parse_qs, unquote, urlsplit

import asyncpg
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

MAGIA = b"IYDBCOP1"
BLOCCO = 1 << 20
ETICHETTA = 16  # byte aggiunti da GCM a ogni blocco
MIN_CHIAVE = 32
GIORNI_TENUTI = 30
TEMPO_MASSIMO_SECONDI = 2 * 3600
SUFFISSO_PROVA = "_prova_copia"
NOME = re.compile(r"^iyokai_db_(\d{4}-\d{2}-\d{2})\.iydb$")
NOME_PEZZO = re.compile(r"^(iyokai_db_\d{4}-\d{2}-\d{2}\.iydb)\.p(\d{3})$")

_vivi: set[subprocess.Popen] = set()


class CopiaRotta(Exception):
    """La copia non si può fare, leggere o ripristinare. Il testo è per l'owner: mai dati, mai password."""


# ------------------------------------------------------------ nomi e pulizia
def nome_del(giorno: dt.date) -> str:
    return f"iyokai_db_{giorno.isoformat()}.iydb"


def giorno_di(nome: str) -> dt.date | None:
    """La data scritta nel nome di una copia o di un suo pezzo; None se il file non è nostro."""
    pezzo = NOME_PEZZO.match(nome)
    m = NOME.match(pezzo.group(1) if pezzo else nome)
    try:
        return dt.date.fromisoformat(m.group(1)) if m else None
    except ValueError:
        return None


def scaduta(nome: str, oggi: dt.date) -> bool:
    giorno = giorno_di(nome)
    return giorno is not None and (oggi - giorno).days > GIORNI_TENUTI


def pulisci_cartella(cartella: Path, oggi: dt.date) -> list[str]:
    """Toglie le copie oltre i 30 giorni. Da chiamare solo dopo una copia riuscita: se le copie si fermano, le vecchie restano."""
    tolte = [f for f in cartella.iterdir() if scaduta(f.name, oggi)]
    for f in tolte:
        f.unlink(missing_ok=True)
        f.with_name(f.name + ".json").unlink(missing_ok=True)
    return sorted(f.name for f in tolte)


# ------------------------------------------------------------ cifratura
def _aes(segreto: str, sale: bytes) -> AESGCM:
    if len(segreto) < MIN_CHIAVE:
        raise CopiaRotta("COPIE_DB_CHIAVE manca o è troppo corta")
    return AESGCM(HKDF(hashes.SHA256(), 32, sale, b"iyokai copia database v1").derive(segreto.encode()))


def _numero(n: int, ultimo: bool) -> bytes:
    """Il nonce: posizione del blocco e segno di fine. Un file tagliato, o con i blocchi scambiati, non si apre."""
    return n.to_bytes(11, "big") + (b"\1" if ultimo else b"\0")


def cifra(ingresso: BinaryIO, uscita: BinaryIO, segreto: str) -> None:
    sale = os.urandom(16)
    aes = _aes(segreto, sale)
    uscita.write(MAGIA + sale)
    n, blocco = 0, ingresso.read(BLOCCO)
    while True:
        dopo = ingresso.read(BLOCCO)
        uscita.write(aes.encrypt(_numero(n, not dopo), blocco, MAGIA))
        if not dopo:
            return
        n, blocco = n + 1, dopo


def decifra(ingresso: BinaryIO, segreto: str) -> Iterator[bytes]:
    testa = ingresso.read(len(MAGIA) + 16)
    if len(testa) != len(MAGIA) + 16 or not testa.startswith(MAGIA):
        raise CopiaRotta("il file non è una copia di iYokai")
    aes = _aes(segreto, testa[len(MAGIA):])
    n, blocco = 0, ingresso.read(BLOCCO + ETICHETTA)
    while True:
        dopo = ingresso.read(BLOCCO + ETICHETTA)
        try:
            yield aes.decrypt(_numero(n, not dopo), blocco, MAGIA)
        except InvalidTag:
            raise CopiaRotta("chiave sbagliata, oppure file rovinato o incompleto") from None
        if not dopo:
            return
        n, blocco = n + 1, dopo


def impronta(file: Path) -> str:
    with file.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


# ------------------------------------------------------------ pezzi per Discord
def pezzi(file: Path, misura: int) -> Iterator[tuple[str, bytes]]:
    """I pezzi della copia, uno alla volta: (nome, contenuto)."""
    with file.open("rb") as f:
        n = 0
        while blocco := f.read(misura):
            n += 1
            yield f"{file.name}.p{n:03d}", blocco


def unisci(cartella: Path, nome: str) -> Path:
    """Rimette insieme i pezzi scaricati. Se ne manca uno in mezzo si ferma; se manca l'ultimo se ne accorge `decifra`."""
    trovati = sorted((int(m.group(2)), f) for f in cartella.iterdir() if (m := NOME_PEZZO.match(f.name)) and m.group(1) == nome)
    if not trovati or [n for n, _ in trovati] != list(range(1, len(trovati) + 1)):
        raise CopiaRotta(f"mancano dei pezzi di {nome}")
    intero = cartella / nome
    with _apri_nuovo(intero) as uscita:
        for _, f in trovati:
            with f.open("rb") as ingresso:
                shutil.copyfileobj(ingresso, uscita, BLOCCO)
    return intero


def _apri_nuovo(file: Path) -> BinaryIO:
    """In scrittura, leggibile solo dal bot."""
    return os.fdopen(os.open(file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_BINARY", 0), 0o600), "wb")


# ------------------------------------------------------------ PostgreSQL
def programma(nome: str) -> str:
    """Il `pg_dump` o `pg_restore` più nuovo: deve essere almeno della versione del server."""
    installati = sorted(glob.glob(f"/usr/lib/postgresql/*/bin/{nome}"), key=lambda p: int(re.sub(r"\D", "", p.split("/")[4]) or 0))
    trovato = installati[-1] if installati else shutil.which(nome)
    if not trovato:
        raise CopiaRotta(f"{nome} non è installato (pacchetto postgresql-client)")
    return trovato


def nome_database(dsn: str) -> str:
    return unquote(urlsplit(dsn).path.lstrip("/"))


def ambiente_pg(dsn: str) -> dict[str, str]:
    """Il collegamento passa dall'ambiente: la password non si vede mai nell'elenco dei processi."""
    url, voci = urlsplit(dsn), {k: v[-1] for k, v in parse_qs(urlsplit(dsn).query).items()}
    dati = {
        "PGHOST": voci.get("host") or unquote(url.hostname or ""), "PGPORT": str(url.port or voci.get("port") or ""),
        "PGUSER": unquote(url.username or voci.get("user") or ""), "PGPASSWORD": unquote(url.password or voci.get("password") or ""),
        "PGDATABASE": nome_database(dsn), "PGSSLMODE": voci.get("sslmode", ""), "PGSSLROOTCERT": voci.get("sslrootcert", ""),
        "PGCONNECT_TIMEOUT": "15", "LC_ALL": "C",
    }
    dati |= {k: os.environ.get(k, "") for k in ("PATH", "SYSTEMROOT", "TEMP", "TMP")}
    return {k: v for k, v in dati.items() if v}


def _errore(diario: BinaryIO, programma_: str) -> str:
    """La prima riga d'errore, corta: le altre possono contenere righe delle tabelle."""
    diario.seek(0)
    righe = diario.read(20_000).decode("utf-8", "replace").splitlines()
    riga = next((r for r in righe if "error" in r.lower()), righe[0] if righe else "nessun dettaglio")
    return f"{programma_}: {riga[:200]}"


def ferma_processi() -> None:
    """Spegnimento del bot: una copia a metà si butta, si rifà al prossimo giro."""
    for processo in list(_vivi):
        processo.kill()


def _esegui(argomenti: list[str], ambiente: dict[str, str], *, uscita: Path | None = None, segreto: str = "", ingresso: Path | None = None) -> None:
    """Un programma di PostgreSQL: ciò che scrive finisce cifrato in `uscita`, oppure legge la copia cifrata `ingresso`."""
    nome = Path(argomenti[0]).name
    with tempfile.TemporaryFile() as diario:
        processo = subprocess.Popen(  # noqa: S603  # nosec B603
            argomenti, env=ambiente, stderr=diario, stdin=subprocess.PIPE if ingresso else subprocess.DEVNULL,
            stdout=subprocess.PIPE if uscita else subprocess.DEVNULL)
        _vivi.add(processo)
        sveglia = threading.Timer(TEMPO_MASSIMO_SECONDI, processo.kill)
        sveglia.daemon = True
        sveglia.start()
        try:
            if uscita:
                with _apri_nuovo(uscita) as f:
                    cifra(processo.stdout, f, segreto)
                    f.flush()
                    os.fsync(f.fileno())
            if ingresso:
                with ingresso.open("rb") as f:
                    try:
                        for blocco in decifra(f, segreto):
                            processo.stdin.write(blocco)
                        processo.stdin.close()
                    except BrokenPipeError:
                        pass  # il programma si è fermato da solo: il motivo è nel suo codice d'uscita
            if processo.wait() != 0:
                raise CopiaRotta(_errore(diario, nome))
        finally:
            sveglia.cancel()
            processo.kill()
            processo.wait()
            for tubo in (processo.stdin, processo.stdout):
                if tubo:
                    try:
                        tubo.close()
                    except BrokenPipeError:
                        pass
            _vivi.discard(processo)


def esporta(dsn: str, segreto: str, file: Path) -> None:
    """La copia cifrata in `file`. Prima un nome provvisorio, poi la rilettura intera, poi il nome vero."""
    provvisorio = file.with_name(file.name + ".parziale")
    _aes(segreto, b"")  # la chiave si controlla prima di disturbare il database
    try:
        _esegui([programma("pg_dump"), "--format=custom", "--no-owner", "--no-privileges", "--no-password", "--lock-wait-timeout=60000"],
                ambiente_pg(dsn), uscita=provvisorio, segreto=segreto)
        controlla(provvisorio, segreto)
        os.replace(provvisorio, file)
    finally:
        provvisorio.unlink(missing_ok=True)


def controlla(file: Path, segreto: str) -> None:
    """Rilegge tutta la copia: si decifra e `pg_restore` la capisce fino in fondo. Non tocca nessun database."""
    _esegui([programma("pg_restore"), f"--file={os.devnull}"], {k: v for k, v in ambiente_pg("").items() if not k.startswith("PG")},
            ingresso=file, segreto=segreto)


def ripristina(file: Path, segreto: str, dsn: str) -> None:
    """Riempie il database di `dsn`, che deve essere vuoto: non cancella e non sovrascrive niente."""
    if asyncio.run(_tabelle(dsn)):
        raise CopiaRotta(f"il database {nome_database(dsn)} non è vuoto: non lo tocco")
    _esegui([programma("pg_restore"), "--no-owner", "--no-privileges", "--no-password", "--exit-on-error", f"--dbname={nome_database(dsn)}"],
            ambiente_pg(dsn), ingresso=file, segreto=segreto)


async def _tabelle(dsn: str) -> set[str]:
    conn = await asyncpg.connect(dsn, timeout=15)
    try:
        return {r["tablename"] for r in await conn.fetch("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")}
    finally:
        await conn.close()


# ------------------------------------------------------------ prova di ripristino
def dsn_di_prova(dsn: str) -> str:
    url = urlsplit(dsn)
    return url._replace(path=url.path + SUFFISSO_PROVA).geturl()


async def _svuota(dsn_prova: str) -> None:
    """Svuota SOLO il database di prova: il nome si chiede al server, non ci si fida dell'indirizzo."""
    conn = await asyncpg.connect(dsn_prova, timeout=15)
    try:
        if not (await conn.fetchval("SELECT current_database()")).endswith(SUFFISSO_PROVA):
            raise CopiaRotta("il database di prova non è quello giusto: non lo tocco")
        # Una tabella alla volta: centinaia insieme superano i blocchi che PostgreSQL concede a una transazione.
        for r in await conn.fetch("SELECT quote_ident(tablename) AS nome FROM pg_tables WHERE schemaname = 'public'"):
            await conn.execute(f"DROP TABLE IF EXISTS public.{r['nome']} CASCADE")
        await conn.execute("DROP SCHEMA IF EXISTS public CASCADE")
        await conn.execute("CREATE SCHEMA public")
    finally:
        await conn.close()


async def _conta(dsn: str) -> tuple[set[str], int]:
    conn = await asyncpg.connect(dsn, timeout=15)
    try:
        return await _tabelle(dsn), await conn.fetchval("SELECT COALESCE(sum(version), 0)::bigint FROM schema_migrations")
    finally:
        await conn.close()


def prova_ripristino(file: Path, segreto: str, dsn: str) -> int | None:
    """
    Ripristina davvero la copia nel database `<nome>_prova_copia`, la confronta con quello vero e lo svuota.
    Torna le tabelle ritrovate, None se il database di prova non c'è (lo crea scripts/installa.sh).
    """
    prova = dsn_di_prova(dsn)
    try:
        asyncio.run(_svuota(prova))
    except asyncpg.InvalidCatalogNameError:
        return None
    try:
        ripristina(file, segreto, prova)
        copiate, vere = asyncio.run(_conta(prova)), asyncio.run(_conta(dsn))
        if copiate != vere:
            raise CopiaRotta(f"prova di ripristino: {len(copiate[0])} tabelle su {len(vere[0])}, o migrazioni diverse")
        return len(copiate[0])
    finally:
        asyncio.run(_svuota(prova))
