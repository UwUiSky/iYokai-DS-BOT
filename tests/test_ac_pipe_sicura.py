"""
tests/test_ac_pipe_sicura.py
============================
SC4-5: il nome della pipe `iyokai-ac` non resta mai libero (prima istanza obbligatoria, la prossima nasce prima di servire la
corrente, al massimo 2, gli utenti non creano istanze) e il Desktop apre la pipe con CreateFileW + SECURITY_IDENTIFICATION e la usa
solo se il server è il processo del servizio iYokaiAC. Win32 finto per la logica, controllo statico per il C.
"""

from pathlib import Path

import pytest

from desktop.iyokai_desktop import ac_avvio as A
from desktop.iyokai_desktop import ac_pipe_win as W

RADICE = Path(__file__).resolve().parents[1]
PIPE_C = (RADICE / "ac_driver" / "servizio" / "pipe.c").read_text(encoding="utf-8")


class Win32Finto:
    def __init__(self, pid_server=4242, pid_servizio=4242, errore_apri=False):
        self.pid_srv, self.pid_svc, self.errore_apri = pid_server, pid_servizio, errore_apri
        self.chiusi, self.scritti, self.messaggio = [], [], False

    def apri(self, nome):
        if self.errore_apri:
            raise OSError(2, "pipe")
        assert nome == A.NOME_PIPE
        return 7

    def pid_server(self, h):
        return self.pid_srv

    def pid_servizio(self, nome):
        assert nome == "iYokaiAC"
        return self.pid_svc

    def modo_messaggio(self, h):
        self.messaggio = True

    def scrivi(self, h, dati):
        self.scritti.append(dati)

    def leggi(self, h, massimo):
        return b'{"stato":"attivo"}'

    def chiudi(self, h):
        self.chiusi.append(h)


def test_la_pipe_si_usa_solo_se_il_server_e_il_servizio_iyokai_ac():
    w = Win32Finto()
    p = W.PipeServizio(A.NOME_PIPE, w)
    assert p.write(b"STATO") == 5 and p.read(100) == b'{"stato":"attivo"}' and w.messaggio
    p.close()
    assert w.chiusi == [7]
    for finto in (Win32Finto(pid_server=666), Win32Finto(pid_servizio=0)):   # server finto, o servizio fermo
        with pytest.raises(OSError):
            W.PipeServizio(A.NOME_PIPE, finto)
        assert finto.chiusi == [7] and finto.scritti == []   # niente parte verso un server che non è il servizio


@pytest.mark.parametrize("finto", [Win32Finto(pid_server=666), Win32Finto(errore_apri=True)])
def test_un_server_finto_e_come_un_servizio_che_non_c_e(monkeypatch, finto):
    monkeypatch.setattr(W, "Win32", lambda: finto)
    with pytest.raises(A.ErroreAc) as e:
        A.PipeWindows().richiedi(b"STATO")
    assert e.value.codice == "servizio_non_raggiungibile" and finto.scritti == []


def test_il_desktop_apre_con_sqos_identification_e_mai_con_open():
    win = (RADICE / "desktop" / "iyokai_desktop" / "ac_pipe_win.py").read_text(encoding="utf-8")
    assert "SECURITY_SQOS_PRESENT | SECURITY_IDENTIFICATION" in win and "GetNamedPipeServerProcessId" in win
    assert "QueryServiceStatusEx" in win and "FILE_APPEND_DATA" not in win.split("class _StatoServizio")[1]
    assert W.SECURITY_IDENTIFICATION == 1 << 16 and W.SECURITY_SQOS_PRESENT == 0x00100000
    avvio = (RADICE / "desktop" / "iyokai_desktop" / "ac_avvio.py").read_text(encoding="utf-8")
    assert "open(nome" not in avvio and "self._apri = apri or _apri_servizio" in avvio


def test_il_nome_della_pipe_non_resta_mai_libero():
    servi = PIPE_C[PIPE_C.index("DWORD IyacPipeServi(IYAC_CONTESTO *c)"):]
    assert servi.count("IyacCreaIstanza(&sa, TRUE)") == 1 and servi.index("IyacCreaIstanza(&sa, TRUE)") < servi.index("while (!c->endRequested)")
    assert servi.index("prossima = IyacCreaIstanza(&sa, FALSE);") < servi.index("IyacServiUno(c, pipe, &ov, request);")
    assert servi.index("IyacServiUno(c, pipe, &ov, request);") < servi.index("CloseHandle(pipe);\n        pipe = prossima;")
    crea = PIPE_C[PIPE_C.index("static HANDLE IyacCreaIstanza"):PIPE_C.index("static void IyacServiUno")]
    assert "prima ? FILE_FLAG_FIRST_PIPE_INSTANCE" in crea and "IYAC_PIPE_ISTANZE" in crea
    assert "#define IYAC_PIPE_ISTANZE 2u" in PIPE_C


def test_gli_utenti_non_possono_creare_istanze_della_pipe():
    riga = next(r for r in PIPE_C.splitlines() if r.startswith("#define IYAC_PIPE_SDDL"))
    assert "GW" not in riga and "(A;;0x0012018B;;;IU)" in riga
    assert 0x0012018B & 0x4 == 0   # FILE_APPEND_DATA = FILE_CREATE_PIPE_INSTANCE sulle pipe
    assert 0x0012018B == 0x00120089 | 0x2 | 0x100   # lettura, scrittura dei dati, attributi (modo messaggio)
