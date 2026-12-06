"""
tests/test_desktop_clip_logica.py
=================================
Blocco CL1 (#108): la logica pura delle clip di iYokai Desktop: codificatori, comandi di ffmpeg (liste, mai shell),
buffer a segmenti, taglio, bitrate e decisione oltre i 100 MB, nomi di cartelle e file. Con ffmpeg vero (se c'è) si prova
che i comandi di taglio, miniatura e compressione funzionano davvero.
"""

import shutil
import subprocess
from datetime import datetime

import pytest

from desktop.iyokai_desktop import clip
from desktop.iyokai_desktop.clip import ErroreClip, MIB


def test_scelta_del_codificatore_hardware_prima():
    tutti = {"libx264", "h264_nvenc", "h264_amf", "h264_qsv"}
    assert clip.scegli_codificatore(tutti) == "h264_nvenc"
    assert clip.scegli_codificatore(tutti - {"h264_nvenc"}) == "h264_amf"
    assert clip.scegli_codificatore({"libx264", "h264_qsv"}) == "h264_qsv"
    assert clip.scegli_codificatore({"libx264"}) == "libx264"
    assert clip.scegli_codificatore(set()) == "libx264"


def test_scelta_precisa_e_codificatore_scartato():
    tutti = {"libx264", "h264_nvenc", "h264_amf"}
    assert clip.scegli_codificatore(tutti, "h264_amf") == "h264_amf"
    assert clip.scegli_codificatore(tutti, "h264_qsv") == "h264_nvenc"  # non c'è: ripiego
    assert clip.scegli_codificatore(tutti, "auto", {"h264_nvenc", "h264_amf"}) == "libx264"


def test_codificatori_dal_testo_di_ffmpeg():
    testo = " V....D libx264              libx264 H.264\n V....D h264_nvenc  NVIDIA NVENC\n A....D aac AAC\n V....D mpeg4 MPEG-4\n"
    assert clip.codificatori_dal_testo(testo) == {"libx264", "h264_nvenc"}


@pytest.mark.parametrize("cod", clip.CODIFICATORI)
def test_argomenti_video_hanno_codec_bitrate_e_gop(cod):
    a = clip.argomenti_video(cod, 8000, 60)
    assert a[a.index("-c:v") + 1] == cod and "8000k" in a and a[a.index("-g") + 1] == "60"


def test_dispositivi_audio_dal_testo_dshow():
    testo = '[dshow] "Integrated Camera" (video)\n[dshow] "Microfono (USB)" (audio)\n[dshow]   Alternative name "@x"\n[dshow] "Stereo Mix" (audio)\n'
    assert clip.dispositivi_audio_dal_testo(testo) == ["Microfono (USB)", "Stereo Mix"]
    with pytest.raises(ErroreClip):
        clip.dispositivo_valido('a"b')
    with pytest.raises(ErroreClip):
        clip.dispositivo_valido("")


def test_comando_buffer_tracce_separate_e_nessuna_shell():
    c = clip.comando_buffer("ffmpeg", "/tmp/b", "libx264", 12000, 60, audio_pc="Stereo Mix", microfono="Mic; rm -rf /")
    assert isinstance(c, list) and all(isinstance(x, str) for x in c)
    assert "audio=Stereo Mix" in c and "audio=Mic; rm -rf /" in c  # un solo argomento: nessuna shell lo interpreta
    assert c.count("-map") == 3 and "title=PC" in c and "title=Microfono" in c
    assert c[-1] == "/tmp/b/seg_%06d.ts" and "segment" in c
    assert any(x.startswith("ddagrab=output_idx=0:framerate=60") for x in c)


def test_comando_buffer_senza_audio_e_con_finestra():
    c = clip.comando_buffer("ffmpeg", "/tmp/b", "h264_nvenc", 12000, 30, fonte="finestra", finestra=1234)
    assert "-c:a" not in c and c.count("-map") == 1
    assert any(x.startswith("gfxcapture=hwnd=1234") for x in c)


def test_segmenti_da_unire_salta_l_ultimo_e_prende_gli_ultimi():
    nomi = [f"seg_{i:06d}.ts" for i in range(40)] + ["altro.txt"]
    scelti = clip.segmenti_da_unire(nomi, 30)
    assert len(scelti) == 15 and scelti[-1] == "seg_000038.ts" and scelti == sorted(scelti)
    assert clip.segmenti_da_unire(["seg_000000.ts"], 30) == []
    assert clip.segmenti_da_unire(["seg_000000.ts", "seg_000001.ts"], 30) == ["seg_000000.ts"]


def test_segmenti_da_cancellare_tiene_la_durata_massima():
    nomi = [f"seg_{i:06d}.ts" for i in range(100)]
    vecchi = clip.segmenti_da_cancellare(nomi, 120)  # 60 + 3 da tenere
    assert vecchi == nomi[:37]
    assert clip.segmenti_da_cancellare(nomi[:50], 120) == []


def test_lista_concatenazione_protegge_gli_apici():
    t = clip.testo_lista_concatenazione(["C:\\b\\seg_000001.ts", "/x/it's.ts"])
    assert "file 'C:/b/seg_000001.ts'" in t and "it'\\''s" in t


def test_taglio_valido():
    assert clip.taglio_valido(2, 10, 30) == (2.0, 10.0)
    for i, f in ((-1, 5), (5, 5), (5, 5.5), (0, 40), (9, 3)):
        with pytest.raises(ErroreClip) as e:
            clip.taglio_valido(i, f, 30)
        assert e.value.codice == "taglio_non_valido"


def test_info_dal_testo():
    testo = ("  Duration: 00:01:05.50, start: 0.0, bitrate: 9000 kb/s\n"
             "  Stream #0:0: Video: h264 (High), yuv420p, 1920x1080 [SAR 1:1], 60 fps, 60 tbr\n"
             "  Stream #0:1: Audio: aac, 48000 Hz, stereo\n  Stream #0:2: Audio: aac, 48000 Hz, mono\n")
    i = clip.info_dal_testo(testo)
    assert (i["durata"], i["altezza"], i["fps"], i["tracce_audio"]) == (65.5, 1080, 60.0, 2)
    assert clip.info_dal_testo("niente")["durata"] == 0.0


def test_kbps_disponibili():
    assert clip.kbps_disponibili(60, 1) == int(94 * MIB * 8 / 1000 / 60 * 0.97 - 128)
    assert clip.kbps_disponibili(0, 1) == 0


def test_clip_piccola_parte_com_e():
    assert clip.decidi(50 * MIB, 60, 1080, 60).azione == "invia"
    assert clip.decidi(99 * MIB, 60, 1080, 60).azione == "invia"


def test_clip_grossa_si_comprime_al_gradino_piu_alto_che_sta():
    d = clip.decidi(300 * MIB, 60, 1080, 60)  # 60 s: tanto spazio
    assert (d.azione, d.altezza, d.fps) == ("comprimi", 1080, 60)
    d = clip.decidi(300 * MIB, 120, 1080, 60)
    assert d.azione == "comprimi" and (d.altezza, d.fps) == (1080, 30)
    d = clip.decidi(300 * MIB, 200, 1080, 60)
    assert d.azione == "comprimi" and d.altezza == 720
    assert d.kbps_video <= clip.kbps_disponibili(200, 1)


def test_sorgente_piccola_non_si_ingrandisce():
    d = clip.decidi(150 * MIB, 60, 720, 30)
    assert d.azione == "comprimi" and d.altezza == 720 and d.fps == 30


def test_oltre_il_limite_spiega_e_propone_le_alternative():
    d = clip.decidi(900 * MIB, 900, 1080, 60)  # 15 minuti: neanche 720p30
    assert d.azione == "oltre_limite" and d.alternative == ("accorcia", "abbassa_qualita", "youtube")
    assert 0 < d.durata_massima < 900
    assert clip.decidi(900 * MIB, d.durata_massima - 5, 1080, 60).azione == "comprimi"


def test_clip_vuota():
    with pytest.raises(ErroreClip):
        clip.decidi(0, 10, 1080, 60)


def test_comandi_comprimi_x264_due_passaggi_e_hardware_uno():
    d = clip.Decisione("comprimi", kbps_video=5000, altezza=720, fps=30)
    due = clip.comandi_comprimi("ffmpeg", "in.mp4", "out.mp4", d, "libx264", 2, 1080)
    assert len(due) == 2 and "-pass" in due[0] and due[0][due[0].index("-pass") + 1] == "1" and due[1][-1] == "out.mp4"
    assert "amix=inputs=2:normalize=0" in due[1][due[1].index("-filter_complex") + 1]
    assert "scale=-2:720,fps=30" in due[1][due[1].index("-filter_complex") + 1]
    uno = clip.comandi_comprimi("ffmpeg", "in.mp4", "out.mp4", d, "h264_nvenc", 0, 720)
    assert len(uno) == 1 and "-an" in uno[0] and "scale" not in uno[0][uno[0].index("-filter_complex") + 1]


def test_secondo_tentativo_riduce_il_bitrate_e_poi_si_ferma():
    d = clip.Decisione("comprimi", kbps_video=6000, altezza=1080, fps=30)
    assert clip.prossimo_tentativo(d, 90 * MIB, 0) is None
    n = clip.prossimo_tentativo(d, 110 * MIB, 0)
    assert n and n.kbps_video < 6000
    assert clip.prossimo_tentativo(d, 110 * MIB, 2) is None
    assert clip.prossimo_tentativo(clip.Decisione("comprimi", kbps_video=1000, altezza=720, fps=30), 150 * MIB, 0) is None


def test_nome_cartella_gioco():
    assert clip.nome_cartella_gioco("Game.exe") == "Game"
    assert clip.nome_cartella_gioco("C:\\Giochi\\Elden Ring.EXE") == "Elden Ring"
    assert clip.nome_cartella_gioco("explorer.exe") == "Desktop"
    assert clip.nome_cartella_gioco("CON.exe") == "Desktop"
    assert clip.nome_cartella_gioco("../../x") == "x"
    assert clip.nome_cartella_gioco(None) == "Desktop"
    assert "/" not in clip.nome_cartella_gioco("a:b*c?.exe")


def test_nome_file_clip():
    ora = datetime(2026, 12, 6, 21, 30, 5)
    assert clip.nome_file_clip("Ace finale!", ora) == "2026-12-06_21-30-05_Ace_finale.mp4"
    assert clip.nome_file_clip("../../etc", ora).startswith("2026-12-06_21-30-05_") and "/" not in clip.nome_file_clip("../../etc", ora)
    assert clip.nome_file_clip("", ora) == "2026-12-06_21-30-05.mp4"


def test_tipo_dai_byte():
    assert clip.tipo_video_dai_byte(b"\x00\x00\x00\x18ftypmp42abcd") == "mp4"
    assert clip.tipo_video_dai_byte(b"\x1a\x45\xdf\xa3" + b"\x00" * 8) == "webm"
    assert clip.tipo_video_dai_byte(b"MZ\x90\x00" + b"\x00" * 12) is None
    assert clip.tipo_video_dai_byte(b"") is None


# ---- con ffmpeg vero
@pytest.fixture(scope="module")
def video(tmp_path_factory):
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg non c'è")
    p = tmp_path_factory.mktemp("v") / "prova.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=1280x720:rate=30:duration=6",
                    "-f", "lavfi", "-i", "sine=duration=6", "-f", "lavfi", "-i", "sine=f=800:duration=6", "-map", "0:v", "-map", "1:a", "-map", "2:a",
                    "-c:v", "libx264", "-g", "30", "-c:a", "aac", str(p)], check=True)
    return p


def _esegui(c):
    return subprocess.run(c, capture_output=True, text=True)


def test_ffmpeg_vero_info_taglio_miniatura(video, tmp_path):
    i = clip.info_dal_testo(_esegui(["ffmpeg", "-hide_banner", "-i", str(video)]).stderr)
    assert i["altezza"] == 720 and i["tracce_audio"] == 2 and 5.5 < i["durata"] < 6.5
    out = tmp_path / "t.mp4"
    assert _esegui(clip.comando_taglio("ffmpeg", str(video), str(out), 1, 4)).returncode == 0
    d = clip.info_dal_testo(_esegui(["ffmpeg", "-hide_banner", "-i", str(out)]).stderr)
    assert 2 < d["durata"] < 4.5 and d["tracce_audio"] == 2
    mini = tmp_path / "m.jpg"
    assert _esegui(clip.comando_miniatura("ffmpeg", str(video), str(mini), 2)).returncode == 0 and mini.stat().st_size > 0


@pytest.mark.parametrize("cod", ["libx264"])
def test_ffmpeg_vero_compressione_mescola_le_tracce(video, tmp_path, cod):
    d = clip.Decisione("comprimi", kbps_video=800, altezza=480, fps=15)
    out = tmp_path / "c.mp4"
    for c in clip.comandi_comprimi("ffmpeg", str(video), str(out), d, cod, 2, 720, registro=str(tmp_path / "pass")):
        r = _esegui(c)
        assert r.returncode == 0, r.stderr
    i = clip.info_dal_testo(_esegui(["ffmpeg", "-hide_banner", "-i", str(out)]).stderr)
    assert i["altezza"] == 480 and i["tracce_audio"] == 1


def test_ffmpeg_vero_unisce_i_segmenti(video, tmp_path):
    seg = tmp_path / "seg"
    seg.mkdir()
    r = _esegui(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(video), "-map", "0", "-c", "copy", "-f", "segment", "-segment_time", "2",
                 "-segment_format", "mpegts", str(seg / "seg_%06d.ts")])
    assert r.returncode == 0, r.stderr
    nomi = sorted(p.name for p in seg.iterdir())
    scelti = clip.segmenti_da_unire(nomi, 4)
    lista = tmp_path / "l.txt"
    lista.write_text(clip.testo_lista_concatenazione([str(seg / n) for n in scelti]))
    out = tmp_path / "u.mp4"
    r = _esegui(clip.comando_unisci("ffmpeg", str(lista), str(out)))
    assert r.returncode == 0, r.stderr
    assert clip.info_dal_testo(_esegui(["ffmpeg", "-hide_banner", "-i", str(out)]).stderr)["tracce_audio"] == 2
