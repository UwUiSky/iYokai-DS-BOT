"""
tests/test_desktop_tornei_registrazione.py
==========================================
TM voce 3 (#108, D166): la registrazione integrale resta sul PC del giocatore. Pezzi a ~720p30 e 4 Mbit/s (ffmpeg vero per i
pezzi), impronta SHA-256 di ogni pezzo chiuso mandata subito al servizio, caricamento SOLO a richiesta di un moderatore (o per le
fasi che il regolamento indica) verso indirizzi firmati, coda persistente e ripresa, pezzi non cancellabili prima della fine della
finestra di revisione, tetto di spazio e spazio libero controllati prima di iniziare. Contro il servizio finto.
"""

import hashlib
import shutil
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from desktop.iyokai_desktop import clip, tornei_registrazione as reg
from desktop.iyokai_desktop.clip import ErroreClip
from desktop.iyokai_desktop.impostazioni import Impostazioni
from desktop.iyokai_desktop.libreria import Programma
from desktop.iyokai_desktop.moduli import GestoreModuli
from desktop.iyokai_desktop.servizio import ErroreServizio
from desktop.iyokai_desktop.tornei import Tornei
from desktop.iyokai_desktop.tornei_registrazione import Archivio, Registrazione, carica, invia_impronte, sha256_file
from tests.support.tornei_finto import ServizioTorneiFinto

FFMPEG = shutil.which("ffmpeg")
CONSENSO = "cns_registrazione_0000_xx"


class Orologio:
    def __init__(self):
        self.t = 1_000_000.0

    def __call__(self):
        return self.t


class ProcessoFinto:
    def __init__(self):
        self.vivo = True

    def poll(self):
        return None if self.vivo else 0

    def terminate(self):
        self.vivo = False

    def wait(self, timeout=None):
        return 0

    def kill(self):
        self.vivo = False


class Lanciatore:
    def __init__(self):
        self.comandi, self.processi = [], []

    def __call__(self, comando, registro):
        self.comandi.append(comando)
        self.processi.append(ProcessoFinto())
        return self.processi[-1]


def _pezzo(archivio, match, n, contenuto=None):
    cartella = archivio.cartella(match)
    cartella.mkdir(parents=True, exist_ok=True)
    (cartella / f"pezzo_{n:06d}.ts").write_bytes(contenuto or (f"pezzo {n} ".encode() * 500))


@pytest.fixture
def amb(tmp_path):
    ora = Orologio()
    servizio = ServizioTorneiFinto(ora)
    servizio.consensi[CONSENSO] = {"modulo": "registrazione", "scadenza": ora.t + 10 ** 7, "torneo": "t1"}
    archivio = Archivio(tmp_path / "dati", ora)
    return SimpleNamespace(ora=ora, servizio=servizio, archivio=archivio, tmp=tmp_path)


def _avvia(amb, match="m1", **kw):
    lancia = Lanciatore()
    r = Registrazione(amb.archivio, "ffmpeg", lancia=lancia, spazio=lambda p: 10 ** 13, e_win=True, ora=amb.ora)
    r.avvia(match, "t1", "libx264", finestra_fino=amb.ora.t + 86400, **kw)
    return r, lancia


# ------------------------------------------------------------ il comando di registrazione
def test_il_comando_e_720p30_a_4_mbit_con_una_traccia_audio_e_pezzi_da_due_minuti(amb):
    r, lancia = _avvia(amb, audio_pc="Cuffie")
    c = lancia.comandi[0]
    assert c[c.index("-vf") + 1] == "scale=-2:720" and c[c.index("-r") + 1] == "30" and c[c.index("-b:v") + 1] == "4000k"
    assert c[c.index("-segment_time") + 1] == "120" and c[-1].endswith("/pezzo_%06d.ts") and "tornei_registrazioni/m1" in c[-1]
    assert c.count("dshow") == 1 and "-fps_mode:v" in c and c[c.index("-af") + 1].startswith("aresample=async=1")


def test_il_microfono_si_registra_solo_se_chiesto_e_accettato(amb):
    ora = amb.ora
    servizio, imp = amb.servizio, Impostazioni(amb.tmp / "cfg", None)
    imp.imposta_servizio("https://p.example")
    imp.salva_codice("dsk_prova")
    imp.imposta_clip(audio_pc="Cuffie", microfono="Microfono USB")
    programma = Programma(imp, lambda base, codice: servizio)
    programma._clip_strumenti = SimpleNamespace(ffmpeg="ffmpeg", codificatori=lambda: {"libx264"})
    programma._spazio_libero = lambda p: 10 ** 13
    tornei = Tornei(programma, GestoreModuli(ora), ora)
    lancia = Lanciatore()
    tornei._registrazione = Registrazione(tornei.archivio(), "ffmpeg", lancia=lancia, spazio=lambda p: 10 ** 13, e_win=True, ora=ora)
    for modulo in ("tornei", "registrazione"):
        docs = tornei.documenti_modulo(modulo)
        tornei.accendi(modulo, docs, [(d["tipo"], d["versione"]) for d in docs], 3600)
    match = {"id": "m1", "registrazione": {"microfono": True, "durata_massima_s": 3600, "finestra_fino": ora.t + 86400, "carica_entro": None}}
    tornei.registrazione_avvia(match)  # il regolamento lo chiede ma la persona non ha accettato
    assert lancia.comandi[0].count("dshow") == 1 and servizio.chiamate[-1][2]["tracce"] == ["gioco"]
    tornei.registrazione_ferma()
    match["id"] = "m2"
    tornei.registrazione_avvia(match, microfono_accettato=True)
    assert lancia.comandi[1].count("dshow") == 2 and servizio.chiamate[-1][2]["tracce"] == ["gioco", "microfono"]
    tornei.registrazione_ferma()
    match["id"], match["registrazione"]["microfono"] = "m3", False  # il regolamento non lo chiede: mai, anche se accettato
    tornei.registrazione_avvia(match, microfono_accettato=True)
    assert lancia.comandi[2].count("dshow") == 1


def test_senza_windows_non_si_registra(amb):
    r = Registrazione(amb.archivio, "ffmpeg", e_win=False, ora=amb.ora)
    with pytest.raises(ErroreClip) as e:
        r.avvia("m1", "t1", "libx264", finestra_fino=amb.ora.t + 100)
    assert e.value.codice == "solo_windows" and not amb.archivio.radice.exists()


def test_id_del_match_storto_non_diventa_un_percorso(amb):
    for storto in ("../x", "a/b", "", "a" * 65, "m 1"):
        with pytest.raises(ErroreClip) as e:
            amb.archivio.cartella(storto)
        assert e.value.codice == "match_non_valido"


# ------------------------------------------------------------ spazio e tetto
def test_prima_di_iniziare_si_controlla_lo_spazio_libero_e_il_tetto(amb):
    stima = reg.stima_byte(3600, 1)
    assert 1.9 * 10 ** 9 < stima < 2.1 * 10 ** 9  # 4,1 Mbit/s per un'ora, col margine
    poco = Registrazione(amb.archivio, "ffmpeg", lancia=Lanciatore(), spazio=lambda p: stima, e_win=True, ora=amb.ora)  # serve il doppio
    with pytest.raises(ErroreClip) as e:
        poco.avvia("m1", "t1", "libx264", finestra_fino=1.0, audio_pc="Cuffie")
    assert e.value.codice == "spazio_insufficiente" and not amb.archivio.leggi("m1")
    ok = Registrazione(amb.archivio, "ffmpeg", lancia=Lanciatore(), spazio=lambda p: 10 ** 13, e_win=True, ora=amb.ora)
    with pytest.raises(ErroreClip) as e:
        ok.avvia("m1", "t1", "libx264", finestra_fino=1.0, audio_pc="Cuffie", tetto_gb=1)
    assert e.value.codice == "tetto_registrazioni" and not amb.archivio.leggi("m1")
    _pezzo(amb.archivio, "vecchio", 0, b"x" * 1000)
    assert amb.archivio.usato() >= 1000


def test_una_registrazione_gia_fatta_non_si_sovrascrive(amb):
    r, _ = _avvia(amb)
    _pezzo(amb.archivio, "m1", 0)
    r.tick(), r.ferma()
    with pytest.raises(ErroreClip) as e:
        _avvia(amb)
    assert e.value.codice == "registrazione_in_corso"


# ------------------------------------------------------------ pezzi, impronte e coda persistente
def test_ogni_pezzo_chiuso_ha_la_sua_impronta_e_l_ultimo_resta_aperto(amb):
    r, _ = _avvia(amb)
    _pezzo(amb.archivio, "m1", 0)
    assert r.tick() == []  # l'unico pezzo è ancora in scrittura
    _pezzo(amb.archivio, "m1", 1)
    nuovi = r.tick()
    assert [p["indice"] for p in nuovi] == [0] and nuovi[0]["sha256"] == hashlib.sha256((amb.archivio.cartella("m1") / "pezzo_000000.ts").read_bytes()).hexdigest()
    assert r.tick() == []  # già noto
    _pezzo(amb.archivio, "m1", 2)
    r.ferma()
    m = amb.archivio.leggi("m1")
    assert [p["indice"] for p in m["pezzi"]] == [0, 1, 2] and m["stato"] == "chiusa" and not r.attiva()
    # la coda è su disco: un altro Archivio (un altro avvio del programma) la ritrova
    assert Archivio(amb.tmp / "dati", amb.ora).leggi("m1")["pezzi"][2]["sha256"] == sha256_file(amb.archivio.cartella("m1") / "pezzo_000002.ts")


def test_le_impronte_partono_al_servizio_e_senza_rete_si_riprova(amb):
    r, _ = _avvia(amb)
    for n in range(3):
        _pezzo(amb.archivio, "m1", n)
    r.tick()
    assert invia_impronte(amb.archivio, "m1", amb.servizio, CONSENSO) == 2  # il terzo è ancora aperto
    vero = amb.servizio.registrazione_impronta
    amb.servizio.registrazione_impronta = lambda *a: (_ for _ in ()).throw(ErroreServizio("rete_non_raggiungibile"))
    r.ferma()
    assert invia_impronte(amb.archivio, "m1", amb.servizio, CONSENSO) == 0
    assert [p["impronta_inviata"] for p in amb.archivio.leggi("m1")["pezzi"]] == [True, True, False]
    amb.servizio.registrazione_impronta = vero
    assert invia_impronte(amb.archivio, "m1", amb.servizio, CONSENSO) == 1 and invia_impronte(amb.archivio, "m1", amb.servizio, CONSENSO) == 0
    assert set(amb.servizio.impronte) == {("m1", 0), ("m1", 1), ("m1", 2)}
    assert all(len(v) == 64 for v in amb.servizio.impronte.values())  # solo l'impronta: dati minuscoli


def _registrazione_chiusa(amb, match="m1", pezzi=3):
    r, _ = _avvia(amb, match)
    for n in range(pezzi):
        _pezzo(amb.archivio, match, n)
    r.ferma()
    invia_impronte(amb.archivio, match, amb.servizio, CONSENSO)
    return r


# ------------------------------------------------------------ caricamento solo a richiesta, ripresa, impronte
def test_il_caricamento_riprende_dal_primo_pezzo_mancante_e_il_servizio_confronta_le_impronte(amb):
    _registrazione_chiusa(amb)
    amb.servizio.errore_url = None
    chiamate = []
    vero = amb.servizio.carica_a_url_firmato

    def instabile(url, percorso, avanzamento=None):
        chiamate.append(url)
        if len(chiamate) == 2:
            raise ErroreServizio("rete_non_raggiungibile")
        return vero(url, percorso)

    amb.servizio.carica_a_url_firmato = instabile
    with pytest.raises(ErroreServizio):
        carica(amb.archivio, "m1", amb.servizio, CONSENSO)
    assert [p["caricato"] for p in amb.archivio.leggi("m1")["pezzi"]] == [True, False, False]  # la coda ricorda cosa è partito
    visti = []
    esito = carica(Archivio(amb.tmp / "dati", amb.ora), "m1", amb.servizio, CONSENSO, avanzamento=lambda f, t: visti.append((f, t)))
    assert esito == {"esito": "ok"} and visti == [(2, 3), (3, 3)]
    assert [u.split("?")[0].rsplit("/", 1)[1] for u in chiamate] == ["0", "1", "1", "2"]  # il pezzo 0 non si ricarica
    assert amb.archivio.leggi("m1")["completata"] is True
    assert amb.servizio.caricati == {k: v for k, v in amb.servizio.impronte.items()}  # il caricato coincide con l'impronta
    assert amb.archivio.cartella("m1").exists()  # i pezzi restano anche dopo il caricamento (finestra di revisione)


def test_un_pezzo_cambiato_dopo_l_impronta_non_parte(amb):
    _registrazione_chiusa(amb)
    (amb.archivio.cartella("m1") / "pezzo_000001.ts").write_bytes(b"modificato di nascosto")
    with pytest.raises(ErroreClip) as e:
        carica(amb.archivio, "m1", amb.servizio, CONSENSO)
    assert e.value.codice == "pezzo_modificato" and e.value.extra == {"indice": 1}
    assert not any(c[0] == "completa" for c in amb.servizio.chiamate)
    # stessa dimensione, contenuto diverso: l'impronta lo vede
    percorso = amb.archivio.cartella("m1") / "pezzo_000001.ts"
    originale = bytearray(percorso.read_bytes())
    nuovo = bytes([originale[0] ^ 1]) + bytes(originale[1:])
    percorso.write_bytes(nuovo)
    with pytest.raises(ErroreClip) as e:
        carica(amb.archivio, "m1", amb.servizio, CONSENSO)
    assert e.value.codice == "pezzo_modificato"


def test_un_pezzo_cancellato_o_una_registrazione_in_corso_non_si_caricano(amb):
    _registrazione_chiusa(amb)
    (amb.archivio.cartella("m1") / "pezzo_000000.ts").unlink()
    with pytest.raises(ErroreClip) as e:
        carica(amb.archivio, "m1", amb.servizio, CONSENSO)
    assert e.value.codice == "file_mancante"
    r, _ = _avvia(amb, "m2")
    with pytest.raises(ErroreClip) as e:
        carica(amb.archivio, "m2", amb.servizio, CONSENSO)
    assert e.value.codice in ("registrazione_in_corso", "file_mancante")


def test_il_caricamento_si_puo_fermare(amb):
    _registrazione_chiusa(amb)

    class Fermati:
        def is_set(self):
            return True

    with pytest.raises(ErroreClip) as e:
        carica(amb.archivio, "m1", amb.servizio, CONSENSO, fermati=Fermati())
    assert e.value.codice == "caricamento_interrotto" and not amb.servizio.caricati


# ------------------------------------------------------------ protezione fino alla fine della finestra di revisione
def test_non_si_cancella_prima_della_fine_della_finestra_di_revisione(amb):
    _registrazione_chiusa(amb)
    with pytest.raises(ErroreClip) as e:
        amb.archivio.elimina("m1")
    assert e.value.codice == "registrazione_protetta" and amb.archivio.ripulisci() == [] and amb.archivio.cartella("m1").exists()
    amb.ora.t += 86400 + 1
    amb.archivio.segna("m1", richiesta={"id": "r1", "scadenza": amb.ora.t + 3600})  # finestra finita, ma un moderatore ha chiesto i file
    with pytest.raises(ErroreClip) as e:
        amb.archivio.elimina("m1")
    assert e.value.codice == "registrazione_protetta"
    amb.ora.t += 3601  # scaduta anche la richiesta
    assert amb.archivio.ripulisci() == ["m1"] and not amb.archivio.cartella("m1").exists()


def test_senza_la_data_della_finestra_non_si_cancella_mai_e_in_corso_nemmeno(amb):
    amb.archivio.scrivi("m5", {"match_id": "m5", "stato": "chiusa", "finestra_fino": None, "pezzi": []})
    amb.ora.t += 10 ** 9
    with pytest.raises(ErroreClip):
        amb.archivio.elimina("m5")
    amb.archivio.scrivi("m6", {"match_id": "m6", "stato": "in_corso", "finestra_fino": 1.0, "pezzi": []})
    with pytest.raises(ErroreClip) as e:
        amb.archivio.elimina("m6")
    assert e.value.codice == "registrazione_in_corso"


def test_un_manifesto_rovinato_non_rompe_l_elenco(amb):
    _registrazione_chiusa(amb)
    (amb.archivio.radice / "m9").mkdir()
    (amb.archivio.radice / "m9" / "manifesto.json").write_text("{non json", encoding="utf-8")
    assert [m["match_id"] for m in amb.archivio.elenco()] == ["m1"]


# ------------------------------------------------------------ ffmpeg vero: pezzi veri e impronte vere
@pytest.mark.skipif(not FFMPEG, reason="serve ffmpeg")
def test_pezzi_veri_con_ffmpeg_e_impronte_che_coincidono(amb):
    r = Registrazione(amb.archivio, FFMPEG, spazio=lambda p: 10 ** 13, e_win=False, ora=amb.ora)
    r.avvia(
        "m1", "t1", "libx264", finestra_fino=amb.ora.t + 86400, segmento=2,
        ingresso_video=["-f", "lavfi", "-i", "testsrc2=size=320x180:rate=30:duration=7"],
        ingressi_audio=[["-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=7"]],
    )
    limite = time.time() + 60
    while r.attiva() and time.time() < limite:
        time.sleep(0.2)
    r.ferma()
    m = amb.archivio.leggi("m1")
    assert len(m["pezzi"]) >= 3 and m["stato"] == "chiusa"
    for p in m["pezzi"]:
        percorso = amb.archivio.cartella("m1") / p["nome"]
        assert p["byte"] == percorso.stat().st_size > 0 and p["sha256"] == hashlib.sha256(percorso.read_bytes()).hexdigest()
    assert invia_impronte(amb.archivio, "m1", amb.servizio, CONSENSO) == len(m["pezzi"])
    assert carica(amb.archivio, "m1", amb.servizio, CONSENSO) == {"esito": "ok"}


# ------------------------------------------------------------ il flusso nel modulo (match, richiesta del moderatore, scadenza)
@pytest.fixture
def modulo(tmp_path):
    ora = Orologio()
    servizio = ServizioTorneiFinto(ora)
    imp = Impostazioni(tmp_path / "cfg", None)
    imp.imposta_servizio("https://p.example")
    imp.salva_codice("dsk_prova")
    imp.imposta_clip(audio_pc="Cuffie")
    programma = Programma(imp, lambda base, codice: servizio)
    programma._clip_strumenti = SimpleNamespace(ffmpeg="ffmpeg", codificatori=lambda: {"libx264"})
    programma._spazio_libero = lambda p: 10 ** 13
    tornei = Tornei(programma, GestoreModuli(ora), ora)
    lancia = Lanciatore()
    tornei._registrazione = Registrazione(tornei.archivio(), "ffmpeg", lancia=lancia, spazio=lambda p: 10 ** 13, e_win=True, ora=ora)
    for m in ("tornei", "registrazione"):
        docs = tornei.documenti_modulo(m)
        tornei.accendi(m, docs, [(d["tipo"], d["versione"]) for d in docs], 7200)
    tornei.entra_con_codice("VOLPE-2026")
    tornei.conferma_torneo([("regolamento", "7")])
    return SimpleNamespace(ora=ora, servizio=servizio, tornei=tornei, lancia=lancia, tmp=tmp_path)


def _match(stato, **reg_extra):
    return {"match": {"id": "m1", "stato": stato, "turno": "Finale", "avversari": ["Volpi"], "registrazione": {"attiva": True, "finestra_fino": 1_000_000.0 + 86400, **reg_extra}, "punteggio": {"fonte": "manuale"}}}


def test_la_registrazione_parte_e_si_ferma_col_match_e_le_impronte_vanno_al_servizio(modulo):
    t, s = modulo.tornei, modulo.servizio
    s.match = _match("in_attesa")
    t.match_corrente()
    assert not t.registrazione_in_corso() and modulo.lancia.comandi == []
    s.match = _match("in_corso")
    t.match_corrente()
    assert t.registrazione_in_corso() and t.indicatori()["registrazione"]["in_corso"] is True and ("avvia", "m1", {"qualita": "720p30", "kbps": 4000, "tracce": ["gioco"]}) in s.chiamate
    t.match_corrente()
    assert len(modulo.lancia.comandi) == 1  # non riparte
    _pezzo(t.archivio(), "m1", 0), _pezzo(t.archivio(), "m1", 1)
    t.tick()
    assert ("m1", 0) in s.impronte and ("m1", 1) not in s.impronte
    s.match = _match("finito")
    t.match_corrente()
    assert not t.registrazione_in_corso() and ("m1", 1) in s.impronte
    assert t.archivio().leggi("m1")["stato"] == "chiusa" and t.archivio().cartella("m1").exists()


def test_senza_il_modulo_registrazione_acceso_non_si_registra_niente(modulo):
    modulo.tornei.spegni("registrazione")
    modulo.servizio.match = _match("in_corso")
    modulo.tornei.match_corrente()
    assert modulo.lancia.comandi == [] and not modulo.tornei.registrazione_in_corso()
    with pytest.raises(Exception) as e:
        modulo.tornei.registrazione_avvia(modulo.tornei.match)
    assert e.value.codice == "registrazione_spenta"


def test_se_il_servizio_non_da_la_finestra_di_revisione_non_si_registra(modulo):
    modulo.servizio.match = {"match": {"id": "m1", "stato": "in_corso", "registrazione": {"attiva": True}}}
    modulo.servizio.registrazione_avvia = lambda *a: {}
    with pytest.raises(ErroreServizio) as e:
        modulo.tornei.match_corrente()
    assert e.value.codice == "risposta_non_valida" and modulo.lancia.comandi == []


def test_la_scadenza_del_modulo_ferma_la_registrazione_ma_i_pezzi_restano(modulo):
    t, s = modulo.tornei, modulo.servizio
    s.match = _match("in_corso")
    t.match_corrente()
    _pezzo(t.archivio(), "m1", 0), _pezzo(t.archivio(), "m1", 1)
    modulo.ora.t += 7200
    assert sorted(t.controlla()) == ["registrazione", "tornei"]
    assert not t.registrazione_in_corso() and modulo.lancia.processi[0].vivo is False
    assert len(t.archivio().leggi("m1")["pezzi"]) == 2 and (t.archivio().cartella("m1") / "pezzo_000001.ts").exists()


def test_il_moderatore_chiede_e_il_giocatore_carica_solo_allora(modulo):
    t, s = modulo.tornei, modulo.servizio
    s.match = _match("in_corso")
    t.match_corrente()
    for n in range(3):
        _pezzo(t.archivio(), "m1", n)
    s.match = _match("finito")
    t.match_corrente()
    with pytest.raises(ErroreClip) as e:
        t.carica("m1")
    assert e.value.codice == "nessuna_richiesta" and not s.caricati  # niente parte da solo
    s.richiesta = {"id": "r1", "scadenza": modulo.ora.t + 3600, "motivo": "Controllo"}
    assert t.controlla_richiesta("m1")["id"] == "r1"
    assert t.registrazioni()[0]["richiesta"]["scadenza"] == modulo.ora.t + 3600 and t.registrazioni()[0]["protetta"] is True
    assert t.carica("m1") == {"esito": "ok"} and len(s.caricati) == 3
    assert t.registrazioni()[0]["caricati"] == 3


def test_le_fasi_che_il_regolamento_indica_si_caricano_senza_richiesta(modulo):
    t, s = modulo.tornei, modulo.servizio
    s.match = _match("in_corso", carica_sempre=True, carica_entro=modulo.ora.t + 7200)
    t.match_corrente()
    _pezzo(t.archivio(), "m1", 0)
    s.match = _match("finito", carica_sempre=True, carica_entro=modulo.ora.t + 7200)
    t.match_corrente()
    assert t.controlla_richiesta("m1")["id"] == "fase"
    assert t.carica("m1") == {"esito": "ok"}


def test_dopo_la_finestra_i_pezzi_si_possono_togliere(modulo):
    t, s = modulo.tornei, modulo.servizio
    s.match = _match("in_corso")
    t.match_corrente()
    _pezzo(t.archivio(), "m1", 0)
    s.match = _match("finito")
    t.match_corrente()
    with pytest.raises(ErroreClip) as e:
        t.elimina_registrazione("m1")
    assert e.value.codice == "registrazione_protetta"
    modulo.ora.t += 7 * 86400 + 1  # la finestra la dà il servizio (7 giorni nel finto)
    t.elimina_registrazione("m1")
    assert t.registrazioni() == []
