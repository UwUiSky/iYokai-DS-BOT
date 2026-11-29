"""
tests/support/frasi_nel_codice.py
=================================
Trova le frasi per gli utenti scritte nel codice (cogs/ e core/), senza passare dai file delle lingue.
Funzioni coperte: SPEC 21.1 (lingue), #77
Usato da: tests/test_cricchetto_frasi_nel_codice.py
"""

import ast
import pathlib
import re
from dataclasses import dataclass

RADICE = pathlib.Path(__file__).resolve().parent.parent.parent

# Funzioni il cui primo argomento (o `content=`) arriva all'utente.
INVIO = {"send", "send_message", "edit_message", "edit", "edit_original_response", "send_modal", "reply"}
# Classi dell'interfaccia: keyword che arrivano all'utente.
# `app_commands.Choice(name=)` non c'e': i nomi delle scelte sono parte della definizione del comando
# e li traduce il traduttore dei comandi (lavoro del blocco D2, percorsi dei comandi).
CLASSI_UI = {
    "Button": ("label", "placeholder"),
    "Select": ("placeholder",),
    "SelectOption": ("label", "description"),
    "TextInput": ("label", "placeholder"),
    "Modal": ("title",),
    "Label": ("text", "description"),  # discord.ui.Label di una finestra
    "Embed": ("title", "description"),
    # Decoratori dei bottoni e delle tendine di una view: `@discord.ui.button(label=...)`, `@ui.select(placeholder=...)`.
    "button": ("label",),
    "select": ("placeholder",),
    "user_select": ("placeholder",),
    "role_select": ("placeholder",),
    "channel_select": ("placeholder",),
    "mentionable_select": ("placeholder",),
}
# Classi di errore il cui primo argomento e' una CHIAVE dei file delle lingue: mai una frase.
ERRORI_CON_CHIAVE = {"ErroreTesto", "ErroreConfigurazione", "ErroreRegola"}
# Testi che non sono frasi: nomi propri, sigle, unita'. Elenco stretto e motivato.
ESENTI = {
    "RAM", "CPU", "Lavalink", "PostgreSQL", "Patreon", "YouTube", "Spotify", "Twitch", "Discord", "TikTok",
    "Webhook", "Premium", "VIP", "OK", "ID", "XP", "PNG", "JPEG", "GIF", "Ping", "iYokai", "Yokai",
}


@dataclass
class Trovata:
    """Una frase scritta nel codice: dove, quale testo, e il modello con i segnaposto."""

    file: str
    riga: int
    nodo: ast.AST
    chiamata: ast.Call
    modello: str
    segnaposto: list  # [(nome, ast.expr, specifica)]
    nome: str = ""  # per i dizionari: il nome a cui sono assegnati (serve a scrivere le eccezioni motivate)

    def breve(self) -> str:
        return f"{self.file}:{self.riga}: {self.modello[:60]!r}"


def e_frase(testo: str) -> bool:
    """Vero se nel testo ci sono almeno tre lettere di fila fuori da un link e il testo non e' un nome proprio."""
    senza_link = re.sub(r"https?://\S+", "", testo or "")
    senza_segnaposto = re.sub(r"\{[^}]*\}", "", senza_link)
    if senza_segnaposto.strip() in ESENTI:
        return False
    return re.search(r"[^\W\d_]{3}", senza_segnaposto) is not None


def _nome_segnaposto(espressione: ast.expr, usati: set, indice: int) -> str:
    """Un nome leggibile per il segnaposto: quello della variabile o dell'attributo, altrimenti p1, p2..."""
    base = None
    if isinstance(espressione, ast.Name):
        base = espressione.id
    elif isinstance(espressione, ast.Attribute):
        base = espressione.attr
    if base:
        base = base.lower()
    if not base or not base.isidentifier() or base.startswith("_"):
        base = f"p{indice}"
    nome, n = base, 2
    while nome in usati:
        nome, n = f"{base}{n}", n + 1
    return nome


def a_modello(nodo: ast.AST):
    """
    (modello, segnaposto) se il nodo e' un testo fatto di costanti e parti variabili, altrimenti None.
    Gestisce: costante, f-string, somma di testi, `"..".format(...)`.
    """
    segnaposto: list = []
    usati: set = set()

    def nuovo(espressione, specifica=""):
        for nome, gia, spec in segnaposto:
            if ast.dump(gia) == ast.dump(espressione) and spec == specifica:
                return nome
        nome = _nome_segnaposto(espressione, usati, len(segnaposto) + 1)
        usati.add(nome)
        segnaposto.append((nome, espressione, specifica))
        return nome

    def esci(testo):
        return testo.replace("{", "{{").replace("}", "}}")

    def parte(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            return esci(n.value)
        if isinstance(n, ast.JoinedStr):
            fuori = []
            for v in n.values:
                if isinstance(v, ast.Constant):
                    fuori.append(esci(str(v.value)))
                elif isinstance(v, ast.FormattedValue):
                    spec = ""
                    if v.format_spec is not None:
                        spec = "".join(s.value for s in v.format_spec.values if isinstance(s, ast.Constant))
                    conv = {115: "!s", 114: "!r", 97: "!a"}.get(v.conversion, "")
                    nome = nuovo(v.value, conv + (":" + spec if spec else ""))
                    fuori.append("{" + nome + conv + (":" + spec if spec else "") + "}")
            return "".join(fuori)
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
            a, b = parte(n.left), parte(n.right)
            return a + b if a is not None and b is not None else None
        if (
            isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "format"
            and isinstance(n.func.value, ast.Constant) and isinstance(n.func.value.value, str)
            and not n.keywords and not any(isinstance(a, ast.Starred) for a in n.args)
        ):
            testo = n.func.value.value
            if re.search(r"\{[^}]*[^\w}][^}]*\}", testo) or "{}" not in testo and re.search(r"\{\d", testo):
                return None
            argomenti = iter(n.args)
            try:
                return re.sub(r"\{\}", lambda _m: "{" + nuovo(next(argomenti)) + "}", testo)
            except StopIteration:
                return None
        # Una parte variabile in una somma di testi: diventa un segnaposto.
        return "{" + nuovo(n) + "}"

    if not isinstance(nodo, (ast.Constant, ast.JoinedStr, ast.BinOp, ast.Call)):
        return None
    if isinstance(nodo, ast.Constant) and not isinstance(nodo.value, str):
        return None
    if isinstance(nodo, ast.Call) and not (isinstance(nodo.func, ast.Attribute) and nodo.func.attr == "format"):
        return None
    if isinstance(nodo, ast.BinOp) and not isinstance(nodo.op, ast.Add):
        return None
    modello = parte(nodo)
    if modello is None:
        return None
    return modello, segnaposto


def _rami(nodo: ast.AST):
    """I testi possibili di un valore: i due rami di `a if c else b`, altrimenti il valore stesso."""
    if isinstance(nodo, ast.IfExp):
        yield from _rami(nodo.body)
        yield from _rami(nodo.orelse)
    else:
        yield nodo


def _nome(funzione) -> str | None:
    return funzione.attr if isinstance(funzione, ast.Attribute) else getattr(funzione, "id", None)


def _candidati(chiamata: ast.Call):
    nome = _nome(chiamata.func)
    if nome in INVIO:
        yield from chiamata.args[:1]
        yield from (k.value for k in chiamata.keywords if k.arg == "content")
    if nome in CLASSI_UI:
        yield from (k.value for k in chiamata.keywords if k.arg in CLASSI_UI[nome])
    if nome == "add_field":
        yield from chiamata.args[:2]
        yield from (k.value for k in chiamata.keywords if k.arg in ("name", "value"))
    if nome in ("set_footer", "set_author"):
        yield from chiamata.args[:1]
        yield from (k.value for k in chiamata.keywords if k.arg in ("text", "name"))


def trova_in_file(percorso: pathlib.Path, albero: ast.AST | None = None) -> list[Trovata]:
    """Tutte le frasi scritte nel codice di un file (`albero`: l'albero gia' letto, se chi chiama lo ha)."""
    if albero is None:
        try:
            albero = ast.parse(percorso.read_text(encoding="utf-8"))
        except (OSError, SyntaxError):
            return []
    rel = str(percorso.relative_to(RADICE))
    trovate: list[Trovata] = []
    for n in ast.walk(albero):
        if not isinstance(n, ast.Call):
            continue
        for candidato in _candidati(n):
            for ramo in _rami(candidato):
                risultato = a_modello(ramo)
                if risultato is None:
                    continue
                modello, segnaposto = risultato
                if e_frase(re.sub(r"\{[^{}]*\}", "", modello.replace("{{", "").replace("}}", ""))):
                    trovate.append(Trovata(rel, ramo.lineno, ramo, n, modello, segnaposto))
    trovate += _trova_extra(albero, rel)
    return trovate


def _e_finestra(classe: ast.ClassDef) -> bool:
    """Vero se la classe e' una finestra (Modal): una delle basi ha `Modal` nel nome."""
    return any("Modal" in (_nome(b) or "") for b in classe.bases)


def _frase_in_dizionario(testo: str) -> bool:
    """Vero se il valore di un dizionario e' una frase italiana (non una chiave tecnica senza spazi)."""
    from tests.support.caccia_frasi import italiano

    if re.fullmatch(r"[a-z0-9_.:/\-]+", testo or ""):
        return False
    if " " not in testo.strip() and testo.isascii():
        return False
    return e_frase(testo) and italiano(re.sub(r"\{[^}]*\}", "", testo))


def _trova_extra(albero: ast.AST, rel: str) -> list[Trovata]:
    """
    Le frasi che le chiamate non mostrano: `title=` tra le keyword di una classe Modal o come attributo di classe,
    e i valori stringa dei dizionari di etichette (ETICHETTE, MESSAGGI, VISTE...) assegnati a un nome.
    """
    fuori: list[Trovata] = []

    def aggiungi(nodo, testo, nome=""):
        modello = testo.replace("{", "{{").replace("}", "}}")
        fuori.append(Trovata(rel, nodo.lineno, nodo, None, modello, [], nome))

    for n in ast.walk(albero):
        if isinstance(n, ast.ClassDef) and _e_finestra(n):
            for k in n.keywords:
                if k.arg == "title" and isinstance(k.value, ast.Constant) and isinstance(k.value.value, str):
                    if e_frase(k.value.value):
                        aggiungi(k.value, k.value.value)
            for r in n.body:
                if (
                    isinstance(r, ast.Assign) and isinstance(r.value, ast.Constant) and isinstance(r.value.value, str)
                    and any(getattr(t, "id", "") == "title" for t in r.targets) and e_frase(r.value.value)
                ):
                    aggiungi(r.value, r.value.value)
        if isinstance(n, (ast.Assign, ast.AnnAssign)) and isinstance(n.value, ast.Dict):
            bersaglio = n.targets[0] if isinstance(n, ast.Assign) else n.target
            nome_dizionario = getattr(bersaglio, "id", None) or getattr(bersaglio, "attr", "") or ""
            for v in n.value.values:
                elementi = v.elts if isinstance(v, (ast.Tuple, ast.List)) else [v]
                for e in elementi:
                    if isinstance(e, ast.Constant) and isinstance(e.value, str) and _frase_in_dizionario(e.value):
                        aggiungi(e, e.value, nome_dizionario)
        if isinstance(n, ast.Raise) and isinstance(n.exc, ast.Call) and _nome(n.exc.func) in ERRORI_CON_CHIAVE:
            primo = n.exc.args[0] if n.exc.args else None
            if isinstance(primo, ast.Constant) and isinstance(primo.value, str) and " " in primo.value.strip():
                aggiungi(primo, primo.value)
    return fuori


def trova_tutte() -> dict[str, list[Trovata]]:
    """{file: frasi} per cogs/ e core/ (solo i file con almeno una frase)."""
    fuori: dict[str, list[Trovata]] = {}
    for cartella in ("cogs", "core"):
        for percorso in sorted((RADICE / cartella).rglob("*.py")):
            trovate = trova_in_file(percorso)
            if trovate:
                fuori[str(percorso.relative_to(RADICE))] = trovate
    return fuori
