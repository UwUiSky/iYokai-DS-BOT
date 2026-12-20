"""
tests/test_desktop_ac_elenco.py
===============================
L'elenco firmato del bot arriva al servizio iYokai AC (#179, D165, W4): il Desktop lo scarica (`GET /api/ac/elenco`) e manda
`ELENCO\\n<testo>` prima del primo `RAPPORTO`, una volta sola finché non cambia; un rifiuto del servizio non ferma il torneo.
"""

import hashlib
import json

import pytest

from desktop.iyokai_desktop import ac_avvio as A
from desktop.iyokai_desktop.servizio import ErroreServizio, Servizio
from tests.test_desktop_ac_avvio import NONCE, _client, _rapporto_testo

ELENCO = "IYAC-ELENCO 1\ndata 2026-12-01\nfirma " + "ab" * 64 + "\n"
SHA = hashlib.sha256(ELENCO.encode()).hexdigest()


class BotFinto:
    def __init__(self, elenco=ELENCO, impronta=SHA, scarica=None) -> None:
        self.elenco, self.impronta, self.scarica, self.scaricato, self.rapporti = elenco, impronta, scarica, 0, []
        self.elenco_impronta = None

    def ac_nonce(self):
        self.elenco_impronta = self.impronta
        return NONCE

    def ac_elenco(self):
        self.scaricato += 1
        if self.scarica:
            raise self.scarica
        return self.elenco

    def ac_rapporto(self, match, risposta, versione_client):
        self.rapporti.append(match)
        return {"esito": "pulito"}


def _comandi(pipe):
    return [r.split(b"\n")[0].split(b" ")[0] for r in pipe.richieste]


def test_l_elenco_va_al_servizio_prima_del_primo_rapporto_e_tale_e_quale():
    c, pipe = _client({"elenco": "ok"}, _rapporto_testo())
    bot = BotFinto()
    assert c.invia_rapporto(bot, 5) == {"esito": "pulito"}
    assert _comandi(pipe) == [b"ELENCO", b"RAPPORTO"]
    assert pipe.richieste[0] == b"ELENCO\n" + ELENCO.encode() and c.esito_elenco == "ok"


def test_un_elenco_gia_dato_non_si_rimanda_ne_si_riscarica():
    c, pipe = _client({"elenco": "ok"}, _rapporto_testo(), _rapporto_testo())
    bot = BotFinto()
    c.invia_rapporto(bot, 5)
    c.invia_rapporto(bot, 5)
    assert _comandi(pipe) == [b"ELENCO", b"RAPPORTO", b"RAPPORTO"] and bot.scaricato == 1


def test_un_elenco_cambiato_si_rimanda():
    nuovo = ELENCO.replace("2026-12-01", "2026-12-15")
    c, pipe = _client({"elenco": "ok"}, _rapporto_testo(), {"elenco": "ok"}, _rapporto_testo())
    c.invia_rapporto(BotFinto(), 5)
    c.invia_rapporto(BotFinto(nuovo, hashlib.sha256(nuovo.encode()).hexdigest()), 5)
    assert _comandi(pipe) == [b"ELENCO", b"RAPPORTO", b"ELENCO", b"RAPPORTO"]


def test_senza_elenco_nel_bot_non_si_manda_niente():
    c, pipe = _client(_rapporto_testo())
    bot = BotFinto(impronta=None)
    c.invia_rapporto(bot, 5)
    assert _comandi(pipe) == [b"RAPPORTO"] and bot.scaricato == 0


@pytest.mark.parametrize("stato", ["vecchio", "firma_non_valida", "formato_non_valido", "chiave_non_configurata"])
def test_un_rifiuto_del_servizio_non_ferma_il_torneo_e_non_si_riprova_con_lo_stesso_elenco(stato):
    c, pipe = _client({"elenco": stato}, _rapporto_testo(), _rapporto_testo())
    bot = BotFinto()
    assert c.invia_rapporto(bot, 5) == {"esito": "pulito"} and c.esito_elenco == stato
    c.invia_rapporto(bot, 5)
    assert _comandi(pipe) == [b"ELENCO", b"RAPPORTO", b"RAPPORTO"]


def test_se_lo_scarico_o_la_pipe_falliscono_il_rapporto_parte_e_si_riprova_dopo():
    c, pipe = _client(_rapporto_testo())
    assert c.invia_rapporto(BotFinto(scarica=ErroreServizio("rete_non_raggiungibile")), 5) == {"esito": "pulito"}
    assert c.esito_elenco == "elenco_non_scaricato" and _comandi(pipe) == [b"RAPPORTO"]
    c2, pipe2 = _client(A.ErroreAc("risposta_non_valida"), _rapporto_testo(), {"elenco": "ok"}, _rapporto_testo())
    c2.invia_rapporto(BotFinto(), 5)
    assert c2.esito_elenco == "elenco_non_inviato"
    c2.invia_rapporto(BotFinto(), 5)   # non era stato dato: si riprova
    assert c2.esito_elenco == "ok"


def test_un_servizio_ricambiato_riceve_di_nuovo_l_elenco():
    c, pipe = _client({"elenco": "ok"}, _rapporto_testo(elenco={"stato": "assente"}), {"elenco": "ok"}, _rapporto_testo())
    bot = BotFinto()
    c.invia_rapporto(bot, 5)
    c.invia_rapporto(bot, 5)
    assert _comandi(pipe) == [b"ELENCO", b"RAPPORTO", b"ELENCO", b"RAPPORTO"]


def test_fuori_da_windows_l_elenco_non_si_scarica():
    c = A.ClientAc(piattaforma="linux")
    bot = BotFinto()
    c.assicura_elenco(bot, SHA)
    assert bot.scaricato == 0 and c.elenco("x\n") is None


@pytest.mark.parametrize("testo", ["", "à\n", "x" * (A.MAX_ELENCO + 1), None])
def test_un_elenco_storto_non_arriva_alla_pipe(testo):
    c, pipe = _client()
    with pytest.raises(A.ErroreAc):
        c.elenco(testo)
    assert pipe.richieste == []


def test_il_servizio_del_bot_legge_il_testo_e_ricorda_l_impronta_del_nonce():
    chiamate = []

    class S(Servizio):
        def __init__(self): pass
        def _chiama(self, metodo, percorso, query=None, **kw):
            chiamate.append((metodo, percorso, kw.get("come_testo")))
            return ELENCO if percorso.endswith("elenco") else {"nonce": NONCE, "elenco": SHA}

    s = S()
    assert s.ac_elenco() == ELENCO and chiamate[0] == ("GET", "/api/ac/elenco", True)
    s.ac_nonce()
    assert s.elenco_impronta == SHA


def test_il_servizio_del_bot_rifiuta_un_elenco_non_ascii_o_troppo_grande():
    import io

    class Risposta(io.BytesIO):
        headers = {}
        def __enter__(self): return self
        def __exit__(self, *a): return False

    def servizio(corpo):
        return Servizio("https://bot.example", "codice", apri=lambda r, t: Risposta(corpo))

    assert servizio(ELENCO.encode()).ac_elenco() == ELENCO
    for corpo in ("è\n".encode(), b"x" * (70 * 1024 + 5)):
        with pytest.raises(ErroreServizio):
            servizio(corpo).ac_elenco()
