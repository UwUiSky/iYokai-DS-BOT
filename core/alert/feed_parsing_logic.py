"""
core/alert/feed_parsing_logic.py
================================
Logica pura di Custom RSS/Alert (SPEC.md §10.3, §10.7, §10.8).
Decisione tecnica presa per questa sezione: lo schema originale
chiedeva EventSub (Twitch) e PubSubHubbub (YouTube), entrambi
webhook PUSH — richiedono un endpoint HTTPS pubblico raggiungibile
da Twitch/Google, che questo bot non ha (nessun server web, verificato
prima di scrivere questo file — solo un client Gateway Discord).
Aggiungerlo significherebbe dominio, certificato TLS, apertura di
una porta sulla VM: un cambio di infrastruttura, non solo di codice.

Invece: POLLING periodico (stesso principio già usato per Memory
Guard, Event Log Retention, Escalation), su feed RSS/Atom che
YouTube e Reddit espongono NATIVAMENTE, senza bisogno di nessuna
chiave API:
  - YouTube: https://www.youtube.com/feeds/videos.xml?channel_id=XXX
  - Reddit:  https://www.reddit.com/r/nomesubreddit/new/.rss
             https://www.reddit.com/user/nomeutente/.rss
Un URL RSS/Atom qualsiasi (§10.8) funziona con lo stesso identico
meccanismo — YouTube e Reddit non sono casi speciali, sono solo due
fonti che già parlano RSS/Atom.

Nessuna rete qui dentro: il download del feed vive nel cog (aiohttp,
già disponibile tramite discord.py), qui solo il parsing del testo
XML già scaricato e la logica di "cos'è nuovo".
Dipende da: core/base/template_renderer.py (SEC-6)
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree as ET

from core.template_renderer import render_template

ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}
MEDIA_NS = "{http://search.yahoo.com/mrss/}"
MAX_DESCRIZIONE_VOCE = 300
MAX_URL_MINIATURA = 300
_TAG_HTML = re.compile(r"<[^>]*>")


def pulisci_descrizione(testo: str, massimo: int = MAX_DESCRIZIONE_VOCE) -> str:
    """Testo di un feed senza tag HTML, a una riga, tagliato (ALR-023). Il testo viene da fuori: mai fidarsi."""
    senza_tag = _TAG_HTML.sub(" ", html.unescape(testo or ""))
    pulito = " ".join(senza_tag.split())
    return pulito if len(pulito) <= massimo else pulito[: massimo - 1] + "…"


def _miniatura_valida(url: str) -> str:
    url = (url or "").strip()
    if len(url) > MAX_URL_MINIATURA or not url.startswith(("https://", "http://")) or any(c.isspace() for c in url):
        return ""
    return url


@dataclass(frozen=True)
class FeedEntry:
    entry_id: str
    title: str
    link: str
    published: datetime | None = None  # M 11.5: sempre con fuso, oppure None
    thumbnail: str = ""  # ALR-023: miniatura (solo http/https, già tagliata)
    description: str = ""  # ALR-023: descrizione già ripulita da tag e tagliata


def _data_o_none(testo: str) -> datetime | None:
    """Data di pubblicazione (RFC 822 dei feed RSS o ISO 8601 di Atom) con fuso; None se illeggibile."""
    if not testo:
        return None
    try:
        data = parsedate_to_datetime(testo)
    except (TypeError, ValueError, IndexError):
        try:
            data = datetime.fromisoformat(testo)
        except ValueError:
            return None
    if data.tzinfo is None:
        data = data.replace(tzinfo=timezone.utc)
    return data


_HA_DICHIARAZIONI = re.compile(r"<!\s*(DOCTYPE|ENTITY)", re.IGNORECASE)


def parse_feed(xml_text: str) -> list[FeedEntry]:
    """
    Analizza sia RSS 2.0 (<rss><channel><item>) sia Atom
    (<feed><entry>) — le due famiglie di formati che coprono
    praticamente ogni fonte RSS reale, incluse quelle native di
    YouTube e Reddit (entrambe Atom). Un feed malformato o di un
    formato non riconosciuto restituisce una lista vuota, non
    solleva — un feed esterno rotto non deve far fallire il ciclo di
    polling per tutti gli altri feed configurati.
    """
    if _HA_DICHIARAZIONI.search(xml_text):
        return []  # i feed veri non usano DOCTYPE: niente entità annidate né esterne
    try:
        root = ET.fromstring(xml_text)  # nosec B314 — DOCTYPE ed ENTITY già scartati sopra
    except ET.ParseError:
        return []

    tag_pulito = root.tag.rsplit("}", 1)[-1]
    if tag_pulito == "rss":
        return _parse_rss(root)
    if tag_pulito == "feed":
        return _parse_atom(root)
    return []


def _testo_o_default(elemento, default: str = "") -> str:
    if elemento is None or elemento.text is None:
        return default
    return elemento.text.strip()


def _miniatura_rss(item: ET.Element) -> str:
    for tag in (f"{MEDIA_NS}thumbnail", f"{MEDIA_NS}content", "enclosure"):
        el = item.find(tag)
        if el is not None and _miniatura_valida(el.get("url", "")):
            tipo = el.get("type", "")
            if tag != "enclosure" or tipo.startswith("image/"):
                return el.get("url", "").strip()
    return ""


def _miniatura_atom(entry: ET.Element) -> str:
    el = entry.find(f"{MEDIA_NS}group/{MEDIA_NS}thumbnail")
    return _miniatura_valida(el.get("url", "")) if el is not None else ""


def _parse_rss(root: ET.Element) -> list[FeedEntry]:
    canale = root.find("channel")
    if canale is None:
        return []

    voci = []
    for item in canale.findall("item"):
        link = _testo_o_default(item.find("link"))
        entry_id = _testo_o_default(item.find("guid")) or link
        if not entry_id:
            continue  # senza un ID univoco non possiamo distinguerlo dai già visti
        voci.append(
            FeedEntry(
                entry_id=entry_id,
                title=_testo_o_default(item.find("title"), "(senza titolo)"),
                link=link,
                published=_data_o_none(_testo_o_default(item.find("pubDate"))),
                thumbnail=_miniatura_rss(item),
                description=pulisci_descrizione(_testo_o_default(item.find("description"))),
            )
        )
    return voci


def _parse_atom(root: ET.Element) -> list[FeedEntry]:
    voci = []
    for entry in root.findall("atom:entry", ATOM_NS):
        link_el = entry.find("atom:link", ATOM_NS)
        link = link_el.get("href", "") if link_el is not None else ""
        entry_id = _testo_o_default(entry.find("atom:id", ATOM_NS)) or link
        if not entry_id:
            continue
        voci.append(
            FeedEntry(
                entry_id=entry_id,
                title=_testo_o_default(entry.find("atom:title", ATOM_NS), "(senza titolo)"),
                link=link,
                published=_data_o_none(
                    _testo_o_default(entry.find("atom:published", ATOM_NS))
                    or _testo_o_default(entry.find("atom:updated", ATOM_NS))
                ),
                thumbnail=_miniatura_atom(entry),
                description=pulisci_descrizione(
                    _testo_o_default(entry.find(f"{MEDIA_NS}group/{MEDIA_NS}description"))
                    or _testo_o_default(entry.find("atom:summary", ATOM_NS))
                ),
            )
        )
    return voci


def data_piu_recente(entries: list[FeedEntry]) -> datetime | None:
    date = [e.published for e in entries if e.published is not None]
    return max(date) if date else None


def find_new_entries(
    entries: list[FeedEntry],
    last_seen_entry_id: str | None,
    last_seen_published: datetime | None = None,
) -> list[FeedEntry]:
    """
    Voci NUOVE dall'ultimo controllo, nell'ordine del feed (di
    solito più recente per primo), fino a incontrare l'ultimo ID già
    visto.

    last_seen_entry_id=None (primo controllo mai fatto su questo
    feed) restituisce SEMPRE lista vuota: altrimenti il primo
    controllo pubblicherebbe l'intero storico del feed in un colpo
    solo, spammando il canale configurato — il chiamante deve solo
    memorizzare l'ID più recente come "visto", senza pubblicare
    nulla la prima volta.
    """
    if last_seen_entry_id is None:
        return []

    if all(e.entry_id != last_seen_entry_id for e in entries):
        # M 11.5 (REVIEW §4): l'ultimo elemento visto non c'e' piu' nel
        # feed (cancellato o uscito dalla finestra). Senza questa
        # protezione si ripubblicherebbe tutto: valgono solo le voci con
        # data piu' recente dell'ultima pubblicata. Senza una data
        # ricordata (righe vecchie) non si pubblica nulla.
        if last_seen_published is None:
            return []
        return [
            e for e in entries if e.published is not None and e.published > last_seen_published
        ]

    nuove = []
    for entry in entries:
        if entry.entry_id == last_seen_entry_id:
            break
        nuove.append(entry)
    return nuove


def render_alert_message(template: str, label: str, title: str, link: str, extra: dict[str, str] | None = None) -> str:
    """
    Sostituisce {label}/{title}/{link} nel template personalizzabile
    (SPEC.md §10.9). Usa render_template (SEC-6), non str.format: un
    template come "{title:>999999999}" con str.format allocherebbe
    circa 1GB di RAM e farebbe crollare l'intero processo. Un
    placeholder sconosciuto nel template (typo dell'utente, es.
    {titolo} invece di {title}) non deve far fallire l'invio
    dell'alert — meglio un messaggio col template originale lasciato
    così com'è (il typo resta visibile, l'utente lo nota e lo
    corregge) che nessun messaggio.
    """
    valori = {"label": label, "title": title, "link": link, **(extra or {})}
    return render_template(template, valori)
