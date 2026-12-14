"""
tests/test_desktop_scritture_elevate.py
=======================================
Da elevati (modalità torneo, D197/D199) il programma non scrive in cartelle che l'utente può scrivere (giunzioni e collegamenti scambiati, scritture
come amministratore): le impostazioni si leggono soltanto, salvo lo stato del flusso del torneo che va nella cartella sicura; clip, copia della wiki e
scarico degli aggiornamenti si fermano. Cricchetto: ogni funzione di scrittura delle impostazioni deve stare nell'elenco qui sotto.
"""

import inspect
import json
from pathlib import Path

import pytest

from desktop.iyokai_desktop import impostazioni as I
from desktop.iyokai_desktop import libreria, tornei_elevazione
from desktop.iyokai_desktop.impostazioni import CHIAVI_DA_ELEVATI, Impostazioni
from desktop.iyokai_desktop.libreria import Programma
from desktop.iyokai_desktop.servizio import ErroreServizio

IMPRONTA = "ab" * 32

# funzione di scrittura -> argomenti di prova. Una funzione nuova che scrive e non sta qui fa fallire il cricchetto.
SCRITTORI = {
    "imposta_servizio": ("https://bot.example.org",), "imposta_app_id": ("123456789012345678",), "imposta_lingua": ("de",),
    "imposta_tema": ("scuro",), "imposta_flag": ("non_disturbare", True), "imposta_comando_preferito": ("giochi sala", True),
    "segna_comando_recente": ("giochi sala",), "imposta_ultimo_server_comandi": ("123456789012345678",), "imposta_tasto": ("clip", "F9"),
    "imposta_clip": (), "imposta_tornei": (), "imposta_aggiornamenti": (), "segna_versione_vista": ("1.2.3",),
    "imposta_revoche_in_coda": ([],), "segna_torneo_finito": (7,), "imposta_tornei_ac_seguiti": ([7],), "imposta_build_ac": (7, [IMPRONTA]),
    "segna_letti": ([1, 2],), "imposta_ultimo_evento": (5,), "salva_codice": ("codice-di-prova",), "dimentica_codice": (),
}
DEL_FLUSSO = {"segna_torneo_finito", "imposta_tornei_ac_seguiti", "imposta_build_ac"}


def _impostazioni(tmp_path, elevato, deposito=None):
    utente, sicura = tmp_path / "utente", tmp_path / "sicura"
    sicura.mkdir()
    imp = Impostazioni(utente, deposito)
    imp._e_elevato = lambda: elevato
    imp._file_elevato = lambda: sicura / "elevato.json"
    imp._file_da_applicare = lambda: sicura / "da_applicare.json"
    return imp, utente, sicura


def test_ogni_funzione_di_scrittura_delle_impostazioni_e_nell_elenco():
    trovate = {n for n, f in inspect.getmembers(Impostazioni, inspect.isfunction)
               if n.startswith(("imposta_", "segna_", "salva_", "dimentica_"))}
    assert trovate == set(SCRITTORI), f"funzioni di scrittura nuove o tolte: {trovate ^ set(SCRITTORI)}"


@pytest.mark.parametrize("nome", sorted(SCRITTORI))
def test_da_elevati_nessuna_scrittura_nella_cartella_dell_utente(tmp_path, nome):
    imp, utente, sicura = _impostazioni(tmp_path, True)
    getattr(imp, nome)(*SCRITTORI[nome])
    assert not utente.exists() or list(utente.rglob("*")) == [], f"{nome} ha scritto nella cartella dell'utente"
    assert {f.name for f in sicura.iterdir()} <= {"elevato.json", "da_applicare.json"}   # solo la cartella sicura, e solo i due file
    if nome in DEL_FLUSSO:
        assert (sicura / "elevato.json").exists() and not (sicura / "da_applicare.json").exists()
    if nome in ("salva_codice", "dimentica_codice"):
        assert list(sicura.iterdir()) == []   # il codice del dispositivo non si rimanda a dopo: non si scrive


def test_da_elevati_lo_stato_del_flusso_va_nella_cartella_sicura_e_si_rilegge(tmp_path):
    imp, utente, sicura = _impostazioni(tmp_path, True)
    imp.imposta_build_ac(7, [IMPRONTA])
    imp.imposta_tornei_ac_seguiti([7, 9])
    imp.segna_torneo_finito(3)
    imp.imposta_lingua("de")   # non è del flusso: va tra le modifiche da applicare a fine torneo
    dati = json.loads((sicura / "elevato.json").read_text(encoding="utf-8"))
    assert set(dati) == set(CHIAVI_DA_ELEVATI) and "lingua" not in dati
    assert json.loads((sicura / "da_applicare.json").read_text(encoding="utf-8")) == {"lingua": "de"}
    assert imp.build_ac(7) == [IMPRONTA] and imp.tornei_ac_seguiti() == [7, 9] and imp.tornei_finiti_gestiti() == [3]
    assert not utente.exists() or list(utente.rglob("*")) == []


def test_da_elevati_si_leggono_le_impostazioni_dell_utente_e_lo_stato_elevato_vince(tmp_path):
    normale, utente, sicura = _impostazioni(tmp_path, False)
    normale.imposta_lingua("fr")
    normale.imposta_tornei_ac_seguiti([1])
    elevato = Impostazioni(utente, None)
    elevato._e_elevato, elevato._file_elevato = (lambda: True), (lambda: sicura / "elevato.json")
    elevato._file_da_applicare = lambda: sicura / "da_applicare.json"
    assert elevato.lingua() == "fr" and elevato.tornei_ac_seguiti() == [1]
    elevato.imposta_tornei_ac_seguiti([1, 2])
    assert elevato.tornei_ac_seguiti() == [1, 2] and normale.tornei_ac_seguiti() == [1]   # il file dell'utente non è cambiato


def test_un_file_dello_stato_elevato_con_voci_estranee_si_ripulisce(tmp_path):
    imp, _, sicura = _impostazioni(tmp_path, True)
    (sicura / "elevato.json").write_text(json.dumps({"lingua": "de", "build_ac": {"7": [IMPRONTA]}}), encoding="utf-8")
    assert imp.build_ac(7) == [IMPRONTA] and imp.lingua() != "de"   # nel file dello stato una voce estranea non vale


def test_le_modifiche_da_elevati_si_applicano_al_primo_avvio_normale_e_il_file_si_toglie(tmp_path):
    elevato, utente, sicura = _impostazioni(tmp_path, True)
    avvisi = []
    elevato.su_rinviata = lambda: avvisi.append(1)
    elevato.imposta_lingua("de")
    elevato.imposta_tema("scuro")
    assert avvisi and elevato.lingua() == "de" and elevato.tema() == "scuro"   # da elevati si vedono già
    assert not utente.exists() or list(utente.rglob("*")) == []
    normale = Impostazioni(utente, None)
    normale._e_elevato, normale._file_elevato = (lambda: False), (lambda: sicura / "elevato.json")
    normale._file_da_applicare = lambda: sicura / "da_applicare.json"
    assert normale.lingua() != "de"
    assert normale.applica_da_torneo() is True
    assert normale.lingua() == "de" and normale.tema() == "scuro" and not (sicura / "da_applicare.json").exists()
    assert normale.applica_da_torneo() is False


def test_da_elevati_non_si_applica_niente(tmp_path):
    elevato, utente, sicura = _impostazioni(tmp_path, True)
    elevato.imposta_lingua("de")
    assert elevato.applica_da_torneo() is False and (sicura / "da_applicare.json").exists()


def test_la_frase_delle_impostazioni_rimandate_c_e_in_10_lingue():
    cartella = Path(libreria.__file__).parent / "lingue"
    for file in cartella.glob("*.json"):
        assert json.loads(file.read_text(encoding="utf-8")).get("imp_da_applicare_a_fine_torneo"), file.name


def test_da_utente_normale_le_impostazioni_si_scrivono_come_prima(tmp_path):
    imp, utente, sicura = _impostazioni(tmp_path, False)
    imp.imposta_lingua("de")
    assert imp.lingua() == "de" and (utente / "impostazioni.json").exists() and list(sicura.iterdir()) == []


def test_da_elevati_il_codice_del_dispositivo_non_si_scrive_ne_si_toglie(tmp_path):
    class Deposito:
        def __init__(self):
            self.v = {}

        def set_password(self, s, u, c):
            self.v[(s, u)] = c

        def get_password(self, s, u):
            return self.v.get((s, u))

        def delete_password(self, s, u):
            self.v.pop((s, u), None)

    dep = Deposito()
    imp, utente, _ = _impostazioni(tmp_path, True, dep)
    imp.salva_codice("x")
    assert dep.v == {} and not utente.exists()
    dep.set_password(I.SERVIZIO_CREDENZIALI, I.UTENTE_CREDENZIALI, "gia-qui")
    assert imp.dimentica_codice() is False and dep.v   # non cancella niente
    assert imp.codice() == "gia-qui"                    # ma lo legge


# ---------------------------------------------------------------- il resto del programma
@pytest.fixture
def da_elevato(tmp_path, monkeypatch):
    monkeypatch.setattr(tornei_elevazione, "e_amministratore", lambda *a, **k: True)
    imp = Impostazioni(tmp_path / "utente", None)
    imp._e_elevato = lambda: True
    return Programma(imp, servizio_di=lambda b, c: None), tmp_path


def test_da_elevati_le_clip_stanno_nella_cartella_sicura_mai_in_quelle_dell_utente(da_elevato, monkeypatch):
    p, tmp = da_elevato
    sicura = tmp / "clipsicura"
    sicura.mkdir()
    monkeypatch.setattr(libreria.cartella_sicura, "cartella_clip", lambda api=None, sid_utente=None, crea=False: sicura)
    assert p.clip_base_buffer() == sicura and p.clip_cartella() == sicura / "salvate"
    assert p.clip_galleria().cartella == sicura / "salvate" and p.clip_sessioni().cartella == sicura / "clip_sessioni"
    assert p.clip_elenco() == []
    assert not (tmp / "utente").exists()


def test_da_elevati_niente_copia_della_wiki_e_niente_scarico_degli_aggiornamenti(da_elevato):
    p, tmp = da_elevato
    p._scrivi_copia_wiki("it", "etag", {"famiglie": []})
    assert not (tmp / "utente").exists()
    with pytest.raises(ErroreServizio) as e:
        p.scarica_aggiornamento(object())
    assert e.value.codice == "aggiornamento_non_da_elevati"


def test_le_frasi_delle_clip_del_torneo_ci_sono_in_10_lingue():
    cartella = Path(libreria.__file__).parent / "lingue"
    assert len(list(cartella.glob("*.json"))) == 10
    for file in cartella.glob("*.json"):
        dati = json.loads(file.read_text(encoding="utf-8"))
        for chiave in ("err_non_da_elevati", "clip_sposta_da_torneo", "clip_del_torneo"):
            assert dati.get(chiave), (file.name, chiave)
