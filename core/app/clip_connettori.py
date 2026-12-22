"""
core/app/clip_connettori.py
===========================
Predisposizione dell'invio automatico delle clip ai social del creator (CL2, D159, #108): UN'interfaccia («connettore») e un
adattatore per piattaforma, ognuno con il suo stato (`disponibile`, `in_attesa_approvazione`, `non_possibile`) e il motivo.
Tutti gli adattatori sono SPENTI: finché l'owner non registra l'app e non supera la revisione della piattaforma, lo stato
resta «in attesa» e `pubblica` rifiuta. Il collegamento è con l'OAuth del PROPRIO account della persona; i token si salvano
CIFRATI (`core/web/oauth_crypto.py`, dato associato = persona + piattaforma). Le richieste passano da una funzione `http`
passata da fuori: i test usano risposte finte, nessuna rete.
Pagine ufficiali verificate: `.claude/rapporti/clip_social.md`.
Funzioni coperte: SPEC D.14 (#108, D159)
Dipende da: core/web/oauth_crypto.py, core/repositories/clip_repo.py
"""

from __future__ import annotations

import base64
import hashlib
import json
from dataclasses import dataclass
from typing import Any, Awaitable, Callable
from urllib.parse import urlencode

from core.config import config as config_bot
from core.oauth_crypto import decrypt_token, encrypt_token
from core.repositories.clip_repo import clip_repo

DISPONIBILE = "disponibile"
IN_ATTESA = "in_attesa_approvazione"
NON_POSSIBILE = "non_possibile"

# Piattaforme approvate dall'owner (app registrata e revisione superata). Vuoto: tutto spento.
APPROVATE: frozenset[str] = frozenset()

# motivi (codici brevi: il programma li traduce)
M_REVISIONE_APP = "serve_revisione_app"
M_AUDIT = "serve_audit_privato_fino_ad_audit"
M_VIDEO_PUBBLICO = "serve_indirizzo_pubblico_del_video"
M_COSTI = "piano_a_consumo_con_costi"
M_NESSUN_CARICAMENTO = "nessun_caricamento_dall_esterno"
M_SPENTO = "spento"
M_NON_COLLEGATO = "non_collegato"


class ErroreConnettore(Exception):
    def __init__(self, codice: str) -> None:
        super().__init__(codice)
        self.codice = codice


@dataclass(frozen=True)
class Stato:
    stato: str
    motivo: str


@dataclass(frozen=True)
class Risposta:
    status: int
    dati: dict
    intestazioni: dict


@dataclass(frozen=True)
class ClipDaPubblicare:
    """Il video da mandare: il percorso del file temporaneo (il bot non ha il disco: lo si scarica solo per l'invio)."""

    percorso: str
    tipo: str  # mp4 | webm
    dimensione: int
    titolo: str
    descrizione: str = ""
    video_url: str = ""  # indirizzo pubblico, solo per chi lo vuole (Instagram)


Http = Callable[..., Awaitable[Risposta]]  # http(metodo, url, intestazioni=…, json=…, dati=…, corpo=…)


class Connettore:
    """L'interfaccia comune. Un adattatore dice come si collega e come pubblica; non decide se è acceso."""

    nome = ""
    motivo_attesa = M_REVISIONE_APP
    possibile = True
    motivo_impossibile = ""

    def stato(self) -> Stato:
        if not self.possibile:
            return Stato(NON_POSSIBILE, self.motivo_impossibile)
        if self.nome in APPROVATE:
            return Stato(DISPONIBILE, "")
        return Stato(IN_ATTESA, self.motivo_attesa)

    def url_autorizzazione(self, client_id: str, redirect_uri: str, stato_oauth: str, verificatore: str = "") -> str | None:
        return None

    async def scambia_codice(self, http: Http, codice: str, redirect_uri: str, client_id: str, client_secret: str, verificatore: str = "") -> dict:
        raise ErroreConnettore(NON_POSSIBILE)

    async def pubblica(self, http: Http, token: dict, clip: ClipDaPubblicare) -> str:
        raise ErroreConnettore(NON_POSSIBILE)

    def _pronto(self) -> None:
        if self.stato().stato != DISPONIBILE:
            raise ErroreConnettore(M_SPENTO)


def _bearer(token: dict) -> dict:
    return {"Authorization": f"Bearer {token['access_token']}"}


class YouTube(Connettore):
    nome = "youtube"
    motivo_attesa = M_REVISIONE_APP  # verifica del progetto Google; riverificare i limiti prima dell'accensione
    AMBITO = "https://www.googleapis.com/auth/youtube.upload"
    CARICA = "https://youtube.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status"

    def url_autorizzazione(self, client_id, redirect_uri, stato_oauth, verificatore=""):
        return "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode({
            "client_id": client_id, "redirect_uri": redirect_uri, "response_type": "code", "scope": self.AMBITO,
            "access_type": "offline", "prompt": "consent", "state": stato_oauth,
        })

    async def scambia_codice(self, http, codice, redirect_uri, client_id, client_secret, verificatore=""):
        r = await http("POST", "https://oauth2.googleapis.com/token", dati={
            "code": codice, "client_id": client_id, "client_secret": client_secret, "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        })
        if r.status != 200 or "access_token" not in r.dati:
            raise ErroreConnettore("collegamento_fallito")
        return {k: r.dati[k] for k in ("access_token", "refresh_token", "expires_in") if k in r.dati}

    async def pubblica(self, http, token, clip, privacy: str = "private"):
        self._pronto()
        avvio = await http("POST", self.CARICA, intestazioni={
            **_bearer(token), "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(clip.dimensione), "X-Upload-Content-Type": f"video/{clip.tipo}",
        }, json={
            "snippet": {"title": clip.titolo[:100], "description": clip.descrizione[:5000]},
            "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
        })
        sede = avvio.intestazioni.get("Location")
        if avvio.status != 200 or not sede:
            raise ErroreConnettore("avvio_fallito")
        fine = await http("PUT", sede, intestazioni={**_bearer(token), "Content-Type": f"video/{clip.tipo}"}, corpo=clip.percorso)
        if fine.status not in (200, 201) or "id" not in fine.dati:
            raise ErroreConnettore("caricamento_fallito")
        return f"https://www.youtube.com/watch?v={fine.dati['id']}"


class Instagram(Connettore):
    nome = "instagram"
    motivo_attesa = M_VIDEO_PUBBLICO  # il video deve stare su un indirizzo pubblico; account professionale; revisione dell'app
    BASE = "https://graph.instagram.com/v21.0"

    def url_autorizzazione(self, client_id, redirect_uri, stato_oauth, verificatore=""):
        return "https://www.instagram.com/oauth/authorize?" + urlencode({
            "client_id": client_id, "redirect_uri": redirect_uri, "response_type": "code", "state": stato_oauth,
            "scope": "instagram_business_basic,instagram_business_content_publish",
        })

    async def scambia_codice(self, http, codice, redirect_uri, client_id, client_secret, verificatore=""):
        r = await http("POST", "https://api.instagram.com/oauth/access_token", dati={
            "client_id": client_id, "client_secret": client_secret, "grant_type": "authorization_code",
            "redirect_uri": redirect_uri, "code": codice,
        })
        if r.status != 200 or "access_token" not in r.dati:
            raise ErroreConnettore("collegamento_fallito")
        return {"access_token": r.dati["access_token"], "user_id": str(r.dati.get("user_id", ""))}

    async def pubblica(self, http, token, clip):
        self._pronto()
        if not clip.video_url.startswith("https://"):
            raise ErroreConnettore(M_VIDEO_PUBBLICO)
        contenitore = await http("POST", f"{self.BASE}/{token['user_id']}/media", intestazioni=_bearer(token), dati={
            "media_type": "REELS", "video_url": clip.video_url, "caption": clip.titolo[:2200],
        })
        if contenitore.status != 200 or "id" not in contenitore.dati:
            raise ErroreConnettore("avvio_fallito")
        pubblicato = await http("POST", f"{self.BASE}/{token['user_id']}/media_publish", intestazioni=_bearer(token),
                                dati={"creation_id": contenitore.dati["id"]})
        if pubblicato.status != 200 or "id" not in pubblicato.dati:
            raise ErroreConnettore("pubblicazione_fallita")
        return str(pubblicato.dati["id"])


class TikTok(Connettore):
    nome = "tiktok"
    motivo_attesa = M_AUDIT  # senza la revisione (audit) i contenuti sono solo privati
    MAX_PEZZO = 64 * 1024 * 1024

    def url_autorizzazione(self, client_id, redirect_uri, stato_oauth, verificatore=""):
        return "https://www.tiktok.com/v2/auth/authorize/?" + urlencode({
            "client_key": client_id, "redirect_uri": redirect_uri, "response_type": "code", "scope": "video.publish", "state": stato_oauth,
        })

    async def scambia_codice(self, http, codice, redirect_uri, client_id, client_secret, verificatore=""):
        r = await http("POST", "https://open.tiktokapis.com/v2/oauth/token/", dati={
            "client_key": client_id, "client_secret": client_secret, "code": codice, "grant_type": "authorization_code",
            "redirect_uri": redirect_uri,
        })
        if r.status != 200 or "access_token" not in r.dati:
            raise ErroreConnettore("collegamento_fallito")
        return {k: r.dati[k] for k in ("access_token", "refresh_token", "open_id", "expires_in") if k in r.dati}

    async def pubblica(self, http, token, clip, privacy: str = "SELF_ONLY"):
        self._pronto()
        pezzo = min(clip.dimensione, self.MAX_PEZZO) or 1
        totale = -(-clip.dimensione // pezzo)
        avvio = await http("POST", "https://open.tiktokapis.com/v2/post/publish/video/init/", intestazioni=_bearer(token), json={
            "post_info": {"title": clip.titolo[:150], "privacy_level": privacy},
            "source_info": {"source": "FILE_UPLOAD", "video_size": clip.dimensione, "chunk_size": pezzo, "total_chunk_count": totale},
        })
        dati = avvio.dati.get("data", {})
        if avvio.status != 200 or "upload_url" not in dati:
            raise ErroreConnettore("avvio_fallito")
        carica = await http("PUT", dati["upload_url"], intestazioni={
            "Content-Type": f"video/{clip.tipo}", "Content-Range": f"bytes 0-{clip.dimensione - 1}/{clip.dimensione}",
        }, corpo=clip.percorso)
        if carica.status not in (200, 201, 206):
            raise ErroreConnettore("caricamento_fallito")
        return str(dati.get("publish_id", ""))


class X(Connettore):
    nome = "x"
    motivo_attesa = M_COSTI  # piano a consumo (post 0,015 USD); il prezzo del caricamento media non è scritto
    BASE = "https://api.x.com/2"

    def url_autorizzazione(self, client_id, redirect_uri, stato_oauth, verificatore=""):
        return "https://x.com/i/oauth2/authorize?" + urlencode({
            "client_id": client_id, "redirect_uri": redirect_uri, "response_type": "code", "state": stato_oauth,
            "scope": "tweet.write media.write users.read offline.access", "code_challenge_method": "S256",
            "code_challenge": base64.urlsafe_b64encode(hashlib.sha256(verificatore.encode()).digest()).rstrip(b"=").decode(),
        })

    async def scambia_codice(self, http, codice, redirect_uri, client_id, client_secret, verificatore=""):
        base = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
        r = await http("POST", f"{self.BASE}/oauth2/token", intestazioni={"Authorization": f"Basic {base}"}, dati={
            "code": codice, "grant_type": "authorization_code", "client_id": client_id, "redirect_uri": redirect_uri,
            "code_verifier": verificatore,
        })
        if r.status != 200 or "access_token" not in r.dati:
            raise ErroreConnettore("collegamento_fallito")
        return {k: r.dati[k] for k in ("access_token", "refresh_token", "expires_in") if k in r.dati}

    async def pubblica(self, http, token, clip):
        self._pronto()
        inizio = await http("POST", f"{self.BASE}/media/upload/initialize", intestazioni=_bearer(token), json={
            "media_type": f"video/{clip.tipo}", "total_bytes": clip.dimensione, "media_category": "tweet_video",
        })
        media = (inizio.dati.get("data") or {}).get("id")
        if inizio.status not in (200, 201) or not media:
            raise ErroreConnettore("avvio_fallito")
        for passo, extra in (("append", {"corpo": clip.percorso}), ("finalize", {})):
            r = await http("POST", f"{self.BASE}/media/upload/{media}/{passo}", intestazioni=_bearer(token), **extra)
            if r.status not in (200, 201, 204):
                raise ErroreConnettore("caricamento_fallito")
        post = await http("POST", f"{self.BASE}/tweets", intestazioni=_bearer(token), json={
            "text": clip.titolo[:280], "media": {"media_ids": [media]},
        })
        if post.status not in (200, 201) or "id" not in (post.dati.get("data") or {}):
            raise ErroreConnettore("pubblicazione_fallita")
        return f"https://x.com/i/status/{post.dati['data']['id']}"


class Twitch(Connettore):
    nome = "twitch"
    possibile = False
    motivo_impossibile = M_NESSUN_CARICAMENTO  # l'API crea clip solo dalla propria diretta o VOD


class Kick(Connettore):
    nome = "kick"
    possibile = False
    motivo_impossibile = M_NESSUN_CARICAMENTO  # nessun endpoint di caricamento nella documentazione pubblica


CONNETTORI: dict[str, Connettore] = {c.nome: c for c in (YouTube(), Instagram(), TikTok(), X(), Twitch(), Kick())}


# ------------------------------------------------------------------ token cifrati e stato per la persona
def _chiave() -> str:
    chiave = config_bot.OAUTH_ENCRYPTION_KEY
    if not chiave:
        raise ErroreConnettore("senza_chiave")  # senza chiave i token non si salvano mai in chiaro
    return chiave


def _aad(user_id: int, piattaforma: str) -> bytes:
    return f"clip:{user_id}:{piattaforma}".encode()


async def collega(user_id: int, piattaforma: str, token: dict) -> None:
    """Salva il token CIFRATO. Solo per un connettore acceso e possibile."""
    connettore = CONNETTORI.get(piattaforma)
    if connettore is None or connettore.stato().stato != DISPONIBILE:
        raise ErroreConnettore(connettore.stato().stato if connettore else "sconosciuto")
    cifrato = encrypt_token(json.dumps(token), _chiave(), aad=_aad(user_id, piattaforma))
    await clip_repo.salva_connettore(user_id, piattaforma, cifrato)


async def token_di(user_id: int, piattaforma: str) -> dict | None:
    cifrato = await clip_repo.token_connettore(user_id, piattaforma)
    return json.loads(decrypt_token(cifrato, _chiave(), aad=_aad(user_id, piattaforma))) if cifrato else None


async def scollega(user_id: int, piattaforma: str) -> bool:
    return await clip_repo.scollega_connettore(user_id, piattaforma)


async def pubblica(http: Http, user_id: int, piattaforma: str, clip: ClipDaPubblicare) -> str:
    connettore = CONNETTORI.get(piattaforma)
    if connettore is None:
        raise ErroreConnettore("sconosciuto")
    if connettore.stato().stato != DISPONIBILE:
        raise ErroreConnettore(M_SPENTO)
    token = await token_di(user_id, piattaforma)
    if token is None:
        raise ErroreConnettore(M_NON_COLLEGATO)
    return await connettore.pubblica(http, token, clip)


async def elenco(user_id: int) -> list[dict[str, Any]]:
    collegate = set(await clip_repo.piattaforme_collegate(user_id))
    return [
        {"piattaforma": nome, "stato": c.stato().stato, "motivo": c.stato().motivo, "collegato": nome in collegate}
        for nome, c in CONNETTORI.items()
    ]
