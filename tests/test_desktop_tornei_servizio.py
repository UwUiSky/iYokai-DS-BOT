"""
tests/test_desktop_tornei_servizio.py
=====================================
TM contratto (#108, D166): le chiamate del programma alle rotte `/api/ac/` del bot (CONTRATTO_API_AC.md). Il consenso lo tiene il
servizio per torneo e modulo (nessuna intestazione in più); i pezzi si caricano solo a indirizzi https firmati, senza il codice del
dispositivo né le intestazioni del programma; la schermata del punteggio è solo l'indirizzo di un allegato di Discord.
"""

import io
import json
import urllib.error

import pytest

from desktop.iyokai_desktop.servizio import ErroreServizio, Servizio

CODICE = "dsk_" + "a" * 43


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


def test_ogni_chiamata_ac_ha_la_sua_rotta_e_solo_il_codice_del_dispositivo():
    s, visti = _servizio()
    s.ac_tornei()
    s.ac_codice("VOLPE-2026")
    s.ac_consenso(5, "v7", "tornei", 60, False)
    s.ac_revoca(5, "tornei")
    s.ac_classifica(5)
    s.ac_risultato_ufficiale(42, "cs2_gsi", {"map": {"phase": "gameover"}}, {"ct": 1, "t": 2})
    s.ac_risultato_capitano(42, {"1": 13, "2": 9}, "https://cdn.discordapp.com/attachments/1/2/s.png")
    s.ac_risultato_conferma(42)
    s.ac_risultato_contesta(42, "x" * 500)
    s.ac_impronta(42, 0, "a" * 64)
    s.ac_richiesta(42)
    s.ac_caricamento(42, 0, "a" * 64)
    assert [(r.get_method(), r.full_url.replace("https://p.example", "")) for r, _ in visti] == [
        ("GET", "/api/ac/tornei"), ("POST", "/api/ac/codice"), ("POST", "/api/ac/consenso"), ("DELETE", "/api/ac/consenso/5?modulo=tornei"),
        ("GET", "/api/ac/classifica/5"), ("POST", "/api/ac/risultato"), ("POST", "/api/ac/risultato"), ("POST", "/api/ac/risultato/42/conferma"),
        ("POST", "/api/ac/risultato/42/contesta"), ("POST", "/api/ac/registrazione/impronta"), ("GET", "/api/ac/registrazione/richiesta/42"),
        ("POST", "/api/ac/registrazione/caricamento"),
    ]
    for r, _ in visti:
        assert r.get_header("Authorization") == f"Bearer {CODICE}"
        assert not [k for k in r.headers if k.lower() == "x-iyokai-consenso"]  # il consenso lo tiene il servizio, non una intestazione
    corpi = [json.loads(c) if c else None for _, c in visti]
    assert corpi[2] == {"torneo": 5, "versione": "v7", "invio_partner": False, "modulo": "tornei", "durata_minuti": 60}
    assert corpi[5] == {"match": 42, "fonte": "ufficiale", "nome_fonte": "cs2_gsi", "payload": {"map": {"phase": "gameover"}}, "squadre": {"ct": 1, "t": 2}}
    assert corpi[6]["fonte"] == "capitano" and corpi[6]["punteggi"] == {"1": 13, "2": 9}
    assert len(corpi[8]["motivo"]) == 200  # i motivi lunghi si tagliano
    assert corpi[9] == {"match": 42, "numero": 0, "sha256": "a" * 64}  # dell'impronta partono solo questi dati
    assert corpi[11] == {"match": 42, "numero": 0, "sha256": "a" * 64}


def test_le_risposte_si_leggono_come_dice_il_contratto():
    s, _ = _servizio(lambda r: _Risposta(b'{"tornei": [{"id": 5}], "esito": "nuova", "revocato": true}'))
    assert s.ac_tornei() == [{"id": 5}] and s.ac_impronta(1, 0, "b" * 64) == "nuova" and s.ac_revoca(5, "tornei") is True
    s, _ = _servizio(lambda r: _Risposta(b'{"esito": "diverso"}'))
    assert s.ac_caricamento(1, 0, "b" * 64) == "diverso"


def test_la_richiesta_che_non_c_e_non_e_un_errore():
    def r(richiesta):
        raise urllib.error.HTTPError("u", 404, "x", {}, io.BytesIO(b'{"errore": "ac_nessuna_richiesta"}'))

    s, _ = _servizio(r)
    assert s.ac_richiesta(7) is None
    s, _ = _servizio(lambda r: (_ for _ in ()).throw(urllib.error.HTTPError("u", 404, "x", {}, io.BytesIO(b'{"errore": "ac_match_sconosciuto"}'))))
    with pytest.raises(ErroreServizio) as e:
        s.ac_richiesta(7)
    assert e.value.codice == "ac_match_sconosciuto"


def test_id_numeri_e_codici_storti_non_diventano_un_indirizzo():
    s, visti = _servizio()
    for storto in ("../x", "5", -1, True, 2 ** 60, None, 1.5):
        with pytest.raises(AssertionError):
            s.ac_classifica(storto)
        with pytest.raises(AssertionError):
            s.ac_risultato_conferma(storto)
    for storto in ("a b", "", "a\r\nX: 1", "é", "x/y"):
        with pytest.raises(AssertionError):
            s.ac_codice(storto)
    for storta in ("A" * 64, "a" * 63, "a" * 65, "g" * 64, ""):
        with pytest.raises(AssertionError):
            s.ac_impronta(1, 0, storta)
    with pytest.raises(AssertionError):
        s.ac_consenso(5, "v7", "minatore", 60)
    with pytest.raises(AssertionError):
        s.ac_revoca(5, "minatore")
    assert visti == []


def test_errori_del_servizio_arrivano_con_la_parola_fissa():
    s, _ = _servizio(lambda r: (_ for _ in ()).throw(urllib.error.HTTPError("u", 409, "x", {}, io.BytesIO(b'{"errore": "ac_informativa_cambiata"}'))))
    with pytest.raises(ErroreServizio) as e:
        s.ac_consenso(5, "v7", "tornei", 60)
    assert (e.value.codice, e.value.stato) == ("ac_informativa_cambiata", 409)


def test_la_schermata_e_solo_un_indirizzo_di_discord():
    s, visti = _servizio()
    ok = "https://cdn.discordapp.com/attachments/1/2/s.png"
    s.ac_risultato_capitano(1, {"1": 3, "2": 1}, ok)
    s.ac_risultato_capitano(1, {"1": 3, "2": 1}, "  https://media.discordapp.net/attachments/1/2/s.png?x=1  ")
    for storto in ("http://cdn.discordapp.com/x.png", "https://example.com/s.png", "https://cdn.discordapp.com.evil.example/x", "https://u:p@cdn.discordapp.com/x",
                   "file:///etc/passwd", "", None, 5, "https://cdn.discordapp.com/" + "a" * 500):
        with pytest.raises(ErroreServizio) as e:
            s.ac_risultato_capitano(1, {"1": 3, "2": 1}, storto)
        assert e.value.codice == "screenshot_non_valido"
    assert len(visti) == 2 and json.loads(visti[1][1])["screenshot"].startswith("https://media.discordapp.net/")  # pulito dagli spazi


def test_la_destinazione_del_pezzo_non_ancora_nel_servizio_si_dice_chiaro():
    for stato in (404, 405):
        s, _ = _servizio(lambda r, st=stato: (_ for _ in ()).throw(urllib.error.HTTPError("u", st, "x", {}, io.BytesIO(b""))))
        with pytest.raises(ErroreServizio) as e:
            s.ac_destinazione(1, 0, 10, "a" * 64)
        assert e.value.codice == "destinazione_non_disponibile"
    s, _ = _servizio(lambda r: (_ for _ in ()).throw(urllib.error.HTTPError("u", 409, "x", {}, io.BytesIO(b'{"errore": "ac_richiesta_scaduta"}'))))
    with pytest.raises(ErroreServizio) as e:
        s.ac_destinazione(1, 0, 10, "a" * 64)
    assert e.value.codice == "ac_richiesta_scaduta"


# ------------------------------------------------------------ pezzi verso indirizzi firmati
def _voce(url, **extra):
    return json.dumps({"match": 1, "dove": "s3", "pezzi": [{"numero": 0, "url": url, "metodo": "PUT", **extra}]}).encode()


def test_l_indirizzo_firmato_deve_essere_https_senza_credenziali():
    for url in ("http://d.example/x?f=1", "ftp://d.example/x", "https://u:p@d.example/x", "https:///x", None, 5, "https://d.example/" + "a" * 5000):
        s, _ = _servizio(lambda r, u=url: _Risposta(_voce(u)))
        with pytest.raises(ErroreServizio) as e:
            s.ac_destinazione(1, 0, 10, "a" * 64)
        assert e.value.codice == "risposta_non_valida"
    s, visti = _servizio(lambda r: _Risposta(_voce("https://deposito.example/1/0?firma=abc", intestazioni={"x-amz-checksum-sha256": "QUJD", "cookie": "x", "Host": "evil"})))
    dove = s.ac_destinazione(1, 0, 10, "a" * 64)
    assert dove == {"url": "https://deposito.example/1/0?firma=abc", "intestazioni": {"x-amz-checksum-sha256": "QUJD"}}  # solo le x-amz-* firmate
    assert json.loads(visti[0][1]) == {"match": 1, "pezzi": [{"numero": 0, "byte": 10, "sha256": "a" * 64}]}


def test_il_ripiego_sul_nostro_server_ha_un_indirizzo_relativo_che_si_completa():
    s, _ = _servizio(lambda r: _Risposta(_voce("/api/ac/registrazione/deposito/tok.en")))
    assert s.ac_destinazione(1, 0, 10, "a" * 64)["url"] == "https://p.example/api/ac/registrazione/deposito/tok.en"
    for storto in ({"pezzi": []}, {"pezzi": [{"numero": 9, "url": "https://d.example/x", "metodo": "PUT"}]}, {"pezzi": "x"},
                   {"pezzi": [{"numero": 0, "url": "https://d.example/x", "metodo": "GET"}]}):
        s, _ = _servizio(lambda r, c=storto: _Risposta(json.dumps(c).encode()))
        with pytest.raises(ErroreServizio) as e:
            s.ac_destinazione(1, 0, 10, "a" * 64)
        assert e.value.codice == "risposta_non_valida"


def test_il_pezzo_porta_le_intestazioni_firmate_e_nient_altro(tmp_path):
    f = tmp_path / "p.ts"
    f.write_bytes(b"abc")
    s, visti = _servizio()
    s.carica_a_url_firmato("https://d.example/x?f=1", str(f), None, {"x-amz-checksum-sha256": "QUJD"})
    r, _ = visti[0]
    assert r.get_header("X-amz-checksum-sha256") == "QUJD" and r.get_header("Authorization") is None and r.get_header("Content-length") == "3"


def test_i_dettagli_del_match_hanno_la_loro_rotta():
    s, visti = _servizio(lambda r: _Risposta(b'{"match": 42}'))
    assert s.ac_match(42) == {"match": 42}
    assert (visti[0][0].get_method(), visti[0][0].full_url) == ("GET", "https://p.example/api/ac/match/42")
    for storto in ("../x", True, -1, None):
        with pytest.raises(AssertionError):
            s.ac_match(storto)


def test_la_classifica_con_l_etag_vecchio_non_la_rimanda_304():
    def r304(richiesta):
        raise urllib.error.HTTPError("u", 304, "Not Modified", {}, io.BytesIO(b""))

    s, visti = _servizio(r304)
    assert s.ac_classifica(5, "abc123") is None
    assert visti[0][0].get_header("If-none-match") == "abc123"
    s, visti = _servizio(lambda r: _Risposta(b'{"righe": [], "etag": "x"}'))
    assert s.ac_classifica(5)["etag"] == "x" and visti[0][0].get_header("If-none-match") is None
    s, _ = _servizio(lambda r: (_ for _ in ()).throw(urllib.error.HTTPError("u", 404, "x", {}, io.BytesIO(b'{"errore": "ac_torneo_sconosciuto"}'))))
    with pytest.raises(ErroreServizio) as e:
        s.ac_classifica(5, "abc")
    assert e.value.codice == "ac_torneo_sconosciuto"


class _Flusso(io.BytesIO):
    headers: dict = {}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def test_la_diretta_legge_gli_eventi_e_salta_i_battiti():
    flusso = (b': uguale\n\n: battito\n\nid: e1\ndata: {"righe": [], "etag": "e1"}\n\n: battito\n\n'
              b'id: e2\ndata: {"righe": [{"giocatore": "1"}],\ndata:  "etag": "e2"}\n\n')
    s, visti = _servizio(lambda r: _Flusso(flusso))
    eventi = []
    s.ac_diretta(5, eventi.append, "e0")
    assert [e["etag"] for e in eventi] == ["e1", "e2"]
    r = visti[0][0]
    assert r.full_url == "https://p.example/api/ac/classifica/5/diretta" and r.get_header("Last-event-id") == "e0"
    assert r.get_header("Accept") == "text/event-stream" and r.get_header("Authorization") == f"Bearer {CODICE}"


def test_la_diretta_si_ferma_e_dice_gli_errori():
    import threading

    fermati = threading.Event()
    fermati.set()
    s, _ = _servizio(lambda r: _Flusso(b'id: e1\ndata: {"righe": []}\n\n'))
    eventi = []
    s.ac_diretta(5, eventi.append, None, fermati)
    assert eventi == []
    s, _ = _servizio(lambda r: (_ for _ in ()).throw(urllib.error.HTTPError("u", 429, "x", {}, io.BytesIO(b""))))
    with pytest.raises(ErroreServizio) as e:
        s.ac_diretta(5, eventi.append)
    assert (e.value.codice, e.value.stato) == ("troppe_connessioni", 429)
    s, _ = _servizio(lambda r: (_ for _ in ()).throw(OSError("giù")))
    with pytest.raises(ErroreServizio) as e:
        s.ac_diretta(5, eventi.append)
    assert e.value.codice == "rete_non_raggiungibile"
    for brutto in (b"data: non-json\n\n", b"data: [1]\n\n"):
        s, _ = _servizio(lambda r, b=brutto: _Flusso(b))
        with pytest.raises(ErroreServizio) as e:
            s.ac_diretta(5, eventi.append)
        assert e.value.codice == "risposta_non_valida"


def test_il_pezzo_va_a_l_indirizzo_firmato_senza_il_codice_del_dispositivo(tmp_path):
    f = tmp_path / "pezzo.ts"
    f.write_bytes(b"0123456789" * 50_000)
    s, visti = _servizio()
    avanzamenti = []
    s.carica_a_url_firmato("https://deposito.example/1/0?firma=abc", str(f), lambda a, b: avanzamenti.append((a, b)))
    r, corpo = visti[0]
    assert r.get_method() == "PUT" and r.full_url == "https://deposito.example/1/0?firma=abc" and corpo == f.read_bytes()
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
