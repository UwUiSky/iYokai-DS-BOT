"""
tests/test_desktop_logic.py
===========================
SPEC D.1, D.5, D.6 (#108): token personale, parole chiave, chi avvisare, link al messaggio.
"""

import pytest

from core import desktop_logic as dl


def test_token_nuovo_e_impronta():
    a, b = dl.nuovo_token(), dl.nuovo_token()
    assert a != b and dl.token_ben_formato(a)
    assert len(dl.impronta(a)) == 64 and dl.impronta(a) != a and dl.impronta(a) == dl.impronta(a)


@pytest.mark.parametrize("brutto", [None, "", "dsk_corto", "xxx_" + "a" * 43, "dsk_" + "a" * 44, "dsk_" + "a" * 42 + "!"])
def test_token_mal_formato(brutto):
    assert not dl.token_ben_formato(brutto)


def test_token_dall_intestazione():
    t = dl.nuovo_token()
    assert dl.token_dall_intestazione(f"Bearer {t}") == t and dl.token_dall_intestazione(f"bearer  {t} ") == t
    for no in (None, "", t, f"Basic {t}", "Bearer abc"):
        assert dl.token_dall_intestazione(no) is None


def test_parole_chiave():
    assert dl.normalizza_parole("Ciao, ciao\n  Il  Mio Nome ,") == ["ciao", "il mio nome"]
    assert dl.normalizza_parole("") == []
    for storto in ("a", "x" * 31):
        with pytest.raises(dl.ErroreDesktop) as e:
            dl.normalizza_parole(storto)
        assert e.value.chiave == "app_desktop_parola_non_valida"
    with pytest.raises(dl.ErroreDesktop) as e:
        dl.normalizza_parole(",".join(f"parola{i}" for i in range(11)))
    assert e.value.chiave == "app_desktop_troppe_parole"


def test_testo_breve_e_link():
    assert dl.testo_breve("a\n  b") == "a b"
    lungo = dl.testo_breve("x" * 500)
    assert len(lungo) == dl.MAX_TESTO_EVENTO and lungo.endswith("…")
    assert dl.link_messaggio(1, 2, 3) == "https://discord.com/channels/1/2/3"
    assert dl.link_messaggio(None, 2, 3) == "https://discord.com/channels/@me/2/3"


def _chi(**kw):
    base = dict(autore_id=1, contenuto="", menzionati=(), risposta_a=None, attivi={10: [], 11: ["ciao"]}, vede=lambda u: True)
    base.update(kw)
    return dl.chi_avvisare(**base)


def test_chi_avvisare_menzione_risposta_parola():
    assert _chi(menzionati=(10, 99)) == {10: "menzione"}
    assert _chi(risposta_a=10) == {10: "risposta"}
    assert _chi(menzionati=(10,), risposta_a=10) == {10: "risposta"}
    assert _chi(contenuto="Ciao a tutti") == {11: "parola"}
    assert _chi(contenuto="ciaone") == {}  # parola intera, non un pezzo
    assert _chi(menzionati=(11,), contenuto="ciao") == {11: "menzione"}


def test_chi_avvisare_mai_se_stessi_e_solo_chi_vede():
    assert _chi(autore_id=10, menzionati=(10,)) == {}
    assert _chi(menzionati=(10, 11), vede=lambda u: u == 11) == {11: "menzione"}
    assert _chi(attivi={}, menzionati=(10,)) == {}


# ---------------------------------------------------------------- DK0
def test_codice_di_accoppiamento_alfabeto_e_normalizzazione():
    for _ in range(50):
        codice = dl.nuovo_codice_accoppiamento()
        assert len(codice) == 7 and codice[3] == "-" and not set("IO01") & set(codice)
        assert dl.normalizza_codice(codice.lower()) == codice.replace("-", "") == dl.normalizza_codice(f" {codice} ")
    for no in (None, 5, "", "ABC", "ABC-DEF-G", "ABC-DE0", "ABC-DEI", "abc_def"):
        assert dl.normalizza_codice(no) is None
    assert dl.impronta_codice("ABCDEF") != dl.impronta_codice("ABCDEG") and dl.impronta_codice("ABCDEF") != dl.impronta("ABCDEF")


@pytest.mark.parametrize("nome,atteso", [
    ("PC di casa", "PC di casa"), ("  Portatile   (lavoro) ", "Portatile (lavoro)"), ("日本語 PC", "日本語 PC"), ("a" * 40, "a" * 40),
    ("", None), ("   ", None), ("a" * 41, None), ("*x*", None), ("@everyone", None), ("a`b", None), ("a\nb", "a b"), (None, None), (5, None), ("_x", None),
])
def test_nome_del_dispositivo(nome, atteso):
    assert dl.nome_dispositivo(nome) == atteso


def test_ambiti_validi_base_c_e_sempre():
    assert dl.ambiti_validi(["staff"]) == ("base", "staff") and dl.ambiti_validi([]) == ("base",)
    assert dl.ambiti_validi(("staff", "base", "staff")) == ("base", "staff")
    assert dl.ambiti_validi(["admin"]) is None and dl.ambiti_validi("base") is None and dl.ambiti_validi(None) is None


def test_etag_cambia_con_i_dati_e_if_none_match():
    a, b = dl.etag_di({"x": 1, "y": [1, 2]}), dl.etag_di({"y": [1, 2], "x": 1})
    assert a == b and a != dl.etag_di({"x": 2, "y": [1, 2]}) and a.startswith('"') and a.endswith('"')
    assert dl.etag_coincide(a, a) and dl.etag_coincide(f'"zzz", W/{a}', a)
    assert not dl.etag_coincide(None, a) and not dl.etag_coincide('"altro"', a) and not dl.etag_coincide("*", a)
