"""
tests/test_desktop_clip_servizio.py
===================================
Blocco CL1 (#108): le impostazioni delle clip, le rotte del bot (caricamento a pezzi, limiti, tipo dai byte, condivisione) e la
logica di `Programma`: salva clip col nome del gioco, taglio, compressione solo se serve, oltre 100 MB non carica, ripiego
su x264, file compresso tolto, link composto dal programma. Rete e ffmpeg finti. Senza Qt.
"""

import json
import urllib.error
import urllib.parse
from datetime import datetime
from io import BytesIO
from pathlib import Path

import pytest

from desktop.iyokai_desktop import clip
from desktop.iyokai_desktop.clip import MIB, ErroreClip
from desktop.iyokai_desktop.impostazioni import ErroreImpostazioni, Impostazioni
from desktop.iyokai_desktop.libreria import Programma
from desktop.iyokai_desktop.servizio import ErroreServizio, Servizio

MP4 = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 20


class Risposta:
    def __init__(self, dati):
        self._c, self.headers = json.dumps(dati).encode(), {}

    def read(self, n=-1):
        return self._c

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Rete:
    def __init__(self, risposte=None):
        self.richieste, self.corpi, self.risposte, self.letture = [], [], risposte or {}, []

    def __call__(self, richiesta, tempo):
        self.richieste.append(richiesta)
        percorso = urllib.parse.urlsplit(richiesta.full_url).path
        dati = richiesta.data
        if hasattr(dati, "read"):  # un caricamento: si legge a pezzi, come fa urllib
            pezzi = []
            while True:
                p = dati.read(8192)
                if not p:
                    break
                self.letture.append(len(p))
                pezzi.append(p)
            dati = b"".join(pezzi)
        self.corpi.append(dati)
        r = self.risposte.get(percorso, {})
        if isinstance(r, tuple):
            raise urllib.error.HTTPError(richiesta.full_url, r[0], "x", {}, BytesIO(json.dumps(r[1]).encode()))
        return Risposta(r)


def _clip_su_disco(percorso: Path, byte=len(MP4)):
    percorso.parent.mkdir(parents=True, exist_ok=True)
    with open(percorso, "wb") as f:
        f.write(MP4)
        f.truncate(byte)
    return percorso


# ------------------------------------------------------------ impostazioni
def test_impostazioni_clip_predefinite_e_valori_storti(tmp_path):
    i = Impostazioni(tmp_path, deposito=None)
    assert i.clip()["durata"] == 60 and i.clip()["attiva"] is False and i.clip()["codificatore"] == "auto"
    (tmp_path / "impostazioni.json").write_text(json.dumps({"clip": {"durata": 45, "fps": True, "fonte": "x", "audio_pc": "Mix", "attiva": 1, "monitor": 99}}))
    c = i.clip()
    assert (c["durata"], c["fps"], c["fonte"], c["attiva"], c["monitor"]) == (60, 60, "schermo", False, 0) and c["audio_pc"] == "Mix"


def test_imposta_clip_valida_nome_tipo_e_valore(tmp_path):
    i = Impostazioni(tmp_path, deposito=None)
    i.imposta_clip(durata=120, attiva=True, microfono="Mic (USB)")
    assert i.clip()["durata"] == 120 and i.clip()["attiva"] is True and i.clip()["microfono"] == "Mic (USB)"
    for storto in ({"durata": 45}, {"altro": 1}, {"attiva": "si"}, {"microfono": 'a"b'}, {"fps": 144}, {"codificatore": "h265"}):
        with pytest.raises(ErroreImpostazioni) as e:
            i.imposta_clip(**storto)
        assert e.value.codice == "impostazione_clip_non_valida"
    assert i.clip()["durata"] == 120  # niente è cambiato
    assert i.tasti()["clip"] == "F10" and i.tasti()["salienti"] == "F11"


# ------------------------------------------------------------ servizio
def _servizio(rete):
    return Servizio("https://p.example", "dsk_prova", apri=rete)


def test_carica_manda_multipart_a_pezzi_con_il_codice_e_nient_altro(tmp_path):
    f = _clip_su_disco(tmp_path / "c.mp4", 300_000)
    rete = Rete({"/api/desktop/clip": {"codice": "abc123XY", "link": "https://cdn.discordapp.com/x"}})
    visti = []
    r = _servizio(rete).clip_carica(str(f), "Ace", "Game", 30.4, lambda inviati, totale: visti.append((inviati, totale)))
    assert r == {"codice": "abc123XY"}
    richiesta = rete.richieste[0]
    assert richiesta.get_method() == "POST" and richiesta.get_header("Authorization") == "Bearer dsk_prova"
    assert richiesta.get_header("Content-type").startswith("multipart/form-data; boundary=")
    corpo = rete.corpi[0]
    assert int(richiesta.get_header("Content-length")) == len(corpo)
    assert b'name="titolo"\r\n\r\nAce' in corpo and b'name="durata"\r\n\r\n30' in corpo and b'filename="clip.mp4"' in corpo and b"Content-Type: video/mp4" in corpo
    assert max(rete.letture) <= 8192 and visti[-1] == (300_000, 300_000)  # mai tutto in memoria in un colpo solo


def test_carica_rifiuta_prima_di_mandare(tmp_path):
    grande = _clip_su_disco(tmp_path / "g.mp4", 100 * MIB + 1)
    brutto = tmp_path / "b.mp4"
    brutto.write_bytes(b"MZ" + b"\x00" * 100)
    rete = Rete()
    s = _servizio(rete)
    for percorso, codice in ((grande, "clip_troppo_grande"), (brutto, "clip_formato_non_valido"), (tmp_path / "no.mp4", "file_mancante")):
        with pytest.raises(ErroreServizio) as e:
            s.clip_carica(str(percorso), "t", "g", 1)
        assert e.value.codice == codice
    assert not rete.richieste


def test_carica_esattamente_100_mb_passa(tmp_path):
    f = _clip_su_disco(tmp_path / "g.mp4", 100 * MIB)
    rete = Rete({"/api/desktop/clip": {"codice": "abcd1234"}})
    assert _servizio(rete).clip_carica(str(f), "t", "g", 1)["codice"] == "abcd1234"


def test_carica_risposta_con_codice_storto_e_motivi_del_servizio(tmp_path):
    f = _clip_su_disco(tmp_path / "c.mp4")
    with pytest.raises(ErroreServizio) as e:
        _servizio(Rete({"/api/desktop/clip": {"codice": "../../x"}})).clip_carica(str(f), "t", "g", 1)
    assert e.value.codice == "risposta_non_valida"
    for motivo in ("clip_spenta", "clip_limite"):
        with pytest.raises(ErroreServizio) as e:
            _servizio(Rete({"/api/desktop/clip": (429, {"errore": motivo})})).clip_carica(str(f), "t", "g", 1)
        assert e.value.codice == motivo


def test_destinazioni_e_condividi():
    rete = Rete({"/api/desktop/clip/destinazioni": {"server": [{"id": 1, "nome": "S", "canali": [{"id": 2, "nome": "clip"}]}]}, "/api/desktop/clip/abcd1234/condividi": {"esito": "ok"}})
    s = _servizio(rete)
    assert s.clip_destinazioni()[0]["canali"][0]["nome"] == "clip"
    assert s.clip_condividi("abcd1234", 1, 2)["esito"] == "ok"
    assert json.loads(rete.richieste[1].data) == {"server": 1, "canale": 2}


# ------------------------------------------------------------ Programma
class StrumentiFinti:
    ffmpeg = "ffmpeg"

    def __init__(self, info=None, codificatori=("libx264",), fallisci=()):
        self.dati = info or {"durata": 30.0, "altezza": 1080, "larghezza": 1920, "fps": 60.0, "tracce_audio": 2}
        self._cod, self.fallisci, self.compressioni, self.dim = set(codificatori), set(fallisci), [], 80 * MIB

    def codificatori(self):
        return self._cod

    def dispositivi_audio(self):
        return ["Mix"]

    def info(self, p):
        return self.dati

    def miniatura(self, i, o, s=0):
        Path(o).write_bytes(b"jpg")

    def taglia(self, i, o, a, b):
        Path(o).write_bytes(MP4)

    def comprimi(self, i, o, d, cod, info, lavoro):
        self.compressioni.append((cod, d.kbps_video))
        if cod in self.fallisci:
            raise ErroreClip("codifica_fallita")
        Path(o).write_bytes(MP4)
        return self.dim


class ServizioFinto:
    def __init__(self, base, codice):
        self.carichi, self.condivisioni, self.errore_condivisione = [], [], None

    def clip_carica(self, percorso, titolo, gioco, durata, avanzamento=None):
        self.carichi.append((percorso, titolo, gioco, durata, Path(percorso).exists()))
        return {"codice": "abcd1234"}

    def clip_condividi(self, codice, server, canale):
        if self.errore_condivisione:
            raise ErroreServizio(self.errore_condivisione, 403)
        self.condivisioni.append((codice, server, canale))
        return {"esito": "ok"}

    def clip_destinazioni(self):
        return [{"id": 1}]

    opzioni = [{"piattaforma": "youtube", "chi": "mio"}, {"piattaforma": "x", "chi": "bot"}]
    esterne = []

    def clip_opzioni_esterne(self):
        return list(self.opzioni)

    def clip_carica_esterna(self, percorso, titolo, piattaforma, chi, avanzamento=None):
        self.esterne.append((percorso, titolo, piattaforma, chi, Path(percorso).exists()))
        return {"link": "https://www.youtube.com/watch?v=ZZ"}


@pytest.fixture
def amb(tmp_path):
    imp = Impostazioni(tmp_path / "cfg", deposito=None)
    imp.imposta_servizio("https://p.example")
    imp.salva_codice("dsk_x")
    imp.imposta_clip(cartella=str(tmp_path / "clip"))
    servizio = ServizioFinto("", "")
    p = Programma(imp, servizio_di=lambda b, c: servizio)
    p._clip_strumenti = StrumentiFinti()
    p._ora = lambda: datetime(2026, 12, 6, 21, 0, 0)
    return type("A", (), {"p": p, "s": servizio, "tmp": tmp_path, "imp": imp})


def _nuova(amb, byte=len(MP4), gioco="Game"):
    g = amb.p.clip_galleria()
    percorso = _clip_su_disco(g.percorso_nuovo(gioco, "x", datetime(2026, 12, 6, 20, 0, 0)), byte)
    g.scrivi(percorso, titolo="Ace", gioco=gioco, durata=30.0)
    return str(percorso)


def test_clip_piccola_parte_com_e_con_il_link_composto_dal_programma(amb):
    percorso = _nuova(amb, 20 * MIB)
    r = amb.p.clip_condividi(percorso)
    assert amb.s.carichi[0][0] == str(Path(percorso).resolve()) and not amb.p._clip_strumenti.compressioni
    assert r == {"codice": "abcd1234", "link": "https://p.example/clip/abcd1234", "condivisa": False, "errore": ""}
    assert amb.p.clip_galleria().leggi(percorso)["link"] == r["link"]


def test_clip_grossa_si_comprime_carica_il_compresso_e_lo_toglie(amb):
    percorso = _nuova(amb, 300 * MIB)
    r = amb.p.clip_condividi(percorso, "Titolo nuovo", 1, 2)
    carico = amb.s.carichi[0]
    assert carico[0].endswith("invio.mp4") and carico[4] is True and carico[1] == "Titolo nuovo"
    assert amb.p._clip_strumenti.compressioni and r["condivisa"] and amb.s.condivisioni == [("abcd1234", 1, 2)]
    assert not (amb.p.clip_cartella() / "_per_discord").exists()
    assert Path(percorso).stat().st_size == 300 * MIB  # l'originale non si tocca


def test_oltre_il_limite_non_carica_e_spiega(amb):
    percorso = _nuova(amb, 900 * MIB)
    amb.p._clip_strumenti.dati = {"durata": 1800.0, "altezza": 1080, "larghezza": 1920, "fps": 60.0, "tracce_audio": 1}
    with pytest.raises(ErroreClip) as e:
        amb.p.clip_condividi(percorso, None, 1, 2)
    assert e.value.codice == "oltre_limite" and e.value.extra["alternative"] == ["accorcia", "abbassa_qualita", "youtube"] and e.value.extra["durata_massima"] > 0
    assert not amb.s.carichi and amb.p.clip_decisione(percorso).azione == "oltre_limite"


def test_compressione_ancora_grossa_riprova_poi_si_ferma_senza_caricare(amb):
    percorso = _nuova(amb, 300 * MIB)
    amb.p._clip_strumenti.dim = 150 * MIB
    with pytest.raises(ErroreClip) as e:
        amb.p.clip_condividi(percorso)
    assert e.value.codice == "oltre_limite" and not amb.s.carichi and len(amb.p._clip_strumenti.compressioni) >= 2
    assert not (amb.p.clip_cartella() / "_per_discord").exists()


def test_hardware_che_fallisce_ripiega_su_x264(amb):
    percorso = _nuova(amb, 300 * MIB)
    amb.p._clip_strumenti = StrumentiFinti(codificatori=("libx264", "h264_nvenc"), fallisci=("h264_nvenc",))
    amb.p.clip_condividi(percorso)
    assert [c for c, _ in amb.p._clip_strumenti.compressioni] == ["h264_nvenc", "libx264"] and amb.s.carichi


def test_caricata_ma_inoltro_rifiutato_il_link_resta(amb):
    percorso = _nuova(amb)
    amb.s.errore_condivisione = "permesso_negato"
    r = amb.p.clip_condividi(percorso, None, 1, 2)
    assert r["condivisa"] is False and r["errore"] == "permesso_negato" and r["link"].endswith("/clip/abcd1234")


def test_titolo_non_valido_non_carica(amb):
    percorso = _nuova(amb)
    with pytest.raises(ErroreClip) as e:
        amb.p.clip_condividi(percorso, "x" * 101)
    assert e.value.codice == "titolo_non_valido" and not amb.s.carichi


def test_condividi_un_file_fuori_dalla_galleria_e_rifiutato(amb):
    fuori = _clip_su_disco(amb.tmp / "fuori.mp4")
    with pytest.raises(ErroreClip) as e:
        amb.p.clip_condividi(str(fuori))
    assert e.value.codice == "file_fuori_dalla_cartella" and not amb.s.carichi


class RegistratoreFinto:
    def __init__(self, vivo=True):
        self.vivo, self.salvati = vivo, []

    def attivo(self):
        return self.vivo

    def salva(self, secondi, uscita):
        self.salvati.append(secondi)
        Path(uscita).write_bytes(MP4)
        return {"durata": 30}


def test_salva_clip_usa_il_nome_del_processo_in_primo_piano(amb):
    amb.p._clip_registratore = RegistratoreFinto()
    amb.p._processo_in_primo_piano = lambda: "C:\\Giochi\\Elden Ring.exe"
    d = amb.p.clip_salva()
    assert d["gioco"] == "Elden Ring" and Path(d["percorso"]).parent.name == "Elden Ring" and d["durata"] == 30.0 and d["miniatura"]
    amb.p._processo_in_primo_piano = lambda: "explorer.exe"
    assert amb.p.clip_salva(30)["gioco"] == "Desktop"
    assert amb.p._clip_registratore.salvati == [60, 30]


def test_salva_clip_senza_buffer_attivo(amb):
    with pytest.raises(ErroreClip) as e:
        amb.p.clip_salva()
    assert e.value.codice == "non_attivo"


def test_taglio_crea_una_clip_nuova_e_non_tocca_l_originale(amb):
    percorso = _nuova(amb)
    nuovo = amb.p.clip_taglia(percorso, 2, 10)
    assert nuovo["percorso"] != str(Path(percorso).resolve()) and Path(percorso).exists() and nuovo["titolo"] == "Ace" and nuovo["gioco"] == "Game"
    assert len(amb.p.clip_elenco()) == 2
    amb.p.clip_titolo(nuovo["percorso"], "Solo il finale")
    amb.p.clip_elimina(nuovo["percorso"])
    assert len(amb.p.clip_elenco()) == 1


# ------------------------------------------------------------ D181: oltre il limite, su una piattaforma
def test_il_servizio_chiede_le_opzioni_e_se_mancano_non_ce_ne_sono():
    rete = Rete({"/api/desktop/clip/social": {"social": [], "opzioni": [{"piattaforma": "youtube", "chi": "mio"}, {"piattaforma": "tiktok", "chi": "mio"}, {"chi": "bot"}, "x"]}})
    assert _servizio(rete).clip_opzioni_esterne() == [{"piattaforma": "youtube", "chi": "mio"}]  # solo ciò che il programma conosce
    assert _servizio(Rete({"/api/desktop/clip/social": {"social": []}})).clip_opzioni_esterne() == []


def test_carica_esterna_manda_il_file_originale_a_pezzi_con_piattaforma_e_account_nella_richiesta(tmp_path):
    f = _clip_su_disco(tmp_path / "grande.mp4", 150 * MIB)  # oltre i 100 MB del bot: qui passa
    rete = Rete({"/api/desktop/clip/esterna": {"link": "https://www.youtube.com/watch?v=ZZ"}})
    visti = []
    r = _servizio(rete).clip_carica_esterna(str(f), "Ace", "youtube", "mio", lambda i, t: visti.append((i, t)))
    assert r == {"link": "https://www.youtube.com/watch?v=ZZ"}
    richiesta = rete.richieste[0]
    assert richiesta.full_url == "https://p.example/api/desktop/clip/esterna?piattaforma=youtube&chi=mio"
    assert richiesta.get_header("Authorization") == "Bearer dsk_prova" and visti[-1] == (150 * MIB, 150 * MIB)
    assert b'name="titolo"\r\n\r\nAce' in rete.corpi[0] and b"Content-Type: video/mp4" in rete.corpi[0]


def test_carica_esterna_rifiuta_prima_di_mandare_e_non_fida_di_un_link_storto(tmp_path):
    brutto = tmp_path / "b.mp4"
    brutto.write_bytes(b"MZ" + b"\x00" * 100)
    rete = Rete()
    s = _servizio(rete)
    for argomenti, codice in (((str(brutto), "t", "youtube", "mio"), "clip_formato_non_valido"), ((str(tmp_path / "no.mp4"), "t", "youtube", "mio"), "file_mancante"),
                              (("x", "t", "tiktok", "mio"), "piattaforma_non_valida"), (("x", "t", "youtube", "tutti"), "piattaforma_non_valida")):
        with pytest.raises(ErroreServizio) as e:
            s.clip_carica_esterna(*argomenti)
        assert e.value.codice == codice
    assert not rete.richieste
    f = _clip_su_disco(tmp_path / "c.mp4")
    for storto in ("http://x.example/v", "javascript:alert(1)", "", "https://" + "a" * 600):
        with pytest.raises(ErroreServizio) as e:
            _servizio(Rete({"/api/desktop/clip/esterna": {"link": storto}})).clip_carica_esterna(str(f), "t", "youtube", "mio")
        assert e.value.codice == "risposta_non_valida"
    with pytest.raises(ErroreServizio) as e:
        _servizio(Rete({"/api/desktop/clip/esterna": (409, {"errore": "piattaforma_non_disponibile"})})).clip_carica_esterna(str(f), "t", "youtube", "mio")
    assert e.value.codice == "piattaforma_non_disponibile"


def test_il_programma_carica_l_originale_senza_comprimere_e_non_lo_tocca(amb):
    percorso = _nuova(amb, 900 * MIB)
    assert amb.p.clip_opzioni_esterne() == amb.s.opzioni
    r = amb.p.clip_carica_esterna(percorso, "youtube", "mio", "Titolo mio")
    assert r == {"link": "https://www.youtube.com/watch?v=ZZ"}
    assert amb.s.esterne[-1] == (str(Path(percorso).resolve()), "Titolo mio", "youtube", "mio", True)
    assert not amb.p._clip_strumenti.compressioni and Path(percorso).stat().st_size == 900 * MIB  # l'originale resta com'è, sul PC
    assert amb.p.clip_galleria().leggi(percorso)["link"] == r["link"]
    with pytest.raises(ErroreClip) as e:
        amb.p.clip_carica_esterna(percorso, "twitch", "mio")
    assert e.value.codice == "piattaforma_non_valida"
