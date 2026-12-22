"""
core/ai/ai_testi_logic.py
=========================
Testi e dati fissi delle funzioni AI: temi pronti della lore, lingue della
traduzione e bandiere, istruzioni per ogni funzione, elenco dei comandi
per l'helpdesk, lettura della proposta di struttura del server.
Funzioni coperte: SPEC §25.7, §25.106 (AI-010), §25.27, §25.34, §25.35, §25.46, §25.74–§25.79 (AI-R-028, AI-R-036, AI-R-037, AI-R-050, AI-R-081..086)
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from core.json_sicuro import carica_json

# ---------------------------------------------------------------- lore
TEMI: dict[str, str] = {
    "yokai": "Mondo del folklore giapponese: spiriti yokai, santuari, lanterne, nebbia e leggende antiche.",
    "fantasy": "Regno fantasy medievale: draghi, maghi, gilde di avventurieri e rovine magiche.",
    "cyberpunk": "Città futura al neon: hacker, corporazioni, impianti cibernetici e pioggia acida.",
    "horror": "Atmosfera horror: case abbandonate, presenze, sussurri e paura che cresce piano.",
    "spazio": "Fantascienza spaziale: astronavi, stazioni orbitali, pianeti sconosciuti e alieni.",
    "pirati": "Avventura piratesca: navi, isole del tesoro, mappe, tempeste e ciurme rivali.",
}
MAX_LORE_BASE = 1000  # AI-010 (D127): le parole dell'admin, per tutti
MAX_LORE_PREMIUM = 2000  # da Premium in su: la lore viaggia con ogni richiesta, quindi costa il doppio
MAX_LORE = MAX_LORE_BASE


def testo_lore(tema: str | None, testo: str | None, massimo: int = MAX_LORE_BASE) -> str:
    """Il tema pronto più le parole dell'admin (queste al massimo `massimo` caratteri; di base quelli del livello base)."""
    parti = [TEMI.get(tema or "", ""), (testo or "").strip()[:massimo]]
    return " ".join(p for p in parti if p)


# ---------------------------------------------------------------- lingue
LINGUE: dict[str, str] = {
    "it": "italiano", "en": "inglese", "es": "spagnolo", "fr": "francese", "de": "tedesco",
    "pt": "portoghese", "nl": "olandese", "pl": "polacco", "ro": "rumeno", "ru": "russo",
    "uk": "ucraino", "tr": "turco", "ar": "arabo", "hi": "hindi", "ja": "giapponese",
    "ko": "coreano", "zh": "cinese", "sv": "svedese", "el": "greco", "cs": "ceco",
    "hu": "ungherese", "fi": "finlandese", "da": "danese", "no": "norvegese", "id": "indonesiano",
}

BANDIERE: dict[str, str] = {
    "🇮🇹": "it", "🇬🇧": "en", "🇺🇸": "en", "🇪🇸": "es", "🇲🇽": "es", "🇫🇷": "fr", "🇩🇪": "de",
    "🇵🇹": "pt", "🇧🇷": "pt", "🇳🇱": "nl", "🇵🇱": "pl", "🇷🇴": "ro", "🇷🇺": "ru", "🇺🇦": "uk",
    "🇹🇷": "tr", "🇸🇦": "ar", "🇮🇳": "hi", "🇯🇵": "ja", "🇰🇷": "ko", "🇨🇳": "zh", "🇸🇪": "sv",
    "🇬🇷": "el", "🇨🇿": "cs", "🇭🇺": "hu", "🇫🇮": "fi", "🇩🇰": "da", "🇳🇴": "no", "🇮🇩": "id",
}

_PAROLE_LINGUA: dict[str, frozenset[str]] = {
    "it": frozenset("il lo la gli che non per con una sono come cosa perché questo ciao grazie".split()),
    "en": frozenset("the and you that is are with for this what how not have hello thanks".split()),
    "es": frozenset("el los las que con para una por como esto hola gracias pero muy".split()),
    "fr": frozenset("le les des que avec pour une est pas comment bonjour merci mais très".split()),
    "de": frozenset("der die das und ist nicht mit für ein eine wie hallo danke aber sehr".split()),
    "pt": frozenset("os as que com para uma não como isso olá obrigado mas muito você".split()),
}


def riconosci_lingua(testo: str, predefinita: str = "it") -> str:
    """Lingua più probabile dalle parole comuni (AI-R-086). Senza indizi: `predefinita`."""
    parole = set(re.findall(r"[a-zàèéìòùäöüßñç]+", testo.lower()))
    punteggi = {lingua: len(parole & comuni) for lingua, comuni in _PAROLE_LINGUA.items()}
    migliore = max(punteggi, key=punteggi.get)
    return migliore if punteggi[migliore] > 0 else predefinita


def chiave_libreria(tema: str, lingua: str = "it") -> str:
    """Il tema con cui si cerca e si salva in libreria: l'italiano resta com'è, le altre lingue hanno la loro libreria (D175)."""
    return tema if not lingua or lingua == "it" else f"{tema}@{lingua}"


def nome_lingua(codice: str) -> str:
    return LINGUE.get(codice, codice)


# ---------------------------------------------------------------- istruzioni per funzione
# AI-017: le funzioni che un admin può spegnere una per una (nome dell'interruttore -> prefissi delle funzioni).
INTERRUTTORI: dict[str, tuple[str, ...]] = {
    "scrivi": ("scrivi",),
    "chiedi": ("chiedi", "app_assistente"),
    "traduci": ("traduci", "vocale_traduci", "vocale_persona_traduci"),
    "riassumi": ("riassumi", "riepilogo_", "incidente_riassunto"),
    "spiega": ("spiega",),
    "stile": ("stile",),
    "immagina": ("immagina",),
    "ricerca": ("ricerca_web",),
    "ticket": ("ticket_", "segnalazione_"),
    "giochi": ("dungeon_", "boss_", "frammenti_", "misteri", "stanza", "room"),
}


def interruttore_di(funzione: str) -> str | None:
    """L'interruttore che comanda una funzione AI; None se la funzione non ne ha (resta sempre accesa)."""
    for nome, prefissi in INTERRUTTORI.items():
        if any(funzione == p or (p.endswith("_") and funzione.startswith(p)) for p in prefissi):
            return nome
    return None


ISTRUZIONI: dict[str, str] = {
    "scrivi": "Write the text the person asks for (a poem, an explanation, an answer) clearly, "
    "in fewer than 1500 characters. Give no medical or legal advice and write nothing that Discord forbids.",
    "chiedi": "Help the user use the bot. Use ONLY the commands in the list. Suggest at most 3 commands, "
    "each on its own line that starts with the exact path after a slash, e.g. /mod-sanzioni timeout. If the request "
    "is an action (e.g. 'time out Mario for 10 minutes'), name the command and the values to enter.",
    "riassumi": "Summarize the conversation in short points (at most 10). Do not quote personal data.",
    "traduci": "Translate the text into the requested language. Reply with the translation only.",
    "spiega": "Explain the message in simple words, in a few lines.",
    "menzione": "Answer as the server's assistant, in a friendly and brief way.",
    "personaggio": "Play the character described below. Stay in character, with short replies.",
    "stile": "Write a new message about the given topic, imitating the style of the sample messages "
    "(vocabulary, length, punctuation, emoji). Do not copy whole sentences.",
    "moderazione": "Judge whether the message breaks Discord's common rules (insults, hate, threats, spam, "
    "sexual content). Reply ONLY with JSON: {\"violazione\": true|false, \"motivo\": \"...\", "
    "\"gravita\": 1-5}.",
    "ticket_bozza": "Write a draft of the staff's reply to the ticket, polite and concrete. Use the knowledge "
    "base if relevant. The staff will review it before sending.",
    "ticket_utente": "Answer the user's question in the ticket using only the knowledge base. If you do not know, "
    "say that the staff will reply shortly.",
    "ticket_riassunto": "Summarize the ticket conversation for the staff in at most 6 lines: the problem, what was "
    "done, how it ended. Invent nothing and do not repeat personal data.",
    "ticket_smista": "Classify the ticket. Reply ONLY with JSON: {\"categoria\": \"...\", \"urgenza\": 1-5, "
    "\"ruolo\": \"moderatore\"|\"amministratore\"}.",
    "costruisci": "Propose the structure of a Discord server. Reply ONLY with JSON: {\"ruoli\": [\"name\"], "
    "\"categorie\": [{\"nome\": \"...\", \"canali\": [{\"nome\": \"...\", \"tipo\": \"testo\"|\"voce\"}]}]}. "
    "At most 10 roles, 6 categories, 25 channels in all. \"testo\" means a text channel, \"voce\" a voice channel.",
    "immagina": "",
}


# ---------------------------------------------------------------- helpdesk
@dataclass(frozen=True)
class ComandoNoto:
    percorso: str  # es. "mod timeout"
    descrizione: str


def elenco_comandi_per_ai(comandi: list[ComandoNoto], massimo: int = 200) -> str:
    """Registro dei comandi letto dall'AI (AI-R-027): una riga per comando, senza ID."""
    return "\n".join(f"/{c.percorso} — {c.descrizione}" for c in comandi[:massimo])


_PERCORSO = re.compile(r"/([a-z0-9\-_]+(?: [a-z0-9\-_]+){0,2})")


def comandi_citati(risposta: str, comandi: list[ComandoNoto], massimo: int = 3) -> list[ComandoNoto]:
    """I comandi veri citati nella risposta, al massimo 3, nell'ordine in cui compaiono (AI-R-028)."""
    per_percorso = {c.percorso: c for c in comandi}
    trovati: list[ComandoNoto] = []
    for m in _PERCORSO.finditer(risposta.lower()):
        parole = m.group(1).split()
        for n in range(len(parole), 0, -1):
            c = per_percorso.get(" ".join(parole[:n]))
            if c is not None:
                if c not in trovati:
                    trovati.append(c)
                break
        if len(trovati) >= massimo:
            break
    return trovati


# Comandi di configurazione: il pannello web ha la pagina giusta (AI-R-028, §25.27).
GRUPPI_CONFIGURAZIONE = frozenset({"admin-bot", "admin-ai", "admin-moduli", "admin-ruoli"})
PAGINE_PANNELLO = (  # dal percorso più preciso al più generico
    ("admin-ai", "ai"), ("admin-bot premium aspetto", "aspetto"), ("admin-bot premium marchio", "marchio"),
    ("admin-bot premium", "premium"),
)


def link_configurazione(url_pannello: str, guild_id: int | None, citati: list[ComandoNoto]) -> str | None:
    """
    L'indirizzo della pagina del pannello dove si fa ciò che spiega il primo comando di configurazione
    citato (altrimenti la pagina del server). None senza pannello, senza server o senza comandi di
    configurazione tra quelli citati.
    """
    if not url_pannello or guild_id is None:
        return None
    for c in citati:
        if c.percorso.split(" ")[0] not in GRUPPI_CONFIGURAZIONE:
            continue
        pagina = next((p for prefisso, p in PAGINE_PANNELLO if c.percorso == prefisso or c.percorso.startswith(prefisso + " ")), "")
        return "/".join(p for p in (url_pannello.rstrip("/"), "server", str(guild_id), pagina) if p)[:512]
    return None


# ---------------------------------------------------------------- JSON dalle risposte
def estrai_json(testo: str) -> dict | None:
    """Il primo oggetto JSON nella risposta (i modelli a volte aggiungono testo o ```)."""
    inizio, fine = testo.find("{"), testo.rfind("}")
    if inizio < 0 or fine <= inizio:
        return None
    try:
        dati = carica_json(testo[inizio : fine + 1])
    except ValueError:
        return None
    return dati if isinstance(dati, dict) else None


@dataclass(frozen=True)
class PropostaServer:
    ruoli: tuple[str, ...]
    categorie: tuple[tuple[str, tuple[tuple[str, str], ...]], ...]  # (nome, ((canale, tipo), ...))

    @property
    def canali_totali(self) -> int:
        return sum(len(c) for _, c in self.categorie)


def _lista(valore) -> list:
    """Il valore come elenco: un testo solo diventa un elenco di uno, il resto (numeri, oggetti) niente."""
    if isinstance(valore, list):
        return valore
    return [valore] if isinstance(valore, str) else []


_NOME_CANALE = re.compile(r"[^a-z0-9\-_àèéìòù]+")


def leggi_proposta_server(testo: str) -> PropostaServer | None:
    """Proposta dell'AI resa sicura: tetti (10 ruoli, 6 categorie, 25 canali), nomi corti e puliti."""
    dati = estrai_json(testo)
    if not dati:
        return None
    ruoli = tuple(str(r).strip()[:100] for r in _lista(dati.get("ruoli")) if str(r).strip())[:10]
    categorie = []
    totale = 0
    for cat in _lista(dati.get("categorie"))[:6]:
        if not isinstance(cat, dict):
            continue
        nome_cat = str(cat.get("nome") or "").strip()[:100]
        canali = []
        for ch in _lista(cat.get("canali")):
            if totale >= 25 or not isinstance(ch, dict):
                break
            nome = _NOME_CANALE.sub("-", str(ch.get("nome") or "").lower()).strip("-")[:100]
            tipo = "voce" if str(ch.get("tipo")).lower() in ("voce", "voice", "vocale") else "testo"
            if nome:
                canali.append((nome, tipo))
                totale += 1
        if nome_cat:
            categorie.append((nome_cat, tuple(canali)))
    if not ruoli and not categorie:
        return None
    return PropostaServer(ruoli=ruoli, categorie=tuple(categorie))


@dataclass(frozen=True)
class Giudizio:
    violazione: bool
    motivo: str
    gravita: int


def leggi_giudizio(testo: str) -> Giudizio | None:
    dati = estrai_json(testo)
    if not dati or "violazione" not in dati:
        return None
    try:
        gravita = max(1, min(5, int(dati.get("gravita") or 1)))
    except (TypeError, ValueError):
        gravita = 1
    violazione = dati["violazione"]
    if isinstance(violazione, str):
        violazione = violazione.strip().lower() in ("true", "si", "sì", "yes", "1")
    return Giudizio(bool(violazione), str(dati.get("motivo") or "")[:300], gravita)
