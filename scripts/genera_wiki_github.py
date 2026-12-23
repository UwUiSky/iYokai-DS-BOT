"""
scripts/genera_wiki_github.py
=============================
Le pagine dei comandi e dei moduli della wiki (`docs/wiki/`), scritte dall'albero VERO dei comandi: cosa fa ogni comando, chi può usarlo,
dove, come si scrive, le opzioni con i loro limiti e quando dice di no (letto dal codice, `scripts/rifiuti_comandi.py`).
Le spiegazioni e la divisione in sottocategorie sono scritte a mano in `scripts/wiki_testi/<gruppo>.md`: ogni comando deve averne una.
Le altre pagine della wiki sono scritte a mano; in `Home.md` e `_Sidebar.md` si aggiorna solo l'indice dei comandi. Un test (`tests/test_wiki_github.py`) fallisce se le pagine generate sono vecchie.
Funzioni coperte: wiki dei comandi (#147)
Dipende da: scripts/albero_comandi.py

Uso (con DATABASE_URL di un database di prova):
    python3 scripts/genera_wiki_github.py                       # riscrive le pagine generate
    python3 scripts/genera_wiki_github.py --copia CARTELLA      # copia tutta la wiki in un clone di <repository>.wiki.git
"""

from __future__ import annotations

import asyncio
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
CARTELLA = RADICE / "docs" / "wiki"
TESTI = RADICE / "scripts" / "wiki_testi"
DOCS_SU_GITHUB = "https://github.com/UwUiSky/iYokai-DS-BOT/blob/main/docs"
AVVISO = "<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->"

# Pagina -> (titolo, guida scritta a mano da cui si arriva, gruppi di comandi). Un gruppo che manca qui fa fallire il generatore.
AREE: dict[str, tuple[str, str, tuple[str, ...]]] = {
    "Comandi-Configurazione": ("Configurazione del bot", "Primi-passi", ("admin-bot", "admin-bot-config", "admin-moduli", "founder", "help")),
    "Comandi-Moderazione": ("Moderazione", "Moderazione", ("mod-sanzioni", "mod-ban", "mod-casi", "mod-canali")),
    "Comandi-AutoMod": ("AutoMod", "AutoMod", ("admin-automod", "admin-automod-filtri")),
    "Comandi-Sicurezza": ("Sicurezza e verifica", "Sicurezza", (
        "admin-sicurezza", "admin-sicurezza-antiraid", "admin-sicurezza-antinuke", "admin-sicurezza-verifica")),
    "Comandi-Log": ("Log", "Log", ("admin-log",)),
    "Comandi-Ticket": ("Ticket", "Ticket", ("ticket", "admin-ticket", "admin-ticket-pannelli", "admin-ticket-opzioni")),
    "Comandi-Livelli-ed-economia": ("Livelli, monete e clan", "Livelli-ed-economia", (
        "level", "monete", "monete-clan", "admin-livelli", "admin-livelli-guadagno", "admin-livelli-rep", "admin-economia",
        "admin-economia-negozio")),
    "Comandi-Giochi": ("Giochi e divertimento", "Giochi", (
        "fun", "giochi", "giochi-sala", "giochi-mondo", "giochi-animali", "immagini", "admin-giochi")),
    "Comandi-Musica": ("Musica e radio", "Musica", ("music", "music-playlist", "admin-musica")),
    "Comandi-Vocali": ("Canali vocali temporanei", "Vocali-temporanei", ("vocali", "admin-vocali")),
    "Comandi-Ruoli": ("Ruoli", "Ruoli", ("admin-ruoli", "admin-ruoli-menu")),
    "Comandi-Messaggi": ("Messaggi, benvenuti, inviti e automazioni", "Messaggi-e-automazioni", (
        "admin-messaggi", "admin-messaggi-tag", "admin-benvenuto", "admin-automazioni", "admin-inviti", "admin-giveaway")),
    "Comandi-Avvisi": ("Avvisi da Twitch, YouTube, Kick e altri", "Avvisi", ("admin-alert",)),
    "Comandi-AI": ("Intelligenza artificiale", "Intelligenza-artificiale", ("ai", "admin-ai")),
    "Comandi-Utility": ("Utilità", "Utilita", ("utility", "utility-server", "utility-web")),
    "Comandi-Backup": ("Backup del server", "Backup", ("admin-backup",)),
    "Comandi-Tornei": ("Tornei", "Tornei-e-anticheat", ("torneo", "admin-torneo")),
    "Comandi-App-utente": ("iYokai App e iYokai Desktop", "App-e-Desktop", ("app:app",)),
    "Comandi-NSFW": ("iYokai NSFW", "NSFW", ("app:nsfw",)),
    "Comandi-Owner": ("Proprietario del bot", "Proprietario-del-bot", ("owner", "owner-radio")),
}

CHI = {
    "owner": "solo il proprietario del bot",
    "founder": "solo il proprietario del server",
    "security": "chi ha il permesso «Amministratore» o il ruolo admin del bot",
    "admin": "chi ha il permesso «Gestire il server» o il ruolo admin del bot",
    "log": "chi ha il permesso «Gestire il server» o il ruolo admin del bot",
    "modban": "chi ha il permesso «Bannare i membri» o il ruolo ban del bot",
    "mod": "chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot",
}
ORDINE_LIVELLI = tuple(CHI)  # dal più stretto: se un comando ne chiede due vale il più stretto
TIPI = {
    "string": "testo", "integer": "numero intero", "number": "numero", "boolean": "sì o no", "user": "membro", "channel": "canale",
    "role": "ruolo", "mentionable": "membro o ruolo", "attachment": "file",
}
ESEMPI = {
    "integer": "10", "number": "1.5", "boolean": "True", "user": "@utente", "channel": "#canale", "role": "@ruolo", "mentionable": "@utente",
    "attachment": "(file)", "string": "testo",
}
# Valori credibili per le opzioni di testo e i numeri che tornano in tanti comandi.
ESEMPI_PER_NOME = {
    "duration": "1h", "durata": "1h", "reason": "spam", "motivo": "spam", "user_id": "123456789012345678", "guild_id": "123456789012345678",
    "utenti": "@utente1 @utente2", "case_number": "42", "caso": "42", "link": "https://esempio.it", "url": "https://esempio.it", "codice": "abc123",
    "puntata": "50", "importo": "100", "monete": "100", "domanda": "Che ore sono a Tokyo?", "titolo": "Serata giochi", "colore": "#C24A3A",
    "mese": "6", "giorno": "15", "emoji": "🦊", "lingua": "Italiano", "paese": "Italia", "citta": "Roma", "pannello": "Aiuto",
    "messaggio_id": "123456789012345678", "level": "10", "livello": "10",
}
# Risposte uguali per tanti comandi: spiegate una volta nella pagina «Come si leggono i comandi».
COMUNI = ("Questo modulo non è attivo su questo server", "Il server e' in panico", "Questo comando funziona solo in un server",
          "Questo comando si usa solo", "Qualcosa è andato storto")


_RISERVATO = re.compile(r"^(Solo |Serve il permesso|Non hai il permesso)|riservat[oa] ", re.I)


def _riga(testo: str) -> str:
    return " ".join(str(testo).split()).replace("|", "\\|")


def ancora(percorso: str) -> str:
    """L'ancora che GitHub dà al titolo di un comando."""
    return re.sub(r"[^\w\- ]", "", f"/{percorso}".lower()).replace(" ", "-")


def _limiti(p) -> str:
    pezzi = []
    if p.choices:
        pezzi.append("scegli tra: " + ", ".join(_riga(s.name) for s in p.choices))
    minimo, massimo = p.min_value, p.max_value
    unita = " caratteri" if p.type.name == "string" else ""
    if minimo is not None and massimo is not None:
        pezzi.append(f"da {minimo} a {massimo}{unita}")
    elif massimo is not None:
        pezzi.append(f"al massimo {massimo}{unita}")
    elif minimo is not None:
        pezzi.append(f"almeno {minimo}{unita}")
    if p.type.name == "channel" and p.channel_types:
        nomi = {"text": "testo", "voice": "vocale", "category": "categoria", "forum": "forum", "news": "annunci", "stage_voice": "palco"}
        pezzi.append("tipo: " + ", ".join(dict.fromkeys(nomi.get(c.name, "thread") for c in p.channel_types)))
    return "; ".join(pezzi)


def _valore(p) -> str:
    if p.choices:
        return _riga(p.choices[0].name)
    return ESEMPI_PER_NOME.get(p.name) or ESEMPI[p.type.name]


def _esempio(percorso: str, comando) -> str:
    return " ".join([f"/{percorso}", *(f"{p.name}:{_valore(p)}" for p in comando.parameters if p.required)])


@dataclass
class Testo:
    """Le parole scritte a mano su un comando, con gli esempi in più (righe che cominciano con `> `)."""
    spiegazione: str
    esempi: list[str]


@dataclass
class Sezione:
    titolo: str
    intro: str
    comandi: dict[str, Testo] = field(default_factory=dict)


def leggi_testi(gruppo: str) -> tuple[str, list[Sezione]]:
    """`scripts/wiki_testi/<gruppo>.md`: introduzione, `## sottocategoria` con la sua introduzione, `### comando` con la spiegazione."""
    file = TESTI / f"{gruppo.replace(':', '-')}.md"
    if not file.exists():
        raise SystemExit(f"Manca {file.relative_to(RADICE)}: la spiegazione del gruppo e dei suoi comandi")
    intro, *pezzi = re.split(r"^## ", file.read_text(encoding="utf-8"), flags=re.M)
    sezioni = []
    for pezzo in pezzi:
        testa, *comandi = re.split(r"^### ", pezzo, flags=re.M)
        titolo, _, resto = testa.partition("\n")
        sezione = Sezione(titolo.strip(), resto.strip())
        for c in comandi:
            nome, _, corpo = c.partition("\n")
            righe = corpo.strip().split("\n")
            if nome.strip() in sezione.comandi:
                raise SystemExit(f"{file.name}: «{nome.strip()}» è scritto due volte")
            sezione.comandi[nome.strip()] = Testo(
                "\n".join(r for r in righe if not r.startswith("> ")).strip(), [r[2:].strip() for r in righe if r.startswith("> ")])
        sezioni.append(sezione)
    return intro.strip(), sezioni


def _solo_server(comando) -> bool:
    while comando is not None:
        if comando.guild_only:
            return True
        comando = comando.parent
    return False


def controlla_esempio(esempio: str, percorso: str, comando) -> str | None:
    """Un esempio deve potersi scrivere davvero: opzioni che esistono, obbligatorie tutte presenti, scelte vere. Torna l'errore."""
    testa, *_ = re.split(r"\s\w+:", esempio, maxsplit=1)
    if testa.strip() != f"/{percorso}":
        return f"comincia con «{testa}» invece di «/{percorso}»"
    opzioni = {p.name: p for p in comando.parameters}
    resto = esempio[len(testa):]
    nomi = "|".join(sorted(map(re.escape, opzioni), key=len, reverse=True)) or "(?!)"
    trovate = re.findall(rf"\s({nomi}):(.*?)(?=\s(?:{nomi}):|$)", resto)
    # Un'opzione che non esiste finirebbe dentro il testo di quella prima: «testo:ciao colore:rosso».
    if "".join(f" {n}:{v}" for n, v in trovate) != resto or any(re.search(r"\s[a-z_]+:\S", v) for _, v in trovate):
        return f"opzioni che non esistono in «{resto.strip()}»"
    usate = dict(trovate)
    if mancano := [n for n, p in opzioni.items() if p.required and n not in usate]:
        return f"mancano le obbligatorie {mancano}"
    for nome, valore in usate.items():
        scelte = [s.name for s in opzioni[nome].choices]
        if scelte and valore not in scelte:
            return f"{nome}: «{valore}» non è tra {scelte}"
        if opzioni[nome].type.name == "boolean" and valore not in ("True", "False"):
            return f"{nome}: si scrive True o False"
        if not scelte and opzioni[nome].type.name in ("integer", "number") and not re.fullmatch(r"-?\d+(\.\d+)?", valore):
            return f"{nome}: vuole un numero, non «{valore}»"
    return None


def scheda(info, istanza: str | None, diretto: str | None, testo: Testo) -> list[str]:
    """Il pezzo di pagina di un comando."""
    from core.premium import registry
    from scripts.rifiuti_comandi import rifiuti

    comando = info.comando
    righe = [f"### /{info.percorso}", "", f"**{_riga(info.descrizione)}**", "", testo.spiegazione, ""]
    livelli = [liv.value for liv in info.livelli]
    risposte = rifiuti(comando)
    chi = next((CHI[v] for v in ORDINE_LIVELLI if v in livelli), "dipende: vedi «Quando dice di no» qui sotto" if any(_RISERVATO.search(r) for r in risposte) else "tutti")
    dove = {"nsfw": "nei canali vietati ai minori", "app": "ovunque, dopo aver installato iYokai App sul tuo account"}.get(istanza or "") or (
        "nel server" if _solo_server(comando) else "nel server e nei messaggi privati del bot")
    righe += [f"- **Chi:** {chi}", f"- **Dove:** {dove}"]
    righe += [f"- **Esempio:** `{e}`" for e in testo.esempi] or [f"- **Si scrive:** `{_esempio(info.percorso, comando)}`"]
    if diretto:
        righe.append(f"- **Scorciatoia:** `/{diretto}`")
    if len(info.moduli) == 1 and not istanza:
        righe.append(f"- **Modulo da accendere:** {registry.get(info.moduli[0]).display_name} (`/admin-bot setup attiva`)")
    if comando.parameters:
        righe += ["", "| Opzione | Serve? | Cosa ci va | Limiti |", "|---|---|---|---|"]
        for p in comando.parameters:
            descrizione = _riga(p.description) if str(p.description) != "…" else ""
            righe.append(f"| `{p.name}` | {'sì' if p.required else 'no'} | {descrizione or TIPI[p.type.name]} ({TIPI[p.type.name]}) | {_limiti(p)} |")
    risposte = [_riga(r) for r in risposte if not r.startswith(COMUNI)]
    if risposte:
        righe += ["", "**Quando dice di no, o avvisa:**", "", *(f"- {r}" for r in risposte)]
    return [*righe, ""]


def _ancora_titolo(titolo: str) -> str:
    return re.sub(r"[^\w\- ]", "", titolo.lower()).replace(" ", "-")


def _nome_gruppo(gruppo: str) -> str:
    return {"app:app": "iYokai App", "app:nsfw": "iYokai NSFW"}.get(gruppo, f"/{gruppo}")


def _file_gruppo(gruppo: str) -> str:
    return f"Gruppo-{gruppo.replace(':', '-')}"  # non «Comandi-»: `Comandi-Ticket` e `Comandi-ticket` sarebbero lo stesso file su Windows


def _pagina_gruppo(gruppo: str, comandi: list, diretti: dict[str, str], area: tuple[str, str, str]) -> tuple[str, str, list[Sezione]]:
    """(testo della pagina, introduzione, sottocategorie) di un gruppo di comandi."""
    file_area, titolo_area, guida = area
    istanza = gruppo.split(":")[1] if gruppo.startswith("app:") else None
    prefisso = "" if istanza else f"{gruppo} "
    veri = {c.percorso.removeprefix(prefisso): c for c in comandi}
    intro, sezioni = leggi_testi(gruppo)
    scritti = [nome for s in sezioni for nome in s.comandi]
    if sorted(scritti) != sorted(veri):
        raise SystemExit(f"wiki_testi/{gruppo}: senza spiegazione {sorted(set(veri) - set(scritti))}; di troppo o doppi "
                         f"{sorted(set(scritti) - set(veri)) or sorted({n for n in scritti if scritti.count(n) > 1})}")
    sbagliati = [f"  {n}: {e} -> {errore}" for s in sezioni for n, x in s.comandi.items() for e in x.esempi
                 if (errore := controlla_esempio(e, veri[n].percorso, veri[n].comando))]
    vuoti = [n for s in sezioni for n, x in s.comandi.items() if not x.spiegazione]
    if sbagliati or vuoti:
        raise SystemExit(f"wiki_testi/{gruppo}: esempi sbagliati\n" + "\n".join(sbagliati) + f"\nspiegazioni vuote: {vuoti}")
    righe = [AVVISO, "", f"# {_nome_gruppo(gruppo)}", "", intro, "",
             f"{len(comandi)} comandi · Categoria: [{titolo_area}]({file_area}.md) · Guida: [{guida.replace('-', ' ')}]({guida}.md) · "
             "[Come si leggono le schede](Come-si-leggono-i-comandi.md)", ""]
    for s in sezioni:
        righe += [f"**[{s.titolo}](#{_ancora_titolo(s.titolo)})**", ""]
        righe += [f"- [`/{veri[n].percorso}`](#{ancora(veri[n].percorso)}): {_riga(veri[n].descrizione)}" for n in s.comandi]
        righe.append("")
    for s in sezioni:
        righe += [f"## {s.titolo}", "", *([s.intro, ""] if s.intro else [])]
        for nome, testo in s.comandi.items():
            righe += scheda(veri[nome], istanza, diretti.get(veri[nome].percorso), testo)
    return "\n".join(righe).rstrip() + "\n", intro, sezioni


def pagine_comandi(gruppi: dict[str, list]) -> dict[str, str]:
    """{nome del file: testo}: una pagina di indice per area e una pagina per gruppo."""
    from core.command_search_logic import raccogli_comandi
    from core.comandi_diretti import percorso_vero

    assegnati = {g for _, _, elenco in AREE.values() for g in elenco}
    scoperti = set(gruppi) - assegnati - {"menu", "diretti"}
    if scoperti:
        raise SystemExit(f"Gruppi senza una pagina della wiki (aggiungili ad AREE): {sorted(scoperti)}")
    diretti = {percorso_vero(c): c.name for c in gruppi.get("diretti", [])}
    uscita = {}
    for file, (titolo, guida, elenco) in AREE.items():
        blocchi, totale = [], 0
        for gruppo in elenco:
            comandi = raccogli_comandi(gruppi.get(gruppo, []))
            totale += len(comandi)
            pagina = _file_gruppo(gruppo)
            uscita[f"{pagina}.md"], intro, sezioni = _pagina_gruppo(gruppo, comandi, diretti, (file, titolo, guida))
            blocchi += [f"## [{_nome_gruppo(gruppo)}]({pagina}.md)", "", intro, "", "| Sottocategoria | Comandi |", "|---|---|"]
            for s in sezioni:
                elenco_comandi = ", ".join(f"[{n}]({pagina}.md#{ancora(n if gruppo.startswith('app:') or n == gruppo else f'{gruppo} {n}')})" for n in s.comandi)
                blocchi.append(f"| [{s.titolo}]({pagina}.md#{_ancora_titolo(s.titolo)}) | {elenco_comandi} |")
            blocchi.append("")
        uscita[f"{file}.md"] = "\n".join([
            AVVISO, "", f"# Comandi: {titolo}", "", f"{totale} comandi. Come si configura, passo per passo: [{guida.replace('-', ' ')}]({guida}.md).", "",
            *blocchi]).rstrip() + "\n"
    return uscita


NOMI_CATEGORIE = {
    "moderation": "Moderazione", "automod": "AutoMod", "security": "Sicurezza", "logging": "Log", "tickets": "Ticket", "leveling": "Livelli ed economia",
    "community": "Community", "utility": "Utilità", "music": "Musica", "voice": "Vocali", "fun": "Divertimento",
}


def pagina_moduli() -> str:
    from core.premium import registry

    righe = [AVVISO, "", "# Moduli", "",
             "Ogni server accende solo i moduli che gli servono, con `/admin-bot setup attiva` o dal pannello web. Un modulo spento non fa niente e i "
             "suoi comandi rispondono che è spento.", "",
             "«Può diventare Premium» vuol dire che il proprietario del bot può riservarlo ai server Premium: vedi [Premium](Premium.md).", ""]
    for categoria, nome in NOMI_CATEGORIE.items():
        moduli = sorted(registry.modules_in_category(categoria), key=lambda m: m.display_name)
        if moduli:
            righe += [f"## {nome}", "", "| Modulo | Cosa fa | Può diventare Premium |", "|---|---|---|"]
            righe += [f"| {_riga(m.display_name)} | {_riga(m.description)} | {'sì' if m.premium_capable else 'no, sempre gratis'} |" for m in moduli]
            righe.append("")
    return "\n".join(righe).rstrip() + "\n"


# Menu del tasto destro: Discord non dà loro una descrizione, quindi sta qui. Un menu senza riga fa fallire il generatore.
MENU = {
    "Scheda moderazione": ("mod", "Apre la scheda dell'utente (date, casi, note, rischio) con cinque tasti rapidi per le sanzioni."),
    "Segnala messaggio": (None, "Manda il messaggio allo staff, come `/utility report`."),
    "Apri ticket": (None, "Apre un ticket partendo dal messaggio. Lo staff può aggiungere anche l'autore del messaggio."),
    "Salva citazione": (None, "Salva il messaggio tra le citazioni del server."),
    "Richiedi copia sicura": ("messaggi", "Mostra solo a te una copia ripulita degli allegati (al massimo 5), senza aprire l'originale."),
    "Riestrai giveaway": ("admin", "Sull'annuncio di un giveaway finito: estrae altri vincitori tra chi ha partecipato."),
    "Orari nel mio fuso": (None, "Riscrive gli orari del messaggio in modo che ognuno li veda nel proprio fuso."),
    "Statistiche del membro": ("viste", "Le statistiche del membro negli ultimi 30 giorni."),
    "Statistiche del canale": ("viste", "Le statistiche del canale dove sta il messaggio, negli ultimi 30 giorni."),
    "Profilo": (None, "La scheda pubblica dell'utente."),
    "Testo pulito": (None, "Il testo del messaggio senza formattazione, pronto da copiare."),
    "Stato rete iYokai": (None, "Solo su te stesso: dice in quanti server della rete dei ban compare il tuo account."),
    "Traduci": (None, "Traduce il messaggio nella tua lingua."),
    "Salva nei segnalibri": (None, "Mette il messaggio nei tuoi segnalibri (`/segnalibri elenco`)."),
    "Ricordamelo": (None, "Ti ricorda il messaggio in privato, tra il tempo che scegli."),
    "Citazione come immagine": (None, "Fa un'immagine con il testo e l'autore del messaggio."),
    "Meme da questa immagine": (None, "Fa un meme con l'immagine del messaggio."),
    "Controlla i link": (None, "Dice se i link del messaggio sembrano pericolosi."),
    "Segnala alla rete iYokai": (None, "Segnala il messaggio a chi gestisce iYokai."),
    "Spiega o riassumi": (None, "Spiega o riassume il messaggio con l'AI."),
    "Salva come risposta pronta": (None, "Salva il testo tra le tue risposte pronte."),
    "Trascrivi vocale": (None, "Scrive il testo di un messaggio vocale."),
    "Leggi ad alta voce": (None, "Ti manda in privato il messaggio letto a voce."),
}
CHI_MENU = {None: "tutti", "mod": CHI["mod"], "admin": CHI["admin"], "messaggi": "chi ha il permesso «Gestire i messaggi»",
            "viste": "tutti, oppure solo i ruoli scelti con `/admin-moduli statistiche impostazioni`"}


def pagina_menu(menu: list, app: dict[int, str], diretti: list) -> str:
    """I menu del tasto destro e i comandi diretti, che non hanno una pagina di area."""
    import discord

    from core.comandi_diretti import percorso_vero

    mancano = {m.name for m in menu} ^ set(MENU)
    if mancano:
        raise SystemExit(f"Menu del tasto destro da aggiungere o togliere in MENU: {sorted(mancano)}")
    righe = [AVVISO, "", "# Menu del tasto destro e comandi brevi", "",
             "Un menu si apre con il tasto destro (o tenendo premuto dal telefono) su un utente o su un messaggio, alla voce **App**.", ""]
    for titolo, dell_app in (("Nel server (bot principale)", False), ("Ovunque, con iYokai App sul tuo account", True)):
        righe += [f"## {titolo}", "", "| Menu | Su cosa | Cosa fa | Chi |", "|---|---|---|---|"]
        for m in sorted(menu, key=lambda m: m.name):
            if (id(m) in app) == dell_app:
                livello, testo = MENU[m.name]
                su = "un utente" if m.type is discord.AppCommandType.user else "un messaggio"
                righe.append(f"| **{m.name}** | {su} | {testo} | {CHI_MENU[livello]} |")
        righe.append("")
    righe += ["## Comandi brevi", "", "Fanno la stessa cosa del comando lungo, con gli stessi permessi.", "", "| Breve | Comando vero |", "|---|---|"]
    righe += [f"| `/{c.name}` | `/{percorso_vero(c)}` |" for c in sorted(diretti, key=lambda c: c.name)]
    return "\n".join(righe).rstrip() + "\n"


INIZIO_INDICE, FINE_INDICE = "<!-- indice dei comandi -->", "<!-- fine indice dei comandi -->"


def _con_indice(nome: str, gruppi: dict[str, list], per_la_barra: bool) -> str:
    """Una pagina scritta a mano con dentro, tra i due segni, l'indice categoria -> gruppi tenuto aggiornato."""
    prima, resto = (CARTELLA / nome).read_text(encoding="utf-8").split(INIZIO_INDICE)
    _, dopo = resto.split(FINE_INDICE)
    righe = [] if per_la_barra else ["| Categoria | Gruppi di comandi |", "|---|---|"]
    for file, (titolo, _, elenco) in AREE.items():
        voci = [f"[{_nome_gruppo(g)}]({_file_gruppo(g)}.md)" for g in elenco if gruppi.get(g)]
        if per_la_barra:
            righe += [f"<details><summary>{titolo}</summary>", "", f"- [Tutta la categoria]({file}.md)", *(f"- {v}" for v in voci), "", "</details>", ""]
        else:
            righe.append(f"| [{titolo}]({file}.md) | {' · '.join(voci)} |")
    return f"{prima}{INIZIO_INDICE}\n" + "\n".join(righe).rstrip() + f"\n{FINE_INDICE}{dopo}"


def tutte(gruppi: dict[str, list], app: dict[int, str]) -> dict[str, str]:
    from discord import app_commands

    menu = [c for nome in ("menu", "app:app") for c in gruppi.get(nome, []) if isinstance(c, app_commands.ContextMenu)]
    return {**pagine_comandi(gruppi), "Moduli.md": pagina_moduli(),
            "Menu-tasto-destro.md": pagina_menu(menu, app, gruppi.get("diretti", [])),
            "Home.md": _con_indice("Home.md", gruppi, False), "_Sidebar.md": _con_indice("_Sidebar.md", gruppi, True)}


def copia(verso: Path) -> int:
    """Copia la wiki nel suo repository. Lì i collegamenti tra pagine si scrivono senza `.md`, e quelli alle altre cartelle di `docs/`
    diventano indirizzi interi."""
    if not (verso / ".git").exists():
        raise SystemExit(f"{verso} non è un clone della wiki: git clone https://github.com/<proprietario>/<repository>.wiki.git")
    pagine = sorted(CARTELLA.glob("*.md"))
    for vecchia in verso.glob("*.md"):
        vecchia.unlink()
    for p in pagine:
        testo = re.sub(r"\]\(([\w-]+)\.md(#[^)]*)?\)", r"](\1\2)", p.read_text(encoding="utf-8"))
        testo = testo.replace("](../", f"]({DOCS_SU_GITHUB}/")
        (verso / p.name).write_text(testo, encoding="utf-8")
    return len(pagine)


async def main() -> None:
    from core.percorsi_comandi import imposta_id_comandi
    from scripts.albero_comandi import carica_radici, chiudi
    from scripts.elenco_comandi_per_lingua import categorie

    radici, bots = await carica_radici()
    try:
        app = {id(c): f"app:{altro.istanza}" for altro in bots[1:] for c in altro.tree.get_commands()}
        imposta_id_comandi({})
        pagine = tutte(categorie(radici, app), app)
        for nome, testo in pagine.items():
            (CARTELLA / nome).write_text(testo, encoding="utf-8")
        print(f"Scritte {len(pagine)} pagine in {CARTELLA}")
    finally:
        await chiudi(bots)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--copia":
        print(f"Copiate {copia(Path(sys.argv[2]))} pagine")
    else:
        asyncio.run(main())
