"""
core/app/desktop_api.py
=======================
L'interfaccia che iYokai Desktop chiama (SPEC D.1, D.5-D.10): `Authorization: Bearer <token del dispositivo>` (il
token è del programma e si conserva solo come impronta), limite di richieste per token e per indirizzo, corpo al
massimo di 8 KB. Ogni rotta dichiara l'ambito che serve (`base`, `staff`) e le uniche rotte senza token sono quelle
dell'accoppiamento con codice breve. Ciò che il programma vede passa dai permessi veri della persona nel server.
Funzioni coperte: SPEC D.1, D.5-D.10, D.14, D.15 (#108)
Le rotte di iYokai AC (D164, `/api/ac/…`) stanno in core/anticheat/iyokai_ac_api.py.
Le clip (D159, `/api/desktop/clip…`) passano da core/app/clip_servizio.py e core/app/clip_connettori.py.
Dipende da: core/app/desktop_logic.py, core/app/desktop_comandi.py, core/app/desktop_staff.py, core/app/desktop_dispositivi.py, core/repositories/desktop_repo.py, core/web/panel_bridge.py
"""

from __future__ import annotations

import asyncio
import json
import shutil
import tempfile
import time
from datetime import datetime, timezone

import discord
from aiohttp import web

from core.json_sicuro import carica_json
from core import account_segnali, clip_bottone, clip_connettori, clip_esterna, clip_logic
from core import clip_servizio as clip
from core import desktop_clip, rilasci
from core import desktop_comandi
from core import desktop_logic as logica
from core import desktop_staff as staff
from core import hub_streamer_servizio as hub_streamer
from core.desktop_dispositivi import avvisa_nuovo_dispositivo
from core.desktop_eventi import vede_il_canale
from core.ai_testi_logic import LINGUE
from core.bounded_cache import BoundedCache
from core.config import config as config_bot
from core.i18n import lingua_risposta, normalizza_lingua
from core.repositories.clip_repo import clip_repo
from core.repositories.desktop_repo import desktop_repo
from core.repositories.main_radio_repo import main_radio_repo
from core.repositories.pannello_limiti_repo import LimitePersistente
from core.repositories.user_app_repo import user_app_repo
from core.user_app_ai import chiedi_ai_app
from core.user_app_messaggi import MAX_TESTO_AI, istruzioni_ai
from core.web_panel_attivita import stato_radio
from core.web_panel_logic import LimiteFrequenza, id_nel_percorso

MAX_CORPO = 8192
LIMITE_PRIMA_PER_TOKEN = 300  # al minuto, prima di ogni query: il riepilogo non cambiato ne fa molte (304)
LIMITE_PRIMA_PER_INDIRIZZO = 900  # più persone dietro lo stesso indirizzo
MAX_CARICAMENTI_INSIEME = 6  # clip in arrivo nello stesso momento, da tutte le persone: il disco temporaneo è uno solo
SPAZIO_DI_RISERVA = 512 * 1024 * 1024  # a disco quasi pieno non si accetta un file grande
MAX_ATTESA = 20
MAX_EVENTI = 100
MAX_ACCOPPIAMENTI_APERTI = 5000
DURATA_CACHE_COMANDI = 30  # secondi: l'indice per persona, server, canale e lingua
DURATA_CACHE_WIKI = 300
VERSIONE_API = 2
CHIAVE_UTENTE = web.RequestKey("desktop_utente", int)
CHIAVE_DISPOSITIVO = web.RequestKey("desktop_dispositivo", int)
CHIAVE_AMBITI = web.RequestKey("desktop_ambiti", tuple)
CHIAVE_PIATTAFORMA = web.RequestKey("desktop_piattaforma", str)


def _json(dati, stato: int = 200) -> web.Response:
    return web.json_response(dati, status=stato, dumps=lambda d: json.dumps(d, ensure_ascii=False))


def _errore(stato: int, codice: str) -> web.Response:
    return _json({"errore": codice}, stato)


def _android_vecchia(versione: str) -> bool:
    """Vero se `ANDROID_VERSIONE_MINIMA` è impostata e l'app è più vecchia (o non dice la versione): W7."""
    minima = rilasci.versione_tupla(config_bot.ANDROID_VERSIONE_MINIMA)
    if minima is None:
        return False
    sua = rilasci.versione_tupla(versione)
    return sua is None or sua < minima


def _intero_id(valore) -> int | None:
    """Un ID di Discord dal JSON (numero o testo di cifre), o None."""
    if isinstance(valore, bool) or not isinstance(valore, (int, str)):
        return None
    try:
        numero = int(valore)
    except ValueError:
        return None
    return numero if 0 < numero < 2**63 else None


def _intero(testo: str | None, predefinito: int, minimo: int, massimo: int) -> int:
    try:
        return max(minimo, min(massimo, int(testo))) if testo is not None else predefinito
    except ValueError:
        return predefinito


async def _corpo_json(request: web.Request) -> dict | None:
    """Il JSON della richiesta (oggetto), o None se troppo grande o storto."""
    if request.content_length is not None and request.content_length > MAX_CORPO:
        return None
    pezzi: list[bytes] = []
    letti = 0
    async for pezzo in request.content.iter_any():  # un corpo può arrivare in più pezzi: si legge fino alla fine
        letti += len(pezzo)
        if letti > MAX_CORPO:
            return None
        pezzi.append(pezzo)
    grezzo = b"".join(pezzi)
    try:
        dati = carica_json(grezzo or b"{}")
    except ValueError:
        return None
    return dati if isinstance(dati, dict) else None


TETTO_CONTROLLI_MEMBRO = 5  # chiamate a Discord per richiesta, al massimo, per sapere se la persona c'è


def _client_marchio(bot) -> list:
    gestore = getattr(bot.get_cog("MarchioCog"), "gestore", None)
    return list(gestore.client_attivi()) if gestore is not None else []


async def _presenza(bot, utente: int) -> bool | None:
    """
    True: la persona è in un server del bot (o di un bot con marchio). False: assente di sicuro. None: non si può dire
    (marchio non pronto, errore di Discord, troppi server da controllare): in quel caso non si revoca niente.
    """
    server = list(bot.guilds)
    if any(g.get_member(utente) is not None for g in server):
        return True
    clienti = _client_marchio(bot)
    if any(not c.is_ready() for c in clienti):
        return None
    visti = {g.id for g in server}
    da_chiedere = [g for g in server if not g.chunked]  # cache dei membri piena: get_member è già certo
    da_chiedere += [g for c in clienti for g in c.guilds if g.id not in visti]  # il marchio non tiene i membri in memoria
    if len(da_chiedere) > TETTO_CONTROLLI_MEMBRO:
        return None
    for guild in da_chiedere:
        try:
            await guild.fetch_member(utente)
            return True
        except discord.NotFound:
            continue
        except discord.HTTPException:
            return None
    return False


def registra_rotte(  # noqa: C901 (contiene le rotte: ognuna è una funzione a sé)
    app: web.Application, *, bot, ip, url_pannello: str, ponte, attesa_passo: float = 2.0, ora=time.monotonic, archivio_rilasci=None,
    chiave_impronta: str = "",
) -> None:
    """
    `ip(request)`: l'aiuto di `build_app`. `ponte`: `core/web/panel_bridge.py`. `attesa_passo`: pausa tra due letture.
    `archivio_rilasci`: i rilasci firmati (core/base/rilasci.py): se c'è, versioni vecchie o build sconosciute si rifiutano (AG, D163).
    `chiave_impronta`: la chiave del pannello, la stessa della verifica dal sito (D183: IP e impronta si confrontano tra le due fonti).
    """
    limite_prima_token = LimiteFrequenza(LIMITE_PRIMA_PER_TOKEN, 60)
    limite_prima_ip = LimiteFrequenza(LIMITE_PRIMA_PER_INDIRIZZO, 60)
    limite_token = LimiteFrequenza(60, 60)
    limite_304 = LimiteFrequenza(300, 60)  # il riepilogo non cambiato costa poco: non conta come una richiesta vera
    limite_errori = LimiteFrequenza(10, 60)  # richieste con token o id sbagliato, per indirizzo
    # W12: i codici nuovi e gli id sbagliati restano contati anche dopo un riavvio
    accoppia_persistente = LimitePersistente("accoppia_rete", 10, 600, "rete", pool_provider=lambda: desktop_repo._pool)
    errori_persistente = LimitePersistente("errori_accoppia_rete", 10, 60, "rete", pool_provider=lambda: desktop_repo._pool)
    limite_ai = LimiteFrequenza(10, 60)
    limite_staff = LimiteFrequenza(20, 60)
    limite_accoppia = LimiteFrequenza(10, 600)  # nuovi codici, per indirizzo
    limite_streamer = LimiteFrequenza(30, 60)  # hub degli streamer (D158): per persona
    limite_cerca = LimiteFrequenza(1, 2)  # la ricerca: una ogni 2 secondi per persona
    limite_ritiro = LimiteFrequenza(30, 60)  # letture dell'esito, per indirizzo
    limite_clip = LimiteFrequenza(20, 60)  # clip (D159): elenco, condivisione, rimozione, per persona
    caricamenti_in_corso: set[int] = set()  # una sola clip alla volta a persona
    limite_comandi = LimiteFrequenza(20, 60)  # indice dei comandi e wiki: costano (permessi di ogni comando), per persona
    cache_comandi: BoundedCache = BoundedCache(max_size=200)

    def protetta(gestore, ambito: str = logica.AMBITO_BASE, *, conta_limite: bool = True):
        """
        La rotta con il token del dispositivo. `ambito`: quello che serve (il token deve averlo). `conta_limite=False`:
        il gestore consuma il limite da sé (solo il riepilogo, che può rispondere 304 senza contarlo).
        """
        if ambito not in logica.AMBITI:  # errore di chi scrive la rotta, non di chi la usa
            raise RuntimeError(f"Ambito sconosciuto: {ambito}")

        async def avvolto(request: web.Request) -> web.StreamResponse:
            indirizzo = ip(request)
            dichiara_android = request.headers.get(logica.INTESTAZIONE_PIATTAFORMA, "").lower() == "android"
            if archivio_rilasci is not None and not dichiara_android:  # i telefoni non hanno build di Windows (AN1)
                # versione sotto la minima: 426; build che nessun manifesto firmato conosce: 403
                rifiuto = rilasci.controlla_versione(
                    await archivio_rilasci.stato(), request.headers.get("X-Iyokai-Versione", "")[:20], request.headers.get("X-Iyokai-Build", "")[:80]
                )
                if rifiuto is not None:
                    return _errore(*rifiuto)
            token = logica.token_dall_intestazione(request.headers.get("Authorization"))
            # W11: prima di qualsiasi query o chiamata a Discord.
            if not limite_prima_ip.consenti(indirizzo) or (token and not limite_prima_token.consenti(logica.impronta(token))):
                return _errore(429, "troppe_richieste")
            riga = await desktop_repo.token_valido(logica.impronta(token)) if token else None
            if riga is None:
                if not limite_errori.consenti(indirizzo):
                    return _errore(429, "troppe_richieste")
                return _errore(401, "token_non_valido")
            utente = riga["user_id"]
            if conta_limite and not limite_token.consenti(str(utente)):
                return _errore(429, "troppe_richieste")
            if riga["piattaforma"] == "android" and _android_vecchia(request.headers.get("X-Iyokai-Versione", "")[:20]):
                return _errore(426, "aggiornamento_richiesto")
            if dichiara_android and riga["piattaforma"] != "android":  # un token Windows non salta il controllo delle build
                return _errore(403, "piattaforma_diversa")
            if not bot.is_ready():  # appena avviato: server e membri non sono ancora in memoria, non si può dire chi c'è
                return _errore(503, "bot_non_pronto")
            if await _presenza(bot, utente) is False:
                # La persona non è più in nessun server con il bot (uscita, espulsa, bannata): il token non serve più.
                await desktop_repo.revoca_token(utente)
                return _errore(401, "token_revocato")
            blocco = await desktop_repo.motivo_di_blocco(utente)  # blacklist o licenza revocata: nessun dispositivo funziona
            if blocco is not None:
                return _errore(403, blocco)
            if ambito not in riga["ambiti"]:
                return _errore(403, "ambito_mancante")
            if riga["piattaforma"] == "android" and not logica.android_ammesso(request.method, request.match_info.route.resource.canonical):
                return _errore(403, "solo_windows")  # anti-cheat, registrazione, impronta del PC: solo Windows (D193, #181)
            request[CHIAVE_PIATTAFORMA] = riga["piattaforma"]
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
        guild_id = id_nel_percorso(request.query.get("server", ""))
        if guild_id is None:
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

    # ------------------------------------------------------------ segnali dell'account (D183)
    async def segnali(request: web.Request) -> web.Response:
        """Il programma manda l'impronta del suo PC; l'IP lo legge il servizio. Salvati cifrati, li vede solo il proprietario."""
        dati = await _corpo_json(request)
        if dati is None:
            return _errore(413, "corpo_non_valido")
        impronta = account_segnali.dispositivo_pulito(dati.get("impronta"))
        if impronta is None:
            return _errore(400, "dati_non_validi")
        await account_segnali.registra(request[CHIAVE_UTENTE], ip(request), impronta, account_segnali.FONTE_DESKTOP, chiave_impronta)
        return _json({"esito": "ok"})

    # ------------------------------------------------------------ dispositivi
    async def dispositivi(request: web.Request) -> web.Response:
        righe = await desktop_repo.dispositivi(request[CHIAVE_UTENTE])
        return _json({"dispositivi": [{
            "id": r["id"], "nome": r["nome"], "piattaforma": r["piattaforma"], "ambiti": list(r["ambiti"]), "creato": r["created_at"].isoformat(),
            "ultimo_uso": r["last_used_at"].isoformat() if r["last_used_at"] else None,
            "scade": r["scade_il"].isoformat(), "questo": r["id"] == request[CHIAVE_DISPOSITIVO],
        } for r in righe]})

    async def revoca_dispositivo(request: web.Request) -> web.Response:
        numero = id_nel_percorso(request.match_info["id"])
        if numero is None:
            return _errore(400, "dati_non_validi")
        if not await desktop_repo.revoca_dispositivo(request[CHIAVE_UTENTE], numero):
            return _errore(404, "dispositivo_sconosciuto")
        return _json({"esito": "ok"})

    # ------------------------------------------------------------ accoppiamento (senza token)
    async def accoppia(request: web.Request) -> web.Response:
        """Il programma crea il suo token, manda solo l'impronta e ottiene il codice breve da scrivere nell'app."""
        if not limite_accoppia.consenti(ip(request)) or not await accoppia_persistente.consenti_ip(ip(request)):
            return _errore(429, "troppe_richieste")
        dati = await _corpo_json(request)
        if dati is None:
            return _errore(413, "corpo_non_valido")
        impronta = dati.get("impronta")
        nome = logica.nome_dispositivo(dati.get("nome", logica.NOME_PREDEFINITO))
        piattaforma = logica.piattaforma_valida(dati.get("piattaforma"))
        if not logica.impronta_ben_formata(impronta) or nome is None or piattaforma is None:
            return _errore(400, "dati_non_validi")
        for _ in range(5):  # un codice uguale a uno ancora valido è quasi impossibile: si riprova
            codice, id_ = logica.nuovo_codice_accoppiamento(), logica.nuovo_id_accoppiamento()
            if await desktop_repo.crea_accoppiamento(
                id_, logica.impronta_codice(codice.replace("-", "")), impronta, nome, MAX_ACCOPPIAMENTI_APERTI, piattaforma, ip(request)
            ):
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
                if not limite_errori.consenti(indirizzo) or not await errori_persistente.consenti_ip(indirizzo):
                    return _errore(429, "troppe_richieste")
                return _errore(410 if stato else 404, "accoppiamento_scaduto" if stato else "accoppiamento_sconosciuto")
            if ora() >= fine:
                if stato["esito"] == "troppi":  # il codice è stato scritto ma c'è già il massimo: il programma lo dice (D179)
                    return _json({"stato": "in_attesa", "avviso": "troppi_dispositivi", "piattaforma": stato["piattaforma"]})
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

    # ------------------------------------------------------------ clip (D159)
    STATO_CLIP = {
        clip.ARCHIVIO_SPENTO: 503, clip.ARCHIVIO_NON_RAGGIUNGIBILE: 502, clip.SOTTO_CARICO: 503, clip.NON_RIMOSSA: 502,
        desktop_clip.CARICAMENTO_LENTO: 408,
        clip_logic.ERR_VUOTA: 400, clip_logic.ERR_TROPPO_GRANDE: 413, clip_logic.ERR_TIPO: 415,
        clip_logic.ERR_LIMITE_GIORNO: 429, clip_logic.ERR_LIMITE_GLOBALE: 429, clip_logic.ERR_TROPPE_CLIP: 409,
        desktop_clip.RICHIESTA_NON_VALIDA: 400, clip.CLIP_SCONOSCIUTA: 404, clip.SERVER_SCONOSCIUTO: 404,
        clip.CANALE_SCONOSCIUTO: 404, clip.NESSUN_PERMESSO: 403, clip.BOT_SENZA_PERMESSI: 403, clip.POLITICA: 403, clip.BLOCCATO: 403,
    }

    # Le parole che il programma già traduce (contratto con CL1): clip_spenta, clip_limite, permesso_negato.
    PAROLA_CLIP = {
        clip.ARCHIVIO_SPENTO: "clip_spenta", clip_logic.ERR_LIMITE_GIORNO: "clip_limite", clip_logic.ERR_LIMITE_GLOBALE: "clip_limite",
        clip_logic.ERR_TROPPE_CLIP: "clip_limite", clip.NESSUN_PERMESSO: "permesso_negato", clip.POLITICA: "permesso_negato",
        clip.BLOCCATO: "permesso_negato",
    }

    def _errore_clip(exc: clip.ErroreClip | str) -> web.Response:
        codice = exc if isinstance(exc, str) else exc.codice
        return _errore(STATO_CLIP.get(codice, 400), PAROLA_CLIP.get(codice, codice))

    def _clip_json(riga) -> dict:
        return {
            "codice": riga["codice"], "titolo": riga["titolo"], "gioco": riga["gioco"], "durata": riga["durata_s"],
            "dimensione": riga["dimensione"], "tipo": riga["tipo"], "quando": riga["created_at"].isoformat(),
            "link": clip.pagina_clip(url_pannello, riga["codice"]) or None,
            "segnalazioni": riga["segnalazioni"] if "segnalazioni" in riga.keys() else 0,
        }

    async def _clip_mia(request: web.Request):
        """La clip dell'indirizzo, solo se è della persona (le altre non si distinguono da quelle che non ci sono)."""
        codice = request.match_info["id"]
        riga = await clip_repo.per_codice(codice) if clip_logic.codice_valido(codice) else None
        return riga if riga is not None and riga["user_id"] == request[CHIAVE_UTENTE] else None

    def _consenti_clip(request: web.Request) -> web.Response | None:
        return None if limite_clip.consenti(str(request[CHIAVE_UTENTE])) else _errore(429, "troppe_richieste")

    async def clip_elenco(request: web.Request) -> web.Response:
        if (rifiuto := _consenti_clip(request)) is not None:
            return rifiuto
        righe = await clip_repo.elenco_utente(request[CHIAVE_UTENTE])
        return _json({
            "clip": [_clip_json(r) for r in righe], "attiva": bool(clip.id_archivio()),
            "massimo": clip_logic.MAX_BYTE, "limiti": {"al_giorno": clip_logic.LIMITE_UTENTE_GIORNO, "tenute": clip_logic.MAX_CLIP_UTENTE},
        })

    def _posto_per_il_file(request: web.Request, utente: int) -> web.Response | None:
        """Prima di leggere un solo byte: una clip a persona, un tetto per tutti insieme e disco temporaneo sufficiente."""
        if utente in caricamenti_in_corso:
            return _errore(429, "caricamento_in_corso")
        if len(caricamenti_in_corso) >= MAX_CARICAMENTI_INSIEME:
            return _errore(503, "troppi_caricamenti")
        if shutil.disk_usage(tempfile.gettempdir()).free < request.content_length + SPAZIO_DI_RISERVA:
            return _errore(507, "spazio_insufficiente")
        return None

    async def clip_carica(request: web.Request) -> web.Response:
        utente = request[CHIAVE_UTENTE]
        if (rifiuto := _consenti_clip(request)) is not None:
            return rifiuto
        archivio_id = clip.id_archivio()
        canale = clip.canale_archivio(bot, archivio_id)
        if canale is None:
            return _errore_clip(clip.ARCHIVIO_SPENTO if not archivio_id else clip.ARCHIVIO_NON_RAGGIUNGIBILE)
        massimo = min(clip_logic.MAX_BYTE, canale.guild.filesize_limit)
        if request.content_length is None:
            return _errore(411, "lunghezza_mancante")
        if request.content_length > massimo + desktop_clip.MARGINE_CORPO:
            return _errore(413, clip_logic.ERR_TROPPO_GRANDE)
        if (tetto := await clip.limiti_utente(utente)) is not None:  # prima di leggere un solo byte
            return _errore_clip(tetto)
        if (rifiuto := _posto_per_il_file(request, utente)) is not None:
            return rifiuto
        caricamenti_in_corso.add(utente)
        ricevuta = None
        try:
            ricevuta = await desktop_clip.ricevi(request, massimo)
            riga = await clip.archivia(
                bot, archivio_id, utente, ricevuta.percorso, ricevuta.dimensione, ricevuta.tipo, ricevuta.titolo, ricevuta.gioco,
                ricevuta.durata_s,
            )
        except clip.ErroreClip as exc:
            return _errore_clip(exc)
        finally:
            caricamenti_in_corso.discard(utente)
            if ricevuta is not None:
                desktop_clip.togli_file(ricevuta.percorso)  # subito dopo il caricamento su Discord
        return _json(_clip_json(riga), 201)

    async def clip_destinazioni(request: web.Request) -> web.Response:
        if (rifiuto := _consenti_clip(request)) is not None:
            return rifiuto
        return _json({"server": await clip.destinazioni(bot, request[CHIAVE_UTENTE], clip.id_archivio())})

    async def clip_condividi(request: web.Request) -> web.Response:
        if (rifiuto := _consenti_clip(request)) is not None:
            return rifiuto
        riga = await _clip_mia(request)
        if riga is None:
            return _errore(404, clip.CLIP_SCONOSCIUTA)
        dati = await _corpo_json(request)
        server_id, canale_id = (_intero_id((dati or {}).get(k)) for k in ("server", "canale"))
        if dati is None or server_id is None or canale_id is None:
            return _errore(400, desktop_clip.RICHIESTA_NON_VALIDA)
        lingua = await lingua_risposta(server_id, pubblica=True)
        didascalia = clip_bottone.didascalia(riga, f"<@{request[CHIAVE_UTENTE]}>", clip.pagina_clip(url_pannello, riga["codice"]), lingua)
        try:
            esito = await clip.condividi(
                bot, riga, request[CHIAVE_UTENTE], server_id, canale_id, archivio_id=clip.id_archivio(),
                didascalia=didascalia, vista=clip_bottone.vista_clip(riga["id"], lingua),
            )
        except clip.ErroreClip as exc:
            return _errore_clip(exc)
        return _json({"esito": "ok", **esito})

    async def clip_social(request: web.Request) -> web.Response:
        """Gli account social dove la persona potrà mandare le clip da sola: stato e motivo di ognuno (tutti spenti per ora)."""
        if (rifiuto := _consenti_clip(request)) is not None:
            return rifiuto
        return _json({"social": await clip_connettori.elenco(request[CHIAVE_UTENTE]), "opzioni": await clip_esterna.opzioni(request[CHIAVE_UTENTE])})

    async def clip_carica_esterna(request: web.Request) -> web.Response:
        """
        Clip oltre il limite di Discord su una piattaforma (D181): `?piattaforma=youtube&chi=mio|bot`, multipart come il caricamento normale.
        Il file passa da un file temporaneo e si toglie subito; non entra nell'archivio. Torna `{"link"}`.
        """
        utente = request[CHIAVE_UTENTE]
        if (rifiuto := _consenti_clip(request)) is not None:
            return rifiuto
        piattaforma, chi = request.query.get("piattaforma", ""), request.query.get("chi", "")
        if piattaforma not in clip_esterna.CON_LINK or chi not in clip_esterna.CHI:
            return _errore(400, "dati_non_validi")
        if clip_connettori.CONNETTORI[piattaforma].stato().stato != clip_connettori.DISPONIBILE:
            return _errore(409, "piattaforma_non_disponibile")  # prima di leggere un solo byte
        massimo = clip_esterna.MAX_BYTE_ESTERNA
        if request.content_length is None:
            return _errore(411, "lunghezza_mancante")
        if request.content_length > massimo + desktop_clip.MARGINE_CORPO:
            return _errore(413, clip_logic.ERR_TROPPO_GRANDE)
        if (rifiuto := _posto_per_il_file(request, utente)) is not None:
            return rifiuto
        caricamenti_in_corso.add(utente)
        ricevuta = None
        try:
            ricevuta = await desktop_clip.ricevi(request, massimo)
            link = await clip_esterna.carica(
                clip_esterna.http_reale, utente, piattaforma, chi,
                clip_connettori.ClipDaPubblicare(percorso=ricevuta.percorso, tipo=ricevuta.tipo, dimensione=ricevuta.dimensione, titolo=ricevuta.titolo),
            )
        except clip.ErroreClip as exc:
            return _errore_clip(exc)
        except clip_connettori.ErroreConnettore as exc:
            return _errore(STATO_ESTERNA.get(exc.codice, 502), exc.codice)
        finally:
            caricamenti_in_corso.discard(utente)
            if ricevuta is not None:
                desktop_clip.togli_file(ricevuta.percorso)
        return _json({"link": link})

    STATO_ESTERNA = {"non_collegato": 409, "spento": 409, "piattaforma_non_valida": 400}

    async def clip_social_scollega(request: web.Request) -> web.Response:
        if (rifiuto := _consenti_clip(request)) is not None:
            return rifiuto
        piattaforma = request.match_info["id"]
        if piattaforma not in clip_connettori.CONNETTORI or not await clip_connettori.scollega(request[CHIAVE_UTENTE], piattaforma):
            return _errore(404, "social_non_collegato")
        return _json({"esito": "ok"})

    async def clip_rimuovi(request: web.Request) -> web.Response:
        if (rifiuto := _consenti_clip(request)) is not None:
            return rifiuto
        riga = await _clip_mia(request)
        if riga is None:
            return _errore(404, clip.CLIP_SCONOSCIUTA)
        if not await clip.rimuovi(bot, riga):
            return _errore(502, clip.NON_RIMOSSA)
        return _json({"esito": "ok"})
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
        return web.json_response(dati, headers=intestazioni, dumps=lambda d: json.dumps(d, ensure_ascii=False, separators=(",", ":")))

    async def comandi(request: web.Request) -> web.Response:
        utente = request[CHIAVE_UTENTE]
        if not limite_comandi.consenti(str(utente)):
            return _errore(429, "troppe_richieste")
        server_id, canale_id = id_nel_percorso(request.query.get("server", "")), id_nel_percorso(request.query.get("canale", ""))
        if server_id is None or (request.query.get("canale") and canale_id is None):
            return _errore(400, "dati_non_validi")
        guild = bot.get_guild(server_id)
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
            lambda: desktop_comandi.elenco(bot, guild, membro, canale, lingua, e_owner=e_owner),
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
    app.router.add_post("/api/desktop/segnali", protetta(segnali))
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
    from core import iyokai_ac_api  # iYokai AC (D164): stesse regole del token, rotte a parte

    iyokai_ac_api.registra(app, bot=bot, protetta=protetta, chiave_utente=CHIAVE_UTENTE, corpo_json=_corpo_json,
                           json_ris=_json, errore=_errore, ip=ip, url_pannello=url_pannello)
    app.router.add_get("/api/desktop/clip", protetta(clip_elenco))
    app.router.add_post("/api/desktop/clip", protetta(clip_carica))
    app.router.add_get("/api/desktop/clip/destinazioni", protetta(clip_destinazioni))
    app.router.add_post("/api/desktop/clip/{id}/condividi", protetta(clip_condividi))
    app.router.add_get("/api/desktop/clip/social", protetta(clip_social))
    app.router.add_post("/api/desktop/clip/esterna", protetta(clip_carica_esterna))
    app.router.add_delete("/api/desktop/clip/social/{id}", protetta(clip_social_scollega))
    app.router.add_delete("/api/desktop/clip/{id}", protetta(clip_rimuovi))
