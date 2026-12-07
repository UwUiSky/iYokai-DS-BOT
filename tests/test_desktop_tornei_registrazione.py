"""
tests/test_desktop_tornei_registrazione.py
==========================================
TM voce 3 (#108, D166): la registrazione integrale resta sul PC del giocatore. Pezzi a ~720p30 e 4 Mbit/s (ffmpeg vero per i
pezzi), impronta SHA-256 di ogni pezzo chiuso mandata subito al servizio, caricamento SOLO se il servizio ha una richiesta (un moderatore o
il regolamento) verso indirizzi firmati, coda persistente e ripresa, pezzi non cancellabili prima della fine della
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
from tests.support.tornei_finto import ServizioTorneiFinto, iso

FFMPEG = shutil.which("ffmpeg")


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
    archivio = Archivio(tmp_path / "dati", ora)
    return SimpleNamespace(ora=ora, servizio=servizio, archivio=archivio, tmp=tmp_path)


def _avvia(amb, match="1", **kw):
    lancia = Lanciatore()
    r = Registrazione(amb.archivio, "ffmpeg", lancia=lancia, spazio=lambda p: 10 ** 13, e_win=True, ora=amb.ora)
    r.avvia(match, "t1", "libx264", finestra_fino=amb.ora.t + 86400, **kw)
    return r, lancia


# ------------------------------------------------------------ il comando di registrazione
def test_il_comando_e_720p30_a_4_mbit_con_una_traccia_audio_e_pezzi_da_due_minuti(amb):
    r, lancia = _avvia(amb, audio_pc="Cuffie")
    c = lancia.comandi[0]
    assert c[c.index("-vf") + 1] == "scale=-2:720" and c[c.index("-r") + 1] == "30" and c[c.index("-b:v") + 1] == "4000k"
    assert c[c.index("-segment_time") + 1] == "120" and c[-1].endswith("/pezzo_%06d.ts") and "tornei_registrazioni/1" in c[-1]
    assert c.count("dshow") == 1 and "-fps_mode:v" in c and c[c.index("-af") + 1].startswith("aresample=async=1")


def test_il_microfono_si_registra_solo_se_la_persona_lo_sceglie(modulo):
    t, lancia = modulo.tornei, modulo.lancia
    modulo.imp.imposta_clip(audio_pc="Cuffie", microfono="Microfono USB")
    t.registrazione_avvia(1)  # di base no
    assert lancia.comandi[0].count("dshow") == 1
    t.registrazione_ferma()
    t.registrazione_avvia(2, microfono_accettato=True)
    assert lancia.comandi[1].count("dshow") == 2
    t.registrazione_ferma()
    modulo.imp.imposta_clip(microfono="")  # senza un microfono scelto nelle clip non c'è niente da registrare
    t.registrazione_avvia(3, microfono_accettato=True)
    assert lancia.comandi[2].count("dshow") == 1
    assert not any(c[0] in ("avvia", "registrazione_avvia") for c in modulo.servizio.chiamate)  # al servizio nessuna chiamata per partire


def test_senza_windows_non_si_registra(amb):
    r = Registrazione(amb.archivio, "ffmpeg", e_win=False, ora=amb.ora)
    with pytest.raises(ErroreClip) as e:
        r.avvia("1", "t1", "libx264", finestra_fino=amb.ora.t + 100)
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
        poco.avvia("1", "t1", "libx264", finestra_fino=1.0, audio_pc="Cuffie")
    assert e.value.codice == "spazio_insufficiente" and not amb.archivio.leggi("1")
    ok = Registrazione(amb.archivio, "ffmpeg", lancia=Lanciatore(), spazio=lambda p: 10 ** 13, e_win=True, ora=amb.ora)
    with pytest.raises(ErroreClip) as e:
        ok.avvia("1", "t1", "libx264", finestra_fino=1.0, audio_pc="Cuffie", tetto_gb=1)
    assert e.value.codice == "tetto_registrazioni" and not amb.archivio.leggi("1")
    _pezzo(amb.archivio, "vecchio", 0, b"x" * 1000)
    assert amb.archivio.usato() >= 1000


def test_una_registrazione_gia_fatta_non_si_sovrascrive(amb):
    r, _ = _avvia(amb)
    _pezzo(amb.archivio, "1", 0)
    r.tick(), r.ferma()
    with pytest.raises(ErroreClip) as e:
        _avvia(amb)
    assert e.value.codice == "registrazione_in_corso"


# ------------------------------------------------------------ pezzi, impronte e coda persistente
def test_ogni_pezzo_chiuso_ha_la_sua_impronta_e_l_ultimo_resta_aperto(amb):
    r, _ = _avvia(amb)
    _pezzo(amb.archivio, "1", 0)
    assert r.tick() == []  # l'unico pezzo è ancora in scrittura
    _pezzo(amb.archivio, "1", 1)
    nuovi = r.tick()
    assert [p["indice"] for p in nuovi] == [0] and nuovi[0]["sha256"] == hashlib.sha256((amb.archivio.cartella("1") / "pezzo_000000.ts").read_bytes()).hexdigest()
    assert r.tick() == []  # già noto
    _pezzo(amb.archivio, "1", 2)
    r.ferma()
    m = amb.archivio.leggi("1")
    assert [p["indice"] for p in m["pezzi"]] == [0, 1, 2] and m["stato"] == "chiusa" and not r.attiva()
    # la coda è su disco: un altro Archivio (un altro avvio del programma) la ritrova
    assert Archivio(amb.tmp / "dati", amb.ora).leggi("1")["pezzi"][2]["sha256"] == sha256_file(amb.archivio.cartella("1") / "pezzo_000002.ts")


def test_le_impronte_partono_al_servizio_e_senza_rete_si_riprova(amb):
    r, _ = _avvia(amb)
    for n in range(3):
        _pezzo(amb.archivio, "1", n)
    r.tick()
    assert invia_impronte(amb.archivio, "1", amb.servizio) == 2  # il terzo è ancora aperto
    vero = amb.servizio.ac_impronta
    amb.servizio.ac_impronta = lambda *a: (_ for _ in ()).throw(ErroreServizio("rete_non_raggiungibile"))
    r.ferma()
    assert invia_impronte(amb.archivio, "1", amb.servizio) == 0
    assert [p["impronta_inviata"] for p in amb.archivio.leggi("1")["pezzi"]] == [True, True, False]
    amb.servizio.ac_impronta = vero
    assert invia_impronte(amb.archivio, "1", amb.servizio) == 1 and invia_impronte(amb.archivio, "1", amb.servizio) == 0
    assert set(amb.servizio.impronte) == {(1, 0), (1, 1), (1, 2)}
    assert all(len(v) == 64 for v in amb.servizio.impronte.values())  # solo l'impronta: dati minuscoli


def _registrazione_chiusa(amb, match="1", pezzi=3):
    r, _ = _avvia(amb, match)
    for n in range(pezzi):
        _pezzo(amb.archivio, match, n)
    r.ferma()
    invia_impronte(amb.archivio, match, amb.servizio)
    return r


# ------------------------------------------------------------ caricamento solo a richiesta, ripresa, impronte
def test_il_caricamento_riprende_dal_primo_pezzo_mancante_e_il_servizio_confronta_le_impronte(amb):
    _registrazione_chiusa(amb)
    amb.servizio.errore_url = None
    chiamate = []
    vero = amb.servizio.carica_a_url_firmato

    def instabile(url, percorso, avanzamento=None, intestazioni=None):
        chiamate.append(url)
        if len(chiamate) == 2:
            raise ErroreServizio("rete_non_raggiungibile")
        return vero(url, percorso, None, intestazioni)

    amb.servizio.carica_a_url_firmato = instabile
    with pytest.raises(ErroreServizio):
        carica(amb.archivio, "1", amb.servizio)
    assert [p["caricato"] for p in amb.archivio.leggi("1")["pezzi"]] == [True, False, False]  # la coda ricorda cosa è partito
    visti = []
    esito = carica(Archivio(amb.tmp / "dati", amb.ora), "1", amb.servizio, avanzamento=lambda f, t: visti.append((f, t)))
    assert esito == {"esito": "completata"} and visti == [(2, 3), (3, 3)]
    assert [u.split("?")[0].rsplit("/", 1)[1] for u in chiamate] == ["0", "1", "1", "2"]  # il pezzo 0 non si ricarica
    assert amb.archivio.leggi("1")["completata"] is True
    assert amb.servizio.caricati == {k: v for k, v in amb.servizio.impronte.items()}  # il caricato coincide con l'impronta
    assert amb.archivio.cartella("1").exists()  # i pezzi restano anche dopo il caricamento (finestra di revisione)


def test_un_pezzo_cambiato_dopo_l_impronta_non_parte(amb):
    _registrazione_chiusa(amb)
    (amb.archivio.cartella("1") / "pezzo_000001.ts").write_bytes(b"modificato di nascosto")
    with pytest.raises(ErroreClip) as e:
        carica(amb.archivio, "1", amb.servizio)
    assert e.value.codice == "pezzo_modificato" and e.value.extra == {"indice": 1}
    assert not any(c[0] == "caricamento" and c[2] == 1 for c in amb.servizio.chiamate)  # il pezzo cambiato non è nemmeno dichiarato
    # stessa dimensione, contenuto diverso: l'impronta lo vede
    percorso = amb.archivio.cartella("1") / "pezzo_000001.ts"
    originale = bytearray(percorso.read_bytes())
    nuovo = bytes([originale[0] ^ 1]) + bytes(originale[1:])
    percorso.write_bytes(nuovo)
    with pytest.raises(ErroreClip) as e:
        carica(amb.archivio, "1", amb.servizio)
    assert e.value.codice == "pezzo_modificato"


def test_un_pezzo_cancellato_o_una_registrazione_in_corso_non_si_caricano(amb):
    _registrazione_chiusa(amb)
    (amb.archivio.cartella("1") / "pezzo_000000.ts").unlink()
    with pytest.raises(ErroreClip) as e:
        carica(amb.archivio, "1", amb.servizio)
    assert e.value.codice == "file_mancante"
    r, _ = _avvia(amb, "2")
    with pytest.raises(ErroreClip) as e:
        carica(amb.archivio, "2", amb.servizio)
    assert e.value.codice in ("registrazione_in_corso", "file_mancante")


def test_il_caricamento_si_puo_fermare(amb):
    _registrazione_chiusa(amb)

    class Fermati:
        def is_set(self):
            return True

    with pytest.raises(ErroreClip) as e:
        carica(amb.archivio, "1", amb.servizio, fermati=Fermati())
    assert e.value.codice == "caricamento_interrotto" and not amb.servizio.caricati


# ------------------------------------------------------------ protezione fino alla fine della finestra di revisione
def test_non_si_cancella_prima_della_fine_della_finestra_di_revisione(amb):
    _registrazione_chiusa(amb)
    with pytest.raises(ErroreClip) as e:
        amb.archivio.elimina("1")
    assert e.value.codice == "registrazione_protetta" and amb.archivio.ripulisci() == [] and amb.archivio.cartella("1").exists()
    amb.ora.t += 86400 + 1
    amb.archivio.segna("1", richiesta={"id": "r1", "scadenza": amb.ora.t + 3600})  # finestra finita, ma un moderatore ha chiesto i file
    with pytest.raises(ErroreClip) as e:
        amb.archivio.elimina("1")
    assert e.value.codice == "registrazione_protetta"
    amb.ora.t += 3601  # scaduta anche la richiesta
    assert amb.archivio.ripulisci() == ["1"] and not amb.archivio.cartella("1").exists()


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
    assert [m["match_id"] for m in amb.archivio.elenco()] == ["1"]


# ------------------------------------------------------------ ffmpeg vero: pezzi veri e impronte vere
@pytest.mark.skipif(not FFMPEG, reason="serve ffmpeg")
def test_pezzi_veri_con_ffmpeg_e_impronte_che_coincidono(amb):
    r = Registrazione(amb.archivio, FFMPEG, spazio=lambda p: 10 ** 13, e_win=False, ora=amb.ora)
    r.avvia(
        "1", "t1", "libx264", finestra_fino=amb.ora.t + 86400, segmento=2,
        ingresso_video=["-f", "lavfi", "-i", "testsrc2=size=320x180:rate=30:duration=7"],
        ingressi_audio=[["-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=7"]],
    )
    limite = time.time() + 60
    while r.attiva() and time.time() < limite:
        time.sleep(0.2)
    r.ferma()
    m = amb.archivio.leggi("1")
    assert len(m["pezzi"]) >= 3 and m["stato"] == "chiusa"
    for p in m["pezzi"]:
        percorso = amb.archivio.cartella("1") / p["nome"]
        assert p["byte"] == percorso.stat().st_size > 0 and p["sha256"] == hashlib.sha256(percorso.read_bytes()).hexdigest()
    assert invia_impronte(amb.archivio, "1", amb.servizio) == len(m["pezzi"])
    assert carica(amb.archivio, "1", amb.servizio) == {"esito": "completata"}


def test_un_pezzo_che_il_servizio_dice_diverso_non_si_segna_caricato(amb):
    _registrazione_chiusa(amb)
    amb.servizio.impronte[(1, 1)] = "f" * 64  # in partita il servizio aveva un'altra impronta
    with pytest.raises(ErroreClip) as e:
        carica(amb.archivio, "1", amb.servizio)
    assert e.value.codice == "caricamento_diverso" and e.value.extra == {"indice": 1}
    assert [p["caricato"] for p in amb.archivio.leggi("1")["pezzi"]] == [True, False, False] and amb.archivio.leggi("1")["completata"] is False


def test_senza_destinazione_nel_servizio_i_pezzi_restano_e_si_dice_chiaro(amb):
    _registrazione_chiusa(amb)

    def manca(match, numero, byte, sha256):
        raise ErroreServizio("destinazione_non_disponibile", 404)

    amb.servizio.ac_destinazione = manca
    with pytest.raises(ErroreServizio) as e:
        carica(amb.archivio, "1", amb.servizio)
    assert e.value.codice == "destinazione_non_disponibile" and not any(p["caricato"] for p in amb.archivio.leggi("1")["pezzi"])


# ------------------------------------------------------------ il flusso nel modulo (match attivo, richiesta del servizio, scadenza)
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
    tornei.accendi("tornei", 7200)
    tornei.tornei_della_persona()
    tornei.scegli_torneo(5)
    tornei.conferma_torneo("v7")
    tornei.accendi_registrazione("v7", 7200)
    return SimpleNamespace(ora=ora, servizio=servizio, tornei=tornei, lancia=lancia, tmp=tmp_path, imp=imp)


def _match(modulo, id=1):
    modulo.servizio.tornei[0]["match_attivo"] = id


def test_la_registrazione_parte_e_si_ferma_col_match_e_le_impronte_vanno_al_servizio(modulo):
    t, s = modulo.tornei, modulo.servizio
    t.match_corrente()
    assert not t.registrazione_in_corso() and modulo.lancia.comandi == []  # nessun match: niente da registrare
    _match(modulo)
    t.match_corrente()
    assert t.registrazione_in_corso() and t.indicatori()["registrazione"]["in_corso"] is True
    t.match_corrente()
    assert len(modulo.lancia.comandi) == 1  # non riparte
    _pezzo(t.archivio(), "1", 0), _pezzo(t.archivio(), "1", 1)
    t.tick()
    assert (1, 0) in s.impronte and (1, 1) not in s.impronte
    _match(modulo, None)
    t.match_corrente()
    assert not t.registrazione_in_corso() and (1, 1) in s.impronte
    m = t.archivio().leggi("1")
    assert m["stato"] == "chiusa" and t.archivio().cartella("1").exists()
    assert m["finestra_fino"] == modulo.ora.t + 30 * 86400  # il servizio non dà la fine della revisione: 30 giorni sul PC


def test_non_si_registra_di_nuovo_un_match_gia_registrato(modulo):
    t = modulo.tornei
    _match(modulo)
    t.match_corrente()
    _pezzo(t.archivio(), "1", 0)
    t.registrazione_ferma()
    t.match_corrente()
    assert len(modulo.lancia.comandi) == 1 and not t.registrazione_in_corso()


def test_senza_il_modulo_registrazione_acceso_non_si_registra_niente(modulo):
    modulo.tornei.spegni("registrazione")
    _match(modulo)
    modulo.tornei.match_corrente()
    assert modulo.lancia.comandi == [] and not modulo.tornei.registrazione_in_corso()
    with pytest.raises(Exception) as e:
        modulo.tornei.registrazione_avvia(1)
    assert e.value.codice == "registrazione_spenta"


def test_la_scadenza_del_modulo_ferma_la_registrazione_ma_i_pezzi_restano(modulo):
    t = modulo.tornei
    _match(modulo)
    t.match_corrente()
    _pezzo(t.archivio(), "1", 0), _pezzo(t.archivio(), "1", 1)
    modulo.ora.t += 7200
    assert sorted(t.controlla()) == ["registrazione", "tornei"]
    t.chiudi_pendenti()  # ffmpeg si ferma nel filo di lavoro, non dove scade il modulo (DK1 voce 3)
    assert not t.registrazione_in_corso() and modulo.lancia.processi[0].vivo is False
    assert len(t.archivio().leggi("1")["pezzi"]) == 2 and (t.archivio().cartella("1") / "pezzo_000001.ts").exists()


def _chiusa_con_pezzi(modulo, n=3):
    t = modulo.tornei
    _match(modulo)
    t.match_corrente()
    for i in range(n):
        _pezzo(t.archivio(), "1", i)
    _match(modulo, None)
    t.match_corrente()


def test_il_servizio_chiede_e_il_giocatore_carica_solo_allora(modulo):
    t, s = modulo.tornei, modulo.servizio
    _chiusa_con_pezzi(modulo)
    assert t.controlla_richiesta("1") is None
    with pytest.raises(ErroreClip) as e:
        t.carica("1")
    assert e.value.codice == "nessuna_richiesta" and not s.caricati  # niente parte da solo
    s.richiesta = {"match": 1, "stato": "in_attesa", "problema": "", "scade_il": iso(modulo.ora.t + 3600), "motivo": "regolamento", "pezzi_attesi": 3}
    r = t.controlla_richiesta("1")
    assert r["stato"] == "in_attesa" and r["scadenza"] == modulo.ora.t + 3600 and r["motivo"] == "regolamento"
    assert t.registrazioni()[0]["richiesta"]["scadenza"] == modulo.ora.t + 3600 and t.registrazioni()[0]["protetta"] is True
    assert t.carica("1") == {"esito": "completata"} and len(s.caricati) == 3
    assert t.registrazioni()[0]["caricati"] == 3


def test_ogni_minuto_il_programma_chiede_se_c_e_una_richiesta(modulo):
    t, s = modulo.tornei, modulo.servizio
    _chiusa_con_pezzi(modulo)
    s.richiesta = {"match": 1, "stato": "in_attesa", "problema": "", "scade_il": iso(modulo.ora.t + 3600), "motivo": "controllo"}
    t.tick()
    assert t.archivio().leggi("1")["richiesta"]["stato"] == "in_attesa"
    chiamate = len([c for c in s.chiamate if c[0] == "richiesta"])
    t.tick()
    assert len([c for c in s.chiamate if c[0] == "richiesta"]) == chiamate  # non prima di un minuto
    modulo.ora.t += 61
    t.tick()
    assert len([c for c in s.chiamate if c[0] == "richiesta"]) == chiamate + 1


def test_una_richiesta_gia_chiusa_non_si_carica_e_una_segnalata_si_vede(modulo):
    t, s = modulo.tornei, modulo.servizio
    _chiusa_con_pezzi(modulo)
    s.richiesta = {"match": 1, "stato": "segnalata", "problema": "scaduta", "scade_il": iso(modulo.ora.t - 10), "motivo": "x"}
    assert t.controlla_richiesta("1")["stato"] == "segnalata"
    with pytest.raises(ErroreClip) as e:
        t.carica("1")
    assert e.value.codice == "nessuna_richiesta"
    s.richiesta = {"match": 1, "stato": "completata", "problema": "", "scade_il": iso(modulo.ora.t + 10), "motivo": "x"}
    t.controlla_richiesta("1")
    assert t.archivio().leggi("1")["completata"] is True
    s.richiesta = {"match": 1, "stato": "boh", "scade_il": iso(modulo.ora.t)}
    with pytest.raises(ErroreServizio):
        t.controlla_richiesta("1")


def test_la_registrazione_non_si_carica_con_il_modulo_spento(modulo):
    t, s = modulo.tornei, modulo.servizio
    _chiusa_con_pezzi(modulo)
    s.richiesta = {"match": 1, "stato": "in_attesa", "problema": "", "scade_il": iso(modulo.ora.t + 3600), "motivo": "x"}
    t.controlla_richiesta("1")
    t.spegni("registrazione")
    with pytest.raises(ErroreClip) as e:
        t.carica("1")
    assert e.value.codice == "registrazione_spenta" and not s.caricati  # l'accensione chiede il consenso, anche per caricare


def test_i_pezzi_non_si_tolgono_con_una_richiesta_aperta_e_dopo_la_finestra_si_possono_togliere(modulo):
    t, s = modulo.tornei, modulo.servizio
    _chiusa_con_pezzi(modulo)
    with pytest.raises(ErroreClip) as e:
        t.elimina_registrazione("1")
    assert e.value.codice == "registrazione_protetta"
    modulo.ora.t += 30 * 86400 + 1
    s.richiesta = {"match": 1, "stato": "in_attesa", "problema": "", "scade_il": iso(modulo.ora.t + 3600), "motivo": "x"}
    t.controlla_richiesta("1")
    with pytest.raises(ErroreClip):
        t.elimina_registrazione("1")  # finestra finita ma c'è una richiesta ancora aperta
    modulo.ora.t += 3601
    t.elimina_registrazione("1")
    assert t.registrazioni() == []


# ------------------------------------------------------------ dettagli del match, finestra vera, classifica in diretta (D167)
AVV = "222222222222222222"
COMP = "333333333333333333"


def _dettagli(modulo, match=1, microfono="facoltativo", fine=None, definitiva=False, avversari=None):
    modulo.servizio.dettagli = {
        "match": match, "microfono": microfono, "previsto_il": None,
        "avversari": [{"id": AVV, "nome": "Kitsune"}] if avversari is None else avversari,
        "revisione": {"giorni": 30, "fine": iso(fine if fine is not None else modulo.ora.t + 30 * 86400), "definitiva": definitiva},
    }


def test_l_avversario_arriva_dal_servizio_e_il_punteggio_del_gioco_parte_senza_id_a_mano(modulo):
    t, s = modulo.tornei, modulo.servizio
    _dettagli(modulo)
    _match(modulo)
    t.match_corrente()
    assert t.avversario_id == int(AVV) and t.nome_avversario() == "Kitsune"
    t._punteggio_ufficiale({"nome_fonte": "cs2_gsi", "lato": "ct", "mio": 13, "avversario": 9, "payload": {"map": {}}})
    assert t.errore_punteggio is None and s.risultati[0]["squadre"] == {"ct": 111111111111111111, "t": int(AVV)}


def test_un_punteggio_arrivato_prima_dei_dettagli_parte_appena_si_sa_l_avversario(modulo):
    t, s = modulo.tornei, modulo.servizio
    _match(modulo)
    t.match_corrente()  # il servizio non risponde (404): niente avversario
    assert t.avversario_id is None
    t._punteggio_ufficiale({"nome_fonte": "cs2_gsi", "lato": "t", "mio": 5, "avversario": 13, "payload": {"map": {}}})
    assert t.errore_punteggio == "avversario_sconosciuto" and s.risultati == []
    _dettagli(modulo)
    modulo.ora.t += 301  # i dettagli si riprovano dopo qualche minuto, non a ogni giro
    t.match_corrente()
    assert s.risultati and s.risultati[0]["squadre"] == {"t": 111111111111111111, "ct": int(AVV)} and t.finale_in_attesa is None


def test_i_dettagli_non_si_chiedono_a_ogni_giro_e_un_match_nuovo_li_butta(modulo):
    t = modulo.tornei
    _dettagli(modulo)
    _match(modulo)
    for _ in range(3):
        t.match_corrente()
    assert len([c for c in modulo.servizio.chiamate if c[0] == "match"]) == 1
    modulo.ora.t += 301
    t.match_corrente()
    assert len([c for c in modulo.servizio.chiamate if c[0] == "match"]) == 2
    _match(modulo, 2)
    _dettagli(modulo, match=2, avversari=[{"id": COMP, "nome": "Tanuki"}])
    t.match_corrente()
    assert t.avversario_id == int(COMP) and t.dettagli["match"] == 2  # l'avversario di prima non vale più


def test_dettagli_storti_si_scartano_senza_rompere_il_giro(modulo):
    t = modulo.tornei
    _match(modulo)
    for storto in ({"match": 1, "microfono": "boh", "avversari": [], "revisione": {}}, {"match": 9, "microfono": "vietato", "avversari": [], "revisione": {"fine": iso(5)}},
                   {"match": 1, "microfono": "vietato", "avversari": [{"id": "../x", "nome": "x"}], "revisione": {"fine": iso(5)}}, {"match": 1}):
        modulo.servizio.dettagli = storto
        modulo.ora.t += 301
        t.match_corrente()
        assert t.dettagli is None and t.avversario_id is None


def test_la_regola_del_microfono_la_decide_il_torneo_ma_serve_sempre_la_scelta_della_persona(modulo):
    t, lancia = modulo.tornei, modulo.lancia
    modulo.imp.imposta_clip(audio_pc="Cuffie", microfono="Microfono USB")
    # «richiesto» senza la scelta della persona: niente microfono (consenso); decidono i moderatori
    for n, (regola, scelto, atteso) in enumerate([("richiesto", False, 1), ("richiesto", True, 2), ("vietato", True, 1), ("facoltativo", True, 2), ("facoltativo", False, 1)], 1):
        _dettagli(modulo, match=n, microfono=regola)
        t.dettagli = None
        t._ultimi_dettagli = 0.0
        _match(modulo, n)
        t.microfono_accettato = scelto
        t.match_corrente()
        assert lancia.comandi[-1].count("dshow") == atteso, (regola, scelto)
        t.registrazione_ferma()


def test_senza_microfono_impostato_nemmeno_il_torneo_che_lo_vuole_lo_accende(modulo):
    t, lancia = modulo.tornei, modulo.lancia
    modulo.imp.imposta_clip(audio_pc="Cuffie", microfono="")
    _dettagli(modulo, microfono="richiesto")
    _match(modulo)
    t.match_corrente()
    assert lancia.comandi[0].count("dshow") == 1


def test_i_pezzi_restano_fino_alla_fine_vera_della_finestra_e_questa_si_aggiorna(modulo):
    t, s = modulo.tornei, modulo.servizio
    fine = modulo.ora.t + 45 * 86400
    _dettagli(modulo, fine=fine)
    _match(modulo)
    t.match_corrente()
    assert t.archivio().leggi("1")["finestra_fino"] == fine  # non i 30 giorni fissi di prima
    t.registrazione_ferma()
    # il torneo non è chiuso: la data scorre in avanti, mai indietro
    _dettagli(modulo, fine=fine + 86400)
    s.richiesta = None
    t.controlla_richiesta("1")
    assert t.archivio().leggi("1")["finestra_fino"] == fine + 86400
    _dettagli(modulo, fine=fine - 86400)
    t.controlla_richiesta("1")
    assert t.archivio().leggi("1")["finestra_fino"] == fine + 86400
    # chiuso: la data vera, anche se più corta
    _dettagli(modulo, fine=fine - 10 * 86400, definitiva=True)
    t.controlla_richiesta("1")
    assert t.archivio().leggi("1")["finestra_fino"] == fine - 10 * 86400


def test_senza_dettagli_restano_i_trenta_giorni_di_prima(modulo):
    from desktop.iyokai_desktop.tornei import RETENZIONE_GIORNI

    t = modulo.tornei
    _match(modulo)
    t.match_corrente()
    assert t.archivio().leggi("1")["finestra_fino"] == modulo.ora.t + RETENZIONE_GIORNI * 86400


def test_il_pezzo_chiede_la_destinazione_con_peso_e_impronta_e_porta_le_intestazioni_firmate(amb):
    _registrazione_chiusa(amb)
    carica(amb.archivio, "1", amb.servizio)
    dest = [c for c in amb.servizio.chiamate if c[0] == "destinazione"]
    pezzi = amb.archivio.leggi("1")["pezzi"]
    assert [(c[2], c[3], c[4]) for c in dest] == [(p["indice"], p["byte"], p["sha256"]) for p in pezzi]
    assert all(c[2] == {"x-amz-checksum-sha256": "AAAA"} for c in amb.servizio.chiamate if c[0] == "carica")


# ------------------------------------------------------------ classifica: diretta e ripiego con ETag
def _classifica(etag, punti=6):
    return {"torneo": "Coppa Volpe", "formato": "girone", "etag": etag, "righe": [{"giocatore": "111111111111111111", "nome": "Volpe", "giocati": 2, "vittorie": 2, "pareggi": 0, "sconfitte": 0, "punti": punti, "differenza": 4}]}


def _aspetta(t):
    if t._diretta is not None:
        t._diretta.join(5)


def test_la_classifica_arriva_in_diretta_e_senza_polling(modulo):
    t, s = modulo.tornei, modulo.servizio
    s.eventi_diretta = [_classifica("e1"), _classifica("e2", 9)]
    t.classifica()
    _aspetta(t)
    assert t.classifica()["etag"] == "e2" and t.classifica()["righe"][0]["nome"] == "Volpe"
    assert [c[0] for c in s.chiamate if c[0] in ("diretta", "classifica")].count("diretta") == 1


def test_se_la_diretta_cade_si_va_a_polling_con_l_etag_e_si_riprova_dopo_un_minuto(modulo):
    t, s = modulo.tornei, modulo.servizio
    s.errore_diretta = ErroreServizio("troppe_connessioni", 429)
    s.classifica_dati = _classifica("e1")
    primo = t.classifica()
    _aspetta(t)
    assert primo["etag"] == "e1"
    modulo.ora.t += 31
    assert t.classifica() is primo  # 304: la stessa
    ultima = [c for c in s.chiamate if c[0] == "classifica"][-1]
    assert ultima[2] == "e1"
    assert len([c for c in s.chiamate if c[0] == "diretta"]) == 1  # non si riprova subito
    modulo.ora.t += 61
    s.errore_diretta = None
    s.eventi_diretta = [_classifica("e5", 12)]
    t.classifica()
    _aspetta(t)
    assert t.classifica()["etag"] == "e5" and len([c for c in s.chiamate if c[0] == "diretta"]) == 2


def test_un_evento_storto_o_di_un_altro_torneo_non_cambia_la_classifica(modulo):
    t = modulo.tornei
    modulo.servizio.classifica_dati = _classifica("e1")
    t.classifica()
    _aspetta(t)
    t._evento_diretta(99, _classifica("zzz"))
    with pytest.raises(ErroreServizio):
        t._evento_diretta(5, {"righe": "no"})
    assert t._classifica["etag"] == "e1"


def test_spegnendo_il_modulo_la_diretta_si_ferma(modulo):
    t = modulo.tornei
    modulo.servizio.classifica_dati = _classifica("e1")
    t.classifica()
    fermati = t._diretta_ferma
    t.spegni("tornei")
    assert fermati.is_set() and t._diretta is None and t._classifica is None
