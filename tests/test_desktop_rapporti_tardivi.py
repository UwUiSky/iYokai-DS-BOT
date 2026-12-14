"""
tests/test_desktop_rapporti_tardivi.py
======================================
Il rapporto firmato di pulizia non arrivato (D199): il programma elevato lo scrive in una cartella di SYSTEM e Administrators che l'utente
interattivo può solo leggere e cancellare; il programma normale lo legge (handle senza collegamenti, tetto di dimensione), lo rimanda e lo cancella.
"""

from pathlib import Path

import pytest

from desktop.iyokai_desktop import cartella_sicura as C
from desktop.iyokai_desktop.ac_avvio import ErroreAc
from desktop.iyokai_desktop.servizio import MAX_RAPPORTO_INVIO
from desktop.iyokai_desktop.tornei_rapporti import Archivio

SID = "S-1-5-21-111-222-333-1001"
ALTRO = "S-1-5-21-111-222-333-1002"


class ApiFinta:
    def __init__(self, preesistenti=None, sid=SID):
        self.cartelle = dict(preesistenti or {})
        self.sid = sid
        self.creazioni = []

    def programdata(self):
        return Path("C:/ProgramData")

    def crea(self, percorso, sddl):
        if percorso in self.cartelle:
            raise FileExistsError(str(percorso))
        self.cartelle[percorso] = sddl
        self.creazioni.append((percorso, sddl))

    def leggi_sddl(self, percorso):
        return self.cartelle[percorso]

    def sid_interattivo(self):
        return self.sid

    def sid_processo(self):
        return self.sid


def test_la_dacl_dei_rapporti_da_all_utente_solo_lettura_e_cancellazione():
    assert C.sddl_rapporti_sicuro(C.sddl_rapporti(SID), SID)
    assert "0x130089" in C.sddl_rapporti(SID) and "O:BA" in C.sddl_rapporti(SID) and "D:PAI" in C.sddl_rapporti(SID)


@pytest.mark.parametrize("sddl", [
    f"O:BAD:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;FA;;;{SID})",                       # all'utente il controllo completo
    f"O:BAD:PAI(A;OICI;0x1301bf;;;{SID})(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)",                 # scrittura dati
    f"O:BAD:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x130089;;;{ALTRO})",               # un altro utente
    "O:BAD:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x130089;;;BU)",                     # tutti gli utenti
    f"O:{SID}D:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x130089;;;{SID})",             # proprietario l'utente
    f"O:BAD:AI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x130089;;;{SID})",                  # DACL non protetta
    "", None,
])
def test_ogni_altra_dacl_dei_rapporti_si_rifiuta(sddl):
    assert not C.sddl_rapporti_sicuro(sddl, SID)


def test_un_sid_strano_non_entra_in_una_dacl():
    for sid in ("BU", "S-1-1-0", "S-1-5-21-1-2-3-1001)(A;;FA;;;WD", ""):
        with pytest.raises(ErroreAc):
            C.sddl_rapporti(sid)


def test_da_elevati_la_cartella_si_crea_con_la_dacl_dentro_e_livelli_controllati():
    api = ApiFinta()
    cartella = C.cartella_rapporti(api, crea=True)
    assert cartella == Path("C:/ProgramData/iYokai/AC/rapporti") / SID
    assert (cartella, C.sddl_rapporti(SID)) in api.creazioni
    assert api.cartelle[Path("C:/ProgramData/iYokai/AC/rapporti")] == C.SDDL_SICURO


def test_una_cartella_dei_rapporti_gia_li_ma_con_permessi_larghi_ferma_tutto():
    larga = f"O:BAD:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;FA;;;{SID})"
    api = ApiFinta({Path("C:/ProgramData/iYokai"): C.SDDL_SICURO, Path("C:/ProgramData/iYokai/AC"): C.SDDL_SICURO,
                    Path("C:/ProgramData/iYokai/AC/rapporti"): C.SDDL_SICURO, Path("C:/ProgramData/iYokai/AC/rapporti") / SID: larga})
    with pytest.raises(ErroreAc):
        C.cartella_rapporti(api, crea=True)


def test_da_utente_normale_si_legge_la_cartella_senza_crearla_e_senza_toccare_i_livelli_sopra():
    giusta = Path("C:/ProgramData/iYokai/AC/rapporti") / SID
    api = ApiFinta({giusta: C.sddl_rapporti(SID)})
    assert C.cartella_rapporti(api, crea=False) == giusta and api.creazioni == []
    with pytest.raises(KeyError):   # non c'e': nessuna creazione da utente normale (la lettura dei permessi fallisce)
        C.cartella_rapporti(ApiFinta(), crea=False)


def test_la_cartella_di_un_altro_utente_non_vale():
    api = ApiFinta({Path("C:/ProgramData/iYokai/AC/rapporti") / SID: C.sddl_rapporti(ALTRO)})
    with pytest.raises(ErroreAc):
        C.cartella_rapporti(api, crea=False)


def test_il_programma_normale_legge_rimanda_e_cancella_il_rapporto_scritto_dall_elevato(tmp_path):
    scritto = Archivio(cartella=lambda: tmp_path)
    scritto.salva(7, "rapporto firmato\n")
    normale = Archivio(cartella=lambda: tmp_path)   # un altro avvio: niente memoria
    assert normale.pendenti() == {7: "rapporto firmato\n"}
    normale.togli(7)
    assert not (tmp_path / "7.rapporto").exists() and normale.pendenti() == {}


def test_la_lettura_rifiuta_collegamenti_file_enormi_e_nomi_strani(tmp_path):
    (tmp_path / "bersaglio.txt").write_text("segreto", encoding="utf-8")
    try:
        (tmp_path / "8.rapporto").symlink_to(tmp_path / "bersaglio.txt")
    except OSError:
        pytest.skip("collegamenti non permessi")
    (tmp_path / "9.rapporto").write_bytes(b"x" * (MAX_RAPPORTO_INVIO + 1))
    (tmp_path / "strano.rapporto").write_text("x", encoding="utf-8")
    assert Archivio(cartella=lambda: tmp_path).pendenti() == {}


def test_da_elevati_si_leggono_solo_le_cartelle_sicure_mai_quella_dell_utente(monkeypatch):
    from desktop.iyokai_desktop import tornei_elevazione, tornei_rapporti as R

    monkeypatch.setattr(R.sys, "platform", "win32")
    monkeypatch.setattr(tornei_elevazione, "e_amministratore", lambda *a, **k: True)
    chiamate = []
    monkeypatch.setattr(C, "cartella_rapporti", lambda api=None, sid_utente=None, crea=False: chiamate.append(crea) or Path("sicura"))
    monkeypatch.setattr(R, "_vecchia_cartella", lambda: pytest.fail("da elevati non si legge la cartella dell'utente"))
    assert R.cartelle_di_lettura() == [Path("sicura")] and chiamate == [True]
    assert R.cartella_predefinita() == Path("sicura")
