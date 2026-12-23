"""
core/pannello/web_panel_server.py
=================================
Il pannello web (iYokai Panel): accesso con Discord (OAuth2 `identify`,
`state` legato al browser), sessioni nel database, permessi controllati
a ogni richiesta, configurazione dei moduli, dei ruoli del bot, dei gruppi di comandi nascosti
per ruolo (#148), del bot con marchio proprio (NF-38), dell'aspetto del bot (CFG-030) e della
lingua dai punti unici dei comandi (D16), storico, premium e wiki dei comandi, «I miei dati»
(copia e richiesta di cancellazione, #46), verifica dei membri dalla pagina web (link firmato,
impronte senza IP), istantanee dei log (`core/pannello/web_panel_istantanee.py`), l'interfaccia di iYokai Desktop (`core/app/desktop_api.py`), link d'invito personali e inviti (`core/pannello/web_panel_inviti.py`), tela di pixel pubblica (`core/pannello/web_panel_tela.py`),
ruoli del pannello in lettura e scrittura e panoramica del server (`core/pannello/web_panel_accesso.py`, `core/pannello/web_panel_panoramica.py`), pagine per area e pagine pubbliche (`core/pannello/web_panel_pagine.py`), informativa privacy e termini (pubbliche) e pagina del proprietario del bot
(moduli premium, server, AI in manutenzione). Pagina di consenso del rientro (`core/pannello/web_panel_join.py`), pagine dei backup (`core/pannello/web_panel_backup.py`), risposta ai ticket (`core/pannello/web_panel_ticket.py`), trascrizioni dei ticket (`core/pannello/web_panel_ticket_trascrizioni.py`), archivio dei messaggi di un caso (`core/pannello/web_panel_archivio_casi.py`) e ruoli collegati Twitch (`core/pannello/web_panel_ruoli_collegati.py`).
Pagine HTML semplici (Jinja2 con escape automatico, nessuno script). Unica eccezione: la pagina «radio iYokai»
dentro Discord (`core/pannello/web_panel_attivita.py`, B.8), con script propri e il suo riquadro ammesso solo a Discord.
Pagina personale Premium con Patreon (`core/pannello/web_panel_patreon.py`). Caricamento sicuro delle immagini: `core/pannello/web_panel_immagini.py` (aspetto del bot e immagine dei menu dei ruoli, WP2, #91).
Funzioni coperte: SPEC §24.1–24.4, §24.6, §24.7, C.1–C.5, §4.2–4.3, §23.15, B.8 (CFG-001, CFG-002, CFG-003, CFG-027, #122; NF-20, issue #91; NF-22, #93; NF-21, #92; NF-38, #109; CFG-030, #122; #46; NF-27 r10; BKP-041, TKT-085, ALR-049 r2web)
Dipende da: core/web/panel_bridge.py, core/pannello/web_panel_logic.py,
core/log/redacted_access_log.py (la query del callback non va nei log)

`build_app()` riceve le dipendenze come parametri: i test usano un
OAuth finto e un bot finto, senza rete.
"""

from __future__ import annotations

import logging
import pathlib
import asyncio
import time
from datetime import datetime, timedelta, timezone
from itertools import groupby
from urllib.parse import urlsplit

import jinja2
from aiohttp import web

from core import web_panel_accessi
from core.repositories.web_panel_accessi_repo import web_panel_accessi_repo
from core.repositories.web_push_repo import web_push_repo
from core import server_protetto
from core.config_impostazioni import richiede_admin
from core.confronto_sicuro import uguali
from core import patreon_service
from core import web_panel_immagini as immagini, alt_detection_logic as verifica, allegati_sicuri, desktop_api, panel_bridge, web_panel_ai, web_panel_app, web_panel_attivita, web_panel_backup, web_panel_editor, web_panel_editor_immagini, web_panel_clip, web_panel_nsfw_eta, web_panel_hub, web_panel_inviti, web_panel_istantanee, web_panel_pagine, web_panel_patreon, web_panel_join, web_panel_raccolta, web_panel_rilasci, web_panel_ruoli_collegati, web_panel_tela, web_panel_tornei, web_panel_risposte, web_panel_moderazione, web_panel_automod, web_panel_politica, web_panel_sicurezza, web_panel_alias, web_panel_log, web_panel_tag, web_panel_menu_ruoli, web_panel_strumenti, web_panel_altre, web_panel_negozio, web_panel_ticket_impostazioni, web_panel_ticket_drive, web_panel_ticket_pannelli, web_panel_ticket, web_panel_ticket_trascrizioni, web_panel_archivio_casi, web_panel_accesso as regole_accesso, web_panel_panoramica as panoramica, web_panel_logic as regole, verify_vpn_logic as vpn_logica, ruoli_collegati_giro
from core.repositories.pannello_limiti_repo import LimitePersistente
from core.command_access import RuoloAdminNegato, RuoloBotNegato
from core.command_search_logic import cerca
from core.config_history_logic import TIPI_MODIFICA
from core.config_schema import ImpostazioneNonValida
from core import web_panel_lingua
from core.i18n import DEFAULT_LANGUAGE, imposta_lingua_utente, lingue_da_scegliere, t
from core.desktop_licenze import ErroreLicenza
from core.premium_flags import ModuloNonCambiabile
from core.livelli_funzione import LivelloNonValido
from core.redacted_access_log import RedactedAccessLogger
from core.repositories.data_deletion_request_repo import MOTIVO_MAX

logger = logging.getLogger("iyokai.web_panel")

CARTELLA = pathlib.Path(__file__).resolve().parent.parent.parent / "pannello_web"
DIMENSIONE_MASSIMA_RICHIESTA = 8 * 1024
PAGINA_CODICE = "/proprietario/codice"  # il secondo codice (TOTP) davanti alle pagine del proprietario
SECONDI_PROPRIETARIO = 10 * 60  # poi si richiede: una sessione dimenticata aperta non resta padrona del bot
# Solo i caricamenti di immagini (aspetto del bot, menu dei ruoli): letti a parti, mai con `post()`.
DIMENSIONE_MASSIMA_CARICAMENTO = immagini.DIMENSIONE_MASSIMA_CARICAMENTO
MAX_RISULTATI_WIKI = 50
CHIAVE_UTENTE = web.RequestKey("utente_id", int)
CHIAVE_TOKEN = web.RequestKey("token", str)
CHIAVE_DOWNLOAD = web.RequestKey("intestazioni_download", dict)
CHIAVE_LIVELLO = web.RequestKey("livello_pannello", str)
CHIAVE_RICHIESTO = web.RequestKey("livello_richiesto", str)  # dalla tabella delle rotte (core/pannello/web_panel_accesso.py)
CHIAVE_LINGUA = web_panel_lingua.CHIAVE_LINGUA  # la lingua di questa richiesta (core/pannello/web_panel_lingua.py)
# Le categorie dei moduli: il nome mostrato e' la chiave `pw_categoria_<nome>` (altre categorie: il nome com'e').
CATEGORIE_NOTE = frozenset({"moderation", "security", "automod", "logging", "utility", "community", "tickets", "voice", "music", "leveling", "fun"})
# Messaggi dopo un salvataggio: nell'URL va solo il codice, mai un testo. Il testo e' la chiave `pw_esito_<codice>` (True = errore).
CODICI_ESITO_OK = (
    "salvato", "invariato", "permessi_ok", "permessi_revocati", "marchio_collegato", "backup_eliminato", "ticket_inviato",
    "trascrizioni_salvate", "join_salvata", "join_spenta", "rc_collegato", "rc_scollegato", "rc_connessioni_ok",
    "rc_connessioni_dimenticate", "rc_verifica_collegata", "rc_verifica_scollegata",
)
CODICI_ESITO_ERRORE = (
    "non_valido", "serve_amministratore", "serve_permesso_ruolo", "permessi_nessun_ruolo", "permessi_non_autorizzato",
    "permessi_parziale", "permessi_attendi", "marchio_non_disponibile", "marchio_attendi", "ai_consenso",
    "trascrizioni_giorni", "ticket_non_inviato", "rc_non_riuscito", "rc_non_configurato", "rc_verifica_non_configurata",
    "dati_attendi",
)
ESITI = {**{c: ("pw_esito_" + c, False) for c in CODICI_ESITO_OK}, **{c: ("pw_esito_" + c, True) for c in CODICI_ESITO_ERRORE}}


def _nome_categoria(nome: str, lingua: str) -> str:
    """Il nome di una categoria di moduli nella lingua della pagina (una categoria nuova si mostra com'e')."""
    if nome in CATEGORIE_NOTE:
        return t("pw_categoria_" + nome, lingua)
    return nome or t("pw_categoria_altro", lingua)


def _esito(codice: str, lingua: str) -> tuple[str, bool] | None:
    """Il messaggio di un codice d'esito nella lingua della pagina: quelli del pannello o i testi del bot (gli stessi dei comandi)."""
    if codice in ESITI:
        chiave, errore = ESITI[codice]
        return web_panel_lingua.testo_pagina(chiave, lingua), errore
    if codice in panel_bridge.ESITI_TESTI:
        return web_panel_lingua.testo_pagina(codice, lingua), codice not in panel_bridge.ESITI_TESTI_OK
    return None


def build_app(  # noqa: C901 (contiene le rotte: ognuna è una funzione a sé)
    *,
    bot,
    sessioni,
    oauth,
    client_id: str,
    client_secret: str,
    url_pubblico: str,
    chiave: str,
    proxy_fidati: frozenset[str] = frozenset(),
    ponte=panel_bridge,
    radio_flusso: str = "",
    allegati_url: str = "",
    restore_redirect_uri: str = "",
    chiave_ripristino: str = "",
    giro_ruoli_collegati: bool = False,
    archivio_rilasci=None,
) -> web.Application:
    """
    `sessioni`: `WebPanelSessionRepository`. `oauth`: oggetto con
    `exchange_code_for_token(client_id=, client_secret=, redirect_uri=, code=)`
    e `fetch_current_user(access_token)` (in produzione `restore_orchestrator`).
    `proxy_fidati`: IP dei reverse proxy di cui si legge `X-Forwarded-For`.
    `restore_redirect_uri` e `chiave_ripristino`: indirizzo di ritorno e chiave di firma del ripristino utenti, per la pagina
    di consenso `/join/<nome>` (BKP-039); senza, quella pagina risponde 404.
    """
    https = regole.cookie_sicuro(url_pubblico)
    prefisso = "__Host-" if https else ""
    cookie_sessione = regole.nome_cookie_sessione(url_pubblico)
    cookie_state = prefisso + "iyokai_state"
    cookie_lingua = prefisso + web_panel_lingua.NOME_COOKIE  # la lingua scelta per il sito: vale anche senza accesso
    cookie_ritorno = prefisso + "iyokai_ritorno"  # solo `/join/<nome>`: dopo l'accesso si torna alla pagina di consenso
    redirect_uri = regole.url_redirect(url_pubblico)
    origine_ammessa = regole.origine(url_pubblico)
    intestazioni = regole.intestazioni_sicurezza(https)
    limite_generale = regole.LimiteFrequenza(120, 60)
    limite_accesso = regole.LimiteFrequenza(10, 60)  # /accedi e /callback
    # La pagina di verifica ha il suo conto: un raid sulla verifica (o tanti membri dietro lo stesso
    # CGNAT) non deve bloccare l'accesso degli admin al pannello, né il contrario.
    limite_verifica = regole.LimiteFrequenza(30, 60)
    limite_scritture = regole.LimiteFrequenza(30, 60)
    # Questi tre contano nel database: un riavvio non li azzera (voce 6 del blocco A).
    # W12: contro la forza bruta anche dopo un riavvio (prima si guarda il contatore in memoria, che non costa)
    accessi_persistente = LimitePersistente("accesso_pannello", 10, 60, "rete", pool_provider=lambda: sessioni._pool)
    verifica_persistente = LimitePersistente("verifica_web", 30, 60, "rete", pool_provider=lambda: sessioni._pool)

    async def _troppi(memoria, persistente, request: web.Request) -> bool:
        indirizzo = _ip(request)
        return not memoria.consenti(indirizzo) or not await persistente.consenti_ip(indirizzo)

    limite_sincronia = LimitePersistente("sincronia_permessi", 1, 60, "server")  # ogni sincronia sono più chiamate a Discord
    limite_marchio = LimitePersistente("marchio", 3, 60, "server")  # ogni collegamento prova il token con Discord
    limite_esporta = LimitePersistente("esporta_dati", 1, 60, "utente")  # come il comando: una copia al minuto per utente
    ambiente = jinja2.Environment(
        loader=jinja2.FileSystemLoader(CARTELLA / "templates"), autoescape=True, enable_async=False
    )
    foglio_stile = (CARTELLA / "static" / "pannello.css").read_bytes()
    file_radio = {  # i soli altri file statici: script delle pagine e icone dell'app web
        nome: ((CARTELLA / "static" / nome).read_bytes(), tipo)
        for nome, tipo in (
            ("discord-sdk.js", "text/javascript"), ("radio.js", "text/javascript"), ("verifica.js", "text/javascript"),
            ("ticket_live.js", "text/javascript"), ("app.js", "text/javascript"), ("sw.js", "text/javascript"),
            ("icona-180.png", "image/png"), ("icona-192.png", "image/png"), ("icona-512.png", "image/png"),
        )
    }
    intestazioni_radio = web_panel_attivita.intestazioni_attivita(https)

    # ------------------------------------------------------------ aiuti
    def _cookie(risposta: web.StreamResponse, nome: str, valore: str, durata: int) -> None:
        risposta.set_cookie(
            nome, valore, max_age=durata, path="/", httponly=True, secure=https, samesite="Lax"
        )

    def _cancella_cookie(risposta: web.StreamResponse, nome: str) -> None:
        # Stessi attributi della creazione: un `__Host-` senza Secure il browser lo ignora.
        risposta.del_cookie(nome, path="/", secure=https, httponly=True, samesite="Lax")

    def _pagina(request: web.Request, modello: str, codice_http: int = 200, **dati) -> web.Response:
        lingua = request.get(CHIAVE_LINGUA, DEFAULT_LANGUAGE)
        esito = _esito(request.query.get("esito", ""), lingua)
        testo_pagina, testo_html = web_panel_lingua.funzioni_testo(lingua)
        contesto = {
            "lingua_pagina": lingua,
            "t": testo_pagina,
            "th": testo_html,
            "descrizione_comando": lambda comando: web_panel_lingua.descrizione_comando(comando, lingua),
            "percorso_comando": lambda comando: web_panel_lingua.percorso_comando(comando, lingua),
            "lingue_sito": web_panel_lingua.NOMI_LINGUE,
            "utente_id": request.get(CHIAVE_UTENTE),
            "percorso_pagina": request.path,
            "proprietario": ponte.e_proprietario(request.get(CHIAVE_UTENTE)),
            "sola_lettura": request.get(CHIAVE_LIVELLO) == regole_accesso.LETTURA,
            # Le parti che chi guarda non può usare non si mostrano: `puo_aprire('/server/{guild_id}/marchio')` legge la stessa tabella delle rotte.
            "puo_aprire": lambda canonico, metodo="GET": regole_accesso.basta(
                request.get(CHIAVE_LIVELLO), regole_accesso.livello_rotta(metodo, canonico) or regole_accesso.ADMIN
            ),
            "puo_admin": request.get(CHIAVE_LIVELLO) == regole_accesso.ADMIN,
            "csrf": regole.csrf_per(chiave, request[CHIAVE_TOKEN]) if request.get(CHIAVE_TOKEN) else "",
            "messaggio": esito[0] if esito else None,
            "errore": esito[1] if esito else False,
            **dati,
        }
        # Un dato della pagina con il nome di una funzione del contesto la nasconderebbe: e' un errore di chi scrive la rotta.
        riservati = web_panel_lingua.NOMI_RISERVATI & dati.keys()
        if riservati:
            raise TypeError(f"nome riservato nei dati della pagina: {sorted(riservati)}")  # argomento sbagliato di chi scrive la rotta
        testo = ambiente.get_template(modello).render(**contesto)
        return web.Response(text=testo, content_type="text/html", status=codice_http)

    def _errore(request: web.Request, codice_http: int, titolo: str, testo: str, **valori) -> web.Response:
        """Una pagina d'errore. `titolo` e `testo` sono CHIAVI dei file delle lingue (un test controlla che esistano)."""
        lingua = request.get(CHIAVE_LINGUA, DEFAULT_LANGUAGE)
        return _pagina(
            request, "errore.html", codice_http, titolo=web_panel_lingua.testo_pagina(titolo, lingua),
            testo=web_panel_lingua.testo_pagina(testo, lingua, **valori),
        )

    def _lingua_semplice(request: web.Request) -> str:
        """La lingua per le risposte date prima di conoscere l'utente (limite, origine, errore interno): cookie e browser."""
        return web_panel_lingua.lingua_senza_database(
            cookie=request.cookies.get(cookie_lingua), intestazione=request.headers.get("Accept-Language")
        )

    def _ip(request: web.Request) -> str:
        # Stessa regola di voto, Patreon e webhook custom (`ip_da_richiesta`); qui l'elenco dei proxy arriva da `build_app`.
        return regole.ip_da_richiesta(request, proxy_fidati)

    async def _server(request: web.Request, *, solo_admin: bool = False, personale: bool = False):
        """
        Il server della richiesta, se l'utente ha ADESSO il livello giusto (CFG-002): lettura per le pagine,
        scrittura per i POST, admin per le pagine `solo_admin`; `personale` (le preferenze di chi guarda, non del
        server) chiede solo la lettura anche nei POST. La politica dei comandi vale per le scritture
        (CFG-027). «Non esiste» e «non puoi» hanno la stessa risposta.
        """
        utente_id = request.get(CHIAVE_UTENTE)
        if utente_id is None:
            return None, _vai("/accedi")
        try:
            guild_id = int(request.match_info["guild_id"])
        except ValueError:
            return None, _errore(request, 404, "pw_err_server_non_trovato", "pw_err_indirizzo_non_valido")
        scrive = request.method not in ("GET", "HEAD") and not personale
        richiesto = regole_accesso.ADMIN if solo_admin else (regole_accesso.SCRITTURA if scrive else regole_accesso.LETTURA)
        # La tabella delle rotte decide il minimo; l'handler può solo alzarlo, mai abbassarlo.
        dalla_tabella = request.get(CHIAVE_RICHIESTO)
        if dalla_tabella not in regole_accesso.LIVELLI_SERVER:
            return None, _errore(request, 403, "pw_err_accesso_negato", "pw_err_questa_pagina_non_e_disponibile")
        if not regole_accesso.basta(richiesto, dalla_tabella):
            richiesto = dalla_tabella
        guild = await ponte.server_gestibile(
            bot, guild_id, utente_id, richiesto=richiesto, percorso=request.path if scrive else None
        )
        if guild is None:
            return None, _errore(
                request, 403, "pw_err_accesso_negato",
                "pw_err_non_puoi_gestire_questo_server_servono",
            )
        request[CHIAVE_LIVELLO] = await ponte.livello_accesso(guild, utente_id) or ""
        return guild, None

    async def _modulo_scrittura(request: web.Request):
        """Legge il modulo HTML di una scrittura dopo i controlli: CSRF e limite per utente."""
        form = await request.post()
        if not regole.csrf_valido(chiave, request.get(CHIAVE_TOKEN) or "", form.get("csrf")):
            return None, _errore(request, 403, "pw_err_richiesta_rifiutata", "pw_err_il_modulo_e_scaduto_ricarica_la")
        if not limite_scritture.consenti(f"u:{request[CHIAVE_UTENTE]}"):
            return None, _errore(request, 429, "pw_err_troppe_modifiche", "pw_err_aspetta_un_minuto_e_riprova")
        return form, None

    def _vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    def _torna(guild_id: int, esito: str) -> web.Response:
        return _vai(f"/server/{guild_id}?esito={esito}")

    proprietario_aperto: dict[str, float] = {}  # impronta della sessione -> fino a quando vale il secondo codice

    def _codice_dato(request: web.Request) -> bool:
        return proprietario_aperto.get(regole.impronta(request[CHIAVE_TOKEN]), 0.0) > time.monotonic()

    # ------------------------------------------------------- middleware
    @web.middleware
    async def sicurezza(request: web.Request, handler):
        try:
            if not limite_generale.consenti(_ip(request)):
                risposta = web.Response(text=t("pw_semplice_troppe_richieste", _lingua_semplice(request)), status=429)
            elif request.method == "POST" and request.headers.get("Origin") not in (None, origine_ammessa):
                risposta = web.Response(text=t("pw_semplice_origine", _lingua_semplice(request)), status=403)
            else:
                risposta = await handler(request)
        except web.HTTPException as eccezione:  # 404, 405, 413 di aiohttp
            eccezione.headers.update(intestazioni)
            raise
        except Exception:  # noqa: BLE001 - una pagina d'errore, mai il dettaglio all'utente
            logger.exception("Errore nel pannello web su %s %s", request.method, request.path)
            risposta = web.Response(text=t("pw_semplice_errore_interno", _lingua_semplice(request)), status=500)
        in_discord = web_panel_attivita.e_apertura_attivita(request.path, request.query)
        if in_discord:  # solo qui la pagina può stare in un riquadro di Discord
            risposta.headers.pop("X-Frame-Options", None)
        cache_propria = risposta.headers.get("Cache-Control")  # rilasci, stili: l'handler sa quanto può durare
        risposta.headers.update(intestazioni_radio if in_discord else intestazioni)
        if cache_propria:
            risposta.headers["Cache-Control"] = cache_propria
        if request.get(CHIAVE_DOWNLOAD):  # il download tiene le sue intestazioni (attachment, sandbox)
            risposta.headers.update(request[CHIAVE_DOWNLOAD])
        if request.method == "GET" and regole.SCHEDA_TICKET.match(request.path):  # TKT-085: lo script del tempo reale
            risposta.headers["Content-Security-Policy"] = regole.CSP_TICKET
        if request.method == "GET" and request.path == "/app/avvisi":
            risposta.headers["Content-Security-Policy"] = regole.CSP_APP
        if request.path == "/hub" or request.path.startswith("/hub/"):  # D158: i lettori ufficiali, solo qui
            risposta.headers["Content-Security-Policy"] = regole.CSP_HUB
        if request.method == "GET" and regole.SCHEDA_CLIP.match(request.path):  # D159: il video della CDN, solo qui
            risposta.headers["Content-Security-Policy"] = regole.CSP_CLIP
        if request.path.startswith("/verifica/"):  # D64: solo qui, lo script che manda il fuso orario
            risposta.headers["Content-Security-Policy"] = regole.CSP_VERIFICA
        return risposta

    @web.middleware
    async def controllo_rotta(request: web.Request, handler):
        """
        La tabella unica delle rotte (core/pannello/web_panel_accesso.py): una rotta che non c'è si rifiuta; il proprietario del
        bot e chi deve aver fatto l'accesso si controllano qui, prima di qualsiasi handler; per le rotte di un server il
        livello minimo si porta in `_server`. Le rotte che non esistono (404, 405) passano: le risponde aiohttp.
        """
        risorsa = request.match_info.route.resource
        if risorsa is None:
            return await handler(request)
        livello = regole_accesso.livello_rotta(request.method, risorsa.canonical)
        if livello is None:
            logger.error("Rotta del pannello fuori dalla tabella: %s %s", request.method, risorsa.canonical)
            return _errore(request, 403, "pw_err_accesso_negato", "pw_err_questa_pagina_non_e_disponibile")
        request[CHIAVE_RICHIESTO] = livello
        if livello in (regole_accesso.PROPRIETARIO, regole_accesso.SESSIONE) and request.get(CHIAVE_UTENTE) is None:
            return _vai("/accedi?da=app" if risorsa.canonical.startswith("/app/") else "/accedi")
        if livello == regole_accesso.PROPRIETARIO and not ponte.e_proprietario(request[CHIAVE_UTENTE]):
            return _errore(request, 403, "pw_err_accesso_negato", "pw_err_questa_pagina_e_solo_del_proprietario")
        if livello == regole_accesso.PROPRIETARIO and risorsa.canonical != PAGINA_CODICE and not _codice_dato(request):
            return _vai(PAGINA_CODICE)  # un account Discord rubato non deve bastare, come nei comandi /owner
        if request.get(CHIAVE_UTENTE) is not None and regole_accesso.vieta_alla_blacklist(risorsa.canonical) \
                and await ponte.e_bloccato(request[CHIAVE_UTENTE]):
            return _errore(request, 403, "pw_err_accesso_negato", "pw_err_questa_pagina_non_e_disponibile")
        return await handler(request)

    @web.middleware
    async def sessione(request: web.Request, handler):
        if request.path.startswith("/allegato/"):  # D61: il download non guarda mai i cookie
            return await handler(request)
        token = request.cookies.get(cookie_sessione)
        if token and len(token) <= 128:
            utente_id = await sessioni.utente_della_sessione(regole.impronta(token))
            if utente_id is not None:
                request[CHIAVE_UTENTE] = utente_id
                request[CHIAVE_TOKEN] = token
        return await handler(request)

    @web.middleware
    async def lingua_pannello(request: web.Request, handler):
        """La lingua della richiesta: cookie, poi lingua personale, poi browser, poi italiano (core/pannello/web_panel_lingua.py)."""
        request[CHIAVE_LINGUA] = await web_panel_lingua.scegli_lingua(
            cookie=request.cookies.get(cookie_lingua), utente_id=request.get(CHIAVE_UTENTE),
            intestazione=request.headers.get("Accept-Language"),
        )
        return await handler(request)

    # ------------------------------------------- download allegati (D61)
    host_allegati = urlsplit(allegati_url).netloc.lower() if allegati_url else ""

    async def scarica_allegato(request: web.Request) -> web.StreamResponse:
        """Solo dal sotto-dominio degli allegati (senza cookie), con link firmato; mai in linea."""
        if not host_allegati or request.host.lower() != host_allegati:
            return web.Response(text=t("pw_semplice_non_trovato", _lingua_semplice(request)), status=404)
        letto = allegati_sicuri.leggi_token(chiave, request.match_info["token"])
        copia = await allegati_sicuri.leggi(letto[0], anteprima=letto[1]) if letto else None
        if copia is None:
            return web.Response(text=t("pw_semplice_non_trovato", _lingua_semplice(request)), status=404)
        nome, dati = copia
        proprie = allegati_sicuri.intestazioni_download(nome)
        request[CHIAVE_DOWNLOAD] = proprie
        return web.Response(body=dati, content_type="application/octet-stream", headers=proprie)

    # ---------------------------------------------------------- accesso
    async def stile(request: web.Request) -> web.Response:
        return web.Response(body=foglio_stile, content_type="text/css", headers={"Cache-Control": "max-age=3600"})

    async def file_statico(request: web.Request) -> web.Response:
        corpo, tipo = file_radio[request.match_info["nome"]]
        return web.Response(body=corpo, content_type=tipo, headers={"Cache-Control": "max-age=3600"})

    async def home(request: web.Request) -> web.Response:
        if web_panel_attivita.e_apertura_attivita(request.path, request.query):
            return pagina_radio(request[CHIAVE_LINGUA])
        server = await ponte.server_gestibili(bot, request[CHIAVE_UTENTE], minimo=regole_accesso.LETTURA) if request.get(CHIAVE_UTENTE) else []
        return _pagina(request, "home.html", server=server, patreon=patreon_service.acceso())

    async def accedi(request: web.Request) -> web.StreamResponse:
        if await _troppi(limite_accesso, accessi_persistente, request):
            return _errore(request, 429, "pw_err_troppi_tentativi", "pw_err_aspetta_un_minuto_e_riprova")
        state, valore_cookie = regole.nuovo_state(chiave)
        risposta = _vai(regole.url_autorizzazione(client_id, redirect_uri, state))
        _cookie(risposta, cookie_state, valore_cookie, regole.DURATA_STATE_SECONDI)
        if request.query.get("da") == "app":
            _cookie(risposta, cookie_ritorno, "/app", regole.DURATA_STATE_SECONDI)
        return risposta

    async def callback(request: web.Request) -> web.StreamResponse:
        if await _troppi(limite_accesso, accessi_persistente, request):
            return _errore(request, 429, "pw_err_troppi_tentativi", "pw_err_aspetta_un_minuto_e_riprova")
        state_ok = regole.state_valido(chiave, request.cookies.get(cookie_state), request.query.get("state"))
        code = request.query.get("code")
        if not state_ok or not code or len(code) > 256:
            risposta = _errore(request, 400, "pw_err_accesso_non_riuscito", "pw_err_link_scaduto_o_non_valido_riprova")
            _cancella_cookie(risposta, cookie_state)
            return risposta
        token = await oauth.exchange_code_for_token(
            client_id=client_id, client_secret=client_secret, redirect_uri=redirect_uri, code=code
        )
        utente_id = await oauth.fetch_current_user(token.access_token) if token is not None else None
        del token  # il token di Discord non si salva: serve solo a sapere chi sei
        if utente_id is None:
            return _errore(request, 400, "pw_err_accesso_non_riuscito", "pw_err_discord_non_ha_confermato_chi_sei")
        vecchio = request.cookies.get(cookie_sessione)
        if vecchio:
            await sessioni.elimina(regole.impronta(vecchio))
        nuovo = regole.nuovo_token()
        scade = datetime.now(timezone.utc) + timedelta(seconds=regole.DURATA_SESSIONE_SECONDI)
        await sessioni.crea(regole.impronta(nuovo), utente_id, scade)
        logger.info("Accesso al pannello web dell'utente %s.", utente_id)
        await web_panel_accessi.dopo_accesso(bot, utente_id, _ip(request), chiave, url_pubblico)
        ritorno = request.cookies.get(cookie_ritorno, "")
        risposta = _vai(ritorno if web_panel_join.PERCORSO_RITORNO.match(ritorno) else "/")
        _cookie(risposta, cookie_sessione, nuovo, regole.DURATA_SESSIONE_SECONDI)
        _cancella_cookie(risposta, cookie_state)
        _cancella_cookie(risposta, cookie_ritorno)
        return risposta

    async def scegli_lingua(request: web.Request) -> web.StreamResponse:
        """
        Il selettore della lingua del sito, su ogni pagina. Salva la scelta nel cookie (vale anche senza accesso) e, con
        l'accesso, nella lingua personale del bot (lo stesso punto dei comandi, D16). Si torna solo a una pagina di questo sito.
        """
        form = await request.post()
        ritorno = web_panel_lingua.ritorno_da_referer(request.headers.get("Referer"), origine_ammessa)
        scelta = web_panel_lingua.lingua_da_scelta(form.get("lingua"))
        risposta = _vai(ritorno)
        if scelta is None:
            return risposta
        _cookie(risposta, cookie_lingua, scelta, web_panel_lingua.DURATA_COOKIE_SECONDI)
        utente_id = request.get(CHIAVE_UTENTE)
        if utente_id is not None:
            try:
                await imposta_lingua_utente(utente_id, scelta)
            except Exception:  # noqa: BLE001 - il cookie basta: senza database la lingua personale resta com'era
                logger.warning("Lingua personale non salvata dal pannello (utente %s).", utente_id, exc_info=True)
        return risposta

    async def esci(request: web.Request) -> web.StreamResponse:
        form = await request.post()
        token = request.get(CHIAVE_TOKEN)
        if token and regole.csrf_valido(chiave, token, form.get("csrf")):
            await sessioni.elimina(regole.impronta(token))
            await web_push_repo.togli_sessione(regole.impronta(token))  # chi esce non riceve più notifiche su quel dispositivo
        risposta = _vai("/")
        _cancella_cookie(risposta, cookie_sessione)
        return risposta

    # ------------------------------------------------------------ server
    async def pagina_server(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await _server(request)
        if rifiuto is not None:
            return rifiuto
        stato = await ponte.stato_server(guild)
        ordinati = sorted(stato["moduli"], key=lambda m: (m["categoria"], m["titolo"].lower()))
        categorie = [
            (_nome_categoria(nome, request[CHIAVE_LINGUA]), list(moduli))
            for nome, moduli in groupby(ordinati, key=lambda m: m["categoria"])
        ]
        permessi = await ponte.stato_permessi_comandi(guild, request[CHIAVE_UTENTE])
        return _pagina(
            request, "server.html", guild=guild, stato=stato, categorie=categorie, lingue=lingue_da_scegliere(), permessi=permessi,
            con_impostazioni=ponte.moduli_con_impostazioni(),
        )

    async def pagina_modulo(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await _server(request)
        if rifiuto is not None:
            return rifiuto
        nome = request.match_info["nome"]
        modulo = next((m for m in (await ponte.stato_server(guild))["moduli"] if m["nome"] == nome), None)
        if modulo is None or nome not in ponte.moduli_con_impostazioni():
            return _errore(request, 404, "pw_err_modulo_non_trovato", "pw_err_questo_modulo_non_ha_impostazioni_da")
        return _pagina(request, "modulo.html", guild=guild, m=modulo, campi=await ponte.stato_modulo(guild, nome, request[CHIAVE_LINGUA]),
                       e_admin=request[CHIAVE_LIVELLO] == regole_accesso.ADMIN)

    async def salva_impostazione(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await _server(request)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await _modulo_scrittura(request)
        if rifiuto is not None:
            return rifiuto
        nome = request.match_info["nome"]
        if richiede_admin(nome, str(form.get("chiave", ""))):  # W1: il livello lo decide lo schema
            _, rifiuto = await _server(request, solo_admin=True)
            if rifiuto is not None:
                return rifiuto
        esito = "non_valido"
        try:
            cambiato = await ponte.applica_impostazione(
                guild, nome, str(form.get("chiave", "")), str(form.get("valore", ""))[:2000], request[CHIAVE_UTENTE]
            )
            esito = "salvato" if cambiato else "invariato"
        except ImpostazioneNonValida:
            pass
        return _vai(f"/server/{guild.id}/modulo/{nome}?esito={esito}")

    async def salva_modulo(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await _server(request)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await _modulo_scrittura(request)
        if rifiuto is not None:
            return rifiuto
        if form.get("attivo") not in ("0", "1"):
            return _torna(guild.id, "non_valido")
        try:
            cambiato = await ponte.applica_modulo(
                bot, guild, str(form.get("nome", "")), form["attivo"] == "1", request[CHIAVE_UTENTE]
            )
        except ImpostazioneNonValida:
            return _torna(guild.id, "non_valido")
        return _torna(guild.id, "salvato" if cambiato else "invariato")

    async def salva_ruolo(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await _server(request)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await _modulo_scrittura(request)
        if rifiuto is not None:
            return rifiuto
        testo = str(form.get("ruolo_id", ""))
        if testo and (not testo.isdigit() or len(testo) > 20):
            return _torna(guild.id, "non_valido")
        try:
            await ponte.applica_ruolo(guild, str(form.get("tipo", "")), int(testo) if testo else None, request[CHIAVE_UTENTE])
        except RuoloAdminNegato:
            return _torna(guild.id, "serve_amministratore")
        except RuoloBotNegato:
            return _torna(guild.id, "serve_permesso_ruolo")
        except ImpostazioneNonValida:
            return _torna(guild.id, "non_valido")
        return _torna(guild.id, "salvato")

    async def salva_lingua(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await _server(request)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await _modulo_scrittura(request)
        if rifiuto is not None:
            return rifiuto
        try:
            await ponte.applica_lingua(guild, str(form.get("lingua", "")), request[CHIAVE_UTENTE])
        except ImpostazioneNonValida:
            return _torna(guild.id, "non_valido")
        return _torna(guild.id, "salvato")

    async def salva_permessi(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await _server(request)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await _modulo_scrittura(request)
        if rifiuto is not None:
            return rifiuto
        azione = form.get("azione")
        if azione == "revoca":
            await ponte.revoca_permessi_comandi(guild, request[CHIAVE_UTENTE])
            return _torna(guild.id, "permessi_revocati")
        if azione != "sincronizza":
            return _torna(guild.id, "non_valido")
        if not await limite_sincronia.consenti(guild.id):
            return _torna(guild.id, "permessi_attendi")
        return _torna(guild.id, await ponte.risincronizza_permessi(bot, guild))

    async def pagina_panoramica(request: web.Request) -> web.StreamResponse:
        """CFG-003: stato dei sistemi, problemi trovati e azioni rapide."""
        guild, rifiuto = await _server(request)
        if rifiuto is not None:
            return rifiuto
        riepilogo = panoramica.riassumi_moduli((await ponte.stato_server(guild))["moduli"])
        punteggio, consigli = await panoramica.problemi_trovati(guild, request[CHIAVE_LINGUA])
        return _pagina(
            request, "panoramica.html", guild=guild, riepilogo=riepilogo, punteggio=punteggio, consigli=consigli,
            azioni=panoramica.AZIONI_RAPIDE, ultime=(await ponte.storico(guild.id))[:5],
        )

    async def pagina_accesso(request: web.Request) -> web.StreamResponse:
        """CFG-002: chi può leggere e chi può scrivere nel pannello. Solo gli admin (non chi ha solo la scrittura)."""
        guild, rifiuto = await _server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        scelti = await regole_accesso.leggi_ruoli(guild.id)
        ruoli = [
            {"id": r.id, "nome": r.name} for r in sorted(guild.roles, key=lambda r: -r.position)
            if r.id != guild.id and not r.managed
        ][:ponte.MAX_RUOLI_MOSTRATI]
        return _pagina(
            request, "accesso.html", guild=guild, ruoli=ruoli, scelti=scelti, massimo=regole_accesso.MAX_RUOLI_PER_LIVELLO,
            livelli=(
                (regole_accesso.LETTURA, t("pw_livello_lettura", request[CHIAVE_LINGUA])),
                (regole_accesso.SCRITTURA, t("pw_livello_scrittura", request[CHIAVE_LINGUA])),
            ),
        )

    async def salva_accesso(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await _server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await _modulo_scrittura(request)
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/accesso?esito="
        grezzi = form.getall("ruolo", [])[: regole_accesso.MAX_RUOLI_PER_LIVELLO + 1]
        if any(not isinstance(v, str) or not v.isascii() or not v.isdigit() or len(v) > 20 for v in grezzi):
            return _vai(indietro + "non_valido")
        try:
            cambiato = await regole_accesso.imposta_ruoli(
                guild, str(form.get("livello", "")), [int(v) for v in grezzi], request[CHIAVE_UTENTE]
            )
        except ImpostazioneNonValida:
            return _vai(indietro + "non_valido")
        return _vai(indietro + ("salvato" if cambiato else "invariato"))

    async def pagina_storico(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await _server(request)
        if rifiuto is not None:
            return rifiuto
        tipo = request.query.get("tipo") if request.query.get("tipo") in TIPI_MODIFICA else None
        voci = await ponte.storico(guild.id, tipo)
        return _pagina(request, "storico.html", guild=guild, voci=voci, tipi=TIPI_MODIFICA, tipo=tipo)

    async def pagina_premium(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await _server(request)
        if rifiuto is not None:
            return rifiuto
        return _pagina(request, "premium.html", guild=guild, premium=await ponte.stato_premium(bot, guild))

    # ------------------------------------------------- marchio (NF-38)
    async def pagina_marchio(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await _server(request)
        if rifiuto is not None:
            return rifiuto
        return _pagina(request, "marchio.html", guild=guild, marchio=await ponte.stato_marchio(bot, guild, request[CHIAVE_LINGUA]))

    async def salva_marchio(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await _server(request)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await _modulo_scrittura(request)
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/marchio?esito="
        azione = str(form.get("azione", ""))
        if azione == "collega":
            token = str(form.get("token", "")).strip()
            if not 20 <= len(token) <= 120:
                return _vai(indietro + "non_valido")
            if not await limite_marchio.consenti(guild.id):
                return _vai(indietro + "marchio_attendi")
            return _vai(indietro + await ponte.collega_marchio_web(bot, guild, token, request[CHIAVE_UTENTE]))
        testo = str(form.get("testo", "")) if azione == "testo" else None
        return _vai(indietro + await ponte.applica_marchio(bot, guild, azione, testo, request[CHIAVE_UTENTE]))

    # ------------------------------------------- aspetto del bot (CFG-030)
    async def pagina_aspetto(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await _server(request)
        if rifiuto is not None:
            return rifiuto
        return _pagina(request, "aspetto.html", guild=guild, aspetto=await ponte.stato_aspetto(bot, guild))

    async def salva_aspetto(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await _server(request)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await _modulo_scrittura(request)
        if rifiuto is not None:
            return rifiuto
        campi = {
            "nick": {"nick": str(form.get("valore", ""))},
            "bio": {"bio": str(form.get("valore", ""))},
            "togli_avatar": {"avatar": None},
            "togli_banner": {"banner": None},
        }.get(str(form.get("azione", "")))
        if campi is None:
            return _vai(f"/server/{guild.id}/aspetto?esito=non_valido")
        esito = await ponte.applica_aspetto(bot, guild, request[CHIAVE_UTENTE], **campi)
        return _vai(f"/server/{guild.id}/aspetto?esito={esito}")

    async def _modulo_caricamento(request: web.Request, testi: tuple[str, ...] = ()):
        """Come `_modulo_scrittura` ma per un modulo con un file (`core/pannello/web_panel_immagini.py`): tetto di byte, CSRF e limite per utente."""
        try:
            campi = await immagini.leggi_caricamento(request, testi)
        except immagini.CaricamentoRifiutato as errore:
            return None, _errore(request, errore.stato, errore.chiave, errore.messaggio)
        if not regole.csrf_valido(chiave, request.get(CHIAVE_TOKEN) or "", campi.get("csrf")):
            return None, _errore(request, 403, "pw_err_richiesta_rifiutata", "pw_err_il_modulo_e_scaduto_ricarica_la")
        if not limite_scritture.consenti(f"u:{request[CHIAVE_UTENTE]}"):
            return None, _errore(request, 429, "pw_err_troppe_modifiche", "pw_err_aspetta_un_minuto_e_riprova")
        return campi, None

    async def carica_immagine(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await _server(request)
        if rifiuto is not None:
            return rifiuto
        campi, rifiuto = await _modulo_caricamento(request, ("tipo",))
        if rifiuto is not None:
            return rifiuto
        tipo, dati = campi.get("tipo"), campi.get("immagine")
        if tipo not in ("avatar", "banner") or not dati:
            return _vai(f"/server/{guild.id}/aspetto?esito=non_valido")
        esito = await ponte.applica_aspetto(bot, guild, request[CHIAVE_UTENTE], **{tipo: dati})
        return _vai(f"/server/{guild.id}/aspetto?esito={esito}")

    # ------------------------------------------------ i miei dati (#46)
    async def pagina_dati(request: web.Request) -> web.StreamResponse:
        if request.get(CHIAVE_UTENTE) is None:
            return _vai("/accedi")
        numero = request.query.get("richiesta", "")
        testo = None
        if numero.isascii() and numero.isdigit() and len(numero) <= 9:  # sta in un INTEGER
            testo = await ponte.testo_richiesta(request[CHIAVE_UTENTE], int(numero), request[CHIAVE_LINGUA])
        return _pagina(
            request, "dati.html", motivo_max=MOTIVO_MAX, testo_richiesta=testo,
            avviso_accesso=await web_panel_accessi_repo.avviso_attivo(request[CHIAVE_UTENTE]),
        )

    async def azione_dati(request: web.Request) -> web.StreamResponse:
        if request.get(CHIAVE_UTENTE) is None:
            return _vai("/accedi")
        form, rifiuto = await _modulo_scrittura(request)
        if rifiuto is not None:
            return rifiuto
        utente_id = request[CHIAVE_UTENTE]
        if form.get("azione") == "esci_ovunque":
            await sessioni.elimina_tutte(utente_id)
            risposta = _vai("/")
            _cancella_cookie(risposta, cookie_sessione)
            return risposta
        if form.get("azione") == "avviso_accesso":
            await web_panel_accessi_repo.imposta_avviso(utente_id, form.get("attivo") == "1")
            return _vai("/miei-dati")
        if form.get("azione") == "esporta":
            if not await limite_esporta.consenti(utente_id):
                return _vai("/miei-dati?esito=dati_attendi")
            contenuto, _, _ = await ponte.esporta_dati(utente_id)
            return web.Response(
                body=contenuto, content_type="application/json",
                headers={
                    "Content-Disposition": f'attachment; filename="iyokai-dati-{utente_id}.json"',
                    "Cache-Control": "no-store",
                },
            )
        if form.get("azione") != "cancella":
            return _vai("/miei-dati?esito=non_valido")
        motivo = str(form.get("motivo", "")).strip()[:MOTIVO_MAX] or None
        numero, _ = await ponte.chiedi_cancellazione(utente_id, motivo)
        return _vai(f"/miei-dati?richiesta={numero}")

    # ------------------------------------------------- verifica (NF-21)
    def _token_verifica(request: web.Request):
        token = request.match_info["token"]
        return token, verifica.leggi_token(chiave, token)

    async def pagina_verifica(request: web.Request) -> web.Response:
        if await _troppi(limite_verifica, verifica_persistente, request):
            return _errore(request, 429, "pw_err_troppi_tentativi", "pw_err_aspetta_un_minuto_e_riprova")
        token, chi = _token_verifica(request)
        if chi is None:
            return _errore(request, 400, "pw_err_link_scaduto", "pw_err_il_link_vale_15_minuti_chiedine")
        nome, motivo = await ponte.pagina_verifica(bot, *chi, request[CHIAVE_LINGUA])
        if nome is None:
            return _errore(request, 400, "pw_err_verifica_non_disponibile", "pw_err_motivo", motivo=motivo)
        return _pagina(
            request, "verifica.html", server_nome=nome, token=token, testo_server=await ponte.testo_pagina_verifica(chi[0]),
            campo=verifica.csrf_verifica(chiave, token), giorni=verifica.GIORNI_IMPRONTE,
        )

    async def conferma_verifica(request: web.Request) -> web.Response:
        if await _troppi(limite_verifica, verifica_persistente, request):
            return _errore(request, 429, "pw_err_troppi_tentativi", "pw_err_aspetta_un_minuto_e_riprova")
        token, chi = _token_verifica(request)
        form = await request.post()
        if chi is None or not uguali(
            verifica.csrf_verifica(chiave, token), str(form.get("campo", ""))
        ):
            return _errore(request, 400, "pw_err_link_scaduto", "pw_err_il_link_vale_15_minuti_chiedine")
        riuscita, testo = await ponte.verifica_web(
            bot, chiave, *chi, _ip(request),
            request.headers.get("User-Agent"), request.headers.get("Accept-Language"),
            segnali_intestazioni=vpn_logica.segnali_intestazioni(request.remote, request.headers, proxy_fidati),
            fuso=vpn_logica.fuso_pulito(str(form.get("fuso", ""))), lingua_pagina=request[CHIAVE_LINGUA],
            impronta_dispositivo=str(form.get("impronta", ""))[:200],  # D183
        )
        return _pagina(
            request, "verifica_esito.html", riuscita=riuscita, testo=testo,
            riprova=None if riuscita else f"/verifica/{token}",
        )

    async def pagina_ai(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await _server(request)
        if rifiuto is not None:
            return rifiuto
        return _pagina(request, "ai.html", guild=guild, ai=await ponte.stato_ai(guild))

    async def salva_ai(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await _server(request)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await _modulo_scrittura(request)
        if rifiuto is not None:
            return rifiuto
        azione = form.get("azione")
        campi: dict = {}
        if azione == "accendi":
            if form.get("consenso") != "1":  # il testo del consenso va letto e accettato
                return _vai(f"/server/{guild.id}/ai?esito=ai_consenso")
        elif azione == "scelte":
            try:
                campi = {"privacy": str(form.get("privacy", "")), "lunghezza": str(form.get("lunghezza", "")),
                         "conservazione_minuti": int(str(form.get("conservazione_minuti", "")))}
            except ValueError:
                return _vai(f"/server/{guild.id}/ai?esito=non_valido")
        elif azione != "spegni":
            return _vai(f"/server/{guild.id}/ai?esito=non_valido")
        try:
            await ponte.applica_ai(guild, request[CHIAVE_UTENTE], azione, campi)
        except ImpostazioneNonValida:
            return _vai(f"/server/{guild.id}/ai?esito=non_valido")
        return _vai(f"/server/{guild.id}/ai?esito=salvato")

    # ------------------------------------------------ pagine legali e dell'owner
    async def privacy(request: web.Request) -> web.Response:
        lingua = "it" if request[CHIAVE_LINGUA] == "it" else "en-US"  # i documenti legali: solo italiano e inglese
        return _pagina(request, f"privacy_{'it' if lingua == 'it' else 'en'}.html", **ponte.info_legali(lingua))

    async def termini(request: web.Request) -> web.Response:
        versione = "it" if request[CHIAVE_LINGUA] == "it" else "en"  # i documenti legali: solo italiano e inglese
        return _pagina(request, f"termini_{versione}.html", supporto=ponte.info_legali()["supporto"])

    def _solo_proprietario(request: web.Request):
        """Una risposta di rifiuto se chi chiede non è il proprietario del bot (controllo a ogni richiesta)."""
        utente_id = request.get(CHIAVE_UTENTE)
        if utente_id is None:
            return _vai("/accedi")
        if not ponte.e_proprietario(utente_id):
            return _errore(request, 403, "pw_err_accesso_negato", "pw_err_questa_pagina_e_solo_del_proprietario")
        return None

    async def pagina_codice(request: web.Request, sbagliato: bool = False) -> web.StreamResponse:
        """Il secondo codice (TOTP) prima di ogni pagina del proprietario."""
        return _pagina(
            request, "proprietario_codice.html", 403 if sbagliato else 200, sbagliato=sbagliato,
            configurato=ponte.codice_owner_configurato(), minuti=SECONDI_PROPRIETARIO // 60,
        )

    async def prova_codice(request: web.Request) -> web.StreamResponse:
        form, rifiuto = await _modulo_scrittura(request)
        if rifiuto is not None:
            return rifiuto
        if not await ponte.codice_owner_giusto(bot, str(form.get("codice", ""))[:10]):
            return await pagina_codice(request, sbagliato=True)
        adesso = time.monotonic()
        for vecchia in [s for s, fino in proprietario_aperto.items() if fino <= adesso]:
            del proprietario_aperto[vecchia]
        proprietario_aperto[regole.impronta(request[CHIAVE_TOKEN])] = adesso + SECONDI_PROPRIETARIO
        return _vai("/proprietario")

    async def pagina_proprietario(request: web.Request) -> web.StreamResponse:
        rifiuto = _solo_proprietario(request)
        if rifiuto is not None:
            return rifiuto
        licenza = None
        cercata = request.query.get("licenza", "")[:20]
        if cercata.isascii() and cercata.isdigit() and 0 < int(cercata) < 2**63:
            licenza = {"utente": cercata, **await ponte.applica_licenza_desktop("stato", int(cercata), request[CHIAVE_UTENTE])}
        return _pagina(request, "proprietario.html", stato=await ponte.stato_proprietario(bot), licenza=licenza,
                        esito=request.query.get("esito") if request.query.get("esito") in ("salvato", "non_valido") else None)

    async def storico_vpn_proprietario(request: web.Request) -> web.StreamResponse:
        """D65: i server che hanno lasciato passare una persona segnalata come VPN/proxy, con i nomi."""
        rifiuto = _solo_proprietario(request)
        if rifiuto is not None:
            return rifiuto
        utente = request.query.get("utente", "").strip()[:20]
        if not (utente.isascii() and utente.isdigit()) or int(utente) >= 2**63:
            return _errore(request, 400, "pw_err_id_non_valido", "pw_err_scrivi_l_id_discord_della_persona")
        voci = await ponte.storico_vpn_proprietario(bot, int(utente))
        ip = await ponte.ip_vpn_proprietario(bot, int(utente))  # D67: solo qui, solo al proprietario
        return _pagina(request, "proprietario_storico_vpn.html", utente=utente, voci=voci, ip=ip)

    async def salva_premium_proprietario(request: web.Request) -> web.StreamResponse:
        rifiuto = _solo_proprietario(request)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await _modulo_scrittura(request)
        if rifiuto is not None:
            return rifiuto
        if form.get("attivo") not in ("0", "1"):
            return _vai("/proprietario?esito=non_valido")
        try:
            await ponte.applica_premium_modulo(str(form.get("nome", ""))[:100], form["attivo"] == "1", request[CHIAVE_UTENTE])
        except ModuloNonCambiabile:
            return _vai("/proprietario?esito=non_valido")
        return _vai("/proprietario?esito=salvato")

    async def salva_ai_proprietario(request: web.Request) -> web.StreamResponse:
        rifiuto = _solo_proprietario(request)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await _modulo_scrittura(request)
        if rifiuto is not None:
            return rifiuto
        if form.get("attivo") not in ("0", "1"):
            return _vai("/proprietario?esito=non_valido")
        await ponte.applica_manutenzione_ai(form["attivo"] == "1", str(form.get("messaggio", ""))[:300], request[CHIAVE_UTENTE])
        return _vai("/proprietario?esito=salvato")

    async def salva_scelte_ai(request: web.Request) -> web.StreamResponse:
        """Modello, fascia, tipi di un fornitore e tetto: lo stesso punto di `/owner ai modello` (D16). Solo il proprietario."""
        rifiuto = _solo_proprietario(request)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await _modulo_scrittura(request)
        if rifiuto is not None:
            return rifiuto

        def testo(chiave: str, massimo: int) -> str | None:
            return str(form.get(chiave, "")).strip()[:massimo] or None

        tetto = testo("tetto_token", 5)
        if tetto is not None and not (tetto.isascii() and tetto.isdigit()):
            return _vai("/proprietario?esito=non_valido")
        ok = await ponte.applica_scelte_ai(
            request[CHIAVE_UTENTE], testo("fornitore", 40), testo("modello", 80), testo("fascia", 10), testo("tipi", 100),
            int(tetto) if tetto else None, form.get("togli_tetto") == "1",
        )
        return _vai("/proprietario?esito=" + ("salvato" if ok else "non_valido"))

    async def salva_musica_proprietario(request: web.Request) -> web.StreamResponse:
        """Fonti, parole vietate e paese delle ricerche musicali: lo stesso punto di `/owner-radio` (D16). Solo il proprietario."""
        rifiuto = _solo_proprietario(request)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await _modulo_scrittura(request)
        if rifiuto is not None:
            return rifiuto
        ok = await ponte.applica_musica_owner(
            request[CHIAVE_UTENTE], str(form.get("cosa", ""))[:10], str(form.get("valore", ""))[:60], str(form.get("extra", ""))[:12]
        )
        return _vai("/proprietario?esito=" + ("salvato" if ok else "non_valido"))

    async def salva_livello_funzione(request: web.Request) -> web.StreamResponse:
        """Il livello di abbonamento di una funzione: lo stesso punto di `/owner premium piano` (D16, D59). Solo il proprietario."""
        rifiuto = _solo_proprietario(request)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await _modulo_scrittura(request)
        if rifiuto is not None:
            return rifiuto
        try:
            await ponte.applica_livello_funzione(str(form.get("funzione", ""))[:60], str(form.get("livello", ""))[:20], request[CHIAVE_UTENTE])
        except LivelloNonValido:
            return _vai("/proprietario?esito=non_valido")
        return _vai("/proprietario?esito=salvato")

    async def salva_licenza_desktop(request: web.Request) -> web.StreamResponse:
        """Licenza di iYokai Desktop di una persona: lo stesso punto del comando `/owner desktop licenza` (D16)."""
        rifiuto = _solo_proprietario(request)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await _modulo_scrittura(request)
        if rifiuto is not None:
            return rifiuto
        utente = str(form.get("utente", "")).strip()[:20]
        numero = str(form.get("numero", "")).strip()[:3]
        if not (utente.isascii() and utente.isdigit()) or not 0 < int(utente) < 2**63 or (numero and not (numero.isascii() and numero.isdigit())):
            return _vai("/proprietario?esito=non_valido")
        try:
            await ponte.applica_licenza_desktop(
                str(form.get("azione", ""))[:20], int(utente), request[CHIAVE_UTENTE], str(form.get("motivo", "")).strip()[:200] or None,
                int(numero) if numero else None, str(form.get("piano", ""))[:20] or None,
            )
        except ErroreLicenza:
            return _vai("/proprietario?esito=non_valido")
        return _vai(f"/proprietario?esito=salvato&licenza={utente}")

    # -------------------------------------------------------------- wiki
    async def wiki(request: web.Request) -> web.Response:
        q = request.query.get("q", "").strip()[:100]
        comandi = ponte.comandi_del_bot(bot)
        if q:
            comandi = cerca(q, comandi, limite=MAX_RISULTATI_WIKI)
        return _pagina(request, "wiki.html", comandi=comandi, q=q)

    async def wiki_comando(request: web.Request) -> web.Response:
        percorso = request.match_info["percorso"].strip("/").replace("/", " ")
        for comando in ponte.comandi_del_bot(bot):
            if comando.percorso == percorso:
                return _pagina(request, "comando.html", c=comando)
        return _errore(request, 404, "pw_err_comando_non_trovato", "pw_err_questo_comando_non_esiste_piu")

    app = web.Application(middlewares=[sicurezza, sessione, lingua_pannello, controllo_rotta], client_max_size=DIMENSIONE_MASSIMA_RICHIESTA)
    app.router.add_get("/static/pannello.css", stile)
    app.router.add_get(r"/static/{nome:discord-sdk\.js|radio\.js|verifica\.js|ticket_live\.js|app\.js|icona-(?:180|192|512)\.png}", file_statico)
    pagina_radio = web_panel_attivita.registra_rotte(
        app, ambiente=ambiente, client_id=client_id, flusso=radio_flusso
    )
    app.router.add_get(r"/allegato/{token:[0-9a-z.]{1,120}}", scarica_allegato)
    app.router.add_get("/", home)
    app.router.add_get("/accedi", accedi)
    app.router.add_get("/callback", callback)
    app.router.add_post("/esci", esci)
    app.router.add_post("/lingua", scegli_lingua)
    app.router.add_get(r"/server/{guild_id:\d{1,20}}", pagina_server)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/modulo", salva_modulo)
    app.router.add_get(r"/server/{guild_id:\d{1,20}}/modulo/{nome:[a-z0-9_]{1,60}}", pagina_modulo)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/modulo/{nome:[a-z0-9_]{1,60}}", salva_impostazione)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/ruolo", salva_ruolo)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/lingua", salva_lingua)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/permessi", salva_permessi)
    app.router.add_get(r"/server/{guild_id:\d{1,20}}/panoramica", pagina_panoramica)
    app.router.add_get(r"/server/{guild_id:\d{1,20}}/accesso", pagina_accesso)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/accesso", salva_accesso)
    app.router.add_get(r"/server/{guild_id:\d{1,20}}/storico", pagina_storico)
    app.router.add_get(r"/server/{guild_id:\d{1,20}}/premium", pagina_premium)
    app.router.add_get(r"/server/{guild_id:\d{1,20}}/marchio", pagina_marchio)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/marchio", salva_marchio)
    app.router.add_get(r"/server/{guild_id:\d{1,20}}/aspetto", pagina_aspetto)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/aspetto", salva_aspetto)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/aspetto/immagine", carica_immagine)
    app.router.add_get("/miei-dati", pagina_dati)
    app.router.add_post("/miei-dati", azione_dati)
    app.router.add_get(r"/verifica/{token:[0-9a-f\-]{1,200}}", pagina_verifica)
    app.router.add_post(r"/verifica/{token:[0-9a-f\-]{1,200}}", conferma_verifica)
    app.router.add_get(r"/server/{guild_id:\d{1,20}}/ai", pagina_ai)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/ai", salva_ai)
    app.router.add_get("/privacy", privacy)
    app.router.add_get("/termini", termini)
    app.router.add_get(PAGINA_CODICE, pagina_codice)
    app.router.add_post(PAGINA_CODICE, prova_codice)
    app.router.add_get("/proprietario", pagina_proprietario)
    app.router.add_get("/proprietario/storico-vpn", storico_vpn_proprietario)
    app.router.add_post("/proprietario/premium", salva_premium_proprietario)
    app.router.add_post("/proprietario/ai", salva_ai_proprietario)
    app.router.add_post("/proprietario/desktop-licenza", salva_licenza_desktop)
    app.router.add_post("/proprietario/livello", salva_livello_funzione)
    app.router.add_post("/proprietario/musica", salva_musica_proprietario)
    app.router.add_post("/proprietario/ai-modello", salva_scelte_ai)
    app.router.add_get("/wiki", wiki)
    app.router.add_get(r"/wiki/{percorso:[a-z0-9_\-/]{1,120}}", wiki_comando)
    web_panel_editor.registra_rotte(app, pagina=_pagina, server=_server, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE)
    web_panel_editor_immagini.registra_rotte(
        app, pagina=_pagina, server=_server, scrittura=_modulo_scrittura, caricamento=_modulo_caricamento, chiave_utente=CHIAVE_UTENTE,
    )
    from core import rilasci as rilasci_desktop  # i rilasci di iYokai Desktop (AG, D163)
    from core.config import config as config_rilasci

    archivio_rilasci = archivio_rilasci or rilasci_desktop.Archivio(pathlib.Path("data/rilasci"), config_rilasci.RILASCI_CHIAVE_PUBBLICA)
    web_panel_rilasci.registra_rotte(app, ip=_ip, archivio=archivio_rilasci)
    desktop_api.registra_rotte(app, bot=bot, ip=_ip, url_pannello=url_pubblico.rstrip("/"), ponte=ponte, archivio_rilasci=archivio_rilasci, chiave_impronta=chiave)
    web_panel_hub.registra_rotte(
        app, pagina=_pagina, errore=_errore, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE,
        url_pannello=url_pubblico.rstrip("/"),
    )
    web_panel_nsfw_eta.registra_rotte(
        app, pagina=_pagina, errore=_errore, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE, ip=_ip,
        imposta_ritorno=lambda risposta, percorso: _cookie(risposta, cookie_ritorno, percorso, regole.DURATA_STATE_SECONDI),
        server_gestibili=lambda utente: ponte.server_gestibili(bot, utente),
    )
    web_panel_clip.registra_rotte(
        app, bot=bot, pagina=_pagina, errore=_errore, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE, ip=_ip,
    )
    web_panel_inviti.registra_rotte(
        app, bot=bot, pagina=_pagina, errore=_errore, server=_server, scrittura=_modulo_scrittura, ip=_ip,
        chiave_utente=CHIAVE_UTENTE,
    )
    web_panel_ai.registra_rotte(
        app, bot=bot, pagina=_pagina, errore=_errore, server=_server, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE,
    )
    web_panel_backup.registra_rotte(
        app, bot=bot, pagina=_pagina, errore=_errore, server=_server, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE,
    )
    web_panel_risposte.registra_rotte(
        app, bot=bot, pagina=_pagina, server=_server, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE,
    )
    web_panel_menu_ruoli.registra_rotte(
        app, bot=bot, pagina=_pagina, server=_server, scrittura=_modulo_scrittura, caricamento=_modulo_caricamento,
        chiave_utente=CHIAVE_UTENTE,
    )
    web_panel_tag.registra_rotte(
        app, bot=bot, pagina=_pagina, server=_server, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE,
    )
    web_panel_log.registra_rotte(
        app, bot=bot, pagina=_pagina, server=_server, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE,
    )
    web_panel_alias.registra_rotte(
        app, bot=bot, pagina=_pagina, server=_server, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE,
    )
    web_panel_sicurezza.registra_rotte(
        app, bot=bot, pagina=_pagina, server=_server, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE,
    )
    web_panel_politica.registra_rotte(
        app, bot=bot, pagina=_pagina, server=_server, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE,
    )
    web_panel_automod.registra_rotte(
        app, pagina=_pagina, server=_server, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE,
    )
    web_panel_moderazione.registra_rotte(
        app, pagina=_pagina, server=_server, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE,
    )
    web_panel_negozio.registra_rotte(
        app, pagina=_pagina, server=_server, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE,
    )
    web_panel_altre.registra_rotte(
        app, pagina=_pagina, server=_server, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE,
    )
    web_panel_strumenti.registra_rotte(
        app, pagina=_pagina, server=_server, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE,
    )
    web_panel_ticket_impostazioni.registra_rotte(
        app, pagina=_pagina, server=_server, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE,
    )
    web_panel_ticket_drive.registra_rotte(
        app, bot=bot, errore=_errore, server=_server, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE, chiave_token=CHIAVE_TOKEN,
    )
    web_panel_ticket_pannelli.registra_rotte(
        app, pagina=_pagina, server=_server, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE,
    )
    web_panel_ticket.registra_rotte(
        app, bot=bot, pagina=_pagina, errore=_errore, server=_server, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE,
    )
    web_panel_ticket_trascrizioni.registra_rotte(
        app, pagina=_pagina, errore=_errore, server=_server, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE,
        chiave_intestazioni=CHIAVE_DOWNLOAD,
    )
    web_panel_archivio_casi.registra_rotte(
        app, errore=_errore, server=_server, chiave_utente=CHIAVE_UTENTE, chiave_intestazioni=CHIAVE_DOWNLOAD,
    )
    web_panel_join.registra_rotte(
        app, bot=bot, pagina=_pagina, errore=_errore, server=_server, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE,
        ip=_ip, client_id=client_id, restore_redirect_uri=restore_redirect_uri, chiave_firma=chiave_ripristino,
        imposta_ritorno=lambda risposta, percorso: _cookie(risposta, cookie_ritorno, percorso, regole.DURATA_STATE_SECONDI),
        puo_gestire=web_panel_backup.puo_gestire_backup, proxy_fidati=proxy_fidati,
    )
    web_panel_raccolta.registra_rotte(
        app, pagina=_pagina, errore=_errore, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE, ip=_ip,
        e_proprietario=lambda utente: ponte.e_proprietario(utente),
    )
    web_panel_ruoli_collegati.registra_rotte(
        app, bot=bot, pagina=_pagina, errore=_errore, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE, ip=_ip,
        client_id=client_id, client_secret=client_secret, url_pubblico=url_pubblico,
    )
    web_panel_pagine.registra_rotte(
        app, bot=bot, pagina=_pagina, errore=_errore, server=_server, scrittura=_modulo_scrittura,
        chiave_utente=CHIAVE_UTENTE, ip=_ip,
    )
    web_panel_patreon.registra_rotte(
        app, pagina=_pagina, errore=_errore, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE, chiave_token=CHIAVE_TOKEN,
    )
    web_panel_tornei.registra_rotte(app, pagina=_pagina, errore=_errore, server=_server, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE, bot=bot)
    web_panel_app.registra_rotte(
        app, bot=bot, pagina=_pagina, errore=_errore, scrittura=_modulo_scrittura, chiave_utente=CHIAVE_UTENTE, ip=_ip,
        impronta_sessione=lambda request: regole.impronta(request[CHIAVE_TOKEN]), script_sw=file_radio["sw.js"][0],
    )
    web_panel_istantanee.registra_rotte(app, bot=bot, ponte=ponte, pagina=_pagina, errore=_errore, chiave_utente=CHIAVE_UTENTE)
    web_panel_tela.registra_rotte(app, bot=bot, pagina=_pagina, errore=_errore, ip=_ip)
    if giro_ruoli_collegati:  # ALR-049: ogni 12 ore aggiorna i ruoli collegati Twitch; si ferma con il sito
        async def _giro_ruoli_collegati(app_: web.Application):
            compito = asyncio.create_task(ruoli_collegati_giro.ciclo())
            yield
            compito.cancel()
            await asyncio.gather(compito, return_exceptions=True)

        app.cleanup_ctx.append(_giro_ruoli_collegati)
    return app


async def start_server(app: web.Application, host: str, port: int) -> web.AppRunner:
    """Avvia il pannello; il chiamante (main.py) lo ferma con runner.cleanup()."""
    runner = await server_protetto.avvia(app, host, port, access_log_class=RedactedAccessLogger)
    logger.info("Pannello web in ascolto su %s:%d", host, port)
    return runner
