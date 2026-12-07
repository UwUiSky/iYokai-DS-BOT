"""
tests/support/desktop_aiuti.py
==============================
Aiuti dei test di iYokai Desktop: aggiungere un dispositivo e leggere di chi è un token, senza metodi del
repository che il codice di produzione non usa (tests/test_repository_callers.py).
"""

from core.desktop_logic import AMBITO_BASE, NOME_PREDEFINITO, PIATTAFORMA_PREDEFINITA


async def aggiungi_dispositivo(repo, user_id, impronta, nome=NOME_PREDEFINITO, ambiti=(AMBITO_BASE,), piattaforma=PIATTAFORMA_PREDEFINITA):
    """Un dispositivo in più (al massimo il tetto del repository per piattaforma): il suo id, o None se sono già troppi."""
    async with repo._pool.acquire() as conn, conn.transaction():
        return await repo._inserisci_dispositivo(conn, user_id, impronta, nome, ambiti, piattaforma)


async def utente_del_token(repo, impronta):
    riga = await repo.token_valido(impronta)
    return None if riga is None else riga["user_id"]
