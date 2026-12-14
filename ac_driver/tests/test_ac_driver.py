"""
ac_driver/tests/test_ac_driver.py
=================================
Test del driver di iYokai AC che si possono fare senza Windows: formato e firma dell'elenco,
verifica dei rapporti firmati, e controlli statici sui sorgenti C (divieti di D165).
Funzioni coperte: SPEC D.18, D165.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric import ec

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))

from strumenti import elenco as el  # noqa: E402
from strumenti import verifica_rapporto as vr  # noqa: E402

CORPO = (
    b"IYAC-ELENCO 1\n"
    b"data 2026-12-06\n"
    b"dev 10EE 0666 pcileech_base\n"
    b"ven 10EE xilinx\n"
    b"drv " + b"ab" * 32 + b" driver_vulnerabile\n"
)


@pytest.fixture()
def chiave():
    return ec.generate_private_key(ec.SECP256R1())


def _xy(chiave):
    return el.chiave_pubblica_xy(chiave.public_key())


# ---- elenco firmato ----

def test_elenco_firmato_si_verifica(chiave):
    dati = el.costruisci(CORPO, chiave)
    risultato = el.verifica(dati, _xy(chiave))
    assert risultato.data == "2026-12-06"
    assert risultato.dev == [(0x10EE, 0x0666, "pcileech_base")]
    assert risultato.ven == [(0x10EE, "xilinx")]
    assert risultato.drv == [(bytes.fromhex("ab" * 32), "driver_vulnerabile")]


def test_elenco_con_un_byte_cambiato_e_scartato(chiave):
    dati = bytearray(el.costruisci(CORPO, chiave))
    dati[dati.index(b"0666")] = ord("1")
    with pytest.raises(ValueError, match="firma"):
        el.verifica(bytes(dati), _xy(chiave))


def test_elenco_firmato_da_altra_chiave_e_scartato(chiave):
    altra = ec.generate_private_key(ec.SECP256R1())
    with pytest.raises(ValueError, match="firma"):
        el.verifica(el.costruisci(CORPO, altra), _xy(chiave))


@pytest.mark.parametrize(
    "riga",
    [
        b"dev 10EE 0666 Etichetta",          # maiuscole nell'etichetta
        b"dev 10EE 0666  doppio",            # spazio doppio
        b"dev 10EE 0666 x ",                 # spazio in coda
        b"dev 10EE 066 corto",               # esadecimale corto
        b"ven ZZZZ nome",                    # non esadecimale
        b"drv " + b"ab" * 31 + b" corto",    # impronta corta
        b"sconosciuto 1",                    # tipo ignoto
        b"dev 10EE 0666 " + b"a" * 33,       # etichetta oltre 32
        b"data 2026-12-07",                  # seconda data
    ],
)
def test_righe_non_valide_scartano_tutto(chiave, riga):
    with pytest.raises(ValueError):
        el.costruisci(CORPO + riga + b"\n", chiave)


@pytest.mark.parametrize("sporco", [b"\r", b"\t", b"\x00", "è".encode("utf-8"), b"\x7f"])
def test_caratteri_non_ammessi(chiave, sporco):
    with pytest.raises(ValueError):
        el.costruisci(CORPO.replace(b"xilinx", b"xil" + sporco + b"inx"), chiave)


def test_senza_data_o_intestazione(chiave):
    with pytest.raises(ValueError):
        el.costruisci(CORPO.replace(b"data 2026-12-06\n", b""), chiave)
    with pytest.raises(ValueError):
        el.costruisci(CORPO.replace(b"IYAC-ELENCO 1\n", b"IYAC-ELENCO 2\n"), chiave)


def test_elenco_troppo_grande(chiave):
    righe = b"".join(b"drv %064x f\n" % i for i in range(1200))
    with pytest.raises(ValueError):
        el.costruisci(CORPO + righe, chiave)


def test_firma_non_ultima_riga(chiave):
    dati = el.costruisci(CORPO, chiave) + b"ven 1172 altera\n"
    with pytest.raises(ValueError):
        el.verifica(dati, _xy(chiave))


# ---- rapporto firmato (stesso formato di servizio/pipe.c) ----

NONCE = "0123456789abcdef" * 4


def _risposta(chiave, rapporto: dict, fornitore: bytes = b"software") -> bytes:
    testo = json.dumps(rapporto, separators=(",", ":")).encode("ascii")
    firma = el.firma_grezza(chiave, testo)
    return (
        testo + b"\nFIRMA " + firma.hex().encode() + b"\nCHIAVE " + _xy(chiave).hex().encode()
        + b"\nFORNITORE " + fornitore + b"\n"
    )


def test_rapporto_valido(chiave):
    esito = vr.verifica(_risposta(chiave, {"versione": 1, "nonce": NONCE, "segnali": []}, b"tpm"), NONCE, _xy(chiave))
    assert esito.tpm is True
    assert esito.rapporto["segnali"] == []


def test_rapporto_con_nonce_vecchio(chiave):
    vecchio = "f" * 64
    with pytest.raises(ValueError, match="nonce"):
        vr.verifica(_risposta(chiave, {"versione": 1, "nonce": vecchio}), NONCE)


def test_rapporto_modificato(chiave):
    risposta = _risposta(chiave, {"versione": 1, "nonce": NONCE, "segnali": ["test_signing_attivo"]})
    with pytest.raises(ValueError, match="firma"):
        vr.verifica(risposta.replace(b"test_signing_attivo", b"nessun_segnale_qui__"), NONCE)


def test_rapporto_con_chiave_diversa_da_quella_registrata(chiave):
    altra = ec.generate_private_key(ec.SECP256R1())
    with pytest.raises(ValueError, match="chiave"):
        vr.verifica(_risposta(altra, {"versione": 1, "nonce": NONCE}), NONCE, _xy(chiave))


@pytest.mark.parametrize("taglio", [1, 10, 200])
def test_rapporto_troncato(chiave, taglio):
    risposta = _risposta(chiave, {"versione": 1, "nonce": NONCE})
    with pytest.raises(ValueError):
        vr.verifica(risposta[:-taglio], NONCE)


# ---- controlli statici sui sorgenti C (D165) ----

SORGENTI_DRIVER = sorted((RADICE / "driver").glob("*.[ch]"))
INTESTAZIONE_C = RADICE / "include" / "iyac_ioctl.h"

# Funzioni che renderebbero il driver uno strumento per leggere/scrivere memoria o caricare codice.
VIETATE = [
    "MmMapIoSpace", "MmMapIoSpaceEx", "MmCopyMemory", "MmCopyVirtualMemory", "MmMapLockedPages",
    "MmMapLockedPagesSpecifyCache", "MmGetPhysicalAddress", "MmAllocateContiguousMemory",
    "ZwMapViewOfSection", "MmMapViewInSystemSpace", "ZwOpenSection", "IoAllocateMdl", "MmProbeAndLockPages",
    "KeStackAttachProcess", "ZwWriteVirtualMemory", "ZwReadVirtualMemory", "ZwSetSystemInformation",
    "ZwLoadDriver", "MmLoadSystemImage", "ExSetFirmwareEnvironmentVariable", "HalSetBusDataByOffset",
    "WRITE_PORT_", "READ_PORT_", "__outbyte", "__indword", "__writemsr", "__readmsr", "IRP_MN_WRITE_CONFIG",
    "PsSetLoadImageNotifyRoutine", "ZwTerminateProcess", "PsSuspendProcess", "METHOD_NEITHER",
    "METHOD_IN_DIRECT", "METHOD_OUT_DIRECT",
]


# Eccezioni volute, una per funzione e per file (D187-D192). Fuori da questi file restano vietate.
PERMESSI = {
    # registro dall'avvio (D188): osserva processi e immagini, non cambia nulla
    "PsSetLoadImageNotifyRoutine": {"registro.c"},
    # sonde su dispositivi senza driver (D190): un solo byte di configurazione, ripristinato; BAR in sola lettura
    "IRP_MN_WRITE_CONFIG": {"sonda.c"},
    "MmMapIoSpaceEx": {"sonda.c", "iommu.c"},   # iommu.c (AC6): pagina dei registri dell'IOMMU in sola lettura
    "MmMapIoSpace": {"sonda.c", "iommu.c"},     # il nome è contenuto in MmMapIoSpaceEx
    # tracce della SMM (D187): MSR in lettura, registri ACPI in lettura; l'unica scrittura di MSR è il contatore AMD
    "__readmsr": {"smm.c"},
    "__writemsr": {"smm.c"},
    "READ_PORT_": {"smm.c"},
}


@pytest.mark.parametrize("nome", VIETATE)
def test_driver_non_usa_funzioni_vietate(nome):
    for sorgente in SORGENTI_DRIVER + [INTESTAZIONE_C]:
        if sorgente.name in PERMESSI.get(nome, set()):
            continue
        testo = re.sub(r"/\*.*?\*/", "", sorgente.read_text(encoding="utf-8"), flags=re.S)
        assert nome not in testo, f"{nome} in {sorgente.name}"


def test_tutti_gli_ioctl_sono_buffered():
    testo = INTESTAZIONE_C.read_text(encoding="utf-8")
    codici = re.findall(r"#define (IOCTL_IYAC_\w+)\s+IYAC_CTL\((0x[0-9A-Fa-f]+),\s*(FILE_\w+)\)", testo)
    assert len(codici) >= 8
    assert "METHOD_BUFFERED" in re.search(r"#define IYAC_CTL.*", testo).group(0)
    assert len({c[1] for c in codici}) == len(codici)


def test_ogni_ioctl_ha_il_suo_ramo_e_il_default_rifiuta():
    testo = (RADICE / "driver" / "ioctl.c").read_text(encoding="utf-8")
    for nome in re.findall(r"#define (IOCTL_IYAC_\w+)", INTESTAZIONE_C.read_text(encoding="utf-8")):
        assert f"case {nome}:" in testo
    assert "STATUS_INVALID_DEVICE_REQUEST" in testo
    assert "IyacRequestFromOpener" in testo


def test_device_solo_system_ed_esclusivo():
    testo = (RADICE / "driver" / "driver.c").read_text(encoding="utf-8")
    assert 'L"D:P(A;;GA;;;SY)"' in testo
    assert "WdfDeviceInitSetExclusive(init, TRUE)" in testo
    assert "FILE_DEVICE_SECURE_OPEN" in testo


def test_driver_a_avvio_su_richiesta():
    inf = (RADICE / "driver" / "iyac.inf").read_text(encoding="utf-8")
    assert re.search(r"^StartType\s*=\s*3\b", inf, flags=re.M)
    script = (RADICE / "strumenti" / "installa.ps1").read_text(encoding="utf-8")
    avvii = re.findall(r"'start=',\s*'(\w+)'", script)
    assert avvii == ["demand", "demand"]


def test_nessuna_chiave_privata_nel_repository():
    generati = {"packages", "out", "x64", ".vs", "__pycache__"}  # cartelle ignorate da git
    for percorso in RADICE.rglob("*"):
        if generati.intersection(percorso.relative_to(RADICE).parts):
            continue
        if percorso.is_file() and percorso.suffix in {".pem", ".key", ".pfx", ".pvk", ".cer"}:
            pytest.fail(f"file di chiave nel repository: {percorso}")
        if percorso.is_file() and percorso.suffix in {".c", ".h", ".py", ".ps1", ".yml", ".md"}:
            assert "PRIVATE KEY-----" not in percorso.read_text(encoding="utf-8", errors="ignore") or percorso.name == "test_ac_driver.py"
