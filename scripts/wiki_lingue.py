"""
scripts/wiki_lingue.py
======================
La wiki in due lingue: i nomi delle pagine, le frasi fisse delle schede e la traduzione dei comandi citati nei testi.
Nei testi inglesi (`scripts/wiki_testi/en/`) i comandi si scrivono con il loro nome vero, quello italiano: qui diventano il nome che Discord
mostra in inglese. Così le due lingue non possono citare comandi diversi, e un nome tradotto meglio domani si aggiorna da solo.
Funzioni coperte: wiki dei comandi (#147)
Dipende da: core/comandi/command_translator.py, core/comandi/percorsi_comandi.py
"""

from __future__ import annotations

import json
import re
from functools import cached_property
from pathlib import Path

TESTI = Path(__file__).resolve().parent / "wiki_testi"
EN = "en-US"

# Nome della pagina italiana -> (titolo italiano, nome della pagina inglese, titolo inglese). I nomi inglesi non possono essere uguali a
# quelli italiani, nemmeno cambiando le maiuscole: nella wiki di GitHub stanno tutte nella stessa cartella.
PAGINE: dict[str, tuple[str, str, str]] = {
    "Home": ("iYokai", "Home-EN", "iYokai"),
    "Indice": ("Indice", "Index", "Index"),
    "Indice-A-Z": ("Indice dalla A alla Z", "Index-A-Z", "A-Z index"),
    "Primi-passi": ("Primi passi", "Getting-started", "Getting started"),
    "Ricette": ("Ricette", "Recipes", "Recipes"),
    "Guida-per-i-membri": ("Guida per i membri", "Member-guide", "Member guide"),
    "Come-si-leggono-i-comandi": ("Come si leggono i comandi", "How-to-read-the-commands", "How to read the commands"),
    "Ruoli-e-permessi": ("Ruoli e permessi", "Roles-and-permissions", "Roles and permissions"),
    "Canali": ("Canali", "Channels", "Channels"),
    "Moduli": ("Moduli", "Modules", "Modules"),
    "Pannello-web": ("Pannello web", "Web-panel", "Web panel"),
    "Problemi": ("Problemi", "Troubleshooting", "Troubleshooting"),
    "Limiti": ("Limiti", "Limits", "Limits"),
    "Glossario": ("Glossario", "Glossary", "Glossary"),
    "Lingue": ("Lingue", "Languages", "Languages"),
    "Premium": ("Premium", "Premium-plans", "Premium"),
    "Privacy": ("Privacy", "Privacy-and-data", "Privacy"),
    "Moderazione": ("Moderazione", "Moderation", "Moderation"),
    "AutoMod": ("AutoMod", "AutoMod-guide", "AutoMod"),
    "Sicurezza": ("Sicurezza e verifica", "Security-and-verification", "Security and verification"),
    "Log": ("Log", "Logs", "Logs"),
    "Ticket": ("Ticket", "Tickets", "Tickets"),
    "Livelli-ed-economia": ("Livelli, monete e clan", "Levels-and-economy", "Levels, coins and clans"),
    "Giochi": ("Giochi", "Games", "Games"),
    "Musica": ("Musica", "Music", "Music"),
    "Vocali-temporanei": ("Vocali temporanei", "Temporary-voice-channels", "Temporary voice channels"),
    "Ruoli": ("Ruoli", "Roles", "Roles"),
    "Messaggi-e-automazioni": ("Messaggi e automazioni", "Messages-and-automations", "Messages and automations"),
    "Avvisi": ("Avvisi", "Alerts", "Alerts"),
    "Intelligenza-artificiale": ("Intelligenza artificiale", "Artificial-intelligence", "Artificial intelligence"),
    "Utilita": ("Utilità", "Utilities", "Utilities"),
    "Backup": ("Backup", "Backups", "Backups"),
    "Tornei-e-anticheat": ("Tornei e anticheat", "Tournaments-and-anticheat", "Tournaments and anticheat"),
    "App-e-Desktop": ("App e Desktop", "App-and-Desktop", "App and Desktop"),
    "NSFW": ("NSFW", "Adult-content", "Adult content"),
    "Proprietario-del-bot": ("Proprietario del bot", "Bot-owner", "Bot owner"),
    "Menu-tasto-destro": ("Menu del tasto destro", "Right-click-menus", "Right-click menus"),
    "Comandi-Configurazione": ("Configurazione del bot", "Commands-Setup", "Bot setup"),
    "Comandi-Moderazione": ("Moderazione", "Commands-Moderation", "Moderation"),
    "Comandi-AutoMod": ("AutoMod", "Commands-AutoMod", "AutoMod"),
    "Comandi-Sicurezza": ("Sicurezza e verifica", "Commands-Security", "Security and verification"),
    "Comandi-Log": ("Log", "Commands-Logs", "Logs"),
    "Comandi-Ticket": ("Ticket", "Commands-Tickets", "Tickets"),
    "Comandi-Livelli-ed-economia": ("Livelli, monete e clan", "Commands-Levels-and-economy", "Levels, coins and clans"),
    "Comandi-Giochi": ("Giochi e divertimento", "Commands-Games", "Games and fun"),
    "Comandi-Musica": ("Musica e radio", "Commands-Music", "Music and radio"),
    "Comandi-Vocali": ("Canali vocali temporanei", "Commands-Voice", "Temporary voice channels"),
    "Comandi-Ruoli": ("Ruoli", "Commands-Roles", "Roles"),
    "Comandi-Messaggi": ("Messaggi, benvenuti, inviti e automazioni", "Commands-Messages", "Messages, welcomes, invites and automations"),
    "Comandi-Avvisi": ("Avvisi da Twitch, YouTube, Kick e altri", "Commands-Alerts", "Alerts from Twitch, YouTube, Kick and others"),
    "Comandi-AI": ("Intelligenza artificiale", "Commands-AI", "Artificial intelligence"),
    "Comandi-Utility": ("Utilità", "Commands-Utilities", "Utilities"),
    "Comandi-Backup": ("Backup del server", "Commands-Backups", "Server backups"),
    "Comandi-Tornei": ("Tornei", "Commands-Tournaments", "Tournaments"),
    "Comandi-App-utente": ("iYokai App e iYokai Desktop", "Commands-User-app", "iYokai App and iYokai Desktop"),
    "Comandi-NSFW": ("iYokai NSFW", "Commands-Adult", "iYokai NSFW"),
    "Comandi-Owner": ("Proprietario del bot", "Commands-Owner", "Bot owner"),
}

FRASI = {
    "it": {
        "avviso": "<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->",
        "altra_lingua": "🇬🇧 [Read this page in English]({})",
        "tutti": "tutti", "dipende": "dipende: vedi «Quando dice di no» qui sotto",
        "nel_server": "nel server", "anche_privato": "nel server e nei messaggi privati del bot", "nsfw": "nei canali vietati ai minori",
        "app": "ovunque, dopo aver installato iYokai App sul tuo account",
        "chi": "Chi", "dove": "Dove", "esempio": "Esempio", "si_scrive": "Si scrive", "scorciatoia": "Scorciatoia", "modulo": "Modulo da accendere",
        "tabella_opzioni": "| Opzione | Serve? | Cosa ci va | Limiti |", "si": "sì", "no": "no",
        "rifiuti": "Quando dice di no, o avvisa:", "scegli": "scegli tra: ", "da_a": "da {} a {}{}", "al_massimo": "al massimo {}{}",
        "almeno": "almeno {}{}", "caratteri": " caratteri", "tipo": "tipo: ",
        "testa_gruppo": "{n} comandi · Categoria: {categoria} · Guida: {guida} · {legenda}", "legenda": "Come si leggono le schede",
        "comandi_titolo": "Comandi: {}", "comandi_intro": "{n} comandi. Come si configura, passo per passo: {guida}.",
        "tabella_sotto": "| Sottocategoria | Comandi |", "tabella_categorie": "| Categoria | Gruppi di comandi |",
        "tutta": "Tutta la categoria", "barra_inizio": "Inizio", "barra_guide": "Guide", "barra_comandi": "Comandi",
        "indice_intro": "Tutta la wiki in una pagina. Quattro modi per trovare quello che cerchi:",
        "indice_modi": ("**[Cosa vuoi fare?](#cosa-vuoi-fare)**: parti da quello che ti serve", "**[Le guide](#le-guide)**: spiegazioni passo per passo",
                        "**[Tutti i comandi per categoria](#tutti-i-comandi-per-categoria)**: categoria, gruppo, sottocategoria",
                        "**{az}**: se sai già come si chiama"),
        "indice_fare": "Cosa vuoi fare?", "indice_guide": "Le guide", "indice_comandi": "Tutti i comandi per categoria",
        "tabella_fare": "| Vuoi | Comando | Guida |", "tabella_guide": "| Pagina | Cosa ci trovi |", "tabella_indice": "| Gruppo | Sottocategorie | Comandi |",
        "indice_totale": "{c} comandi, {g} gruppi, {k} categorie.", "indice_categoria": "{n} comandi · Guida: {guida}",
        "az_intro": "I {n} comandi in ordine alfabetico, senza il nome del gruppo davanti: `/mod-ban ban` sta sotto la B. Per cercarli per argomento c'è "
                    "l'{indice}. Sul computer `Ctrl+F` cerca nella pagina.",
        "moduli_intro": "Ogni server accende solo i moduli che gli servono, con `/admin-bot setup attiva` o dal pannello web. Un modulo spento non fa niente "
                        "e i suoi comandi rispondono che è spento.",
        "moduli_premium": "«Può diventare Premium» vuol dire che il proprietario del bot può riservarlo ai server Premium: vedi [Premium](Premium.md).",
        "tabella_moduli": "| Modulo | Cosa fa | Può diventare Premium |", "sempre_gratis": "no, sempre gratis",
        "menu_titolo": "Menu del tasto destro e comandi brevi",
        "menu_intro": "Un menu si apre con il tasto destro (o tenendo premuto dal telefono) su un utente o su un messaggio, alla voce **App**.",
        "menu_server": "Nel server (bot principale)", "menu_app": "Ovunque, con iYokai App sul tuo account",
        "tabella_menu": "| Menu | Su cosa | Cosa fa | Chi |", "su_utente": "un utente", "su_messaggio": "un messaggio",
        "brevi_titolo": "Comandi brevi", "brevi_intro": "Fanno la stessa cosa del comando lungo, con gli stessi permessi.",
        "tabella_brevi": "| Breve | Comando vero |",
    },
    EN: {
        "avviso": "<!-- Page generated by scripts/genera_wiki_github.py: do not edit by hand. -->",
        "altra_lingua": "🇮🇹 [Leggi questa pagina in italiano]({})",
        "tutti": "everyone", "dipende": "it depends: see \"When it says no\" below",
        "nel_server": "in the server", "anche_privato": "in the server and in the bot's private messages", "nsfw": "in age-restricted channels",
        "app": "everywhere, after installing iYokai App on your account",
        "chi": "Who", "dove": "Where", "esempio": "Example", "si_scrive": "How to write it", "scorciatoia": "Shortcut", "modulo": "Module to turn on",
        "tabella_opzioni": "| Option | Required? | What goes in | Limits |", "si": "yes", "no": "no",
        "rifiuti": "When it says no, or warns you:", "scegli": "choose from: ", "da_a": "from {} to {}{}", "al_massimo": "at most {}{}",
        "almeno": "at least {}{}", "caratteri": " characters", "tipo": "type: ",
        "testa_gruppo": "{n} commands · Category: {categoria} · Guide: {guida} · {legenda}", "legenda": "How to read the cards",
        "comandi_titolo": "Commands: {}", "comandi_intro": "{n} commands. How to set it up, step by step: {guida}.",
        "tabella_sotto": "| Subcategory | Commands |", "tabella_categorie": "| Category | Command groups |",
        "tutta": "The whole category", "barra_inizio": "Start", "barra_guide": "Guides", "barra_comandi": "Commands",
        "indice_intro": "The whole wiki on one page. Four ways to find what you are looking for:",
        "indice_modi": ("**[What do you want to do?](#what-do-you-want-to-do)**: start from what you need", "**[The guides](#the-guides)**: step-by-step explanations",
                        "**[All the commands by category](#all-the-commands-by-category)**: category, group, subcategory",
                        "**{az}**: if you already know its name"),
        "indice_fare": "What do you want to do?", "indice_guide": "The guides", "indice_comandi": "All the commands by category",
        "tabella_fare": "| You want to | Command | Guide |", "tabella_guide": "| Page | What you find there |", "tabella_indice": "| Group | Subcategories | Commands |",
        "indice_totale": "{c} commands, {g} groups, {k} categories.", "indice_categoria": "{n} commands · Guide: {guida}",
        "az_intro": "The {n} commands in alphabetical order, without the group name in front: `/mod-ban ban` is under B. To look them up by topic there is "
                    "the {indice}. On a computer `Ctrl+F` searches the page.",
        "moduli_intro": "Every server only turns on the modules it needs, with `/admin-bot setup attiva` or from the web panel. A module that is off does "
                        "nothing, and its commands answer that it is off.",
        "moduli_premium": "\"Can become Premium\" means the bot owner can reserve it for Premium servers: see [Premium](Premium.md).",
        "tabella_moduli": "| Module | What it does | Can become Premium |", "sempre_gratis": "no, always free",
        "menu_titolo": "Right-click menus and short commands",
        "menu_intro": "A menu opens with a right click (or a long press on the phone) on a person or a message, under **Apps**.",
        "menu_server": "In the server (main bot)", "menu_app": "Everywhere, with iYokai App on your account",
        "tabella_menu": "| Menu | On what | What it does | Who |", "su_utente": "a person", "su_messaggio": "a message",
        "brevi_titolo": "Short commands", "brevi_intro": "They do the same thing as the long command, with the same permissions.",
        "tabella_brevi": "| Short | Real command |",
    },
}
CHI = {
    "it": {
        "owner": "solo il proprietario del bot",
        "founder": "solo il proprietario del server",
        "security": "chi ha il permesso «Amministratore» o il ruolo admin del bot",
        "admin": "chi ha il permesso «Gestire il server» o il ruolo admin del bot",
        "log": "chi ha il permesso «Gestire il server» o il ruolo admin del bot",
        "modban": "chi ha il permesso «Bannare i membri» o il ruolo ban del bot",
        "mod": "chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot",
        "messaggi": "chi ha il permesso «Gestire i messaggi»",
        "viste": "tutti, oppure solo i ruoli scelti con `/admin-moduli statistiche impostazioni`",
    },
    EN: {
        "owner": "only the bot owner",
        "founder": "only the server owner",
        "security": "people with the \"Administrator\" permission or the bot's admin role",
        "admin": "people with the \"Manage Server\" permission or the bot's admin role",
        "log": "people with the \"Manage Server\" permission or the bot's admin role",
        "modban": "people with the \"Ban Members\" permission or the bot's ban role",
        "mod": "people with the \"Timeout Members\" permission or the bot's mod role",
        "messaggi": "people with the \"Manage Messages\" permission",
        "viste": "everyone, or only the roles chosen with `/admin-moduli statistiche impostazioni`",
    },
}
TIPI = {
    "it": {"string": "testo", "integer": "numero intero", "number": "numero", "boolean": "sì o no", "user": "membro", "channel": "canale",
           "role": "ruolo", "mentionable": "membro o ruolo", "attachment": "file"},
    EN: {"string": "text", "integer": "whole number", "number": "number", "boolean": "yes or no", "user": "member", "channel": "channel",
         "role": "role", "mentionable": "member or role", "attachment": "file"},
}
TIPI_CANALE = {
    "it": {"text": "testo", "voice": "vocale", "category": "categoria", "forum": "forum", "news": "annunci", "stage_voice": "palco"},
    EN: {"text": "text", "voice": "voice", "category": "category", "forum": "forum", "news": "announcements", "stage_voice": "stage"},
}
ESEMPI = {
    "it": {"integer": "10", "number": "1.5", "boolean": "True", "user": "@utente", "channel": "#canale", "role": "@ruolo", "mentionable": "@utente",
           "attachment": "(file)", "string": "testo"},
    EN: {"integer": "10", "number": "1.5", "boolean": "True", "user": "@user", "channel": "#channel", "role": "@role", "mentionable": "@user",
         "attachment": "(file)", "string": "text"},
}
# Valori credibili per le opzioni di testo e i numeri che tornano in tanti comandi. In inglese cambiano solo quelli scritti sotto.
_PER_NOME = {
    "duration": "1h", "durata": "1h", "reason": "spam", "motivo": "spam", "user_id": "123456789012345678", "guild_id": "123456789012345678",
    "utenti": "@utente1 @utente2", "case_number": "42", "caso": "42", "link": "https://esempio.it", "url": "https://esempio.it", "codice": "abc123",
    "puntata": "50", "importo": "100", "monete": "100", "domanda": "Che ore sono a Tokyo?", "titolo": "Serata giochi", "colore": "#C24A3A",
    "mese": "6", "giorno": "15", "emoji": "🦊", "lingua": "Italiano", "paese": "Italia", "citta": "Roma", "pannello": "Aiuto",
    "messaggio_id": "123456789012345678", "level": "10", "livello": "10",
}
ESEMPI_PER_NOME = {"it": _PER_NOME, EN: _PER_NOME | {
    "utenti": "@user1 @user2", "link": "https://example.com", "url": "https://example.com", "domanda": "What time is it in Tokyo?",
    "titolo": "Game night", "lingua": "English", "paese": "Italy", "citta": "Rome", "pannello": "Help",
}}
NOMI_CATEGORIE = {
    "it": {"moderation": "Moderazione", "automod": "AutoMod", "security": "Sicurezza", "logging": "Log", "tickets": "Ticket",
           "leveling": "Livelli ed economia", "community": "Community", "utility": "Utilità", "music": "Musica", "voice": "Vocali", "fun": "Divertimento"},
    EN: {"moderation": "Moderation", "automod": "AutoMod", "security": "Security", "logging": "Logs", "tickets": "Tickets",
         "leveling": "Levels and economy", "community": "Community", "utility": "Utilities", "music": "Music", "voice": "Voice", "fun": "Fun"},
}
# Menu del tasto destro -> (chi, cosa fa in italiano, in inglese): Discord non dà loro una descrizione. Uno senza riga fa fallire il generatore.
MENU: dict[str, tuple[str | None, str, str]] = {
    "Scheda moderazione": ("mod", "Apre la scheda dell'utente (date, casi, note, rischio) con cinque tasti rapidi per le sanzioni.",
                           "Opens the person's card (dates, cases, notes, risk) with five quick buttons for sanctions."),
    "Segnala messaggio": (None, "Manda il messaggio allo staff, come `/utility report`.", "Sends the message to the staff, like `/utility report`."),
    "Apri ticket": (None, "Apre un ticket partendo dal messaggio. Lo staff può aggiungere anche l'autore del messaggio.",
                    "Opens a ticket starting from the message. The staff can also add the message's author."),
    "Salva citazione": (None, "Salva il messaggio tra le citazioni del server.", "Saves the message among the server's quotes."),
    "Richiedi copia sicura": ("messaggi", "Mostra solo a te una copia ripulita degli allegati (al massimo 5), senza aprire l'originale.",
                              "Shows only to you a cleaned copy of the attachments (5 at most), without opening the original."),
    "Riestrai giveaway": ("admin", "Sull'annuncio di un giveaway finito: estrae altri vincitori tra chi ha partecipato.",
                          "On the announcement of a finished giveaway: draws other winners among those who took part."),
    "Orari nel mio fuso": (None, "Riscrive gli orari del messaggio in modo che ognuno li veda nel proprio fuso.",
                           "Rewrites the times in the message so that everyone sees them in their own time zone."),
    "Statistiche del membro": ("viste", "Le statistiche del membro negli ultimi 30 giorni.", "The member's statistics over the last 30 days."),
    "Statistiche del canale": ("viste", "Le statistiche del canale dove sta il messaggio, negli ultimi 30 giorni.",
                               "The statistics of the channel the message is in, over the last 30 days."),
    "Profilo": (None, "La scheda pubblica dell'utente.", "The person's public card."),
    "Testo pulito": (None, "Il testo del messaggio senza formattazione, pronto da copiare.", "The message text without formatting, ready to copy."),
    "Stato rete iYokai": (None, "Solo su te stesso: dice in quanti server della rete dei ban compare il tuo account.",
                          "Only on yourself: tells you in how many servers of the ban network your account appears."),
    "Traduci": (None, "Traduce il messaggio nella tua lingua.", "Translates the message into your language."),
    "Salva nei segnalibri": (None, "Mette il messaggio nei tuoi segnalibri (`/segnalibri elenco`).", "Puts the message in your bookmarks (`/segnalibri elenco`)."),
    "Ricordamelo": (None, "Ti ricorda il messaggio in privato, tra il tempo che scegli.", "Reminds you of the message privately, after the time you choose."),
    "Citazione come immagine": (None, "Fa un'immagine con il testo e l'autore del messaggio.", "Makes an image with the message's text and author."),
    "Meme da questa immagine": (None, "Fa un meme con l'immagine del messaggio.", "Makes a meme with the image in the message."),
    "Controlla i link": (None, "Dice se i link del messaggio sembrano pericolosi.", "Tells you whether the links in the message look dangerous."),
    "Segnala alla rete iYokai": (None, "Segnala il messaggio a chi gestisce iYokai.", "Reports the message to the people who run iYokai."),
    "Spiega o riassumi": (None, "Spiega o riassume il messaggio con l'AI.", "Explains or summarizes the message with the AI."),
    "Salva come risposta pronta": (None, "Salva il testo tra le tue risposte pronte.", "Saves the text among your ready replies."),
    "Trascrivi vocale": (None, "Scrive il testo di un messaggio vocale.", "Writes out the text of a voice message."),
    "Leggi ad alta voce": (None, "Ti manda in privato il messaggio letto a voce.", "Sends you the message read aloud, privately."),
}
# Pagine del sito: si scrivono con la barra come i comandi, ma non sono comandi.
PAGINE_DEL_SITO = {"app", "callback", "hub", "miei-dati", "premium", "privacy", "termini", "voto", "wiki"}


def ancora(titolo: str) -> str:
    """L'ancora che GitHub dà a un titolo."""
    return re.sub(r"[^\w\- ]", "", titolo.lower()).replace(" ", "-")


def opzioni_scritte(resto: str, comando) -> list[tuple[str, str]] | None:
    """« facce:6 modo:veloce» -> [(facce, 6), (modo, veloce)]. None se c'è un'opzione che il comando non ha."""
    nomi = "|".join(sorted((re.escape(p.name) for p in comando.parameters), key=len, reverse=True)) or "(?!)"
    trovate = re.findall(rf"\s({nomi}):(.*?)(?=\s(?:{nomi}):|$)", resto)
    # Un'opzione che non esiste finirebbe dentro il testo di quella prima: «testo:ciao colore:rosso».
    if "".join(f" {n}:{v}" for n, v in trovate) != resto or any(re.search(r"\s[a-z_]+:\S", v) for _, v in trovate):
        return None
    return trovate


class Lingua:
    """Tutto ciò che cambia tra una lingua e l'altra della wiki."""

    def __init__(self, codice: str, comandi: dict[str, object], percorsi: set[str]):
        self.codice = codice
        self.italiano = codice == "it"
        self.comandi = comandi  # percorso italiano -> comando
        self.percorsi = percorsi  # comandi, gruppi e comandi brevi: tutto ciò che si può scrivere dopo una barra
        self.chi, self.tipi, self.tipi_canale = CHI[codice], TIPI[codice], TIPI_CANALE[codice]
        self.esempi, self.esempi_per_nome = ESEMPI[codice], ESEMPI_PER_NOME[codice]
        self.categorie = NOMI_CATEGORIE[codice]
        self.testi = TESTI if self.italiano else TESTI / "en"

    @cached_property
    def _valori(self) -> dict[str, str]:
        return json.loads((TESTI / "en" / "esempi.json").read_text(encoding="utf-8"))

    def __getitem__(self, frase: str):
        return FRASI[self.codice][frase]

    # Nomi dei comandi

    def percorso(self, italiano: str) -> str:
        from core.percorsi_comandi import percorso_localizzato

        return italiano if self.italiano else percorso_localizzato(italiano, self.codice)

    def nel_gruppo(self, gruppo: str, nome: str) -> str:
        """Il nome di un comando senza il suo gruppo davanti."""
        if gruppo.startswith("app:") or gruppo == nome:
            return self.percorso(nome)
        return self.percorso(f"{gruppo} {nome}").removeprefix(f"{self.percorso(gruppo)} ")

    def opzione(self, comando, nome: str) -> str:
        from core.command_translator import opzione_tradotta

        return nome if self.italiano else opzione_tradotta(comando, nome, self.codice) or nome

    def scelta(self, nome: str) -> str:
        from core.command_translator import scelta_tradotta

        return nome if self.italiano else scelta_tradotta(nome, self.codice) or nome

    def menu(self, nome: str) -> str:
        from core.command_translator import menu_tradotto

        return nome if self.italiano else menu_tradotto(nome, self.codice) or nome

    def descrizione(self, percorso: str, italiana: str) -> str:
        from core.command_translator import descrizione_tradotta

        return italiana if self.italiano else descrizione_tradotta(percorso, self.codice) or italiana

    def spiegazione_opzione(self, percorso: str, p) -> str:
        from core.command_translator import parametro_tradotto

        return str(p.description) if self.italiano else parametro_tradotto(percorso, p.name, self.codice) or str(p.description)

    def modulo(self, nome: str) -> str:
        from core.premium import registry

        modulo = registry.get(nome)
        return modulo.display_name if self.italiano else modulo.nome_in(self.codice)

    # Pagine

    def file(self, pagina: str) -> str:
        """Il nome del file (senza `.md`) di una pagina, dato il suo nome italiano."""
        if self.italiano:
            return pagina
        if pagina.startswith("Gruppo-"):
            gruppo = pagina.removeprefix("Gruppo-")
            return {"app-app": "Group-iYokai-App", "app-nsfw": "Group-iYokai-NSFW"}.get(gruppo) or f"Group-{self.percorso(gruppo)}"
        return PAGINE[pagina][1]

    def titolo(self, pagina: str) -> str:
        return PAGINE[pagina][0 if self.italiano else 2]

    def collegamento(self, pagina: str) -> str:
        return f"[{self.titolo(pagina)}]({self.file(pagina)}.md)"

    # Testi scritti a mano

    def esempio(self, italiano: str, percorso: str) -> str:
        """Un esempio con i nomi di questa lingua: comando, opzioni, scelte e parole."""
        if self.italiano:
            return italiano
        comando = self.comandi[percorso]
        parametri = {p.name: p for p in comando.parameters}
        scritte = opzioni_scritte(italiano.removeprefix(f"/{percorso}"), comando)
        if scritte is None:
            raise SystemExit(f"Esempio che non si può scrivere: {italiano}")
        return " ".join([f"/{self.percorso(percorso)}", *(f"{self.opzione(comando, n)}:{self._valore(parametri[n], v)}" for n, v in scritte)])

    def _valore(self, parametro, valore: str) -> str:
        if parametro.choices:
            return self.scelta(valore)
        if parametro.type.name in ("boolean", "integer", "number") or not re.search(r"[^\W\d_]{2}", valore):
            return valore
        if valore not in self._valori:
            raise SystemExit(f"Manca in wiki_testi/en/esempi.json: {valore!r}")
        return self._valori[valore]

    def testo(self, sorgente: str, gruppo: str | None = None, fratelli: set[str] = frozenset(), comando=None) -> str:
        """Un testo scritto a mano, con i comandi citati e i collegamenti nella lingua della pagina."""
        if self.italiano:
            return sorgente

        def segnaposto(m: re.Match[str]) -> str:
            tipo, valore = m.groups()
            if tipo == "o":
                percorso, opzione = valore.rsplit(":", 1)
                if opzione not in {p.name for p in self.comandi[percorso].parameters}:
                    raise SystemExit(f"/{percorso} non ha l'opzione {opzione}")
                return self.opzione(self.comandi[percorso], opzione)
            if tipo == "t":
                from core.i18n import t
                return re.sub(r"^[^\w]+", "", t(valore, self.codice))
            return {"s": self.scelta, "m": self.modulo, "menu": self.menu}[tipo](valore)

        def codice(m: re.Match[str]) -> str:
            return f"`{self._codice(m.group(1), gruppo, fratelli, comando)}`"

        def verso(m: re.Match[str]) -> str:
            italiana, pagina, titolo = m.groups()
            return f"]({pagina if italiana else self.file(pagina)}.md{titolo or ''})"

        testo = re.sub(r"\]\((it:)?([A-Z][\w-]*)\.md(#[^)]*)?\)", verso, sorgente)
        testo = re.sub(r"\{(o|s|m|menu|t):([^}]+)\}", segnaposto, testo)
        return re.sub(r"`([^`\n]+)`", codice, testo)

    def _codice(self, dentro: str, gruppo: str | None, fratelli: set[str], comando) -> str:
        """Ciò che sta tra due apici: un comando con le sue opzioni, un comando dello stesso gruppo, un'opzione del comando di cui si parla."""
        if re.match(r"/[a-z0-9]", dentro) and "…" not in dentro:
            parole = dentro[1:].split(" ")
            for quante in range(len(parole), 0, -1):
                percorso = " ".join(parole[:quante])
                if percorso in self.percorsi and (quante == len(parole) or percorso in self.comandi):
                    return self.esempio(dentro, percorso) if parole[quante:] else f"/{self.percorso(percorso)}"
            if dentro[1:] not in PAGINE_DEL_SITO:
                raise SystemExit(f"Comando che non esiste in un testo inglese: {dentro}")
            return dentro
        opzioni = {p.name for p in comando.parameters} if comando else set()
        nome, due_punti, valore = dentro.partition(":")
        if due_punti and nome in opzioni:
            percorso = comando.qualified_name
            return self.esempio(f"/{percorso} {dentro}", percorso).removeprefix(f"/{self.percorso(percorso)} ")
        if gruppo and dentro in fratelli:
            return self.nel_gruppo(gruppo, dentro)
        return self.opzione(comando, dentro) if dentro in opzioni else dentro
