"""
tests/test_alias_logica.py
==========================
La parte pura degli alias a prefisso (#167, D146): nomi, prefisso, taglio del messaggio, conversione degli
argomenti nei tipi delle opzioni, regole delle Integrazioni di Discord.
"""

from __future__ import annotations

import pytest

from core.alias_comandi import (
    ALIAS_BASE,
    DatiOpzione,
    ErroreAlias,
    errore_prefisso,
    estrai_alias,
    interpreta,
    negato_dalle_integrazioni,
    normalizza_nome_alias,
    normalizza_percorso,
    prefisso_extra_effettivo,
    prefissi_effettivi,
    trova_prefisso,
    taglia,
)


def _o(nome, tipo="string", obbligatoria=False, **kw):
    return DatiOpzione(nome=nome, chiave=nome, tipo=tipo, obbligatoria=obbligatoria, **kw)


BAN = [_o("member", "user", True), _o("reason"), _o("giorni", "integer", minimo=0, massimo=7), _o("dm", "boolean")]


# ---- nomi e prefisso ----
@pytest.mark.parametrize("nome,atteso", [("P", "p"), ("  ban ", "ban"), ("禁止", "禁止"), ("a-b_c", "a-b_c")])
def test_nome_alias_valido(nome, atteso):
    assert normalizza_nome_alias(nome) == atteso


@pytest.mark.parametrize("nome,chiave", [
    ("", "alias_nome_vuoto"), ("   ", "alias_nome_vuoto"), ("a" * 17, "alias_nome_lungo"),
    ("a b", "alias_nome_caratteri"), ("a!", "alias_nome_caratteri"), ("<@1>", "alias_nome_caratteri"),
])
def test_nome_alias_non_valido(nome, chiave):
    with pytest.raises(ErroreAlias) as e:
        normalizza_nome_alias(nome)
    assert e.value.chiave == chiave


def test_prefisso_extra_e_prefissi_del_server():
    assert prefisso_extra_effettivo(None) is None  # mai scelto: solo «!»
    assert prefisso_extra_effettivo("") is None
    assert prefisso_extra_effettivo("!") is None  # «!» c'è già
    assert prefisso_extra_effettivo(" // ") == "//"
    assert prefissi_effettivi(None) == ("!",)
    assert prefissi_effettivi("//") == ("!", "//")  # «!» non si toglie mai, mai doppioni
    assert prefissi_effettivi("!") == ("!",)


def test_vince_il_prefisso_piu_lungo():
    assert trova_prefisso("//p ciao", ("!", "//")) == "//"
    assert trova_prefisso("!!p", ("!", "!!")) == "!!"
    assert trova_prefisso("!p", ("!", "!!")) == "!"
    assert trova_prefisso("ciao", ("!",)) is None


@pytest.mark.parametrize("prefisso,chiave", [
    ("!", None), ("?!", None), ("//", None), ("!!!!!", None), ("", "alias_prefisso_lunghezza"), ("!!!!!!", "alias_prefisso_lunghezza"),
    ("a", "alias_prefisso_lettere"), ("1", "alias_prefisso_lettere"), ("? ?", "alias_prefisso_lettere"),
    ("/", "alias_prefisso_slash"), ("@", "alias_prefisso_vietato"), ("<@1>", "alias_prefisso_vietato"),
    ("<:a>", "alias_prefisso_vietato"), ("/@", "alias_prefisso_vietato"),
])
def test_errore_prefisso(prefisso, chiave):
    assert errore_prefisso(prefisso) == chiave


def test_percorso_normalizzato():
    assert normalizza_percorso("  /Music   Play ") == "music play"


# ---- taglio del messaggio ----
def test_estrai_alias():
    assert estrai_alias("!B @u spam", ("!",)) == ("b", "@u spam")
    assert estrai_alias("!p", ("!",)) == ("p", "")
    assert estrai_alias("?p x", ("!", "?")) == ("p", "x")
    assert estrai_alias("!p x", ("!", "?")) == ("p", "x")  # «!» vale sempre


def test_estrai_alias_col_prefisso_piu_lungo():
    assert estrai_alias("//p ciao", ("!", "//")) == ("p", "ciao")  # non «/» + «/p»
    assert estrai_alias("!!p ciao", ("!", "!!")) == ("p", "ciao")
    assert estrai_alias("!p ciao", ("!", "!!")) == ("p", "ciao")
    assert estrai_alias("//p", ("!",)) is None  # senza extra «//» non è un prefisso


@pytest.mark.parametrize("testo,prefisso", [("ciao", ("!",)), ("! p", ("!",)), ("!", ("!",)), ("!p", ()), ("?p", ("!",)), ("!!!", ("!",)), ("!a/b", ("!",))])
def test_estrai_alias_non_scatta(testo, prefisso):
    assert estrai_alias(testo, prefisso) is None


def test_estrai_alias_taglia_gli_argomenti_lunghi():
    assert len(estrai_alias("!p " + "x" * 5000, ("!",))[1]) <= 1500


def test_taglia_virgolette():
    assert [p.testo for p in taglia('a "b c" d')] == ["a", "b c", "d"]
    assert [p.testo for p in taglia('a "b c')] == ["a", '"b', "c"]  # virgoletta non chiusa = testo


# ---- argomenti ----
def test_utente_e_testo_finale():
    r = interpreta(BAN, "<@123456789012345678> troppo   spam qui")
    assert r == {"member": ("utente", 123456789012345678), "reason": "troppo   spam qui"}


def test_id_nudo_e_menzione_con_punto_esclamativo():
    assert interpreta(BAN[:1], "<@!123456789012345678>")["member"] == ("utente", 123456789012345678)
    assert interpreta(BAN[:1], "123456789012345678")["member"] == ("utente", 123456789012345678)


def test_opzioni_a_nome_ovunque():
    r = interpreta(BAN, "<@123456789012345678> giorni=3 dm=no spam")
    assert r["giorni"] == 3 and r["dm"] is False and r["reason"] == "spam"


def test_testo_non_prende_il_resto_se_dopo_ce_una_obbligatoria():
    opz = [_o("tipo", obbligatoria=True), _o("testo", obbligatoria=True)]
    assert interpreta(opz, "alfa beta gamma") == {"tipo": "alfa", "testo": "beta gamma"}


def test_testo_tra_virgolette_come_unico_pezzo():
    assert interpreta([_o("t", obbligatoria=True)], '"ciao mondo"') == {"t": "ciao mondo"}


def test_manca_obbligatoria_dice_come_si_scrive():
    with pytest.raises(ErroreAlias) as e:
        interpreta(BAN, "")
    assert e.value.chiave == "alias_arg_manca" and e.value.valori["uso"] == "<member> [reason] [giorni] [dm]"


def test_parole_in_piu_si_rifiutano():
    with pytest.raises(ErroreAlias) as e:
        interpreta([_o("n", "integer")], "1 2")
    assert e.value.chiave == "alias_arg_troppi"


@pytest.mark.parametrize("testo,chiave", [
    ("<@123456789012345678> giorni=9", "alias_arg_massimo"), ("<@123456789012345678> giorni=-1", "alias_arg_minimo"),
    ("<@123456789012345678> giorni=abc", "alias_arg_numero"), ("<@123456789012345678> dm=forse", "alias_arg_booleano"),
    ("nome", "alias_arg_utente"),
])
def test_errori_di_conversione(testo, chiave):
    with pytest.raises(ErroreAlias) as e:
        interpreta(BAN, testo)
    assert e.value.chiave == chiave


def test_numero_non_finito_rifiutato():
    with pytest.raises(ErroreAlias):
        interpreta([_o("x", "number")], "nan")
    with pytest.raises(ErroreAlias):
        interpreta([_o("x", "number")], "inf")


def test_scelte_per_nome_o_valore_senza_maiuscole():
    opz = [_o("modo", obbligatoria=True, scelte=(("Veloce", "fast"), ("Lento", "slow")))]
    assert interpreta(opz, "veloce") == {"modo": "fast"}
    assert interpreta(opz, "SLOW") == {"modo": "slow"}
    with pytest.raises(ErroreAlias) as e:
        interpreta(opz, "boh")
    assert e.value.chiave == "alias_arg_scelta"


def test_lunghezza_del_testo():
    opz = [_o("t", obbligatoria=True, lunghezza_min=2, lunghezza_max=5)]
    with pytest.raises(ErroreAlias) as e:
        interpreta(opz, "a")
    assert e.value.chiave == "alias_arg_corto"
    with pytest.raises(ErroreAlias) as e:
        interpreta(opz, "abcdefg")
    assert e.value.chiave == "alias_arg_lungo"


def test_allegato_obbligatorio_si_rifiuta_con_il_rimando_allo_slash():
    with pytest.raises(ErroreAlias) as e:
        interpreta([_o("file", "attachment", True)], "")
    assert e.value.chiave == "alias_arg_allegato"


def test_allegato_facoltativo_si_salta():
    assert interpreta([_o("file", "attachment"), _o("nome")], "ciao") == {"nome": "ciao"}


def test_canale_e_ruolo():
    assert interpreta([_o("c", "channel", True)], "<#123456789012345678>") == {"c": ("canale", 123456789012345678)}
    assert interpreta([_o("r", "role", True)], "<@&123456789012345678>") == {"r": ("ruolo", 123456789012345678)}


# ---- Integrazioni di Discord ----
def _regole(*voci):
    return [{"id": str(i), "type": t, "permission": p} for i, t, p in voci]


def _neg(voci, utente=5, ruoli=(), canali=(10,), guild=1000):
    return negato_dalle_integrazioni(voci, utente_id=utente, ruoli_ids=set(ruoli), canale_ids=set(canali), guild_id=guild)


def test_integrazioni_senza_regole_non_nega():
    assert _neg([]) is False


def test_integrazioni_divieto_all_utente_e_permesso_all_utente():
    assert _neg(_regole((5, 2, False))) is True
    assert _neg(_regole((5, 2, True), (10, 3, False))) is False  # il permesso esplicito all'utente vince


def test_integrazioni_divieto_del_canale_e_di_tutti_i_canali():
    assert _neg(_regole((10, 3, False))) is True
    assert _neg(_regole((999, 3, False))) is True  # guild_id - 1 = tutti i canali
    assert _neg(_regole((11, 3, False))) is False  # un altro canale


def test_integrazioni_ruoli_basta_un_ruolo_che_permette():
    assert _neg(_regole((7, 1, False)), ruoli=[7]) is True
    assert _neg(_regole((7, 1, False), (8, 1, True)), ruoli=[7, 8]) is False
    assert _neg(_regole((1000, 1, False))) is True  # @everyone vietato
    assert _neg(_regole((7, 1, False)), ruoli=[]) is False  # non ha quel ruolo


def test_alias_di_base_hanno_nomi_validi_e_percorsi_normalizzati():
    for alias, percorso in ALIAS_BASE.items():
        assert normalizza_nome_alias(alias) == alias
        assert normalizza_percorso(percorso) == percorso
