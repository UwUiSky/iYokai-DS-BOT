"""
tests/test_desktop_tornei_cricchetti.py
=======================================
TM (#108, D166): le regole del modulo Tornei come cricchetti (esaminano il codice). Niente di nascosto: i moduli si accendono
in un solo punto (dopo il consenso), ogni chiamata porta il consenso, le registrazioni non si cancellano e non si caricano da
sole, il ricevitore del punteggio ascolta solo sul proprio PC, l'anticheat non installa niente. Non servono PySide6.
"""

import ast
import re
from pathlib import Path

import pytest

PACCHETTO = Path(__file__).resolve().parent.parent / "desktop" / "iyokai_desktop"
FILE = sorted(PACCHETTO.rglob("*.py"))


def _albero(nome: str) -> ast.AST:
    return ast.parse((PACCHETTO / nome).read_text(encoding="utf-8"))


def _chiamate(attributo: str) -> list[tuple[str, int]]:
    """Dove, nel programma, si chiama `<qualcosa>.attributo(...)`."""
    trovate = []
    for percorso in FILE:
        for nodo in ast.walk(ast.parse(percorso.read_text(encoding="utf-8"))):
            if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Attribute) and nodo.func.attr == attributo:
                trovate.append((str(percorso.relative_to(PACCHETTO)).replace("\\", "/"), nodo.lineno))
    return trovate


def _funzione(testo: str, nome: str) -> str:
    return ast.get_source_segment(testo, next(n for n in ast.walk(ast.parse(testo)) if isinstance(n, ast.FunctionDef) and n.name == nome))


def test_i_moduli_si_accendono_in_un_solo_punto_e_mai_da_soli():
    gestore = [(f, n) for f, n in _chiamate("accendi") if f not in ("tornei.py", "gui/pagine/tornei.py")]
    assert gestore == []  # il gestore dei moduli lo accende solo `Tornei` (e la pagina chiama `Tornei`)
    sorgente = (PACCHETTO / "tornei.py").read_text(encoding="utf-8")
    sul_gestore = [n for n in ast.walk(ast.parse(sorgente)) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "accendi"
                   and ast.get_source_segment(sorgente, n.func.value) == "self.moduli"]
    assert len(sul_gestore) == 1  # solo in `_accendi_modulo`
    assert "self.moduli.accendi" in _funzione(sorgente, "_accendi_modulo")
    # il consenso del servizio viene PRIMA dell'accensione (e la versione dei documenti letti è controllata prima del consenso)
    for nome in ("conferma_torneo", "accendi_registrazione"):
        f = _funzione(sorgente, nome)
        assert f.index("_consenso_server(") < f.index("self._accendi_modulo(")
    assert _funzione(sorgente, "_consenso_server").index("documenti_non_accettati") < _funzione(sorgente, "_consenso_server").index("ac_consenso")
    # il consenso al servizio non dice mai sì al posto della persona agli invii ai partner
    assert ".ac_consenso(torneo[\"id\"], versione, modulo, minuti, False)" in sorgente
    pagina = (PACCHETTO / "gui/pagine/tornei.py").read_text(encoding="utf-8")
    accetta = _funzione(pagina, "_accetta")
    assert "self.tornei.accendi(" in accetta and "conferma_torneo" in accetta and "accendi_registrazione" in accetta and "letti" in accetta  # solo dopo «Accetto» e la lettura
    assert pagina.count(".accendi(") == 1 and pagina.count("accendi_registrazione(") == 1 and pagina.count("conferma_torneo(") == 1


def test_all_avvio_niente_si_accende_ne_si_ricorda():
    for nome in ("libreria.py", "impostazioni.py", "gui/app.py", "gui/finestra.py", "gui/contesto.py", "cli.py", "__main__.py"):
        testo = (PACCHETTO / nome).read_text(encoding="utf-8")
        assert not re.search(r"\.accendi\(|moduli\.accendi|consenso_id", testo), f"{nome} accende o ricorda un modulo"
    impostazioni = (PACCHETTO / "impostazioni.py").read_text(encoding="utf-8")
    assert not re.search(r"acceso|scadenza|consenso", impostazioni.split("# ------------------------------------------------ tornei")[1].split("# ------------------------------------------------ aggiornamenti")[0].replace("Mai lo stato dei moduli", ""))


def test_le_chiamate_ai_tornei_sono_solo_le_rotte_ac_e_il_consenso_non_viaggia_in_un_intestazione():
    sorgente = (PACCHETTO / "servizio.py").read_text(encoding="utf-8")
    assert "X-Iyokai-Consenso" not in sorgente and "Consenso" not in sorgente.replace("ac_consenso", "").replace("/api/ac/consenso", "")
    classe = next(n for n in ast.walk(ast.parse(sorgente)) if isinstance(n, ast.ClassDef) and n.name == "Servizio")
    metodi = {n.name: ast.get_source_segment(sorgente, n) for n in classe.body if isinstance(n, ast.FunctionDef)}
    ac = [m for m in metodi if m.startswith("ac_")]
    assert len(ac) >= 13
    for nome in ac:
        assert ("/api/ac/" in metodi[nome]) or nome == "ac_destinazione" or "self._chiama(" in metodi[nome], nome
    for nome, corpo in metodi.items():
        if nome not in ac and not nome.startswith("_") and "/api/ac/" in corpo:
            raise AssertionError(f"{nome}: una rotta ac fuori dai metodi ac_")
    # id e numeri negli indirizzi passano da `_numero`: mai testo libero in un percorso
    for nome in ("ac_classifica", "ac_risultato_conferma", "ac_risultato_contesta", "ac_richiesta", "ac_revoca"):
        assert "self._numero(" in metodi[nome], nome


def test_la_schermata_del_punteggio_e_un_indirizzo_non_un_file_e_il_programma_non_scrive_su_discord():
    pagina = (PACCHETTO / "gui/pagine/tornei.py").read_text(encoding="utf-8")
    assert "QFileDialog" not in pagina and "link_schermata" in pagina
    sorgente = (PACCHETTO / "servizio.py").read_text(encoding="utf-8")
    assert "discord.com/api" not in sorgente and "_allegato_discord(screenshot)" in sorgente


def test_i_pezzi_vanno_solo_a_indirizzi_firmati_senza_il_codice_del_dispositivo():
    sorgente = (PACCHETTO / "servizio.py").read_text(encoding="utf-8")
    classe = next(n for n in ast.walk(ast.parse(sorgente)) if isinstance(n, ast.ClassDef) and n.name == "Servizio")
    carica = ast.get_source_segment(sorgente, next(n for n in classe.body if isinstance(n, ast.FunctionDef) and n.name == "carica_a_url_firmato"))
    assert "Authorization" not in carica and "_codice" not in carica and "integrita" not in carica and "_chiama" not in carica
    assert "_url_firmato(url)" in carica
    assert [f for f, _ in _chiamate("carica_a_url_firmato")] == ["tornei_registrazione.py", "tornei_sessione.py"]  # D197: la sessione intera carica con lo stesso metodo  # D197: la sessione intera carica con lo stesso metodo


def test_le_registrazioni_non_si_cancellano_e_non_si_caricano_da_sole():
    reg = (PACCHETTO / "tornei_registrazione.py").read_text(encoding="utf-8")
    assert reg.count("rmtree") == 1 and "unlink" not in reg and ".remove(" not in reg
    elimina = ast.get_source_segment(reg, next(n for n in ast.walk(ast.parse(reg)) if isinstance(n, ast.FunctionDef) and n.name == "elimina"))
    assert "rmtree" in elimina and "self.protetta(" in elimina
    for nome in ("tornei.py", "gui/pagine/tornei.py", "tornei_punteggio.py", "moduli.py"):
        testo = (PACCHETTO / nome).read_text(encoding="utf-8")
        assert not re.search(r"rmtree|unlink|os\.remove", testo), f"{nome} cancella file"
    # il caricamento parte solo da `Tornei.carica` (che vuole la richiesta di un moderatore) e dalla pagina, mai da un timer
    assert [p.name for p in FILE if "tornei_registrazione.carica(" in p.read_text(encoding="utf-8")] == ["tornei.py"]
    pagina = (PACCHETTO / "gui/pagine/tornei.py").read_text(encoding="utf-8")
    for giro in ("giro_secondo", "giro_registrazione", "giro_match"):
        corpo = ast.get_source_segment(pagina, next(n for n in ast.walk(ast.parse(pagina)) if isinstance(n, ast.FunctionDef) and n.name == giro))
        assert ".carica(" not in corpo


def test_la_registrazione_parte_solo_da_tornei_e_con_il_modulo_acceso():
    importa = [p.name for p in FILE if re.search(r"import .*\bRegistrazione\b|tornei_registrazione import", p.read_text(encoding="utf-8"))]
    assert sorted(importa) == ["tornei.py", "tornei_sessione.py"]  # D197: la sessione intera riusa la registrazione, ma parte solo da tornei.py
    testo = (PACCHETTO / "tornei.py").read_text(encoding="utf-8")
    funzione = ast.get_source_segment(testo, next(n for n in ast.walk(ast.parse(testo)) if isinstance(n, ast.FunctionDef) and n.name == "_avvia_registrazione"))
    assert funzione.index('moduli.acceso("registrazione")') < funzione.index(".avvia(")


def test_il_ricevitore_del_punteggio_ascolta_solo_sul_proprio_pc():
    testo = (PACCHETTO / "tornei_punteggio.py").read_text(encoding="utf-8")
    assert "0.0.0.0" not in testo and '("", ' not in testo and '("127.0.0.1", porta)' in testo and "compare_digest" in testo


# D197: la modalità torneo (elevazione, pacchetto firmato, inventario delle finestre, pipe del servizio) vive solo in questi file.
MODALITA_TORNEO_D197 = ("ac_avvio.py", "ac_overlay.py", "tornei_elevazione.py", "tornei_pacchetto.py", "tornei_flusso.py", "tornei.py", "aggiornamenti.py", "cartella_sicura.py")  # cartella_sicura.py: controllo della cartella prima di runas (D198); aggiornamenti.py: installatore per macchina con il permesso di Windows (D198)


def test_l_anticheat_resta_spento_e_non_installa_niente():
    moduli = (PACCHETTO / "moduli.py").read_text(encoding="utf-8")
    assert "ANTICHEAT_DISPONIBILE = False" in moduli
    vietato = re.compile(r"pnputil|sc\.exe|CreateService|bcdedit|ac_driver|\.sys\b|driver_install|ShellExecute|runas", re.IGNORECASE)
    for percorso in FILE:
        if percorso.name in MODALITA_TORNEO_D197:
            continue
        testo = percorso.read_text(encoding="utf-8")
        assert not vietato.search(testo), f"{percorso.name}: l'anticheat non deve installare niente"
    for nome in MODALITA_TORNEO_D197:  # D197: solo questi file, e solo per un torneo con l'AC, parlano con il servizio, elevano e installano il pacchetto
        testo = (PACCHETTO / nome).read_text(encoding="utf-8")
        assert "def " in testo, nome


def test_nessun_testo_dei_moduli_e_un_segreto():
    for nome in ("moduli.py", "tornei.py", "tornei_registrazione.py", "tornei_punteggio.py"):
        testo = (PACCHETTO / nome).read_text(encoding="utf-8")
        assert not re.search(r"dsk_[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{12,}|secret_?key\s*=", testo), nome


@pytest.mark.parametrize("nome", ["moduli.py", "tornei.py", "tornei_registrazione.py", "tornei_punteggio.py"])
def test_i_file_dei_moduli_non_importano_il_bot(nome):
    for nodo in ast.walk(_albero(nome)):
        if isinstance(nodo, ast.ImportFrom) and nodo.level == 0 and nodo.module:
            assert nodo.module.split(".")[0] not in {"core", "cogs", "config", "discord", "tests"}


def test_la_sessione_intera_parte_solo_con_la_registrazione_accesa_e_non_tiene_la_chiave_su_disco():
    testo = (PACCHETTO / "tornei.py").read_text(encoding="utf-8")
    funzione = ast.get_source_segment(testo, next(n for n in ast.walk(ast.parse(testo)) if isinstance(n, ast.FunctionDef) and n.name == "sessione_aggiorna"))
    assert funzione.index('moduli.acceso("registrazione")') < funzione.index("_avvia_sessione(")
    assert [p.name for p in FILE if "SessioneRegistrata(" in p.read_text(encoding="utf-8") and "class SessioneRegistrata" not in p.read_text(encoding="utf-8")] == ["tornei.py"]
    sessione = (PACCHETTO / "tornei_sessione.py").read_text(encoding="utf-8")
    assert "_chiave" in sessione and "write_text(json.dumps(self.stato" in sessione
    assert '"chiave"' not in sessione.split("def _scrivi")[1].split("def attiva")[0]  # il manifesto su disco non porta la chiave
