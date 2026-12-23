"""
tests/test_riferimenti_comandi.py
=================================
Ogni `/comando sotto...` citato in una stringa o docstring di main.py,
cogs/ e core/ deve esistere nell'albero vero (tests/support/full_tree.py), o in quello
di un'istanza separata (NSFW, App).
Così un comando spostato non lascia messaggi con il nome vecchio.
Funzioni coperte: SPEC §20 (NF-05), F7 passo 4
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

from discord import app_commands

from core.command_groups import GRUPPI, GRUPPI_SOLO_OWNER
from tests.support.full_tree import build_full_bot, build_separate_trees, close_full_bot, connect_db_if_needed

RADICE = Path(__file__).resolve().parent.parent

# `/nome` (anche tra apici o virgolette; non preceduto da lettere, `/`, `<`, `:`, `.`, `@`) seguito da fino a 3 parole.
_RIFERIMENTO = re.compile(r"(?<![\w/<:.\-@#}])/([a-z][a-z0-9_-]*)(?![\w/-])((?: [a-z][a-z0-9_-]*){0,3})")

# Parole italiane che, dopo un gruppo, iniziano la frase e non sono un sotto-comando.
_PAROLE_DI_FRASE = frozenset(
    "a al alla con da dal del della di e ed i il in la le lo nel nella nello o per se su un una "
    "non come che ma poi prima dopo anche solo senza quando dove".split()
)

# Riferimenti che non sono comandi del bot. Ogni voce ha il suo motivo.
ECCEZIONI: frozenset[str] = frozenset(
    {
        # segnaposto del modulo "richiedi comando": il nome che l'utente vorrebbe, non un comando vero
        "/esempio",
        # D167: ambito della firma S3 e pagina tornei del pannello (/server/<id>/tornei)
        "/aws4_request",
        "/tornei",
        "/esempio parametro",
        # hub degli streamer del pannello (core/pannello/web_panel_hub.py) e chat incorporata di Twitch: indirizzi web, non comandi
        "/hub",
        "/chat",
        # rotte del pannello nella tabella dei livelli di accesso (core/pannello/web_panel_accesso.py), non comandi
        "/modelli",
        "/modulo",
        "/ruolo",
        "/lingua",
        "/permessi",
        "/panoramica",
        # cartella di sistema Linux citata dalla sandbox (core/immagini/immagini_sandbox.py)
        "/sys",
        # percorsi delle pagine del pannello web (core/pannello/web_panel_server.py), non comandi
        "/accedi",
        "/callback",
        "/esci",
        "/wiki",
        "/marchio",
        "/aspetto",
        "/miei-dati",
        "/ruoli-collegati",
        "/ruoli",
        "/twitch",
        "/discord",
        "/backup",
        "/miei-inviti",
        "/inviti",
        "/privacy",
        "/termini",
        "/proprietario",
        # pagine del pannello web aggiunte in r1web (core/pannello/web_panel_pagine.py, web_panel_panoramica.py)
        "/accesso",
        "/vocali",
        "/statistiche",
        "/classifica",
        "/api",
        "/avvisi",
        "/opzioni",  # sotto-pagina delle trascrizioni dei ticket (core/pannello/web_panel_ticket_trascrizioni.py)
        # pagina del pannello web `/server/<id>/ai` (core/pannello/web_panel_server.py): non è il comando `/admin-ai`
        "/ai",
        # pagina pubblica del pannello web per entrare nel server (core/pannello/web_panel_join.py): non è un comando
        "/join",
        # pagina del sito per la data di nascita del bot NSFW (core/pannello/web_panel_nsfw_eta.py, D195): non è un comando
        "/nsfw-eta",
        # l'app web del pannello (core/pannello/web_panel_app.py, D230): pagina, manifesto e script delle notifiche
        "/app", "/manifest", "/sw",
        "/risposte",
        # parte dell'indirizzo di un servizio di GIF (core/giochi/gif_fonti.py): non è un comando
        "/gif",
        # pagina pubblica di una clip e sua azione di rimozione (core/pannello/web_panel_clip.py, core/app/clip_servizio.py)
        "/clip",
        "/rimuovi",
        # indirizzi delle API di Instagram e di X per l'invio delle clip (core/app/clip_connettori.py)
        "/media",
        "/media_publish",
        "/tweets",
        # file del manifesto firmato dei rilasci del Desktop (core/base/rilasci.py), non un comando
        "/manifesto",
        # pagine del pannello web e loro azioni (core/web_panel_*.py, WP1): non sono comandi
        "/moderazione", "/tag-gruppi", "/log-personalizzati", "/alias", "/sicurezza", "/politica", "/automod",
        "/aggiungi", "/togli", "/prefisso", "/emergenza", "/parole", "/voce", "/elenchi", "/comando", "/richiesto",
        "/verifica", "/trappola", "/menu-ruoli", "/negozio", "/altre", "/strumenti", "/pannelli",
        "/card",  # editor della card dei livelli (core/pannello/web_panel_editor_immagini.py)
    }
)


def riferimenti_nel_codice() -> list[tuple[str, int, str]]:
    """(file, riga, riferimento grezzo) per ogni `/comando ...` nelle stringhe di main.py, cogs/ e core/."""
    trovati = []
    file = [RADICE / "main.py"] + [p for c in ("cogs", "core") for p in sorted((RADICE / c).rglob("*.py"))]
    for percorso in file:
        albero = ast.parse(percorso.read_text(encoding="utf-8"))
        for nodo in ast.walk(albero):
            if isinstance(nodo, ast.Constant) and isinstance(nodo.value, str):
                for m in _RIFERIMENTO.finditer(nodo.value):
                    grezzo = "/" + m.group(1) + m.group(2)
                    riga = nodo.lineno + nodo.value.count("\n", 0, m.start())
                    trovati.append((str(percorso.relative_to(RADICE)), riga, grezzo))
    return trovati


def errore_del_riferimento(grezzo: str, radici: dict[str, object]) -> str | None:
    """None se il riferimento esiste nell'albero, altrimenti il motivo."""
    parole = grezzo[1:].split(" ")
    nodo = radici.get(parole[0])
    if nodo is None:
        return f"'/{parole[0]}' non è un comando di primo livello"
    percorso = [parole[0]]
    for parola in parole[1:]:
        if not isinstance(nodo, app_commands.Group):
            break  # dopo una foglia c'è prosa
        figlio = nodo.get_command(parola)
        if figlio is None:
            if parola in _PAROLE_DI_FRASE:
                break
            return f"'/{' '.join(percorso)}' non ha '{parola}'"
        nodo = figlio
        percorso.append(parola)
    return None


def test_il_riconoscitore_distingue_comandi_e_prosa():
    assert [g for _, _, g in _trovati_in("usa /admin-bot setup attiva per attivarlo")] == ["/admin-bot setup attiva per"]
    assert _trovati_in("vedi https://x.it/users/me e cogs/utility/setup.py") == []
    assert _trovati_in("percorso /guilds/123") == []
    assert _trovati_in('("POST", "/menu-ruoli/immagine")') == []  # mai un pezzo di un nome con il trattino
    assert [g for _, _, g in _trovati_in("Run `/admin-bot setup attiva`.")] == ["/admin-bot setup attiva"]
    assert [g for _, _, g in _trovati_in('scrivi "/setup" o \'/play\'')] == ["/setup", "/play"]


def _trovati_in(testo: str) -> list[tuple[str, int, str]]:
    return [("t", 0, "/" + m.group(1) + m.group(2)) for m in _RIFERIMENTO.finditer(testo)]


async def test_ogni_comando_citato_nei_messaggi_esiste_nell_albero():
    creato_qui = await connect_db_if_needed()
    bot, falliti = await build_full_bot()
    try:
        assert not falliti, f"Cog falliti nel caricamento: {falliti}"
        radici = {c.name: c for c in bot.tree.get_commands()}
        for nome_owner in GRUPPI_SOLO_OWNER:  # /owner e /owner-radio vivono solo nel server dell'owner
            radici.setdefault(nome_owner, GRUPPI[nome_owner])
        from cogs.utility.livelli_comandi import crea_gruppi

        radici.update({g.name: g for g in crea_gruppi()})  # /premium e /vip nascono solo quando servono (D57)
        separati = await build_separate_trees()
        for altro in separati:  # istanze con un albero proprio (NSFW, App)
            for c in altro.tree.get_commands():
                radici.setdefault(c.name, c)  # il principale vince: `/assistente` esiste anche in iYokai App (app diversa)
            await altro.close()
        errori = []
        for file, riga, grezzo in riferimenti_nel_codice():
            if grezzo in ECCEZIONI:
                continue
            motivo = errore_del_riferimento(grezzo, radici)
            if motivo:
                errori.append(f"{file}:{riga} cita '{grezzo}': {motivo}")
        assert not errori, "Comandi citati che non esistono:\n" + "\n".join(errori)
    finally:
        await close_full_bot(bot)
        if creato_qui:
            from core.database import db as db_singleton

            await db_singleton.close()
