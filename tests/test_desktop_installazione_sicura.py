"""
tests/test_desktop_installazione_sicura.py
==========================================
D198: iYokai Desktop si installa per macchina, in Programmi. Prima di `runas` (e di nuovo da elevati all'avvio) il programma controlla che la sua
cartella stia sotto Programmi (lo dice Windows) e che proprietario e permessi non lascino scrivere gli utenti normali; se no niente modalità
torneo. L'aggiornamento automatico parte con il permesso di Windows e resta vietato da elevati.
"""

import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from desktop.iyokai_desktop import aggiornamenti as ag
from desktop.iyokai_desktop import cartella_sicura as C
from desktop.iyokai_desktop.ac_avvio import ErroreAc
from desktop.iyokai_desktop.tornei import Tornei
from tests.test_desktop_cartella_sicura import ApiFinta

RADICE = Path(__file__).resolve().parent.parent
TI = C.TRUSTED_INSTALLER
# la DACL di una cartella dentro Programmi, come Windows la dà
PROGRAMMI_OK = (f"O:S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464G:S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464"
                f"D:PAI(A;;FA;;;S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464)(A;CIIO;GA;;;S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464)"
                "(A;;0x1301bf;;;SY)(A;OICIIO;GA;;;SY)(A;;0x1301bf;;;BA)(A;OICIIO;GA;;;BA)(A;;0x1200a9;;;BU)(A;OICIIO;GXGR;;;BU)(A;OICIIO;GA;;;CO)"
                "(A;;0x1200a9;;;AC)(A;OICIIO;GXGR;;;AC)")


def test_la_dacl_di_programmi_va_bene_anche_con_trustedinstaller_e_users_in_sola_lettura():
    assert C.sddl_non_scrivibile_dagli_utenti(PROGRAMMI_OK)
    assert C.sddl_non_scrivibile_dagli_utenti("O:BAD:PAI(A;;FA;;;SY)(A;;FA;;;BA)(A;;FRFX;;;BU)")


@pytest.mark.parametrize("sddl", [
    "O:BAD:PAI(A;;FA;;;SY)(A;;FA;;;BA)(A;;FA;;;BU)",                     # Users controllo completo
    "O:BAD:PAI(A;;FA;;;SY)(A;;0x1301bf;;;AU)",                           # Authenticated Users modifica
    "O:BAD:PAI(A;;FA;;;SY)(A;;GW;;;WD)",                                 # Everyone scrittura generica
    "O:BAD:PAI(A;;FA;;;SY)(A;;0x1200a9;;;BU)(A;;WD;;;BU)",               # Users può cambiare i permessi
    "O:BAD:PAI(A;;FA;;;SY)(A;;FA;;;S-1-5-21-1-2-3-1001)",                # un utente vero
    "O:BAD:PAI(A;;FA;;;SY)(A;;0x120116;;;BU)",                           # FILE_GENERIC_WRITE
    "O:S-1-5-21-1-2-3-1001D:PAI(A;;FA;;;SY)",                            # proprietario l'utente
    "O:BAD:PAI(A;;FA;;;SY)(A;;ZZ;;;BU)",                                 # diritti che non si capiscono
    "O:BAD:PAI(A;;FA;;;SY)(OA;;FA;;;BU)",                                # ACE che non si valuta
    "", None, "x" * 7000,
])
def test_un_permesso_di_scrittura_a_utenti_normali_non_passa(sddl):
    assert not C.sddl_non_scrivibile_dagli_utenti(sddl)


class ApiInstallazione(ApiFinta):
    def __init__(self, sddl_per_percorso=None, predefinito=PROGRAMMI_OK):
        super().__init__()
        self.sddl, self.predefinito = sddl_per_percorso or {}, predefinito

    def programmi(self):
        return [Path("C:/Program Files"), Path("C:/Program Files (x86)")]

    def leggi_sddl(self, percorso):
        return self.sddl.get(percorso, self.predefinito)


def _installato(tmp_path, nome="iYokai"):
    cartella = tmp_path / "Program Files" / nome
    (cartella / "ffmpeg").mkdir(parents=True)
    (cartella / Path(C.sys.executable).name).write_bytes(b"x")
    return cartella


def test_cartella_sotto_programmi_con_permessi_giusti_passa(tmp_path):
    cartella = _installato(tmp_path)
    api = ApiInstallazione()
    api.programmi = lambda: [tmp_path / "Program Files"]
    C.installazione_sicura(api, cartella, compilato=True)


def test_fuori_da_programmi_non_passa_neanche_con_permessi_giusti(tmp_path):
    api = ApiInstallazione()
    api.programmi = lambda: [tmp_path / "Program Files"]
    for fuori in (tmp_path / "Users" / "x" / "AppData" / "Local" / "Programs" / "iYokai Desktop", tmp_path / "Program Files"):
        fuori.mkdir(parents=True, exist_ok=True)
        with pytest.raises(ErroreAc) as e:
            C.installazione_sicura(api, fuori, compilato=True)
        assert e.value.codice == "installazione_non_sicura"


def test_una_sottocartella_o_l_eseguibile_scrivibili_dall_utente_bloccano(tmp_path):
    cartella = _installato(tmp_path)
    cattiva = "O:BAD:PAI(A;;FA;;;SY)(A;;FA;;;BU)"
    exe = cartella / Path(C.sys.executable).name
    for cosa in (cartella, cartella / "ffmpeg", exe):
        api = ApiInstallazione({cosa.resolve(): cattiva})
        api.programmi = lambda: [tmp_path / "Program Files"]
        with pytest.raises(ErroreAc) as e:
            C.installazione_sicura(api, cartella, compilato=True)
        assert e.value.codice == "installazione_non_sicura"


def test_se_windows_non_risponde_vale_come_non_sicuro_e_in_sviluppo_non_si_controlla(tmp_path):
    cartella = _installato(tmp_path)

    class Rotta(ApiInstallazione):
        def leggi_sddl(self, percorso):
            raise OSError("niente")

    api = Rotta()
    api.programmi = lambda: [tmp_path / "Program Files"]
    with pytest.raises(ErroreAc) as e:
        C.installazione_sicura(api, cartella, compilato=True)
    assert e.value.codice == "installazione_non_sicura"
    C.installazione_sicura(Rotta(), cartella, compilato=False)  # programma non costruito: nessun controllo


def test_senza_il_controllo_runas_non_parte():
    lanciato = []

    def no():
        raise ErroreAc("installazione_non_sicura")

    with pytest.raises(ErroreAc):
        Tornei.eleva_se_serve({5}, riavvia=lambda a: lanciato.append(a) or True, amministratore=False, controllo=no)
    assert lanciato == []
    assert Tornei.eleva_se_serve({5}, riavvia=lambda a: lanciato.append(a) or True, amministratore=False, controllo=lambda: None) in (True, False)
    # già elevati: il controllo si ripete all'avvio
    with pytest.raises(ErroreAc):
        Tornei.eleva_se_serve({5}, riavvia=lambda a: True, amministratore=True, controllo=no)
    assert Tornei.eleva_se_serve(set(), controllo=no) is False  # senza tornei non serve niente


def test_la_modalita_torneo_non_si_segue_se_l_installazione_non_e_sicura(monkeypatch):
    from desktop.iyokai_desktop import tornei_elevazione

    monkeypatch.setattr(tornei_elevazione, "e_windows", lambda *a: True)
    monkeypatch.setattr(tornei_elevazione, "e_amministratore", lambda *a, **k: False)

    def no(*a, **k):
        raise ErroreAc("installazione_non_sicura")

    monkeypatch.setattr(C, "installazione_sicura", no)
    t = object.__new__(Tornei)
    t.flusso = SimpleNamespace(seguiti=set())
    t._segna_seguiti = lambda s: pytest.fail("il torneo non va ricordato")
    with pytest.raises(ErroreAc):
        t.modalita_torneo(5)
    assert t.flusso.seguiti == set()


def test_il_programma_all_avvio_gestisce_l_errore_e_da_elevato_si_ferma():
    testo = (RADICE / "desktop" / "iyokai_desktop" / "gui" / "app.py").read_text(encoding="utf-8")
    assert "except ErroreAc as e" in testo and "installazione_non_sicura = e" in testo
    assert testo.index("e_amministratore()") < testo.index("return 1", testo.index("def avvia("))
    pagina = (RADICE / "desktop" / "iyokai_desktop" / "gui" / "pagine" / "tornei.py").read_text(encoding="utf-8")
    assert "except ErroreAc as e" in pagina.split("def _modalita_torneo")[1].split("def _installa_pacchetti")[0]


# ---------------------------------------------------------------- aggiornamento automatico
from contextlib import contextmanager  # noqa: E402


@contextmanager
def _senza_blocco(percorso, sha256=None):
    yield None


def test_l_installatore_per_macchina_parte_con_il_permesso_di_windows(tmp_path, monkeypatch):
    monkeypatch.setattr(ag.sys, "platform", "win32")
    chiamate = []
    monkeypatch.setattr(ag.tornei_elevazione, "esegui_da_amministratore", lambda *a: chiamate.append(a) or True)
    ag.avvia_installatore(tmp_path / "setup.exe", blocca=_senza_blocco)
    file, parametri, visibile = chiamate[0]
    assert not visibile and file == str(tmp_path / "setup.exe") and "/VERYSILENT" in parametri and "/CLOSEAPPLICATIONS" in parametri
    monkeypatch.setattr(ag.tornei_elevazione, "esegui_da_amministratore", lambda *a: False)  # la persona ha detto no al permesso
    with pytest.raises(ag.ErroreAggiornamento) as e:
        ag.avvia_installatore(tmp_path / "setup.exe", blocca=_senza_blocco)
    assert e.value.codice == "installatore_non_avviato"


def test_da_elevati_in_modalita_torneo_l_aggiornamento_resta_vietato():
    testo = (RADICE / "desktop" / "iyokai_desktop" / "libreria.py").read_text(encoding="utf-8")
    corpo = testo.split("def installa_aggiornamento")[1].split("def servizio")[0]
    assert corpo.index("e_amministratore()") < corpo.index("avvia_installatore")


# ---------------------------------------------------------------- l'installatore
def test_l_installatore_e_per_macchina_in_programmi_e_toglie_la_vecchia_installazione():
    iss = (RADICE / "desktop" / "costruzione" / "iyokai-desktop.iss").read_text(encoding="utf-8")
    assert re.search(r"^PrivilegesRequired=admin$", iss, re.M) and "lowest" not in iss.replace("PER MACCHINA", "")
    assert re.search(r"^DefaultDirName=\{autopf\}\\iYokai$", iss, re.M) and "{localappdata}\\Programs" not in iss.split("[Code]")[0].split("\n", 6)[-1]
    assert "{userprograms}" not in iss and "{autoprograms}" in iss
    codice = iss.split("[Code]")[1]
    assert "unins000.exe" not in codice and "DelTree" not in codice and "RegDeleteKey" not in codice  # il setup elevato non tocca la cartella dell'utente (vecchia_installazione.py)
    assert "ssInstall" in codice
    assert "{#NomeApp}" in iss and "%APPDATA%" in iss.split("[Setup]")[0]  # le impostazioni restano
    assert "AvvioPrima" in codice  # «Avvia con Windows» acceso prima si ritrova acceso
