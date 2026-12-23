"""
core/anticheat/iyokai_ac_logic.py
=================================
Le regole pure di iYokai AC (D164), senza database né Discord: cosa si dichiara ai giocatori, come si controlla il
verdetto che arriva dal programma, come si pulisce, quali dati minimi escono verso un partner, come si leggono i partner
configurati dall'owner e come si firma l'invio. Niente nomi o indirizzi di partner qui dentro: stanno solo nel `.env`.
Funzioni coperte: SPEC D.17 (#108, D164)
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

# L'informativa che il giocatore vede e accetta. Cambia il testo = cambia la versione = serve un nuovo consenso.
INFORMATIVA_CORRENTE = "2026-12-23"
GIORNI_CONSERVAZIONE = 90

# Cosa si raccoglie (chiavi dei testi): sempre e solo durante un match, solo sul computer del giocatore.
DATI_RACCOLTI = ("processi", "moduli", "overlay", "firme", "finestra_gioco")
# Cosa raccoglie ogni modulo (chiavi dei testi `ac_raccolta_<chiave>`): il consenso e la dichiarazione elencano solo i dati del modulo acceso.
DATI_PER_MODULO = {
    "tornei": ("iscrizione", "punteggi", "screenshot_punteggio"),
    "registrazione": ("video_pc", "impronte_pezzi", "video_su_richiesta"),
    "anticheat": DATI_RACCOLTI + ("hardware", "ban"),   # D231, D232: detti prima del consenso (D164)
}
# Cosa può sfuggire, dichiarato senza giri di parole (D164).
NON_RILEVA = ("dma", "bios_flashato", "driver_kernel")

COSA_RACCOLTA = "raccolta"
COSA_INVIO_PARTNER = "invio_partner"
COSE_ACCETTABILI = (COSA_RACCOLTA, COSA_INVIO_PARTNER)

TIPI_SEGNALE = frozenset(DATI_RACCOLTI)
MAX_SEGNALI = 40
MAX_DETTAGLIO = 80
MAX_VERSIONE_CLIENT = 20
GRAVITA_SOSPETTO = 2  # da questa gravità in su il verdetto è «sospetto»; 1 è solo informativo (un overlay noto)

MAX_NOME = 80
MAX_GIOCO = 60
MAX_REGOLE = 1000
MAX_TORNEI_PER_SERVER = 25
MAX_MATCH_PER_TORNEO = 100
MAX_GIOCATORI_MATCH = 32
MAX_ISCRITTI = 500

STATI_TORNEO = ("bozza", "aperto", "chiuso")
_CONTROLLO = re.compile(r"[\x00-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]")
_CHIAVE_PARTNER = re.compile(r"^[A-Z0-9]{1,16}$")
_ID = re.compile(r"\d{15,20}")


class ErroreAC(Exception):
    """Un errore da dire alla persona: `chiave` è una chiave dei testi delle lingue, `valori` i suoi segnaposto."""

    def __init__(self, chiave: str, **valori) -> None:
        super().__init__(chiave)
        self.chiave = chiave
        self.valori = valori


def pulisci(testo: object, massimo: int) -> str:
    """Un testo che arriva da fuori: senza caratteri di controllo o invisibili, senza accenti gravi e link mascherati, tagliato."""
    if not isinstance(testo, str):
        return ""
    normale = unicodedata.normalize("NFKC", testo)
    senza = _CONTROLLO.sub("", normale).replace("`", "'").replace("](", "] (")
    return " ".join(senza.split())[:massimo]


def id_da_testo(testo: str, massimo: int = MAX_GIOCATORI_MATCH) -> list[int]:
    """Gli ID (o le menzioni) scritti in un testo, senza doppioni, nell'ordine in cui compaiono, al massimo `massimo`."""
    visti: dict[int, None] = {}
    for trovato in _ID.findall(testo or ""):
        numero = int(trovato)
        if 0 < numero < 2**63:
            visti.setdefault(numero)
    return list(visti)[:massimo]


MICROFONI = ("richiesto", "vietato", "facoltativo")
MAX_REVISIONE_GIORNI = 365
MAX_SQUADRE = 16


def squadre_da_testo(testo: str) -> tuple[list[int], dict[int, int]]:
    """`(giocatori, squadre)` da un testo: le squadre si separano con `|` (es. `@a @b | @c @d`). Senza `|` nessuna squadra. Un ID in due squadre = `ac_match_dati`."""
    parti = (testo or "").split("|")
    if len(parti) > MAX_SQUADRE:
        raise ErroreAC("ac_match_dati")
    giocatori: list[int] = []
    squadre: dict[int, int] = {}
    for numero, parte in enumerate(parti, start=1):
        for uid in id_da_testo(parte):
            if uid in giocatori:
                raise ErroreAC("ac_match_dati")  # lo stesso giocatore in due squadre
            giocatori.append(uid)
            if len(parti) > 1:
                squadre[uid] = numero
    return giocatori[:MAX_GIOCATORI_MATCH], squadre


def orario_da_testo(testo: object, ora: datetime | None = None) -> datetime | None:
    """L'orario previsto (`2026-12-07 18:30`, UTC se non c'è il fuso). Vuoto = nessuno. Passato da più di un giorno o oltre due anni = `ac_orario_non_valido`."""
    if not isinstance(testo, str) or not testo.strip():
        return None
    try:
        valore = datetime.fromisoformat(testo.strip().replace("Z", "+00:00"))
    except ValueError:
        raise ErroreAC("ac_orario_non_valido") from None
    valore = valore.replace(tzinfo=timezone.utc) if valore.tzinfo is None else valore.astimezone(timezone.utc)
    ora = ora or datetime.now(timezone.utc)
    if not ora - timedelta(days=1) <= valore <= ora + timedelta(days=730):
        raise ErroreAC("ac_orario_non_valido")
    return valore


# ---------------------------------------------------------------- moduli, documenti, consenso
# I moduli sono spenti di base: ognuno si accende per una sessione, con un consenso che scade.
MODULO_TORNEI, MODULO_REGISTRAZIONE, MODULO_ANTICHEAT = "tornei", "registrazione", "anticheat"
MODULI = (MODULO_TORNEI, MODULO_REGISTRAZIONE, MODULO_ANTICHEAT)
DURATA_MIN, DURATA_MAX, DURATA_PREDEFINITA = 10, 480, 180  # minuti
DOCUMENTI = ("eula", "contratti", "privacy", "regolamento")
MAX_DOCUMENTO = 4000
VERSIONE_EULA_MODULO = INFORMATIVA_CORRENTE  # l'EULA del modulo è del programma: cambia solo con una nuova versione


def pulisci_documento(testo: object) -> str:
    """Il testo di un documento del server: conserva gli a capo, toglie controlli e invisibili."""
    if not isinstance(testo, str):
        return ""
    righe = [" ".join(_CONTROLLO.sub("", unicodedata.normalize("NFKC", r)).split()) for r in testo.splitlines()]
    return "\n".join(righe).strip()[:MAX_DOCUMENTO]


def versione_documenti(documenti: dict) -> str:
    """La versione esatta di ciò che la persona accetta: l'EULA del modulo più l'impronta di ogni documento del server/torneo."""
    parti = {nome: hashlib.sha256((documenti.get(nome) or "").encode("utf-8")).hexdigest()[:10] for nome in DOCUMENTI}
    insieme = hashlib.sha256(json.dumps(parti, sort_keys=True).encode("utf-8")).hexdigest()[:12]
    return f"{VERSIONE_EULA_MODULO}.{insieme}"


def impronte_documenti(documenti: dict) -> dict[str, str]:
    """Nome documento -> impronta breve, per scriverla nel consenso (la prova di cosa è stato accettato)."""
    return {nome: hashlib.sha256((documenti.get(nome) or "").encode("utf-8")).hexdigest()[:16] for nome in DOCUMENTI} | {
        "eula_modulo": VERSIONE_EULA_MODULO}


def modulo_disponibile(modulo: str, ambiente) -> bool:
    """Il modulo anti-cheat si accende solo quando l'owner lo dichiara disponibile (`AC_MODULO_DISPONIBILE=1`, cioè col driver firmato)."""
    return modulo != MODULO_ANTICHEAT or ambiente.get("AC_MODULO_DISPONIBILE", "0") == "1"


def durata_valida(minuti: object) -> int:
    if isinstance(minuti, bool) or not isinstance(minuti, int) or not DURATA_MIN <= minuti <= DURATA_MAX:
        raise ErroreAC("ac_durata_non_valida", min=DURATA_MIN, max=DURATA_MAX)
    return minuti


def consenso_valido(riga, versione_torneo: str, ora: datetime | None = None) -> bool:
    """`riga`: l'ULTIMA riga di consenso della persona per torneo e modulo. Vale solo se è «accetta», porta la versione attuale e non è scaduta."""
    ora = ora or datetime.now(timezone.utc)
    return (riga is not None and riga["azione"] == "accetta" and riga["versione"] == versione_torneo
            and COSA_RACCOLTA in riga["cosa"] and riga["scade_il"] is not None and riga["scade_il"] > ora)


def consenso_invio(riga, versione_torneo: str, ora: datetime | None = None) -> bool:
    """Il consenso all'invio ai partner del torneo: oltre al consenso valido, la persona ha accettato anche `invio_partner`."""
    return consenso_valido(riga, versione_torneo, ora) and COSA_INVIO_PARTNER in riga["cosa"]


# ---------------------------------------------------------------- codice del torneo
ALFABETO_CODICE = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # 32 simboli, senza O/0 e I/1
LUNGHEZZA_CODICE = 10  # 50 bit: non si indovina, con i limiti di tentativi ancora meno
VALIDITA_CODICE_ORE = (1, 24 * 14, 24)  # minimo, massimo, di base


def nuovo_codice() -> str:
    import secrets

    grezzo = "".join(secrets.choice(ALFABETO_CODICE) for _ in range(LUNGHEZZA_CODICE))
    return f"{grezzo[:5]}-{grezzo[5:]}"


def normalizza_codice(testo: object) -> str | None:
    if not isinstance(testo, str):
        return None
    pulito = testo.strip().upper().replace("-", "").replace(" ", "")
    return pulito if len(pulito) == LUNGHEZZA_CODICE and all(c in ALFABETO_CODICE for c in pulito) else None


def impronta_codice(normalizzato: str) -> str:
    return hashlib.sha256(("torneo:" + normalizzato).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------- verdetto
@dataclass(frozen=True)
class Verdetto:
    match_id: int
    versione_client: str
    segnali: tuple[dict, ...]
    esito: str  # pulito | sospetto
    rapporto: object = None  # `ac_rapporto_logic.RapportoAC` se il programma ha mandato il rapporto (ABI 1 o 2)


def leggi_verdetto(dati: object) -> Verdetto:
    """
    Controlla il verdetto del programma: solo i tipi dichiarati, tetti su numero e lunghezza, testi puliti. Solleva
    `ErroreAC("ac_verdetto_non_valido")`. L'esito lo decide il servizio dalla gravità, non il programma.
    """
    if not isinstance(dati, dict):
        raise ErroreAC("ac_verdetto_non_valido")
    match_id, grezzi = dati.get("match"), dati.get("segnali")
    if isinstance(match_id, bool) or not isinstance(match_id, int) or not 0 < match_id < 2**63:
        raise ErroreAC("ac_verdetto_non_valido")
    if not isinstance(grezzi, list) or len(grezzi) > MAX_SEGNALI:
        raise ErroreAC("ac_verdetto_non_valido")
    segnali = []
    for voce in grezzi:
        if not isinstance(voce, dict) or voce.get("tipo") not in TIPI_SEGNALE:
            raise ErroreAC("ac_verdetto_non_valido")
        gravita = voce.get("gravita")
        if isinstance(gravita, bool) or not isinstance(gravita, int) or not 0 <= gravita <= 3:
            raise ErroreAC("ac_verdetto_non_valido")
        segnali.append({"tipo": voce["tipo"], "dettaglio": pulisci(voce.get("dettaglio", ""), MAX_DETTAGLIO), "gravita": gravita})
    esito = "sospetto" if any(s["gravita"] >= GRAVITA_SOSPETTO for s in segnali) else "pulito"
    rapporto = None
    if dati.get("rapporto") is not None:
        from core.ac_rapporto_logic import leggi_rapporto  # import tardivo: quel modulo usa `pulisci` di questo

        rapporto = leggi_rapporto(dati["rapporto"])
    return Verdetto(match_id, pulisci(dati.get("versione_client", ""), MAX_VERSIONE_CLIENT), tuple(segnali), esito, rapporto)


def payload_partner(*, torneo_id: int, match_id: int, user_id: int, verdetto: Verdetto, versione_informativa: str,
                    quando: datetime | None = None) -> dict:
    """
    I soli dati che escono verso un partner (minimizzazione): chi (ID Discord), quale torneo e match, l'esito, le CATEGORIE dei
    segnali con quanti sono e la versione dell'informativa accettata. Mai i nomi dei programmi, dei moduli o delle finestre.
    """
    categorie = sorted({s["tipo"] for s in verdetto.segnali if s["gravita"] >= GRAVITA_SOSPETTO})
    return {
        "torneo": torneo_id, "match": match_id, "giocatore": str(user_id), "esito": verdetto.esito,
        "categorie": categorie, "segnali": sum(1 for s in verdetto.segnali if s["gravita"] >= GRAVITA_SOSPETTO),
        "informativa": versione_informativa, "quando": (quando or datetime.now(timezone.utc)).isoformat(),
    }


# ---------------------------------------------------------------- partner configurati dall'owner
@dataclass(frozen=True)
class Partner:
    chiave: str
    nome: str
    url: str
    segreto: str


def partner_configurati(ambiente) -> dict[str, Partner]:
    """
    I partner scritti dall'owner nel `.env`: `AC_PARTNER_<CHIAVE>_NOME`, `_URL` (solo https), `_SEGRETO`. Una chiave
    senza tutti e tre i valori, o con un indirizzo non https, non esiste. `ambiente`: un dizionario (di norma `os.environ`).
    """
    trovati: dict[str, Partner] = {}
    for nome_variabile in ambiente:
        trovato = re.fullmatch(r"AC_PARTNER_([A-Z0-9]{1,16})_URL", nome_variabile)
        if not trovato:
            continue
        chiave = trovato.group(1)
        url = str(ambiente.get(nome_variabile, "")).strip()
        nome = pulisci(ambiente.get(f"AC_PARTNER_{chiave}_NOME", ""), 40)
        segreto = str(ambiente.get(f"AC_PARTNER_{chiave}_SEGRETO", "")).strip()
        parti = urlsplit(url)
        if nome and segreto and parti.scheme == "https" and parti.hostname and not parti.username and not parti.password:
            trovati[chiave] = Partner(chiave, nome, url, segreto)
    return trovati


def chiavi_partner_valide(testo: object, massimo: int = 5) -> list[str] | None:
    """Le chiavi scritte da un organizzatore (separate da virgole o spazi). None se una non è valida; vuoto = nessun partner."""
    if testo in (None, ""):
        return []
    if not isinstance(testo, str):
        return None
    chiavi = [c for c in re.split(r"[,\s]+", testo.strip()) if c]
    valide = [chiave_partner_valida(c) for c in chiavi]
    if any(v is None for v in valide) or len(valide) > massimo:
        return None
    return list(dict.fromkeys(valide))


def chiave_partner_valida(chiave: object) -> str | None:
    """La chiave scritta da un organizzatore (maiuscole e cifre), o None."""
    if not isinstance(chiave, str):
        return None
    pulita = chiave.strip().upper()
    return pulita if _CHIAVE_PARTNER.match(pulita) else None


def corpo_firmato(payload: dict, segreto: str) -> tuple[bytes, str]:
    """Il corpo JSON compatto e la firma HMAC-SHA256 (esadecimale) da mettere nell'intestazione: il partner può verificarla."""
    corpo = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return corpo, hmac.new(segreto.encode("utf-8"), corpo, hashlib.sha256).hexdigest()


def attesa_secondi(tentativi: int) -> int:
    """Pausa prima del nuovo tentativo: 1, 5, 15, 60 minuti (poi basta, vedi MAX_TENTATIVI)."""
    return (60, 300, 900, 3600)[min(max(tentativi - 1, 0), 3)]


MAX_TENTATIVI = 5
