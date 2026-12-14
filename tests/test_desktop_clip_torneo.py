"""
tests/test_desktop_clip_torneo.py
=================================
Le clip in modalità torneo (D200): da elevati stanno in `%ProgramData%\\iYokai\\AC\\clip\\<SID>` (l'utente legge e cancella, non scrive); il programma
normale le vede nella galleria, le condivide in sola lettura e, se la persona vuole, le sposta nella sua cartella (lettura senza seguire collegamenti).
"""

import json
from pathlib import Path

import pytest

from desktop.iyokai_desktop import cartella_sicura as C
from desktop.iyokai_desktop import libreria, tornei_elevazione
from desktop.iyokai_desktop.clip import ErroreClip
from desktop.iyokai_desktop.impostazioni import Impostazioni
from desktop.iyokai_desktop.libreria import Programma
from tests.test_desktop_rapporti_tardivi import ApiFinta, SID


def test_la_cartella_delle_clip_ha_la_stessa_dacl_dei_rapporti_e_un_suo_nome():
    api = ApiFinta()
    cartella = C.cartella_clip(api, crea=True)
    assert cartella == Path("C:/ProgramData/iYokai/AC/clip") / SID
    assert (cartella, C.sddl_rapporti(SID)) in api.creazioni and "0x130089" in api.cartelle[cartella]
    assert C.cartella_clip(api, crea=False) == cartella


def test_la_cartella_delle_clip_con_permessi_di_scrittura_per_l_utente_si_rifiuta():
    larga = f"O:BAD:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;FA;;;{SID})"
    api = ApiFinta({Path("C:/ProgramData/iYokai/AC/clip") / SID: larga})
    with pytest.raises(Exception):
        C.cartella_clip(api, crea=False)


@pytest.fixture
def mondo(tmp_path, monkeypatch):
    sicura = tmp_path / "sicura"
    (sicura / "salvate" / "Gioco").mkdir(parents=True)
    clip_torneo = sicura / "salvate" / "Gioco" / "partita.mp4"
    clip_torneo.write_bytes(b"video" * 100)
    clip_torneo.with_suffix(".jpg").write_bytes(b"jpg")
    clip_torneo.with_suffix(".json").write_text(json.dumps({"titolo": "Finale", "gioco": "Gioco", "durata": 12, "creata": "2026-12-20T20:00:00"}), encoding="utf-8")
    monkeypatch.setattr(libreria.cartella_sicura, "cartella_clip", lambda api=None, sid_utente=None, crea=False: sicura)
    monkeypatch.setattr(tornei_elevazione, "e_amministratore", lambda *a, **k: False)
    imp = Impostazioni(tmp_path / "utente", None)
    imp._e_elevato = lambda: False
    imp.imposta_clip(cartella=str(tmp_path / "mie"))
    return Programma(imp, servizio_di=lambda b, c: None), clip_torneo, tmp_path


def test_il_programma_normale_vede_le_clip_del_torneo_nella_galleria(mondo):
    p, clip_torneo, _ = mondo
    elenco = p.clip_elenco()
    assert [(c["titolo"], c.get("da_torneo")) for c in elenco] == [("Finale", True)]


def test_la_clip_del_torneo_si_sposta_nelle_clip_della_persona_e_sparisce_dal_torneo(mondo):
    p, clip_torneo, tmp = mondo
    nuova = p.clip_sposta_da_torneo(str(clip_torneo))
    assert Path(nuova["percorso"]).read_bytes() == b"video" * 100 and Path(nuova["percorso"]).is_relative_to(tmp / "mie")
    assert nuova["titolo"] == "Finale" and nuova["miniatura"]
    assert not clip_torneo.exists() and not clip_torneo.with_suffix(".json").exists() and not clip_torneo.with_suffix(".jpg").exists()
    assert [c.get("da_torneo") for c in p.clip_elenco()] == [None]


def test_una_clip_fuori_dalla_cartella_del_torneo_non_si_sposta(mondo):
    p, _, tmp = mondo
    altra = tmp / "mie" / "G" / "x.mp4"
    altra.parent.mkdir(parents=True)
    altra.write_bytes(b"x")
    with pytest.raises(ErroreClip) as e:
        p.clip_sposta_da_torneo(str(altra))
    assert e.value.codice == "file_fuori_dalla_cartella"


def test_un_collegamento_nella_cartella_del_torneo_non_si_segue(mondo):
    p, clip_torneo, tmp = mondo
    segreto = tmp / "segreto.mp4"
    segreto.write_bytes(b"segreto")
    finta = clip_torneo.with_name("finta.mp4")
    try:
        finta.symlink_to(segreto)
    except OSError:
        pytest.skip("collegamenti non permessi")
    with pytest.raises((OSError, ErroreClip)):   # il collegamento punta fuori dalla cartella: nessuna delle due strade lo segue
        p.clip_sposta_da_torneo(str(finta))
    assert not list((tmp / "mie").rglob("*.mp4"))   # niente copia parziale


def test_lo_spostamento_lo_fa_solo_il_programma_non_elevato(mondo, monkeypatch):
    p, clip_torneo, _ = mondo
    monkeypatch.setattr(tornei_elevazione, "e_amministratore", lambda *a, **k: True)
    with pytest.raises(ErroreClip) as e:
        p.clip_sposta_da_torneo(str(clip_torneo))
    assert e.value.codice == "non_da_elevati"


def test_si_puo_cancellare_una_clip_del_torneo(mondo):
    p, clip_torneo, _ = mondo
    p.clip_elimina(str(clip_torneo))
    assert not clip_torneo.exists() and p.clip_elenco() == []
