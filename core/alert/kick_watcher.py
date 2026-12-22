"""
core/alert/kick_watcher.py
==========================
Controlla le dirette su Kick (NF-32, SPEC §10.13): stesso schema di
core/alert/twitch_watcher.py, con l'API pubblica di Kick (token «client credentials»
da KICK_CLIENT_ID e KICK_CLIENT_SECRET, gratuiti). Una richiesta ogni 50
canali; senza le due variabili il watcher resta inattivo. Si avvia da main.py.
Funzioni coperte: SPEC §10.13 (NF-32)
"""

from __future__ import annotations

import asyncio
import logging
import os
import time

import aiohttp
from discord.ext import commands, tasks

from core.alert_options_logic import AlertOptions
from core.alert_frequenze_logic import intervallo
from core.bot_ready import attendi_bot_pronto
from core.feed_alert_gate import AvvisoUnaVolta, filtra_attive
from core.kick_api_logic import (
    MAX_SLUG_PER_RICHIESTA,
    parse_channels_response,
    parse_token_response,
)
from core.live_alert_flow import carica_contesto, pubblica_cambio_live
from core.repositories.kick_subscription_repo import kick_subscription_repo
from core.alert_messaggio_logic import pulisci_esterno
from core.template_renderer import render_template
from core.giro_periodico import giro_periodico
from core.hub_streamer_avvisi import avvisa_preferiti, preferiti_da_seguire
from core.hub_streamer_logic import KICK_PAUSA_SECONDI, attesa_dopo_429

logger = logging.getLogger("iyokai.kick_watcher")

KIND = "KK"
TICK_SECONDS = 120
REQUEST_TIMEOUT_SECONDS = 15
KICK_OAUTH_URL = "https://id.kick.com/oauth/token"
KICK_CHANNELS_URL = "https://api.kick.com/public/v1/channels"
TOKEN_REFRESH_MARGIN_SECONDS = 60


def credenziali() -> tuple[str, str]:
    return os.environ.get("KICK_CLIENT_ID", ""), os.environ.get("KICK_CLIENT_SECRET", "")


class KickWatcherService:
    def __init__(self, oauth_url: str = KICK_OAUTH_URL, channels_url: str = KICK_CHANNELS_URL) -> None:
        self._loop_task: tasks.Loop | None = None
        self._avvisi = AvvisoUnaVolta()
        self._http_session: aiohttp.ClientSession | None = None
        self._oauth_url, self._channels_url = oauth_url, channels_url
        self._access_token: str | None = None
        self._token_expires_at: float | None = None
        self._pausa_fino = 0.0  # dopo un 429 (D158)
        self._ultima_richiesta = 0.0
        self._serializza = asyncio.Lock()

    def _sessione(self) -> aiohttp.ClientSession:
        if self._http_session is None:
            self._http_session = aiohttp.ClientSession()
        return self._http_session

    async def _token(self) -> str | None:
        client_id, secret = credenziali()
        if not client_id or not secret:
            return None
        if (
            self._access_token is not None and self._token_expires_at is not None
            and time.monotonic() < self._token_expires_at - TOKEN_REFRESH_MARGIN_SECONDS
        ):
            return self._access_token
        try:
            async with self._sessione().post(
                self._oauth_url,
                data={"client_id": client_id, "client_secret": secret, "grant_type": "client_credentials"},
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT_SECONDS),
            ) as r:
                if r.status != 200:
                    logger.warning("Token Kick rifiutato (status %d): controlla KICK_CLIENT_ID/KICK_CLIENT_SECRET.", r.status)
                    return None
                payload = await r.json()
        except (aiohttp.ClientError, TimeoutError) as exc:
            logger.warning("Kick non raggiungibile per il token: %s", exc)
            return None
        analizzato = parse_token_response(payload)
        if analizzato is None:
            logger.warning("Risposta del token Kick in un formato inatteso.")
            return None
        self._access_token, scade = analizzato
        self._token_expires_at = time.monotonic() + scade
        return self._access_token

    async def _fetch_channels(self, slugs: list[str]):
        return await self.richiesta(self._channels_url, [("slug", s) for s in slugs])

    def in_pausa(self) -> bool:
        return time.monotonic() < self._pausa_fino

    async def richiesta(self, url: str, parametri: list[tuple[str, str]]):
        """Una GET all'API Kick: al massimo 1 al secondo in tutto il bot, ferma dopo un 429 (D158). None se non risponde."""
        if self.in_pausa():
            return None
        token = await self._token()
        if token is None:
            return None
        async with self._serializza:
            attesa = self._ultima_richiesta + KICK_PAUSA_SECONDI - time.monotonic()
            if attesa > 0:
                await asyncio.sleep(attesa)
            self._ultima_richiesta = time.monotonic()
        try:
            async with self._sessione().get(
                url,
                params=parametri,
                headers={"Authorization": f"Bearer {token}"},
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT_SECONDS),
            ) as r:
                if r.status == 401:
                    self._access_token = self._token_expires_at = None
                    logger.warning("Token Kick scaduto (401): ne chiedo uno nuovo al prossimo giro.")
                    return None
                if r.status == 429:
                    self._pausa_fino = time.monotonic() + attesa_dopo_429(r.headers)
                    logger.warning("Kick ha risposto 429: pausa di %.0f secondi.", self._pausa_fino - time.monotonic())
                    return None
                if r.status != 200:
                    logger.warning("Richiesta ai canali Kick fallita (status %d), salto il giro.", r.status)
                    return None
                return await r.json()
        except (aiohttp.ClientError, TimeoutError) as exc:
            logger.warning("API Kick non raggiungibile: %s — riprovo al prossimo giro.", exc)
            return None

    async def tick(self, bot: commands.Bot) -> None:
        sottoscrizioni = await filtra_attive(await kick_subscription_repo.get_all_subscriptions())
        preferiti = await preferiti_da_seguire("kick")  # D158: gli avvisi dei preferiti dell'hub
        if not sottoscrizioni and not preferiti:
            return
        slugs = list(dict.fromkeys([s.kick_slug.lower() for s in sottoscrizioni] + preferiti))
        stati = {}
        for i in range(0, len(slugs), MAX_SLUG_PER_RICHIESTA):
            blocco = slugs[i : i + MAX_SLUG_PER_RICHIESTA]
            payload = await self._fetch_channels(blocco)
            if payload is None:
                continue
            for stato in parse_channels_response(payload, blocco):
                stati[stato.slug] = stato

        if preferiti:
            await avvisa_preferiti("kick", {
                p: (stati[p].is_live, stati[p].title or "", stati[p].category or "") for p in preferiti if p in stati
            })
        opzioni, ruoli = await carica_contesto(KIND, sottoscrizioni)
        for sub in sottoscrizioni:
            stato = stati.get(sub.kick_slug.lower())
            if stato is None or stato.is_live == sub.last_known_live:
                continue
            valori = None
            if stato.is_live:
                valori = {"label": sub.label, "title": pulisci_esterno(stato.title), "login": sub.kick_slug,
                          "game": pulisci_esterno(stato.category, 100), "gioco": pulisci_esterno(stato.category, 100)}  # ALR-022
                valori["descrizione"] = f"🎮 {valori['game']}" if valori["game"] else ""
                testo = render_template(sub.live_message_template, valori)
            else:
                testo = render_template(sub.offline_message_template, {"label": sub.label, "login": sub.kick_slug})
            await pubblica_cambio_live(
                bot, sub, KIND, in_diretta=stato.is_live, testo=testo,
                url=f"https://kick.com/{sub.kick_slug}", opz=opzioni.get(sub.id, AlertOptions()),
                ruolo_live_id=ruoli.get(sub.guild_id), repo_stato=kick_subscription_repo,
                avvisi=self._avvisi, nome="Kick",
                titolo=stato.title or "", gioco=stato.category or "", valori=valori,
            )

    async def close(self) -> None:
        if self._http_session is not None:
            await self._http_session.close()
            self._http_session = None
        if self._loop_task is not None:
            self._loop_task.cancel()
            self._loop_task = None

    def start(self, bot: commands.Bot) -> None:
        if self._loop_task is not None:
            return
        client_id, secret = credenziali()
        if not client_id or not secret:
            logger.info("KICK_CLIENT_ID/KICK_CLIENT_SECRET non configurati: il watcher Kick resta inattivo.")
            return

        @giro_periodico(seconds=intervallo("kick"))  # ALR-034: da .env, con minimo
        async def _loop():
            await self.tick(bot)

        @_loop.before_loop
        async def _before():
            await attendi_bot_pronto(bot)

        self._loop_task = _loop
        _loop.start()
        logger.info("Kick watcher avviato (controllo ogni %ds).", intervallo("kick"))


kick_watcher = KickWatcherService()
