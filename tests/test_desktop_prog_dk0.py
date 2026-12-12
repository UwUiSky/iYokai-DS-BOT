"""
tests/test_desktop_prog_dk0.py
==============================
Blocco DK0 (#108), lato programma: codice nel deposito delle credenziali con ripiego e migrazione dal file, collegamento
con codice breve (il codice del dispositivo non lascia mai il PC), dispositivi, riepilogo con ETag, libreria separata dalla
riga di comando, e cricchetti: nessun token dell'account Discord, nessun segreto, un solo punto che importa `keyring`.
"""

import hashlib
import io
import re
import sys
import types
import urllib.error
from pathlib import Path
from threading import Event

import pytest

from desktop.iyokai_desktop import cli, libreria
from desktop.iyokai_desktop import impostazioni as imp
from desktop.iyokai_desktop.impostazioni import ErroreImpostazioni, Impostazioni
from desktop.iyokai_desktop.servizio import ErroreServizio, Servizio

RADICE = Path(__file__).resolve().parent.parent / "desktop" / "iyokai_desktop"


class Deposito:
    """Un deposito di credenziali finto con la stessa forma di `keyring`."""

    def __init__(self, guasto=False, dimentica=False):
        self.dati, self.guasto, self.dimentica = {}, guasto, dimentica

    def get_password(self, servizio, utente):
        if self.guasto:
            raise RuntimeError("deposito bloccato")
        return self.dati.get((servizio, utente))

    def set_password(self, servizio, utente, valore):
        if self.guasto:
            raise RuntimeError("deposito bloccato")
        if not self.dimentica:
            self.dati[(servizio, utente)] = valore

    def delete_password(self, servizio, utente):
        if self.guasto or (servizio, utente) not in self.dati:
            raise RuntimeError("non c'è")
        del self.dati[(servizio, utente)]


# ---------------------------------------------------------------- deposito delle credenziali
def test_il_codice_va_nel_deposito_e_non_nel_file(tmp_path):
    d = Deposito()
    i = Impostazioni(tmp_path, d)
    i.salva_codice(" dsk_segreto \n")
    assert i.codice() == "dsk_segreto" and i.dove_e_il_codice() == "sistema"
    assert not (tmp_path / "codice.txt").exists() and "dsk_segreto" not in "".join(p.read_text() for p in tmp_path.glob("*") if p.is_file())
    assert i.dimentica_codice() and i.codice() is None and not i.dimentica_codice()


def test_un_codice_nel_file_passa_al_deposito_alla_prima_lettura(tmp_path):
    vecchio = Impostazioni(tmp_path, None)
    vecchio.salva_codice("dsk_vecchio")
    assert (tmp_path / "codice.txt").exists() and vecchio.dove_e_il_codice() == "file"
    d = Deposito()
    nuovo = Impostazioni(tmp_path, d)
    assert nuovo.codice() == "dsk_vecchio"  # migrazione
    assert not (tmp_path / "codice.txt").exists() and nuovo.dove_e_il_codice() == "sistema"
    assert Impostazioni(tmp_path, d).codice() == "dsk_vecchio"


def test_deposito_guasto_o_che_non_ricorda_il_file_resta(tmp_path):
    for deposito in (Deposito(guasto=True), Deposito(dimentica=True)):
        i = Impostazioni(tmp_path, deposito)
        i.salva_codice("dsk_x")
        assert (tmp_path / "codice.txt").read_text() == "dsk_x" and i.codice() == "dsk_x" and i.dove_e_il_codice() == "file"
        assert (tmp_path / "codice.txt").exists()  # nessuna perdita: il file non si cancella se il deposito non ha il codice
        assert i.dimentica_codice() and i.codice() is None


def test_salvare_un_codice_nuovo_toglie_quello_vecchio_in_chiaro(tmp_path):
    Impostazioni(tmp_path, None).salva_codice("dsk_vecchio")
    d = Deposito()
    Impostazioni(tmp_path, d).salva_codice("dsk_nuovo")
    assert not (tmp_path / "codice.txt").exists() and Impostazioni(tmp_path, d).codice() == "dsk_nuovo"


def test_deposito_di_sistema_solo_su_windows_e_macos_e_se_non_e_il_finto(monkeypatch):
    assert imp.deposito_di_sistema("linux") is None
    finto = types.ModuleType("keyring")
    backends = types.ModuleType("keyring.backends")
    fail = types.ModuleType("keyring.backends.fail")

    class Keyring:
        pass

    fail.Keyring = Keyring
    finto.get_keyring = lambda: object()
    monkeypatch.setitem(sys.modules, "keyring", finto)
    monkeypatch.setitem(sys.modules, "keyring.backends", backends)
    monkeypatch.setitem(sys.modules, "keyring.backends.fail", fail)
    backends.fail = fail
    assert imp.deposito_di_sistema("win32") is finto and imp.deposito_di_sistema("darwin") is finto
    assert imp.deposito_di_sistema("linux") is None
    finto.get_keyring = lambda: Keyring()  # nessun deposito vero sul computer
    assert imp.deposito_di_sistema("win32") is None
    monkeypatch.setitem(sys.modules, "keyring", None)  # libreria non installata
    assert imp.deposito_di_sistema("win32") is None


# ---------------------------------------------------------------- collegamento con codice breve
class ServizioFinto:
    visti = []
    risposte = []

    def __init__(self, base, codice):
        self.base, self.codice = base, codice

    def accoppia(self, impronta, nome):
        ServizioFinto.visti.append(("accoppia", self.codice, impronta, nome))
        return {"id": "id-segreto", "codice": "ABC-DEF", "scade_tra": 300}

    def ritira_accoppiamento(self, id_, attesa=0):
        ServizioFinto.visti.append(("ritira", self.codice, id_, attesa))
        return ServizioFinto.risposte.pop(0)

    def io(self):
        return {}

    def invia_impronta(self, impronta):  # l'impronta del PC dopo il collegamento (D183): qui non conta
        return None


@pytest.fixture
def programma(tmp_path):
    ServizioFinto.visti, ServizioFinto.risposte = [], []
    i = Impostazioni(tmp_path, None)
    i.imposta_servizio("https://p.example")
    return libreria.Programma(i, ServizioFinto)


def test_accoppiamento_il_codice_non_lascia_il_pc(programma):
    ServizioFinto.risposte = [{"stato": "in_attesa"}, {"stato": "in_attesa"}, {"stato": "collegato", "nome": "PC di casa"}]
    mostrati = []
    nome = programma.accoppia("PC di casa", lambda codice, secondi: mostrati.append((codice, secondi)), Event())
    assert nome == "PC di casa" and mostrati == [("ABC-DEF", 300)]
    salvato = programma.imp.codice()
    assert re.fullmatch(r"dsk_[A-Za-z0-9_-]{43}", salvato)
    chiamata = ServizioFinto.visti[0]
    assert chiamata[1] == "" and chiamata[2] == hashlib.sha256(salvato.encode()).hexdigest() and chiamata[3] == "PC di casa"
    assert salvato not in str(ServizioFinto.visti)  # al servizio è arrivata solo l'impronta
    assert [v[0] for v in ServizioFinto.visti] == ["accoppia", "ritira", "ritira", "ritira"]


def test_con_due_pc_gia_collegati_il_programma_lo_dice_una_volta_e_aspetta(programma):
    """D179: il servizio segnala che il tetto è pieno; il codice resta valido e il collegamento riesce dopo."""
    pieno = {"stato": "in_attesa", "avviso": "troppi_dispositivi", "piattaforma": "windows"}
    ServizioFinto.risposte = [pieno, pieno, {"stato": "in_attesa"}, {"stato": "collegato", "nome": "PC"}]
    avvisi = []
    nome = programma.accoppia("PC", lambda codice, secondi: None, Event(), avvisa=avvisi.append)
    assert nome == "PC" and avvisi == ["troppi_dispositivi"]  # detto una volta sola
    assert programma.imp.codice() is not None


def test_senza_collegamento_fatto_non_si_salva_nulla(programma):
    fermati = Event()
    ServizioFinto.risposte = [{"stato": "in_attesa"}]

    def ritira(id_, attesa=0):
        fermati.set()  # la persona chiude il programma mentre aspetta
        return {"stato": "in_attesa"}

    programma._servizio_di = lambda base, codice: types.SimpleNamespace(
        accoppia=lambda i, n: {"id": "x", "codice": "ABC-DEF", "scade_tra": 300}, ritira_accoppiamento=ritira)
    with pytest.raises(ErroreServizio, match="annullato"):
        programma.accoppia(None, lambda *a: None, fermati)
    assert programma.imp.codice() is None


def test_accoppiamento_scaduto_dopo_cinque_minuti(programma):
    ServizioFinto.risposte = [{"stato": "in_attesa"}] * 5
    tempi = iter([0, 0, 100, 400])
    with pytest.raises(ErroreServizio) as e:
        programma.accoppia("PC", lambda *a: None, Event(), ora=lambda: next(tempi))
    assert e.value.codice == "accoppiamento_scaduto" and programma.imp.codice() is None


def test_nome_del_dispositivo_controllato_e_predefinito_dal_computer(programma, monkeypatch):
    for brutto in ("*x*", "@everyone", "a" * 41):
        with pytest.raises(ErroreImpostazioni):
            programma.accoppia(brutto, lambda *a: None, Event())
    monkeypatch.setattr(libreria.socket, "gethostname", lambda: "DESKTOP-AB12 @casa")
    assert libreria.nome_del_computer() == "DESKTOP-AB12 casa"
    monkeypatch.setattr(libreria.socket, "gethostname", lambda: "***")
    assert libreria.nome_del_computer() == "Programma"


def test_collega_da_riga_di_comando_mostra_il_codice_e_dove_sta_il_codice(tmp_path):
    ServizioFinto.visti, ServizioFinto.risposte = [], [{"stato": "collegato", "nome": "PC di casa"}]
    i = Impostazioni(tmp_path, Deposito())
    i.imposta_servizio("https://p.example")
    out = []
    assert cli.main(["collega", "--nome", "PC di casa"], uscita=out.append, impostazioni=i, servizio_di=ServizioFinto) == 0
    assert "ABC-DEF" in out[0] and "5 minuti" in out[0] and out[1] == "Collegato come «PC di casa»." and "credenziali" in out[2]
    assert "dsk_" not in "".join(out)  # il codice del dispositivo non si stampa mai
    out.clear()
    assert cli.main(["collega", "--nome", "*x*"], uscita=out.append, impostazioni=i, servizio_di=ServizioFinto) == 1
    assert "Nome non valido" in out[0]


# ---------------------------------------------------------------- servizio: chiamate nuove
class _Risposta(io.BytesIO):
    def __init__(self, corpo, etag=None):
        super().__init__(corpo)
        self.headers = {"ETag": etag} if etag else {}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def _servizio(rispondi):
    visti = []

    def apri(richiesta, tempo):
        visti.append(richiesta)
        return rispondi(richiesta)

    return Servizio("https://p.example", "dsk_" + "a" * 43, apri), visti


def test_accoppiamento_e_ritiro_senza_intestazione_di_accesso():
    s, visti = _servizio(lambda r: _Risposta(b'{"id": "x", "codice": "ABC-DEF", "scade_tra": 300}'))
    s.accoppia("a" * 64, "PC")
    assert visti[0].get_method() == "POST" and visti[0].data == b'{"impronta": "' + b"a" * 64 + b'", "nome": "PC", "piattaforma": "windows"}'
    assert visti[0].get_header("Authorization") is None
    s.ritira_accoppiamento("id/con?strani", 15)
    assert visti[1].full_url == "https://p.example/api/desktop/accoppia/id%2Fcon%3Fstrani?attesa=15" and visti[1].get_header("Authorization") is None


def test_dispositivi_e_revoca():
    s, visti = _servizio(lambda r: _Risposta(b'{"dispositivi": [{"id": 3}], "esito": "ok"}'))
    assert s.dispositivi() == [{"id": 3}]
    s.revoca_dispositivo(3)
    assert visti[1].get_method() == "DELETE" and visti[1].full_url.endswith("/api/desktop/dispositivi/3")
    assert visti[1].get_header("Authorization") == "Bearer dsk_" + "a" * 43


def test_riepilogo_con_etag_e_304():
    chiamate = []

    def rispondi(r):
        chiamate.append(r.get_header("If-none-match"))
        if r.get_header("If-none-match"):
            raise urllib.error.HTTPError("u", 304, "Not Modified", {}, io.BytesIO(b""))
        return _Risposta(b'{"api": 2, "server": []}', '"abc"')

    s, _ = _servizio(rispondi)
    assert s.riepilogo() == ({"api": 2, "server": []}, '"abc"')
    assert s.riepilogo('"abc"') == (None, '"abc"') and chiamate == [None, '"abc"']
    s, _ = _servizio(lambda r: (_ for _ in ()).throw(urllib.error.HTTPError("u", 401, "x", {}, io.BytesIO(b'{"errore": "token_non_valido"}'))))
    with pytest.raises(ErroreServizio, match="token_non_valido"):
        s.riepilogo('"abc"')


def test_la_libreria_riusa_il_riepilogo_quando_non_e_cambiato(tmp_path):
    visti = []

    class S:
        def __init__(self, base, codice):
            pass

        def riepilogo(self, etag=None):
            visti.append(etag)
            return ({"server": [1]}, '"v1"') if etag is None else (None, etag)

    i = Impostazioni(tmp_path, None)
    i.imposta_servizio("https://p.example")
    i.salva_codice("dsk_x")
    p = libreria.Programma(i, S)
    assert p.riepilogo() == {"server": [1]} and p.riepilogo() == {"server": [1]} and visti == [None, '"v1"']


def test_dispositivi_e_riepilogo_da_riga_di_comando(tmp_path):
    class S:
        def __init__(self, base, codice):
            pass

        def dispositivi(self):
            return [{"id": 3, "nome": "PC", "ambiti": ["base"], "questo": True}, {"id": 4, "nome": "Altro", "ambiti": ["base", "staff"], "questo": False}]

        def revoca_dispositivo(self, n):
            S.revocati.append(n)

        def riepilogo(self, etag=None):
            return {"server": [{"staff": True}, {"staff": False}], "dispositivi": 2, "avvisi": True, "ultimo_evento": 9}, '"e"'

        revocati = []

    i = Impostazioni(tmp_path, None)
    i.imposta_servizio("https://p.example")
    i.salva_codice("dsk_x")
    out = []
    run = lambda *a: cli.main(list(a), uscita=out.append, impostazioni=i, servizio_di=S)  # noqa: E731
    assert run("dispositivi") == 0 and out == ["3  PC  [base]  (questo PC)", "4  Altro  [base, staff]"]
    assert run("dispositivi", "--revoca", "4") == 0 and S.revocati == [4]
    out.clear()
    assert run("riepilogo") == 0 and out == ["Server: 2 (staff in 1) · Dispositivi: 2 · Avvisi: sì · Ultimo avviso: 9"]


# ---------------------------------------------------------------- cricchetti
def _sorgenti():
    return {p.name: p.read_text(encoding="utf-8") for p in RADICE.glob("*.py")}


def test_il_programma_non_usa_mai_il_token_dell_account_discord():
    """Regola assoluta: niente API di Discord con token, niente intestazione `Bot`, niente selfbot."""
    for nome, testo in _sorgenti().items():
        assert not re.search(r"discord(app)?\.com/api", testo), nome
        assert not re.search(r"""["']Bot\s""", testo) and "selfbot" not in testo.lower(), nome
        assert "discord_token" not in testo.lower() and "token_account" not in testo.lower(), nome
        assert not re.search(r"dsk_[A-Za-z0-9_-]{20,}", testo), f"{nome}: un codice scritto nel programma"


def test_la_libreria_non_conosce_la_riga_di_comando():
    testo = _sorgenti()["libreria.py"]
    assert not re.search(r"\bprint\(|\binput\(|argparse|getpass|sys\.argv|sys\.stdout", testo)


def test_solo_impostazioni_importa_keyring():
    for nome, testo in _sorgenti().items():
        assert (nome == "impostazioni.py") == bool(re.search(r"^\s*(import keyring|from keyring)", testo, re.M)), nome


def test_il_programma_non_importa_il_servizio_del_bot():
    for nome, testo in _sorgenti().items():
        assert not re.search(r"^\s*(from|import) (core|cogs)\b", testo, re.M), nome
