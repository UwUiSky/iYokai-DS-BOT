"""
tests/test_desktop_tornei_flusso.py
===================================
Il flusso del torneo con l'AC nel Desktop (D197, voci 3 e 4 di TR1): riavvio forzato a T-5 (una volta), uscita dal torneo, popup di fine con
pulizia e riavvio. Contro un servizio AC finto; l'ora è quella del bot.
"""

import hashlib
from types import SimpleNamespace

import pytest
from pathlib import Path

from desktop.iyokai_desktop.ac_avvio import ErroreAc
from desktop.iyokai_desktop.servizio import ErroreServizio
from desktop.iyokai_desktop.tornei import Tornei, flusso_valido, torneo_valido
from desktop.iyokai_desktop.tornei_flusso import Flusso
from tests.support.tornei_finto import torneo as torneo_finto

INIZIO = 10_000.0


class AcFinto:
    def __init__(self, copertura=None, disponibile=True, con_forzato=True, errore_forzato=None) -> None:
        self.disponibile = disponibile
        self.copertura = copertura or {"torneo_aperto": True, "partito_con_windows": False, "riavvio_necessario": True, "rinvii": 0}
        self.chiamate: list[str] = []
        self.errore_forzato = errore_forzato
        self.errore_sessione = None
        self.errore_pc = None
        self.pulizie: list[tuple] = []
        self.azioni = ["ora", "tra_5_minuti", "rimanda"]
        if con_forzato:
            self.riavvio_forzato = self._forzato

    def stato(self):
        return {"copertura": self.copertura}

    def _forzato(self, *_, **__):
        self.chiamate.append("forzato")
        if self.errore_forzato:
            raise ErroreAc(self.errore_forzato)

    def riavvio_tra_5_minuti(self, *_, **__):
        self.chiamate.append("attesa")

    def avviso(self):
        return {"azioni": self.azioni, "scade_tra_s": 300}

    def rimanda_riavvio(self, *_, **__):
        self.chiamate.append("rimanda")
        return {"riavvio": "ok"}

    def invia_pulizia(self, servizio, torneo, build):
        self.chiamate.append("pulizia")
        self.pulizie.append((servizio, torneo, list(build)))
        return SimpleNamespace(pulizia={"copie_trovate": 2, "riavvio_necessario": True}, firmato=None)

    def registra_sessione(self, servizio, torneo):
        self.chiamate.append(f"sessione{torneo}")
        if self.errore_sessione:
            raise ErroreAc(self.errore_sessione)

    def controlla_pc(self, servizio, torneo):
        self.chiamate.append(f"pc{torneo}")
        if self.errore_pc:
            raise ErroreServizio(self.errore_pc, 409)

    def riavvio_ora(self, *_, **__):
        self.chiamate.append("ora")


def t5(id=5, ac=True, inizio=INIZIO):
    return {"id": id, "nome": "Coppa", "ac_richiesto": ac, "inizio_previsto": inizio, "riavvio_alle": inizio - 300, "consenso_ac": True}


def flusso(ac, ora, **kw):
    return Flusso(ac, lambda: ora[0], **kw)


def test_il_riavvio_forzato_parte_a_t_meno_5_e_una_sola_volta():
    ac, ora = AcFinto(), [INIZIO - 301]
    f = flusso(ac, ora)
    assert f.aggiorna([t5()], [], [], INIZIO - 301) == [] and ac.chiamate == []
    ora[0] = INIZIO - 300
    nuovi = f.aggiorna([t5()], [], [], INIZIO - 300)
    assert ac.chiamate == ["forzato"] and nuovi[0]["tipo"] == "riavvio" and nuovi[0]["scade_tra_s"] == 300 and nuovi[0]["rimandabile"] is True
    assert f.aggiorna([t5()], [], [], INIZIO - 290) == [] and ac.chiamate == ["forzato"]  # una volta sola


def test_si_usa_l_ora_del_bot_non_quella_del_pc():
    ac, ora = AcFinto(), [5.0]  # il PC è indietro di tanto
    f = flusso(ac, ora)
    assert len(f.aggiorna([t5()], [], [], INIZIO - 100)) == 1 and ac.chiamate == ["forzato"]


def test_senza_ac_o_senza_servizio_o_gia_coperto_non_si_riavvia():
    for torneo, ac in ((t5(ac=False), AcFinto()), (t5(), AcFinto(disponibile=False)),
                       (t5(), AcFinto({"torneo_aperto": True, "partito_con_windows": True, "riavvio_necessario": False}))):
        f = flusso(ac, [INIZIO - 200])
        assert f.aggiorna([torneo], [], [], INIZIO - 200) == [] and ac.chiamate == []


def test_dopo_l_inizio_oltre_la_finestra_non_si_riavvia_piu():
    ac = AcFinto()
    assert flusso(ac, [INIZIO + 700]).aggiorna([t5()], [], [], INIZIO + 700) == [] and ac.chiamate == []


def test_un_errore_del_servizio_diventa_un_evento_e_non_si_ripete():
    ac = AcFinto(errore_forzato="servizio_non_raggiungibile")
    f = flusso(ac, [INIZIO - 200])
    nuovi = f.aggiorna([t5()], [], [], INIZIO - 200)
    assert nuovi == [{"tipo": "riavvio_errore", "torneo": 5, "nome": "Coppa", "codice": "servizio_non_raggiungibile"}]


def test_senza_il_comando_forzato_di_ac5_si_usa_l_attesa_di_5_minuti():
    ac = AcFinto(con_forzato=False)
    flusso(ac, [INIZIO - 200]).aggiorna([t5()], [], [], INIZIO - 200)
    assert ac.chiamate == ["attesa"]


def test_il_rinvio_passa_al_servizio():
    ac = AcFinto()
    assert flusso(ac, [0]).rimanda_riavvio() == {"riavvio": "ok"} and ac.chiamate == ["rimanda"]


def test_l_uscita_dal_torneo_si_dice_una_volta():
    f = flusso(AcFinto(), [0])
    uscite = [{"torneo": 5, "nome": "Coppa", "con_la_squadra": True}]
    assert f.aggiorna([], uscite, [], None) == [{"tipo": "escluso", "torneo": 5, "nome": "Coppa", "con_la_squadra": True}]
    assert f.aggiorna([], uscite, [], None) == []


def test_fine_del_torneo_popup_pulizia_e_riavvio_una_volta_sola():
    ac, segnati = AcFinto(), []
    f = flusso(ac, [0], segna=segnati.append)
    chiusi = [{"id": 5, "nome": "Coppa"}]
    assert f.aggiorna([], [], chiusi, None)[0]["tipo"] == "fine"
    assert f.aggiorna([], [], chiusi, None) == []            # lo stesso popup non si accumula
    assert [e["tipo"] for e in f.prendi_eventi()] == ["fine"] and [e["tipo"] for e in f.prendi_eventi()] == ["fine"]  # resta finché non conferma
    assert f.conferma_fine(5) == ["pulizia", "riavvio"] and ac.chiamate == ["pulizia", "ora"] and segnati == [5]
    assert f.prendi_eventi() == [] and f.aggiorna([], [], chiusi, None) == []


def test_se_la_pulizia_non_va_il_riavvio_non_parte_e_il_torneo_non_si_segna():
    ac, segnati = AcFinto(), []

    def storta():
        raise ErroreAc("servizio_non_raggiungibile")

    ac.invia_pulizia = lambda *a: storta()
    f = flusso(ac, [0], segna=segnati.append)
    f.aggiorna([], [], [{"id": 5, "nome": "Coppa"}], None)
    with pytest.raises(ErroreAc):
        f.conferma_fine(5)
    assert "ora" not in ac.chiamate and segnati == [] and f.eventi


def test_un_torneo_gia_gestito_su_questo_pc_non_rifa_il_popup():
    f = flusso(AcFinto(), [0], gestiti=[5])
    assert f.aggiorna([], [], [{"id": 5, "nome": "Coppa"}], None) == []


def test_i_tornei_seguiti_si_ricordano_fino_alla_fine():
    salvati = []
    f = flusso(AcFinto(), [INIZIO - 200], segna_seguiti=lambda ids: salvati.append(sorted(ids)))
    f.aggiorna([t5()], [], [], INIZIO - 200)
    f.aggiorna([], [], [{"id": 5, "nome": "Coppa"}], None)
    f.conferma_fine(5)
    assert salvati == [[5], []]


def test_la_risposta_del_bot_si_pulisce():
    g = torneo_finto()
    g.update({"ac_richiesto": True, "inizio_previsto": "2026-12-20T18:00:00+00:00", "riavvio_alle": "2026-12-20T17:55:00+00:00", "fine_prevista": None})
    t = torneo_valido(g)
    assert t["ac_richiesto"] is True and t["riavvio_alle"] == t["inizio_previsto"] - 300 and t["fine_prevista"] is None
    assert torneo_valido(torneo_finto())["ac_richiesto"] is False  # un bot più vecchio non manda i campi
    esclusi, chiusi, ora = flusso_valido({"esclusi": [{"torneo": 5, "nome": "C", "con_la_squadra": True}], "chiusi": [{"id": 6, "nome": "D"}],
                                          "ora_server": "2026-12-20T17:55:00+00:00"})
    assert esclusi == [{"torneo": 5, "nome": "C", "con_la_squadra": True, "motivo": "-"}] and chiusi == [{"id": 6, "nome": "D"}] and ora > 0
    assert flusso_valido({"tornei": []}) == ([], [], None) and flusso_valido({"esclusi": "x", "chiusi": []}) == ([], [], None)
    with pytest.raises(Exception):
        flusso_valido({"esclusi": [{"torneo": "x", "nome": "C"}], "chiusi": []})


# ---------------------------------------------------------------- dentro Tornei (servizio finto, giro `tick`)
from desktop.iyokai_desktop import moduli  # noqa: E402
from desktop.iyokai_desktop.moduli import GestoreModuli  # noqa: E402
from tests.test_desktop_tornei_moduli import amb  # noqa: E402,F401


def _tornei_con_flusso(amb, ac, risposta):  # noqa: F811
    amb.servizio.ac_tornei_completo = lambda: risposta()
    return Tornei(amb.programma, GestoreModuli(amb.ora), amb.ora, client_ac=ac)


def test_il_giro_chiede_al_bot_e_a_t_meno_5_riavvia(amb):  # noqa: F811
    inizio = amb.ora() + 200
    torneo = {**torneo_finto(), "ac_richiesto": True, "inizio_previsto": _iso(inizio), "riavvio_alle": _iso(inizio - 300),
              "consenso": {"anticheat": {"stato": "valido", "scade_il": _iso(inizio + 3600)}}}
    ac = AcFinto()
    t = _tornei_con_flusso(amb, ac, lambda: {"tornei": [torneo], "esclusi": [], "chiusi": [], "ora_server": _iso(amb.ora())})
    t.accendi("tornei", 3600)
    t.tick()
    assert ac.chiamate == ["forzato"] and t.flusso.seguiti == {5}
    assert [e["tipo"] for e in t.flusso_eventi()] == ["riavvio"]


def test_dopo_il_riavvio_i_moduli_sono_spenti_ma_il_torneo_si_segue_fino_alla_fine(amb):  # noqa: F811
    stato = {"chiusi": []}
    ac = AcFinto()
    t = _tornei_con_flusso(amb, ac, lambda: {"tornei": [], "esclusi": [], "chiusi": stato["chiusi"], "ora_server": _iso(amb.ora())})
    t.flusso.seguiti.add(5)  # ricordato dal prima del riavvio
    assert not t.moduli.attivi()
    stato["chiusi"] = [{"id": 5, "nome": "Coppa", "chiuso_il": _iso(amb.ora())}]
    t.tick()
    assert [e["tipo"] for e in t.flusso_eventi()] == ["fine"]
    assert t.flusso_fine(5) == ["pulizia", "riavvio"] and ac.chiamate == ["pulizia", "ora"] and t.flusso.seguiti == set()
    assert amb.programma.imp.tornei_finiti_gestiti() == [5] and amb.programma.imp.tornei_ac_seguiti() == []


def _iso(secondi):
    from datetime import datetime, timezone
    return datetime.fromtimestamp(secondi, timezone.utc).isoformat()


def test_la_pulizia_manda_le_impronte_dei_pacchetti_e_le_toglie():
    ac, tolte = AcFinto(), []
    f = flusso(ac, [0], servizio_di=lambda: "servizio", build_di=lambda t: ["a" * 64], togli_build=tolte.append)
    f.conferma_fine(5)
    assert ac.pulizie == [("servizio", 5, ["a" * 64])] and tolte == [5] and f.ultima_pulizia["copie_trovate"] == 2


def test_la_chiave_di_sessione_si_registra_una_volta_per_avvio_a_driver_partito():
    pronta = {"torneo_aperto": True, "partito_con_windows": True, "riavvio_necessario": False}
    ac = AcFinto(pronta)
    f = flusso(ac, [INIZIO - 1000], seguiti=[5])
    f.aggiorna([t5()], [], [], None)
    f.aggiorna([t5()], [], [], None)
    assert ac.chiamate == ["sessione5", "pc5"]
    senza = AcFinto()  # driver non ancora partito con Windows: niente da registrare
    flusso(senza, [0], seguiti=[5]).aggiorna([t5()], [], [], None)
    assert senza.chiamate == []
    fuori = AcFinto(pronta)
    flusso(fuori, [0]).aggiorna([t5()], [], [], None)  # un torneo non seguito non ha chiave
    assert "sessione5" not in fuori.chiamate


def test_un_errore_della_chiave_di_sessione_si_dice_e_si_riprova():
    ac = AcFinto({"torneo_aperto": True, "partito_con_windows": True, "riavvio_necessario": False})
    ac.errore_sessione = "build_senza_segreto"
    f = flusso(ac, [0], seguiti=[5])
    assert f.aggiorna([t5()], [], [], None)[0] == {"tipo": "sessione_errore", "torneo": 5, "nome": "Coppa", "codice": "build_senza_segreto"}
    ac.errore_sessione = None
    f.aggiorna([t5()], [], [], None)
    assert ac.chiamate.count("sessione5") == 2


def test_un_hardware_bannato_si_dice_una_volta_e_senza_spiegare_il_perche():
    ac = AcFinto({"torneo_aperto": True, "partito_con_windows": True, "riavvio_necessario": False})
    ac.errore_pc = "ac_hardware_bannato"
    f = flusso(ac, [0], seguiti=[5])
    assert f.aggiorna([t5()], [], [], None)[0] == {"tipo": "bannato", "torneo": 5, "nome": "Coppa"}
    fuori = [{"torneo": 5, "nome": "Coppa", "con_la_squadra": False, "motivo": "ban_ac"}]
    assert f.aggiorna([t5()], fuori, [], None) == [] and ac.chiamate == ["sessione5", "pc5"]
    ac.errore_pc = "rete"                       # il bot non risponde: si riprova, non è un ban
    altro = flusso(ac, [0], seguiti=[5])
    with pytest.raises(ErroreServizio):
        altro.aggiorna([t5()], [], [], None)
    ac.errore_pc = None
    assert altro.aggiorna([t5()], [], [], None) == [] and ac.chiamate.count("pc5") == 3


# ---------------------------------------------------------------- modalità torneo: pacchetto, elevazione, overlay
def test_senza_i_permessi_il_programma_si_rilancia_elevato_una_volta(monkeypatch):
    from desktop.iyokai_desktop import tornei_elevazione as E
    chiamate = []
    assert Tornei.eleva_se_serve([], riavvia=lambda a: chiamate.append(a), amministratore=False) is False  # nessun torneo: mai elevato
    monkeypatch.setattr(E, "e_windows", lambda p=None: True)
    assert Tornei.eleva_se_serve([5], riavvia=lambda a: chiamate.append(a) or True, amministratore=False) is True and chiamate == [["gui", "--nascosto"]]
    assert Tornei.eleva_se_serve([5], riavvia=lambda a: chiamate.append(a), amministratore=True) is False  # già elevato
    monkeypatch.setattr(E, "e_windows", lambda p=None: False)
    assert Tornei.eleva_se_serve([5], riavvia=lambda a: chiamate.append(a), amministratore=False) is False  # fuori da Windows non si fa niente


def test_runas_con_gli_argomenti_in_lista_e_senza_shell(monkeypatch):
    import ctypes

    from desktop.iyokai_desktop import nativo, tornei_elevazione as E
    monkeypatch.setattr(E, "e_windows", lambda p=None: True)
    monkeypatch.setattr(E, "esegui_da_amministratore", nativo.PYTHON.get(("tornei_elevazione", "esegui_da_amministratore"), E.esegui_da_amministratore))
    visto = []

    class Shell:
        def ShellExecuteW(self, *a):
            visto.append(a)
            return 42

    monkeypatch.setattr(ctypes, "windll", SimpleNamespace(shell32=Shell()), raising=False)
    assert E.riavvia_elevato(["gui", "--nascosto"], congelato=True, eseguibile=r"C:\iYokai\iYokai.exe") is True
    assert visto == [(None, "runas", r"C:\iYokai\iYokai.exe", "gui --nascosto", None, 1)]

    class No:
        def ShellExecuteW(self, *a):
            return 5  # la persona ha detto no

    monkeypatch.setattr(ctypes, "windll", SimpleNamespace(shell32=No()), raising=False)
    assert E.riavvia_elevato(["gui"], congelato=True, eseguibile="x.exe") is False


def _chiavi():
    import base64
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    privata = Ed25519PrivateKey.generate()
    return privata, base64.b64encode(privata.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode()


def _risposta_pacchetto(privata, manifesto, nonce="a" * 64):
    import base64
    from desktop.iyokai_desktop.aggiornamenti import canonico

    return {"manifesto": manifesto, "firma": base64.b64encode(privata.sign(canonico(manifesto))).decode(), "nonce": nonce}


MANIFESTO_AC = {"tipo": "iyac-build", "torneo": 5, "installati": {"iyac.sys": "c" * 64, "iyac_servizio.exe": "d" * 64},
                "contenuto": {"iyac.sys": "c" * 64, "iyac_servizio.exe": "d" * 64, "installa.ps1": "e" * 64},
                "file": [{"percorso": "ac/5/iyac-ac.zip", "sha256": "b" * 64, "dimensione": 100, "nome": "iyac-ac.zip"}]}


def test_il_pacchetto_si_legge_solo_se_firmato_dall_owner_e_di_questo_torneo():
    from desktop.iyokai_desktop.aggiornamenti import ErroreAggiornamento
    from desktop.iyokai_desktop.tornei_pacchetto import leggi_pacchetto

    privata, chiave = _chiavi()
    ok = _risposta_pacchetto(privata, MANIFESTO_AC)
    assert leggi_pacchetto(ok, 5, chiave)["torneo"] == 5  # niente nonce nel manifesto: sta nella risposta
    storti = (
        (ok, 6, "pacchetto_torneo_diverso"), ({**ok, "firma": "eHh4"}, 5, "pacchetto_firma_non_valida"),
        ({**ok, "nonce": "zz"}, 5, "pacchetto_non_valido"), ({"manifesto": MANIFESTO_AC}, 5, "pacchetto_non_valido"), ("storto", 5, "pacchetto_non_valido"),
        (_risposta_pacchetto(privata, {**MANIFESTO_AC, "file": []}), 5, "pacchetto_non_valido"),
        (_risposta_pacchetto(privata, {**MANIFESTO_AC, "installati": {}}), 5, "pacchetto_non_valido"),
        (_risposta_pacchetto(privata, {k: v for k, v in MANIFESTO_AC.items() if k != "contenuto"}), 5, "pacchetto_non_valido"),  # senza le impronte di ogni file
        (_risposta_pacchetto(privata, {**MANIFESTO_AC, "contenuto": {"iyac.sys": "c" * 64}}), 5, "pacchetto_non_valido"),  # senza installa.ps1
        (_risposta_pacchetto(privata, {**MANIFESTO_AC, "contenuto": {**MANIFESTO_AC["contenuto"], "iyac.sys": "f" * 64}}), 5, "pacchetto_non_valido"),  # non coincide con installati
        (_risposta_pacchetto(privata, {**MANIFESTO_AC, "installati": {"x": "corto"}}), 5, "pacchetto_non_valido"),
        (_risposta_pacchetto(privata, {**MANIFESTO_AC, "file": [{**MANIFESTO_AC["file"][0], "nome": "../x.zip"}]}), 5, "pacchetto_non_valido"),
    )
    for r, torneo, codice in storti:
        with pytest.raises(ErroreAggiornamento) as e:
            leggi_pacchetto(r, torneo, chiave)
        assert e.value.codice == codice
    altra, _ = _chiavi()
    with pytest.raises(ErroreAggiornamento) as e:  # firmato con un'altra chiave
        leggi_pacchetto(_risposta_pacchetto(altra, MANIFESTO_AC), 5, chiave)
    assert e.value.codice == "pacchetto_firma_non_valida"


def test_scarica_pacchetto_ricorda_le_impronte_installate_e_non_quelle_dello_zip(tmp_path):
    from desktop.iyokai_desktop.tornei_pacchetto import scarica_pacchetto

    privata, chiave = _chiavi()

    class Ac:
        @staticmethod
        def pacchetto(servizio, torneo):
            return _risposta_pacchetto(privata, MANIFESTO_AC)

    class Servizio:
        scaricati = []

        def scarica_rilascio(self, percorso, destinazione, dimensione, sha256, avanzamento=None, fermati=None):
            self.scaricati.append((percorso, dimensione, sha256))
            destinazione.write_bytes(b"abc")

    esito = scarica_pacchetto(Servizio(), Ac(), 5, tmp_path, chiave)
    assert esito["build"] == ["c" * 64, "d" * 64] and esito["file"] == [tmp_path / "iyac-ac.zip"]
    assert Servizio.scaricati == [("ac/5/iyac-ac.zip", 100, "b" * 64)]


def _zip(percorso, voci):
    import zipfile

    with zipfile.ZipFile(percorso, "w") as z:
        for nome, dati in voci.items():
            z.writestr(nome, dati)
    return {nome: hashlib.sha256(dati.encode()).hexdigest() for nome, dati in voci.items()}


DESKTOP_EXE = r"C:\Program Files\iYokai\iYokai.exe"


@pytest.fixture
def _programmi(monkeypatch):
    monkeypatch.setenv("ProgramFiles", r"C:\Program Files")


def test_installa_estrae_controlla_ogni_file_e_lancia_powershell_di_system32(tmp_path, _programmi):
    from desktop.iyokai_desktop.tornei_pacchetto import installa

    contenuto = _zip(tmp_path / "iyac-ac.zip", {"installa.ps1": "x", "iyac.sys": "y", "dati/a.txt": "z"})
    chiamate = []
    ps = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
    installa(tmp_path / "iyac-ac.zip", contenuto, DESKTOP_EXE, lancia=lambda cmd, **kw: chiamate.append((cmd, kw)) or SimpleNamespace(returncode=0), powershell=ps)
    cmd = chiamate[0][0]
    cartella = tmp_path / "installa"
    assert cmd[0] == ps and cmd[cmd.index("-File") + 1] == str(cartella / "installa.ps1")
    assert cmd[cmd.index("-Sorgente") + 1] == str(cartella) and cmd[cmd.index("-DesktopExe") + 1] == DESKTOP_EXE
    assert (cartella / "dati" / "a.txt").read_text() == "z" and chiamate[0][1].get("shell") is None
    with pytest.raises(ErroreAc):  # lo script esce con errore
        installa(tmp_path / "iyac-ac.zip", contenuto, DESKTOP_EXE, lancia=lambda cmd, **kw: SimpleNamespace(returncode=1), powershell=ps)


@pytest.mark.parametrize("exe", [r"C:\Python311\python.exe", r"C:\Program Files\iYokai\python.exe", r"C:\Users\a\iYokai\iYokai.exe",
                                 r"C:\Program Files\iYokai\..\iYokai\iYokai.exe", r"C:\Program Files\iYokaiX\iYokai.exe", "", None])
def test_sc4_6_solo_iyokai_exe_installato_entra_come_desktop_del_servizio(tmp_path, exe, monkeypatch, _programmi):
    from desktop.iyokai_desktop import tornei_pacchetto as P

    def mai(*a, **k):
        pytest.fail("non deve partire")

    contenuto = _zip(tmp_path / "a.zip", {"installa.ps1": "x", "iyac.sys": "y"})
    monkeypatch.setattr(P.sys, "executable", r"C:\Python311\python.exe")   # Desktop lanciato dai sorgenti
    with pytest.raises(ErroreAc) as e:
        P.installa(tmp_path / "a.zip", contenuto, exe, lancia=mai, powershell="ps")
    assert e.value.codice == "desktop_non_installato" and not (tmp_path / "installa").exists()
    assert P.desktop_installato(r"c:\program files\IYOKAI\iyokai.EXE") == r"c:\program files\IYOKAI\iyokai.EXE"
    ps1 = (Path(__file__).resolve().parents[1] / "ac_driver" / "strumenti" / "installa.ps1").read_text(encoding="utf-8")
    assert "Join-Path (Join-Path $env:ProgramFiles 'iYokai') 'iYokai.exe'" in ps1 and "OrdinalIgnoreCase" in ps1


def test_installa_non_lancia_niente_se_un_file_non_e_quello_del_manifesto_firmato(tmp_path, _programmi):
    from desktop.iyokai_desktop.tornei_pacchetto import installa

    def mai(*a, **k):
        pytest.fail("non deve partire")

    contenuto = _zip(tmp_path / "a.zip", {"installa.ps1": "x", "iyac.sys": "y"})
    casi = (
        {**contenuto, "installa.ps1": "f" * 64},                     # installa.ps1 diverso da quello firmato
        {k: v for k, v in contenuto.items() if k != "iyac.sys"},    # un file in più nello zip
        {**contenuto, "altro.dll": "a" * 64},                       # un file atteso che nello zip non c'è
    )
    for atteso in casi:
        with pytest.raises(ErroreAc):
            installa(tmp_path / "a.zip", atteso, DESKTOP_EXE, lancia=mai, powershell="ps")
    _zip(tmp_path / "b.zip", {"../fuori.txt": "x", "installa.ps1": "y"})
    with pytest.raises(ErroreAc):
        installa(tmp_path / "b.zip", {"../fuori.txt": hashlib.sha256(b"x").hexdigest(), "installa.ps1": hashlib.sha256(b"y").hexdigest()}, DESKTOP_EXE, lancia=mai, powershell="ps")
    assert not (tmp_path / "fuori.txt").exists()
    (tmp_path / "c.zip").write_bytes(b"non e uno zip")
    with pytest.raises(ErroreAc):
        installa(tmp_path / "c.zip", contenuto, DESKTOP_EXE, lancia=mai, powershell="ps")


def test_il_pacchetto_non_passa_mai_dal_temp_dell_utente_e_la_cartella_si_toglie(amb, tmp_path, monkeypatch):  # noqa: F811
    from desktop.iyokai_desktop import cartella_sicura, tornei_elevazione

    monkeypatch.setattr(tornei_elevazione, "e_amministratore", lambda *a, **k: True)
    lavoro = tmp_path / "ProgramData" / "pacchetto" / "abc"
    lavoro.mkdir(parents=True)
    richieste = []
    monkeypatch.setattr(cartella_sicura, "crea_cartella_di_lavoro", lambda nome, api=None: richieste.append(nome) or lavoro)
    t = _tornei_con_flusso(amb, AcFinto(), lambda: {"tornei": [], "esclusi": [], "chiusi": []})
    visti = []

    def scarica(servizio, ac, torneo, cartella):
        visti.append(cartella)
        (cartella / "iyac-ac.zip").write_bytes(b"zip")
        return {"file": [cartella / "iyac-ac.zip"], "build": ["c" * 64], "contenuto": {}}

    assert t.installa_pacchetto(5, scarica=scarica, installa=lambda *a: visti.append("installato")) == ["c" * 64]
    assert richieste == ["pacchetto"] and visti[0] == lavoro and visti[1] == "installato" and not lavoro.exists()
    lavoro.mkdir()

    def rotta(*a):
        raise ErroreAc("installazione_non_riuscita")

    with pytest.raises(ErroreAc):  # anche se l'installazione non riesce la cartella si toglie
        t.installa_pacchetto(5, scarica=scarica, installa=rotta)
    assert not lavoro.exists()


def test_l_overlay_va_al_servizio_solo_per_i_tornei_seguiti(amb):  # noqa: F811
    ac = AcFinto()
    ac.giro_overlay = lambda pid, cattura: ac.chiamate.append(f"giro{pid}{cattura}") or {"overlay": "ok"}
    t = _tornei_con_flusso(amb, ac, lambda: {"tornei": [], "esclusi": [], "chiusi": []})
    t.elenco = [{**torneo_valido(torneo_finto()), "gioco": "CS2"}]
    assert t.invia_overlay(lambda nome: 100) is None and ac.chiamate == []   # torneo non seguito
    t.flusso.seguiti.add(5)
    assert t.invia_overlay(lambda nome: 100) == {"overlay": "ok"} and ac.chiamate == ["giro100True"]


def test_il_pid_del_gioco_dai_processi_di_windows():
    from desktop.iyokai_desktop.tornei_elevazione import pid_del_gioco
    elenco = '"System","4","Services","0","100 K"\n"cs2.exe","4321","Console","1","900 K"\n"chrome.exe","77","Console","1","1 K"\n'
    assert pid_del_gioco("Counter-Strike CS2", elenco) == 4321 and pid_del_gioco("cs2", elenco) == 4321
    assert pid_del_gioco("Valorant", elenco) == 0 and pid_del_gioco("ab", elenco) == 0 and pid_del_gioco("", elenco) == 0



class SessioneFinta:
    def __init__(self, torneo_id):
        self.torneo_id, self.eventi, self.vivo, self._chiusa = torneo_id, [], False, False

    def attiva(self):
        return self.vivo

    def chiusa(self):
        return self._chiusa

    def avvia(self, *a, **k):
        self.eventi.append("avvia")
        self.vivo = True

    def tick(self):
        self.eventi.append("tick")
        return 0

    def chiudi(self):
        self.eventi.append("chiudi")
        self.vivo, self._chiusa = False, True
        return {"pezzi": 1, "da_caricare": 0}

    def ripulisci(self):
        self.eventi.append("ripulisci")
        return True


def _con_sessione(amb, inizio_in, registrazione=True):  # noqa: F811
    inizio = amb.ora() + inizio_in
    torneo = {**torneo_finto(), "ac_richiesto": True, "inizio_previsto": _iso(inizio), "riavvio_alle": _iso(inizio - 300)}
    t = _tornei_con_flusso(amb, AcFinto(), lambda: {"tornei": [torneo], "esclusi": [], "chiusi": [], "ora_server": _iso(amb.ora())})
    creata = []
    t._nuova_sessione = lambda tid: creata.append(SessioneFinta(tid)) or creata[-1]
    t.p._clip_strumenti = SimpleNamespace(ffmpeg="ffmpeg", codificatori=lambda: {"libx264"})  # ffmpeg mai dal PATH (SC3-8)
    t.accendi("tornei", 3600)
    t.flusso.seguiti.add(5)
    if registrazione:
        t.moduli.accendi("registrazione", amb.ora() + 3600, 3600)
    t.tornei_della_persona()
    return t, creata


def test_la_sessione_intera_parte_solo_a_torneo_iniziato_e_con_la_registrazione_accesa(amb):  # noqa: F811
    t, creata = _con_sessione(amb, 600)  # il torneo non è ancora iniziato
    t.sessione_aggiorna()
    assert creata == []
    t, creata = _con_sessione(amb, -10, registrazione=False)  # iniziato, ma la persona non ha acceso la registrazione
    t.sessione_aggiorna()
    assert creata == []
    t, creata = _con_sessione(amb, -10)
    t.sessione_aggiorna()
    t.sessione_aggiorna()
    assert creata[0].eventi == ["avvia", "tick", "tick"] and t.sessione_in_corso()


def test_la_fine_del_torneo_chiude_la_sessione_prima_della_pulizia(amb):  # noqa: F811
    t, creata = _con_sessione(amb, -10)
    t.sessione_aggiorna()
    ordine = []
    t.flusso.conferma_fine = lambda torneo: ordine.append("pulizia") or ["pulizia"]
    creata[0].chiudi = lambda: ordine.append("chiudi") or {"pezzi": 1, "da_caricare": 0}
    assert t.flusso_fine(5) == ["pulizia"] and ordine == ["chiudi", "pulizia"] and t._sessione_reg is None


def test_se_la_chiusura_non_riesce_la_pulizia_e_il_riavvio_vanno_avanti(amb):  # noqa: F811
    t, creata = _con_sessione(amb, -10)
    t.sessione_aggiorna()

    def rotta():
        raise ErroreAc("rete")

    creata[0].chiudi = rotta
    t.flusso.conferma_fine = lambda torneo: ["pulizia", "riavvio"]
    assert t.flusso_fine(5) == ["pulizia", "riavvio"]  # i pezzi cifrati restano sul disco e si riprendono dopo il riavvio


def test_senza_il_consenso_all_ac_nessun_riavvio_forzato():
    """Chi non ha accettato l'AC non si riavvia a forza (il torneo lo esclude): né riavvio né torneo seguito."""
    ac = AcFinto()
    f = flusso(ac, [INIZIO - 200])
    assert f.aggiorna([{**t5(), "consenso_ac": False}], [], [], INIZIO - 200) == [] and ac.chiamate == [] and f.seguiti == set()


def test_il_consenso_valido_del_bot_arriva_al_torneo():
    g = torneo_finto()
    assert torneo_valido(g)["consenso_ac"] is False
    g["consenso"] = {"anticheat": {"stato": "valido", "scade_il": "2026-12-20T18:00:00+00:00"}}
    assert torneo_valido(g)["consenso_ac"] is True
    g["consenso"] = {"anticheat": {"stato": "da_dare", "scade_il": None}}
    assert torneo_valido(g)["consenso_ac"] is False
