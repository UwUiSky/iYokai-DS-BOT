"""
core/moderazione/nome_caso.py
=============================
D185: chi chiede la cancellazione dei dati non lascia il suo nome nello storico dei messaggi salvati (istantanee dei log,
copie e chat di backup): l'autore diventa `ban_<numero>.<caso>` se è bannato dalla rete iYokai, `caso_<caso>` per gli
altri. Spariscono nome, tag e menzione; il legame tra i messaggi resta (stesso codice). Il codice di una persona è sempre
lo stesso. La tabella codice -> ID la legge solo il proprietario (`/owner system codice-caso`).
Funzioni coperte: D185 (#182)
Dipende da: core/repositories/codici_caso_repo.py, core/backup/forget_user_service.py (lo chiama prima di cancellare)
"""

from __future__ import annotations

import secrets

from core.repositories import codici_caso_repo as repo_modulo

ALFABETO = "abcdefghjkmnpqrstuvwxyz23456789"  # niente lettere facili da scambiare (i, l, o, 0, 1)
LUNGHEZZA_CASO = 6
TENTATIVI = 10


def nuovo_caso() -> str:
    return "".join(secrets.choice(ALFABETO) for _ in range(LUNGHEZZA_CASO))


def costruisci(numero_ban: int | None, caso: str) -> str:
    return f"ban_{numero_ban}.{caso}" if numero_ban is not None else f"caso_{caso}"


async def codice_per(conn, user_id: int) -> str:
    """Il codice della persona; se non ce l'ha lo crea (nella transazione di `conn`)."""
    esistente = await repo_modulo.codice_esistente(conn, user_id)
    if esistente is not None:
        return esistente
    numero = await repo_modulo.numero_del_ban(conn, user_id)
    for _ in range(TENTATIVI):
        codice = costruisci(numero, nuovo_caso())
        if await repo_modulo.crea_codice(conn, user_id, codice):
            return codice
        esistente = await repo_modulo.codice_esistente(conn, user_id)  # creato da un'altra richiesta nel frattempo
        if esistente is not None:
            return esistente
    raise RuntimeError("Codice di caso non creato.")


async def utente_di(codice: str) -> int | None:
    """Solo per il proprietario: l'ID Discord dietro un codice (maiuscole e spazi non contano)."""
    return await repo_modulo.codici_caso_repo.utente_di(" ".join((codice or "").split()).lower())
