"""
tests/test_clip_logic.py
========================
Clip di iYokai Desktop (CL2, D159): tipo dai byte, titoli puliti, codici, limiti.
"""

import pytest

from core import clip_logic as c

MP4 = b"\x00\x00\x00\x20ftypisom\x00\x00\x02\x00isomiso2avc1mp41" + b"\x00" * 40
WEBM = b"\x1a\x45\xdf\xa3\x9f\x42\x86\x81\x01\x42\xf7\x81\x01\x42\xf2\x81\x04\x42\xf3\x81\x08\x42\x82\x84webm" + b"\x00" * 30


def test_tipo_dai_byte_mp4_e_webm():
    assert c.tipo_dai_byte(MP4) == "mp4"
    assert c.tipo_dai_byte(WEBM) == "webm"


@pytest.mark.parametrize("testa", [
    b"", b"MZ\x90\x00" + b"\x00" * 60, b"GIF89a" + b"\x00" * 60, b"\x00\x00\x00\x20ftypheic" + b"\x00" * 40,
    b"\x00\x00\x00\x20ftypavif" + b"\x00" * 40, b"\x1a\x45\xdf\xa3\x93\x42\x82\x88matroska" + b"\x00" * 30,
    b"<html>" + b"\x00" * 60,
])
def test_altri_byte_non_sono_video(testa):
    assert c.tipo_dai_byte(testa) is None


def test_il_nome_del_cliente_non_conta_per_il_file():
    assert c.nome_file("abc23", "mp4") == "clip-abc23.mp4"


def test_titolo_pulito_e_tagliato():
    assert c.pulisci_titolo("  ciao\x00\n\t mondo  ", 100) == "ciao mondo"
    assert len(c.pulisci_titolo("a" * 500, c.MAX_TITOLO)) == c.MAX_TITOLO
    assert c.pulisci_titolo("@everyone", 100) == "@\u200beveryone"
    assert c.pulisci_titolo("   ", 100) == ""


def test_codici_validi_e_diversi():
    codici = {c.nuovo_codice() for _ in range(200)}
    assert len(codici) == 200 and all(c.codice_valido(x) for x in codici)
    assert not any(ch in x for x in codici for ch in "0o1li")
    for storto in ("", "ab", "a" * 40, "ABC DEF", "../x", "abc-def"):
        assert not c.codice_valido(storto)


def test_decisione_dimensione():
    assert c.controlla_dimensione(0, 100) == c.ERR_VUOTA
    assert c.controlla_dimensione(c.MAX_BYTE + 1, c.MAX_BYTE) == c.ERR_TROPPO_GRANDE
    assert c.controlla_dimensione(5_000_000, 4_000_000) == c.ERR_TROPPO_GRANDE  # server con meno boost
    assert c.controlla_dimensione(5_000_000, c.MAX_BYTE) is None


def test_limiti_per_utente_e_globali():
    assert c.controlla_limiti(utente_oggi=c.LIMITE_UTENTE_GIORNO, totale_oggi=0, utente_totale=0) == c.ERR_LIMITE_GIORNO
    assert c.controlla_limiti(utente_oggi=0, totale_oggi=c.LIMITE_GLOBALE_GIORNO, utente_totale=0) == c.ERR_LIMITE_GLOBALE
    assert c.controlla_limiti(utente_oggi=0, totale_oggi=0, utente_totale=c.MAX_CLIP_UTENTE) == c.ERR_TROPPE_CLIP
    assert c.controlla_limiti(utente_oggi=1, totale_oggi=1, utente_totale=1) is None


def test_durata_valida_e_tagliata():
    assert c.durata_valida("120") == 120 and c.durata_valida("x") == 0 and c.durata_valida("-4") == 0
    assert c.durata_valida("999999") == c.MAX_DURATA_S
