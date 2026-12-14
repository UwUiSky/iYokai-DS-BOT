"""
tests/test_desktop_gui_cricchetti.py
====================================
Blocco DK1 (#108): le regole della finestra di iYokai Desktop, come cricchetti (esaminano il codice, non lo provano a
campione). Non servono PySide6: leggono i file.
1. Il programma non importa il bot (`core`, `cogs`, `config`, `tests`): è un programma a parte.
2. Mai il token dell'account Discord, mai selfbot, mai azioni a nome della persona.
3. Mai hook della tastiera: solo RegisterHotKey.
4. Nessuna frase scritta nel codice della finestra: i testi stanno in `lingue/*.json`.
5. Le 10 lingue hanno le stesse chiavi e gli stessi segnaposto; ogni chiave usata nel codice esiste.
6. Nessun segreto nel codice della finestra.
"""

import ast
import json
import re
from pathlib import Path

import pytest

RADICE = Path(__file__).resolve().parent.parent / "desktop"
PACCHETTO = RADICE / "iyokai_desktop"
GUI = PACCHETTO / "gui"
LINGUE = ("it", "en-US", "de", "es-ES", "fr", "ja", "ko", "ru", "uk", "zh-CN")
FILE_PROGRAMMA = sorted(PACCHETTO.rglob("*.py"))
FILE_GUI = sorted(GUI.rglob("*.py"))


def _albero(percorso: Path) -> ast.AST:
    return ast.parse(percorso.read_text(encoding="utf-8"), filename=str(percorso))


def _lingua(nome: str) -> dict:
    return json.loads((PACCHETTO / "lingue" / f"{nome}.json").read_text(encoding="utf-8"))


def test_la_cartella_della_finestra_esiste():
    assert FILE_GUI, "desktop/iyokai_desktop/gui/ non ha file: il cricchetto non guarderebbe niente"
    assert {"app.py", "finestra.py", "windows.py", "tray.py"} <= {f.name for f in FILE_GUI}


# ------------------------------------------------------------ 1. il programma non importa il bot
@pytest.mark.parametrize("percorso", FILE_PROGRAMMA, ids=lambda p: str(p.relative_to(RADICE)))
def test_il_programma_non_importa_il_bot(percorso):
    vietati = {"core", "cogs", "config", "tests", "discord", "wavelink", "asyncpg"}
    for nodo in ast.walk(_albero(percorso)):
        nomi = []
        if isinstance(nodo, ast.Import):
            nomi = [a.name for a in nodo.names]
        elif isinstance(nodo, ast.ImportFrom) and nodo.level == 0 and nodo.module:
            nomi = [nodo.module]
        for nome in nomi:
            assert nome.split(".")[0] not in vietati, f"{percorso.name}:{nodo.lineno} importa «{nome}»: il programma non conosce il bot"


# ------------------------------------------------------------ 2. niente token dell'account, niente selfbot
PAROLE_VIETATE = re.compile(
    r"selfbot|self_bot|user_token|usertoken|discord_token|discordtoken|account_token|leveldb|Local Storage|"
    r"discord\.com/api|discordapp\.com/api|gateway\.discord|/users/@me|\.ldb",
    re.IGNORECASE,
)


WTS_SESSIONE = "WTSQueryUserToken"  # la chiamata di Windows che dà il token della sessione dell'utente al PC (D199, cartella dei rapporti): non è il token dell'account Discord


@pytest.mark.parametrize("percorso", FILE_PROGRAMMA, ids=lambda p: str(p.relative_to(RADICE)))
def test_niente_token_dell_account_ne_azioni_a_suo_nome(percorso):
    testo = percorso.read_text(encoding="utf-8")
    # I commenti e le docstring che dicono «mai il token» sono ammessi: si guardano solo i dati del codice.
    for nodo in ast.walk(ast.parse(testo)):
        if isinstance(nodo, ast.Constant) and isinstance(nodo.value, str):
            assert not PAROLE_VIETATE.search(nodo.value.replace(WTS_SESSIONE, "")), f"{percorso.name}:{nodo.lineno}: «{nodo.value[:40]}» sa di account utente"
        if isinstance(nodo, (ast.Name, ast.Attribute)):
            nome = nodo.id if isinstance(nodo, ast.Name) else nodo.attr
            assert not PAROLE_VIETATE.search(nome.replace(WTS_SESSIONE, "")), f"{percorso.name}:{nodo.lineno}: nome «{nome}» sa di account utente"


def test_la_finestra_parla_solo_con_il_servizio_del_bot():
    """Le uniche richieste di rete del programma stanno in `servizio.py` (con il codice del dispositivo)."""
    for percorso in FILE_GUI:
        for nodo in ast.walk(_albero(percorso)):
            if isinstance(nodo, (ast.Import, ast.ImportFrom)):
                nomi = [a.name for a in nodo.names] if isinstance(nodo, ast.Import) else [nodo.module or ""]
                for nome in nomi:
                    assert nome.split(".")[0] not in {"urllib", "http", "requests", "aiohttp", "socket", "websockets"}, (
                        f"{percorso.name}:{nodo.lineno} fa rete per conto suo: deve passare da Programma"
                    )


# ------------------------------------------------------------ 3. niente hook della tastiera
HOOK_VIETATI = re.compile(
    r"SetWindowsHookEx|WH_KEYBOARD|GetAsyncKeyState|GetKeyboardState|GetKeyState|keybd_event|SendInput|RegisterRawInputDevices|"
    r"pynput|keyboard\b|pyHook|pyautogui|XGrabKeyboard|CGEventTap",
    re.IGNORECASE,
)


# D160: `SendInput` è ammesso in UN file, `gui/incolla.py` («Incolla in Discord», solo Ctrl+V: lo guarda test_desktop_gui_incolla).
HOOK_VIETATI_ANCHE_QUI = re.compile(HOOK_VIETATI.pattern.replace("SendInput|", ""), re.IGNORECASE)
# AC6 (D197): `RegisterRawInputDevices` è ammesso in UN file, `ac_input.py` (modalità torneo: solo mouse e controller, mai la tastiera;
# lo guarda `test_ac_input_non_registra_mai_la_tastiera` qui sotto).
HOOK_VIETATI_INPUT_AC = re.compile(HOOK_VIETATI.pattern.replace("RegisterRawInputDevices|", ""), re.IGNORECASE)


@pytest.mark.parametrize("percorso", FILE_PROGRAMMA, ids=lambda p: str(p.relative_to(RADICE)))
def test_niente_hook_della_tastiera(percorso):
    vietati = {"incolla.py": HOOK_VIETATI_ANCHE_QUI, "ac_input.py": HOOK_VIETATI_INPUT_AC}.get(percorso.name, HOOK_VIETATI)
    for nodo in ast.walk(_albero(percorso)):
        nomi = []
        if isinstance(nodo, ast.Import):
            nomi = [a.name for a in nodo.names]
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:
            nomi = [nodo.module]
        elif isinstance(nodo, ast.Attribute):
            nomi = [nodo.attr]
        elif isinstance(nodo, ast.Name):
            nomi = [nodo.id]
        elif isinstance(nodo, ast.Constant) and isinstance(nodo.value, str):
            nomi = [nodo.value] if len(nodo.value) < 60 else []
        for nome in nomi:
            assert not vietati.search(nome), f"{percorso.name}:{getattr(nodo, 'lineno', 0)}: «{nome}» ascolta o simula la tastiera"


def test_ac_input_non_registra_mai_la_tastiera():
    """Raw Input nell'AC: pagina 0x01 e solo gli usi 0x02 (mouse), 0x04 (joystick), 0x05 (gamepad). Mai 0x06 (tastiera) né 0x07 (tastierino)."""
    testo = (RADICE / "iyokai_desktop" / "ac_input.py").read_text(encoding="utf-8")
    usi = re.findall(r"for uso in \(([^)]*)\)", testo)
    assert usi and all({u.strip() for u in gruppo.split(",") if u.strip()} <= {"0x02", "0x04", "0x05"} for gruppo in usi)
    assert not re.search(r"RIM_TYPEKEYBOARD|0x06\b|0x07\b|RAWKEYBOARD|VKey|MakeCode", testo)


def test_i_tasti_globali_usano_register_hot_key():
    testo = (GUI / "windows.py").read_text(encoding="utf-8")
    assert "RegisterHotKey" in testo and "UnregisterHotKey" in testo


# ------------------------------------------------------------ 4. nessuna frase nel codice
CHIAMATE_CON_TESTO = {
    "setText", "setWindowTitle", "setToolTip", "setPlaceholderText", "setTitle", "setStatusTip", "setWhatsThis", "showMessage",
    "addItem", "addItems", "setItemText", "addRow", "setLabelText", "setInformativeText", "setWindowIconText",
}
CLASSI_CON_TESTO = {"QLabel", "QPushButton", "QCheckBox", "QRadioButton", "QGroupBox", "QAction", "QToolButton", "QMenu"}


def _e_una_frase(valore) -> bool:
    """Una frase: ha almeno una lettera. Segnaposto come «https://» o «» (nessuna lettera dopo https) passano."""
    return isinstance(valore, str) and bool(re.search(r"[^\W\d_]{2,}", valore)) and valore not in ("https://", "iYokai Desktop")


def _nome_chiamata(nodo: ast.Call) -> str:
    f = nodo.func
    return f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""


@pytest.mark.parametrize("percorso", FILE_GUI, ids=lambda p: p.name)
def test_nessuna_frase_nel_codice_della_finestra(percorso):
    for nodo in ast.walk(_albero(percorso)):
        if not isinstance(nodo, ast.Call):
            continue
        nome = _nome_chiamata(nodo)
        if nome in CHIAMATE_CON_TESTO or nome in CLASSI_CON_TESTO:
            for argomento in nodo.args:
                assert not _e_una_frase(argomento.value if isinstance(argomento, ast.Constant) else None), (
                    f"{percorso.name}:{nodo.lineno}: frase scritta nel codice ({nome}); va in lingue/*.json"
                )
                if isinstance(argomento, ast.JoinedStr):
                    letterali = "".join(p.value for p in argomento.values if isinstance(p, ast.Constant) and isinstance(p.value, str))
                    assert not _e_una_frase(letterali), f"{percorso.name}:{nodo.lineno}: frase in una f-string ({nome})"


def test_il_cricchetto_delle_frasi_vede_una_frase():
    """Prova del cricchetto: su un codice con una frase scritta deve scattare."""
    nodo = ast.parse('etichetta.setText("Salva il profilo")').body[0].value
    assert _nome_chiamata(nodo) in CHIAMATE_CON_TESTO and _e_una_frase(nodo.args[0].value)


# ------------------------------------------------------------ 5. le lingue
SEGNAPOSTO = re.compile(r"\{(\w+)\}")


def test_ci_sono_le_10_lingue():
    assert {p.stem for p in (PACCHETTO / "lingue").glob("*.json")} == set(LINGUE)


@pytest.mark.parametrize("lingua", [la for la in LINGUE if la != "it"])
def test_stesse_chiavi_e_stessi_segnaposto_dell_italiano(lingua):
    it, altra = _lingua("it"), _lingua(lingua)
    assert set(altra) == set(it), f"{lingua}: mancano {sorted(set(it) - set(altra))}, in più {sorted(set(altra) - set(it))}"
    for chiave, testo in it.items():
        assert set(SEGNAPOSTO.findall(altra[chiave])) == set(SEGNAPOSTO.findall(testo)), f"{lingua}/{chiave}: segnaposto diversi"
        assert altra[chiave].strip(), f"{lingua}/{chiave} è vuota"


def test_nessuna_lingua_e_una_copia_dell_italiano():
    """Un testo uguale all'italiano è ammesso solo se è un nome (marchio) o una parola uguale in tutte le lingue."""
    it = _lingua("it")
    for lingua in LINGUE:
        if lingua == "it":
            continue
        uguali = [k for k, v in _lingua(lingua).items() if v == it[k] and len(v) > 12]
        assert uguali == ["app_nome"] or not uguali or all(it[k] == "iYokai Desktop" for k in uguali), f"{lingua}: non tradotte {uguali}"


CHIAMATE_CON_CHIAVE = {"t", "_esito", "testo"}  # t(...), ctx.t(...), self._esito(...): il primo argomento è una chiave di lingua


def _chiavi_nel_codice() -> tuple[set[str], set[str]]:
    """(chiavi intere, inizi di chiavi composte come f"nav_{x}") passati a `t(...)` nel codice della finestra."""
    intere, prefissi = set(), set()

    def guarda(argomento):
        if isinstance(argomento, ast.Constant) and isinstance(argomento.value, str):
            intere.add(argomento.value)
        elif isinstance(argomento, ast.IfExp):
            guarda(argomento.body)
            guarda(argomento.orelse)
        elif isinstance(argomento, ast.JoinedStr) and argomento.values and isinstance(argomento.values[0], ast.Constant):
            prefissi.add(argomento.values[0].value)

    for percorso in FILE_GUI:
        for nodo in ast.walk(_albero(percorso)):
            if isinstance(nodo, ast.Call) and _nome_chiamata(nodo) in CHIAMATE_CON_CHIAVE and nodo.args:
                guarda(nodo.args[0])
    return intere, prefissi


def test_ogni_chiave_usata_nel_codice_esiste_nelle_lingue():
    intere, prefissi = _chiavi_nel_codice()
    assert len(intere) > 60 and len(prefissi) >= 5, "il cricchetto non trova le chiavi: il modo di scriverle è cambiato?"
    it = _lingua("it")
    mancanti = sorted(k for k in intere if k not in it)
    assert not mancanti, f"chiavi usate nel codice e assenti dall'italiano: {mancanti}"
    for prefisso in prefissi:
        assert any(k.startswith(prefisso) for k in it), f"nessuna chiave comincia per «{prefisso}»"


def test_ogni_chiave_composta_ha_tutte_le_sue_varianti():
    """`nav_{nome}`, `tipo_{tipo}`, `tema_{nome}`...: ci deve essere una chiave per ogni valore che il codice può produrre."""
    from desktop.iyokai_desktop.gui.finestra import PAGINE
    from desktop.iyokai_desktop.gui.pagine.avvisi import TIPI
    from desktop.iyokai_desktop.gui.pagine.impostazioni import NOMI_TASTI
    from desktop.iyokai_desktop.gui.pagine.stato import CAMPI_TESTO
    from desktop.iyokai_desktop.impostazioni import TEMI

    it = _lingua("it")
    attese = {f"nav_{n}" for n in PAGINE} | {f"tipo_{t}" for t in TIPI} | {f"avviso_{t}" for t in TIPI} | {f"tema_{t}" for t in TEMI}
    attese |= {f"imp_tasto_{n}" for n in NOMI_TASTI} | {f"stato_{c}" for c in CAMPI_TESTO}
    assert not sorted(attese - set(it)), f"mancano: {sorted(attese - set(it))}"


def test_ogni_codice_di_errore_dei_moduli_ha_il_suo_testo():
    """Ogni parola fissa con cui libreria, impostazioni e presenza segnalano un errore ha `err_<parola>` (o cade nel generico)."""
    it = _lingua("it")
    assert "err_generico" in it
    codici = set()
    for nome in ("impostazioni.py", "presenza.py", "libreria.py", "appunti.py", "gui/incolla.py"):
        for nodo in ast.walk(_albero(PACCHETTO / nome)):
            if isinstance(nodo, ast.Call) and _nome_chiamata(nodo) in {"ErroreImpostazioni", "ErrorePresenza", "ErroreServizio", "ErroreAppunti", "ErroreComando", "ErroreIncolla"} and nodo.args:
                if isinstance(nodo.args[0], ast.Constant) and isinstance(nodo.args[0].value, str):
                    codici.add(nodo.args[0].value)
    senza_testo = sorted(c for c in codici if f"err_{c}" not in it)
    # Codici di programmazione o rari che la finestra non mostra mai alle persone: restano nel generico.
    ammessi = {"lingua_non_valida", "tema_non_valido", "tasto_non_valido", "annullato", "risposta_non_trovata", "strumento_mancante", "lettura_fallita",
               "scrittura_fallita", "appunti_troppo_lunghi", "traduzione_vuota", "accoppiamento_scaduto"}
    assert set(senza_testo) <= ammessi, f"codici di errore senza testo nelle lingue: {sorted(set(senza_testo) - ammessi)}"


# ------------------------------------------------------------ 6. nessun segreto
SEGRETI = re.compile(r"(?:[A-Za-z0-9_-]{24}\.[A-Za-z0-9_-]{6}\.[A-Za-z0-9_-]{27,})|(?:dsk_[A-Za-z0-9_-]{20,})|(?:mfa\.[A-Za-z0-9_-]{20,})")


@pytest.mark.parametrize("percorso", [*FILE_GUI, *(PACCHETTO / "lingue").glob("*.json")], ids=lambda p: p.name)
def test_nessun_segreto_nel_programma(percorso):
    assert not SEGRETI.search(percorso.read_text(encoding="utf-8")), f"{percorso.name} contiene qualcosa che sembra un token"


# ------------------------------------------------------------ 7. il lettore dell'hub degli streamer (DK2)
def test_il_lettore_non_carica_file_localhost_ne_il_lettore_diretto_di_twitch():
    """Twitch accetta il lettore solo da una pagina https del nostro dominio: il programma non scrive mai un indirizzo suo."""
    vietati = re.compile(r"file://|localhost|127\.0\.0\.1|player\.twitch\.tv|player\.kick\.com|embed/|QWebEngine|QtWebEngine", re.IGNORECASE)
    for percorso in FILE_GUI:
        for nodo in ast.walk(_albero(percorso)):
            if isinstance(nodo, ast.Constant) and isinstance(nodo.value, str) and percorso.name != "lettore.py":
                assert not vietati.search(nodo.value), f"{percorso.name}:{nodo.lineno}: «{nodo.value[:40]}» non va nel codice della finestra"
    testo = (GUI / "lettore.py").read_text(encoding="utf-8")
    assert "pagina_del_pannello" in testo or "verifica_pagina" in testo, "il lettore deve far passare ogni indirizzo dal controllo"
    assert not re.search(r"QtWebEngine|QWebEngine", testo), "Qt WebEngine è pesante e non ha H.264: si usa QtWebView"


def test_le_anteprime_non_portano_il_codice_del_dispositivo():
    """`scarica_anteprima` non è un metodo di `Servizio`: non può mandare l'intestazione Authorization."""
    albero = _albero(PACCHETTO / "servizio.py")
    funzione = next(n for n in ast.walk(albero) if isinstance(n, ast.FunctionDef) and n.name == "scarica_anteprima")
    assert "Authorization" not in ast.get_source_segment((PACCHETTO / "servizio.py").read_text(encoding="utf-8"), funzione)
    classe = next(n for n in ast.walk(albero) if isinstance(n, ast.ClassDef) and n.name == "Servizio")
    assert funzione not in classe.body
