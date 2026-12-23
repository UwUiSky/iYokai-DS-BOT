"""
tests/test_desktop_tornei_sessione.py
=====================================
Registrazione cifrata dell'intera sessione nel Desktop (D197, TR1): pezzi cifrati con la chiave del servizio (mai su disco), catena e firma uguali
a quelle del bot, file in chiaro cancellati, dichiarazione e caricamento con riprese dopo un'interruzione o un riavvio, chiusura e pulizia.
"""

import base64
import hashlib
import json

import pytest

from core import tornei_sessione_logic as L
from desktop.iyokai_desktop import tornei_sessione as D
from desktop.iyokai_desktop.clip import ErroreClip
from desktop.iyokai_desktop.servizio import ErroreServizio

CHIAVE = bytes(range(32))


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


class ServizioFinto:
    def __init__(self):
        self.chiamate, self.pezzi, self.caricati, self.chiusa = [], {}, {}, False
        self.sessione, self.rete = 7, True

    def ac_sessione_avvia(self, torneo):
        self.chiamate.append("avvia")
        ultimo = max(self.pezzi, default=-1)
        return {"sessione": self.sessione, "chiave": base64.b64encode(CHIAVE).decode(), "ultimo_numero": ultimo,
                "ultima_catena": self.pezzi[ultimo]["catena"] if self.pezzi else L.CATENA_INIZIALE}

    def _rete(self):
        if not self.rete:
            raise ErroreServizio("rete_non_raggiungibile")

    def ac_sessione_pezzo(self, d):
        self._rete()
        self.pezzi[d["numero"]] = d
        return "ok"

    def ac_sessione_destinazione(self, sessione, numero):
        self._rete()
        return {"url": f"https://x/{numero}", "intestazioni": {}}

    def carica_a_url_firmato(self, url, percorso, avanzamento=None, intestazioni=None):
        self._rete()
        self.caricati[int(url.rsplit("/", 1)[1])] = open(percorso, "rb").read()

    def ac_sessione_chiudi(self, sessione):
        self._rete()
        self.chiusa = True
        return {}


@pytest.fixture
def mondo(tmp_path):
    srv = ServizioFinto()
    processi = []

    def lancia(comando, registro):
        processi.append(ProcessoFinto())
        return processi[-1]

    def nuova():
        return D.SessioneRegistrata(tmp_path, lambda: srv, 5, "ffmpeg", lancia=lancia, spazio=lambda p: 10 ** 13, e_win=True)

    return srv, nuova, processi, tmp_path


def _pezzo(s, corsa, n, dati):
    cartella = s._archivio.cartella(f"s5-{corsa}")
    cartella.mkdir(parents=True, exist_ok=True)
    (cartella / f"pezzo_{n:06d}.ts").write_bytes(dati)


def test_catena_e_firma_sono_quelle_del_bot():
    sha = hashlib.sha256(b"x").hexdigest()
    assert D.catena_successiva(D.CATENA_INIZIALE, 3, sha) == L.catena_successiva(L.CATENA_INIZIALE, 3, sha)
    assert D.firma_catena(CHIAVE, 7, 3, sha) == L.firma_catena(CHIAVE, 7, 3, sha)
    assert D.CATENA_INIZIALE == L.CATENA_INIZIALE


def test_i_pezzi_si_cifrano_non_si_leggono_senza_la_chiave_e_non_si_spostano(tmp_path):
    origine = tmp_path / "p.ts"
    origine.write_bytes(b"video in chiaro" * 100)
    dest = tmp_path / "p.enc"
    D.cifra_file(CHIAVE, 7, 0, origine, dest)
    dati = dest.read_bytes()
    assert b"video in chiaro" not in dati and dati.startswith(D.INTESTAZIONE)
    assert D.decifra_bytes(CHIAVE, 7, 0, dati) == origine.read_bytes()
    from cryptography.exceptions import InvalidTag
    for chiave, sessione, numero, d in ((bytes(32), 7, 0, dati), (CHIAVE, 8, 0, dati), (CHIAVE, 7, 1, dati), (CHIAVE, 7, 0, dati[:-1] + bytes([dati[-1] ^ 1]))):
        with pytest.raises(InvalidTag):
            D.decifra_bytes(chiave, sessione, numero, d)
    with pytest.raises(ErroreClip):
        D.decifra_bytes(CHIAVE, 7, 0, b"niente")


def test_giro_intero_cifra_cancella_il_chiaro_dichiara_e_carica_in_ordine(mondo):
    srv, nuova, processi, base = mondo
    s = nuova()
    s.avvia("libx264")
    assert srv.chiamate == ["avvia"] and s.attiva()
    _pezzo(s, 1, 0, b"uno" * 50)
    _pezzo(s, 1, 1, b"due" * 50)
    _pezzo(s, 1, 2, b"tre in scrittura")
    assert s.tick() == 2  # l'ultimo è ancora in scrittura
    assert sorted(srv.pezzi) == [0, 1] and sorted(srv.caricati) == [0, 1]
    assert D.decifra_bytes(CHIAVE, 7, 1, srv.caricati[1]) == b"due" * 50
    cartella = s._archivio.cartella("s5-1")
    assert sorted(p.name for p in cartella.glob("pezzo_*.ts")) == ["pezzo_000002.ts"]  # il chiaro dei pezzi chiusi non c'è più
    assert not list(s.cartella.glob("*.enc"))  # caricati: sul PC non servono più
    # la catena che vede il servizio torna con le regole del bot
    righe = [{"numero": n, "sha256": srv.pezzi[n]["sha256"], "catena": srv.pezzi[n]["catena"], "firma": srv.pezzi[n]["firma"]} for n in (0, 1)]
    assert L.controlla_catena(righe, CHIAVE, 7)["ok"] is True
    assert srv.pezzi[0]["sha256"] == hashlib.sha256(srv.caricati[0]).hexdigest()
    # la chiave non è su disco, in nessun file
    for f in base.rglob("*"):
        if f.is_file() and f.suffix in (".json", ".enc", ".ts"):
            assert CHIAVE not in f.read_bytes() and base64.b64encode(CHIAVE) not in f.read_bytes()


def test_senza_rete_si_riprende_dal_primo_mancante(mondo):
    srv, nuova, _, _ = mondo
    s = nuova()
    s.avvia("libx264")
    srv.rete = False
    _pezzo(s, 1, 0, b"a" * 40)
    _pezzo(s, 1, 1, b"b" * 40)
    _pezzo(s, 1, 2, b"c")
    assert s.tick() == 2 and srv.pezzi == {} and s.da_caricare() == 2  # cifrati e in catena anche senza rete
    assert len(list(s.cartella.glob("*.enc"))) == 2
    srv.rete = True
    s.tick()
    assert sorted(srv.caricati) == [0, 1] and s.da_caricare() == 0


def test_dopo_un_riavvio_la_sessione_riprende_con_la_stessa_catena_e_cifra_il_chiaro_rimasto(mondo):
    srv, nuova, processi, _ = mondo
    s = nuova()
    s.avvia("libx264")
    _pezzo(s, 1, 0, b"prima" * 20)
    _pezzo(s, 1, 1, b"fine corsa")
    s.tick()
    ultimo = s.stato["ultima_catena"]
    processi[-1].vivo = False  # il PC si spegne: `pezzo_000001.ts` resta in chiaro
    s2 = nuova()  # nuovo avvio del programma: niente in memoria
    assert s2.stato["ultima_catena"] == ultimo and s2._chiave is None
    s2.avvia("libx264")
    assert s2._chiave == CHIAVE and s2.stato["corse"] == 2
    s2.tick()
    assert sorted(srv.pezzi) == [0, 1]  # il pezzo rimasto in chiaro è stato cifrato e messo in catena dopo il primo
    assert srv.pezzi[1]["catena"] == L.catena_successiva(srv.pezzi[0]["catena"], 1, srv.pezzi[1]["sha256"])
    assert not list(s2._archivio.cartella("s5-1").glob("pezzo_*.ts"))


def test_chiusura_ferma_cifra_l_ultimo_carica_e_chiude(mondo):
    srv, nuova, processi, _ = mondo
    s = nuova()
    s.avvia("libx264")
    _pezzo(s, 1, 0, b"ultimo pezzo")
    esito = s.chiudi()
    assert not processi[-1].vivo and esito == {"pezzi": 1, "da_caricare": 0} and srv.chiusa and s.chiusa()
    assert s.ripulisci() and not s.cartella.exists()
    with pytest.raises(ErroreClip):
        s.avvia("libx264")  # una sessione chiusa non riparte


def test_senza_rete_la_chiusura_non_si_segna_e_si_riprova(mondo):
    srv, nuova, _, _ = mondo
    s = nuova()
    s.avvia("libx264")
    _pezzo(s, 1, 0, b"x" * 30)
    srv.rete = False
    esito = s.chiudi()
    assert esito["da_caricare"] == 1 and not s.chiusa() and not srv.chiusa
    assert not s.ripulisci() and (s.cartella / "000000.enc").exists()
    srv.rete = True
    assert nuova().chiudi()["da_caricare"] == 0 and srv.chiusa


def test_un_pezzo_cambiato_sul_disco_non_parte(mondo):
    srv, nuova, _, _ = mondo
    s = nuova()
    s.avvia("libx264")
    srv.rete = False
    _pezzo(s, 1, 0, b"x" * 30)
    s.chiudi()
    (s.cartella / "000000.enc").write_bytes(b"alterato")
    srv.rete = True
    with pytest.raises(ErroreClip) as e:
        s.riprendi_caricamento()
    assert e.value.codice == "pezzo_modificato"


def test_una_chiave_di_lunghezza_sbagliata_o_una_sessione_diversa_si_rifiutano(mondo):
    srv, nuova, _, _ = mondo
    s = nuova()
    srv.ac_sessione_avvia = lambda t: {"sessione": 7, "chiave": base64.b64encode(b"corta").decode(), "ultimo_numero": -1, "ultima_catena": L.CATENA_INIZIALE}
    with pytest.raises(ErroreServizio):
        s.avvia("libx264")
    assert not s.attiva()
