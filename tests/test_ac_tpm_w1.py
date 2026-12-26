"""
tests/test_ac_tpm_w1.py
=======================
W1 (SCF4b, D210): la chiave del torneo nata nel TPM e certificata dalla AIK attivata (dichiarazione PCP_KEY_ATTESTATION_BLOB di
NCryptCreateClaim, TPM2_Certify) e la quote su H(nonce || H(corpo)). Il server dice «attestata» solo con la catena intera;
altrimenti `tpm_non_attestato` (e `tpm_chiave_non_attestata` per una certificazione che non torna). Dati finti ma con le strutture
vere della specifica TPM 2.0 e di Windows, firmati con chiavi RSA ed ECC vere.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import struct

import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa

from core import ac_firma_logic as F
from core import ac_rischio_logic as K
from core import ac_tpm_logic as T
from tests import test_ac_tpm as TT
from tests.support.ac_firma_finta import PC

SESSIONE = ec.generate_private_key(ec.SECP256R1())     # la chiave del torneo nel TPM del PC
CORPO = hashlib.sha256(b'{"versione":1,"nonce":"' + TT.NONCE.encode() + b'","driver":{}').hexdigest()


def _punto(chiave) -> str:
    n = chiave.public_key().public_numbers()
    return (n.x.to_bytes(32, "big") + n.y.to_bytes(32, "big")).hex()


LEGAME = dataclasses.replace(TT.LEGAME, chiave=_punto(SESSIONE), corpo_sha256=CORPO)


def area_ecc(chiave=SESSIONE, attributi: int = T.ATTR_CHIAVE_TORNEO | 0x40) -> bytes:
    """TPMT_PUBLIC di una chiave ECC P-256 di firma (ECDSA SHA-256), come la crea il Platform Crypto Provider."""
    n = chiave.public_key().public_numbers()
    byte, curva = (48, 0x0004) if isinstance(chiave.curve, ec.SECP384R1) else (32, 0x0003)   # TPM_ECC_NIST_P384 / P256
    return (struct.pack(">HHI", T.ALG_ECC, 0x000B, attributi) + TT.b2b(b"") + struct.pack(">H", T.ALG_NULL)
            + struct.pack(">HH", T.ALG_ECDSA, 0x000B) + struct.pack(">H", curva) + struct.pack(">H", T.ALG_NULL)
            + TT.b2b(n.x.to_bytes(byte, "big")) + TT.b2b(n.y.to_bytes(byte, "big")))


def certificazione(area: bytes | None = None, extra: bytes | None = None, firma_con=TT.AIK, firmatario: bytes | None = None,
                   nome_certificato: bytes | None = None, rompi=False, blob_pcp=True) -> str:
    """PCP_KEY_ATTESTATION_BLOB: intestazione, TPMS_ATTEST di TPM2_Certify, TPMT_SIGNATURE della AIK, blob della chiave."""
    area = area_ecc() if area is None else area
    attest = (struct.pack(">IH", T.TPM_GENERATED, T.ST_ATTEST_CERTIFY)
              + TT.b2b(firmatario if firmatario is not None else TT.nome(TT.tpmt_public(TT.AIK)))
              + TT.b2b(hashlib.sha1(bytes.fromhex(TT.NONCE)).digest() if extra is None else extra)   # PCP: SHA-1 del nonce
              + struct.pack(">QIIB", 10, 2, 3, 1) + struct.pack(">Q", 0x0001000200030004)
              + TT.b2b(nome_certificato if nome_certificato is not None else TT.nome(area)) + TT.b2b(b"\x00\x0b" + bytes(32)))
    sig = firma_con.sign(attest, padding.PKCS1v15(), hashes.SHA256())
    if rompi:
        sig = bytes([sig[0] ^ 1]) + sig[1:]
    tpmt_sig = struct.pack(">HH", T.ALG_RSASSA, 0x000B) + TT.b2b(sig)
    pubblica = TT.b2b(area)
    chiave = (struct.pack("<II", T.MAGIA_BLOB_PCP, 16) + struct.pack("<II", 0x2, 0) + pubblica + TT.b2b(b"privata")) if blob_pcp \
        else pubblica
    testa = struct.pack("<6I", 0x5344414B, 2, 24, len(attest), len(tpmt_sig), len(chiave))
    return (testa + attest + tpmt_sig + chiave).hex()


def rapporto_w1(**tpm) -> dict:
    """Un rapporto con tutta la catena: quote su H(nonce || H(corpo)) e la chiave del torneo certificata."""
    pcr = T.rifai_pcr(TT.eventi_log()) + [bytes(32)] * 16
    dich, legame = TT.quote(bytes.fromhex(T.qualifica(TT.NONCE, CORPO)), pcr, TT.tpmt_public(TT.AIK))
    base = {"dichiarazione": dich, "aik": legame, "chiave_attestata": certificazione()}
    base.update(tpm)
    return TT.rapporto(**base)


def valuta(r: dict, legame=LEGAME):
    return T.valuta(r, TT.CATENA["archivio"], legame)


def test_la_catena_intera_e_attestata_senza_segnali():
    esito = valuta(rapporto_w1())
    assert esito.segnali == [] and esito.quote == "valida" and esito.attestata
    assert T.chiave_attestata(rapporto_w1()["tpm"], TT.NONCE, LEGAME) == "valida"
    for extra in (bytes.fromhex(TT.NONCE), hashlib.sha256(bytes.fromhex(TT.NONCE)).digest()):   # Windows: nonce o sua impronta
        assert valuta(rapporto_w1(chiave_attestata=certificazione(extra=extra))).attestata
    assert valuta(rapporto_w1(chiave_attestata=certificazione(blob_pcp=False))).attestata       # TPM2B_PUBLIC senza intestazione PCP


def test_la_catena_regge_il_passaggio_dallo_schema_del_server():
    from core.anticheat.ac_rapporto_logic import _SPEC, _Conto, _pulisci_valore
    r, conto = rapporto_w1(), _Conto()
    r["tpm"] = _pulisci_valore(_SPEC["tpm"], r["tpm"], conto)
    assert conto.scartati == 0 and valuta(r).attestata


@pytest.mark.parametrize("rotta", [
    {"extra": b"\x01" * 20},                                                     # nonce di un altro rapporto
    {"firma_con": rsa.generate_private_key(public_exponent=65537, key_size=2048)},   # firmata da un'altra chiave
    {"rompi": True},                                                             # firma alterata
    {"firmatario": TT.nome(b"altra")},                                           # firmatario non è la AIK attivata
    {"nome_certificato": TT.nome(b"altra chiave")},                              # il nome non è quello della parte pubblica
    {"area": area_ecc(ec.generate_private_key(ec.SECP256R1()))},                 # certifica un'altra chiave del TPM
    {"area": area_ecc(attributi=T.ATTR_SIGN | T.ATTR_SENSITIVE_ORIGIN)},         # non fixedTPM: importata o esportabile
    {"area": area_ecc(attributi=T.ATTR_CHIAVE_TORNEO | T.ATTR_DECRYPT)},         # anche per decifrare
    {"area": area_ecc(ec.generate_private_key(ec.SECP384R1()))},                 # non P-256
])
def test_una_certificazione_che_non_torna_non_attesta(rotta):
    esito = valuta(rapporto_w1(chiave_attestata=certificazione(**rotta)))
    assert esito.segnali == ["tpm_chiave_non_attestata", "tpm_non_attestato"] and not esito.attestata
    assert esito.quote == "valida"                                                # la quote da sola resta buona


def test_dati_storti_o_corti_non_fanno_cadere_niente():
    for grezza in ("00" * 10, "00" * 40, certificazione()[:-10], "zz"):
        assert T.chiave_attestata({"chiave_attestata": grezza, "aik": rapporto_w1()["tpm"]["aik"]}, TT.NONCE, LEGAME) == "non_valida"
    assert T.chiave_attestata({"aik": "00"}, TT.NONCE, LEGAME) == "assente"
    assert T.chiave_attestata(rapporto_w1()["tpm"], TT.NONCE, TT.LEGAME) == "non_valida"         # chiave del torneo non nota


def test_ogni_pezzo_che_manca_toglie_l_attestazione():
    senza_chiave = valuta(rapporto_w1(chiave_attestata=None))
    assert senza_chiave.segnali == ["tpm_non_attestato"] and not senza_chiave.attestata          # build vecchia o TPM che non certifica
    pcr = T.rifai_pcr(TT.eventi_log()) + [bytes(32)] * 16
    dich, legame = TT.quote(bytes.fromhex(TT.NONCE), pcr, TT.tpmt_public(TT.AIK))                # quote con il solo nonce
    solo_nonce = valuta(rapporto_w1(dichiarazione=dich, aik=legame))
    assert solo_nonce.segnali == ["tpm_non_attestato", "tpm_quote_senza_corpo"] and not solo_nonce.attestata
    altro_corpo = valuta(rapporto_w1(), dataclasses.replace(LEGAME, corpo_sha256="cd" * 32))     # quote di un altro rapporto
    assert "tpm_quote_nonce_diverso" in altro_corpo.segnali and not altro_corpo.attestata
    senza_ek = T.valuta(rapporto_w1(), TT.VUOTO, LEGAME)                                         # EK senza radice nota
    assert "tpm_non_attestato" in senza_ek.segnali and not senza_ek.attestata
    assert not T.valuta(rapporto_w1(), TT.CATENA["archivio"], None).attestata                    # AIK non attivata
    assert "tpm_non_attestato" not in T.valuta(rapporto_w1(), TT.CATENA["archivio"], None).segnali   # lo dice tpm_aik_non_legata


def test_i_segnali_nuovi_pesano_e_hanno_il_testo():
    for nome in ("tpm_chiave_non_attestata", "tpm_quote_senza_corpo", "tpm_non_attestato"):
        assert nome in T.SEGNALI and K.SEGNALI[nome][1] == "tpm"
    assert K.SEGNALI["tpm_chiave_non_attestata"][0] > K.SEGNALI["tpm_non_attestato"][0]


def test_il_corpo_e_il_testo_firmato_prima_della_sezione_tpm():
    r = {"versione": 1, "nonce": TT.NONCE, "driver": {"versione": "1.0"}, "bios": {"nota": '"tpm":{"presente":'},
         "tpm": {"presente": True, "versione": 2}, "hwid": {}}
    testo = json.dumps(r, separators=(",", ":")).encode("ascii")
    letto = F.leggi_risposta(PC.risposta(r))
    atteso = hashlib.sha256(testo[:testo.index(b',"tpm":{"presente":')]).hexdigest()
    assert letto.corpo_sha256 == atteso and F.corpo_sha256(testo) == atteso      # una stringa con quel testo è scappata (\")
    assert F.leggi_risposta(PC.risposta({"versione": 1, "nonce": TT.NONCE})).corpo_sha256 == ""


def test_il_servizio_passa_il_corpo_alla_verifica():
    from pathlib import Path

    src = (Path(__file__).resolve().parents[1] / "core" / "anticheat" / "iyokai_ac_servizio.py").read_text(encoding="utf-8")
    assert 'dict(sessione) | {"corpo_sha256": letto.corpo_sha256}' in src
    assert 'sessione.get("corpo_sha256", "")) if match is not None else None' in src
