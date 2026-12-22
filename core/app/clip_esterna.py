"""
core/app/clip_esterna.py
========================
Clip oltre il limite di Discord su una piattaforma (D181, #181; completa D159): il Desktop manda il file (mai nell'archivio del bot,
il file temporaneo si toglie sempre) e il bot lo pubblica con l'account che la persona ha collegato (`mio`) o con quello del bot
(`bot`, token salvato sotto `BOT_UTENTE`), poi torna un link. Si offrono solo le piattaforme con caricamento ufficiale che restituiscono un
link (YouTube, X); le altre (Instagram, TikTok: nessun link nella risposta; Twitch e Kick: nessun caricamento) no. Tutto resta spento finché
la piattaforma non è approvata (`clip_connettori.APPROVATE`). La copia originale resta sul PC della persona.
Funzioni coperte: SPEC D.14 (#181, D181)
Dipende da: core/app/clip_connettori.py, core/web/safe_http.py
"""

from __future__ import annotations

import asyncio
from urllib.parse import urlsplit

import aiohttp

from core.json_sicuro import carica_json
from core import clip_connettori as connettori
from core.clip_connettori import ClipDaPubblicare, ErroreConnettore, Risposta
from core.repositories.clip_repo import clip_repo  # noqa: F401 - i test lo cambiano da clip_connettori
from core.safe_http import _ResolverSicuro, url_e_sicuro

BOT_UTENTE = 0  # il token dell'account del bot sta sotto questo numero (nessuna persona ha ID 0)
CHI = ("mio", "bot")
CON_LINK = ("youtube", "x")  # restituiscono l'indirizzo del video; Instagram e TikTok solo un numero
MAX_BYTE_ESTERNA = 2 * 1024 ** 3  # 2 GiB: il file passa da un file temporaneo del bot e subito dopo si toglie
MAX_RISPOSTA = 1024 * 1024
TEMPO_TOTALE = 3600
SCHEMI_AMMESSI = ("https",)
nuovo_resolver = _ResolverSicuro


def _proprietario(user_id: int, chi: str) -> int:
    return BOT_UTENTE if chi == "bot" else user_id


async def opzioni(user_id: int) -> list[dict]:
    """Dove si può caricare adesso: `[{"piattaforma", "chi"}]` per le piattaforme accese con un account collegato (della persona o del bot)."""
    risultato = []
    for nome in CON_LINK:
        if connettori.CONNETTORI[nome].stato().stato != connettori.DISPONIBILE:
            continue
        for chi in CHI:
            if await connettori.clip_repo.token_connettore(_proprietario(user_id, chi), nome):
                risultato.append({"piattaforma": nome, "chi": chi})
    return risultato


async def carica(http, user_id: int, piattaforma: str, chi: str, clip: ClipDaPubblicare) -> str:
    """Pubblica e torna il link (https). Errori: `ErroreConnettore` (`piattaforma_non_valida`, `spento`, `non_collegato`, `nessun_link`, …)."""
    if piattaforma not in CON_LINK or chi not in CHI:
        raise ErroreConnettore("piattaforma_non_valida")
    link = await connettori.pubblica(http, _proprietario(user_id, chi), piattaforma, clip)
    if not isinstance(link, str) or not link.startswith("https://") or len(link) > 500:
        raise ErroreConnettore("nessun_link")
    return link


async def http_reale(metodo: str, url: str, intestazioni: dict | None = None, json: dict | None = None, dati: dict | None = None, corpo: str | None = None) -> Risposta:
    """
    La chiamata vera dei connettori: solo https verso indirizzi pubblici (il nome si risolve una volta, contro il DNS rebinding), nessun
    redirect, `corpo` è il percorso di un file letto a pezzi. Torna stato, JSON (se c'è) e intestazioni.
    """
    if urlsplit(url).scheme not in SCHEMI_AMMESSI or not await url_e_sicuro(url):
        raise ErroreConnettore("indirizzo_non_sicuro")
    resolver = nuovo_resolver()
    try:
        async with aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(resolver=resolver), timeout=aiohttp.ClientTimeout(total=TEMPO_TOTALE, sock_connect=15),
        ) as sessione:
            file = await asyncio.to_thread(open, corpo, "rb") if corpo else None  # chiuso nel finally; aiohttp lo legge in un thread
            try:
                async with sessione.request(
                    metodo, url, headers=intestazioni or {}, json=json, data=file if file is not None else dati, allow_redirects=False,
                ) as risposta:
                    grezzo = await risposta.content.read(MAX_RISPOSTA)
                    try:
                        contenuto = carica_json(grezzo) if grezzo else {}
                    except ValueError:
                        contenuto = {}
                    return Risposta(risposta.status, contenuto if isinstance(contenuto, dict) else {}, dict(risposta.headers))
            finally:
                if file is not None:
                    await asyncio.to_thread(file.close)
    except (aiohttp.ClientError, OSError, TimeoutError):
        raise ErroreConnettore("rete_non_raggiungibile") from None
    finally:
        await resolver.close()
