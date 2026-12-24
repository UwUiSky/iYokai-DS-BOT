"""
ac_driver/tests/test_ac_schermi.py
==================================
Fuser dello schermo (D235): EDID intero con le estensioni, struttura senza identità e risposte DDC mandate dal Desktop con SCHERMI.
L'analisi pura (`pezzi_analisi.c`) è provata con gcc; della parte Windows si controllano le regole: solo lettura, solo a torneo aperto.
Funzioni coperte: SPEC D.18, D235.
"""

from __future__ import annotations

import re

import pytest

from ac_driver.tests import contratto as ct
from ac_driver.tests.test_ac_pezzi import CON_GCC, PEZZI_C, _edid, _lancia
from desktop.iyokai_desktop import ac_schermi

DESKTOP = (ct.RADICE.parent / "desktop" / "iyokai_desktop" / "ac_schermi.py").read_text(encoding="utf-8")


def _somma(blocco: bytearray) -> bytes:
    blocco[127] = 0
    blocco[127] = -sum(blocco) & 0xFF
    return bytes(blocco)


def _monitor(base: bytes, nome: bytes = b"LG ULTRAGEAR\n", presa: int = 1, estensioni: int = 1, audio: int = 7, anno: int = 30) -> bytes:
    """Un monitor intero: blocco base con nome e anno, più un'estensione CTA-861 con la presa HDMI."""
    b = bytearray(base)
    b[17], b[126] = anno, estensioni
    b[54:59], b[59:72] = b"\x00\x00\x00\xfc\x00", nome
    cta = bytearray(128)
    cta[0:4] = bytes([2, 3, 4 + 4 + 6, 0])
    cta[4:8] = bytes([0x23, 9, audio, 7])
    cta[8:14] = bytes([0x65, 0x03, 0x0C, 0x00, presa << 4, 0x00])
    return _somma(b) + _somma(cta)


def _strutture(*monitor: bytes) -> list[str]:
    corpo = "\n".join(f'n = IyacEdidStruttura(m{i}, sizeof(m{i}), s); for (i = 0; i < n; i++) printf("%02x", s[i]); printf("\\n");' for i in range(len(monitor)))
    return _lancia("static unsigned char s[IYAC_EDID_MAX];\n" + corpo, **{f"m{i}": m for i, m in enumerate(monitor)})


@CON_GCC
def test_identita_nuova_stessa_struttura():
    vero = _monitor(_edid())
    fuser = _monitor(_edid(produttore=b"\x10\xac", numero=0x99887766, testo=b"ZZZ999\n      "), nome=b"DELL S2721DGF", anno=33)
    a, b, presa, altro = _strutture(vero, fuser, _monitor(_edid(), presa=2), _monitor(_edid(), audio=1))
    assert len(a) == 512 and a == b == presa            # cambiano solo marca, seriale, nome, data o presa HDMI
    assert altro != a                                    # un'altra struttura è un altro monitor


@CON_GCC
def test_le_estensioni_contano_nella_somma_e_quelle_mancanti_no():
    buono = _monitor(_edid())
    rotto = bytearray(buono)
    rotto[200] ^= 1
    righe = _lancia("const unsigned char *v[] = {a, b, a, c1}; const unsigned l[] = {256, 256, 128, 384};"
                    'for (i = 0; i < 4; i++) { IyacEdidLeggi(v[i], l[i], &e); printf("%d %s\\n", e.valido, e.nome); }',
                    a=buono, b=bytes(rotto), c1=buono + b"\x55" * 128)
    # Buono; estensione rotta; il registro ne ha solo un pezzo; byte in più dopo quelli dichiarati.
    assert righe == ["1 LG ULTRAGEAR", "0 LG ULTRAGEAR", "1 LG ULTRAGEAR", "1 LG ULTRAGEAR"]


@CON_GCC
def test_la_struttura_del_desktop_ha_la_forma_del_servizio():
    voci = [("GSM5B7F", 0x1234, 9), ("AOC2702", 0, 5)]
    buono = ac_schermi.impacchetta(voci)

    def cambia(posizione: int, valore: bytes) -> bytes:
        return buono[:posizione] + valore + buono[posizione + len(valore):]

    storti = {"magic": cambia(0, b"x"), "troppi": cambia(8, b"\x09"), "minuscolo": cambia(12, b"g"), "senza_fine": cambia(19, b"A"),
              "controllore": cambia(24, b"\x00\x01"), "muto": cambia(20, bytes(8)), "avanzo": cambia(len(buono) - 1, b"\x01")}
    corpo = "IYAC_SCHERMI x; printf(\"%u\\n\", (unsigned)sizeof(x));" + "".join(
        f'memcpy(&x, {n}, sizeof(x)); printf("%d", IyacSchermiConvalida(&x, sizeof(x)));' for n in ("buono", "vuoto", *storti)) + \
        'printf("%d", IyacSchermiConvalida(&x, 11));'
    righe = _lancia(corpo, buono=buono, vuoto=ac_schermi.impacchetta([]), **storti)
    assert righe == [str(ac_schermi.DIMENSIONE), "11" + "0" * (len(storti) + 1)] and len(buono) == ac_schermi.DIMENSIONE


def test_il_servizio_accetta_gli_schermi_solo_a_torneo_aperto():
    corpo = ct.corpo_funzione(PEZZI_C, "IyacSchermiDalDesktop")
    assert corpo.index("IyacAvvioTorneoAperto") < corpo.index("IyacSchermiConvalida") < corpo.index("g_schermi = ris")
    assert 'len == 8 + sizeof(IYAC_SCHERMI) && memcmp(req, "SCHERMI ", 8) == 0' in ct.sorgente("servizio/pipe.c")


def test_il_desktop_legge_e_non_cambia_mai_il_monitor():
    codice = re.sub(r'""".*?"""|#[^\n]*', "", DESKTOP, flags=re.S)
    assert set(re.findall(r"self\.dxva2\.(\w+)", codice)) == {
        "GetNumberOfPhysicalMonitorsFromHMONITOR", "GetPhysicalMonitorsFromHMONITOR", "DestroyPhysicalMonitor", "GetCapabilitiesStringLength",
        "CapabilitiesRequestAndCapabilitiesReply", "GetVCPFeatureAndVCPFeatureReply"}
    assert not re.search(r"SetVCP|SaveCurrentSettings|SetMonitor|ChangeDisplaySettings|SetDisplayConfig|Reg(Set|Create)", codice)


@pytest.mark.parametrize("ident,capacita,controllore,attesa", [
    (r"\\?\DISPLAY#GSM5B7F#5&2f&0&UID4353#{e6}", b"(prot(monitor)type(LCD)model(27GL850)cmds(01 02))", 0x1209, ("GSM5B7F", ac_schermi.fnv(b"27gl850"), 9)),
    (r"\\?\DISPLAY#gsm5b7f#5", b"(MODEL ( 27GL850 ))", None, ("GSM5B7F", ac_schermi.fnv(b"27gl850"), 0)),
    (r"\\?\DISPLAY#GSM5B7F#5", None, None, None),                 # DDC spento: non è una colpa, non si manda
    (r"\\?\DISPLAY#GSM5B7F#5", b"(prot(monitor))", 0, None),
    ("", b"model(x)", 9, None),
])
def test_cosa_si_manda_di_un_monitor(ident, capacita, controllore, attesa):
    assert ac_schermi.voce(ident, capacita, controllore) == attesa
