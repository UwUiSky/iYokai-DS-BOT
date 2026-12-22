"""
core/automod/automod_advanced_logic.py
======================================
Logica PURA (nessuna dipendenza da discord.py, nessun I/O) dei
filtri AutoMod lato bot che l'AutoMod nativo di Discord non sa fare
da solo (SPEC.md §6.3-§6.10): anti-link generico, anti-spam
(messaggi/emoji/sticker/allegati), anti-caps, anti-zalgo,
anti-mass-mention.

Perché lato bot e non regole native: §6.1/§6.2 (parole vietate,
inviti) usano l'AutoMod nativo (core/automod/automod_sync.py) perché Discord
lo supporta nativamente con trigger keyword/regex. I filtri qui sotto
non hanno un trigger nativo equivalente (soglie percentuali di
maiuscole, unicode zalgo, conteggi per-tipo-di-contenuto ripetuti nel
tempo) — vanno quindi calcolati leggendo il messaggio nel bot.

Tenuta separata da ogni chiamata a Discord/DB apposta: testabile con
semplici input/output, senza mock di discord.py o del database.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field

from core.allegati_tipo_logic import estensioni_di
from core.url_host import URL_NEL_TESTO as _URL_PATTERN
from core.url_host import estrai_host, pulisci

# Soglia di segni diacritici combinanti (unicode categoria Mn/Me/Mc)
# oltre la quale un testo è considerato "zalgo". Valore scelto per
# inferenza (non specificato dall'utente): il testo normale (accenti
# italiani, emoji con modificatori) non supera mai qualche unità,
# mentre lo zalgo tipico ne accumula decine anche su poche lettere.
ZALGO_COMBINING_THRESHOLD = 8


def normalize_domain(text: str) -> str:
    """
    Riduce un indirizzo o un dominio al solo nome host, come lo legge un
    browser (core/moderazione/url_host.py), senza il "www." iniziale. Usata
    sia per i link dei messaggi sia per le voci che l'admin mette in lista,
    così si confrontano uguali. Restituisce "" se non c'è un host leggibile.
    """
    return estrai_host(text.strip()).removeprefix("www.")


def extract_domains(text: str) -> tuple[str, ...]:
    """
    Estrae il nome host (vedi normalize_domain) di ogni URL http/https
    trovato nel testo. Un testo senza link restituisce una tupla
    vuota.
    """
    domini = []
    for match in _URL_PATTERN.findall(pulisci(text)):
        host = normalize_domain(match)
        if host:
            domini.append(host)
    return tuple(domini)


def _in_lista(dominio: str, lista: set[str]) -> bool:
    """True se il dominio è in lista, lui o un dominio che lo contiene
    (`sub.evil.com` è coperto dalla voce `evil.com`)."""
    parti = dominio.split(".")
    return any(".".join(parti[indice:]) in lista for indice in range(len(parti)))


def is_link_violation(
    domains: tuple[str, ...],
    mode: str,
    whitelist: tuple[str, ...],
    blacklist: tuple[str, ...],
) -> bool:
    """
    `mode` è "off" (mai in violazione), "whitelist" (in violazione
    se ALMENO UN dominio non è nella whitelist — modalità
    restrittiva: blocca tutto tranne quanto elencato) o "blacklist"
    (in violazione se ALMENO UN dominio è nella blacklist). Una voce
    di lista copre anche i suoi sottodomini.
    """
    if not domains or mode == "off":
        return False
    normalizzati = [normalize_domain(d) for d in domains]
    if mode == "whitelist":
        insieme = {normalize_domain(d) for d in whitelist} - {""}
        return any(not _in_lista(d, insieme) for d in normalizzati)
    if mode == "blacklist":
        insieme = {normalize_domain(d) for d in blacklist} - {""}
        return any(_in_lista(d, insieme) for d in normalizzati)
    return False


def is_caps_violation(text: str, threshold_percent: int, min_length: int) -> bool:
    """
    Considera solo i caratteri ALFABETICI per il calcolo della
    percentuale (numeri, punteggiatura ed emoji non contano né a
    favore né contro) — altrimenti un messaggio come "!!!!!!!" o
    "123456" risulterebbe "100% maiuscolo" senza contenere una sola
    lettera vera.
    """
    lettere = [c for c in text if c.isalpha()]
    if len(lettere) < min_length:
        return False
    maiuscole = sum(1 for c in lettere if c.isupper())
    return (maiuscole / len(lettere)) * 100 >= threshold_percent


def conta_spoiler(text: str) -> int:
    """Quanti pezzi nascosti con ||testo|| ci sono (un'apertura e una chiusura fanno uno)."""
    return text.count("||") // 2


def is_text_shape_violation(valore: int, massimo: int) -> bool:
    """AMD-002/003/005: massimo 0 = filtro spento; si viola solo oltre il massimo."""
    return massimo > 0 and valore > massimo


def is_zalgo_violation(text: str) -> bool:
    combinanti = sum(1 for c in text if unicodedata.combining(c) != 0)
    return combinanti >= ZALGO_COMBINING_THRESHOLD


def is_mass_mention_violation(mention_count: int, max_mentions: int) -> bool:
    return mention_count > max_mentions


def is_emoji_spam_violation(emoji_count: int, max_emoji: int) -> bool:
    return emoji_count > max_emoji


def is_rate_violation(count_in_window: int, max_count: int) -> bool:
    """
    Usata sia per anti-spam messaggi che per sticker/allegati: il
    chiamante ha già calcolato `count_in_window` (quanti eventi di
    quel tipo nella finestra temporale configurata, INCLUSO quello
    corrente) tramite core.automod_rate_tracker — questa funzione
    resta pura, la finestra mobile con lo stato nel tempo vive altrove.
    """
    return count_in_window > max_count


@dataclass(frozen=True)
class MessageSignals:
    """Tutto quello che serve valutare, già estratto dal messaggio reale."""

    content: str
    mention_count: int = 0
    emoji_count: int = 0
    attachment_count: int = 0
    sticker_count: int = 0
    recent_message_count: int = 1
    recent_attachment_count: int = 0
    recent_sticker_count: int = 0
    # AMD-001/006/007/022/023/024
    ripetuti: int = 1
    recent_link_count: int = 0
    recent_mention_count: int = 0
    nomi_allegati: tuple[str, ...] = ()
    channel_id: int = 0
    # AMD-019: testo degli embed (anteprime dei link). Conta solo per i filtri
    # dei link, mai per forma, maiuscole o lunghezza: il titolo di un'anteprima
    # non l'ha scritto l'utente.
    testo_embed: str = ""
    # AMD-023: allegati o embed dentro un inoltro (un'immagine inoltrata è media).
    media_inoltrati: int = 0
    # Inoltri, sondaggi, bottoni e indirizzi degli embed: solo per i filtri dei link (core/automod/automod_link_fonti.py).
    testo_link: str = ""


# Quanti domini al massimo in ciascuna lista link (whitelist, blacklist):
# la lista è salvata e riletta a ogni messaggio.
MAX_DOMINI_LISTA = 100


@dataclass(frozen=True)
class AntiLinkConfig:
    mode: str = "off"  # "off" | "whitelist" | "blacklist"
    whitelist: tuple[str, ...] = ()
    blacklist: tuple[str, ...] = ()


@dataclass(frozen=True)
class RateFilterConfig:
    enabled: bool = False
    max_count: int = 5
    window_seconds: int = 10


@dataclass(frozen=True)
class ThresholdFilterConfig:
    enabled: bool = False
    max_count: int = 5


@dataclass(frozen=True)
class CapsFilterConfig:
    enabled: bool = False
    threshold_percent: int = 70
    min_length: int = 10


@dataclass(frozen=True)
class CaloreConfig:
    """Calore (AMD-068/069/072): ogni regola dà punti, i punti calano, alla soglia scattano le azioni del server."""

    attivo: bool = False
    soglia: int = 100
    calo_per_minuto: int = 5
    fermo_minuti: int = 0  # 0 = il canale fermo non pesa di più
    fermo_peso: int = 2
    timeout_secondi: int = 600  # 0 = nessun timeout
    warn: bool = True


@dataclass(frozen=True)
class AutomodAdvancedConfig:
    """Configurazione completa dei filtri §6.3-§6.10 per un server."""

    anti_link: AntiLinkConfig = field(default_factory=AntiLinkConfig)
    anti_spam_messages: RateFilterConfig = field(default_factory=RateFilterConfig)
    anti_spam_emoji: ThresholdFilterConfig = field(default_factory=ThresholdFilterConfig)
    anti_spam_sticker: RateFilterConfig = field(default_factory=RateFilterConfig)
    anti_caps: CapsFilterConfig = field(default_factory=CapsFilterConfig)
    anti_zalgo_enabled: bool = False
    anti_phishing_enabled: bool = False
    # SIC-042: categorie del phishing con interruttore proprio.
    phishing_accorciatori: bool = False
    phishing_inviti_adulti: bool = False
    # AMD-031: categorie di siti bloccate (ip_logger, adulti, malware); vuoto = nessuna.
    phishing_siti: tuple[str, ...] = ()
    # AMD-030: «Link pericolosi». 0 = spento, 1 = solo i pericolosi, 2 = anche i sospetti (core/moderazione/controllo_link.py).
    link_pericolosi: int = 0
    # SIC-041: sanzione in più sul phishing ("" = spenta, poi timeout, kick o ban).
    phishing_azione_extra: str = ""
    # AMD-002/003/005: 0 = filtro spento.
    max_a_capo: int = 0
    max_lunghezza: int = 0
    max_spoiler: int = 0
    anti_mass_mention: ThresholdFilterConfig = field(default_factory=ThresholdFilterConfig)
    anti_attachment_spam: RateFilterConfig = field(default_factory=RateFilterConfig)
    # AMD-001: stesso testo mandato più di N volte di fila (0 = spento).
    max_ripetuti: int = 0
    # AMD-004: messaggio di testo più corto di N caratteri (0 = spento).
    min_caratteri: int = 0
    # AMD-006/007: link e menzioni contati nel tempo, su più messaggi.
    link_nel_tempo: RateFilterConfig = field(default_factory=RateFilterConfig)
    menzioni_nel_tempo: RateFilterConfig = field(default_factory=RateFilterConfig)
    # AMD-019/020: i filtri di testo leggono anche embed e messaggi inoltrati.
    controlla_embed: bool = False
    controlla_inoltrati: bool = False
    # AMD-022: estensioni di file vietate (senza punto, minuscole).
    estensioni_vietate: tuple[str, ...] = ()
    # B3: programmi, script, collegamenti, pagine attive e file travestiti (core/automod/automod_file_logic.py).
    file_pericolosi: bool = True
    # AMD-023/024: canali solo media e canali senza allegati.
    canali_solo_media: tuple[int, ...] = ()
    canali_senza_allegati: tuple[int, ...] = ()
    # AMD-068/069/072: punteggio «calore».
    calore: CaloreConfig = field(default_factory=CaloreConfig)


# Nomi delle violazioni possibili — usati come chiave sia per
# `evaluate_message_violations` che per la configurazione delle
# azioni (SPEC.md §6.13, core.repositories.automod_advanced_repo).
VIOLATION_ANTI_LINK = "anti_link"
VIOLATION_SPAM_MESSAGES = "anti_spam_messages"
VIOLATION_SPAM_EMOJI = "anti_spam_emoji"
VIOLATION_SPAM_STICKER = "anti_spam_sticker"
VIOLATION_CAPS = "anti_caps"
VIOLATION_ZALGO = "anti_zalgo"
VIOLATION_MASS_MENTION = "anti_mass_mention"
VIOLATION_ATTACHMENT_SPAM = "anti_attachment_spam"
VIOLATION_PHISHING = "anti_phishing"
VIOLATION_A_CAPO = "anti_a_capo"
VIOLATION_LUNGHEZZA = "anti_lunghezza"
VIOLATION_SPOILER = "anti_spoiler"
VIOLATION_ACCORCIATORI = "anti_accorciatori"
VIOLATION_SITI_PERICOLOSI = "anti_siti_pericolosi"
VIOLATION_LINK_PERICOLOSI = "anti_link_pericolosi"  # AMD-030: giudicata da core/moderazione/controllo_link.py (rete), non da evaluate_message_violations
VIOLATION_INVITI_ADULTI = "anti_inviti_adulti"
VIOLATION_RIPETUTI = "anti_ripetuti"
VIOLATION_CORTO = "anti_corto"
VIOLATION_LINK_TEMPO = "anti_link_tempo"
VIOLATION_MENZIONI_TEMPO = "anti_menzioni_tempo"
VIOLATION_ESTENSIONI = "anti_estensioni"
VIOLATION_SOLO_MEDIA = "solo_media"
VIOLATION_SENZA_ALLEGATI = "senza_allegati"
VIOLATION_FILE_PERICOLOSI = "anti_file_pericolosi"  # giudicata da core/automod/automod_file_service.py (byte)

ALL_VIOLATIONS = (
    VIOLATION_ANTI_LINK,
    VIOLATION_SPAM_MESSAGES,
    VIOLATION_SPAM_EMOJI,
    VIOLATION_SPAM_STICKER,
    VIOLATION_CAPS,
    VIOLATION_ZALGO,
    VIOLATION_MASS_MENTION,
    VIOLATION_ATTACHMENT_SPAM,
    VIOLATION_PHISHING,
    VIOLATION_A_CAPO,
    VIOLATION_LUNGHEZZA,
    VIOLATION_SPOILER,
    VIOLATION_ACCORCIATORI,
    VIOLATION_SITI_PERICOLOSI,
    VIOLATION_LINK_PERICOLOSI,
    VIOLATION_INVITI_ADULTI,
    VIOLATION_RIPETUTI,
    VIOLATION_CORTO,
    VIOLATION_LINK_TEMPO,
    VIOLATION_MENZIONI_TEMPO,
    VIOLATION_ESTENSIONI,
    VIOLATION_SOLO_MEDIA,
    VIOLATION_SENZA_ALLEGATI,
    VIOLATION_FILE_PERICOLOSI,
)

MAX_ESTENSIONI = 50


def estensione(nome_file: str) -> str:
    """L'estensione di un file, minuscola e senza punto ('' se non c'è)."""
    estensioni = estensioni_di(nome_file)
    return estensioni[-1] if estensioni else ""


def pulisci_estensioni(testo: str) -> tuple[str, ...]:
    """Elenco di estensioni scritto dall'admin («exe, .bat scr») -> tupla pulita, senza doppioni, con tetto."""
    visti: list[str] = []
    for pezzo in testo.replace(",", " ").split():
        voce = pezzo.strip().lstrip(".").lower()[:16]
        if voce and voce.isalnum() and voce not in visti:
            visti.append(voce)
    return tuple(visti[:MAX_ESTENSIONI])

# Azioni di partenza quando il server non ha scelto: il phishing viene di solito da un account rubato,
# quindi oltre a cancellare il messaggio si ferma l'account (timeout).
AZIONI_DI_PARTENZA = {VIOLATION_PHISHING: ("delete", "mute"), VIOLATION_LINK_PERICOLOSI: ("delete", "warn")}
AZIONI_DI_PARTENZA_GENERALI = ("delete",)


def evaluate_message_violations(
    signals: MessageSignals, config: AutomodAdvancedConfig, lista_phishing: frozenset[str] = frozenset()
) -> tuple[str, ...]:
    """
    Valuta TUTTI i filtri e restituisce le violazioni scattate, in
    ordine fisso (quello di ALL_VIOLATIONS) — un messaggio può
    violare più filtri insieme (es. tutto maiuscolo E con un link
    non in whitelist), il chiamante decide come combinare le azioni.
    """
    from core.phishing_logic import domini_nel_testo, e_accorciatore, e_phishing, e_sito_pericoloso  # qui, perche' phishing_logic importa questo file

    violazioni = []

    testo_link = "\n".join(p for p in (signals.content, signals.testo_embed, signals.testo_link) if p)
    domini = extract_domains(testo_link)
    if is_link_violation(domini, config.anti_link.mode, config.anti_link.whitelist, config.anti_link.blacklist):
        violazioni.append(VIOLATION_ANTI_LINK)

    if config.anti_phishing_enabled and e_phishing(
        domini_nel_testo(testo_link), lista_phishing, consentiti=config.anti_link.whitelist
    ):
        violazioni.append(VIOLATION_PHISHING)

    if config.phishing_accorciatori and e_accorciatore(
        domini_nel_testo(testo_link), consentiti=config.anti_link.whitelist
    ):
        violazioni.append(VIOLATION_ACCORCIATORI)

    if config.phishing_siti and e_sito_pericoloso(
        domini_nel_testo(testo_link), config.phishing_siti, consentiti=config.anti_link.whitelist
    ):
        violazioni.append(VIOLATION_SITI_PERICOLOSI)

    if is_text_shape_violation(signals.content.count("\n"), config.max_a_capo):
        violazioni.append(VIOLATION_A_CAPO)

    if is_text_shape_violation(len(signals.content), config.max_lunghezza):
        violazioni.append(VIOLATION_LUNGHEZZA)

    if is_text_shape_violation(conta_spoiler(signals.content), config.max_spoiler):
        violazioni.append(VIOLATION_SPOILER)

    if config.anti_spam_messages.enabled and is_rate_violation(
        signals.recent_message_count, config.anti_spam_messages.max_count
    ):
        violazioni.append(VIOLATION_SPAM_MESSAGES)

    if config.anti_spam_emoji.enabled and is_emoji_spam_violation(
        signals.emoji_count, config.anti_spam_emoji.max_count
    ):
        violazioni.append(VIOLATION_SPAM_EMOJI)

    if config.anti_spam_sticker.enabled and signals.sticker_count > 0 and is_rate_violation(
        signals.recent_sticker_count, config.anti_spam_sticker.max_count
    ):
        violazioni.append(VIOLATION_SPAM_STICKER)

    if config.anti_caps.enabled and is_caps_violation(
        signals.content, config.anti_caps.threshold_percent, config.anti_caps.min_length
    ):
        violazioni.append(VIOLATION_CAPS)

    if config.anti_zalgo_enabled and is_zalgo_violation(signals.content):
        violazioni.append(VIOLATION_ZALGO)

    if config.anti_mass_mention.enabled and is_mass_mention_violation(
        signals.mention_count, config.anti_mass_mention.max_count
    ):
        violazioni.append(VIOLATION_MASS_MENTION)

    if config.anti_attachment_spam.enabled and signals.attachment_count > 0 and is_rate_violation(
        signals.recent_attachment_count, config.anti_attachment_spam.max_count
    ):
        violazioni.append(VIOLATION_ATTACHMENT_SPAM)

    if config.max_ripetuti and signals.ripetuti > config.max_ripetuti:
        violazioni.append(VIOLATION_RIPETUTI)

    testo = signals.content.strip()
    if config.min_caratteri and testo and signals.attachment_count == 0 and len(testo) < config.min_caratteri:
        violazioni.append(VIOLATION_CORTO)

    if config.link_nel_tempo.enabled and domini and is_rate_violation(
        signals.recent_link_count, config.link_nel_tempo.max_count
    ):
        violazioni.append(VIOLATION_LINK_TEMPO)

    if config.menzioni_nel_tempo.enabled and signals.mention_count and is_rate_violation(
        signals.recent_mention_count, config.menzioni_nel_tempo.max_count
    ):
        violazioni.append(VIOLATION_MENZIONI_TEMPO)

    if config.estensioni_vietate and any(
        estensione(nome) in config.estensioni_vietate for nome in signals.nomi_allegati
    ):
        violazioni.append(VIOLATION_ESTENSIONI)

    e_media = signals.attachment_count or signals.sticker_count or signals.media_inoltrati or domini
    if signals.channel_id in config.canali_solo_media and not e_media:
        violazioni.append(VIOLATION_SOLO_MEDIA)

    if signals.channel_id in config.canali_senza_allegati and signals.attachment_count > 0:
        violazioni.append(VIOLATION_SENZA_ALLEGATI)

    return tuple(violazioni)
