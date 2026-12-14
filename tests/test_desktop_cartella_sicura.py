"""
tests/test_desktop_cartella_sicura.py
=====================================
Il programma elevato lavora solo in cartelle che l'utente non può scrivere (D197): DACL solo SYSTEM e Administrators, livelli sopra
controllati, mai il %TEMP%; PowerShell dal System32 vero; ffmpeg solo come copia controllata contro il manifesto firmato.
"""

import base64
import hashlib
import json
import re
from pathlib import Path

import pytest

from desktop.iyokai_desktop import cartella_sicura as C
from desktop.iyokai_desktop import integrita
from desktop.iyokai_desktop.ac_avvio import ErroreAc
from desktop.iyokai_desktop.clip import ErroreClip

PACCHETTO = Path(__file__).resolve().parent.parent / "desktop" / "iyokai_desktop"
BUONO = C.SDDL_SICURO


@pytest.mark.parametrize("sddl", [
    BUONO, "O:SYD:PAI(A;OICI;FA;;;BA)(A;OICI;FA;;;SY)", "O:BAD:P(A;OICI;FA;;;S-1-5-18)(A;OICI;FA;;;S-1-5-32-544)",
])
def test_la_dacl_giusta_passa(sddl):
    assert C.sddl_sicuro(sddl)


@pytest.mark.parametrize("sddl", [
    "O:BAD:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x1200a9;;;BU)",       # Users in lettura/esecuzione
    "O:BAD:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;FA;;;AU)",             # Authenticated Users
    "O:BAD:PAI(A;OICI;FA;;;WD)",                                              # Everyone
    "O:BAD:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;S-1-5-21-1-2-3-1001)",            # un utente vero
    "O:S-1-5-21-1-2-3-1001D:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)",            # proprietario l'utente (cartella creata da lui)
    "O:BAD:AI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)",                               # DACL non protetta: eredita dall'alto
    "O:BAD:PAI(D;OICI;FA;;;BU)(A;OICI;FA;;;SY)",                              # ACE di rifiuto
    "O:BAD:PAI(A;OICI;GR;;;SY)", "O:BAD:PAI", "O:BAD:P", "", None, "x" * 3000,
])
def test_ogni_altra_dacl_si_rifiuta(sddl):
    assert not C.sddl_sicuro(sddl)


class ApiFinta:
    """Un disco finto: cartella -> SDDL. `crea` fallisce se esiste già come `CreateDirectory`."""

    def __init__(self, preesistenti=None):
        self.cartelle = dict(preesistenti or {})
        self.creazioni = []

    def programdata(self):
        return Path("C:/ProgramData")

    def system32(self):
        return Path("C:/Windows/System32")

    def crea(self, percorso, sddl):
        if percorso in self.cartelle:
            raise FileExistsError(str(percorso))
        self.cartelle[percorso] = sddl
        self.creazioni.append((percorso, sddl))

    def leggi_sddl(self, percorso):
        return self.cartelle[percorso]


def test_la_cartella_di_lavoro_e_nuova_casuale_e_con_la_dacl_dentro_dalla_nascita():
    api = ApiFinta()
    a, b = C.crea_cartella_di_lavoro("pacchetto", api), C.crea_cartella_di_lavoro("pacchetto", api)
    assert a != b and re.fullmatch(r"[0-9a-f]{32}", a.name)
    assert a.parent == Path("C:/ProgramData/iYokai/AC/pacchetto")
    assert all(sddl == BUONO for _, sddl in api.creazioni)  # ogni livello creato con la DACL già dentro
    assert [p.name for p, _ in api.creazioni[:3]] == ["iYokai", "AC", "pacchetto"]


def test_un_livello_gia_esistente_e_di_altri_blocca_tutto():
    for livello in (Path("C:/ProgramData/iYokai"), Path("C:/ProgramData/iYokai/AC"), Path("C:/ProgramData/iYokai/AC/pacchetto")):
        api = ApiFinta({Path("C:/ProgramData/iYokai"): BUONO, Path("C:/ProgramData/iYokai/AC"): BUONO, Path("C:/ProgramData/iYokai/AC/pacchetto"): BUONO})
        api.cartelle[livello] = "O:S-1-5-21-1-2-3-1001D:AI(A;OICI;FA;;;BU)"  # piazzata prima da un programma dell'utente
        with pytest.raises(ErroreAc) as e:
            C.crea_cartella_di_lavoro("pacchetto", api)
        assert e.value.codice == "cartella_non_sicura"
        assert not any(p.name not in ("iYokai", "AC", "pacchetto") for p in api.cartelle)  # niente creato lì dentro


def test_se_la_dacl_creata_non_torna_ci_si_ferma():
    api = ApiFinta()
    originale = api.leggi_sddl
    api.leggi_sddl = lambda p: "O:BAD:AI(A;OICI;FA;;;BU)" if len(p.parts) > 5 else originale(p)  # la cartella casuale ha la DACL sbagliata
    with pytest.raises(ErroreAc):
        C.crea_cartella_di_lavoro("pacchetto", api)


def test_il_nome_della_cartella_non_diventa_un_percorso():
    for storto in ("../x", "a/b", "", "Pacchetto", "a" * 30):
        with pytest.raises(ErroreAc):
            C.crea_cartella_di_lavoro(storto, ApiFinta())


def test_powershell_viene_dal_system32_che_dice_windows():
    assert C.percorso_powershell(ApiFinta()).replace("\\", "/") == "C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"


def test_niente_temp_dell_utente_nel_percorso_elevato():
    for nome in ("tornei_pacchetto.py", "tornei_sessione.py", "cartella_sicura.py"):
        testo = (PACCHETTO / nome).read_text(encoding="utf-8")
        assert "gettempdir" not in testo and "mkdtemp" not in testo and "TemporaryDirectory" not in testo, nome
    tornei = (PACCHETTO / "tornei.py").read_text(encoding="utf-8")
    assert "gettempdir" not in tornei and "tempfile" not in tornei
    pacchetto = (PACCHETTO / "tornei_pacchetto.py").read_text(encoding="utf-8")
    assert '"powershell.exe"' not in pacchetto and "percorso_powershell()" in pacchetto  # mai il nome nudo


def test_ogni_powershell_del_programma_ha_il_percorso_assoluto():
    for p in PACCHETTO.rglob("*.py"):
        assert not re.search(r'\[\s*"powershell(\.exe)?"', p.read_text(encoding="utf-8")) or p.name == "cartella_sicura.py", p.name


# ---------------------------------------------------------------- ffmpeg per il programma elevato
def _installazione(tmp_path, contenuto=b"ffmpeg vero", registrato=None):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from desktop.iyokai_desktop.aggiornamenti import build_dei_file, canonico

    privata = Ed25519PrivateKey.generate()
    chiave = base64.b64encode(privata.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode()
    inst = tmp_path / "inst"
    (inst / "ffmpeg").mkdir(parents=True)
    (inst / "ffmpeg" / "ffmpeg.exe").write_bytes(contenuto)
    installati = {"ffmpeg/ffmpeg.exe": registrato or hashlib.sha256(b"ffmpeg vero").hexdigest()}
    dati = {"versione": integrita.VERSIONE, "build": build_dei_file(installati), "installati": installati}
    (inst / integrita.NOME_INTEGRITA).write_text(json.dumps(dati))
    (inst / integrita.NOME_FIRMA).write_text(base64.b64encode(privata.sign(canonico(dati))).decode())
    return inst, chiave


def test_ffmpeg_da_elevati_e_la_copia_controllata(tmp_path):
    inst, chiave = _installazione(tmp_path)
    sicura = tmp_path / "sicura"
    sicura.mkdir()
    copia = integrita.ffmpeg_per_elevati(inst, sicura, chiave, True)
    assert Path(copia).parent == sicura and Path(copia).read_bytes() == b"ffmpeg vero"


def test_ffmpeg_cambiato_nella_cartella_dell_utente_non_si_lancia(tmp_path):
    inst, chiave = _installazione(tmp_path, contenuto=b"ffmpeg del cheat")
    sicura = tmp_path / "sicura"
    sicura.mkdir()
    with pytest.raises(ErroreClip) as e:
        integrita.ffmpeg_per_elevati(inst, sicura, chiave, True)
    assert e.value.codice == "ffmpeg_non_fidato" and not (sicura / "ffmpeg.exe").exists()


def test_ffmpeg_senza_firma_valida_o_senza_voce_non_si_lancia(tmp_path):
    inst, chiave = _installazione(tmp_path)
    (inst / integrita.NOME_FIRMA).write_text(base64.b64encode(b"x" * 64).decode())
    with pytest.raises(ErroreClip):
        integrita.ffmpeg_per_elevati(inst, tmp_path, chiave, True)
    inst2, chiave2 = _installazione(tmp_path / "due")
    (inst2 / "ffmpeg" / "ffmpeg.exe").unlink()
    with pytest.raises(ErroreClip):
        integrita.ffmpeg_per_elevati(inst2, tmp_path, chiave2, True)
    assert integrita.ffmpeg_per_elevati(inst, tmp_path, chiave, False) is None  # sviluppo: si usa quello solito
    with pytest.raises(ErroreClip) as e:  # costruito ma senza chiave dei rilasci: mai il PATH da elevati
        integrita.ffmpeg_per_elevati(inst, tmp_path, "", True)
    assert e.value.codice == "ffmpeg_non_fidato"


def test_da_elevati_l_aggiornamento_automatico_non_parte():
    testo = (PACCHETTO / "libreria.py").read_text(encoding="utf-8")
    corpo = testo.split("def installa_aggiornamento")[1].split("def servizio")[0]
    assert corpo.index("e_amministratore()") < corpo.index("avvia_installatore")
    assert "ffmpeg_per_elevati" in testo
