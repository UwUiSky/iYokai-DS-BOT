"""
tests/test_desktop_clip_buffer_lungo.py
=======================================
Blocco CL3 (#108): buffer lungo su disco (fino a 15 minuti), stima dello spazio, controllo dello spazio libero, sessioni
congelate con hard link, selezioni dell'editor e taglio dei segmenti con ffmpeg vero (senza ricodifica e preciso, una parte o
più parti unite). Senza PySide6: solo logica, disco e processi.
"""

import os
import shutil
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from desktop.iyokai_desktop import clip, clip_editor
from desktop.iyokai_desktop.clip import ErroreClip
from desktop.iyokai_desktop.clip_editor import Selezione
from desktop.iyokai_desktop.clip_registratore import Registratore, Strumenti, spazio_libero_normale
from desktop.iyokai_desktop.clip_sessioni import Sessioni
from desktop.iyokai_desktop.impostazioni import CLIP_PREDEFINITE, Impostazioni, pulisci_clip

FFMPEG = shutil.which("ffmpeg")


def _codice(eccezione) -> str:
    return eccezione.value.codice


# ------------------------------------------------------------ durate, tabella dei bitrate, stima, spazio
def test_le_durate_del_buffer_arrivano_a_15_minuti_e_la_rapida_resta_breve():
    assert clip.DURATE == (30, 60, 120, 300, 600, 900) and clip.DURATE_RAPIDE == (30, 60, 120)
    assert set(clip.DURATE_RAPIDE) <= set(clip.DURATE)


def test_tabella_del_bitrate_per_qualita():
    assert clip.kbps_buffer(60, 1080) == 25000
    assert clip.kbps_buffer(30, 1080) == 15000 and clip.kbps_buffer(60, 720) == 12000 and clip.kbps_buffer(30, 720) == 8000
    assert clip.kbps_buffer(60) == 25000  # di base 1080
    assert set(clip.BITRATE_QUALITA) == {(1080, 60), (1080, 30), (720, 60), (720, 30)}
    assert all(clip.kbps_buffer(f, h) > 0 for h in (1080, 720) for f in clip.FPS_AMMESSI)


def test_la_stima_conta_video_e_ogni_traccia_audio():
    senza = clip.stima_buffer(900, 60, 0)
    con = clip.stima_buffer(900, 60, 2)
    assert 2.8 < senza["gb"] < 3.0  # 25 Mbit/s x 15 minuti, col margine del 10%
    assert con["byte"] > senza["byte"] and con["byte"] - senza["byte"] == pytest.approx(2 * clip.AUDIO_KBPS * 1000 / 8 * clip.MARGINE_STIMA * 900, rel=0.001)
    assert senza["mb_s"] == pytest.approx(3.3, abs=0.1) and senza["gb_ora"] == pytest.approx(11.5, abs=0.3)
    assert clip.stima_buffer(30, 60)["byte"] * 30 == pytest.approx(clip.stima_buffer(900, 60)["byte"], rel=0.001)


def test_serve_il_doppio_della_stima_libero():
    stima = clip.stima_buffer(900, 60, 2)["byte"]
    clip.controlla_spazio(stima * 2, stima)  # il doppio esatto basta
    with pytest.raises(ErroreClip) as e:
        clip.controlla_spazio(stima * 2 - 1, stima)
    assert _codice(e) == "spazio_insufficiente" and e.value.extra["gb"] == pytest.approx(stima * 2 / clip.GIB, abs=0.1)


@pytest.mark.parametrize("modo,schermo_intero,atteso", [
    ("auto", True, False), ("auto", False, True), ("editor", True, True), ("editor", False, True), ("segna", True, False), ("segna", False, False),
])
def test_apri_l_editor_dipende_dal_modo_e_dal_gioco(modo, schermo_intero, atteso):
    assert clip.apri_editor(modo, schermo_intero) is atteso


def test_pulizia_per_giorni_e_poi_per_tetto():
    ora = 1_000_000_000.0
    giorno = 86400
    sessioni = [
        {"id": "vecchia", "creata": ora - 5 * giorno, "byte": 10},
        {"id": "a", "creata": ora - 2 * giorno, "byte": 40},
        {"id": "b", "creata": ora - 1 * giorno, "byte": 40},
        {"id": "c", "creata": ora - 100, "byte": 40},
    ]
    assert clip.sessioni_da_cancellare(sessioni, ora, 3, 1000) == ["vecchia"]
    assert clip.sessioni_da_cancellare(sessioni, ora, 3, 100) == ["vecchia", "a"]  # poi la più vecchia finché sta nel tetto
    assert clip.sessioni_da_cancellare(sessioni, ora, 3, 0, protette={"c"}) == ["vecchia", "a", "b"]  # una protetta non si tocca
    assert clip.sessioni_da_cancellare(sessioni, ora, 3, 1000, protette={"vecchia"}) == []


def test_le_impostazioni_nuove_sono_validate(tmp_path):
    i = Impostazioni(tmp_path, deposito=None)
    assert i.clip()["durata_rapida"] == 60 and i.clip()["salienti"] == "auto" and i.clip()["giorni_sessioni"] == 3
    i.imposta_clip(durata=900, durata_rapida=30, salienti="segna", giorni_sessioni=7, tetto_sessioni_gb=60, cartella_buffer="D:/Buffer")
    assert i.clip()["durata"] == 900 and i.clip()["cartella_buffer"] == "D:/Buffer"
    for storto in ({"durata": 450}, {"durata_rapida": 300}, {"salienti": "sempre"}, {"giorni_sessioni": 0}, {"tetto_sessioni_gb": 5}, {"cartella_buffer": 'a"b'}):
        with pytest.raises(Exception) as e:
            i.imposta_clip(**storto)
        assert e.value.codice == "impostazione_clip_non_valida"
    assert pulisci_clip({"durata": 45})["durata"] == CLIP_PREDEFINITE["durata"]


# ------------------------------------------------------------ registratore: spazio libero
class Processo:
    def poll(self):
        return None

    def terminate(self):
        pass

    def wait(self, timeout=None):
        pass


def _registratore(tmp_path, libero):
    lanciati = []
    return Registratore(tmp_path / "clip_buffer", "ffmpeg", lancia=lambda comando, registro: lanciati.append(comando) or Processo(), e_win=True, spazio=lambda p: libero), lanciati


def test_non_si_accende_senza_il_doppio_dello_spazio(tmp_path):
    reg, lanciati = _registratore(tmp_path, clip.stima_buffer(900, 60, 1)["byte"] * 2 - 1)
    with pytest.raises(ErroreClip) as e:
        reg.avvia(900, "libx264", 60, audio_pc="Mix")
    assert _codice(e) == "spazio_insufficiente" and e.value.extra["gb"] > 0 and not lanciati and not reg.attivo()
    assert not (tmp_path / "clip_buffer").exists()  # niente cartella lasciata a metà


def test_con_spazio_a_sufficienza_parte_con_il_bitrate_della_tabella(tmp_path):
    reg, lanciati = _registratore(tmp_path, 10 * clip.GIB)
    reg.avvia(900, "libx264", 60, audio_pc="Mix", microfono="Mic")
    comando = lanciati[0]
    assert comando[comando.index("-b:v") + 1] == "25000k" and reg.durata_massima == 900
    reg30, lanciati30 = _registratore(tmp_path, 10 * clip.GIB)
    reg30.avvia(300, "libx264", 30)
    assert lanciati30[0][lanciati30[0].index("-b:v") + 1] == "15000k"


def test_lo_spazio_si_misura_sul_disco_della_prima_cartella_che_esiste(tmp_path):
    assert spazio_libero_normale(tmp_path / "non" / "ancora" / "creata") > 0


def test_segmenti_completi_salta_l_ultimo(tmp_path):
    reg, _ = _registratore(tmp_path, 10 * clip.GIB)
    reg.cartella.mkdir()
    for n in range(4):
        (reg.cartella / f"seg_{n:06d}.ts").write_bytes(b"x")
    assert reg.segmenti_completi() == ["seg_000000.ts", "seg_000001.ts", "seg_000002.ts"]


# ------------------------------------------------------------ editor: logica pura
def test_selezione_di_partenza_intorno_al_segnalibro():
    assert clip_editor.selezione_predefinita(100, 600) == Selezione(70.0, 105.0)
    assert clip_editor.selezione_predefinita(10, 600) == Selezione(0.0, 15.0)  # non esce dall'inizio
    assert clip_editor.selezione_predefinita(598, 600) == Selezione(568.0, 600.0)  # né dalla fine
    corta = clip_editor.selezione_predefinita(0, 4)
    assert corta.fine - corta.inizio >= 1


def test_selezioni_valide_ordina_e_rifiuta():
    ok = clip_editor.selezioni_valide([Selezione(50, 60), Selezione(5, 20)], 100)
    assert [s.inizio for s in ok] == [5, 50]
    for storte, codice in (([], "nessuna_selezione"), ([Selezione(0, 5)] * 21, "troppe_selezioni"), ([Selezione(5, 5.5)], "taglio_non_valido"), ([Selezione(90, 120)], "taglio_non_valido")):
        with pytest.raises(ErroreClip) as e:
            clip_editor.selezioni_valide(storte, 100)
        assert _codice(e) == codice


def test_selezioni_che_si_toccano_diventano_una():
    unite = clip_editor.unisci_sovrapposte([Selezione(40, 60), Selezione(10, 30), Selezione(25, 41), Selezione(80, 90)])
    assert unite == [Selezione(10, 60), Selezione(80, 90)]


def test_segmenti_di_una_selezione_senza_ricodifica_vanno_al_piu_vicino():
    i = clip_editor.intervallo_segmenti(30, Selezione(10.9, 20.2), preciso=False)
    assert (i.primo, i.ultimo, i.scarto, i.durata) == (5, 10, 0.0, 10.0)
    minima = clip_editor.intervallo_segmenti(30, Selezione(10.0, 11.0), preciso=False)
    assert minima.ultimo - minima.primo >= 1
    ultima = clip_editor.intervallo_segmenti(30, Selezione(59.5, 60.0), preciso=False)
    assert ultima.ultimo == 30 and ultima.primo == 29


def test_segmenti_di_una_selezione_precisa_coprono_tutto_e_dicono_dove_cominciare():
    i = clip_editor.intervallo_segmenti(30, Selezione(10.9, 20.2), preciso=True)
    assert (i.primo, i.ultimo) == (5, 11) and i.scarto == pytest.approx(0.9) and i.durata == pytest.approx(9.3)


def test_unione_senza_ricodifica_non_ripete_segmenti():
    indici = clip_editor.indici_per_unione(30, [Selezione(0, 10), Selezione(9, 20), Selezione(40, 44)])
    assert indici == sorted(set(indici)) and indici[:10] == list(range(10)) and 20 in indici and 21 not in indici[:-2]


def test_miniature_al_massimo_40_e_mai_piu_fitte_di_10_secondi():
    assert clip_editor.passo_miniature(60) == 10 and clip_editor.passo_miniature(900) == 23
    assert len(clip_editor.secondi_delle_miniature(900)) <= 40 and clip_editor.secondi_delle_miniature(5) == [0]
    assert clip_editor.segmento_del_secondo(30, 7.3) == (3, 1.3) and clip_editor.segmento_del_secondo(30, 999)[0] == 29


# ------------------------------------------------------------ sessioni sul disco
def _buffer(cartella: Path, da: int, a: int) -> list[str]:
    cartella.mkdir(parents=True, exist_ok=True)
    nomi = [f"seg_{n:06d}.ts" for n in range(da, a)]
    for n in nomi:
        (cartella / n).write_bytes(b"x" * 1000)
    return nomi


ORA = datetime(2026, 12, 6, 21, 30, 5)


def test_la_sessione_collega_i_segmenti_e_resiste_alla_rotazione_del_buffer(tmp_path):
    buffer = tmp_path / "clip_buffer"
    nomi = _buffer(buffer, 0, 10)
    sessioni = Sessioni(tmp_path / "clip_sessioni")
    s = sessioni.crea(buffer, nomi, "Gioco", 60, 2, ORA)
    assert s["id"] == "2026-12-06_21-30-05" and s["durata"] == 20 and s["segnalibri"] == [20.0] and s["aperta"] and s["tracce_audio"] == 2
    primo = sessioni.cartella / s["id"] / nomi[0]
    assert os.stat(primo).st_ino == os.stat(buffer / nomi[0]).st_ino  # un hard link: nessuna copia, nessuno spazio in più
    for n in nomi[:5]:  # il buffer ruota e cancella i vecchi: la sessione li tiene
        (buffer / n).unlink()
    assert len(sessioni.percorsi(s["id"])) == 10 and primo.read_bytes() == b"x" * 1000


def test_ogni_segmento_in_piu_si_aggiunge_e_ogni_pressione_un_segnalibro(tmp_path):
    buffer = tmp_path / "clip_buffer"
    nomi = _buffer(buffer, 0, 5)
    sessioni = Sessioni(tmp_path / "clip_sessioni")
    s = sessioni.crea(buffer, nomi, "Gioco", 60, 0, ORA)
    nomi = nomi + _buffer(buffer, 5, 8)
    dopo = sessioni.estendi(s["id"], buffer, nomi)
    assert dopo["durata"] == 16 and dopo["segnalibri"] == [10.0, 16.0] and len(sessioni.percorsi(s["id"])) == 8
    stessa = sessioni.estendi(s["id"], buffer, nomi)  # nessun segmento nuovo: solo un altro segnalibro, mai un doppione di segmenti
    assert stessa["durata"] == 16 and stessa["segnalibri"] == [10.0, 16.0, 16.0]


def test_se_il_buffer_ha_gia_cancellato_il_pezzo_in_mezzo_serve_una_sessione_nuova(tmp_path):
    buffer = tmp_path / "clip_buffer"
    nomi = _buffer(buffer, 0, 3)
    sessioni = Sessioni(tmp_path / "clip_sessioni")
    s = sessioni.crea(buffer, nomi, "Gioco", 60, 0, ORA)
    assert sessioni.estendi(s["id"], buffer, _buffer(buffer, 50, 53)) is None  # buco: la linea del tempo non sarebbe vera
    assert sessioni.leggi(s["id"])["durata"] == 6


def test_se_il_disco_non_ammette_hard_link_si_copia(tmp_path, monkeypatch):
    buffer = tmp_path / "clip_buffer"
    nomi = _buffer(buffer, 0, 2)
    monkeypatch.setattr(os, "link", lambda *a, **k: (_ for _ in ()).throw(OSError("exFAT")))
    sessioni = Sessioni(tmp_path / "clip_sessioni")
    s = sessioni.crea(buffer, nomi, "Gioco", 60, 0, ORA)
    assert os.stat(sessioni.cartella / s["id"] / nomi[0]).st_ino != os.stat(buffer / nomi[0]).st_ino and s["byte"] == 2000


def test_buffer_vuoto_non_crea_sessioni(tmp_path):
    with pytest.raises(ErroreClip) as e:
        Sessioni(tmp_path / "s").crea(tmp_path, [], "G", 60, 0, ORA)
    assert _codice(e) == "buffer_vuoto"


@pytest.mark.parametrize("id_", ["../x", "..", "2026-12-06", "", "2026-12-06_21-30-05/../../x", "C:\\Windows", None, 5])
def test_un_id_di_sessione_storto_non_esce_dalla_cartella(tmp_path, id_):
    sessioni = Sessioni(tmp_path / "clip_sessioni")
    (tmp_path / "x").mkdir()
    for azione in (sessioni.leggi, sessioni.elimina, sessioni.percorsi):
        with pytest.raises(ErroreClip) as e:
            azione(id_)
        assert _codice(e) == "sessione_non_trovata"
    assert (tmp_path / "x").exists()


def test_elimina_toglie_la_sessione_ma_non_il_buffer(tmp_path):
    buffer = tmp_path / "clip_buffer"
    nomi = _buffer(buffer, 0, 3)
    sessioni = Sessioni(tmp_path / "clip_sessioni")
    s = sessioni.crea(buffer, nomi, "G", 60, 0, ORA)
    sessioni.elimina(s["id"])
    assert not (sessioni.cartella / s["id"]).exists() and (buffer / nomi[0]).read_bytes() == b"x" * 1000 and sessioni.elenco() == []
    with pytest.raises(ErroreClip):
        sessioni.elimina(s["id"])


def test_pulizia_automatica_dopo_n_giorni_e_sotto_il_tetto(tmp_path):
    buffer = tmp_path / "clip_buffer"
    nomi = _buffer(buffer, 0, 3)
    sessioni = Sessioni(tmp_path / "clip_sessioni")
    id_vecchia = sessioni.crea(buffer, nomi, "G", 60, 0, ORA - timedelta(days=5))["id"]
    id_media = sessioni.crea(buffer, nomi, "G", 60, 0, ORA - timedelta(days=2))["id"]
    id_nuova = sessioni.crea(buffer, nomi, "G", 60, 0, ORA)["id"]
    assert sessioni.pulisci(ORA, 3, 10**9) == [id_vecchia]
    assert sessioni.pulisci(ORA, 3, 7000, protette={id_media}) == []  # il totale è 6000 per due sessioni: sta nel tetto
    assert {s["id"] for s in sessioni.elenco()} == {id_media, id_nuova}
    assert sessioni.pulisci(ORA, 3, 3000) == [id_media]  # tetto: si toglie la più vecchia
    assert [s["id"] for s in sessioni.elenco()] == [id_nuova]


def test_sessione_rovinata_non_rompe_l_elenco(tmp_path):
    sessioni = Sessioni(tmp_path / "clip_sessioni")
    cartella = sessioni.cartella / "2026-12-06_21-30-05"
    cartella.mkdir(parents=True)
    (cartella / "sessione.json").write_text("{non json", encoding="utf-8")
    assert sessioni.elenco() == []


# ------------------------------------------------------------ ffmpeg vero: taglio dei segmenti
pytestmark_ffmpeg = pytest.mark.skipif(FFMPEG is None, reason="serve ffmpeg")


@pytest.fixture(scope="module")
def segmenti_veri(tmp_path_factory):
    """Un buffer finto ma vero per ffmpeg: 20 secondi, segmenti da 2 s con un fotogramma chiave ciascuno, video e audio."""
    if FFMPEG is None:
        pytest.skip("serve ffmpeg")
    cartella = tmp_path_factory.mktemp("buffer_vero")
    comando = [
        FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=320x240:rate=30", "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=44100",
        "-t", "20", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-force_key_frames", "expr:gte(t,n_forced*2)",
        "-f", "segment", "-segment_time", "2", "-segment_format", "mpegts", "-reset_timestamps", "0", str(cartella / "seg_%06d.ts"),
    ]
    assert subprocess.run(comando, capture_output=True).returncode == 0
    return sorted(cartella.glob("seg_*.ts"))


@pytest.fixture
def strumenti():
    return Strumenti(FFMPEG)


@pytest.mark.skipif(FFMPEG is None, reason="serve ffmpeg")
def test_taglio_senza_ricodifica_al_segmento_piu_vicino(segmenti_veri, strumenti, tmp_path):
    assert len(segmenti_veri) == 10
    uscita = tmp_path / "parte.mp4"
    previsto = strumenti.taglia_segmenti(segmenti_veri, uscita, Selezione(3.1, 9.2), False, tmp_path)
    info = strumenti.info(uscita)
    assert previsto == 6.0 and info["durata"] == pytest.approx(6.0, abs=0.3) and info["tracce_audio"] == 1 and info["altezza"] == 240
    assert not list(tmp_path.glob("taglio_*.txt"))  # la lista di lavoro non resta


@pytest.mark.skipif(FFMPEG is None, reason="serve ffmpeg")
def test_taglio_preciso_parte_esattamente_dove_si_e_scelto(segmenti_veri, strumenti, tmp_path):
    uscita = tmp_path / "preciso.mp4"
    strumenti.taglia_segmenti(segmenti_veri, uscita, Selezione(3.1, 8.6), True, tmp_path, "libx264", 800, 30)
    info = strumenti.info(uscita)
    assert info["durata"] == pytest.approx(5.5, abs=0.3) and info["tracce_audio"] == 1


@pytest.mark.skipif(FFMPEG is None, reason="serve ffmpeg")
def test_unione_di_piu_parti_senza_e_con_ricodifica(segmenti_veri, strumenti, tmp_path):
    parti = [Selezione(0, 4), Selezione(10, 14)]
    senza = tmp_path / "unita.mp4"
    previsto = strumenti.unisci_selezioni(segmenti_veri, senza, parti, False, tmp_path)
    assert previsto == 8.0 and strumenti.info(senza)["durata"] == pytest.approx(8.0, abs=0.4)
    con = tmp_path / "unita_precisa.mp4"
    strumenti.unisci_selezioni(segmenti_veri, con, [Selezione(1, 4), Selezione(11, 13.5)], True, tmp_path, "libx264", 800, 30)
    assert strumenti.info(con)["durata"] == pytest.approx(5.5, abs=0.4)
    assert not [f for f in tmp_path.iterdir() if f.name.startswith(("parte_", "unione_"))]  # nessun file di lavoro rimasto


@pytest.mark.skipif(FFMPEG is None, reason="serve ffmpeg")
def test_salva_tutto_il_buffer_congelato(segmenti_veri, strumenti, tmp_path):
    uscita = tmp_path / "tutto.mp4"
    strumenti.taglia_segmenti(segmenti_veri, uscita, Selezione(0, 20), False, tmp_path)
    assert strumenti.info(uscita)["durata"] == pytest.approx(20.0, abs=0.4)


def test_un_taglio_che_fallisce_non_lascia_file(tmp_path):
    strumenti = Strumenti("ffmpeg", esegui=lambda comando, attesa=900: (1, "errore"))
    uscita = tmp_path / "x.mp4"
    uscita.write_bytes(b"mezzo")
    with pytest.raises(ErroreClip) as e:
        strumenti.taglia_segmenti([tmp_path / "a.ts", tmp_path / "b.ts"], uscita, Selezione(0, 2), False, tmp_path)
    assert _codice(e) == "codifica_fallita" and not uscita.exists()
