"""
tests/test_cartelle_auto.py
===========================
Le cartelle di lavoro si creano da sole, due volte di seguito senza errori, anche quelle scelte nel .env (AU, D161).
"""

from core.cartelle import crea_cartelle


def test_crea_le_fisse_e_quelle_del_env(tmp_path):
    ambiente = {"VOCE_CACHE_DIR": "data/voce_cache", "MAIN_RADIO_LOCAL_FOLDER": "musica/radio", "MUSICA_CARTELLA_OWNER": ""}
    pronte = crea_cartelle(tmp_path, ambiente)
    for nome in ("logs", "data", "data/automod", "data/voce_cache", "musica/radio"):
        assert (tmp_path / nome).is_dir()
    assert len(pronte) == len(set(pronte))


def test_idempotente(tmp_path):
    crea_cartelle(tmp_path, {})
    (tmp_path / "logs" / "x.log").write_text("ciao")
    crea_cartelle(tmp_path, {})
    assert (tmp_path / "logs" / "x.log").read_text() == "ciao"


def test_un_errore_non_ferma(tmp_path):
    (tmp_path / "data").write_text("sono un file")  # data non puo' essere cartella
    pronte = crea_cartelle(tmp_path, {})
    assert (tmp_path / "logs") in pronte and (tmp_path / "data/automod") not in pronte


def test_percorso_assoluto_del_env(tmp_path):
    fuori = tmp_path / "fuori" / "cache"
    crea_cartelle(tmp_path / "bot", {"VOCE_CACHE_DIR": str(fuori)})
    assert fuori.is_dir()
