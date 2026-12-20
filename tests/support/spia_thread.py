"""
tests/support/spia_thread.py
============================
Spia per `asyncio.to_thread`: registra il nome di ogni funzione mandata in un thread e la esegue davvero.
Serve ai test che controllano che l'I/O su disco non giri nel ciclo degli eventi (bot 24/7, #150).
"""

from __future__ import annotations

import asyncio


def spia_to_thread(monkeypatch) -> list[str]:
    """Sostituisce `asyncio.to_thread` per il test; ritorna la lista (che si riempie) dei nomi delle funzioni chiamate."""
    nomi: list[str] = []
    vero = asyncio.to_thread

    async def spia(funzione, /, *args, **kwargs):
        nomi.append(getattr(funzione, "__name__", repr(funzione)))
        return await vero(funzione, *args, **kwargs)

    monkeypatch.setattr(asyncio, "to_thread", spia)
    return nomi
