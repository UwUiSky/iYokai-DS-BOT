"""
tests/test_ac_tpm.py
====================
TPM nel rapporto di iYokai AC (D205): quote costruita come la fa il TPM (TPMS_ATTEST, TPMT_SIGNATURE, TPMT_PUBLIC della
chiave di attestazione, dichiarazione di Windows) con chiavi software; la quote vale solo con la AIK attivata con l'EK
(MakeCredential del server, ActivateCredential rifatta in software); catena EK finta e radici vere dei costruttori
(data/tpm_radici); tipo di TPM confrontato con CPU e scheda madre; dati storti che non fanno cadere il rischio.
Funzioni coperte: SPEC D.19 (#179, D205)
"""

from __future__ import annotations

import datetime
import hashlib
import hmac
import os
import struct

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms

try:
    from cryptography.hazmat.decrepit.ciphers.modes import CFB
except ImportError:   # cryptography < 43
    from cryptography.hazmat.primitives.ciphers.modes import CFB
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


def _catena_di_prova() -> dict:
    """Radice e intermedio «di un costruttore» nell'archivio, foglia con l'EK: la catena che un TPM vero ha."""
    radice = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    inter = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    radice_der = _cert("Intel Corporation|Radice di prova", radice.public_key(), "Intel Corporation|Radice di prova", radice, True)
    inter_der = _cert("Intel Corporation|Intermedio di prova", inter.public_key(), "Intel Corporation|Radice di prova", radice, True)
    foglia = _cert("|", EK.public_key(), "Intel Corporation|Intermedio di prova", inter, False)
    archivio = C.Archivio()
    for der in (radice_der, inter_der):
        archivio.aggiungi(C.leggi_certificato(der))
    return {"archivio": archivio, "foglia": foglia, "inter": inter}


CATENA = _catena_di_prova()


def rapporto(**tpm) -> dict:
    eventi = eventi_log()
    pcr = T.rifai_pcr(eventi) + [bytes(32)] * 16
    area = tpmt_public(AIK)
    dich, legame = quote(bytes.fromhex(NONCE), pcr, area)
    base = {"presente": True, "versione": 2, "interfaccia": 3, "produttore": 0x494E5443, "firmware": 0x0001000200030004,
            "ek_pub": ek_blob(), "ek_certificato": CATENA["foglia"].hex(), "aik": legame, "dichiarazione": dich, "log_algoritmo": 11,
            "log_localita": 0, "log_troncato": False, "log_eventi": eventi}
    base.update(tpm)
    return {"nonce": NONCE, "tpm": base, "smm": {"cpu": {"produttore": "intel"}},
            "bios_impronta": {"scheda": {"produttore": "ASUSTeK COMPUTER INC.", "prodotto": "PRIME Z790-P"}},
            "hwid": {"telaio": 3}}


VUOTO = C.Archivio()
LEGAME = T.Legame(nome(tpmt_public(AIK)).hex(), T.impronta_ek(ek_blob()))   # la AIK attivata nella sessione con questo EK


def valuta(r: dict, archivio=CATENA["archivio"], legame=LEGAME):
    return T.valuta(r, archivio, legame)


# ------------------------------------------------------------------ quote
def test_una_quote_giusta_non_da_segnali():
    esito = valuta(rapporto())
    assert esito.segnali == [] and esito.quote == "valida" and esito.tipo == "firmware_cpu" and esito.costruttore == "INTC"


def test_nonce_diverso_firma_rotta_e_pcr_diversi_dal_log():
    r = rapporto()
    r["nonce"] = "cd" * 32
    assert valuta(r).segnali == ["tpm_quote_nonce_diverso"]
    eventi = eventi_log()
    pcr = T.rifai_pcr(eventi) + [bytes(32)] * 16
    rotta, legame = quote(bytes.fromhex(NONCE), pcr, tpmt_public(AIK), rompi_firma=True)
    assert "tpm_quote_non_valida" in valuta(rapporto(dichiarazione=rotta, aik=legame)).segnali
    altro_log = [dict(e) for e in eventi]
    altro_log[0]["d"] = "00" * 32                    # il log dice altro rispetto ai PCR firmati
    assert valuta(rapporto(log_eventi=altro_log)).segnali == ["tpm_pcr_diversi_dal_log"]
    assert valuta(rapporto(log_eventi=altro_log, log_troncato=True)).segnali == []


def test_il_nonce_puo_essere_la_sua_impronta():
    pcr = T.rifai_pcr(eventi_log()) + [bytes(32)] * 16
    dich, legame = quote(hashlib.sha256(bytes.fromhex(NONCE)).digest(), pcr, tpmt_public(AIK))
    assert valuta(rapporto(dichiarazione=dich, aik=legame)).segnali == []


def test_chiave_di_attestazione_falsa_o_non_del_tpm():
    pcr = T.rifai_pcr(eventi_log()) + [bytes(32)] * 16
    altra = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    dich, legame = quote(bytes.fromhex(NONCE), pcr, tpmt_public(AIK), firma_con=altra)      # firma di un'altra chiave
    assert "tpm_quote_non_valida" in valuta(rapporto(dichiarazione=dich, aik=legame)).segnali
    area = tpmt_public(AIK, attributi=T.ATTR_SIGN | T.ATTR_SENSITIVE_ORIGIN)              # non ristretta, esportabile
    dich, legame = quote(bytes.fromhex(NONCE), pcr, area)
    assert "tpm_quote_non_valida" in valuta(rapporto(dichiarazione=dich, aik=legame)).segnali
    dich, _ = quote(bytes.fromhex(NONCE), pcr, tpmt_public(altra))                          # firmatario diverso dalla AIK
    assert "tpm_quote_non_valida" in valuta(rapporto(dichiarazione=dich)).segnali


def test_pcr_di_avvio_tutti_nella_quote_e_digest_giusto():
    pcr = T.rifai_pcr(eventi_log()) + [bytes(32)] * 16
    dich, legame = quote(bytes.fromhex(NONCE), pcr, tpmt_public(AIK), mask=b"\x0f\x00\x00")   # solo PCR 0-3
    assert "tpm_quote_non_valida" in valuta(rapporto(dichiarazione=dich, aik=legame)).segnali
    grezza = bytearray(bytes.fromhex(rapporto()["tpm"]["dichiarazione"]))
    grezza[-24 * 32] ^= 1                               # il PCR0 cambiato dopo la firma (il digest non torna)
    assert "tpm_quote_non_valida" in valuta(rapporto(dichiarazione=grezza.hex())).segnali


def test_quote_assente_o_rotta():
    assert valuta(rapporto(dichiarazione=None)).segnali == ["tpm_quote_assente"]
    assert valuta(rapporto(dichiarazione="00" * 30)).segnali == ["tpm_quote_non_valida"]
    assert valuta({"tpm": {"presente": False}}).segnali == []
    assert valuta({}).tipo == "assente"


def test_firmware_dichiarato_diverso_da_quello_firmato():
    assert valuta(rapporto(firmware=5)).segnali == ["tpm_dati_incoerenti"]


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
@pytest.fixture(scope="module")
def catena():
    return CATENA


def test_catena_ek_finta_valida_e_le_sue_rotture(catena):
    archivio = catena["archivio"]
    assert len(archivio.radici) == 1
    r = rapporto(ek_certificato=catena["foglia"].hex())
    assert valuta(r, archivio).segnali == []
    assert C.verifica_catena(C.leggi_certificato(catena["foglia"]), C.Archivio()) == "non_configurata"
    rotta = bytearray(catena["foglia"])
    rotta[-5] ^= 1                                       # firma dell'intermedio toccata
    assert C.verifica_catena(C.leggi_certificato(bytes(rotta)), archivio) == "firma_non_valida"
    assert "tpm_ek_certificato_non_valido" in valuta(rapporto(ek_certificato=bytes(rotta).hex()), archivio).segnali
    estranea = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    sconosciuta = _cert("|", EK.public_key(), "Ignoto Srl|CA", estranea, False)
    assert set(valuta(rapporto(ek_certificato=sconosciuta.hex()), archivio).segnali) == {
        "tpm_ek_radice_sconosciuta", "tpm_ek_emittente_diverso_dal_produttore", "tpm_ek_non_verificato"}


def test_ek_diversa_dal_certificato_e_produttore_diverso(catena):
    altra_ek = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    r = rapporto(ek_certificato=catena["foglia"].hex(), ek_pub=ek_blob(altra_ek))
    assert valuta(r, catena["archivio"]).segnali == ["tpm_aik_non_legata", "tpm_ek_certificato_non_valido"]  # EK non attivata
    r = rapporto(ek_certificato=catena["foglia"].hex(), produttore=0x49465800)        # dice Infineon, certificato Intel
    assert "tpm_ek_emittente_diverso_dal_produttore" in valuta(r, catena["archivio"]).segnali
    assert valuta(rapporto(ek_pub=None)).segnali == ["tpm_aik_non_legata", "tpm_ek_assente"]   # senza EK la AIK non si lega
    assert valuta(rapporto(ek_certificato="3003020100")).segnali == ["tpm_ek_certificato_non_valido", "tpm_ek_non_verificato"]
    assert valuta(rapporto(ek_certificato="ff00")).segnali == ["tpm_ek_non_verificato"]   # non DER: solo «non verificato»


def test_le_radici_vere_dei_costruttori_si_leggono_e_gli_intermedi_risalgono():
    archivio = C.archivio_dei_costruttori()
    assert len(archivio.radici) >= 30
    intermedi = [c for certi in archivio.per_soggetto.values() for c in certi if c.der not in archivio.radici]
    valide = sum(C.verifica_catena(c, archivio) == "valida" for c in intermedi)
    assert len(intermedi) >= 300 and valide == len(intermedi)          # con le radici AMD «AMDTPM» di ftpm.amd.com, tutti


def test_il_lettore_tollera_seriale_negativo():
    chiave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    der = bytearray(_cert("X|Y", chiave.public_key(), "X|Y", chiave, True))
    i = der.find(b"\x02\x01\x07")                      # seriale 7 -> -1 (0xFF): le librerie severe lo rifiutano
    der[i + 2] = 0xFF
    cert = C.leggi_certificato(bytes(der))
    assert cert.emittente_testo == "x x|y" and C.firmato_da(cert, cert) is False   # la firma ora non torna, ma si legge


def test_ogni_segnale_tpm_pesa():
    assert sorted(set(T.SEGNALI) - set(K.SEGNALI)) == []


# ------------------------------------------------------------------ difetti trovati dalla caccia (AC7)
def _der(tag, corpo):
    n = len(corpo)
    if n < 128:
        return bytes([tag, n]) + corpo
    lb = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([tag, 0x80 | len(lb)]) + lb + corpo


def test_oid_enorme_non_fa_cadere_valuta():
    """OID di 2100 byte nel certificato EK: prima un ValueError (non ErroreCertificato) faceva cadere tutto il rischio."""
    oid = _der(0x06, b"\x2a" + b"\xff" * 2100 + b"\x01")
    cert = _der(0x30, _der(0x30, b"") + _der(0x30, oid) + _der(0x03, b"\x00"))
    dati = {"nonce": "aa" * 32, "tpm": {"presente": True, "versione": 2, "produttore": 0x494E5443,
                                       "ek_pub": ek_blob(), "ek_certificato": cert.hex()}}
    esito = T.valuta(dati, C.Archivio())
    assert "tpm_ek_certificato_non_valido" in esito.segnali
    with pytest.raises(C.ErroreCertificato):
        C._oid(b"\x2a" + b"\xff" * 20 + b"\x01")             # un numero oltre il tetto
    with pytest.raises(C.ErroreCertificato):
        C._oid(b"\x2a" * 200)                                # troppi numeri


def test_un_errore_inatteso_del_tpm_da_dati_incoerenti(monkeypatch):
    def rotto(*a, **k):
        raise RuntimeError("guasto")

    monkeypatch.setattr(T, "segnali_ek", rotto)
    esito = valuta(rapporto())
    assert esito.segnali == ["tpm_dati_incoerenti"] and esito.quote == "non_valida"


def _quote_falsa(nonce: bytes):
    """AIK di software (mai stata nel TPM): attributi messi a mano, quote e firma fatte in Python."""
    chiave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    n = chiave.public_key().public_numbers().n.to_bytes(256, "big")
    area = struct.pack(">HHI", T.ALG_RSA, 0x000B, T.ATTR_AIK) + struct.pack(">H", 0) + struct.pack(">H", T.ALG_NULL) \
        + struct.pack(">HH", T.ALG_RSASSA, 0x000B) + struct.pack(">HI", 2048, 0) + struct.pack(">H", 256) + n
    nome_aik = struct.pack(">H", 0x000B) + hashlib.sha256(area).digest()
    pcr = [hashlib.sha256(bytes([i])).digest() for i in range(24)]   # PCR qualsiasi, scelti da chi falsifica
    sel = bytes([0xFF, 0x00, 0x00])
    digest = hashlib.sha256(b"".join(pcr[:8])).digest()
    attest = struct.pack(">IH", T.TPM_GENERATED, T.ST_ATTEST_QUOTE) + struct.pack(">H", len(nome_aik)) + nome_aik \
        + struct.pack(">H", 32) + nonce + struct.pack(">Q", 0) + struct.pack(">II", 1, 0) + b"\x01" + struct.pack(">Q", 7) \
        + struct.pack(">I", 1) + struct.pack(">HB", 0x000B, 3) + sel + struct.pack(">H", 32) + digest
    firma = chiave.sign(attest, padding.PKCS1v15(), hashes.SHA256())
    tsig = struct.pack(">HHH", T.ALG_RSASSA, 0x000B, len(firma)) + firma
    corpo = tsig + attest + b"".join(pcr)
    dich = struct.pack("<6I", 0x5054414D, 0, 0x000B, len(tsig), len(attest), len(pcr) * 32) + corpo
    legame = struct.pack(">H", len(area)) + area
    return dich.hex(), legame.hex()


def test_quote_con_aik_di_software_non_e_mai_valida():
    nonce = bytes.fromhex("ab" * 32)
    dich, aik = _quote_falsa(nonce)
    esito = T.verifica_quote({"presente": True, "versione": 2, "dichiarazione": dich, "aik": aik}, nonce.hex())
    assert esito.stato == "non_legata" and esito.segnali == ["tpm_aik_non_legata"]


def test_la_quote_e_valida_solo_con_la_aik_attivata_e_lo_stesso_ek():
    assert T.valuta(rapporto(), VUOTO).quote == "non_legata"
    assert T.valuta(rapporto(), VUOTO).segnali == ["tpm_aik_non_legata"]
    altra = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    assert valuta(rapporto(), legame=T.Legame(nome(tpmt_public(altra)).hex(), LEGAME.ek_sha256)).quote == "non_legata"
    assert valuta(rapporto(), legame=T.Legame(LEGAME.aik_nome, T.impronta_ek(ek_blob(altra)))).quote == "non_legata"
    assert valuta(rapporto()).quote == "valida"


def _kdfa(chiave: bytes, etichetta: bytes, u: bytes, v: bytes, bit: int) -> bytes:
    """KDFa della specifica TPM 2.0 (parte 1, 11.4.10.2), rifatta qui per controllare quella del server."""
    uscita, i = b"", 1
    while len(uscita) * 8 < bit:
        uscita += hmac.new(chiave, struct.pack(">I", i) + etichetta + b"\x00" + u + v + struct.pack(">I", bit), "sha256").digest()
        i += 1
    return uscita[:bit // 8]


def _attiva_in_software(ek, credenziale: bytes, nome_aik: bytes) -> bytes:
    """ActivateCredential come la fa il TPM: seme con la chiave privata dell'EK, HMAC esterno, poi AES-128-CFB."""
    n = struct.unpack(">H", credenziale[:2])[0]
    blob, resto = credenziale[2:2 + n], credenziale[2 + n:]
    segreto_cifrato = resto[2:2 + struct.unpack(">H", resto[:2])[0]]
    seme = ek.decrypt(segreto_cifrato, padding.OAEP(padding.MGF1(hashes.SHA256()), hashes.SHA256(), b"IDENTITY\x00"))
    lunghezza = struct.unpack(">H", blob[:2])[0]
    integrita, cifrato = blob[2:2 + lunghezza], blob[2 + lunghezza:]
    chiave_hmac = _kdfa(seme, b"INTEGRITY", b"", b"", 256)
    if not hmac.compare_digest(integrita, hmac.new(chiave_hmac, cifrato + nome_aik, "sha256").digest()):
        raise ValueError("integrita")
    simm = _kdfa(seme, b"STORAGE", nome_aik, b"", 128)
    chiaro = Cipher(algorithms.AES(simm), CFB(bytes(16))).decryptor().update(cifrato)
    return chiaro[2:2 + struct.unpack(">H", chiaro[:2])[0]]


def test_make_credential_si_apre_solo_con_l_ek_e_la_aik_giusti():
    segreto = os.urandom(32)
    nome_aik = nome(tpmt_public(AIK))
    credenziale = T.crea_credenziale(bytes.fromhex(ek_blob()), nome_aik, segreto)
    assert _attiva_in_software(EK, credenziale, nome_aik) == segreto
    with pytest.raises(ValueError):
        _attiva_in_software(EK, credenziale, nome(tpmt_public(EK)))          # un'altra AIK: l'HMAC non torna
    altra = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    with pytest.raises(ValueError):
        _attiva_in_software(altra, credenziale, nome_aik)                     # un altro TPM non apre il seme
    with pytest.raises(T.ErroreTpm):
        T.crea_credenziale(b"\x00" * 10, nome_aik, segreto)


def test_attributi_della_aik_dall_area_pubblica():
    assert T.controlla_aik(tpmt_public(AIK)).nome() == nome(tpmt_public(AIK))
    for manca in (T.ATTR_FIXED_TPM, T.ATTR_FIXED_PARENT, T.ATTR_SENSITIVE_ORIGIN, T.ATTR_RESTRICTED, T.ATTR_SIGN):
        with pytest.raises(T.ErroreTpm):
            T.controlla_aik(tpmt_public(AIK, attributi=(T.ATTR_AIK | 0x40) & ~manca))
    with pytest.raises(T.ErroreTpm):
        T.controlla_aik(tpmt_public(AIK, attributi=T.ATTR_AIK | T.ATTR_DECRYPT))
    with pytest.raises(T.ErroreTpm):
        T.controlla_aik(b"\x00\x01")


# ------------------------------------------------------------------ EK di un TPM software (caccia AC7, seconda tornata)
def _tpm_software(con_cert: bytes | None) -> tuple[dict, T.Legame]:
    """Un TPM software: EK suo, AIK sua attivata con il suo EK (MakeCredential e ActivateCredential riescono), quote giusta."""
    ek_finto = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    r = rapporto(ek_pub=ek_blob(ek_finto), ek_certificato=con_cert.hex() if con_cert else None)
    area = tpmt_public(AIK)
    segreto = os.urandom(32)
    assert _attiva_in_software(ek_finto, T.crea_credenziale(bytes.fromhex(ek_blob(ek_finto)), nome(area), segreto),
                               nome(area)) == segreto
    return r, T.Legame(nome(area).hex(), T.impronta_ek(ek_blob(ek_finto)))


def test_tpm_software_con_ek_suo_e_senza_certificato_non_e_valido():
    r, legame = _tpm_software(None)
    esito = valuta(r, legame=legame)
    assert esito.quote == "ek_non_verificato"
    assert esito.segnali == ["tpm_ek_certificato_assente", "tpm_ek_non_verificato"]
    assert esito.quote == T.valuta(r, C.archivio_dei_costruttori(), legame).quote     # con le radici vere è lo stesso


def test_tpm_software_con_una_ca_fatta_in_casa_non_e_valido():
    ca = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ek_finto = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    foglia = _cert("|", ek_finto.public_key(), "Intel Corporation|Intermedio di prova", ca, False)   # stesso nome, chiave diversa
    r = rapporto(ek_pub=ek_blob(ek_finto), ek_certificato=foglia.hex())
    legame = T.Legame(nome(tpmt_public(AIK)).hex(), T.impronta_ek(ek_blob(ek_finto)))
    esito = valuta(r, legame=legame)
    assert esito.quote == "ek_non_verificato" and {"tpm_ek_certificato_non_valido", "tpm_ek_non_verificato"} <= set(esito.segnali)
    radice_sua = _cert("Ditta Finta|CA", ca.public_key(), "Ditta Finta|CA", ca, True)
    foglia = _cert("|", ek_finto.public_key(), "Ditta Finta|CA", ca, False)
    archivio = C.archivio_dei_costruttori()                              # la sua radice non è tra quelle dei costruttori
    assert C.verifica_catena(C.leggi_certificato(radice_sua), archivio) == "radice_sconosciuta"
    esito = T.valuta(rapporto(ek_pub=ek_blob(ek_finto), ek_certificato=foglia.hex()), archivio, legame)
    assert esito.quote == "ek_non_verificato" and "tpm_ek_radice_sconosciuta" in esito.segnali


def test_il_tpm_vero_con_la_catena_valida_e_valido():
    esito = valuta(rapporto())
    assert esito.quote == "valida" and esito.segnali == []
    assert T.ek_verificato(rapporto()["tpm"], CATENA["archivio"])
    assert not T.ek_verificato(rapporto(ek_pub=ek_blob(AIK))["tpm"], CATENA["archivio"])   # certificato di un'altra chiave
