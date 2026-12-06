"""
core/desktop_api.py
===================
L'interfaccia che iYokai Desktop chiama (SPEC D.1, D.5-D.10): `Authorization: Bearer <token del dispositivo>` (il
token è del programma e si conserva solo come impronta), limite di richieste per token e per indirizzo, corpo al
massimo di 8 KB. Ogni rotta dichiara l'ambito che serve (`base`, `staff`) e le uniche rotte senza token sono quelle
dell'accoppiamento con codice breve. Ciò che il programma vede passa dai permessi veri della persona nel server.
Funzioni coperte: SPEC D.1, D.5-D.10, D.14 (#108)
Dipende da: core/desktop_logic.py, core/desktop_comandi.py, core/desktop_staff.py, core/desktop_dispositivi.py, core/repositories/desktop_repo.py, core/panel_bridge.py
"""

from __future__ import annotations

import asyncio
import json
import time
from datetime import datetime, timezone

import discord
from aiohttp import web

from core import desktop_comandi
from core import desktop_logic as logica
from core import desktop_staff as staff
from core import hub_streamer_servizio as hub_streamer
from core.desktop_dispositivi import avvisa_nuovo_dispositivo
from core.desktop_eventi import vede_il_canale
from core.ai_testi_logic import LINGUE
from core.bounded_cache import BoundedCache
from core.config import config
from core.i18n import lingua_risposta, normalizza_lingua
from core.repositories.desktop_repo import desktop_repo
from core.repositories.main_radio_repo import main_radio_repo
from core.repositories.user_app_repo import user_app_repo
from core.user_app_ai import chiedi_ai_app
from core.user_app_messaggi import MAX_TESTO_AI, istruzioni_ai
from core.web_panel_attivita import stato_radio
from core.web_panel_logic import LimiteFrequenza

MAX_CORPO = 8192
MAX_ATTESA = 20
MAX_EVENTI = 100
MAX_ACCOPPIAMENTI_APERTI = 500
DURATA_CACHE_COMANDI = 30  # secondi: l'indice per persona, server, canale e lingua
DURATA_CACHE_WIKI = 300
VERSIONE_API = 2
CHIAVE_UTENTE = web.RequestKey("desktop_utente", int)
CHIAVE_DISPOSITIVO = web.RequestKey("desktop_dispositivo", int)
CHIAVE_AMBITI = web.RequestKey("desktop_ambiti", tuple)


def _json(dati, stato: int = 200) -> web.Response:
    return web.json_response(dati, status=stato, dumps=lambda d: json.dumps(d, ensure_ascii=False))


def _errore(stato: int, codice: str) -> web.Response:
    return _json({"errore": codice}, stato)


def _intero(testo: str | None, predefinito: int, minimo: int, massimo: int) -> int:
    try:
        return max(minimo, min(massimo, int(testo))) if testo is not None else predefinito
    except ValueError:
        return predefinito


async def _corpo_json(request: web.Request) -> dict | None:
    """Il JSON della richiesta (oggetto), o None se troppo grande o storto."""
    if request.content_length is not None and request.content_length > MAX_CORPO:
        return None
    grezzo = await request.content.read(MAX_CORPO + 1)
    if len(grezzo) > MAX_CORPO:
        return None
    try:
        dati = json.loads(grezzo or b"{}")
    except ValueError:
        return None
    return dati if isinstance(dati, dict) else None


def registra_rotte(app: web.Application, *, bot, ip, url_pannello: str, ponte, attesa_passo: float = 2.0, ora=time.monotonic) -> None:
    """`ip(request)`: l'aiuto di `build_app`. `ponte`: `core/panel_bridge.py`. `attesa_passo`: pausa tra due letture."""
    limite_token = LimiteFrequenza(60, 60)
    limite_304 = LimiteFrequenza(300, 60)  # il riepilogo non cambiato costa poco: non conta come una richiesta vera
    limite_errori = LimiteFrequenza(10, 60)  # richieste con token o id sbagliato, per indirizzo
    limite_ai = LimiteFrequenza(10, 60)
    limite_staff = LimiteFrequenza(20, 60)
    limite_accoppia = LimiteFrequenza(10, 600)  # nuovi codici, per indirizzo
    limite_streamer = LimiteFrequenza(30, 60)  # hub degli streamer (D158): per persona
    limite_cerca = LimiteFrequenza(1, 2)  # la ricerca: una ogni 2 secondi per persona
    limite_ritiro = LimiteFrequenza(30, 60)  # letture dell'esito, per indirizzo
    limite_comandi = LimiteFrequenza(20, 60)  # indice dei comandi e wiki: costano (permessi di ogni comando), per persona
    cache_comandi: BoundedCache = BoundedCache(max_size=200)

    def protetta(gestore, ambito: str = logica.AMBITO_BASE, *, conta_limite: bool = True):
        """
        La rotta con il token del dispositivo. `ambito`: quello che serve (il token deve averlo). `conta_limite=False`:
        il gestore consuma il limite da sé (solo il riepilogo, che può rispondere 304 senza contarlo).
        """
        assert ambito in logica.AMBITI  # errore di chi scrive la rotta, non di chi la usa

        async def avvolto(request: web.Request) -> web.StreamResponse:
            indirizzo = ip(request)
            token = logica.token_dall_intestazione(request.headers.get("Authorization"))
            riga = await desktop_repo.token_valido(logica.impronta(token)) if token else None
            if riga is None:
                if not limite_errori.consenti(indirizzo):
                    return _errore(429, "troppe_richieste")
                return _errore(401, "token_non_valido")
            utente = riga["user_id"]
            if not any(g.get_member(utente) is not None for g in bot.guilds):
                # La persona non è più in nessun server con il bot (uscita, espulsa, bannata): il token non serve più.
                await desktop_repo.revoca_token(utente)
                return _errore(401, "token_revocato")
            if conta_limite and not limite_token.consenti(str(utente)):
                return _errore(429, "troppe_richieste")
            if ambito not in riga["ambiti"]:
                return _errore(403, "ambito_mancante")
            request[CHIAVE_UTENTE] = utente
            request[CHIAVE_DISPOSITIVO] = riga["id"]
            request[CHIAVE_AMBITI] = tuple(riga["ambiti"])
            return await gestore(request)

        avvolto.ambito = ambito
        return avvolto

    def pubblica(gestore):
        """Rotta senza token: solo l'accoppiamento. Ha i suoi limiti per indirizzo."""
        gestore.ambito = None
        return gestore

    def _membro_in(guild: discord.Guild, utente: int):
        return guild.get_member(utente)

    def _visibile(utente: int, riga) -> bool:
        """Un evento si mostra solo se la persona è ancora nel server e vede ancora il canale."""
        if riga["guild_id"] is None:
            return True
        guild = bot.get_guild(riga["guild_id"])
        membro = _membro_in(guild, utente) if guild else None
        if membro is None:
            return False
        canale = guild.get_channel_or_thread(riga["channel_id"]) if riga["channel_id"] else None
        return canale is None or vede_il_canale(canale, membro)

    def _evento(riga) -> dict:
        link = logica.link_messaggio(riga["guild_id"], riga["channel_id"], riga["message_id"]) if riga["message_id"] else None
        return {
            "id": riga["id"], "tipo": riga["tipo"], "autore": riga["autore_nome"], "canale": riga["canale_nome"],
            "testo": riga["testo"], "link": link, "quando": riga["created_at"].isoformat(),
        }

    # ------------------------------------------------------------ io, server
    async def io(request: web.Request) -> web.Response:
        utente = request[CHIAVE_UTENTE]
        pref = await desktop_repo.preferenze(utente)
        return _json({
            "utente": str(utente), "avvisi": pref.menzioni, "parole": list(pref.parole), "api": VERSIONE_API,
            "ambiti": list(request[CHIAVE_AMBITI]),
        })

    async def _elenco_server(utente: int) -> list[dict]:
        gestibili = {g.id for g in await ponte.server_gestibili(bot, utente)}
        elenco = []
        for guild in sorted(bot.guilds, key=lambda g: g.name.lower()):
            if _membro_in(guild, utente) is None:
                continue
            elenco.append({
                "id": str(guild.id), "nome": guild.name, "icona": guild.icon.url if guild.icon else None,
                "iyokai": True, "staff": guild.id in gestibili,
                "pannello": f"{url_pannello}/server/{guild.id}" if guild.id in gestibili and url_pannello else None,
            })
        return elenco

    async def server(request: web.Request) -> web.Response:
        return _json({"server": await _elenco_server(request[CHIAVE_UTENTE])})

    async def riepilogo(request: web.Request) -> web.Response:
        """
        Tutto ciò che serve a una finestra in una chiamata sola. Con `If-None-Match` uguale all'ETag risponde 304 senza
        corpo e senza consumare il limite di richieste del token (ha un tetto più largo a parte).
        """
        utente = request[CHIAVE_UTENTE]
        pref = await desktop_repo.preferenze(utente)
        dati = {
            "api": VERSIONE_API, "utente": str(utente), "avvisi": pref.menzioni, "parole": len(pref.parole),
            "ultimo_evento": await desktop_repo.ultimo_evento_id(utente), "server": await _elenco_server(utente),
            "dispositivi": len(await desktop_repo.dispositivi(utente)), "ambiti": list(request[CHIAVE_AMBITI]),
        }
        etag = logica.etag_di(dati)
        intestazioni = {"ETag": etag, "Cache-Control": "private, no-cache"}
        invariato = logica.etag_coincide(request.headers.get("If-None-Match"), etag)
        if not (limite_304 if invariato else limite_token).consenti(str(utente)):
            return _errore(429, "troppe_richieste")
        if invariato:
            return web.Response(status=304, headers=intestazioni)
        return web.json_response(dati, headers=intestazioni, dumps=lambda d: json.dumps(d, ensure_ascii=False))

    # ------------------------------------------------------------ eventi
    async def eventi(request: web.Request) -> web.Response:
        utente = request[CHIAVE_UTENTE]
        dopo = _intero(request.query.get("dopo"), 0, 0, 2**62)
        limite = _intero(request.query.get("limite"), 50, 1, MAX_EVENTI)
        tipo = request.query.get("tipo")
        if tipo is not None and tipo not in logica.TIPI_EVENTO:
            return _errore(400, "tipo_non_valido")
        attesa = _intero(request.query.get("attesa"), 0, 0, MAX_ATTESA)
        fine = ora() + attesa
        while True:
            righe = [r for r in await desktop_repo.eventi(utente, dopo, tipo, limite) if _visibile(utente, r)]
            if righe or ora() >= fine:
                return _json({"eventi": [_evento(r) for r in righe]})
            await asyncio.sleep(attesa_passo)

    # ------------------------------------------------------------ storico, risposte, traduzione
    async def storico(request: web.Request) -> web.Response:
        utente = request[CHIAVE_UTENTE]
        comandi = await user_app_repo.storico(utente, 50)
        azioni = await desktop_repo.azioni_utente(utente, 25)
        return _json({
            "comandi": [{"comando": r["comando"], "quando": r["used_at"].isoformat()} for r in comandi],
            "azioni": [_azione(r) for r in azioni],
        })

    def _azione(r) -> dict:
        return {"server": str(r["guild_id"]), "azione": r["azione"], "dettaglio": r["dettaglio"], "esito": r["esito"],
                "quando": r["created_at"].isoformat()}

    async def risposte(request: web.Request) -> web.Response:
        righe = await user_app_repo.risposte(request[CHIAVE_UTENTE])
        return _json({"risposte": [{"nome": r["nome"], "testo": r["testo"]} for r in righe]})

    async def traduci(request: web.Request) -> web.Response:
        utente = request[CHIAVE_UTENTE]
        dati = await _corpo_json(request)
        if dati is None:
            return _errore(413, "corpo_non_valido")
        testo, lingua = str(dati.get("testo", "")).strip(), str(dati.get("lingua", "it"))
        if not testo or len(testo) > MAX_TESTO_AI or lingua not in LINGUE:
            return _errore(400, "dati_non_validi")
        if not limite_ai.consenti(str(utente)):
            return _errore(429, "troppe_richieste")
        risposta, motivo = await chiedi_ai_app(utente, "traduci", "traduzione", testo, istruzioni_ai("traduci", lingua), lingua)
        if risposta is None:
            return _json({"errore": "ai_non_disponibile", "motivo": motivo}, 503)
        return _json({"testo": risposta})

    # ------------------------------------------------------------ staff
    async def staff_azioni(request: web.Request) -> web.Response:
        try:
            guild_id = int(request.query.get("server", ""))
        except ValueError:
            return _errore(400, "dati_non_validi")
        if await ponte.server_gestibile(bot, guild_id, request[CHIAVE_UTENTE]) is None:
            return _errore(403, staff.NESSUN_PERMESSO)
        return _json({"azioni": [_azione(r) for r in await desktop_repo.azioni_server(guild_id, 25)]})

    async def staff_azione(request: web.Request) -> web.Response:
        utente = request[CHIAVE_UTENTE]
        dati = await _corpo_json(request)
        if dati is None:
            return _errore(413, "corpo_non_valido")
        if not limite_staff.consenti(str(utente)):
            return _errore(429, "troppe_richieste")
        esito = await staff.esegui(bot, utente, dati.get("server"), dati.get("azione"), dati)
        return _json({"esito": esito}, 200 if esito == staff.OK else 403 if esito == staff.NESSUN_PERMESSO else 400)

    # ------------------------------------------------------------ dispositivi
    async def dispositivi(request: web.Request) -> web.Response:
        righe = await desktop_repo.dispositivi(request[CHIAVE_UTENTE])
        return _json({"dispositivi": [{
            "id": r["id"], "nome": r["nome"], "ambiti": list(r["ambiti"]), "creato": r["created_at"].isoformat(),
            "ultimo_uso": r["last_used_at"].isoformat() if r["last_used_at"] else None,
            "scade": r["scade_il"].isoformat(), "questo": r["id"] == request[CHIAVE_DISPOSITIVO],
        } for r in righe]})

    async def revoca_dispositivo(request: web.Request) -> web.Response:
        try:
            numero = int(request.match_info["id"])
        except ValueError:
            return _errore(400, "dati_non_validi")
        if not await desktop_repo.revoca_dispositivo(request[CHIAVE_UTENTE], numero):
            return _errore(404, "dispositivo_sconosciuto")
        return _json({"esito": "ok"})

    # ------------------------------------------------------------ accoppiamento (senza token)
    async def accoppia(request: web.Request) -> web.Response:
        """Il programma crea il suo token, manda solo l'impronta e ottiene il codice breve da scrivere nell'app."""
        if not limite_accoppia.consenti(ip(request)):
            return _errore(429, "troppe_richieste")
        dati = await _corpo_json(request)
        if dati is None:
            return _errore(413, "corpo_non_valido")
        impronta = dati.get("impronta")
        nome = logica.nome_dispositivo(dati.get("nome", logica.NOME_PREDEFINITO))
        if not logica.impronta_ben_formata(impronta) or nome is None:
            return _errore(400, "dati_non_validi")
        if await desktop_repo.accoppiamenti_aperti() >= MAX_ACCOPPIAMENTI_APERTI:
            return _errore(503, "troppi_accoppiamenti")
        for _ in range(5):  # un codice uguale a uno ancora valido è quasi impossibile: si riprova
            codice, id_ = logica.nuovo_codice_accoppiamento(), logica.nuovo_id_accoppiamento()
            if await desktop_repo.crea_accoppiamento(id_, logica.impronta_codice(codice.replace("-", "")), impronta, nome):
                return _json({"id": id_, "codice": codice, "scade_tra": logica.ACCOPPIAMENTO_MINUTI * 60})
        return _errore(503, "troppi_accoppiamenti")

    async def ritira_accoppiamento(request: web.Request) -> web.Response:
        """Il programma chiede se la persona ha scritto il codice (attesa breve). L'esito si legge una volta sola."""
        indirizzo = ip(request)
        if not limite_ritiro.consenti(indirizzo):
            return _errore(429, "troppe_richieste")
        id_ = request.match_info["id"]
        fine = ora() + _intero(request.query.get("attesa"), 0, 0, MAX_ATTESA)
        while True:
            riga = await desktop_repo.ritira_accoppiamento(id_)
            if riga is not None:
                await avvisa_nuovo_dispositivo(bot, riga["user_id"], riga["nome"])
                return _json({"stato": "collegato", "nome": riga["nome"]})
            stato = await desktop_repo.stato_accoppiamento(id_)
            if stato is None or stato["scaduto"]:
                if not limite_errori.consenti(indirizzo):
                    return _errore(429, "troppe_richieste")
                return _errore(410 if stato else 404, "accoppiamento_scaduto" if stato else "accoppiamento_sconosciuto")
            if ora() >= fine:
                return _json({"stato": "in_attesa"})
            await asyncio.sleep(attesa_passo)

    # ------------------------------------------------------------ hub degli streamer (D158)
    def _esito_hub(dati) -> web.Response:
        if dati is None:
            return _errore(503, "piattaforma_non_disponibile")
        if "errore" in dati:
            return _errore(400, dati["errore"])
        return _json(dati)

    def _consenti_hub(request: web.Request) -> web.Response | None:
        return None if limite_streamer.consenti(str(request[CHIAVE_UTENTE])) else _errore(429, "troppe_richieste")

    async def streamer(request: web.Request) -> web.Response:
        if (rifiuto := _consenti_hub(request)) is not None:
            return rifiuto
        piattaforma = request.query.get("piattaforma", "twitch")
        return _esito_hub(await hub_streamer.elenco(
            piattaforma, request.query.get("categoria", ""), _intero(request.query.get("pagina"), 1, 1, 5)
        ))

    async def streamer_categorie(request: web.Request) -> web.Response:
        if (rifiuto := _consenti_hub(request)) is not None:
            return rifiuto
        return _esito_hub(await hub_streamer.categorie(request.query.get("piattaforma", "twitch")))

    async def streamer_cerca(request: web.Request) -> web.Response:
        if not limite_cerca.consenti(str(request[CHIAVE_UTENTE])):
            return _errore(429, "troppe_richieste")
        return _esito_hub(await hub_streamer.cerca(request.query.get("q", "")))

    async def streamer_preferiti(request: web.Request) -> web.Response:
        if (rifiuto := _consenti_hub(request)) is not None:
            return rifiuto
        utente = request[CHIAVE_UTENTE]
        if request.method == "GET":
            return _json(await hub_streamer.preferiti(utente))
        dati = await _corpo_json(request)
        if dati is None:
            return _errore(413, "corpo_non_valido")
        piattaforma, canale = str(dati.get("piattaforma", "")), str(dati.get("canale", ""))
        if request.method == "POST":
            esito = await hub_streamer.aggiungi_preferito(utente, piattaforma, canale)
            if esito in ("ok", "gia"):
                return _json({"esito": esito})
            return _errore(409 if esito == "pieno" else 400, "preferiti_pieni" if esito == "pieno" else "dati_non_validi")
        if not await hub_streamer.togli_preferito(utente, piattaforma, canale):
            return _errore(404, "preferito_sconosciuto")
        return _json({"esito": "ok"})

    async def streamer_guarda(request: web.Request) -> web.Response:
        if (rifiuto := _consenti_hub(request)) is not None:
            return rifiuto
        dati = hub_streamer.guarda(request.query.get("piattaforma", ""), request.query.get("canale", ""), url_pannello)
        return _json(dati) if dati else _errore(400, "dati_non_validi")

    # ------------------------------------------------------------ indice dei comandi e wiki
    async def _lingua(request: web.Request, utente: int) -> str:
        scelta = normalizza_lingua(request.query.get("lingua")) if request.query.get("lingua") else None
        return scelta or await lingua_risposta(None, utente)

    async def _con_cache(request: web.Request, chiave: tuple, durata: int, calcola) -> web.Response:
        """Risposta con ETag; `calcola()` solo se la cache (breve) è scaduta. Con `If-None-Match` uguale: 304."""
        voce = cache_comandi.get(chiave)
        if voce is None or voce[2] <= ora():
            dati = await calcola()
            voce = (dati, logica.etag_di(dati), ora() + durata)
            cache_comandi.set(chiave, voce)
        dati, etag, _ = voce
        intestazioni = {"ETag": etag, "Cache-Control": "private, no-cache"}
        if logica.etag_coincide(request.headers.get("If-None-Match"), etag):
            return web.Response(status=304, headers=intestazioni)
        return web.json_response(dati, headers=intestazioni, dumps=lambda d: json.dumps(d, ensure_ascii=False))

    async def comandi(request: web.Request) -> web.Response:
        utente = request[CHIAVE_UTENTE]
        if not limite_comandi.consenti(str(utente)):
            return _errore(429, "troppe_richieste")
        try:
            guild = bot.get_guild(int(request.query.get("server", "")))
            canale_id = int(request.query["canale"]) if request.query.get("canale") else None
        except ValueError:
            return _errore(400, "dati_non_validi")
        membro = _membro_in(guild, utente) if guild else None
        if membro is None:
            return _errore(404, "server_sconosciuto")  # uguale per «non esiste» e «non ci sei»
        canale = None
        if canale_id is not None:
            canale = guild.get_channel_or_thread(canale_id)
            if canale is None or not vede_il_canale(canale, membro):
                return _errore(404, "canale_sconosciuto")
        lingua = await _lingua(request, utente)
        e_owner = bool(ponte.e_proprietario(utente))
        return await _con_cache(
            request, ("c", guild.id, utente, canale_id, lingua, e_owner), DURATA_CACHE_COMANDI,
            lambda: desktop_comandi.elenco(bot, guild, membro, canale, lingua, e_owner=e_owner, wiki_base=config.WIKI_BASE_URL),
        )

    async def wiki(request: web.Request) -> web.Response:
        utente = request[CHIAVE_UTENTE]
        if not limite_comandi.consenti(str(utente)):
            return _errore(429, "troppe_richieste")
        lingua = await _lingua(request, utente)

        async def calcola():
            return desktop_comandi.wiki(bot, lingua, url_pannello)

        return await _con_cache(request, ("w", lingua), DURATA_CACHE_WIKI, calcola)

    # ------------------------------------------------------------ radio (pubblica)
    async def radio(request: web.Request) -> web.Response:
        tracce, stato = await main_radio_repo.list_tracks(), await main_radio_repo.get_state()
        return _json(stato_radio(tracce, stato, datetime.now(timezone.utc)))

    app.router.add_post("/api/desktop/accoppia", pubblica(accoppia))
    app.router.add_get("/api/desktop/accoppia/{id}", pubblica(ritira_accoppiamento))
    app.router.add_get("/api/desktop/io", protetta(io))
    app.router.add_get("/api/desktop/riepilogo", protetta(riepilogo, conta_limite=False))
    app.router.add_get("/api/desktop/dispositivi", protetta(dispositivi))
    app.router.add_delete("/api/desktop/dispositivi/{id}", protetta(revoca_dispositivo))
    app.router.add_get("/api/desktop/server", protetta(server))
    app.router.add_get("/api/desktop/eventi", protetta(eventi))
    app.router.add_get("/api/desktop/storico", protetta(storico))
    app.router.add_get("/api/desktop/risposte", protetta(risposte))
    app.router.add_post("/api/desktop/traduci", protetta(traduci))
    app.router.add_get("/api/desktop/staff/azioni", protetta(staff_azioni, logica.AMBITO_STAFF))
    app.router.add_post("/api/desktop/staff/azione", protetta(staff_azione, logica.AMBITO_STAFF))
    app.router.add_get("/api/desktop/radio", protetta(radio))
    app.router.add_get("/api/desktop/comandi", protetta(comandi))
    app.router.add_get("/api/desktop/wiki", protetta(wiki))
    app.router.add_get("/api/desktop/streamer", protetta(streamer))
    app.router.add_get("/api/desktop/streamer/categorie", protetta(streamer_categorie))
    app.router.add_get("/api/desktop/streamer/cerca", protetta(streamer_cerca))
    app.router.add_get("/api/desktop/streamer/preferiti", protetta(streamer_preferiti))
    app.router.add_post("/api/desktop/streamer/preferiti", protetta(streamer_preferiti))
    app.router.add_delete("/api/desktop/streamer/preferiti", protetta(streamer_preferiti))
    app.router.add_get("/api/desktop/streamer/guarda", protetta(streamer_guarda))
