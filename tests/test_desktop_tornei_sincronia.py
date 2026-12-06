"""
tests/test_desktop_tornei_sincronia.py
======================================
TM voce 5 (#108, D166): clip e registrazioni senza «scivolamento» tra audio e video. I comandi portano fotogrammi a ritmo
costante, l'ora del PC sugli ingressi audio, `aresample` che riempie i vuoti e GOP fisso; con ffmpeg vero (ingressi di prova)
la durata dell'audio è uguale a quella del video entro un fotogramma, anche se l'audio parte in ritardo.
"""

import json
import shutil
import subprocess

import pytest

from desktop.iyokai_desktop import clip

FFMPEG, FFPROBE = shutil.which("ffmpeg"), shutil.which("ffprobe")
FPS = 30


def test_il_comando_porta_le_correzioni_di_sincronia():
    c = clip.comando_buffer("ffmpeg", "/b", "libx264", 8000, 60, audio_pc="Cuffie", microfono="Mic")
    assert c[c.index("-fps_mode:v") + 1] == "cfr" and c[c.index("-r") + 1] == "60"
    assert c.count("-use_wallclock_as_timestamps") == 2  # su tutti e due gli ingressi audio, prima di `-i`
    for i, v in enumerate(c):
        if v == "-use_wallclock_as_timestamps":
            assert c[i + 1] == "1" and "dshow" in c[i + 2:i + 7]
    assert c[c.index("-af") + 1] == "aresample=async=1:first_pts=0"
    assert c[c.index("-g") + 1] == "60" and c[c.index("-keyint_min") + 1] == "60" and c[c.index("-sc_threshold") + 1] == "0"


def test_senza_audio_niente_filtro_audio_e_i_gop_restano_fissi_anche_per_l_hardware():
    c = clip.comando_buffer("ffmpeg", "/b", "h264_nvenc", 8000, 30)
    assert "-af" not in c and "-use_wallclock_as_timestamps" not in c
    assert c[c.index("-keyint_min") + 1] == "30" and "-sc_threshold" not in c


def _fotogrammi(percorso) -> dict:
    r = subprocess.run([FFPROBE, "-v", "error", "-count_frames", "-show_entries", "stream=codec_type,nb_read_frames", "-of", "json", str(percorso)], capture_output=True, text=True, check=True)
    return {s["codec_type"]: int(s["nb_read_frames"]) for s in json.loads(r.stdout)["streams"]}


@pytest.mark.skipif(not (FFMPEG and FFPROBE), reason="serve ffmpeg")
def test_durata_audio_uguale_a_quella_del_video_entro_un_fotogramma(tmp_path):
    cartella = tmp_path / "seg"
    cartella.mkdir()
    comando = clip.comando_a_segmenti(
        FFMPEG, str(cartella), "libx264", 1500, FPS, segmento=2, prefisso="pezzo", altezza=144,
        ingresso_video=["-f", "lavfi", "-i", f"testsrc2=size=320x180:rate={FPS}:duration=6"],
        ingressi_audio=[["-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=6,asetpts=PTS+0.4/TB"]],  # l'audio parte 0,4 s dopo
    )
    comando[comando.index("-loglevel") + 1] = "error"
    assert subprocess.run(comando, capture_output=True, timeout=120).returncode == 0
    pezzi = sorted(cartella.glob("pezzo_*.ts"))
    assert len(pezzi) >= 3
    unito = tmp_path / "tutto.mkv"
    sorgente = "concat:" + "|".join(str(p) for p in pezzi)
    assert subprocess.run([FFMPEG, "-loglevel", "error", "-y", "-i", sorgente, "-c", "copy", str(unito)], capture_output=True, timeout=60).returncode == 0
    n = _fotogrammi(unito)
    video, audio = n["video"] / FPS, n["audio"] * 1024 / 48000  # fotogrammi video a 30 al secondo, pacchetti AAC da 1024 campioni
    assert abs(video - 6.0) <= 1 / FPS
    assert abs(video - audio) <= 1 / FPS + 1024 / 48000, (video, audio)  # un fotogramma (più un pacchetto AAC)
