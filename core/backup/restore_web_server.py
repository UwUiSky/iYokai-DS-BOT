"""
core/backup/restore_web_server.py
=================================
Il piccolo server web che riceve la callback OAuth2 di Discord dopo
che un utente autorizza il restore (SPEC.md §11.11) — un solo
endpoint, `GET /oauth/callback`, niente di più (nessun pannello,
nessuna sessione: lo "state" nella query string porta già tutto il
contesto necessario, vedi core/backup/restore_oauth_logic.py).

Costruito con `build_app()` che accetta le dipendenze come parametri
(dependency injection) — permette ai test di puntare a un server
Discord finto e a repository in-memory/di test, senza toccare
config.py o i singleton globali.
Dipende da: core/log/redacted_access_log.py (SEC-9), core/ruoli/role_safety.py (SEC-4/SEC-17)
"""

from __future__ import annotations

import html
import logging

from aiohttp import web

from core.i18n import lingua_server, t
from core.redacted_access_log import RedactedAccessLogger
from core.web_panel_lingua import lingua_da_intestazione
from core.restore_oauth_logic import (
    RestoreState,
    decode_and_verify_state,
    rilascia_nonce,
    riserva_nonce,
)
from core.restore_orchestrator import LimiteDiFrequenza, RestoreOrchestrator
from core.role_safety import motivo_ruolo_automatico_non_assegnabile

logger = logging.getLogger("iyokai.restore_web_server")

# target_guild_id=0 nello stato significa "solo consenso, nessun
# restore da fare ora" (SPEC.md §11.11 modalità A — raccolta del
# token al momento della verifica in un server nuovo, prima che
# esista un qualunque server di destinazione verso cui fare
# guilds.join): l'utente è già dove deve essere, si salva solo il
# token per un eventuale restore futuro.
CONSENT_ONLY_TARGET = 0

PAGINA_OK = """<!doctype html><html lang="{lingua}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head><body style="font-family:sans-serif;text-align:center;padding:3em">
<h2>{titolo}</h2><p>{messaggio}</p><p>{chiudi}</p></body></html>"""

PAGINA_ERRORE = """<!doctype html><html lang="{lingua}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head><body style="font-family:sans-serif;text-align:center;padding:3em">
<h2>{titolo}</h2><p>{messaggio}</p></body></html>"""


def _pagina_errore(chiave: str, status: int, lingua: str = "it") -> web.Response:
    testo = PAGINA_ERRORE.format(
        lingua=lingua, titolo=html.escape(t("restore_web_titolo_errore", lingua)),
        messaggio=html.escape(t(chiave, lingua)),
    )
    return web.Response(text=testo, content_type="text/html", status=status)


def _pagina_ok(chiave: str, lingua: str = "it") -> web.Response:
    testo = PAGINA_OK.format(
        lingua=lingua, titolo=html.escape(t("restore_web_titolo_ok", lingua)),
        messaggio=html.escape(t(chiave, lingua)), chiudi=html.escape(t("restore_web_chiudi", lingua)),
    )
    return web.Response(text=testo, content_type="text/html")


def _pagina_testo(messaggio: str, status: int, lingua: str = "it") -> web.Response:
    """Per i messaggi che arrivano già scritti (permessi dei comandi, #148)."""
    if status == 200:
        testo = PAGINA_OK.format(
            lingua=lingua, titolo=html.escape(t("restore_web_titolo_ok", lingua)),
            messaggio=html.escape(messaggio), chiudi=html.escape(t("restore_web_chiudi", lingua)),
        )
        return web.Response(text=testo, content_type="text/html")
    testo = PAGINA_ERRORE.format(
        lingua=lingua, titolo=html.escape(t("restore_web_titolo_errore", lingua)), messaggio=html.escape(messaggio)
    )
    return web.Response(text=testo, content_type="text/html", status=status)


async def _lingua_del_server(stato: RestoreState) -> str:
    """Se il browser non dice la lingua: quella del server dove si rientra (o di origine). Mai un errore."""
    try:
        return await lingua_server(stato.target_guild_id or stato.source_guild_id)
    except Exception:
        return "it"


def build_app(
    *,
    orchestrator: RestoreOrchestrator,
    oauth_repo,
    verify_repo_,
    client_id: str,
    client_secret: str,
    redirect_uri: str,
    bot_token: str,
    oauth_encryption_key: str,
    get_guild,
    permessi_callback=None,
) -> web.Application:
    """
    `get_guild` è una funzione `(guild_id) -> discord.Guild | None`
    (in produzione `bot.get_guild`): serve solo a ricontrollare il
    ruolo verificato prima di assegnarlo.

    `permessi_callback(code, raw_state)` (facoltativa) è il ritorno dell'autorizzazione per i
    permessi dei comandi (#148, core/comandi/command_permissions.py): sulla stessa callback OAuth2,
    perché il redirect registrato è uno solo. Restituisce (stato HTTP, messaggio) o None se lo
    state non è suo.
    """

    async def handler_callback(request: web.Request) -> web.Response:
        code = request.query.get("code")
        raw_state = request.query.get("state")
        lingua = lingua_da_intestazione(request.headers.get("Accept-Language"))
        if not code or not raw_state:
            return _pagina_errore("restore_web_link_incompleto", 400, lingua or "it")

        if permessi_callback is not None:
            esito = await permessi_callback(code, raw_state)
            if esito is not None:
                stato_http, messaggio = esito
                return _pagina_testo(messaggio, stato_http, lingua or "it")

        # SEC-3: state firmato e con scadenza — vedi
        # core/backup/restore_oauth_logic.py.
        stato = decode_and_verify_state(raw_state, oauth_encryption_key)
        if stato is not None and lingua is None:
            lingua = await _lingua_del_server(stato)
        lingua = lingua or "it"
        if stato is None or not await riserva_nonce(stato):
            return _pagina_errore("restore_web_link_non_valido", 400, lingua)

        # BUG-21: il link si consuma solo se tutto è riuscito. Un
        # errore temporaneo (o un account sbagliato) lo lascia valido.
        riuscito = False
        try:
            risposta = await _completa_restore(stato, code, lingua)
            riuscito = risposta.status == 200
            return risposta
        except LimiteDiFrequenza:
            # Discord dice di rallentare: il link non si consuma e si può riprovare.
            return _pagina_errore("restore_web_riprova_tra_poco", 503, lingua)
        finally:
            await rilascia_nonce(stato, consumato=riuscito)

    async def _completa_restore(stato: RestoreState, code: str, lingua: str) -> web.Response:
        token = await orchestrator.exchange_code_for_token(
            client_id=client_id,
            client_secret=client_secret,
            redirect_uri=redirect_uri,
            code=code,
        )
        if token is None:
            return _pagina_errore("restore_web_auth_fallita", 400, lingua)

        # SEC-3: l'identità si scopre SOLO ora, chiedendola a Discord
        # con l'access_token appena ottenuto.
        user_id = await orchestrator.fetch_current_user(token.access_token)
        if user_id is None:
            return _pagina_errore("restore_web_identita", 400, lingua)

        # SEC-19: lo state dice a chi era destinato il link; se ha
        # autorizzato un altro account, non entra nessuno.
        if user_id != stato.user_id:
            logger.warning(
                "Link di restore destinato a %s aperto dall'account %s: rifiutato.",
                stato.user_id,
                user_id,
            )
            return _pagina_errore("restore_web_altro_account", 403, lingua)

        # SEC-19: save_token non tocca un utente in blacklist da ban e
        # restituisce False — non entra e non torna "active".
        salvato = await oauth_repo.save_token(
            stato.source_guild_id, user_id, token.access_token, token.refresh_token, token.expires_at
        )
        if not salvato:
            logger.warning(
                "Restore rifiutato per %s: è in blacklist nel server %s.",
                user_id,
                stato.source_guild_id,
            )
            return _pagina_errore("restore_web_non_ripristinabile", 403, lingua)

        if stato.target_guild_id == CONSENT_ONLY_TARGET:
            return _pagina_ok("restore_web_consenso_salvato", lingua)

        aggiunto = await orchestrator.join_user_via_oauth(
            bot_token=bot_token,
            guild_id=stato.target_guild_id,
            user_id=user_id,
            access_token=token.access_token,
        )
        if not aggiunto:
            return _pagina_errore("restore_web_join_fallito", 502, lingua)

        await _assegna_ruolo_verificato(stato.target_guild_id, user_id)
        return _pagina_ok("restore_web_aggiunto", lingua)

    async def _assegna_ruolo_verificato(guild_id: int, user_id: int) -> None:
        config_verifica = await verify_repo_.get_config(guild_id)
        if config_verifica is None or config_verifica.verified_role_id is None:
            return

        # SEC-4/SEC-17: il ruolo può aver preso permessi pericolosi
        # dopo il /verify setup — si ricontrolla al momento
        # dell'assegnazione. Se non va bene l'utente resta nel server,
        # senza il ruolo.
        motivo_rifiuto = motivo_ruolo_automatico_non_assegnabile(
            get_guild(guild_id), config_verifica.verified_role_id
        )
        if motivo_rifiuto is not None:
            logger.warning(
                "Ruolo verificato %s non assegnato a %s nel server %s dopo il restore: %s",
                config_verifica.verified_role_id,
                user_id,
                guild_id,
                motivo_rifiuto,
            )
            return

        await orchestrator.assign_role(
            bot_token=bot_token,
            guild_id=guild_id,
            user_id=user_id,
            role_id=config_verifica.verified_role_id,
        )

    app = web.Application()
    app.router.add_get("/oauth/callback", handler_callback)
    return app


async def start_server(app: web.Application, host: str, port: int) -> web.AppRunner:
    """Avvia il server e restituisce il runner — il chiamante (main.py)
    lo tiene in vita e lo ferma con runner.cleanup() allo shutdown."""
    # SEC-9: access_log_class redatto — la query string del callback
    # contiene "code"/"state" (OAuth2), non va mai scritta nei log.
    runner = web.AppRunner(app, access_log_class=RedactedAccessLogger)
    await runner.setup()
    site = web.TCPSite(runner, host, port)
    await site.start()
    logger.info("Server callback OAuth2 restore in ascolto su %s:%d", host, port)
    return runner
