"""
tests/test_cricchetto_pannello_lingue.py
========================================
Cricchetto sul pannello web nella lingua del sito (SPEC §24.1, #122, D152 aggiornata il 30/11/2026).
Cinque regole, ognuna fallisce se qualcuno la viola in futuro:
1. Nei template del pannello nessun testo scritto a mano: ogni frase passa da `t('chiave')` o `th('chiave')`. Le sole eccezioni
   sono i quattro documenti legali (informativa e termini, uno per lingua) e i nomi propri elencati qui con il loro motivo.
2. Ogni chiave `pw_*` usata nel codice o nei template esiste in tutte e 10 le lingue, con gli stessi segnaposto, gli stessi
   tag HTML e gli stessi percorsi di comando; nessuna chiave `pw_*` resta senza uso.
3. Le pagine d'errore (`_errore` e `errore`) ricevono chiavi, mai frasi.
4. Nessun template assegna a `t` o `th` (le funzioni dei testi) un significato diverso.
5. Il testo del consenso AI della pagina e' lo stesso del bot, e i documenti legali hanno l'elenco di lingue dichiarato.
Funzioni coperte: SPEC §24.1 (lingua del sito), #122
"""

from __future__ import annotations

import ast
import json
import pathlib
import re

import pytest

from core.i18n import LINGUE, carica_catalogo
from tests.support.moduli_core import moduli_core

RADICE = pathlib.Path(__file__).resolve().parent.parent
TEMPLATE = RADICE / "pannello_web" / "templates"
TOK = re.compile(r"(\{#.*?#\}|\{%.*?%\}|\{\{.*?\}\}|<!--.*?-->|<[^>]*>)", re.S)

# I documenti legali sono scritti una volta per lingua (italiano e inglese): le altre lingue mostrano l'inglese con una nota.
DOCUMENTI_LEGALI = {
    "privacy_it.html": "informativa sulla privacy, versione italiana",
    "privacy_en.html": "informativa sulla privacy, versione inglese",
    "termini_it.html": "termini di servizio, versione italiana",
    "termini_en.html": "termini di servizio, versione inglese",
}
# Parole che possono stare nei template senza passare dai file delle lingue: nomi propri e simboli.
PAROLE_AMMESSE = {"iyokai", "discord", "twitch", "kick", "utc", "api", "https", "http", "json", "png", "xp", "join", "stats"}  # join e stats: parti di indirizzi (/join/nome, /stats/id)


def _template() -> list[pathlib.Path]:
    return sorted(TEMPLATE.glob("*.html"))


def _testo_fuori_dalle_chiavi(sorgente: str) -> list[str]:
    """Le parole di testo (3 lettere o piu') scritte a mano in un template, fuori da `{{ }}` e `{% %}`."""
    trovate: list[str] = []
    grezzo = None
    for pezzo in TOK.split(sorgente):
        if not pezzo:
            continue
        if grezzo:
            if re.match(rf"</\s*{grezzo}\b", pezzo):
                grezzo = None
            continue
        if pezzo.startswith("<"):
            m = re.match(r"<(script|style)\b", pezzo)
            if m and not pezzo.endswith("/>"):
                grezzo = m.group(1)
            for valore in re.findall(r'\b(?:placeholder|title|aria-label|alt)="([^"]*)"', pezzo):
                trovate += _parole(re.sub(r"\{\{.*?\}\}", "", valore))
            continue
        if pezzo.startswith(("{#", "{%", "{{")):
            continue
        trovate += _parole(pezzo)
    return trovate


def _parole(testo: str) -> list[str]:
    return [p for p in re.findall(r"[A-Za-zÀ-ÿ]{3,}", testo) if p.lower() not in PAROLE_AMMESSE]


def _letterali_nelle_espressioni(sorgente: str) -> list[str]:
    """I testi tra apici dentro `{{ }}` e `{% %}` (fuori dalle chiavi di t/th) che non sono codici: hanno spazi o iniziano con una maiuscola."""
    trovati: list[str] = []
    for m in re.finditer(r"\{[{%](.*?)[}%]\}", sorgente, flags=re.S):
        dentro = re.sub(r"\bth?\(\s*'[^']*'", "", m.group(1))  # la chiave di t('...') e' ammessa
        dentro = re.sub(r"""\bth?\(\s*"[^"]*\"""", "", dentro)
        for a, b in re.findall(r"""'([^'{}]*)'|"([^"{}]*)\"""", dentro):
            letterale = a or b
            if not re.search(r"[A-Za-zÀ-ÿ]{3,}", letterale):
                continue
            if letterale.endswith(".html") or letterale.startswith(("/", "pw_", "%")):
                continue
            if re.search(r"\s", letterale.strip()) or letterale[:1].isupper():
                trovati.append(letterale)
    return trovati


@pytest.mark.parametrize("percorso", [p for p in _template() if p.name not in DOCUMENTI_LEGALI], ids=lambda p: p.name)
def test_nessun_testo_scritto_a_mano_nei_template(percorso):
    sorgente = percorso.read_text(encoding="utf-8")
    assert _testo_fuori_dalle_chiavi(sorgente) == [], f"{percorso.name}: testo fuori da t()/th(): spostalo nei file delle lingue"
    assert _letterali_nelle_espressioni(sorgente) == [], f"{percorso.name}: frase dentro un'espressione: usa t('chiave')"


def test_i_documenti_legali_esistono_e_non_sono_dimenticati():
    for nome in DOCUMENTI_LEGALI:
        assert (TEMPLATE / nome).is_file(), nome
    # Un documento legale in piu' non dichiarato sfuggirebbe alla regola: i soli esenti sono questi.
    legali = {p.name for p in _template() if re.match(r"(privacy|termini)_", p.name)}
    assert legali == set(DOCUMENTI_LEGALI)


def test_la_versione_inglese_dei_documenti_non_ha_frasi_italiane():
    parole_italiane = {"della", "degli", "delle", "sono", "viene", "quando", "perché", "oppure", "nella", "dopo", "giorni", "server"}
    for nome in ("privacy_en.html", "termini_en.html"):
        testo = re.sub(r"\{%.*?%\}|\{\{.*?\}\}|<[^>]*>", " ", (TEMPLATE / nome).read_text(encoding="utf-8"), flags=re.S).lower()
        trovate = {p for p in parole_italiane if re.search(rf"\b{p}\b", testo)} - {"server"}
        assert trovate == set(), f"{nome}: parole italiane {sorted(trovate)}"


# ----------------------------------------------------------------------------------------------------------------------
# 2. Le chiavi.
# ----------------------------------------------------------------------------------------------------------------------
def _sorgenti_del_pannello() -> str:
    pezzi = [p.read_text(encoding="utf-8") for p in _template()]
    for p in moduli_core() + sorted((RADICE / "cogs").rglob("*.py")):
        pezzi.append(p.read_text(encoding="utf-8", errors="ignore"))
    pezzi += [p.read_text(encoding="utf-8") for p in sorted((RADICE / "pannello_web" / "static").glob("*.js"))]
    return "\n".join(pezzi)


def _chiavi_usate() -> tuple[set[str], set[str]]:
    """(chiavi intere citate, prefissi di chiavi composte a runtime come 'pw_ai_privacy_' + valore)."""
    testo = _sorgenti_del_pannello()
    intere = set(re.findall(r"""['"](pw_[a-z0-9_]+)['"]""", testo))
    prefissi = set(re.findall(r"""["'](pw_[a-z0-9_]*_)["']\s*\+""", testo)) | set(re.findall(r"""f["'](pw_[a-z0-9_]*_)\{""", testo))
    return intere - prefissi, prefissi


def _catalogo() -> dict[str, dict[str, str]]:
    return carica_catalogo(forza=True)


def test_ogni_chiave_usata_esiste_in_tutte_le_lingue():
    intere, prefissi = _chiavi_usate()
    catalogo = _catalogo()
    mancanti = [f"{lingua}: {k}" for lingua in LINGUE for k in sorted(intere) if k not in catalogo[lingua]]
    assert mancanti == [], "Chiavi senza testo: " + "; ".join(mancanti[:20])
    for prefisso in prefissi:  # una chiave composta ha almeno un testo, in ogni lingua
        for lingua in LINGUE:
            assert any(k.startswith(prefisso) for k in catalogo[lingua]), f"{lingua}: nessuna chiave {prefisso}*"


def test_nessuna_chiave_del_pannello_resta_senza_uso():
    intere, prefissi = _chiavi_usate()
    inutili = [k for k in _catalogo()["it"] if k.startswith("pw_") and k not in intere and not any(k.startswith(p) for p in prefissi)]
    assert inutili == [], "Chiavi pw_* mai usate (toglile da tutte le lingue): " + ", ".join(inutili[:20])


def test_le_dieci_lingue_hanno_le_stesse_chiavi_pw_e_gli_stessi_segnaposto_e_tag():
    catalogo = _catalogo()
    it = {k: v for k, v in catalogo["it"].items() if k.startswith("pw_")}
    segnaposti = lambda s: sorted(re.findall(r"\{\w+\}|\{cmd:[^}]*\}", s))  # noqa: E731
    tag = lambda s: sorted(re.findall(r"<[^>]+>", s))  # noqa: E731
    problemi = []
    for lingua in LINGUE:
        propri = {k for k in catalogo[lingua] if k.startswith("pw_")}
        if propri != set(it):
            problemi.append(f"{lingua}: chiavi diverse {sorted(propri ^ set(it))[:5]}")
            continue
        for k, base in it.items():
            testo = catalogo[lingua][k]
            if not testo.strip():
                problemi.append(f"{lingua}: {k} vuota")
            if segnaposti(testo) != segnaposti(base):
                problemi.append(f"{lingua}: {k} segnaposto diversi")
            if tag(testo) != tag(base):
                problemi.append(f"{lingua}: {k} tag HTML diversi")
    assert problemi == [], "; ".join(problemi[:20])


def test_nessun_percorso_di_comando_scritto_a_mano_nelle_chiavi_pw():
    from core.percorsi_comandi import PERCORSO_A_MANO, SEGNAPOSTO

    url = re.compile(r"https?://\S+")
    a_mano = [
        f"{lingua}/{k}" for lingua, voci in _catalogo().items() for k, v in voci.items()
        if k.startswith("pw_") and PERCORSO_A_MANO.search(url.sub("", SEGNAPOSTO.sub("", v)))
    ]
    assert a_mano == [], "Percorsi scritti a mano nei testi del pannello (usa {cmd:percorso}): " + ", ".join(a_mano[:10])


# ----------------------------------------------------------------------------------------------------------------------
# 3. Gli errori.
# ----------------------------------------------------------------------------------------------------------------------
def test_le_pagine_d_errore_ricevono_chiavi_che_esistono():
    catalogo = _catalogo()["it"]
    sbagliate = []
    for percorso in sorted((RADICE / "core").rglob("web_panel_*.py")):
        albero = ast.parse(percorso.read_text(encoding="utf-8"))
        for nodo in ast.walk(albero):
            if not (isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Name) and nodo.func.id in ("_errore", "errore")):
                continue
            for arg in nodo.args[2:4]:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and arg.value not in catalogo:
                    sbagliate.append(f"{percorso.name}:{nodo.lineno} {arg.value[:40]!r}")
    assert sbagliate == [], "Pagina d'errore con una frase o una chiave che non esiste: " + "; ".join(sbagliate)


def test_i_codici_d_esito_hanno_il_loro_testo():
    from core import web_panel_server as server

    catalogo = _catalogo()
    for codice, (chiave, _) in server.ESITI.items():
        assert chiave == "pw_esito_" + codice
        for lingua in LINGUE:
            assert chiave in catalogo[lingua], (lingua, chiave)


# ----------------------------------------------------------------------------------------------------------------------
# 4. Le funzioni dei testi non si nascondono.
# ----------------------------------------------------------------------------------------------------------------------
def test_nessun_template_usa_t_o_th_come_variabile():
    cattivi = []
    for p in _template():
        for m in re.finditer(r"\{%-?\s*(?:for\s+(?:\w+\s*,\s*)*(t|th)\s*(?:,|\s+in\b)|set\s+(t|th)\s*=)", p.read_text(encoding="utf-8")):
            cattivi.append(f"{p.name}: {m.group(0)}")
    assert cattivi == [], "Un ciclo o un set chiamato t/th nasconde la funzione dei testi: " + "; ".join(cattivi)


def test_un_dato_di_pagina_non_puo_chiamarsi_come_una_funzione_dei_testi():
    from core import web_panel_lingua

    assert {"t", "th", "lingua_pagina", "lingue_sito"} <= web_panel_lingua.NOMI_RISERVATI
    sorgente = (RADICE / "core" / "pannello" / "web_panel_server.py").read_text(encoding="utf-8")
    assert "NOMI_RISERVATI" in sorgente  # `_pagina` rifiuta i dati con questi nomi


# ----------------------------------------------------------------------------------------------------------------------
# 5. Il consenso AI e le lingue dei documenti.
# ----------------------------------------------------------------------------------------------------------------------
def test_il_consenso_ai_della_pagina_e_quello_del_bot():
    from core.ai_impostazioni import TESTO_CONSENSO

    assert _catalogo()["it"]["pw_ai_consenso"] == TESTO_CONSENSO.replace("**", ""), (
        "Il testo del consenso AI e' cambiato nel bot: aggiorna `pw_ai_consenso` in tutte le lingue"
    )


def test_il_selettore_offre_tutte_le_lingue_del_bot():
    from core import web_panel_lingua

    assert [codice for codice, _ in web_panel_lingua.NOMI_LINGUE] == list(LINGUE)
    json.dumps(web_panel_lingua.NOMI_LINGUE, ensure_ascii=False)
