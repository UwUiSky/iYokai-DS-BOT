"""
scripts/genera_wiki_github.py
=============================
Le pagine dei comandi e dei moduli della wiki (`docs/wiki/`), scritte dall'albero VERO dei comandi: cosa fa ogni comando, chi può usarlo,
dove, come si scrive, le opzioni con i loro limiti e quando dice di no (letto dal codice, `scripts/rifiuti_comandi.py`).
Le spiegazioni e la divisione in sottocategorie sono scritte a mano in `scripts/wiki_testi/<gruppo>.md`: ogni comando deve averne una.
Le altre pagine italiane si scrivono direttamente in `docs/wiki/`. La versione inglese nasce da `scripts/wiki_testi/en/`: un file per gruppo, le altre
pagine in `en/pagine/`, le parole degli esempi in `en/esempi.json`. L'indice nasce da `scripts/wiki_testi/indice.json`.
Un test (`tests/test_wiki_github.py`) fallisce se una pagina è vecchia o se manca una traduzione.
Funzioni coperte: wiki dei comandi (#147)
Dipende da: scripts/albero_comandi.py, scripts/wiki_lingue.py

Uso (con DATABASE_URL di un database di prova):
    python3 scripts/genera_wiki_github.py                       # riscrive le pagine generate
    python3 scripts/genera_wiki_github.py --copia CARTELLA      # copia tutta la wiki in un clone di <repository>.wiki.git
"""

from __future__ import annotations

import asyncio
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))

from scripts.wiki_lingue import EN, FRASI, MENU, PAGINE, TESTI, Lingua, ancora, opzioni_scritte  # noqa: E402

CARTELLA = RADICE / "docs" / "wiki"
DOCS_SU_GITHUB = "https://github.com/UwUiSky/iYokai-DS-BOT/blob/main/docs"

# Pagina -> (guida scritta a mano da cui si arriva, gruppi di comandi). Un gruppo che manca qui fa fallire il generatore.
AREE: dict[str, tuple[str, tuple[str, ...]]] = {
    "Comandi-Configurazione": ("Primi-passi", ("admin-bot", "admin-bot-config", "admin-moduli", "founder", "help")),
    "Comandi-Moderazione": ("Moderazione", ("mod-sanzioni", "mod-ban", "mod-casi", "mod-canali")),
    "Comandi-AutoMod": ("AutoMod", ("admin-automod", "admin-automod-filtri")),
    "Comandi-Sicurezza": ("Sicurezza", (
        "admin-sicurezza", "admin-sicurezza-antiraid", "admin-sicurezza-antinuke", "admin-sicurezza-verifica")),
    "Comandi-Log": ("Log", ("admin-log",)),
    "Comandi-Ticket": ("Ticket", ("ticket", "admin-ticket", "admin-ticket-pannelli", "admin-ticket-opzioni")),
    "Comandi-Livelli-ed-economia": ("Livelli-ed-economia", (
        "level", "monete", "monete-clan", "admin-livelli", "admin-livelli-guadagno", "admin-livelli-rep", "admin-economia",
        "admin-economia-negozio")),
    "Comandi-Giochi": ("Giochi", (
        "fun", "giochi", "giochi-sala", "giochi-mondo", "giochi-animali", "immagini", "admin-giochi")),
    "Comandi-Musica": ("Musica", ("music", "music-playlist", "admin-musica")),
    "Comandi-Vocali": ("Vocali-temporanei", ("vocali", "admin-vocali")),
    "Comandi-Ruoli": ("Ruoli", ("admin-ruoli", "admin-ruoli-menu")),
    "Comandi-Messaggi": ("Messaggi-e-automazioni", (
        "admin-messaggi", "admin-messaggi-tag", "admin-benvenuto", "admin-automazioni", "admin-inviti", "admin-giveaway")),
    "Comandi-Avvisi": ("Avvisi", ("admin-alert",)),
    "Comandi-AI": ("Intelligenza-artificiale", ("ai", "admin-ai")),
    "Comandi-Utility": ("Utilita", ("utility", "utility-server", "utility-web")),
    "Comandi-Backup": ("Backup", ("admin-backup",)),
    "Comandi-Tornei": ("Tornei-e-anticheat", ("torneo", "admin-torneo")),
    "Comandi-App-utente": ("App-e-Desktop", ("app:app",)),
    "Comandi-NSFW": ("NSFW", ("app:nsfw",)),
    "Comandi-Owner": ("Proprietario-del-bot", ("owner", "owner-radio")),
}

ORDINE_LIVELLI = ("owner", "founder", "security", "admin", "log", "modban", "mod")  # se un comando ne chiede due vale il più stretto
# Risposte uguali per tanti comandi: spiegate una volta nella pagina «Come si leggono i comandi».
COMUNI = ("Questo modulo non è attivo su questo server", "Il server e' in panico", "Questo comando funziona solo in un server",
          "Questo comando si usa solo", "Qualcosa è andato storto")
_RISERVATO = re.compile(r"^(Solo |Serve il permesso|Non hai il permesso)|riservat[oa] ", re.I)


def _riga(testo: str) -> str:
    return " ".join(str(testo).split()).replace("|", "\\|")


def _limiti(p, lin: Lingua) -> str:
    pezzi = []
    if p.choices:
        pezzi.append(lin["scegli"] + ", ".join(_riga(lin.scelta(s.name)) for s in p.choices))
    minimo, massimo = p.min_value, p.max_value
    unita = lin["caratteri"] if p.type.name == "string" else ""
    if minimo is not None and massimo is not None:
        pezzi.append(lin["da_a"].format(minimo, massimo, unita))
    elif massimo is not None:
        pezzi.append(lin["al_massimo"].format(massimo, unita))
    elif minimo is not None:
        pezzi.append(lin["almeno"].format(minimo, unita))
    if p.type.name == "channel" and p.channel_types:
        pezzi.append(lin["tipo"] + ", ".join(dict.fromkeys(lin.tipi_canale.get(c.name, "thread") for c in p.channel_types)))
    return "; ".join(pezzi)


def _esempio(percorso: str, comando, lin: Lingua) -> str:
    def valore(p) -> str:
        return _riga(lin.scelta(p.choices[0].name)) if p.choices else lin.esempi_per_nome.get(p.name) or lin.esempi[p.type.name]

    return " ".join([f"/{lin.percorso(percorso)}", *(f"{lin.opzione(comando, p.name)}:{valore(p)}" for p in comando.parameters if p.required)])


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


def leggi_testi(gruppo: str, cartella: Path = TESTI) -> tuple[str, list[Sezione]]:
    """`<gruppo>.md`: introduzione, `## sottocategoria` con la sua introduzione, `### comando` con la spiegazione."""
    file = cartella / f"{gruppo.replace(':', '-')}.md"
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
    if (trovate := opzioni_scritte(resto, comando)) is None:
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


def _pagina(lin: Lingua, nome: str, titolo: str, *righe: str) -> str:
    """Una pagina generata: avviso, collegamento all'altra lingua, titolo e contenuto."""
    return "\n".join([lin["avviso"], "", _altra_lingua(lin, nome), "", f"# {titolo}", "", *righe]).rstrip() + "\n"


def _altra_lingua(lin: Lingua, nome: str) -> str:
    altra = Lingua(EN if lin.italiano else "it", lin.comandi, lin.percorsi)
    return lin["altra_lingua"].format(f"{altra.file(nome)}.md")


def scheda(info, istanza: str | None, diretto: str | None, testo: Testo, lin: Lingua) -> list[str]:
    """Il pezzo di pagina di un comando."""
    from scripts.rifiuti_comandi import rifiuti

    comando = info.comando
    righe = [f"### /{lin.percorso(info.percorso)}", "", f"**{_riga(lin.descrizione(info.percorso, info.descrizione))}**", "", testo.spiegazione, ""]
    livelli = [liv.value for liv in info.livelli]
    risposte = rifiuti(comando, lin.codice)
    chi = next((lin.chi[v] for v in ORDINE_LIVELLI if v in livelli), lin["dipende"] if any(_RISERVATO.search(r) for r in risposte) else lin["tutti"])
    dove = lin[istanza] if istanza else lin["nel_server"] if _solo_server(comando) else lin["anche_privato"]
    righe += [f"- **{lin['chi']}:** {chi}", f"- **{lin['dove']}:** {dove}"]
    righe += [f"- **{lin['esempio']}:** `{lin.esempio(e, info.percorso)}`" for e in testo.esempi] or [
        f"- **{lin['si_scrive']}:** `{_esempio(info.percorso, comando, lin)}`"]
    if diretto:
        righe.append(f"- **{lin['scorciatoia']}:** `/{diretto}`")
    if len(info.moduli) == 1 and not istanza:
        righe.append(f"- **{lin['modulo']}:** {lin.modulo(info.moduli[0])} (`/{lin.percorso('admin-bot setup attiva')}`)")
    if comando.parameters:
        righe += ["", lin["tabella_opzioni"], "|---|---|---|---|"]
        for p in comando.parameters:
            tipo = lin.tipi[p.type.name]
            descrizione = _riga(lin.spiegazione_opzione(info.percorso, p)) if str(p.description) != "…" else ""
            righe.append(f"| `{lin.opzione(comando, p.name)}` | {lin['si'] if p.required else lin['no']} | {descrizione or tipo} ({tipo}) | {_limiti(p, lin)} |")
    mostrate = [_riga(testo) for italiano, testo in risposte.items() if not italiano.startswith(COMUNI)]
    if mostrate:
        righe += ["", f"**{lin['rifiuti']}**", "", *(f"- {r}" for r in dict.fromkeys(mostrate))]
    return [*righe, ""]


def _nome_gruppo(gruppo: str, lin: Lingua) -> str:
    return {"app:app": "iYokai App", "app:nsfw": "iYokai NSFW"}.get(gruppo) or f"/{lin.percorso(gruppo)}"


def _file_gruppo(gruppo: str) -> str:
    return f"Gruppo-{gruppo.replace(':', '-')}"  # non «Comandi-»: `Comandi-Ticket` e `Comandi-ticket` sarebbero lo stesso file su Windows


@dataclass
class Gruppo:
    """Un gruppo di comandi con le sue parole, pronto per le pagine in una lingua."""
    nome: str
    area: str
    comandi: dict[str, object]  # nome senza il gruppo davanti -> ComandoInfo
    intro: str
    sezioni: list[Sezione]

    @property
    def pagina(self) -> str:
        return _file_gruppo(self.nome)


def prepara_gruppo(nome: str, area: str, comandi: list, lin: Lingua) -> Gruppo:
    """Legge le parole scritte a mano e controlla che ci siano tutte, una volta sola e con esempi veri."""
    prefisso = "" if nome.startswith("app:") else f"{nome} "
    veri = {c.percorso.removeprefix(prefisso): c for c in comandi}
    intro, sezioni = leggi_testi(nome)
    scritti = [n for s in sezioni for n in s.comandi]
    if sorted(scritti) != sorted(veri):
        raise SystemExit(f"wiki_testi/{nome}: senza spiegazione {sorted(set(veri) - set(scritti))}; di troppo o doppi "
                         f"{sorted(set(scritti) - set(veri)) or sorted({n for n in scritti if scritti.count(n) > 1})}")
    if not lin.italiano:
        italiane = sezioni
        intro, sezioni = leggi_testi(nome, lin.testi)
        if [list(s.comandi) for s in sezioni] != [list(s.comandi) for s in italiane]:
            raise SystemExit(f"wiki_testi/en/{nome}: sottocategorie o comandi diversi dalla versione italiana: "
                             f"{sorted(set(scritti) ^ {n for s in sezioni for n in s.comandi}) or 'cambia l ordine'}")
        fratelli = set(scritti)
        intro = lin.testo(intro, nome, fratelli)
        for italiana, sezione in zip(italiane, sezioni, strict=True):
            sezione.intro = lin.testo(sezione.intro, nome, fratelli)
            for n, testo in sezione.comandi.items():
                testo.spiegazione = lin.testo(testo.spiegazione, nome, fratelli, veri[n].comando)
                testo.esempi = italiana.comandi[n].esempi
    sbagliati = [f"  {n}: {e} -> {errore}" for s in sezioni for n, x in s.comandi.items() for e in x.esempi
                 if (errore := controlla_esempio(e, veri[n].percorso, veri[n].comando))]
    vuoti = [n for s in sezioni for n, x in s.comandi.items() if not x.spiegazione]
    if sbagliati or vuoti:
        raise SystemExit(f"wiki_testi/{nome}: esempi sbagliati\n" + "\n".join(sbagliati) + f"\nspiegazioni vuote: {vuoti}")
    return Gruppo(nome, area, veri, intro, sezioni)


def _pagina_gruppo(g: Gruppo, diretti: dict[str, str], lin: Lingua) -> str:
    istanza = g.nome.split(":")[1] if g.nome.startswith("app:") else None
    legenda = f"[{lin['legenda']}]({lin.file('Come-si-leggono-i-comandi')}.md)"
    righe = [g.intro, "", lin["testa_gruppo"].format(n=len(g.comandi), categoria=lin.collegamento(g.area), guida=lin.collegamento(AREE[g.area][0]), legenda=legenda), ""]
    for s in g.sezioni:
        righe += [f"**[{s.titolo}](#{ancora(s.titolo)})**", ""]
        for n in s.comandi:
            info = g.comandi[n]
            percorso = lin.percorso(info.percorso)
            righe.append(f"- [`/{percorso}`](#{ancora(percorso)}): {_riga(lin.descrizione(info.percorso, info.descrizione))}")
        righe.append("")
    for s in g.sezioni:
        righe += [f"## {s.titolo}", "", *([s.intro, ""] if s.intro else [])]
        for nome, testo in s.comandi.items():
            righe += scheda(g.comandi[nome], istanza, diretti.get(g.comandi[nome].percorso), testo, lin)
    return _pagina(lin, g.pagina, _nome_gruppo(g.nome, lin), *righe)


def _pagina_area(area: str, gruppi: list[Gruppo], lin: Lingua) -> str:
    righe = [lin["comandi_intro"].format(n=sum(len(g.comandi) for g in gruppi), guida=lin.collegamento(AREE[area][0])), ""]
    for g in gruppi:
        pagina = f"{lin.file(g.pagina)}.md"
        righe += [f"## [{_nome_gruppo(g.nome, lin)}]({pagina})", "", g.intro, "", lin["tabella_sotto"], "|---|---|"]
        for s in g.sezioni:
            comandi = ", ".join(f"[{lin.nel_gruppo(g.nome, n)}]({pagina}#{ancora(lin.percorso(g.comandi[n].percorso))})" for n in s.comandi)
            righe.append(f"| [{s.titolo}]({pagina}#{ancora(s.titolo)}) | {comandi} |")
        righe.append("")
    return _pagina(lin, area, lin["comandi_titolo"].format(lin.titolo(area)), *righe)


def pagina_indice(gruppi: list[Gruppo], lin: Lingua) -> str:
    """L'indice di tutta la wiki: per obiettivo, per guida e per categoria."""
    sorgente = json.loads((TESTI / "indice.json").read_text(encoding="utf-8"))
    quale = 0 if lin.italiano else 1
    pagina_di = {info.percorso: g for g in gruppi for info in g.comandi.values()}
    az = lin.collegamento("Indice-A-Z")
    righe = [lin["indice_intro"], "", *(f"- {m.format(az=az)}" for m in lin["indice_modi"]), "", f"## {lin['indice_fare']}", ""]
    for *titoli, voci in sorgente["fare"]:
        righe += [f"**{titoli[quale]}**", "", lin["tabella_fare"], "|---|---|---|"]
        for *testi, comando, guida in voci:
            percorso = lin.percorso(comando)
            righe.append(f"| {testi[quale]} | [`/{percorso}`]({lin.file(pagina_di[comando].pagina)}.md#{ancora(percorso)}) | {lin.collegamento(guida)} |")
        righe.append("")
    righe += [f"## {lin['indice_guide']}", ""]
    for *titoli, pagine in sorgente["guide"]:
        righe += [f"**{titoli[quale]}**", "", lin["tabella_guide"], "|---|---|"]
        righe += [f"| {lin.collegamento(p)} | {testi[quale]} |" for p, testi in pagine.items()]
        righe.append("")
    righe += [f"## {lin['indice_comandi']}", "", lin["indice_totale"].format(c=sum(len(g.comandi) for g in gruppi), g=len(gruppi), k=len(AREE)), "",
              " · ".join(f"[{lin.titolo(a)}](#{ancora(lin.titolo(a))})" for a in AREE), ""]
    for area, (guida, _) in AREE.items():
        suoi = [g for g in gruppi if g.area == area]
        righe += [f"### {lin.titolo(area)}", "",
                  f"[{lin['tutta']}]({lin.file(area)}.md) · " + lin["indice_categoria"].format(n=sum(len(g.comandi) for g in suoi), guida=lin.collegamento(guida)),
                  "", lin["tabella_indice"], "|---|---|---|"]
        for g in suoi:
            pagina = f"{lin.file(g.pagina)}.md"
            sotto = " · ".join(f"[{s.titolo}]({pagina}#{ancora(s.titolo)})" for s in g.sezioni)
            righe.append(f"| [{_nome_gruppo(g.nome, lin)}]({pagina}) | {sotto} | {len(g.comandi)} |")
        righe.append("")
    righe.append(f"[{lin['menu_titolo']}]({lin.file('Menu-tasto-destro')}.md)")
    return _pagina(lin, "Indice", lin.titolo("Indice"), *righe)


def _iniziale(nome: str) -> str:
    """La lettera sotto cui sta un nome: «è» sta con la E, i numeri tutti insieme."""
    lettera = unicodedata.normalize("NFD", nome[0])[0].upper()
    return lettera if lettera.isalpha() else "0-9"


def pagina_alfabetica(gruppi: list[Gruppo], lin: Lingua) -> str:
    voci = sorted((lin.nel_gruppo(g.nome, n), _nome_gruppo(g.nome, lin), g, info) for g in gruppi for n, info in g.comandi.items())
    lettere: dict[str, list[str]] = {}
    for nome, del_gruppo, g, info in voci:
        dove = f"{lin.file(g.pagina)}.md#{ancora(lin.percorso(info.percorso))}"
        lettere.setdefault(_iniziale(nome), []).append(f"- [{nome}]({dove}) · {del_gruppo}: {_riga(lin.descrizione(info.percorso, info.descrizione))}")
    righe = [lin["az_intro"].format(n=len(voci), indice=lin.collegamento("Indice")), "", " · ".join(f"[{x}](#{ancora(x)})" for x in lettere), ""]
    for lettera, elenco in lettere.items():
        righe += [f"## {lettera}", "", *elenco, ""]
    return _pagina(lin, "Indice-A-Z", lin.titolo("Indice-A-Z"), *righe)


def pagina_moduli(lin: Lingua) -> str:
    from core.premium import registry

    righe = [lin.testo(lin["moduli_intro"]), "", lin.testo(lin["moduli_premium"]), ""]
    for categoria, nome in lin.categorie.items():
        moduli = sorted((lin.modulo(m.name), m) for m in registry.modules_in_category(categoria))
        if moduli:
            righe += [f"## {nome}", "", lin["tabella_moduli"], "|---|---|---|"]
            righe += [f"| {_riga(titolo)} | {_riga(m.description if lin.italiano else m.descrizione_in(lin.codice))} | "
                      f"{lin['si'] if m.premium_capable else lin['sempre_gratis']} |" for titolo, m in moduli]
            righe.append("")
    return _pagina(lin, "Moduli", lin.titolo("Moduli"), *righe)


def pagina_menu(menu: list, app: dict[int, str], diretti: list, lin: Lingua) -> str:
    """I menu del tasto destro e i comandi diretti, che non hanno una pagina di area."""
    import discord

    from core.comandi_diretti import percorso_vero

    mancano = {m.name for m in menu} ^ set(MENU)
    if mancano:
        raise SystemExit(f"Menu del tasto destro da aggiungere o togliere in MENU: {sorted(mancano)}")
    righe = [lin["menu_intro"], ""]
    for titolo, dell_app in ((lin["menu_server"], False), (lin["menu_app"], True)):
        righe += [f"## {titolo}", "", lin["tabella_menu"], "|---|---|---|---|"]
        for nome, m in sorted((lin.menu(m.name), m) for m in menu):
            if (id(m) in app) == dell_app:
                livello, *testi = MENU[m.name]
                su = lin["su_utente"] if m.type is discord.AppCommandType.user else lin["su_messaggio"]
                chi = lin.testo(lin.chi[livello]) if livello else lin["tutti"]
                righe.append(f"| **{nome}** | {su} | {lin.testo(testi[0 if lin.italiano else 1])} | {chi} |")
        righe.append("")
    righe += [f"## {lin['brevi_titolo']}", "", lin["brevi_intro"], "", lin["tabella_brevi"], "|---|---|"]
    righe += [f"| `/{c.name}` | `/{lin.percorso(percorso_vero(c))}` |" for c in sorted(diretti, key=lambda c: c.name)]
    return _pagina(lin, "Menu-tasto-destro", lin["menu_titolo"], *righe)


INIZIO_INDICE, FINE_INDICE = "<!-- indice dei comandi -->", "<!-- fine indice dei comandi -->"


def _con_indice(testo: str, gruppi: list[Gruppo], lin: Lingua) -> str:
    """La prima pagina con dentro, tra i due segni, la tabella categoria -> gruppi."""
    prima, resto = testo.split(INIZIO_INDICE)
    _, dopo = resto.split(FINE_INDICE)
    righe = [lin["tabella_categorie"], "|---|---|"]
    for area in AREE:
        voci = [f"[{_nome_gruppo(g.nome, lin)}]({lin.file(g.pagina)}.md)" for g in gruppi if g.area == area]
        righe.append(f"| {lin.collegamento(area)} | {' · '.join(voci)} |")
    return f"{prima}{INIZIO_INDICE}\n" + "\n".join(righe) + f"\n{FINE_INDICE}{dopo}"


def pagine_a_mano(gruppi: list[Gruppo], lin: Lingua) -> dict[str, str]:
    """Le guide. In italiano la sorgente è la pagina stessa: qui si tengono aggiornati solo il collegamento all'inglese e la tabella di `Home`."""
    uscita = {}
    for nome in PAGINE:
        if nome in GENERATE or nome in AREE:
            continue
        if lin.italiano:
            testo = re.sub(r"\A🇬🇧 .*\n\n", "", (CARTELLA / f"{nome}.md").read_text(encoding="utf-8"))
        else:
            testo = lin.testo((lin.testi / "pagine" / f"{nome}.md").read_text(encoding="utf-8"))
        if nome == "Home":
            testo = _con_indice(testo, gruppi, lin)
        testa = [] if lin.italiano else [lin["avviso"], ""]
        uscita[nome] = "\n".join([*testa, _altra_lingua(lin, nome), "", testo])
    return uscita


def barra_laterale(per_lingua: list[tuple[Lingua, list[Gruppo]]]) -> str:
    """La barra è una sola per tutta la wiki: un blocco che si apre per ogni lingua."""
    guide = json.loads((TESTI / "indice.json").read_text(encoding="utf-8"))["guide"]
    righe = [FRASI["it"]["avviso"], ""]
    for lin, _ in per_lingua:
        righe += [f"{'🇮🇹' if lin.italiano else '🇬🇧'} **[{'Inizio' if lin.italiano else 'Start'}]({lin.file('Home')}.md)** · "
                  f"{lin.collegamento('Indice')} · [A-Z]({lin.file('Indice-A-Z')}.md)", ""]
    for lin, gruppi in per_lingua:
        righe += [f"<details><summary><b>{'🇮🇹 Italiano' if lin.italiano else '🇬🇧 English'}</b></summary>", ""]
        for *titoli, pagine in guide:
            righe += [f"**{titoli[0 if lin.italiano else 1]}**", "", *(f"- {lin.collegamento(p)}" for p in pagine), ""]
        righe += [f"**{lin['barra_comandi']}**", ""]
        for area in AREE:
            voci = [f"- [{_nome_gruppo(g.nome, lin)}]({lin.file(g.pagina)}.md)" for g in gruppi if g.area == area]
            righe += [f"<details><summary>{lin.titolo(area)}</summary>", "", f"- [{lin['tutta']}]({lin.file(area)}.md)", *voci, "", "</details>", ""]
        righe += ["</details>", ""]
    return "\n".join(righe).rstrip() + "\n"


GENERATE = ("Indice", "Indice-A-Z", "Moduli", "Menu-tasto-destro")


def lingua_della_wiki(codice: str, gruppi: dict[str, list]) -> Lingua:
    """La lingua con tutti i comandi che si possono citare, compresi i gruppi e i comandi brevi."""
    from core.command_search_logic import raccogli_comandi

    comandi = {i.percorso: i.comando for nome, radici in gruppi.items() if nome != "menu" for i in raccogli_comandi(radici)}
    comandi |= {c.name: c for c in gruppi.get("diretti", [])}
    percorsi = {" ".join(parole[:n]) for parole in map(str.split, comandi) for n in range(1, len(parole) + 1)}
    return Lingua(codice, comandi, percorsi)


def tutte(gruppi: dict[str, list], app: dict[int, str]) -> dict[str, str]:
    """{nome del file: testo} di tutta la wiki, nelle due lingue."""
    from discord import app_commands

    from core.comandi_diretti import percorso_vero
    from core.command_search_logic import raccogli_comandi

    assegnati = {g for _, elenco in AREE.values() for g in elenco}
    scoperti = set(gruppi) - assegnati - {"menu", "diretti"}
    if scoperti:
        raise SystemExit(f"Gruppi senza una pagina della wiki (aggiungili ad AREE): {sorted(scoperti)}")
    menu = [c for nome in ("menu", "app:app") for c in gruppi.get(nome, []) if isinstance(c, app_commands.ContextMenu)]
    diretti = gruppi.get("diretti", [])
    brevi = {percorso_vero(c): c.name for c in diretti}
    uscita, per_lingua = {}, []
    for codice in FRASI:
        lin = lingua_della_wiki(codice, gruppi)
        pronti = [prepara_gruppo(g, area, raccogli_comandi(gruppi.get(g, [])), lin) for area, (_, elenco) in AREE.items() for g in elenco]
        pagine = {g.pagina: _pagina_gruppo(g, brevi, lin) for g in pronti}
        pagine |= {area: _pagina_area(area, [g for g in pronti if g.area == area], lin) for area in AREE}
        pagine |= {"Indice": pagina_indice(pronti, lin), "Indice-A-Z": pagina_alfabetica(pronti, lin), "Moduli": pagina_moduli(lin),
                   "Menu-tasto-destro": pagina_menu(menu, app, diretti, lin), **pagine_a_mano(pronti, lin)}
        uscita |= {f"{lin.file(nome)}.md": testo for nome, testo in pagine.items()}
        per_lingua.append((lin, pronti))
    return {**uscita, "_Sidebar.md": barra_laterale(per_lingua)}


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
        for vecchia in CARTELLA.glob("*.md"):
            if vecchia.name not in pagine and "scripts/genera_wiki_github.py" in vecchia.read_text(encoding="utf-8").split("\n", 1)[0]:
                vecchia.unlink()  # un gruppo sparito o rinominato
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
