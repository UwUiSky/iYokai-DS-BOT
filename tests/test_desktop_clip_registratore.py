"""
tests/test_desktop_clip_registratore.py
=======================================
Blocco CL1 (#108): il registratore (processi finti), la galleria locale, strumenti con ffmpeg vero e il riconoscimento del
gioco dal processo in primo piano (solo il nome, Windows finto). La cattura vera non gira qui: `DSK-CLIP` in VERIFICA_LIVE.
"""

import inspect
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

import pytest

from desktop.iyokai_desktop import clip, clip_windows
from desktop.iyokai_desktop.clip import ErroreClip
from desktop.iyokai_desktop.clip_galleria import Galleria
from desktop.iyokai_desktop.clip_registratore import Registratore, Strumenti, trova_ffmpeg


class Processo:
    def __init__(self):
        self.vivo, self.terminato = True, False

    def poll(self):
        return None if self.vivo else 0

    def terminate(self):
        self.terminato, self.vivo = True, False

    def wait(self, timeout=None):
        return 0

    def kill(self):
        self.vivo = False


class Rete:
    def __init__(self, codice=0):
        self.comandi, self.codice = [], codice
        self.lanciati = []

    def lancia(self, comando, registro):
        self.lanciati.append(comando)
        self.processo = Processo()
        return self.processo

    def esegui(self, comando, attesa=0):
        self.comandi.append(comando)
        if "concat" in comando:  # finge l'unione: scrive il file di uscita
            Path(comando[-1]).write_bytes(b"x")
        return self.codice, "errore finto"


def _reg(tmp_path, rete, win=True):
    return Registratore(tmp_path / "buf", "ffmpeg", esegui=rete.esegui, lancia=rete.lancia, e_win=win)


def _segmenti(cartella, n):
    cartella.mkdir(parents=True, exist_ok=True)
    for i in range(n):
        (cartella / f"seg_{i:06d}.ts").write_bytes(b"s")


def test_fuori_da_windows_la_cattura_non_parte(tmp_path):
    r = Rete()
    with pytest.raises(ErroreClip) as e:
        _reg(tmp_path, r, win=False).avvia(60, "libx264", 60)
    assert e.value.codice == "solo_windows" and not r.lanciati


def test_avvia_controlla_durata_e_fps_e_non_parte_due_volte(tmp_path):
    r = Rete()
    reg = _reg(tmp_path, r)
    for durata, fps in ((45, 60), (60, 144)):
        with pytest.raises(ErroreClip) as e:
            reg.avvia(durata, "libx264", fps)
        assert e.value.codice == "durata_non_valida"
    reg.avvia(60, "libx264", 60, audio_pc="Stereo Mix")
    assert reg.attivo() and len(r.lanciati) == 1 and "audio=Stereo Mix" in r.lanciati[0]
    with pytest.raises(ErroreClip) as e:
        reg.avvia(60, "libx264", 60)
    assert e.value.codice == "gia_attivo"


def test_salva_unisce_gli_ultimi_secondi_senza_fermare(tmp_path):
    r = Rete()
    reg = _reg(tmp_path, r)
    reg.avvia(60, "libx264", 60)
    _segmenti(tmp_path / "buf", 40)
    esito = reg.salva(30, tmp_path / "g" / "c.mp4")
    assert esito["durata"] == 30 and reg.attivo() and (tmp_path / "g" / "c.mp4").exists()
    assert not list((tmp_path / "buf").glob("unisci_*"))  # la lista temporanea non resta


def test_salva_con_buffer_non_attivo_o_vuoto(tmp_path):
    reg = _reg(tmp_path, Rete())
    with pytest.raises(ErroreClip) as e:
        reg.salva(30, tmp_path / "c.mp4")
    assert e.value.codice == "non_attivo"
    reg.avvia(60, "libx264", 60)
    _segmenti(tmp_path / "buf", 1)
    with pytest.raises(ErroreClip) as e:
        reg.salva(30, tmp_path / "c.mp4")
    assert e.value.codice == "buffer_vuoto"


def test_unione_fallita_non_lascia_un_file_a_meta(tmp_path):
    r = Rete(codice=1)
    reg = _reg(tmp_path, r)
    reg.avvia(30, "libx264", 30)
    _segmenti(tmp_path / "buf", 10)
    with pytest.raises(ErroreClip) as e:
        reg.salva(30, tmp_path / "c.mp4")
    assert e.value.codice == "codifica_fallita" and not (tmp_path / "c.mp4").exists()


def test_ruota_toglie_i_vecchi_e_ferma_svuota(tmp_path):
    reg = _reg(tmp_path, Rete())
    reg.avvia(30, "libx264", 30)
    _segmenti(tmp_path / "buf", 40)
    assert reg.ruota() == 40 - (15 + 3) and len(list((tmp_path / "buf").glob("seg_*"))) == 18
    reg.ferma()
    assert not reg.attivo() and not (tmp_path / "buf").exists()


def test_ffmpeg_mancante_e_trovato(tmp_path):
    with pytest.raises(ErroreClip) as e:
        trova_ffmpeg([tmp_path])
    assert e.value.codice == "ffmpeg_mancante"
    (tmp_path / "ffmpeg").mkdir()
    (tmp_path / "ffmpeg" / "ffmpeg").write_bytes(b"")
    assert trova_ffmpeg([tmp_path]).endswith("ffmpeg")


def test_ffmpeg_del_path_non_si_usa_mai(tmp_path, monkeypatch):
    # SC3-8: anche se nel PATH c'è un ffmpeg, il Desktop usa solo quello accanto al programma.
    import shutil

    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "ffmpeg").write_bytes(b"")
    (bin_ / "ffmpeg").chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_))
    assert shutil.which("ffmpeg")
    with pytest.raises(ErroreClip) as e:
        trova_ffmpeg([tmp_path / "programma"])
    assert e.value.codice == "ffmpeg_mancante"
    assert "shutil.which" not in inspect.getsource(trova_ffmpeg)


# ---- galleria
def test_galleria_cartella_per_gioco_titolo_e_cancellazione(tmp_path):
    g = Galleria(tmp_path)
    p = g.percorso_nuovo("Game.exe", "Ace", datetime(2026, 12, 6, 20, 0, 0))
    assert p.parent.name == "Game" and p.name.endswith("_Ace.mp4")
    p.write_bytes(b"v")
    g.scrivi(p, titolo="Ace finale", gioco="Game", durata=30.0)
    d = g.leggi(p)
    assert (d["titolo"], d["gioco"], d["durata"]) == ("Ace finale", "Game", 30.0)
    assert g.elenco()[0]["percorso"] == str(p.resolve())
    g.elimina(p)
    assert g.elenco() == [] and not p.exists()


def test_galleria_non_esce_dalla_cartella(tmp_path):
    g = Galleria(tmp_path / "clip")
    (tmp_path / "clip").mkdir()
    fuori = tmp_path / "fuori.mp4"
    fuori.write_bytes(b"x")
    for azione in (g.leggi, g.elimina):
        with pytest.raises(ErroreClip) as e:
            azione(fuori)
        assert e.value.codice == "file_fuori_dalla_cartella"
    assert fuori.exists()
    with pytest.raises(ErroreClip):
        g.leggi(tmp_path / "clip" / ".." / "fuori.mp4")


def test_galleria_titolo_non_valido(tmp_path):
    g = Galleria(tmp_path)
    p = g.percorso_nuovo(None, None, datetime.now())
    p.write_bytes(b"v")
    for brutto in ("", "   ", "x" * 101):
        with pytest.raises(ErroreClip) as e:
            g.scrivi(p, titolo=brutto)
        assert e.value.codice == "titolo_non_valido"


# ---- gioco in primo piano
class ApiFinta:
    def __init__(self, hwnd=77, percorso="C:\\Giochi\\Gioco.exe"):
        self.hwnd, self.percorso = hwnd, percorso
        self.chiamate = []

    def finestra(self):
        return self.hwnd

    def processo_della_finestra(self, hwnd):
        self.chiamate.append(hwnd)
        return 4242

    def nome_del_processo(self, pid):
        return self.percorso


def test_gioco_in_primo_piano_solo_il_nome_del_file():
    assert clip_windows.processo_in_primo_piano(ApiFinta(), e_win=True) == "Gioco.exe"
    assert clip_windows.processo_in_primo_piano(ApiFinta(hwnd=0), e_win=True) is None
    assert clip_windows.processo_in_primo_piano(ApiFinta(percorso=None), e_win=True) is None
    assert clip_windows.finestra_in_primo_piano(ApiFinta(), e_win=True) == 77


def test_fuori_da_windows_nessun_gioco():
    api = ApiFinta()
    assert clip_windows.processo_in_primo_piano(api, e_win=False) is None and not api.chiamate


# ---- strumenti con ffmpeg vero
@pytest.fixture(scope="module")
def video(tmp_path_factory):
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg non c'è")
    p = tmp_path_factory.mktemp("v") / "p.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=640x360:rate=30:duration=6",
                    "-f", "lavfi", "-i", "sine=duration=6", "-c:v", "libx264", "-g", "30", "-c:a", "aac", str(p)], check=True)
    return p


def test_strumenti_vero_info_taglio_miniatura_compressione(video, tmp_path):
    s = Strumenti("ffmpeg")
    assert "libx264" in s.codificatori()
    info = s.info(video)
    assert info["altezza"] == 360 and info["tracce_audio"] == 1
    s.taglia(video, tmp_path / "t.mp4", 1, 4)
    assert 2 < s.info(tmp_path / "t.mp4")["durata"] < 4.5
    s.miniatura(video, tmp_path / "m.jpg", 1)
    assert (tmp_path / "m.jpg").stat().st_size > 0
    d = clip.Decisione("comprimi", kbps_video=300, altezza=240, fps=15)
    dim = s.comprimi(video, tmp_path / "c.mp4", d, "libx264", info, tmp_path)
    assert dim == (tmp_path / "c.mp4").stat().st_size and s.info(tmp_path / "c.mp4")["altezza"] == 240
    assert not list(tmp_path.glob("passaggio*"))
    with pytest.raises(ErroreClip) as e:
        s.taglia(video, tmp_path / "x.mp4", 5, 50)
    assert e.value.codice == "taglio_non_valido"
    with pytest.raises(ErroreClip) as e:
        s.info(tmp_path / "non_esiste.mp4")
    assert e.value.codice == "clip_vuota"
