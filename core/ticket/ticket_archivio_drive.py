"""
core/ticket/ticket_archivio_drive.py
====================================
Google Drive come archivio dei transcript dei ticket (TKT-073, #157, D16): unico punto usato dal pannello (collega,
scollega, stato), dal comando (`/admin-ticket archivio`) e dalla chiusura del ticket (carica i file). OAuth del server con
stato monouso legato alla sessione del pannello; ambito solo `drive.file`; il token di rinnovo sta solo cifrato, non si
esporta mai e «scollega» lo revoca presso Google e lo cancella. Se Google rifiuta il token l'archivio si spegne e lo staff
lo sa una volta sola (`DriveRifiutato`). Ogni altro errore finisce nel log senza segreti e la chiusura del ticket va avanti.
La rete passa da `ClienteGoogle`, così i test la sostituiscono. Senza `GOOGLE_CLIENT_ID` e `GOOGLE_CLIENT_SECRET` è spento.
Funzioni coperte: SPEC §13.22 (TKT-073)
Dipende da: core/ticket/ticket_drive_logic.py, core/repositories/ticket_drive_repo.py
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import secrets
from dataclasses import dataclass
from urllib.parse import urlencode

import aiohttp

from core.json_sicuro import carica_json
from core.confronto_sicuro import uguali
from core import ticket_drive_logic as logica
from core.config import config
from core.repositories.ticket_drive_repo import ticket_drive_repo as repo

logger = logging.getLogger("iyokai.ticket_drive")


class DriveSpento(RuntimeError):
    """Mancano GOOGLE_CLIENT_ID o GOOGLE_CLIENT_SECRET."""


class CollegamentoFallito(RuntimeError):
    """Stato scaduto o già usato, sessione diversa, server non ammesso, codice rifiutato, risposta incomprensibile.
    `guild_id` c'è solo se lo stato era valido (serve a rimandare la persona alla pagina del suo server)."""

    def __init__(self, motivo: str, guild_id: int | None = None) -> None:
        super().__init__(motivo)
        self.guild_id = guild_id


class DriveRifiutato(Exception):
    """Google ha rifiutato il collegamento del server: l'archivio si è spento ora, va avvisato lo staff."""


class RifiutoGoogle(Exception):
    """Google dice che il token non vale più (invalid_grant, 401)."""


class ErroreGoogle(Exception):
    """Qualunque altro errore di Google: solo lo stato, mai il corpo."""

    def __init__(self, stato: int) -> None:
        super().__init__(f"google {stato}")
        self.stato = stato


@dataclass(frozen=True)
class StatoDrive:
    disponibile: bool  # le chiavi di Google ci sono
    cifratura: bool    # c'è la chiave per cifrare il token
    collegato: bool
    attivo: bool


def acceso() -> bool:
    return logica.chiavi_presenti(config.GOOGLE_CLIENT_ID, config.GOOGLE_CLIENT_SECRET)


def cifratura_pronta() -> bool:
    return bool(logica.chiave_da_config(config))


def _redirect() -> str:
    return config.WEB_PANEL_PUBLIC_URL.rstrip("/") + "/ticket/drive/callback"


def link_pagina(guild_id: int) -> str | None:
    """L'indirizzo della pagina del pannello dove si collega Drive (None se il pannello non ha un indirizzo pubblico)."""
    base = config.WEB_PANEL_PUBLIC_URL.rstrip("/")
    return f"{base}/server/{int(guild_id)}/ticket/impostazioni" if base else None


def _impronta(testo: str) -> str:
    return hashlib.sha256((testo or "").encode()).hexdigest()


class ClienteGoogle:
    """Le chiamate a Google. Indirizzi fissi, mai un URL scelto da un utente; tempi e dimensioni limitati."""

    async def _chiedi(self, metodo: str, url: str, **kw) -> tuple[int, dict]:
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=logica.TEMPO_RETE)) as s, \
                    s.request(metodo, url, allow_redirects=False, **kw) as r:
                grezzo = b""
                while True:  # `read(n)` dà solo i byte già arrivati: si legge fino alla fine, col tetto
                    pezzo = await r.content.read(logica.MAX_RISPOSTA + 1 - len(grezzo))
                    if not pezzo:
                        break
                    grezzo += pezzo
                    if len(grezzo) > logica.MAX_RISPOSTA:
                        raise ErroreGoogle(0)
                try:
                    dati = carica_json(grezzo) if grezzo else {}
                except ValueError:
                    dati = {}
                return r.status, dati if isinstance(dati, dict) else {}
        except (aiohttp.ClientError, TimeoutError) as exc:
            logger.warning("Google Drive non raggiungibile: %s", type(exc).__name__)
            raise ErroreGoogle(0) from None

    async def scambia_codice(self, codice: str) -> dict:
        stato, dati = await self._chiedi("POST", logica.URL_TOKEN, data={
            "code": codice, "grant_type": "authorization_code", "client_id": config.GOOGLE_CLIENT_ID,
            "client_secret": config.GOOGLE_CLIENT_SECRET, "redirect_uri": _redirect()})
        if stato != 200:
            raise CollegamentoFallito(f"token {stato}")
        return dati

    async def rinnova(self, token_rinnovo: str) -> str:
        stato, dati = await self._chiedi("POST", logica.URL_TOKEN, data={
            "grant_type": "refresh_token", "refresh_token": token_rinnovo, "client_id": config.GOOGLE_CLIENT_ID,
            "client_secret": config.GOOGLE_CLIENT_SECRET})
        if stato == 401 or (stato == 400 and dati.get("error") == "invalid_grant"):
            raise RifiutoGoogle
        accesso = dati.get("access_token")
        if stato != 200 or not isinstance(accesso, str) or not accesso:
            raise ErroreGoogle(stato)
        return accesso

    async def crea_cartella(self, accesso: str) -> str:
        stato, dati = await self._chiedi(
            "POST", logica.URL_FILE + "?fields=id", json={"name": logica.NOME_CARTELLA, "mimeType": logica.TIPO_CARTELLA},
            headers={"Authorization": f"Bearer {accesso}"})
        if stato == 401:
            raise RifiutoGoogle
        cartella = dati.get("id")
        if stato != 200 or not isinstance(cartella, str) or not cartella:
            raise ErroreGoogle(stato)
        return cartella

    async def carica(self, accesso: str, cartella_id: str | None, nome: str, contenuto: bytes) -> None:
        corpo, tipo = logica.corpo_caricamento(nome, cartella_id, contenuto)
        stato, _ = await self._chiedi(
            "POST", logica.URL_CARICA, data=corpo, headers={"Authorization": f"Bearer {accesso}", "Content-Type": tipo})
        if stato == 401:
            raise RifiutoGoogle
        if stato != 200:
            raise ErroreGoogle(stato)

    async def revoca(self, token: str) -> None:
        await self._chiedi("POST", logica.URL_REVOCA, data={"token": token})


# ---------------------------------------------------------------- stato
async def stato(guild_id: int) -> StatoDrive:
    riga = await repo.leggi(guild_id)
    return StatoDrive(acceso(), cifratura_pronta(), riga is not None, bool(riga and riga.attiva))


# ---------------------------------------------------------------- OAuth
async def crea_stato(guild_id: int, user_id: int, impronta_sessione: str) -> str:
    """Il segreto monouso (10 minuti) che lega il ritorno da Google a chi ha cominciato dal pannello, in quel browser."""
    if not acceso():
        raise DriveSpento()
    if not cifratura_pronta() or not impronta_sessione:
        raise CollegamentoFallito("cifratura" if impronta_sessione else "sessione")
    segreto = secrets.token_urlsafe(32)
    await repo.crea_stato(_impronta(segreto), guild_id, user_id, impronta_sessione, logica.MINUTI_STATO)
    return segreto


def url_collegamento(segreto: str) -> str:
    return logica.URL_AUTORIZZA + "?" + urlencode({
        "response_type": "code", "client_id": config.GOOGLE_CLIENT_ID, "redirect_uri": _redirect(), "scope": logica.AMBITO,
        "state": segreto, "access_type": "offline", "prompt": "consent",
    })


async def completa_collegamento(segreto: str, codice: str, impronta_sessione: str, *, ammesso, cliente=None) -> tuple[int, int]:
    """
    Il ritorno da Google. Lo stato si brucia subito; vale solo con la stessa sessione e solo se `ammesso(server, utente)`
    dice che la persona è ANCORA admin di quel server. Solo allora si scambia il codice, si crea la cartella e si salva
    il token di rinnovo cifrato. Ritorna (server, utente). Mai il token in un errore.
    """
    if not acceso():
        raise DriveSpento()
    riga = await repo.consuma_stato(_impronta(segreto))
    if riga is None:
        raise CollegamentoFallito("stato")
    atteso = riga.sessione_impronta or ""
    if not impronta_sessione or not atteso or not uguali(atteso, impronta_sessione):
        raise CollegamentoFallito("sessione")
    if not await ammesso(riga.guild_id, riga.discord_user_id):
        raise CollegamentoFallito("permessi")
    cifratura = logica.chiave_da_config(config)
    if not cifratura:
        raise CollegamentoFallito("cifratura", riga.guild_id)
    cliente = cliente or ClienteGoogle()
    try:
        token = await cliente.scambia_codice(codice)
        rinnovo = token.get("refresh_token")
        accesso = token.get("access_token")
        if not isinstance(rinnovo, str) or not rinnovo or not isinstance(accesso, str) or not accesso:
            raise CollegamentoFallito("token", riga.guild_id)
        cartella = await cliente.crea_cartella(accesso)
    except CollegamentoFallito as exc:
        raise CollegamentoFallito(str(exc), riga.guild_id) from None
    except (RifiutoGoogle, ErroreGoogle) as exc:
        raise CollegamentoFallito(type(exc).__name__, riga.guild_id) from None
    vecchio = await repo.leggi(riga.guild_id)
    await repo.salva(riga.guild_id, logica.cifra(rinnovo, riga.guild_id, cifratura), cartella, riga.discord_user_id)
    await _revoca_vecchio(vecchio, rinnovo, riga.guild_id, cifratura, cliente)
    return riga.guild_id, riga.discord_user_id


async def _revoca_vecchio(vecchio, nuovo: str, guild_id: int, cifratura, cliente) -> None:
    """Un nuovo collegamento sostituisce il vecchio: il vecchio token di rinnovo, se diverso, si revoca (mai blocca)."""
    try:
        precedente = logica.apri(vecchio.cifrato, guild_id, cifratura) if vecchio is not None else None
        if precedente and precedente != nuovo:
            await asyncio.wait_for(cliente.revoca(precedente), logica.TEMPO_RETE + 5)
    except Exception as exc:  # noqa: BLE001 - il collegamento è già salvato
        logger.info("Revoca del vecchio token Drive del server %s non riuscita: %s", guild_id, type(exc).__name__)


async def annulla_collegamento(segreto: str, impronta_sessione: str) -> int | None:
    """La persona ha detto no a Google: si brucia lo stato e si dice a quale server tornare (solo con la stessa sessione)."""
    riga = await repo.consuma_stato(_impronta(segreto))
    if riga is None or not impronta_sessione or not uguali(
        (riga.sessione_impronta or ""), impronta_sessione
    ):
        return None
    return riga.guild_id


async def scollega(guild_id: int, cliente=None) -> bool:
    """Revoca il token presso Google (se si riesce) e cancella la riga: comunque la riga sparisce. Vero se c'era."""
    riga = await repo.leggi(guild_id)
    if riga is None:
        return False
    cifratura = logica.chiave_da_config(config)
    token = logica.apri(riga.cifrato, guild_id, cifratura) if cifratura else None
    if token and acceso():
        try:
            await asyncio.wait_for((cliente or ClienteGoogle()).revoca(token), logica.TEMPO_RETE + 5)
        except Exception as exc:  # noqa: BLE001 - la riga si cancella lo stesso
            logger.info("Revoca del token Drive del server %s non riuscita: %s", guild_id, type(exc).__name__)
    await repo.togli(guild_id)
    return True


# ---------------------------------------------------------------- caricamento
async def _spegni(guild_id: int) -> None:
    if await repo.spegni(guild_id):
        raise DriveRifiutato


async def _carica_tutti(guild_id: int, cartella: str | None, token_rinnovo: str, file_scelti, cliente) -> int:
    try:
        accesso = await cliente.rinnova(token_rinnovo)
        if not cartella:
            cartella = await cliente.crea_cartella(accesso)
            await repo.imposta_cartella(guild_id, cartella)
    except RifiutoGoogle:
        await _spegni(guild_id)
        return 0
    caricati = 0
    ricreata = False
    for nome, contenuto in file_scelti:
        try:
            try:
                await cliente.carica(accesso, cartella, nome, contenuto)
            except ErroreGoogle as exc:
                if exc.stato != 404 or ricreata:  # 404 = la cartella è stata cancellata: se ne fa una nuova, una volta sola
                    raise
                ricreata = True
                cartella = await cliente.crea_cartella(accesso)
                await repo.imposta_cartella(guild_id, cartella)
                await cliente.carica(accesso, cartella, nome, contenuto)
            caricati += 1
        except RifiutoGoogle:
            await _spegni(guild_id)
            return caricati
        except ErroreGoogle as exc:
            logger.warning("File dell'archivio Drive del server %s non caricato: google %s", guild_id, exc.stato)
    return caricati


async def invia(guild_id: int, ticket_numero: int | None, file_pronti: list[tuple[str, bytes]], cliente=None) -> int:
    """
    Carica i file del transcript nella cartella Drive del server. Quanti ne sono arrivati.
    Solleva solo `DriveRifiutato`, una volta, quando Google ha appena rifiutato il token e l'archivio si è spento.
    """
    try:
        riga = await repo.leggi(guild_id)
        if riga is None or not riga.attiva or not file_pronti or not acceso():
            return 0
        cifratura = logica.chiave_da_config(config)
        token = logica.apri(riga.cifrato, guild_id, cifratura) if cifratura else None
        file_scelti = logica.scegli_file(file_pronti)
        if token is None or not file_scelti:
            logger.info("Archivio Drive del server %s: token non leggibile o niente da caricare.", guild_id)
            return 0
        return await asyncio.wait_for(
            _carica_tutti(guild_id, riga.cartella_id, token, file_scelti, cliente or ClienteGoogle()), logica.TEMPO_TOTALE
        )
    except DriveRifiutato:
        raise
    except Exception as exc:  # noqa: BLE001 - la chiusura del ticket va avanti; nel log solo il tipo
        logger.warning("Archivio Drive del ticket %s (server %s) non riuscito: %s", ticket_numero, guild_id, type(exc).__name__)
        return 0
