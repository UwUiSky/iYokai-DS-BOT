"""
tests/test_desktop_ac_avvio.py
==============================
Client della pipe `iyokai-ac` del Desktop (AC2 voce 5, D188): comandi AVVIO, RIAVVIO, SONDE, GIOCO e RAPPORTO, avviso «Riavvia ora» /
5 minuti rimandabile una volta, invio del rapporto al servizio. Prove con una pipe finta; fuori da Windows il modulo dice «non
disponibile» senza errori e non apre niente.
"""

import json

import pytest

from desktop.iyokai_desktop import ac_avvio as A
from desktop.iyokai_desktop.servizio import ErroreServizio, Servizio

NONCE = "ab" * 32
COPERTURA = {"torneo_aperto": True, "tipo_avvio": 0, "caricato_dopo_secondi": 3, "partito_con_windows": True,
             "riavvio_necessario": False, "rinvii": 0}


SFIDA_TORNEO = {"torneo": "sfida", "sfida": "5a" * 32, "build": "6b" * 32, "sessione": "0" * 64, "chiave_server": True}


def messaggio_torneo(corpo: dict) -> str:
    """Il messaggio del bot per il servizio (D210) con una firma finta: la pipe finta non la verifica, il servizio vero sì."""
    return (f"IYAC-TORNEO 1\n{corpo['azione']}\n{corpo['torneo']}\n{corpo['build']}\n{corpo['sessione']}\n1780000300\n"
            f"{corpo['sfida']}\nFIRMA " + "c" * 128)


class ServizioFirmaFinto:
    """Il bot finto che firma le autorizzazioni del torneo (`POST /api/ac/torneo`) e ricorda le azioni chieste."""

    def __init__(self) -> None:
        self.azioni: list[str] = []

    def _chiama(self, metodo, percorso, parametri=None, corpo=None, massimo=None):
        assert (metodo, percorso) == ("POST", "/api/ac/torneo")
        self.azioni.append(corpo["azione"])
        return {"messaggio": messaggio_torneo(corpo), "scadenza": 1780000300}


class PipeFinta:
    """
    Una pipe finta: ricorda ogni richiesta e risponde con la prossima risposta in coda (una per connessione, come il servizio).
    Come il servizio (D210): `TORNEO sfida` ha la sua risposta fissa (non consuma la coda) e il messaggio firmato in coda a un
    comando si stacca (`autorizzati`: i comandi arrivati con l'autorizzazione).
    """

    def __init__(self, *risposte) -> None:
        self.risposte = list(risposte)
        self.richieste: list[bytes] = []
        self.autorizzati: list[bytes] = []

    def richiedi(self, richiesta: bytes) -> bytes:
        if richiesta == b"TORNEO sfida":
            return json.dumps(SFIDA_TORNEO).encode()
        richiesta, segno, _ = richiesta.partition(b"\nIYAC-TORNEO 1\n")
        if segno:
            self.autorizzati.append(richiesta)
        self.richieste.append(richiesta)
        r = self.risposte.pop(0)
        if callable(r):
            r = r(richiesta)
        if isinstance(r, Exception):
            raise r
        return r if isinstance(r, bytes) else json.dumps(r).encode()


def _client(*risposte, piattaforma="win32", ora=lambda: 1000.0):
    pipe = PipeFinta(*risposte)
    c = A.ClientAc(pipe=pipe, piattaforma=piattaforma, ora=ora)
    if c.disponibile:
        c.collega(ServizioFirmaFinto(), 77)
    return c, pipe


def _rapporto_testo(nonce=NONCE, **extra) -> bytes:
    corpo = {"versione": 1, "nonce": nonce, "driver": {"versione": "1.0.0", "abi": 2}, "segnali": [], **extra}
    return (json.dumps(corpo, separators=(",", ":")) + "\nFIRMA " + "a" * 128 + "\nCHIAVE " + "b" * 128 + "\nFORNITORE tpm\n").encode()


# ------------------------------------------------------------------ fuori da Windows
def test_fuori_da_windows_non_e_disponibile_e_non_apre_niente():
    c = A.ClientAc(piattaforma="linux")
    assert not c.disponibile and c.stato_pulsante() == "non_disponibile"
    for chiamata in (c.stato, c.avvia, c.chiudi, lambda: c.sonde(True), lambda: c.gioco(4), c.riavvio_ora,
                     c.riavvio_tra_5_minuti, c.rimanda_riavvio, c.rapporto):
        assert chiamata() is None
    assert c.avviso() is None


def test_su_windows_senza_servizio_l_errore_e_chiaro():
    c, _ = _client(FileNotFoundError("pipe"))
    with pytest.raises(A.ErroreAc) as e:
        c.stato()
    assert e.value.codice == "servizio_non_raggiungibile"


# ------------------------------------------------------------------ comandi
def test_i_comandi_sono_quelli_del_servizio_e_nient_altro():
    c, pipe = _client({"avvio": "ok", "codice": 0, "copertura": COPERTURA}, {"avvio": "ok", "codice": 0, "copertura": COPERTURA},
                      {"sonde": "ok", "accese": True}, {"sonde": "ok", "accese": False}, {"gioco": "ok"}, {"stato": "attivo"})
    c.avvia(); c.chiudi(); c.sonde(True); c.sonde(False); c.gioco(4321); c.stato()
    assert pipe.richieste == [b"AVVIO apri", b"AVVIO chiudi", b"SONDE accendi", b"SONDE spegni", b"GIOCO 4321", b"STATO"]


@pytest.mark.parametrize("pid", [0, -1, 2**30, True, "12", None])
def test_un_pid_storto_non_arriva_alla_pipe(pid):
    c, pipe = _client()
    with pytest.raises(A.ErroreAc) as e:
        c.gioco(pid)
    assert e.value.codice == "richiesta_non_valida" and pipe.richieste == []


def test_un_errore_del_servizio_diventa_un_errore_con_il_suo_codice():
    c, _ = _client({"avvio": "errore", "codice": 0x20000001, "copertura": COPERTURA}, {"errore": "firma_non_disponibile"}, b"non json")
    with pytest.raises(A.ErroreAc) as e:
        c.avvia()
    assert e.value.codice == "torneo_chiuso"
    with pytest.raises(A.ErroreAc) as e:
        c.rapporto(NONCE)
    assert e.value.codice == "firma_non_disponibile"
    with pytest.raises(A.ErroreAc) as e:
        c.stato()
    assert e.value.codice == "risposta_non_valida"


# ------------------------------------------------------------------ pulsante e avviso del riavvio
def test_il_pulsante_dice_cosa_fare_secondo_la_copertura():
    c, _ = _client({"avvio": "ok", "codice": 0, "copertura": {**COPERTURA, "partito_con_windows": False, "riavvio_necessario": True}})
    assert c.stato_pulsante() == "avvia"
    c.avvia()
    assert c.stato_pulsante() == "riavvio_necessario"
    c2, _ = _client({"stato": "attivo", "copertura": COPERTURA})
    c2.stato()
    assert c2.stato_pulsante() == "pronto"


def test_l_avviso_riavvia_ora_o_tra_5_minuti_e_si_rimanda_una_volta_sola():
    necessario = {**COPERTURA, "riavvio_necessario": True, "partito_con_windows": False}
    c, pipe = _client({"avvio": "ok", "codice": 0, "copertura": necessario},
                      {"riavvio": "ok", "codice": 0, "copertura": necessario},
                      {"riavvio": "ok", "codice": 0, "copertura": {**necessario, "rinvii": 1}},
                      {"riavvio": "ok", "codice": 0, "copertura": {**necessario, "rinvii": 1}}, ora=lambda: 1000.0)
    c.avvia()
    avviso = c.avviso()
    assert avviso == {"azioni": ["ora", "tra_5_minuti"], "scade_tra_s": None}
    c.riavvio_tra_5_minuti()
    assert c.avviso()["scade_tra_s"] == 300 and "rimanda" in c.avviso()["azioni"]
    c.rimanda_riavvio()
    assert "rimanda" not in c.avviso()["azioni"]  # il servizio ha contato un rinvio
    before = len(pipe.richieste)
    with pytest.raises(A.ErroreAc) as e:  # la seconda volta non si chiede nemmeno al servizio
        c.rimanda_riavvio()
    assert e.value.codice == "rinvio_gia_usato" and len(pipe.richieste) == before
    assert pipe.richieste[1:3] == [b"RIAVVIO attesa", b"RIAVVIO rimanda"]


def test_senza_riavvio_necessario_nessun_avviso():
    c, _ = _client({"stato": "attivo", "copertura": COPERTURA})
    c.stato()
    assert c.avviso() is None


def test_il_conto_scade_e_l_avviso_si_aggiorna_con_l_ora():
    t = [1000.0]
    necessario = {**COPERTURA, "riavvio_necessario": True}
    c, _ = _client({"avvio": "ok", "codice": 0, "copertura": necessario}, {"riavvio": "ok", "codice": 0, "copertura": necessario}, ora=lambda: t[0])
    c.avvia(); c.riavvio_tra_5_minuti()
    t[0] = 1120.0
    assert c.avviso()["scade_tra_s"] == 180
    t[0] = 2000.0
    assert c.avviso()["scade_tra_s"] == 0


# ------------------------------------------------------------------ rapporto
def test_il_rapporto_si_legge_a_quattro_righe_e_chiede_un_nonce_nuovo_ogni_volta():
    c, pipe = _client(_rapporto_testo(), lambda richiesta: _rapporto_testo(nonce=richiesta.split()[1].decode()))
    r = c.rapporto(NONCE)
    assert r.rapporto["nonce"] == NONCE and r.firma == "a" * 128 and r.chiave == "b" * 128 and r.fornitore == "tpm"
    r2 = c.rapporto()
    assert pipe.richieste[0] == b"RAPPORTO " + NONCE.encode()
    assert re_nonce(pipe.richieste[1]) and pipe.richieste[1] != pipe.richieste[0] and r2.rapporto["nonce"] == pipe.richieste[1].split()[1].decode()


def re_nonce(richiesta: bytes) -> bool:
    import re
    return re.fullmatch(rb"RAPPORTO [0-9a-f]{64}", richiesta) is not None


@pytest.mark.parametrize("storto", [
    b"{}\nFIRMA " + b"a" * 128 + b"\nCHIAVE " + b"b" * 128 + b"\n",                              # tre righe
    _rapporto_testo().replace(b"FORNITORE tpm", b"FORNITORE altro"),
    _rapporto_testo().replace(b"a" * 128, b"A" * 128),
    _rapporto_testo(nonce="cd" * 32),                                                          # nonce diverso da quello chiesto
    _rapporto_testo()[:-1],                                                                    # troncato
    b"x" * (A.MAX_RISPOSTA + 1),
])
def test_un_rapporto_storto_si_rifiuta(storto):
    c, _ = _client(storto)
    with pytest.raises(A.ErroreAc) as e:
        c.rapporto(NONCE)
    assert e.value.codice == "risposta_non_valida"


def test_un_nonce_storto_non_arriva_alla_pipe():
    c, pipe = _client()
    with pytest.raises(A.ErroreAc):
        c.rapporto("xyz")
    assert pipe.richieste == []


def test_il_rapporto_va_al_servizio_tale_e_quale_con_il_nonce_del_bot():
    mandati = []

    class Fin:
        def ac_nonce(self):
            return "ef" * 32

        def ac_rapporto(self, match, risposta, versione_client):
            mandati.append((match, risposta, versione_client))
            return {"esito": "pulito", "abi": 2, "mancanti": [], "scartati": 0}

    c, pipe = _client(_rapporto_testo(nonce="ef" * 32))
    esito = c.invia_rapporto(Fin(), 55)
    assert esito["abi"] == 2 and pipe.richieste == [b"RAPPORTO " + b"ef" * 32]  # il nonce lo sceglie il bot, non il programma
    assert mandati[0][0] == 55 and mandati[0][1].encode("ascii") == _rapporto_testo(nonce="ef" * 32)  # i byte del servizio, senza rifarli


def test_senza_servizio_ac_non_si_chiede_nemmeno_il_nonce():
    class Fin:
        def ac_nonce(self):
            raise AssertionError("niente rete fuori da Windows")

    c, _ = _client(_rapporto_testo())
    c.disponibile = False
    assert c.invia_rapporto(Fin(), 1) is None


# ------------------------------------------------------------------ il trasporto vero (con un file finto al posto della pipe)
class FileFinto:
    def __init__(self, risposta: bytes) -> None:
        self.scritto, self.risposta, self.chiuso = b"", risposta, False

    def write(self, d): self.scritto += d; return len(d)
    def read(self, n): return self.risposta[:n]
    def close(self): self.chiuso = True


def test_il_trasporto_scrive_una_richiesta_legge_la_risposta_e_chiude():
    f = FileFinto(b'{"ok":1}')
    chiamate = []
    t = A.PipeWindows(apri=lambda nome, modo: chiamate.append((nome, modo)) or f)
    assert t.richiedi(b"STATO") == b'{"ok":1}' and f.scritto == b"STATO" and f.chiuso
    assert chiamate == [(A.NOME_PIPE, "r+b")] and A.NOME_PIPE == r"\\.\pipe\iyokai-ac"


def test_il_trasporto_non_manda_richieste_oltre_il_tetto_del_servizio():
    t = A.PipeWindows(apri=lambda *a: FileFinto(b""))
    with pytest.raises(A.ErroreAc) as e:
        t.richiedi(b"x" * (A.MAX_RICHIESTA + 1))
    assert e.value.codice == "richiesta_non_valida"


def test_il_trasporto_trasforma_gli_errori_di_sistema():
    def apri(*a):
        raise PermissionError("negato")

    with pytest.raises(A.ErroreAc) as e:
        A.PipeWindows(apri=apri).richiedi(b"STATO")
    assert e.value.codice == "servizio_non_raggiungibile"


# ------------------------------------------------------------------ servizio dei tornei (rotta del bot)
def test_ac_rapporto_del_servizio_manda_match_e_risposta_grezza():
    mandate = []

    class S(Servizio):
        def __init__(self): pass
        def _chiama(self, metodo, percorso, query=None, corpo=None, **kw):
            mandate.append((metodo, percorso, corpo)); return {"esito": "pulito"}

    r = S().ac_rapporto(7, "{}\nFIRMA x\n", "0.1.0")
    assert r == {"esito": "pulito"} and mandate[0][:2] == ("POST", "/api/ac/rapporto")
    assert mandate[0][2] == {"match": 7, "versione_client": "0.1.0", "risposta": "{}\nFIRMA x\n"}
    with pytest.raises(ErroreServizio):
        S().ac_rapporto(7, "y" * (A.MAX_RAPPORTO_INVIO + 10), "0.1.0")
    with pytest.raises(ErroreServizio):
        S().ac_rapporto(7, {"x": 1}, "0.1.0")


def test_ac_nonce_del_servizio_accetta_solo_64_esadecimali():
    risposte = iter([{"nonce": "ab" * 32}, {"nonce": "AB" * 32}, {"nonce": "ab"}, {}, []])

    class S(Servizio):
        def __init__(self): pass
        def _chiama(self, metodo, percorso, **kw):
            assert (metodo, percorso) == ("GET", "/api/ac/nonce")
            return next(risposte)

    assert S().ac_nonce() == "ab" * 32
    for _ in range(4):
        with pytest.raises(ErroreServizio):
            S().ac_nonce()
