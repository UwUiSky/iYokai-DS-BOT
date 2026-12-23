"""
core/pannello/web_panel_logic.py
================================
Regole di sicurezza del pannello web, senza rete né Discord: quando è
acceso, token e impronte delle sessioni, `state` OAuth2 firmato, token
CSRF, limite di frequenza, intestazioni di sicurezza.
Funzioni coperte: SPEC §24.1, §24.6, C.5 (NF-20, issue #91)
"""

from __future__ import annotations

import hashlib
import ipaddress
import hmac
import re
import secrets
import time
from collections import OrderedDict, deque
from urllib.parse import urlencode, urlparse

from core.confronto_sicuro import uguali
from core.i18n import t

LUNGHEZZA_MINIMA_CHIAVE = 32
DURATA_SESSIONE_SECONDI = 12 * 3600
DURATA_STATE_SECONDI = 600
DISCORD_AUTORIZZA = "https://discord.com/oauth2/authorize"
SCOPE = "identify"


def pannello_configurato(client_id: str, client_secret: str, chiave: str, url_pubblico: str) -> bool:
    """Acceso solo con tutte le variabili, una chiave lunga e un indirizzo http(s) valido."""
    parsed = urlparse(url_pubblico or "")
    return bool(
        client_id
        and client_secret
        and len(chiave or "") >= LUNGHEZZA_MINIMA_CHIAVE
        and parsed.scheme in ("http", "https")
        and parsed.netloc
    )


def url_redirect(url_pubblico: str) -> str:
    return url_pubblico.rstrip("/") + "/callback"


def cookie_sicuro(url_pubblico: str) -> bool:
    """Secure solo su https (in prova locale su http il browser lo scarterebbe)."""
    return urlparse(url_pubblico).scheme == "https"


def nome_cookie_sessione(url_pubblico: str) -> str:
    """Il nome del cookie di sessione del pannello (`__Host-` su https). Lo stesso nome lo legge anche il ritorno da Patreon."""
    return ("__Host-" if cookie_sicuro(url_pubblico) else "") + "iyokai_sessione"


def origine(url_pubblico: str) -> str:
    parsed = urlparse(url_pubblico)
    return f"{parsed.scheme}://{parsed.netloc}"


# ----------------------------------------------------------------- sessioni
def nuovo_token() -> str:
    return secrets.token_urlsafe(32)


def impronta(token: str) -> str:
    """Nel database va solo questa: chi legge la tabella non può entrare."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _firma(chiave: str, testo: str) -> str:
    return hmac.new(chiave.encode("utf-8"), testo.encode("utf-8", "surrogatepass"), hashlib.sha512).hexdigest()


def csrf_per(chiave: str, token_sessione: str) -> str:
    """Token CSRF legato alla sessione: niente da salvare."""
    return _firma(chiave, "csrf:" + token_sessione)


def csrf_valido(chiave: str, token_sessione: str, inviato: str | None) -> bool:
    return bool(inviato) and str(inviato).isascii() and uguali(csrf_per(chiave, token_sessione), str(inviato))


# ------------------------------------------------------------- state OAuth2
def nuovo_state(chiave: str, adesso: float | None = None) -> tuple[str, str]:
    """(state da mettere nell'URL, valore del cookie che lo lega a questo browser)."""
    nonce = secrets.token_urlsafe(24)
    scade = int((adesso if adesso is not None else time.time()) + DURATA_STATE_SECONDI)
    corpo = f"{nonce}.{scade}"
    return nonce, f"{corpo}.{_firma(chiave, 'state:' + corpo)}"


def state_valido(chiave: str, cookie: str | None, state: str | None, adesso: float | None = None) -> bool:
    """Il cookie è nostro, non è scaduto e porta lo stesso `state` tornato da Discord."""
    if not cookie or not state or not (cookie.isascii() and state.isascii()):
        return False
    parti = cookie.split(".")
    if len(parti) != 3:
        return False
    nonce, scade, firma = parti
    if not uguali(_firma(chiave, f"state:{nonce}.{scade}"), firma):
        return False
    if not scade.isdigit() or int(scade) < (adesso if adesso is not None else time.time()):
        return False
    return uguali(nonce, state)


def url_autorizzazione(client_id: str, redirect_uri: str, state: str) -> str:
    query = urlencode(
        {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": SCOPE,
            "state": state,
            "prompt": "none",
        }
    )
    return f"{DISCORD_AUTORIZZA}?{query}"


# ----------------------------------------------------- limite di frequenza
_PREFISSO_IP = re.compile(r"^((?:[a-z]+-)?ip:)(.*)$")


def chiave_rete(chiave: str) -> str:
    """
    Il punto unico della chiave dei limiti (W3): se è un indirizzo IP (anche dopo «ip:», «voto-ip:», …), di un IPv6 conta
    la rete /64 (una casa o un server ne hanno miliardi di indirizzi), dell'IPv4 l'indirizzo intero. Il resto resta com'è.
    """
    trovato = _PREFISSO_IP.match(chiave)
    prefisso, testo = (trovato[1], trovato[2]) if trovato else ("", chiave)
    try:
        indirizzo = ipaddress.ip_address(testo)
    except ValueError:
        return chiave
    if indirizzo.version == 4:
        return prefisso + str(indirizzo)
    if indirizzo.ipv4_mapped is not None:
        return prefisso + str(indirizzo.ipv4_mapped)
    return prefisso + str(ipaddress.IPv6Network((int(indirizzo) >> 64 << 64, 64)))


class LimiteFrequenza:
    """Al massimo `massimo` richieste per chiave in `finestra` secondi. Memoria limitata."""

    def __init__(self, massimo: int, finestra: float, chiavi_massime: int = 10_000) -> None:
        self.massimo = massimo
        self.finestra = finestra
        self.chiavi_massime = chiavi_massime
        self._colpi: OrderedDict[str, deque] = OrderedDict()

    def consenti(self, chiave: str, adesso: float | None = None) -> bool:
        adesso = adesso if adesso is not None else time.monotonic()
        chiave = chiave_rete(chiave)
        colpi = self._colpi.pop(chiave, None) or deque()
        while colpi and colpi[0] <= adesso - self.finestra:
            colpi.popleft()
        self._colpi[chiave] = colpi
        while len(self._colpi) > self.chiavi_massime:
            self._colpi.popitem(last=False)
        if len(colpi) >= self.massimo:
            return False
        colpi.append(adesso)
        return True


def proxy_fidati(testo: str) -> frozenset[str]:
    """`WEB_PANEL_TRUSTED_PROXY`: indirizzi IP separati da virgola (vuoto = nessuno)."""
    return frozenset(parte.strip() for parte in (testo or "").split(",") if parte.strip())


def ip_cliente(remoto: str | None, inoltrato: str | None, fidati: frozenset[str] = frozenset()) -> str:
    """
    L'IP di chi chiama. `X-Forwarded-For` vale solo se la connessione
    arriva da un proxy fidato (`WEB_PANEL_TRUSTED_PROXY`); si prende
    l'ultimo valore, quello scritto dal proxy. Altrimenti l'IP del socket.
    """
    if remoto is not None and remoto in fidati and inoltrato:
        ultimo = inoltrato.split(",")[-1].strip()
        try:
            ipaddress.ip_address(ultimo)
        except ValueError:
            return remoto  # un valore che non è un IP non si usa: si conta il proxy
        return ultimo
    return remoto or "?"


def ip_da_richiesta(request, fidati: frozenset[str]) -> str:
    """`ip_cliente` di una richiesta: conta l'ULTIMA intestazione `X-Forwarded-For`, quella aggiunta dal proxy (W4)."""
    righe = request.headers.getall("X-Forwarded-For", [])
    return ip_cliente(request.remote, righe[-1] if righe else None, fidati)


def ip_del_client(request) -> str:
    """
    L'UNICA funzione che dice l'IP di chi chiama, per tutti i server web del bot (pannello, voto, Patreon, webhook
    custom): `X-Forwarded-For` vale solo se la connessione arriva da un proxy di `WEB_PANEL_TRUSTED_PROXY`
    (di base 127.0.0.1 e ::1, il reverse proxy sulla stessa macchina). Mai un'altra copia di questa regola.
    """
    from core.config import config

    return ip_da_richiesta(request, proxy_fidati(config.WEB_PANEL_TRUSTED_PROXY))


def id_nel_percorso(valore: str | None) -> int | None:
    """
    L'UNICO controllo per un numero preso dal percorso di una rotta: solo cifre ASCII e dentro il BIGINT del database
    (1 .. 2**63-1). Altrimenti None: la rotta risponde 400 o 404, mai 500.
    """
    if not valore or not valore.isascii() or not valore.isdigit():
        return None
    numero = int(valore)
    return numero if 0 < numero < 2**63 else None


# ------------------------------------------------- intestazioni di sicurezza
# Gli host verso cui un modulo del pannello può rimandare (accesso con Discord, ruoli collegati con Twitch, Patreon, Google Drive dei ticket, verifica dell'età con selfie):
# i browser controllano `form-action` anche sui redirect. L'elenco è uno solo.
HOST_MODULI_ESTERNI = ("https://discord.com", "https://id.twitch.tv", "https://www.patreon.com", "https://accounts.google.com", "https://verify.didit.me")

CSP = (
    "default-src 'none'; style-src 'self'; manifest-src 'self'; img-src 'self' https://cdn.discordapp.com; "
    f"form-action 'self' {' '.join(HOST_MODULI_ESTERNI)}; frame-ancestors 'none'; base-uri 'none'"
)


# Le pagine dell'hub degli streamer (D158): solo qui si permettono i riquadri dei lettori ufficiali di Twitch e Kick
# (e le anteprime dei loro siti); niente script. Il resto del pannello resta senza frame.
CSP_HUB = (
    "default-src 'none'; style-src 'self'; manifest-src 'self'; "
    "img-src 'self' https://cdn.discordapp.com https://*.jtvnw.net https://*.kick.com; "
    "frame-src https://player.twitch.tv https://www.twitch.tv https://player.kick.com https://kick.com; "
    "form-action 'self'; frame-ancestors 'none'; base-uri 'none'"
)


# La pagina di una clip (CL2, D159): solo qui il video della CDN di Discord; niente script, niente riquadri.
CSP_CLIP = CSP.replace("default-src 'none';", "default-src 'none'; media-src https://cdn.discordapp.com https://media.discordapp.net;", 1)
SCHEDA_CLIP = re.compile(r"^/clip/[a-z0-9]{1,40}$")

# La scheda di un ticket carica un solo script dello stesso sito (tempo reale, TKT-085) e parla solo con il sito (D127).
CSP_TICKET = CSP.replace("default-src 'none';", "default-src 'none'; script-src 'self'; connect-src 'self';", 1)
CSP_APP = CSP_TICKET  # la pagina «Avvisi» dell'app web: il suo script accende le notifiche (D230)
SCHEDA_TICKET = re.compile(r"^/server/\d{1,20}/ticket/\d{1,10}$")

# La pagina di verifica carica un solo script dello stesso sito (il fuso orario, D64).
CSP_VERIFICA = CSP.replace("default-src 'none';", "default-src 'none'; script-src 'self';", 1)


def intestazioni_sicurezza(https: bool) -> dict[str, str]:
    intestazioni = {
        "Content-Security-Policy": CSP,
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        # Non "no-referrer": con quella i browser mandano `Origin: null` sui POST
        # dei moduli e il controllo dell'origine li rifiuterebbe tutti.
        "Referrer-Policy": "same-origin",
        "Cache-Control": "no-store",
        "Cross-Origin-Opener-Policy": "same-origin",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    }
    if https:
        intestazioni["Strict-Transport-Security"] = "max-age=31536000"
    return intestazioni


# ----------------------------------------------------------------- informativa privacy
def voci_privacy(registro, giorni_dopo_uscita: int, lingua: str = "it") -> list[dict]:
    """
    Le categorie di dati personali dichiarate nel registro dei dati (la stessa fonte della
    cancellazione e della copia dei dati): così la pagina privacy non resta indietro.
    Ogni voce: cosa si conserva, cosa succede se chiedi la cancellazione, per quanto tempo.
    """
    effetto = {codice: t(f"pw_privacy_effetto_{codice}", lingua) for codice in ("cancella", "anonimizza", "conserva")}
    voci = []
    for riga in registro:
        if not riga.colonne_utente and not riga.anonimizza_json:
            continue
        durata = (
            t("pw_privacy_durata_giorni", lingua, giorni=riga.scadenza.giorni) if riga.scadenza
            else t("pw_privacy_durata_funzione", lingua)
        )
        voci.append({
            "cosa": riga.descrizione, "se_chiedi": effetto.get(riga.utente, t("pw_privacy_effetto_altro", lingua)),
            "durata": durata, "copia": bool(riga.esporta),
        })
    voci.sort(key=lambda v: v["cosa"].lower())
    return voci


def voci_menu(elementi, scelti, tetto: int = 250) -> list:
    """I primi `tetto` elementi (limite di Discord ai menu) più quelli già scelti oltre il tetto: salvare non li cancella."""
    elementi = list(elementi)
    ids = {i for i in scelti if i is not None}
    return elementi[:tetto] + [e for e in elementi[tetto:] if e.id in ids]
