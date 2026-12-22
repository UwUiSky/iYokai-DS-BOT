"""
core/app/desktop_logic.py
=========================
Regole pure di iYokai Desktop (SPEC D.1, D.5, D.6): token personale (solo l'impronta si salva), ambiti del token
(`base`, `staff`), nome del dispositivo, codice breve di accoppiamento, parole chiave, chi va avvisato per un
messaggio, link per saltare al messaggio. Niente Discord e niente database qui.
Funzioni coperte: SPEC D.1, D.5, D.6 (#108)
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets
from collections.abc import Callable, Iterable
from core.confronto_sicuro import uguali

PREFISSO_TOKEN = "dsk_"
_TOKEN = re.compile(r"^dsk_[A-Za-z0-9_-]{43}$")

# Ambiti del token: `base` apre solo ciò che è della persona; `staff` serve alle azioni sui server (si accende a parte).
AMBITO_BASE = "base"
AMBITO_STAFF = "staff"
AMBITI = (AMBITO_BASE, AMBITO_STAFF)
PIATTAFORME = ("windows", "android")
PIATTAFORMA_PREDEFINITA = "windows"
INTESTAZIONE_PIATTAFORMA = "X-Iyokai-Piattaforma"  # l'app Android scrive `android`: niente controllo delle build di Windows (AN1)

# Funzioni solo Windows (D193, #181): il token di un telefono le rifiuta con 403 `solo_windows`. Per `/api/ac/` vale l'elenco di ciò che
# è AMMESSO (una rotta nuova resta chiusa ai telefoni finché non la si aggiunge qui): tornei, iscrizione, risultati e il consenso
# del solo modulo `tornei`. Verdetti, registrazione e moduli dell'anti-cheat non passano mai da un telefono.
AC_ANDROID_AMMESSE = frozenset({
    ("GET", "/api/ac/tornei"), ("POST", "/api/ac/codice"),
    ("POST", "/api/ac/consenso"), ("DELETE", "/api/ac/consenso/{torneo}"),  # il corpo o `?modulo=` è controllato nella rotta
    ("POST", "/api/ac/risultato"), ("POST", "/api/ac/risultato/{match}/conferma"), ("POST", "/api/ac/risultato/{match}/contesta"),
    ("GET", "/api/ac/classifica/{torneo}"), ("GET", "/api/ac/classifica/{torneo}/diretta"), ("GET", "/api/ac/match/{match}"),
})
SOLO_WINDOWS_DESKTOP = frozenset({("POST", "/api/desktop/segnali")})  # l'impronta del PC (D183)
MODULO_ANDROID = "tornei"
MAX_DISPOSITIVI = 2  # per piattaforma, il limite di base della licenza (D179); una licenza può averne fino a 10
MAX_DISPOSITIVI_LICENZA = 10
PIANI = ("gratis", "premium")
NOME_PREDEFINITO = "Programma"
MAX_NOME_DISPOSITIVO = 40
_NOME_DISPOSITIVO = re.compile(r"^[^\W_][\w .()\-]*$")

ACCOPPIAMENTO_MINUTI = 5
_ALFABETO_CODICE = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # senza I, O, 0, 1: non si confondono
_IMPRONTA = re.compile(r"^[0-9a-f]{64}$")

MAX_PAROLE = 10
MIN_PAROLA = 2
MAX_PAROLA = 30
MAX_TESTO_EVENTO = 140
MAX_EVENTI_PER_UTENTE = 500

TIPO_MENZIONE = "menzione"
TIPO_RISPOSTA = "risposta"
TIPO_PAROLA = "parola"
TIPI_EVENTO = (TIPO_MENZIONE, TIPO_RISPOSTA, TIPO_PAROLA, "promemoria", "assistenza", "staff", "streamer", "giveaway")


class ErroreDesktop(Exception):
    """Un errore da dire alla persona: `chiave` è la chiave del catalogo."""

    def __init__(self, chiave: str) -> None:
        super().__init__(chiave)
        self.chiave = chiave


def nuovo_token() -> str:
    """Un token nuovo: si mostra una volta sola e non si salva."""
    return PREFISSO_TOKEN + secrets.token_urlsafe(32)


def impronta(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def token_ben_formato(token: str | None) -> bool:
    return bool(token) and bool(_TOKEN.match(token))


def token_dall_intestazione(intestazione: str | None) -> str | None:
    """Il token di `Authorization: Bearer …`, o None se manca o ha un aspetto diverso."""
    if not intestazione:
        return None
    parti = intestazione.split(" ", 1)
    if len(parti) != 2 or parti[0].lower() != "bearer":
        return None
    token = parti[1].strip()
    return token if token_ben_formato(token) else None


def impronta_ben_formata(impronta: object) -> bool:
    """Un SHA-256 in esadecimale minuscolo (64 caratteri)."""
    return isinstance(impronta, str) and _IMPRONTA.match(impronta) is not None


def android_ammesso(metodo: str, percorso: str) -> bool:
    """`percorso` è quello con i segnaposto (`/api/ac/match/{match}`). Vero se un token Android può chiamare quella rotta."""
    if percorso.startswith("/api/ac/"):
        return (metodo, percorso) in AC_ANDROID_AMMESSE
    return (metodo, percorso) not in SOLO_WINDOWS_DESKTOP


def piattaforma_valida(valore: object) -> str | None:
    """`windows` o `android`; senza valore (None) vale `windows`. Altro: None."""
    if valore is None:
        return PIATTAFORMA_PREDEFINITA
    return valore if isinstance(valore, str) and valore in PIATTAFORME else None


def nome_dispositivo(testo: object) -> str | None:
    """
    Il nome che la persona vede nell'elenco dei dispositivi: da 1 a 40 caratteri tra lettere, cifre, spazio e `.()-_`
    (niente `*`, `@`, `#`, apici: non si può fingere un testo o una menzione). None se non va bene.
    """
    if not isinstance(testo, str):
        return None
    nome = " ".join(testo.split())
    return nome if 0 < len(nome) <= MAX_NOME_DISPOSITIVO and _NOME_DISPOSITIVO.match(nome) else None


def nuovo_codice_accoppiamento() -> str:
    """Il codice breve da scrivere nell'app: `ABC-DEF` (32 simboli alla sesta: oltre un miliardo di codici)."""
    sei = "".join(secrets.choice(_ALFABETO_CODICE) for _ in range(6))
    return f"{sei[:3]}-{sei[3:]}"


def normalizza_codice(testo: object) -> str | None:
    """Il codice scritto dalla persona (maiuscole o minuscole, con o senza trattino) come 6 simboli, o None."""
    if not isinstance(testo, str):
        return None
    pulito = testo.strip().upper().replace("-", "").replace(" ", "")
    return pulito if len(pulito) == 6 and all(c in _ALFABETO_CODICE for c in pulito) else None


def impronta_codice(codice_normalizzato: str) -> str:
    """Il codice breve non si salva: solo la sua impronta (vale 5 minuti)."""
    return hashlib.sha256(("accoppia:" + codice_normalizzato).encode("utf-8")).hexdigest()


def nuovo_id_accoppiamento() -> str:
    """Il segreto con cui il programma ritira l'esito: lungo, non si indovina."""
    return secrets.token_urlsafe(24)


def ambiti_validi(ambiti: object) -> tuple[str, ...] | None:
    """Gli ambiti in ordine fisso e senza doppioni; `base` c'è sempre. None se ce n'è uno sconosciuto."""
    if not isinstance(ambiti, (list, tuple, set, frozenset)) or any(a not in AMBITI for a in ambiti):
        return None
    return tuple(a for a in AMBITI if a == AMBITO_BASE or a in ambiti)


def etag_di(dati: object) -> str:
    """L'ETag (tra virgolette, come vuole HTTP) di una risposta: cambia se cambia un campo."""
    grezzo = json.dumps(dati, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return '"' + hashlib.sha256(grezzo).hexdigest()[:32] + '"'


def etag_coincide(intestazione: str | None, etag: str) -> bool:
    """`If-None-Match` contiene l'ETag attuale (anche tra più valori, anche con `W/`)."""
    if not intestazione:
        return False
    return any(uguali(v.strip().removeprefix("W/"), etag) for v in intestazione.split(","))


def normalizza_parole(testo: str) -> list[str]:
    """Le parole chiave da un testo con virgole o a capo: minuscole, senza doppioni. Troppe o storte = errore."""
    viste: list[str] = []
    for pezzo in re.split(r"[,\n]", testo or ""):
        parola = " ".join(pezzo.lower().split())
        if not parola:
            continue
        if not MIN_PAROLA <= len(parola) <= MAX_PAROLA:
            raise ErroreDesktop("app_desktop_parola_non_valida")
        if parola not in viste:
            viste.append(parola)
    if len(viste) > MAX_PAROLE:
        raise ErroreDesktop("app_desktop_troppe_parole")
    return viste


def testo_breve(testo: str | None) -> str:
    """Il testo del messaggio su una riga, corto (si conserva 90 giorni)."""
    riga = " ".join((testo or "").split())
    return riga if len(riga) <= MAX_TESTO_EVENTO else riga[: MAX_TESTO_EVENTO - 1] + "…"


def link_messaggio(guild_id: int | None, channel_id: int, message_id: int) -> str:
    """Il link che apre il messaggio nel client Discord (anche dal browser)."""
    return f"https://discord.com/channels/{guild_id if guild_id else '@me'}/{channel_id}/{message_id}"


def _contiene(testo: str, parola: str) -> bool:
    """La parola intera (non un pezzo di un'altra parola)."""
    return re.search(r"(?<!\w)" + re.escape(parola) + r"(?!\w)", testo) is not None


def chi_avvisare(
    *,
    autore_id: int,
    contenuto: str,
    menzionati: Iterable[int],
    risposta_a: int | None,
    attivi: dict[int, list[str]],
    vede: Callable[[int], bool],
) -> dict[int, str]:
    """
    Per un messaggio: {utente: tipo di avviso}. `attivi`: chi ha acceso gli avvisi con le sue parole chiave.
    `vede(utente)`: la persona è nel server e può vedere il canale (si guarda solo per chi sarebbe avvisato).
    Un solo avviso a persona: risposta, poi menzione, poi parola. Mai l'autore a se stesso.
    """
    candidati: dict[int, str] = {}
    if risposta_a is not None and risposta_a in attivi:
        candidati[risposta_a] = TIPO_RISPOSTA
    for utente in menzionati:
        if utente in attivi:
            candidati.setdefault(utente, TIPO_MENZIONE)
    minuscolo = (contenuto or "").lower()
    for utente, parole in attivi.items():
        if utente not in candidati and any(_contiene(minuscolo, p) for p in parole):
            candidati[utente] = TIPO_PAROLA
    return {u: tipo for u, tipo in candidati.items() if u != autore_id and vede(u)}
