"""
core/alert/alert_options_logic.py
=================================
Come si pubblica un avviso (feed, Twitch, YouTube, Kick): ruolo da avvisare,
bottone «Guarda», pubblicazione nei canali annunci, fine diretta (messaggio
sì/no, avviso cancellato). Un solo punto per tutti i watcher, così le
menzioni sono sempre esplicite (D12): `@everyone` e `@here` mai, un ruolo solo
se chi ha configurato l'avviso poteva pingare i ruoli.
Funzioni coperte: SPEC §10.9, §10.13 (#129 ALR-014, 021, 024, 025, 026, 027, 028, 030, 031, 032, 033, 036; #103 NF-32)
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from dataclasses import dataclass, replace
from urllib.parse import urlsplit

import discord

from core.i18n import lingua_risposta, t
from core.alert_messaggio_logic import embed_da_modello, embed_predefinito
from core.embed_builder_logic import da_json
from core.ui_base import BaseView

logger = logging.getLogger("iyokai.alert_options")

SIGLE_CON_OPZIONI = {"RSS": "feed", "TW": "Twitch", "YT": "YouTube", "KK": "Kick", "PC": "Picarto"}
SIGLE_DIRETTA = ("TW", "YT", "KK", "PC")

GUIDA_SOCIAL = (
    "**TikTok, Instagram, X e Facebook** non hanno interfacce gratuite per gli avvisi, "
    "quindi ci si arriva con due strade già presenti nel bot.\n\n"
    "**1. Feed «ponte» (consigliato)**\n"
    "Un servizio esterno trasforma il profilo in un feed RSS (per esempio un'istanza di RSSHub, "
    "o un servizio a pagamento che offre feed per i social). Poi usa "
    "`/admin-alert piattaforme feed` incollando l'indirizzo del feed. Controllo ogni 5 minuti.\n\n"
    "**2. Webhook in ingresso**\n"
    "Con `/admin-alert piattaforme webhook` ottieni un indirizzo segreto. Collegalo a uno strumento di "
    "automazione (Zapier, Make, IFTTT, n8n) che manda un messaggio JSON, "
    "per esempio `{\"message\": \"Nuovo video!\", \"url\": \"https://…\"}`, quando c'è un post nuovo.\n\n"
    "**Chiave a pagamento (facoltativa)**\n"
    "Chi vuole il collegamento diretto può farlo con il servizio a pagamento di un fornitore terzo: "
    "il bot non la richiede e non la conserva.\n\n"
    "**Kick** invece ha un'interfaccia gratuita: `/admin-alert piattaforme kick`. "
    "Il proprietario del bot imposta `KICK_CLIENT_ID` e `KICK_CLIENT_SECRET`.\n\n"
    "**Scorciatoie già pronte** (`/admin-alert`): `bluesky`, `podcast`, `youtube` (da qualsiasi link), "
    "`subreddit`, `picarto` e `feed-noto` (anime, manga, giochi gratis)."
)

SITI_SOCIAL_SENZA_FEED = ("tiktok.com", "instagram.com", "x.com", "twitter.com", "facebook.com", "fb.com", "fb.watch")


def profilo_social_senza_feed(url: str) -> bool:
    """True se l'indirizzo è una pagina di TikTok, Instagram o X: non è un feed e non si legge."""
    host = urlsplit(url.strip()).hostname or ""
    host = host.lower()
    return any(host == sito or host.endswith("." + sito) for sito in SITI_SOCIAL_SENZA_FEED)


MAX_MESSAGGIO = 2000
MAX_URL_BOTTONE = 512


@dataclass(frozen=True)
class AlertOptions:
    mention_role_id: int | None = None
    ping_allowed: bool = False
    notify_end: bool = True
    delete_on_end: bool = False
    watch_button: bool = True
    crosspost: bool = False
    live_member_id: int | None = None
    last_message_id: int | None = None
    paused: bool = False
    title_words: str = ""
    game_filter: str = ""
    min_gap_minutes: int = 0
    last_published_at: datetime | None = None
    shorts: str = "tutti"  # ALR-009: tutti, no (niente Short), solo (solo Short)
    formato: str = "testo"  # ALR-014: testo oppure embed
    embed_nome: str = ""  # ALR-024: nome di un embed salvato da usare come modello
    schedule_events: bool = False  # ALR-013: eventi Discord dal calendario Twitch


MAX_FILTRO = 200
MAX_ATTESA_MINUTI = 1440


def parse_parole(testo: str) -> list[str]:
    """«Torneo, -replica» -> ["torneo", "-replica"] (minuscole, senza vuoti)."""
    return [p.strip().lower() for p in (testo or "").split(",") if p.strip().lstrip("-").strip()]


def motivo_silenzio(opz: AlertOptions, titolo: str, gioco: str | None, adesso: datetime) -> str | None:
    """Perché un avviso «in diretta» NON va pubblicato: pausa, gioco, titolo, attesa; None se si pubblica.

    Parole del titolo: una parola con «-» davanti esclude (per le repliche, ALR-032); le altre
    ammettono (basta una). Gioco: uno dei nomi dell'elenco (maiuscole ignorate); `gioco=None`
    (YouTube, che non lo dice) non filtra.
    """
    if opz.paused:
        return "pausa"
    giochi = parse_parole(opz.game_filter)
    if giochi and gioco is not None and gioco.strip().lower() not in giochi:
        return "gioco"
    parole = parse_parole(opz.title_words)
    titolo_basso = (titolo or "").lower()
    escluse = [p[1:].strip() for p in parole if p.startswith("-")]
    ammesse = [p for p in parole if not p.startswith("-")]
    if any(e and e in titolo_basso for e in escluse):
        return "titolo"
    if ammesse and not any(a in titolo_basso for a in ammesse):
        return "titolo"
    if opz.min_gap_minutes and opz.last_published_at and adesso - opz.last_published_at < timedelta(
        minutes=opz.min_gap_minutes
    ):
        return "attesa"
    return None


def menzioni_avviso(opz: AlertOptions) -> discord.AllowedMentions:
    """Nessun utente, nessun everyone; il ruolo scelto solo se chi ha configurato poteva pingarlo."""
    ruoli = [discord.Object(id=opz.mention_role_id)] if opz.ping_allowed and opz.mention_role_id else False
    return discord.AllowedMentions(everyone=False, users=False, roles=ruoli, replied_user=False)


def testo_con_menzione(testo: str, opz: AlertOptions) -> str:
    """Il ruolo va dove c'è `{ruolo}` (ALR-021); senza il segnaposto, davanti al testo. Senza ruolo il segnaposto sparisce."""
    if "{ruolo}" in testo:
        return testo.replace("{ruolo}", f"<@&{opz.mention_role_id}>" if opz.mention_role_id else "").strip()[:MAX_MESSAGGIO]
    if opz.mention_role_id:
        testo = f"<@&{opz.mention_role_id}> {testo}"
    return testo[:MAX_MESSAGGIO]


def vista_guarda(url: str | None, opz: AlertOptions, lingua: str = "it") -> discord.ui.View | None:
    if not opz.watch_button or not url or not url.startswith(("https://", "http://")) or len(url) > MAX_URL_BOTTONE:
        return None
    vista = BaseView(timeout=None)
    vista.add_item(discord.ui.Button(label=t("alert_options_guarda", lingua), style=discord.ButtonStyle.link, url=url))
    return vista


async def embed_avviso(guild_id: int, opz: AlertOptions, valori: dict[str, str], url: str | None):
    """L'embed dell'avviso (ALR-014, 024): quello salvato con `embed_nome`, altrimenti quello semplice."""
    from core.repositories.saved_embed_repo import saved_embed_repo

    if opz.embed_nome:
        salvato = await saved_embed_repo.get(guild_id, opz.embed_nome)
        if salvato is not None:
            embed = embed_da_modello(da_json(salvato.data), valori)
            if embed is not None:
                return embed
    return embed_predefinito(valori, url)


async def invia_alert(canale, testo: str, opz: AlertOptions, url: str | None = None, valori: dict[str, str] | None = None):
    """Invia l'avviso (con ruolo, bottone, pubblicazione). Solleva discord.HTTPException se l'invio fallisce.

    Con `valori` e formato «embed» (o un embed salvato) il testo diventa un embed: nel messaggio resta solo il ruolo.
    """
    kwargs = {"allowed_mentions": menzioni_avviso(opz)}
    vista = vista_guarda(url, opz, await lingua_risposta(getattr(getattr(canale, "guild", None), "id", None), pubblica=True))
    if vista is not None:
        kwargs["view"] = vista
    contenuto = testo_con_menzione(testo, opz)
    if valori is not None and (opz.formato == "embed" or opz.embed_nome):
        kwargs["embed"] = await embed_avviso(canale.guild.id, opz, valori, url)
        contenuto = testo_con_menzione("{ruolo}", opz)
    messaggio = await canale.send(contenuto or None, **kwargs)
    if opz.crosspost and canale.is_news():
        try:
            await messaggio.publish()
        except discord.HTTPException:
            logger.warning("Avviso non pubblicato nel canale annunci %s", canale.id)
    return messaggio


async def avviso_live(
    canale, testo: str, opz: AlertOptions, url: str | None = None, valori: dict[str, str] | None = None
) -> int | None:
    """Messaggio «in diretta»: restituisce l'id da ricordare per cancellarlo a fine diretta."""
    messaggio = await invia_alert(canale, testo, opz, url, valori)
    return getattr(messaggio, "id", None)


async def avviso_fine(canale, testo: str, opz: AlertOptions) -> None:
    """Fine diretta: cancella l'avviso (se richiesto) e manda il messaggio di chiusura (se acceso)."""
    if opz.delete_on_end and opz.last_message_id:
        try:
            await canale.get_partial_message(opz.last_message_id).delete()
        except discord.HTTPException:
            pass  # già cancellato o niente permesso: la diretta è finita comunque
    if opz.notify_end:
        # Il messaggio di chiusura non porta il ruolo, né il bottone, né la pubblicazione.
        await invia_alert(canale, testo, replace(opz, mention_role_id=None, watch_button=False, crosspost=False))


def leggi_id_avviso(testo: str) -> tuple[str, int] | None:
    """«TW-2» -> ("TW", 2). Solo le sigle che hanno opzioni (non i webhook)."""
    sigla, _, numero = testo.strip().upper().partition("-")
    if sigla not in SIGLE_CON_OPZIONI or not numero.isdigit():
        return None
    return sigla, int(numero)
