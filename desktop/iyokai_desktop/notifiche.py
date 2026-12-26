"""
desktop/iyokai_desktop/notifiche.py
===================================
Notifiche a schermo per gli avvisi del servizio (menzioni, risposte, parole chiave, promemoria, assistenza) e
storico con salto al messaggio. Le notifiche usano gli strumenti del sistema, chiamati con argomenti separati
(mai una riga di comando composta con il testo). Il salto al messaggio apre solo link di Discord.
Funzioni coperte: SPEC D.5, D.6
"""

from __future__ import annotations

import html
import re
import subprocess
import sys
import webbrowser

from .impostazioni import lingua_base
from . import cartella_sicura, nativo
from .servizio import ErroreServizio, Servizio

MAX_TITOLO = 80
MAX_TESTO = 200
_LINK_DISCORD = re.compile(r"https://discord\.com/channels/([0-9]{1,20}|@me)/[0-9]{1,20}/[0-9]{1,20}")

TESTI = {
    "it": {
        "menzione": "{autore} ti ha menzionato in #{canale}", "risposta": "{autore} ti ha risposto in #{canale}",
        "parola": "{autore} ha scritto una tua parola chiave in #{canale}", "promemoria": "Promemoria",
        "assistenza": "Assistenza iYokai", "staff": "Avviso per lo staff", "streamer": "{canale} è in diretta",
        "giveaway": "Hai vinto un giveaway!",
    },
    "en": {
        "menzione": "{autore} mentioned you in #{canale}", "risposta": "{autore} replied to you in #{canale}",
        "parola": "{autore} wrote one of your keywords in #{canale}", "promemoria": "Reminder",
        "assistenza": "iYokai support", "staff": "Staff alert", "streamer": "{canale} is live",
        "giveaway": "You won a giveaway!",
    },
}


_LINK_STREAMER = re.compile(r"https://(?:www\.)?(twitch\.tv|kick\.com)/([A-Za-z0-9_\-]{1,50})(?![\w/-])")


def canale_dall_avviso(evento: dict) -> tuple[str, str] | None:
    """(piattaforma, canale) di un avviso `streamer`: il testo porta il link del canale. None se non c'è o non è nostro."""
    if evento.get("tipo") != "streamer":
        return None
    trovato = _LINK_STREAMER.search(str(evento.get("testo") or ""))
    return ("twitch" if trovato.group(1) == "twitch.tv" else "kick", trovato.group(2).lower()) if trovato else None


def titolo_evento(evento: dict, lingua: str = "it") -> str:
    modello = TESTI.get(lingua_base(lingua), TESTI["it"]).get(evento.get("tipo"), evento.get("tipo") or "iYokai")
    canale = evento.get("canale") or (canale_dall_avviso(evento) or ("", "?"))[1]
    return modello.format(autore=evento.get("autore") or "?", canale=canale)[:MAX_TITOLO]


def link_valido(link: str | None) -> str | None:
    """Il link solo se è un messaggio di Discord: il programma non apre altro."""
    return link if link and _LINK_DISCORD.fullmatch(link) else None


def comando_notifica(titolo: str, testo: str, piattaforma: str | None = None) -> tuple[list[str], dict[str, str]]:
    """(argomenti, variabili d'ambiente in più). Il testo non entra mai in una riga di comando composta."""
    piattaforma = piattaforma or sys.platform
    titolo, testo = titolo[:MAX_TITOLO], testo[:MAX_TESTO]
    if piattaforma.startswith("win"):
        copione = (
            "$t=[System.Security.SecurityElement]::Escape($env:IYOKAI_TITOLO);"
            "$x=[System.Security.SecurityElement]::Escape($env:IYOKAI_TESTO);"
            "[Windows.UI.Notifications.ToastNotificationManager,Windows.UI.Notifications,ContentType=WindowsRuntime]|Out-Null;"
            "$d=New-Object Windows.Data.Xml.Dom.XmlDocument;"
            "$d.LoadXml('<toast><visual><binding template=\"ToastText02\"><text id=\"1\">'+$t+'</text><text id=\"2\">'+$x+'</text></binding></visual></toast>');"
            "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('iYokai Desktop').Show("
            "[Windows.UI.Notifications.ToastNotification]::new($d))"
        )
        return [cartella_sicura.powershell_sicuro(), "-NoProfile", "-NonInteractive", "-Command", copione], {"IYOKAI_TITOLO": titolo, "IYOKAI_TESTO": testo}
    if piattaforma == "darwin":
        copione = 'on run argv\ndisplay notification (item 2 of argv) with title (item 1 of argv)\nend run'
        return ["osascript", "-e", copione, titolo, testo], {}
    return ["notify-send", "--app-name=iYokai", "--", titolo, html.escape(testo, quote=False)], {}  # il testo delle notifiche Linux è HTML


def invia_notifica(titolo: str, testo: str, esegui=subprocess.run) -> bool:
    """True se il sistema ha accettato la notifica. Strumento mancante o in errore = False (non ferma il programma)."""
    argomenti, extra = comando_notifica(titolo, testo)
    import os

    try:
        return esegui(argomenti, env={**os.environ, **extra}, timeout=15, capture_output=True, check=False).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def ciclo_avvisi(servizio: Servizio, ultimo: int, lingua: str = "it", invia=invia_notifica, attesa: int = 20) -> int:
    """Una giro di ascolto: chiede gli avvisi nuovi (attende fino a `attesa` secondi), li mostra e ritorna l'ultimo id visto."""
    for evento in servizio.eventi(dopo=ultimo, attesa=attesa):
        invia(titolo_evento(evento, lingua), evento.get("testo") or "")
        ultimo = max(ultimo, int(evento["id"]))
    return ultimo


def riga_storico(evento: dict, numero: int, lingua: str = "it") -> str:
    """Una riga dell'elenco delle menzioni: numero, quando, titolo e testo breve."""
    quando = str(evento.get("quando", ""))[:16].replace("T", " ")
    testo = (evento.get("testo") or "").strip()
    return f"{numero:>3}. {quando}  {titolo_evento(evento, lingua)}" + (f": {testo}" if testo else "")


def salta_al_messaggio(evento: dict, apri=None) -> bool:
    """Apre il messaggio nel client Discord (il sistema passa il link a Discord). False se non c'è un link valido."""
    link = link_valido(evento.get("link"))
    return bool(link) and bool((apri or webbrowser.open)(link))


def avvisi_in_ascolto(servizio: Servizio, impostazioni, fermati, invia=invia_notifica, passo_errore: float = 30.0) -> None:
    """Il ciclo del programma: ascolta finché `fermati` non scatta. Se la rete cade riprova senza uscire."""
    lingua = impostazioni.leggi("lingua", "it")
    while not fermati.is_set():
        try:
            nuovo = ciclo_avvisi(servizio, impostazioni.ultimo_evento(), lingua, invia)
            impostazioni.imposta_ultimo_evento(nuovo)
        except ErroreServizio as errore:
            if errore.codice == "token_non_valido":
                raise
            fermati.wait(passo_errore)


nativo.usa(globals(), "canale_dall_avviso", "link_valido")
