"""
tests/test_desktop_prog_comandi.py
==================================
Indice dei comandi e wiki di iYokai Desktop (#108, D160), lato programma e senza Qt: rotte nel servizio (con ETag e
304), testo del comando (una riga sola, mai un a capo, valori controllati), ricerca e interruttore «anche quelli che non
posso usare», preferiti e recenti, copia sul PC della wiki (rete assente, non cambiata) e «Incolla in Discord»
(spento di base, solo con la scelta della persona).
"""

import json
import urllib.error
import urllib.parse
from io import BytesIO

import pytest

from desktop.iyokai_desktop import libreria
from desktop.iyokai_desktop.impostazioni import ErroreImpostazioni, Impostazioni
from desktop.iyokai_desktop.libreria import ErroreComando, Programma
from desktop.iyokai_desktop.servizio import ErroreServizio, Servizio

SERVER = "123456789012345678"
DADO = {
    "percorso": "giochi dado", "nome": "giochi dado", "descrizione": "Tira un dado", "alias": ["tira"], "puoi": True, "motivi": [],
    "opzioni": [
        {"nome": "facce", "tipo": "integer", "obbligatoria": True, "minimo": 2, "massimo": 100},
        {"nome": "tipo", "tipo": "string", "obbligatoria": False, "scelte": [{"nome": "classico", "valore": "d6"}, {"nome": "grande", "valore": "d20"}]},
        {"nome": "segreto", "tipo": "boolean", "obbligatoria": False},
    ],
}
BAN = {"percorso": "mod-ban ban", "nome": "mod-ban ban", "descrizione": "Banna", "alias": [], "puoi": False,
       "motivi": [{"codice": "livello", "dettaglio": "modban"}], "opzioni": []}
INDICE = {"lingua": "it", "server": SERVER, "canale": None, "prefissi": ["!"], "famiglie": [
    {"nome": "giochi", "nome_mostrato": "giochi", "comandi": [DADO]}, {"nome": "mod-ban", "nome_mostrato": "mod-ban", "comandi": [BAN]}]}


class Risposta:
    def __init__(self, dati, intestazioni=None):
        self._corpo = json.dumps(dati).encode()
        self.headers = intestazioni or {}

    def read(self, n=-1):
        return self._corpo[:n] if n >= 0 else self._corpo

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Rete:
    """Risponde per percorso con (dati, etag); se l'If-None-Match coincide con l'ETag risponde 304. `giu` = rete assente."""

    def __init__(self, risposte):
        self.richieste, self.risposte, self.giu = [], risposte, False

    def __call__(self, richiesta, tempo):
        self.richieste.append(richiesta)
        if self.giu:
            raise urllib.error.URLError("rete assente")
        dati, etag = self.risposte[urllib.parse.urlsplit(richiesta.full_url).path]
        if richiesta.get_header("If-none-match") == etag:
            raise urllib.error.HTTPError(richiesta.full_url, 304, "non cambiato", {}, BytesIO(b""))
        return Risposta(dati, {"ETag": etag})


def _query(richiesta):
    return dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(richiesta.full_url).query))


@pytest.fixture
def prog(tmp_path):
    imp = Impostazioni(tmp_path, deposito=None)
    imp.imposta_servizio("https://p.example")
    imp.salva_codice("dsk_prova")
    rete = Rete({"/api/desktop/comandi": (INDICE, '"c1"'), "/api/desktop/wiki": ({"lingua": "it", "famiglie": [{"nome": "giochi", "comandi": [DADO]}]}, '"w1"')})
    p = Programma(imp, servizio_di=lambda base, codice: Servizio(base, codice, apri=rete))
    p.rete = rete
    return p


# ------------------------------------------------------------ servizio
def test_il_servizio_chiede_l_indice_con_server_canale_e_lingua(prog):
    prog.imp.imposta_lingua("ja")
    assert prog.comandi(SERVER, "999")["famiglie"][0]["nome"] == "giochi"
    r = prog.rete.richieste[0]
    assert _query(r) == {"server": SERVER, "canale": "999", "lingua": "ja"} and r.get_header("Authorization") == "Bearer dsk_prova"
    assert prog.imp.ultimo_server_comandi() == SERVER


def test_secondo_giro_con_etag_riusa_l_indice_in_mano(prog):
    assert prog.comandi(SERVER) == prog.comandi(SERVER)
    assert prog.rete.richieste[1].get_header("If-none-match") == '"c1"'
    prog.imp.imposta_lingua("fr")  # un'altra lingua è un altro indice: niente ETag di quella di prima
    prog.comandi(SERVER)
    assert prog.rete.richieste[2].get_header("If-none-match") is None


def test_indici_in_mano_sono_pochi(prog):
    for n in range(libreria.MAX_COPIE_IN_MEMORIA + 5):
        prog.comandi(f"{n + 100000000000000000}")
    assert len(prog._indici) == libreria.MAX_COPIE_IN_MEMORIA


def test_risposta_oltre_il_tetto_si_rifiuta(prog):
    from desktop.iyokai_desktop import servizio

    servizio_ = Servizio("https://p.example", "x", apri=lambda r, t: Risposta({"x": "y" * (servizio.MAX_RISPOSTA_INDICE + 10)}))
    with pytest.raises(ErroreServizio) as e:
        servizio_.comandi(SERVER)
    assert e.value.codice == "risposta_troppo_grande"


# ------------------------------------------------------------ testo del comando
def test_testo_con_nomi_della_scheda_e_obbligatorie_mancanti():
    assert libreria.testo_del_comando(DADO, {"facce": "20", "tipo": "grande"}) == ("/giochi dado facce:20 tipo:grande", [])
    assert libreria.testo_del_comando(DADO, {}) == ("/giochi dado facce:", ["facce"])
    assert libreria.testo_del_comando(DADO, {"facce": "6", "tipo": "d20", "segreto": "TRUE"})[0] == "/giochi dado facce:6 tipo:grande segreto:true"


def test_il_testo_e_su_una_riga_sola_senza_a_capo_ne_controlli():
    scheda = {"nome": "dillo", "opzioni": [{"nome": "testo", "tipo": "string", "obbligatoria": True}]}
    testo, _ = libreria.testo_del_comando(scheda, {"testo": "ciao\nmondo\r\n\t/ban\x00 tutti\x1b[0m fine"})
    assert testo == "/dillo testo:ciao mondo /ban tutti [0m fine"
    assert not any(c in testo for c in "\r\n\t\x00\x1b  ") and "\n" not in testo


@pytest.mark.parametrize("valori", [{"facce": "uno"}, {"facce": "1"}, {"facce": "101"}, {"facce": "5", "tipo": "enorme"}, {"facce": "5", "segreto": "forse"}])
def test_valori_che_non_vanno_si_rifiutano_con_il_nome_dell_opzione(valori):
    with pytest.raises(ErroreComando) as e:
        libreria.testo_del_comando(DADO, valori)
    assert e.value.codice == "valore_non_valido" and e.value.opzione in ("facce", "tipo", "segreto")


def test_testo_troppo_lungo():
    scheda = {"nome": "x", "opzioni": [{"nome": f"o{n}", "tipo": "string", "obbligatoria": False} for n in range(8)]}
    with pytest.raises(ErroreComando) as e:
        libreria.testo_del_comando(scheda, {f"o{n}": "a" * libreria.MAX_VALORE_OPZIONE for n in range(8)})
    assert e.value.codice == "testo_troppo_lungo"


# ------------------------------------------------------------ ricerca e «anche quelli che non posso usare»
def test_ricerca_per_nome_descrizione_alias_e_opzione():
    f = INDICE["famiglie"]
    nomi = lambda r: [c["percorso"] for fam in r for c in fam["comandi"]]  # noqa: E731
    assert nomi(libreria.cerca_comandi(f, "dado")) == ["giochi dado"]
    assert nomi(libreria.cerca_comandi(f, "TIRA")) == ["giochi dado"]  # alias
    assert nomi(libreria.cerca_comandi(f, "facce")) == ["giochi dado"]  # opzione
    assert nomi(libreria.cerca_comandi(f, "tira un")) == ["giochi dado"] and nomi(libreria.cerca_comandi(f, "banna")) == []


def test_chi_non_si_puo_usare_si_vede_solo_se_si_chiede():
    f = INDICE["famiglie"]
    assert [fam["nome"] for fam in libreria.cerca_comandi(f)] == ["giochi"]
    tutti = libreria.cerca_comandi(f, solo_utilizzabili=False)
    assert [fam["nome"] for fam in tutti] == ["giochi", "mod-ban"] and tutti[1]["comandi"][0]["motivi"][0]["codice"] == "livello"
    assert f[1]["comandi"] == [BAN]  # i dati in mano non cambiano


def test_solo_preferiti():
    f = INDICE["famiglie"]
    assert libreria.cerca_comandi(f, solo_utilizzabili=False, preferiti=["mod-ban ban"], solo_preferiti=True)[0]["comandi"] == [BAN]
    assert libreria.cerca_comandi(f, preferiti=[], solo_preferiti=True) == []


# ------------------------------------------------------------ preferiti e recenti
def test_preferiti_e_recenti_si_ricordano_con_tetti(prog):
    imp = prog.imp
    imp.imposta_comando_preferito("giochi dado", True)
    imp.imposta_comando_preferito("giochi dado", True)
    imp.imposta_comando_preferito("mod-ban ban", True)
    imp.imposta_comando_preferito("giochi dado", False)
    assert imp.comandi_preferiti() == ["mod-ban ban"]
    for n in range(20):
        imp.segna_comando_recente(f"giochi c{n}")
    imp.segna_comando_recente("giochi c3")
    recenti = imp.comandi_recenti()
    assert len(recenti) == 15 and recenti[0] == "giochi c3" and recenti.count("giochi c3") == 1


def test_preferiti_pieni_e_percorsi_storti(prog):
    for n in range(50):
        prog.imp.imposta_comando_preferito(f"giochi c{n}", True)
    with pytest.raises(ErroreImpostazioni) as e:
        prog.imp.imposta_comando_preferito("giochi altro", True)
    assert e.value.codice == "preferiti_pieni"
    for storto in ("", "a/b", "x" * 121, "a;b", "a\nb"):
        with pytest.raises(ErroreImpostazioni):
            prog.imp.segna_comando_recente(storto)


def test_file_delle_impostazioni_rovinato_non_rompe_l_elenco(prog):
    prog.imp._file.write_text(json.dumps({"comandi_preferiti": ["ok uno", 5, None, "a/b", "ok uno"], "comandi_recenti": "no", "comandi_server": "x"}), encoding="utf-8")
    assert prog.imp.comandi_preferiti() == ["ok uno"] and prog.imp.comandi_recenti() == [] and prog.imp.ultimo_server_comandi() is None


# ------------------------------------------------------------ wiki con copia sul PC
def test_la_wiki_si_copia_sul_pc_e_si_legge_senza_rete(prog):
    dati, da_copia = prog.wiki()
    assert dati["famiglie"][0]["nome"] == "giochi" and da_copia is False
    assert prog.wiki_locale() == dati
    prog.rete.giu = True
    assert prog.wiki() == (dati, True)  # rete assente: la copia


def test_wiki_non_cambiata_usa_la_copia_e_manda_l_etag(prog):
    prog.wiki()
    dati, da_copia = prog.wiki()
    assert prog.rete.richieste[1].get_header("If-none-match") == '"w1"' and da_copia is False and dati["famiglie"]


def test_wiki_per_lingua_e_senza_copia_ne_rete_l_errore_sale(prog):
    prog.rete.giu = True
    with pytest.raises(ErroreServizio) as e:
        prog.wiki()
    assert e.value.codice == "rete_non_raggiungibile" and prog.wiki_locale() is None
    prog.rete.giu = False
    prog.wiki()
    prog.imp.imposta_lingua("ko")  # un'altra lingua ha un'altra copia
    assert prog.wiki_locale() is None


def test_copia_della_wiki_rovinata_si_ignora(prog):
    prog.wiki()
    prog._file_wiki("it").write_text("{non json", encoding="utf-8")
    assert prog.wiki_locale() is None
    prog._file_wiki("it").write_text(json.dumps({"dati": {"famiglie": "no"}}), encoding="utf-8")
    assert prog.wiki_locale() is None


def test_un_errore_del_servizio_che_non_e_di_rete_non_si_nasconde_con_la_copia(prog):
    prog.wiki()

    def rotta(richiesta, tempo):
        raise urllib.error.HTTPError(richiesta.full_url, 401, "x", {}, BytesIO(b'{"errore":"token_non_valido"}'))

    prog._servizio_di = lambda base, codice: Servizio(base, codice, apri=rotta)
    with pytest.raises(ErroreServizio) as e:
        prog.wiki()
    assert e.value.codice == "token_non_valido"


def test_pagina_della_wiki_nel_browser_solo_sul_nostro_servizio(prog):
    aperti = []
    apri = lambda url: aperti.append(url) or True  # noqa: E731
    assert prog.pagina_wiki_nel_browser("giochi dado", apri=apri) and aperti == ["https://p.example/wiki/giochi/dado"]
    for storto in ("", "../x", "a b/../c", "a?b", "https://altro.example/x"):
        assert prog.pagina_wiki_nel_browser(storto, apri=apri) is False
    assert len(aperti) == 1


# ------------------------------------------------------------ copia e «Incolla in Discord»
class Incollatore:
    def __init__(self):
        self.volte = 0

    def porta_e_incolla(self):
        self.volte += 1


def test_copia_mette_negli_appunti_e_tra_i_recenti(prog):
    appunti = []
    prog.copia_comando("/giochi dado facce:6", appunti.append, "giochi dado")
    assert appunti == ["/giochi dado facce:6"] and prog.imp.comandi_recenti() == ["giochi dado"]


def test_incolla_in_discord_e_acceso_di_base(prog):
    """D182: acceso di base; mai Invio (lo prova test_desktop_gui_incolla). Si spegne dalle impostazioni."""
    assert prog.imp.flag("incolla_discord") is True
    appunti, inc = [], Incollatore()
    prog.incolla_in_discord("/x", appunti.append, inc, "x")
    assert appunti == ["/x"] and inc.volte == 1


def test_gli_interruttori_hanno_il_loro_valore_di_base_e_la_scelta_resta(tmp_path):
    """Solo «Incolla in Discord» è acceso di base (D182); chi lo spegne lo ritrova spento dopo il riavvio."""
    imp = Impostazioni(tmp_path, None)
    assert (imp.flag("incolla_discord"), imp.flag("non_disturbare"), imp.flag("avvio_con_windows")) == (True, False, False)
    imp.imposta_flag("incolla_discord", False)
    assert Impostazioni(tmp_path, None).flag("incolla_discord") is False
    (tmp_path / "impostazioni.json").write_text('{"incolla_discord": "forse"}', encoding="utf-8")
    assert Impostazioni(tmp_path, None).flag("incolla_discord") is True  # un valore storto torna a quello di base


def test_incolla_in_discord_spento_dalla_persona_non_fa_niente(prog):
    prog.imp.imposta_flag("incolla_discord", False)
    assert prog.imp.flag("incolla_discord") is False
    appunti, inc = [], Incollatore()
    with pytest.raises(ErroreComando) as e:
        prog.incolla_in_discord("/x", appunti.append, inc, "x")
    assert e.value.codice == "incolla_spento" and appunti == [] and inc.volte == 0


def test_incolla_in_discord_acceso_copia_e_poi_incolla(prog):
    prog.imp.imposta_flag("incolla_discord", True)
    appunti, inc = [], Incollatore()
    prog.incolla_in_discord("/giochi dado facce:6", appunti.append, inc, "giochi dado")
    assert appunti == ["/giochi dado facce:6"] and inc.volte == 1 and prog.imp.comandi_recenti() == ["giochi dado"]
