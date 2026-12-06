"""
tests/test_desktop_tornei_servizio.py
=====================================
TM contratto (#108, D166): le chiamate del programma ai moduli e ai tornei. Ogni chiamata porta `X-Iyokai-Consenso` (solo l'id,
mai altro); i pezzi si caricano solo a indirizzi https firmati, senza il codice del dispositivo né le intestazioni del programma;
nessun reindirizzamento; schermata del punteggio controllata dai byte e dal peso.
"""

import io
import json
import urllib.error

import pytest

from desktop.iyokai_desktop.servizio import ErroreServizio, Servizio

CODICE = "dsk_" + "a" * 43
CONSENSO = "cns_tornei_0001_xx"


class _Risposta(io.BytesIO):
    def __init__(self, corpo=b"{}", intestazioni=None):
        super().__init__(corpo)
        self.headers = intestazioni or {}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def _servizio(rispondi=lambda r: _Risposta()):
    visti = []

    def apri(richiesta, tempo):
        corpo = richiesta.data
        if hasattr(corpo, "read"):  # un corpo letto a pezzi, come fa urllib
            corpo = b"".join(iter(lambda: richiesta.data.read(65536), b""))
        visti.append((richiesta, corpo))
        return rispondi(richiesta)

    return Servizio("https://p.example", CODICE, apri), visti


def test_ogni_chiamata_dei_tornei_porta_il_consenso_e_il_codice_del_dispositivo():
    s, visti = _servizio()
    s.torneo_codice("VOLPE-2026", CONSENSO)
    s.torneo_match("t1", CONSENSO)
    s.torneo_classifica("t1", CONSENSO)
    s.registrazione_avvia("m1", CONSENSO, {"qualita": "720p30"})
    s.registrazione_impronta("m1", CONSENSO, 0, "a" * 64, 10)
    s.registrazione_richiesta("m1", CONSENSO)
    s.registrazione_completa("m1", CONSENSO, [{"indice": 0, "sha256": "a" * 64, "byte": 10}])
    s.punteggio_ufficiale("m1", CONSENSO, {"fonte": "gsi_cs2", "mio": 13, "avversario": 9})
    s.punteggio_conferma("m1", CONSENSO, "conferma")
    percorsi = [r.full_url for r, _ in visti]
    assert percorsi == [
        "https://p.example/api/tornei/codice", "https://p.example/api/tornei/t1/match/corrente", "https://p.example/api/tornei/t1/classifica",
        "https://p.example/api/tornei/match/m1/registrazione/avvia", "https://p.example/api/tornei/match/m1/registrazione/impronta",
        "https://p.example/api/tornei/match/m1/registrazione/richiesta", "https://p.example/api/tornei/match/m1/registrazione/completa",
        "https://p.example/api/tornei/match/m1/punteggio", "https://p.example/api/tornei/match/m1/punteggio/conferma",
    ]
    for r, _ in visti:
        assert r.get_header("X-iyokai-consenso") == CONSENSO and r.get_header("Authorization") == f"Bearer {CODICE}"
    assert json.loads(visti[4][1]) == {"indice": 0, "sha256": "a" * 64, "byte": 10}  # dell'impronta partono solo questi dati


def test_documenti_e_consenso_del_modulo_non_hanno_ancora_il_consenso():
    s, visti = _servizio(lambda r: _Risposta(b'{"documenti": [{"tipo": "eula"}], "consenso_id": "x"}'))
    assert s.moduli_documenti("tornei") == [{"tipo": "eula"}]
    s.moduli_consenso("registrazione", [{"tipo": "eula", "versione": "3", "testo": "NON DEVE PARTIRE"}], 3600, "t1")
    assert visti[0][0].get_header("X-iyokai-consenso") is None
    assert json.loads(visti[1][1]) == {"modulo": "registrazione", "documenti": [{"tipo": "eula", "versione": "3"}], "durata_s": 3600, "torneo_id": "t1"}
    with pytest.raises(AssertionError):
        s.moduli_documenti("minatore")


def test_id_e_codici_storti_non_diventano_un_indirizzo_o_un_intestazione():
    s, visti = _servizio()
    for storto in ("../x", "a/b", "m 1", "", "a\r\nX-Altro: 1", "é"):
        with pytest.raises(AssertionError):
            s.torneo_match(storto, CONSENSO)
        with pytest.raises(AssertionError):
            s.torneo_match("t1", storto)
    with pytest.raises(AssertionError):
        s.torneo_codice("a b", CONSENSO)
    assert visti == []


def test_classifica_non_cambiata_torna_la_copia():
    def r(richiesta):
        if richiesta.get_header("If-none-match") == "e1":
            raise urllib.error.HTTPError("u", 304, "x", {}, io.BytesIO(b""))
        return _Risposta(b'{"righe": []}', {"ETag": "e1"})

    s, _ = _servizio(r)
    assert s.torneo_classifica("t1", CONSENSO) == ({"righe": []}, "e1")
    assert s.torneo_classifica("t1", CONSENSO, "e1") == (None, "e1")


def test_errori_del_servizio_arrivano_con_la_parola_fissa():
    s, _ = _servizio(lambda r: (_ for _ in ()).throw(urllib.error.HTTPError("u", 403, "x", {}, io.BytesIO(b'{"errore": "consenso_scaduto"}'))))
    with pytest.raises(ErroreServizio) as e:
        s.torneo_match("t1", CONSENSO)
    assert (e.value.codice, e.value.stato) == ("consenso_scaduto", 403)


# ------------------------------------------------------------ pezzi verso indirizzi firmati
def test_l_indirizzo_firmato_deve_essere_https_senza_credenziali():
    for url in ("http://d.example/x?f=1", "ftp://d.example/x", "https://u:p@d.example/x", "https:///x", None, 5, "https://d.example/" + "a" * 5000):
        s, _ = _servizio(lambda r, u=url: _Risposta(json.dumps({"url": u}).encode()))
        with pytest.raises(ErroreServizio) as e:
            s.registrazione_url_pezzo("m1", CONSENSO, 0)
        assert e.value.codice == "risposta_non_valida"
    s, _ = _servizio(lambda r: _Risposta(b'{"url": "https://deposito.example/m1/0?firma=abc"}'))
    assert s.registrazione_url_pezzo("m1", CONSENSO, 0) == "https://deposito.example/m1/0?firma=abc"


def test_il_pezzo_va_a_l_indirizzo_firmato_senza_il_codice_del_dispositivo(tmp_path):
    f = tmp_path / "pezzo.ts"
    f.write_bytes(b"0123456789" * 50_000)
    s, visti = _servizio()
    avanzamenti = []
    s.carica_a_url_firmato("https://deposito.example/m1/0?firma=abc", str(f), lambda a, b: avanzamenti.append((a, b)))
    r, corpo = visti[0]
    assert r.get_method() == "PUT" and r.full_url == "https://deposito.example/m1/0?firma=abc" and corpo == f.read_bytes()
    nomi = {k.lower() for k in r.headers} | {k.lower() for k in r.unredirected_hdrs}
    assert "authorization" not in nomi and not {n for n in nomi if n.startswith("x-iyokai")}, nomi
    assert avanzamenti[-1] == (500_000, 500_000) and CODICE not in str(r.headers)


def test_pezzo_errori_senza_rete_e_rifiuto_del_deposito(tmp_path):
    f = tmp_path / "p.ts"
    f.write_bytes(b"x")
    s, _ = _servizio(lambda r: (_ for _ in ()).throw(urllib.error.HTTPError("u", 403, "x", {}, io.BytesIO(b""))))
    with pytest.raises(ErroreServizio) as e:
        s.carica_a_url_firmato("https://d.example/x", str(f))
    assert (e.value.codice, e.value.stato) == ("caricamento_fallito", 403)
    s, _ = _servizio(lambda r: (_ for _ in ()).throw(urllib.error.URLError("giù")))
    with pytest.raises(ErroreServizio, match="rete_non_raggiungibile"):
        s.carica_a_url_firmato("https://d.example/x", str(f))
    with pytest.raises(ErroreServizio, match="file_mancante"):
        s.carica_a_url_firmato("https://d.example/x", str(tmp_path / "non_c_e"))
    with pytest.raises(ErroreServizio):
        s.carica_a_url_firmato("http://d.example/x", str(f))


# ------------------------------------------------------------ schermata del punteggio
PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 100
JPEG = b"\xff\xd8\xff\xe0" + b"\0" * 100


def test_la_schermata_del_punteggio_e_controllata_dai_byte_e_dal_peso(tmp_path):
    s, visti = _servizio()
    ok = tmp_path / "a.png"
    ok.write_bytes(PNG)
    assert s.punteggio_manuale("m1", CONSENSO, 13, 9, str(ok)) == {}
    r, corpo = visti[0]
    assert r.get_header("X-iyokai-consenso") == CONSENSO and b'name="screenshot"; filename="schermata.png"' in corpo and PNG in corpo and b"\r\n13\r\n" in corpo
    falso = tmp_path / "b.png"  # il nome dice png ma i byte no
    falso.write_bytes(b"MZ eseguibile" * 10)
    with pytest.raises(ErroreServizio) as e:
        s.punteggio_manuale("m1", CONSENSO, 1, 2, str(falso))
    assert e.value.codice == "screenshot_non_valido"
    grosso = tmp_path / "c.jpg"
    grosso.write_bytes(JPEG + b"\0" * (5 * 1024 * 1024))
    with pytest.raises(ErroreServizio) as e:
        s.punteggio_manuale("m1", CONSENSO, 1, 2, str(grosso))
    assert e.value.codice == "screenshot_troppo_grande"
    with pytest.raises(ErroreServizio, match="file_mancante"):
        s.punteggio_manuale("m1", CONSENSO, 1, 2, str(tmp_path / "no.png"))
    assert len(visti) == 1  # nessuno degli altri è partito
