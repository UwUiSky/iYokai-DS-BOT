"""
tests/test_sicurezza_iniezioni_sc1.py
=====================================
Correzioni di sicurezza SC1 (iniezioni tecniche, #150): ReDoS del bottone «Traduci», ban dell'import JSON sopra la
gerarchia, formule nei CSV, memoria delle regex degli admin, doppio «Accetta» nelle sfide.
Funzioni coperte: SPEC §5.13, §4 (backup), §9 (sfide)
"""
import time

from core import moderazione_traduci as mt


def test_traduci_testo_ostile_non_blocca():
    for testo in (
        "Segnaposto: " + (", , , , , , , " * 20)[:100] + "§",
        ("a" * 10_000),
        (", " * 5_000),
        ("{x} " * 2_500),
    ):
        inizio = time.monotonic()
        mt.riconosci(testo, "it")
        assert time.monotonic() - inizio < 0.2


def test_traduci_modello_con_segnaposti_resta_uguale():
    from core import i18n
    cat = i18n.carica_catalogo()["it"]
    provati = 0
    for chiave, testo in cat.items():
        if not isinstance(testo, str) or "{" not in testo:
            continue
        try:
            scritto = i18n.t(chiave, "it", **{n: "VAL" for n in mt._PLACEHOLDER.findall(testo)})
        except Exception:
            continue
        trovato = mt.riconosci(scritto, "it")
        if trovato is not None and len(set(mt._PLACEHOLDER.findall(testo))) == len(mt._PLACEHOLDER.findall(testo)):
            assert set(trovato[1]) == set(mt._PLACEHOLDER.findall(cat[trovato[0]]))
            provati += 1
    assert provati > 20
