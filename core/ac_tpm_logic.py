"""
core/ac_tpm_logic.py
====================
TPM nel rapporto di iYokai AC (D205): verifica della quote dei PCR di avvio (firma della chiave di attestazione, nonce del
server, PCR rifatti dal log TCG), certificato EK verso le radici dei costruttori e tipo di TPM (firmware della CPU, Pluton,
discreto di serie, modulo esterno sull'header, virtuale). Solo segnali per lo staff, mai ban (D164, D190).
Le strutture sono quelle della specifica TPM 2.0 (TCG «TPM 2.0 Library», Part 2: Structures), in big-endian; l'intestazione
della dichiarazione di Windows (NCRYPT_TPM_PLATFORM_ATTESTATION_STATEMENT, ncrypt.h) è little-endian.
Funzioni pure: il chiamante passa il rapporto già ripulito.
Funzioni coperte: SPEC D.19 (#179, D205)
Dipende da: core/ac_tpm_certificati.py
"""

from __future__ import annotations

import hashlib
import re
import struct
from dataclasses import dataclass, field

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

from core import ac_tpm_certificati as certificati

# ---------------------------------------------------------------- costanti della specifica TPM 2.0 (Part 2)
TPM_GENERATED = 0xFF544347
ST_ATTEST_QUOTE = 0x8018
ALG_RSA, ALG_ECC, ALG_NULL = 0x0001, 0x0023, 0x0010
ALG_RSASSA, ALG_RSAPSS, ALG_ECDSA = 0x0014, 0x0016, 0x0018
_HASH = {0x0004: (hashes.SHA1, "sha1", 20), 0x000B: (hashes.SHA256, "sha256", 32),
         0x000C: (hashes.SHA384, "sha384", 48), 0x000D: (hashes.SHA512, "sha512", 64)}
_CURVE = {0x0003: ec.SECP256R1, 0x0004: ec.SECP384R1}
# Attributi dell'oggetto (TPMA_OBJECT): una chiave di attestazione vera è del TPM, ristretta e solo per firmare.
ATTR_FIXED_TPM, ATTR_FIXED_PARENT, ATTR_SENSITIVE_ORIGIN = 0x2, 0x10, 0x20
ATTR_RESTRICTED, ATTR_DECRYPT, ATTR_SIGN = 0x10000, 0x20000, 0x40000
ATTR_AIK = ATTR_FIXED_TPM | ATTR_FIXED_PARENT | ATTR_SENSITIVE_ORIGIN | ATTR_RESTRICTED | ATTR_SIGN
PCR_AVVIO = tuple(range(8))   # PCR 0-7: firmware, configurazione, opzioni ROM, avvio, Secure Boot
BCRYPT_RSAPUBLIC_MAGIC = 0x31415352  # 'RSA1'
# Interfaccia del TPM secondo TBS (tbs.h, TPM_IFTYPE_*): 4 = emulatore.
IFTYPE_EMULATORE = 4

# ---------------------------------------------------------------- costruttori (TPM_PT_MANUFACTURER)
# Fonte dei codici: TCG «TPM Vendor ID Registry, Family 1.2 and 2.0» (versione 1.07). Il tipo è quello che il costruttore
# fa per i PC: Intel PTT e AMD fTPM stanno nel firmware della CPU (schede tecniche Intel ME/CSME e AMD PSP); MSFT è Pluton
# (dentro la CPU, Microsoft «Pluton security processor») oppure il TPM virtuale di Hyper-V/Azure; IBM è il simulatore di
# riferimento e libtpms/swtpm (QEMU, VirtualBox), GOOG il vTPM di Google Cloud, VMW il vTPM di VMware. Gli altri fanno
# chip discreti (schede tecniche Infineon OPTIGA, ST ST33, Nuvoton NPCT, Nationz Z32H, Atmel AT97).
# `emittenti`: parole che si trovano nell'emittente del certificato EK (dagli intermedi in data/tpm_radici).


@dataclass(frozen=True)
class Costruttore:
    nome: str
    tipo: str                     # firmware_cpu | pluton | discreto | virtuale
    emittenti: tuple[str, ...]
    cpu: str | None = None        # per i TPM nel firmware: il produttore della CPU che deve esserci


COSTRUTTORI: dict[str, Costruttore] = {
    "INTC": Costruttore("Intel PTT", "firmware_cpu", ("intel",), cpu="intel"),
    "AMD": Costruttore("AMD fTPM", "firmware_cpu", ("amd", "advanced micro devices"), cpu="amd"),
    "QCOM": Costruttore("Qualcomm fTPM", "firmware_cpu", ("qualcomm",)),
    "MSFT": Costruttore("Microsoft Pluton", "pluton", ("microsoft",)),
    "IFX": Costruttore("Infineon", "discreto", ("infineon",)),
    "STM": Costruttore("STMicroelectronics", "discreto", ("stmicro", "st microelectronics")),
    "NTC": Costruttore("Nuvoton", "discreto", ("nuvoton",)),
    "NTZ": Costruttore("Nationz", "discreto", ("nationz", "nations technologies")),
    "ATML": Costruttore("Atmel", "discreto", ("atmel", "microchip")),
    "NSM": Costruttore("National Semiconductor", "discreto", ("national semiconductor",)),
    "SMSC": Costruttore("SMSC", "discreto", ("smsc",)),
    "SNS": Costruttore("Sinosun", "discreto", ("sinosun",)),
    "WEC": Costruttore("Winbond", "discreto", ("winbond",)),
    "BRCM": Costruttore("Broadcom", "discreto", ("broadcom",)),
    "IBM": Costruttore("IBM / swtpm", "virtuale", ("ibm",)),
    "GOOG": Costruttore("Google vTPM", "virtuale", ("google",)),
    "VMW": Costruttore("VMware vTPM", "virtuale", ("vmware",)),
}

# Produttori di schede madri: quelle vendute da sole di solito non hanno un TPM discreto saldato (usano l'fTPM della CPU) e
# hanno un header per un modulo comprato a parte; i PC di marca e i portatili lo saldano. Fonte: manuali delle schede
# (connettore «TPM»/«SPI_TPM» e moduli ASUS TPM-SPI, Gigabyte GC-TPM2.0, MSI TPM 2.0, ASRock TPM2-S, Supermicro AOM-TPM).
SCHEDE_SFUSE = ("asustek", "asus", "micro-star", "msi", "gigabyte", "asrock", "biostar", "evga", "nzxt", "colorful",
                "maxsun", "supermicro", "jginyue", "machinist", "huananzhi")
MARCHE_PC = ("dell", "hewlett", "hp", "lenovo", "fujitsu", "acer", "toshiba", "dynabook", "panasonic", "microsoft",
             "samsung", "lg electronics", "huawei", "xiaomi", "getac", "apple", "framework", "medion", "vaio")
# Macchine virtuali: produttore della scheda, del sistema o del BIOS (SMBIOS tipo 0 e 2).
VIRTUALI = ("vmware", "virtualbox", "innotek", "qemu", "bochs", "seabios", "xen", "parallels", "kvm", "red hat",
            "virtual machine", "hyper-v", "google compute", "amazon ec2", "openstack")
# Tipo di telaio (SMBIOS tipo 3, DMTF DSP0134 §7.4.1): portatili e simili, dove il TPM discreto è sempre saldato.
TELAI_PORTATILI = {8, 9, 10, 11, 14, 30, 31, 32}

SEGNALI = (
    "tpm_quote_assente", "tpm_quote_non_valida", "tpm_quote_nonce_diverso", "tpm_pcr_diversi_dal_log", "tpm_ek_assente",
    "tpm_ek_certificato_non_valido", "tpm_ek_radice_sconosciuta", "tpm_ek_emittente_diverso_dal_produttore",
    "tpm_firmware_diverso_dalla_cpu", "tpm_virtuale", "tpm_modulo_esterno", "tpm_produttore_sconosciuto",
    "tpm_dati_incoerenti",
)


class ErroreTpm(ValueError):
    pass


# ---------------------------------------------------------------- lettura delle strutture
class _Lettore:
    def __init__(self, dati: bytes):
        self.dati, self.pos = dati, 0

    def prendi(self, n: int) -> bytes:
        if n < 0 or self.pos + n > len(self.dati):
            raise ErroreTpm("corto")
        pezzo = self.dati[self.pos:self.pos + n]
        self.pos += n
        return pezzo

    def u8(self) -> int:
        return self.prendi(1)[0]

    def u16(self) -> int:
        return struct.unpack(">H", self.prendi(2))[0]

    def u32(self) -> int:
        return struct.unpack(">I", self.prendi(4))[0]

    def u64(self) -> int:
        return struct.unpack(">Q", self.prendi(8))[0]

    def b2b(self) -> bytes:
        return self.prendi(self.u16())


@dataclass(frozen=True)
class Attest:
    firmatario: bytes
    extra: bytes
    reset: int
    riavvii: int
    firmware: int
    selezione: dict          # algoritmo -> insieme dei PCR
    digest: bytes


def leggi_attest(dati: bytes) -> Attest:
    """TPMS_ATTEST di una quote. Accetta anche la forma con la dimensione davanti (TPM2B_ATTEST)."""
    if len(dati) >= 6 and struct.unpack(">I", dati[:4])[0] != TPM_GENERATED and struct.unpack(">I", dati[2:6])[0] == TPM_GENERATED:
        dati = dati[2:2 + struct.unpack(">H", dati[:2])[0]]
    r = _Lettore(dati)
    if r.u32() != TPM_GENERATED or r.u16() != ST_ATTEST_QUOTE:
        raise ErroreTpm("non_quote")
    firmatario, extra = r.b2b(), r.b2b()
    r.u64()
    reset, riavvii = r.u32(), r.u32()
    r.u8()
    firmware = r.u64()
    selezione: dict[int, set[int]] = {}
    quanti = r.u32()
    if quanti > 16:
        raise ErroreTpm("selezione")
    for _ in range(quanti):
        alg, dim = r.u16(), r.u8()
        bitmap = r.prendi(dim)
        selezione.setdefault(alg, set()).update(i * 8 + b for i, byte in enumerate(bitmap) for b in range(8) if byte >> b & 1)
    digest = r.b2b()
    if r.pos != len(dati):
        raise ErroreTpm("coda")
    return Attest(firmatario, extra, reset, riavvii, firmware, selezione, digest)


@dataclass(frozen=True)
class FirmaTpm:
    alg: int
    hash: int
    valore: bytes            # RSA: la firma; ECDSA: DER
    lunghezza: int = 0       # byte letti


def leggi_firma(dati: bytes) -> FirmaTpm:
    """TPMT_SIGNATURE (RSASSA, RSAPSS o ECDSA)."""
    r = _Lettore(dati)
    alg, h = r.u16(), r.u16()
    if alg in (ALG_RSASSA, ALG_RSAPSS):
        valore = r.b2b()
    elif alg == ALG_ECDSA:
        sig_r, sig_s = r.b2b(), r.b2b()
        valore = encode_dss_signature(int.from_bytes(sig_r, "big"), int.from_bytes(sig_s, "big"))
    else:
        raise ErroreTpm("firma_alg")
    if h not in _HASH:
        raise ErroreTpm("firma_hash")
    return FirmaTpm(alg, h, valore, r.pos)


@dataclass(frozen=True)
class PubblicaTpm:
    area: bytes              # TPMT_PUBLIC così com'è
    tipo: int
    name_alg: int
    attributi: int
    chiave: object

    def nome(self) -> bytes:
        """Il «nome» TPM della chiave: algoritmo del nome più l'impronta della parte pubblica."""
        if self.name_alg not in _HASH:
            raise ErroreTpm("name_alg")
        return struct.pack(">H", self.name_alg) + hashlib.new(_HASH[self.name_alg][1], self.area).digest()


def _salta_schema(r: _Lettore) -> None:
    if r.u16() != ALG_NULL:
        r.u16()


def leggi_pubblica(dati: bytes) -> PubblicaTpm:
    """TPMT_PUBLIC (RSA o ECC) e la chiave per `cryptography`."""
    r = _Lettore(dati)
    tipo, name_alg, attributi = r.u16(), r.u16(), r.u32()
    r.b2b()                                         # authPolicy
    simmetrico = r.u16()
    if simmetrico != ALG_NULL:
        r.u16()
        r.u16()
    _salta_schema(r)
    if tipo == ALG_RSA:
        bit, esponente = r.u16(), r.u32() or 65537
        modulo = r.b2b()
        if bit not in (1024, 2048, 3072, 4096) or len(modulo) * 8 != bit:
            raise ErroreTpm("rsa")
        chiave = rsa.RSAPublicNumbers(esponente, int.from_bytes(modulo, "big")).public_key()
    elif tipo == ALG_ECC:
        curva = r.u16()
        _salta_schema(r)                            # kdf
        x, y = r.b2b(), r.b2b()
        if curva not in _CURVE:
            raise ErroreTpm("curva")
        try:
            chiave = ec.EllipticCurvePublicNumbers(int.from_bytes(x, "big"), int.from_bytes(y, "big"), _CURVE[curva]()).public_key()
        except ValueError:
            raise ErroreTpm("punto") from None
    else:
        raise ErroreTpm("tipo")
    return PubblicaTpm(dati[:r.pos], tipo, name_alg, attributi, chiave)


def aik_da_legame(dati: bytes) -> PubblicaTpm:
    """La chiave di attestazione dal blob «IdBinding» di Windows: inizia con TPM2B_PUBLIC."""
    r = _Lettore(dati)
    return leggi_pubblica(r.b2b())


@dataclass(frozen=True)
class Dichiarazione:
    magia: int
    pcr_alg: int
    firma: bytes
    quote: bytes
    pcr: tuple[bytes, ...]


def leggi_dichiarazione(dati: bytes) -> Dichiarazione:
    """
    NCRYPT_TPM_PLATFORM_ATTESTATION_STATEMENT (ncrypt.h): sei UINT32 little-endian (magia, versione, algoritmo dei PCR,
    byte di firma, quote e PCR), poi firma (TPMT_SIGNATURE), quote (TPMS_ATTEST) e i valori dei 24 PCR. La magia non si
    impone (si registra): contano versione 0 e dimensioni che tornano.
    """
    if len(dati) < 24:
        raise ErroreTpm("corto")
    magia, versione, pcr_alg, n_firma, n_quote, n_pcr = struct.unpack("<6I", dati[:24])
    if versione != 0 or pcr_alg not in _HASH or 24 + n_firma + n_quote + n_pcr != len(dati):
        raise ErroreTpm("intestazione")
    dim = _HASH[pcr_alg][2]
    if n_pcr % dim or not 8 <= n_pcr // dim <= 32:
        raise ErroreTpm("pcr")
    corpo = dati[24:]
    firma, quote, valori = corpo[:n_firma], corpo[n_firma:n_firma + n_quote], corpo[n_firma + n_quote:]
    return Dichiarazione(magia, pcr_alg, firma, quote, tuple(valori[i:i + dim] for i in range(0, n_pcr, dim)))


def leggi_ek(dati: bytes):
    """L'EK pubblico dal blob di Windows (BCRYPT_RSAKEY_BLOB): la chiave RSA, o ErroreTpm."""
    if len(dati) < 24:
        raise ErroreTpm("corto")
    magia, bit, n_esp, n_mod = struct.unpack("<4I", dati[:16])
    if magia != BCRYPT_RSAPUBLIC_MAGIC or n_mod * 8 != bit or not 1 <= n_esp <= 8 or 24 + n_esp + n_mod > len(dati):
        raise ErroreTpm("ek")
    esponente = int.from_bytes(dati[24:24 + n_esp], "big")
    modulo = int.from_bytes(dati[24 + n_esp:24 + n_esp + n_mod], "big")
    return rsa.RSAPublicNumbers(esponente, modulo).public_key()


def firma_valida(pubblica: PubblicaTpm, firma: FirmaTpm, messaggio: bytes) -> bool:
    hash_cls = _HASH[firma.hash][0]
    try:
        if firma.alg == ALG_ECDSA:
            if not isinstance(pubblica.chiave, ec.EllipticCurvePublicKey):
                return False
            pubblica.chiave.verify(firma.valore, messaggio, ec.ECDSA(hash_cls()))
        else:
            if not isinstance(pubblica.chiave, rsa.RSAPublicKey):
                return False
            schema = padding.PKCS1v15() if firma.alg == ALG_RSASSA else \
                padding.PSS(mgf=padding.MGF1(hash_cls()), salt_length=padding.PSS.AUTO)
            pubblica.chiave.verify(firma.valore, messaggio, schema, hash_cls())
    except (InvalidSignature, ValueError):
        return False
    return True


def rifai_pcr(eventi: list[dict], localita: int = 0) -> list[bytes]:
    """
    I PCR 0-7 (SHA-256) rifatti dal log: PCR = SHA-256(PCR || impronta) per ogni evento, nell'ordine. Il PCR0 parte dalla
    località di avvio (evento StartupLocality, TCG PC Client Platform Firmware Profile §10.4.5.3).
    """
    pcr = [bytes(32) for _ in PCR_AVVIO]
    if localita:
        pcr[0] = bytes(31) + bytes([localita & 0xFF])
    for e in eventi:
        indice = e.get("pcr")
        if isinstance(indice, int) and 0 <= indice < len(pcr):
            pcr[indice] = hashlib.sha256(pcr[indice] + bytes.fromhex(e["d"])).digest()
    return pcr


def _nonce_atteso(extra: bytes, nonce_hex: str) -> bool:
    """Il nonce del server nella quote: così com'è o come impronta (Windows può passarlo all'una o all'altra maniera)."""
    nonce = bytes.fromhex(nonce_hex)
    return extra in (nonce, hashlib.sha256(nonce).digest(), hashlib.sha1(nonce).digest())


# ---------------------------------------------------------------- verifica della quote
@dataclass
class EsitoQuote:
    stato: str                                    # assente | valida | non_valida
    segnali: list[str] = field(default_factory=list)
    pcr: tuple[bytes, ...] = ()
    firmware: int | None = None


def verifica_quote(tpm: dict, nonce_hex: str) -> EsitoQuote:
    """
    La quote del rapporto: struttura, chiave di attestazione (attributi di una AIK, nome uguale al firmatario), firma, nonce
    del server (quello del rapporto, già monouso: il server lo consuma prima di leggere), PCR 0-7 coerenti con il digest
    firmato e con il log TCG rifatto dal server.
    """
    grezza, legame = tpm.get("dichiarazione"), tpm.get("aik")
    if not grezza or not legame:
        return EsitoQuote("assente", ["tpm_quote_assente"] if tpm.get("presente") and tpm.get("versione") == 2 else [])
    try:
        dich = leggi_dichiarazione(bytes.fromhex(grezza))
        attest = leggi_attest(dich.quote)
        firma = leggi_firma(dich.firma)
        aik = aik_da_legame(bytes.fromhex(legame))
        nome = aik.nome()
    except (ErroreTpm, ValueError):
        return EsitoQuote("non_valida", ["tpm_quote_non_valida"])
    messaggio = dich.quote if struct.unpack(">I", dich.quote[:4])[0] == TPM_GENERATED else dich.quote[2:]
    if (aik.attributi & ATTR_AIK) != ATTR_AIK or aik.attributi & ATTR_DECRYPT or attest.firmatario != nome \
            or not firma_valida(aik, firma, messaggio):
        return EsitoQuote("non_valida", ["tpm_quote_non_valida"])
    segnali = []
    if not _nonce_atteso(attest.extra, nonce_hex):
        segnali.append("tpm_quote_nonce_diverso")
    selezionati = sorted(attest.selezione.get(dich.pcr_alg, set()))
    if not set(PCR_AVVIO) <= set(selezionati) or selezionati[-1] >= len(dich.pcr):
        return EsitoQuote("non_valida", segnali + ["tpm_quote_non_valida"])
    unione = b"".join(dich.pcr[i] for i in selezionati)
    if hashlib.new(_HASH[dich.pcr_alg][1], unione).digest() != attest.digest:
        return EsitoQuote("non_valida", segnali + ["tpm_quote_non_valida"])
    eventi = tpm.get("log_eventi") or []
    if dich.pcr_alg == 0x000B and tpm.get("log_algoritmo") == 0x000B and eventi and not tpm.get("log_troncato"):
        if rifai_pcr(eventi, tpm.get("log_localita") or 0) != list(dich.pcr[:8]):
            segnali.append("tpm_pcr_diversi_dal_log")
    return EsitoQuote("valida", segnali, dich.pcr, attest.firmware)


# ---------------------------------------------------------------- EK e tipo di TPM
def codice_costruttore(valore) -> str | None:
    """TPM_PT_MANUFACTURER (4 caratteri ASCII in un intero big-endian) come testo: 0x494E5443 -> «INTC»."""
    if not isinstance(valore, int) or not 0 < valore < 2**32:
        return None
    testo = valore.to_bytes(4, "big").rstrip(b"\x00 ").decode("ascii", "replace")
    return testo if testo.isprintable() and testo else None


def _contiene(testo: str, parole) -> bool:
    """Una parola con spazio o trattino si cerca così com'è; una parola sola deve essere l'inizio di una parola del testo."""
    pezzi = re.findall(r"[a-z0-9]+", testo.lower())
    return any((p in testo.lower()) if " " in p or "-" in p else any(x.startswith(p) for x in pezzi) for p in parole)


def _testi_macchina(dati: dict) -> str:
    scheda = (dati.get("bios_impronta") or {}).get("scheda") or {}
    bios = ((dati.get("firmware") or {}).get("bios")) or {}
    return " ".join(str(v) for v in (scheda.get("produttore"), scheda.get("prodotto"), bios.get("produttore"),
                                     bios.get("versione")) if v).lower()


@dataclass
class Classificazione:
    tipo: str                 # assente | firmware_cpu | pluton | discreto_di_serie | modulo_esterno | discreto | virtuale | sconosciuto
    costruttore: str | None
    segnali: list[str] = field(default_factory=list)


def classifica(dati: dict) -> Classificazione:
    """Il tipo di TPM confrontato con la CPU e la scheda madre del rapporto (SMBIOS, già letti dal servizio)."""
    tpm = dati.get("tpm") or {}
    if not tpm.get("presente"):
        return Classificazione("assente", None)
    codice = codice_costruttore(tpm.get("produttore"))
    voce = COSTRUTTORI.get(codice or "")
    macchina = _testi_macchina(dati)
    scheda = ((dati.get("bios_impronta") or {}).get("scheda") or {}).get("produttore") or ""
    scheda = scheda.lower()
    cpu = (((dati.get("smm") or {}).get("cpu") or {}).get("produttore") or "").lower()
    if tpm.get("interfaccia") == IFTYPE_EMULATORE or (voce and voce.tipo == "virtuale") or \
            (voce and voce.tipo == "pluton" and _contiene(macchina, VIRTUALI)):
        return Classificazione("virtuale", codice, ["tpm_virtuale"])
    if voce is None:
        return Classificazione("sconosciuto", codice, ["tpm_produttore_sconosciuto"])
    segnali = []
    if voce.tipo == "firmware_cpu":
        if voce.cpu and cpu and voce.cpu not in cpu:
            segnali.append("tpm_firmware_diverso_dalla_cpu")
        return Classificazione("firmware_cpu", codice, segnali)
    if voce.tipo == "pluton":
        return Classificazione("pluton", codice, segnali)
    telaio = (dati.get("hwid") or {}).get("telaio")
    if _contiene(scheda, SCHEDE_SFUSE) and telaio not in TELAI_PORTATILI:
        return Classificazione("modulo_esterno", codice, ["tpm_modulo_esterno"])
    if _contiene(scheda, MARCHE_PC) or telaio in TELAI_PORTATILI:
        return Classificazione("discreto_di_serie", codice, segnali)
    return Classificazione("discreto", codice, segnali)


def segnali_ek(tpm: dict, codice: str | None, archivio: certificati.Archivio) -> list[str]:
    """EK pubblico, certificato EK (stessa chiave, catena verso le radici, emittente del costruttore giusto)."""
    if not tpm.get("presente") or tpm.get("versione") != 2:
        return []
    if not tpm.get("ek_pub"):
        return ["tpm_ek_assente"]
    try:
        ek = leggi_ek(bytes.fromhex(tpm["ek_pub"]))
    except (ErroreTpm, ValueError):
        return ["tpm_dati_incoerenti"]
    grezzo = bytes.fromhex(tpm.get("ek_certificato") or "")
    if not grezzo or grezzo[:1] != b"\x30":
        return []                                   # niente certificato (o in un formato che non è DER): nessun giudizio
    try:
        cert = certificati.leggi_certificato(grezzo)
    except certificati.ErroreCertificato:
        return ["tpm_ek_certificato_non_valido"]
    segnali = []
    chiave = certificati.chiave_pubblica(cert)
    if not isinstance(chiave, rsa.RSAPublicKey) or chiave.public_numbers() != ek.public_numbers():
        segnali.append("tpm_ek_certificato_non_valido")
    esito = certificati.verifica_catena(cert, archivio)
    if esito == "firma_non_valida":
        segnali.append("tpm_ek_certificato_non_valido")
    elif esito == "radice_sconosciuta":
        segnali.append("tpm_ek_radice_sconosciuta")
    voce = COSTRUTTORI.get(codice or "")
    if voce and not _contiene(cert.emittente_testo, voce.emittenti):
        segnali.append("tpm_ek_emittente_diverso_dal_produttore")
    return sorted(set(segnali))


@dataclass
class EsitoTpm:
    segnali: list[str]
    tipo: str
    costruttore: str | None
    quote: str


def valuta(dati: dict, archivio: certificati.Archivio | None = None) -> EsitoTpm:
    """Tutti i segnali del TPM per un rapporto ripulito (sezione `tpm` e il suo `nonce`)."""
    tpm = dati.get("tpm") or {}
    classe = classifica(dati)
    if classe.tipo == "assente":
        return EsitoTpm([], "assente", None, "assente")
    archivio = certificati.archivio_dei_costruttori() if archivio is None else archivio
    quote = verifica_quote(tpm, dati.get("nonce") or "")
    segnali = set(classe.segnali) | set(quote.segnali) | set(segnali_ek(tpm, classe.costruttore, archivio))
    if quote.firmware is not None and isinstance(tpm.get("firmware"), int) and tpm["firmware"] != quote.firmware:
        segnali.add("tpm_dati_incoerenti")         # versione del firmware dichiarata diversa da quella firmata dal TPM
    return EsitoTpm(sorted(segnali), classe.tipo, classe.costruttore, quote.stato)
