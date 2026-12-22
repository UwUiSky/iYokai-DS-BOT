"""
core/base/embed_builder_logic.py
================================
Controllo dei limiti e costruzione dell'embed (NF-17, SPEC §22.6). Tutti i
limiti di Discord si controllano QUANDO l'admin salva, non quando Discord
rifiuta il messaggio. Funzioni pure, usate anche dal pannello web (D16).
Funzioni coperte: SPEC §22 (NF-17), catalogo #128 UTL-075, 076, 079, 081 (D69, B4); UTL-074 (r2utl: autore, link del titolo, data)
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from urllib.parse import urlparse

import discord

from core.json_sicuro import carica_json
from core.leveling_logic import colore_valido
from core.testo_con_chiave import TestoConChiave

MAX_EMBED = 50  # embed salvati per server
MAX_NOME = 32
MAX_TITOLO = 256
MAX_DESCRIZIONE = 4096
MAX_CAMPI = 25
MAX_NOME_CAMPO = 256
MAX_VALORE_CAMPO = 1024
MAX_PIEDE = 2048
MAX_AUTORE = 256
MAX_TOTALE = 6000
MAX_URL = 2000
MAX_JSON_BYTE = 1_048_576  # file JSON importato: 1 MiB
MAX_JSON_FINESTRA = 4000  # JSON incollato in una finestra
MAX_EMBED_MESSAGGIO = 10  # embed in un solo messaggio (1 + fino a 9 «altri»)
MAX_COMPONENTI_V2 = 40
MAX_TESTO_V2 = 4000
MAX_TESTO_BOTTONE = 80


@dataclass(frozen=True)
class DatiEmbed:
    title: str | None = None
    description: str | None = None
    color: str | None = None
    image_url: str | None = None
    thumbnail_url: str | None = None
    footer: str | None = None
    fields: tuple[tuple[str, str, bool], ...] = ()
    author: str | None = None  # UTL-074
    url: str | None = None  # il titolo diventa un link
    timestamp: bool = False  # data e ora dell'invio nel piede


def utente_puo_scrivere(canale, utente) -> bool:
    """Chi pubblica a nome del server deve poter vedere e scrivere nel canale scelto: non solo il bot."""
    permessi = canale.permissions_for(utente)
    return bool(permessi.view_channel and permessi.send_messages)


def lunghezza_totale(dati: DatiEmbed) -> int:
    """I caratteri che Discord conta per il tetto di 6000: titolo, descrizione, campi, piede."""
    return (
        len(dati.title or "")
        + len(dati.description or "")
        + len(dati.footer or "")
        + len(dati.author or "")
        + sum(len(n) + len(v) for n, v, _ in dati.fields)
    )


def _url_valido(url: str) -> bool:
    if len(url) > MAX_URL or any(c.isspace() or ord(c) < 32 for c in url):
        return False  # spazi e a-capo: Discord li taglia o li rifiuta, e nei log fanno confusione
    analizzato = urlparse(url)
    return analizzato.scheme in ("http", "https") and bool(analizzato.hostname) and not analizzato.username


def valida(dati: DatiEmbed) -> list[TestoConChiave]:
    """Gli errori (testi con chiave: in italiano come stringa, `in_lingua` li traduce) che impedirebbero a Discord di accettare l'embed; vuoto = va bene."""
    errori: list[TestoConChiave] = []
    if not (dati.title or dati.description or dati.fields or dati.image_url or dati.thumbnail_url):
        errori.append(TestoConChiave("embedb_err_vuoto"))
    if dati.title and len(dati.title) > MAX_TITOLO:
        errori.append(TestoConChiave("embedb_err_titolo", massimo=MAX_TITOLO))
    if dati.description and len(dati.description) > MAX_DESCRIZIONE:
        errori.append(TestoConChiave("embedb_err_descrizione", massimo=MAX_DESCRIZIONE))
    if dati.footer and len(dati.footer) > MAX_PIEDE:
        errori.append(TestoConChiave("embedb_err_piede", massimo=MAX_PIEDE))
    if dati.author and len(dati.author) > MAX_AUTORE:
        errori.append(TestoConChiave("embedb_err_autore", massimo=MAX_AUTORE))
    if dati.url and not _url_valido(dati.url):
        errori.append(TestoConChiave("embedb_err_link_titolo", massimo=MAX_URL))
    if len(dati.fields) > MAX_CAMPI:
        errori.append(TestoConChiave("embedb_err_campi", massimo=MAX_CAMPI))
    for numero, (nome, valore, _) in enumerate(dati.fields, start=1):
        if not nome.strip() or not valore.strip():
            errori.append(TestoConChiave("embedb_err_campo_vuoto", n=numero))
        if len(nome) > MAX_NOME_CAMPO:
            errori.append(TestoConChiave("embedb_err_campo_nome", n=numero, massimo=MAX_NOME_CAMPO))
        if len(valore) > MAX_VALORE_CAMPO:
            errori.append(TestoConChiave("embedb_err_campo_valore", n=numero, massimo=MAX_VALORE_CAMPO))
    if dati.color is not None and colore_valido(dati.color) is None:
        errori.append(TestoConChiave("ruoli_strumenti_colore_formato"))
    for etichetta, url in (("immagine", dati.image_url), ("miniatura", dati.thumbnail_url)):
        if url and not _url_valido(url):
            errori.append(TestoConChiave("embedb_err_indirizzo", cosa=TestoConChiave(f"embedb_cosa_{etichetta}"), massimo=MAX_URL))
    if lunghezza_totale(dati) > MAX_TOTALE:
        errori.append(TestoConChiave("embedb_err_totale", massimo=MAX_TOTALE))
    return errori


def costruisci(dati: DatiEmbed) -> discord.Embed:
    """L'embed vero. Chiamare solo dopo `valida`."""
    colore = colore_valido(dati.color) if dati.color else None
    embed = discord.Embed(
        title=dati.title or None,
        description=dati.description or None,
        url=dati.url or None,
        colour=int(colore[1:], 16) if colore else discord.Colour.blurple(),
    )
    for nome, valore, inline in dati.fields:
        embed.add_field(name=nome, value=valore, inline=inline)
    if dati.image_url:
        embed.set_image(url=dati.image_url)
    if dati.thumbnail_url:
        embed.set_thumbnail(url=dati.thumbnail_url)
    if dati.footer:
        embed.set_footer(text=dati.footer)
    if dati.author:
        embed.set_author(name=dati.author)
    if dati.timestamp:
        embed.timestamp = discord.utils.utcnow()
    return embed


def a_json(dati: DatiEmbed) -> str:
    return json.dumps(
        {
            "title": dati.title,
            "description": dati.description,
            "color": dati.color,
            "image_url": dati.image_url,
            "thumbnail_url": dati.thumbnail_url,
            "footer": dati.footer,
            "author": dati.author,
            "url": dati.url,
            "timestamp": dati.timestamp,
            "fields": [[n, v, i] for n, v, i in dati.fields],
        },
        ensure_ascii=False,
    )


def da_json(dati: dict) -> DatiEmbed:
    return DatiEmbed(
        title=dati.get("title"),
        description=dati.get("description"),
        color=dati.get("color"),
        image_url=dati.get("image_url"),
        thumbnail_url=dati.get("thumbnail_url"),
        footer=dati.get("footer"),
        author=dati.get("author"),
        url=dati.get("url"),
        timestamp=bool(dati.get("timestamp", False)),
        fields=tuple((str(n), str(v), bool(i)) for n, v, i in dati.get("fields", [])),
    )


def _colore_testo(valore) -> str | None:
    if isinstance(valore, int) and 0 <= valore <= 0xFFFFFF:
        return f"#{valore:06X}"
    return valore if isinstance(valore, str) else None


def da_json_discord(d: dict) -> DatiEmbed:
    """L'embed nel formato dei messaggi di Discord (title, color intero, fields con name/value, image.url...)."""
    campi = tuple(
        (str(c.get("name", "")), str(c.get("value", "")), bool(c.get("inline", False)))
        for c in d.get("fields", []) if isinstance(c, dict)
    )
    return DatiEmbed(
        title=d.get("title"), description=d.get("description"), color=_colore_testo(d.get("color")),
        image_url=(d.get("image") or {}).get("url") if isinstance(d.get("image"), dict) else None,
        thumbnail_url=(d.get("thumbnail") or {}).get("url") if isinstance(d.get("thumbnail"), dict) else None,
        footer=(d.get("footer") or {}).get("text") if isinstance(d.get("footer"), dict) else None,
        fields=campi,
        author=(d.get("author") or {}).get("name") if isinstance(d.get("author"), dict) else None,
        url=d.get("url") if isinstance(d.get("url"), str) else None,
        timestamp=bool(d.get("timestamp")),
    )


def da_testo_json(testo: str) -> tuple[DatiEmbed | None, TestoConChiave | None]:
    """(dati, errore). Accetta il formato di iYokai e quello di Discord, anche dentro «embeds»: [...]."""
    if len(testo.encode("utf-8")) > MAX_JSON_BYTE:
        return None, TestoConChiave("embedb_err_json_grande")
    try:
        d = carica_json(testo)
    except ValueError:
        return None, TestoConChiave("embedb_err_json_non_valido")
    if isinstance(d, dict) and isinstance(d.get("embeds"), list) and d["embeds"]:
        d = d["embeds"][0]
    if not isinstance(d, dict):
        return None, TestoConChiave("embedb_err_json_oggetto")
    try:
        if "fields" in d and d["fields"] and isinstance(d["fields"][0], (list, tuple)):
            return da_json(d), None
        return da_json_discord(d), None
    except (TypeError, ValueError, AttributeError):
        return None, TestoConChiave("embedb_err_json_campi")


def embed_di_discord_a_dati(embed: discord.Embed) -> DatiEmbed:
    return da_json_discord(embed.to_dict())


def valida_gruppo(gruppo: list[DatiEmbed]) -> list[TestoConChiave]:
    """Più embed in un messaggio: al massimo 10, e 6.000 caratteri IN TUTTO (non per embed)."""
    errori: list[str] = []
    if len(gruppo) > MAX_EMBED_MESSAGGIO:
        errori.append(TestoConChiave("embedb_err_messaggio_embed", massimo=MAX_EMBED_MESSAGGIO))
    if sum(lunghezza_totale(d) for d in gruppo) > MAX_TOTALE:
        errori.append(TestoConChiave("embedb_err_messaggio_totale", massimo=MAX_TOTALE))
    return errori


def componenti_v2(dati: DatiEmbed, bottoni: int) -> tuple[int, int]:
    """(componenti, caratteri di testo) del messaggio V2: contenitore, testi, galleria, righe e bottoni."""
    n = 1  # il contenitore
    testo = 0
    if dati.title or dati.description:
        n += 1
        testo += len(dati.title or "") + len(dati.description or "") + 4
        if dati.thumbnail_url:
            n += 2  # sezione con miniatura: il testo conta già, la miniatura è un componente a parte
    for nome, valore, _ in dati.fields:
        n += 1
        testo += len(nome) + len(valore) + 6
    if dati.image_url:
        n += 1
    if dati.footer:
        n += 1
        testo += len(dati.footer) + 4
    if bottoni:
        n += -(-bottoni // 5) + bottoni
    return n, testo


def valida_v2(dati: DatiEmbed, bottoni: int) -> list[TestoConChiave]:
    n, testo = componenti_v2(dati, bottoni)
    errori = []
    if n > MAX_COMPONENTI_V2:
        errori.append(TestoConChiave("embedb_err_v2_componenti", massimo=MAX_COMPONENTI_V2, n=n))
    if testo > MAX_TESTO_V2:
        errori.append(TestoConChiave("embedb_err_v2_testo", massimo=MAX_TESTO_V2, n=testo))
    return errori


def errore_bottone(tipo: str, etichetta: str | None, valore: str | None) -> TestoConChiave | None:
    """Il motivo per cui il bottone non va bene, oppure None."""
    if tipo not in ("link", "tag"):
        return TestoConChiave("embedb_err_bottone_tipo")
    if not etichetta or not etichetta.strip() or len(etichetta) > MAX_TESTO_BOTTONE:
        return TestoConChiave("embedb_err_bottone_etichetta", massimo=MAX_TESTO_BOTTONE)
    if not valore or not valore.strip():
        return TestoConChiave("embedb_err_bottone_valore")
    if tipo == "link" and (len(valore) > 512 or not _url_valido(valore)):
        return TestoConChiave("embedb_err_bottone_link")
    return None
