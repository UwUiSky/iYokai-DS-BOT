"""
tests/test_ac_tpm.py
====================
TPM nel rapporto di iYokai AC (D205): quote costruita come la fa il TPM (TPMS_ATTEST, TPMT_SIGNATURE, TPMT_PUBLIC della
chiave di attestazione, dichiarazione di Windows) con chiavi software; catena EK finta e radici vere dei costruttori
(data/tpm_radici); tipo di TPM confrontato con CPU e scheda madre.
Funzioni coperte: SPEC D.19 (#179, D205)
"""

from __future__ import annotations

import datetime
import hashlib
import struct

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import NameOID

from core import ac_rischio_logic as K
from core import ac_tpm_certificati as C
from core import ac_tpm_logic as T

NONCE = "ab" * 32
AIK = rsa.generate_private_key(public_exponent=65537, key_size=2048)
EK = rsa.generate_private_key(public_exponent=65537, key_size=2048)


# ------------------------------------------------------------------ costruzione delle strutture TPM
def b2b(dati: bytes) -> bytes:
    return struct.pack(">H", len(dati)) + dati


def tpmt_public(chiave, attributi: int = T.ATTR_AIK | 0x40) -> bytes:
    n = chiave.public_key().public_numbers()
    return (struct.pack(">HHI", T.ALG_RSA, 0x000B, attributi) + b2b(b"") + struct.pack(">H", T.ALG_NULL)
            + struct.pack(">HH", T.ALG_RSASSA, 0x000B) + struct.pack(">HI", 2048, 0) + b2b(n.n.to_bytes(256, "big")))


def nome(area: bytes) -> bytes:
    return struct.pack(">H", 0x000B) + hashlib.sha256(area).digest()


def eventi_log() -> list[dict]:
    return [{"pcr": p, "d": hashlib.sha256(bytes([p, k])).hexdigest()} for p in range(8) for k in range(3)]


def quote(extra: bytes, pcr: list[bytes], area: bytes, firma_con=AIK, rompi_firma=False, mask=b"\xff\x00\x00") -> tuple[str, str]:
    digest = hashlib.sha256(b"".join(pcr[i] for i in range(24) if mask[i // 8] >> (i % 8) & 1)).digest()
    attest = (struct.pack(">IH", T.TPM_GENERATED, T.ST_ATTEST_QUOTE) + b2b(nome(area)) + b2b(extra)
              + struct.pack(">QIIB", 1, 2, 3, 1) + struct.pack(">Q", 0x0001000200030004)
              + struct.pack(">IHB", 1, 0x000B, 3) + mask + b2b(digest))
    sig = firma_con.sign(attest, padding.PKCS1v15(), hashes.SHA256())
    if rompi_firma:
        sig = bytes([sig[0] ^ 1]) + sig[1:]
    tpmt_sig = struct.pack(">HH", T.ALG_RSASSA, 0x000B) + b2b(sig)
    valori = b"".join(pcr)
    dich = struct.pack("<6I", 0x74616C70, 0, 0x000B, len(tpmt_sig), len(attest) + 2, len(valori)) + tpmt_sig + b2b(attest) + valori
    legame = b2b(area) + b2b(b"creazione") + b2b(b"attest") + b"firma"
    return dich.hex(), legame.hex()


def ek_blob(chiave=EK) -> str:
    n = chiave.public_key().public_numbers()
    esp = n.e.to_bytes(3, "big")
    return (struct.pack("<6I", T.BCRYPT_RSAPUBLIC_MAGIC, 2048, len(esp), 256, 0, 0) + esp + n.n.to_bytes(256, "big")).hex()


def rapporto(**tpm) -> dict:
    eventi = eventi_log()
    pcr = T.rifai_pcr(eventi) + [bytes(32)] * 16
    area = tpmt_public(AIK)
    dich, legame = quote(bytes.fromhex(NONCE), pcr, area)
    base = {"presente": True, "versione": 2, "interfaccia": 3, "produttore": 0x494E5443, "firmware": 0x0001000200030004,
            "ek_pub": ek_blob(), "ek_certificato": None, "aik": legame, "dichiarazione": dich, "log_algoritmo": 11,
            "log_localita": 0, "log_troncato": False, "log_eventi": eventi}
    base.update(tpm)
    return {"nonce": NONCE, "tpm": base, "smm": {"cpu": {"produttore": "intel"}},
            "bios_impronta": {"scheda": {"produttore": "ASUSTeK COMPUTER INC.", "prodotto": "PRIME Z790-P"}},
            "hwid": {"telaio": 3}}


VUOTO = C.Archivio()


# ------------------------------------------------------------------ quote
def test_una_quote_giusta_non_da_segnali():
    esito = T.valuta(rapporto(), VUOTO)
    assert esito.segnali == [] and esito.quote == "valida" and esito.tipo == "firmware_cpu" and esito.costruttore == "INTC"


def test_nonce_diverso_firma_rotta_e_pcr_diversi_dal_log():
    r = rapporto()
    r["nonce"] = "cd" * 32
    assert T.valuta(r, VUOTO).segnali == ["tpm_quote_nonce_diverso"]
    eventi = eventi_log()
    pcr = T.rifai_pcr(eventi) + [bytes(32)] * 16
    rotta, legame = quote(bytes.fromhex(NONCE), pcr, tpmt_public(AIK), rompi_firma=True)
    assert "tpm_quote_non_valida" in T.valuta(rapporto(dichiarazione=rotta, aik=legame), VUOTO).segnali
    altro_log = [dict(e) for e in eventi]
    altro_log[0]["d"] = "00" * 32                    # il log dice altro rispetto ai PCR firmati
    assert T.valuta(rapporto(log_eventi=altro_log), VUOTO).segnali == ["tpm_pcr_diversi_dal_log"]
    assert T.valuta(rapporto(log_eventi=altro_log, log_troncato=True), VUOTO).segnali == []


def test_il_nonce_puo_essere_la_sua_impronta():
    pcr = T.rifai_pcr(eventi_log()) + [bytes(32)] * 16
    dich, legame = quote(hashlib.sha256(bytes.fromhex(NONCE)).digest(), pcr, tpmt_public(AIK))
    assert T.valuta(rapporto(dichiarazione=dich, aik=legame), VUOTO).segnali == []


def test_chiave_di_attestazione_falsa_o_non_del_tpm():
    pcr = T.rifai_pcr(eventi_log()) + [bytes(32)] * 16
    altra = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    dich, legame = quote(bytes.fromhex(NONCE), pcr, tpmt_public(AIK), firma_con=altra)      # firma di un'altra chiave
    assert "tpm_quote_non_valida" in T.valuta(rapporto(dichiarazione=dich, aik=legame), VUOTO).segnali
    area = tpmt_public(AIK, attributi=T.ATTR_SIGN | T.ATTR_SENSITIVE_ORIGIN)              # non ristretta, esportabile
    dich, legame = quote(bytes.fromhex(NONCE), pcr, area)
    assert "tpm_quote_non_valida" in T.valuta(rapporto(dichiarazione=dich, aik=legame), VUOTO).segnali
    dich, _ = quote(bytes.fromhex(NONCE), pcr, tpmt_public(altra))                          # firmatario diverso dalla AIK
    assert "tpm_quote_non_valida" in T.valuta(rapporto(dichiarazione=dich), VUOTO).segnali


def test_pcr_di_avvio_tutti_nella_quote_e_digest_giusto():
    pcr = T.rifai_pcr(eventi_log()) + [bytes(32)] * 16
    dich, legame = quote(bytes.fromhex(NONCE), pcr, tpmt_public(AIK), mask=b"\x0f\x00\x00")   # solo PCR 0-3
    assert "tpm_quote_non_valida" in T.valuta(rapporto(dichiarazione=dich, aik=legame), VUOTO).segnali
    grezza = bytearray(bytes.fromhex(rapporto()["tpm"]["dichiarazione"]))
    grezza[-24 * 32] ^= 1                               # il PCR0 cambiato dopo la firma (il digest non torna)
    assert "tpm_quote_non_valida" in T.valuta(rapporto(dichiarazione=grezza.hex()), VUOTO).segnali


def test_quote_assente_o_rotta():
    assert T.valuta(rapporto(dichiarazione=None), VUOTO).segnali == ["tpm_quote_assente"]
    assert T.valuta(rapporto(dichiarazione="00" * 30), VUOTO).segnali == ["tpm_quote_non_valida"]
    assert T.valuta({"tpm": {"presente": False}}, VUOTO).segnali == []
    assert T.valuta({}, VUOTO).tipo == "assente"


def test_firmware_dichiarato_diverso_da_quello_firmato():
    assert T.valuta(rapporto(firmware=5), VUOTO).segnali == ["tpm_dati_incoerenti"]


def test_localita_di_avvio_e_rifacimento():
    assert T.rifai_pcr([], 3)[0] == bytes(31) + b"\x03"
    d = "11" * 32
    assert T.rifai_pcr([{"pcr": 2, "d": d}])[2] == hashlib.sha256(bytes(32) + bytes.fromhex(d)).digest()


# ------------------------------------------------------------------ tipo di TPM
def _tipo(produttore: int, scheda: str = "ASUSTeK COMPUTER INC.", cpu: str = "intel", telaio: int = 3, **extra):
    r = rapporto(produttore=produttore, **extra)
    r["smm"]["cpu"]["produttore"] = cpu
    r["bios_impronta"]["scheda"]["produttore"] = scheda
    r["hwid"]["telaio"] = telaio
    return T.classifica(r)


def test_classificazione_dei_tipi():
    assert T.codice_costruttore(0x414D4400) == "AMD" and T.codice_costruttore(0x494E5443) == "INTC"
    assert (_tipo(0x494E5443).tipo, _tipo(0x494E5443).segnali) == ("firmware_cpu", [])
    assert _tipo(0x494E5443, cpu="amd").segnali == ["tpm_firmware_diverso_dalla_cpu"]        # PTT di Intel su una CPU AMD
    assert _tipo(0x414D4400, cpu="amd").segnali == []
    assert (_tipo(0x49465800).tipo, _tipo(0x49465800).segnali) == ("modulo_esterno", ["tpm_modulo_esterno"])  # Infineon su ASUS
    assert _tipo(0x49465800, telaio=10).tipo == "discreto_di_serie"                          # portatile ASUS: saldato
    assert _tipo(0x53544D20, scheda="Dell Inc.").tipo == "discreto_di_serie"
    assert _tipo(0x4E544300, scheda="Ditta Ignota").tipo == "discreto"
    assert _tipo(0x49424D00).segnali == ["tpm_virtuale"]                                      # swtpm / simulatore IBM
    assert _tipo(0x4D534654, scheda="Microsoft Corporation").tipo == "pluton"                # Surface con Pluton
    r = rapporto(produttore=0x4D534654)
    r["bios_impronta"]["scheda"].update(produttore="Microsoft Corporation", prodotto="Virtual Machine")
    assert T.classifica(r).segnali == ["tpm_virtuale"]                                        # vTPM di Hyper-V
    assert _tipo(0x494E5443, interfaccia=T.IFTYPE_EMULATORE).tipo == "virtuale"
    assert _tipo(0x58595A00).segnali == ["tpm_produttore_sconosciuto"]
    assert _tipo(0x49465800, scheda="HP").tipo == "discreto_di_serie" and _tipo(0x49465800, scheda="PHP Srl").tipo == "discreto"


def test_ogni_costruttore_ha_tipo_noto():
    assert {c.tipo for c in T.COSTRUTTORI.values()} <= {"firmware_cpu", "pluton", "discreto", "virtuale"}
    assert all(c.emittenti for c in T.COSTRUTTORI.values())


# ------------------------------------------------------------------ certificato EK e catena
def _cert(soggetto: str, chiave_pubblica, emittente: str, chiave_firma, ca: bool):
    oggi = datetime.datetime(2026, 1, 1)
    return (x509.CertificateBuilder()
            .subject_name(x509.Name([x509.NameAttribute(NameOID.ORGANIZATION_NAME, soggetto.split("|")[0]),
                                     x509.NameAttribute(NameOID.COMMON_NAME, soggetto)]))
            .issuer_name(x509.Name([x509.NameAttribute(NameOID.ORGANIZATION_NAME, emittente.split("|")[0]),
                                    x509.NameAttribute(NameOID.COMMON_NAME, emittente)]))
            .public_key(chiave_pubblica).serial_number(7).not_valid_before(oggi).not_valid_after(oggi.replace(year=2040))
            .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True)
            .sign(chiave_firma, hashes.SHA256()).public_bytes(serialization.Encoding.DER))


@pytest.fixture(scope="module")
def catena():
    radice = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    inter = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    radice_der = _cert("Intel Corporation|Radice di prova", radice.public_key(), "Intel Corporation|Radice di prova", radice, True)
    inter_der = _cert("Intel Corporation|Intermedio di prova", inter.public_key(), "Intel Corporation|Radice di prova", radice, True)
    foglia = _cert("|", EK.public_key(), "Intel Corporation|Intermedio di prova", inter, False)
    archivio = C.Archivio()
    for der in (radice_der, inter_der):
        archivio.aggiungi(C.leggi_certificato(der))
    return {"archivio": archivio, "foglia": foglia, "inter": inter}


def test_catena_ek_finta_valida_e_le_sue_rotture(catena):
    archivio = catena["archivio"]
    assert len(archivio.radici) == 1
    r = rapporto(ek_certificato=catena["foglia"].hex())
    assert T.valuta(r, archivio).segnali == []
    assert C.verifica_catena(C.leggi_certificato(catena["foglia"]), C.Archivio()) == "non_configurata"
    rotta = bytearray(catena["foglia"])
    rotta[-5] ^= 1                                       # firma dell'intermedio toccata
    assert C.verifica_catena(C.leggi_certificato(bytes(rotta)), archivio) == "firma_non_valida"
    assert "tpm_ek_certificato_non_valido" in T.valuta(rapporto(ek_certificato=bytes(rotta).hex()), archivio).segnali
    estranea = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    sconosciuta = _cert("|", EK.public_key(), "Ignoto Srl|CA", estranea, False)
    assert set(T.valuta(rapporto(ek_certificato=sconosciuta.hex()), archivio).segnali) == {
        "tpm_ek_radice_sconosciuta", "tpm_ek_emittente_diverso_dal_produttore"}


def test_ek_diversa_dal_certificato_e_produttore_diverso(catena):
    altra_ek = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    r = rapporto(ek_certificato=catena["foglia"].hex(), ek_pub=ek_blob(altra_ek))
    assert T.valuta(r, catena["archivio"]).segnali == ["tpm_ek_certificato_non_valido"]
    r = rapporto(ek_certificato=catena["foglia"].hex(), produttore=0x49465800)        # dice Infineon, certificato Intel
    assert "tpm_ek_emittente_diverso_dal_produttore" in T.valuta(r, catena["archivio"]).segnali
    assert T.valuta(rapporto(ek_pub=None), VUOTO).segnali == ["tpm_ek_assente"]
    assert T.valuta(rapporto(ek_certificato="3003020100"), VUOTO).segnali == ["tpm_ek_certificato_non_valido"]
    assert T.valuta(rapporto(ek_certificato="ff00"), VUOTO).segnali == []                # formato non DER: nessun giudizio


def test_le_radici_vere_dei_costruttori_si_leggono_e_gli_intermedi_risalgono():
    archivio = C.archivio_dei_costruttori()
    assert len(archivio.radici) >= 30
    intermedi = [c for certi in archivio.per_soggetto.values() for c in certi if c.der not in archivio.radici]
    valide = sum(C.verifica_catena(c, archivio) == "valida" for c in intermedi)
    assert len(intermedi) >= 300 and valide / len(intermedi) > 0.85     # i 36 AMD «AMDTPM» senza radice sono il buco noto


def test_il_lettore_tollera_seriale_negativo():
    chiave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    der = bytearray(_cert("X|Y", chiave.public_key(), "X|Y", chiave, True))
    i = der.find(b"\x02\x01\x07")                      # seriale 7 -> -1 (0xFF): le librerie severe lo rifiutano
    der[i + 2] = 0xFF
    cert = C.leggi_certificato(bytes(der))
    assert cert.emittente_testo == "x x|y" and C.firmato_da(cert, cert) is False   # la firma ora non torna, ma si legge


def test_ogni_segnale_tpm_pesa():
    assert sorted(set(T.SEGNALI) - set(K.SEGNALI)) == []
