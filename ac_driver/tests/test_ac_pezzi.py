"""
ac_driver/tests/test_ac_pezzi.py
================================
RAM, processore, monitor e contaore dei dischi letti dal servizio (D231): analisi pura (`pezzi_analisi.c`) provata con gcc su
tabelle vere e storte, e le regole della parte Windows (`pezzi.c`): solo lettura, mai un seriale in chiaro nel rapporto.
Funzioni coperte: SPEC D.18, D231.
"""

from __future__ import annotations

import re

import pytest

from ac_driver.tests import compilatori as cc
from ac_driver.tests import contratto as ct

SERVIZIO = ct.RADICE / "servizio"
PEZZI_C = ct.sorgente("servizio/pezzi.c")
CON_GCC = pytest.mark.skipif(cc.GCC is None, reason="gcc non installato")


def _banco(mb: int, seriale: str, modello: str, esteso: int = 0) -> bytes:
    fisso = bytearray(0x22)
    fisso[0:4] = bytes([17, 0x22, 1, 0])
    fisso[0x0C:0x0E] = mb.to_bytes(2, "little")
    fisso[0x18], fisso[0x1A] = 1, 2
    fisso[0x1C:0x20] = esteso.to_bytes(4, "little")
    return bytes(fisso) + seriale.encode() + b"\0" + modello.encode() + b"\0\0"


def _cpu(firma: int, tipo: int = 3) -> bytes:
    return bytes([4, 0x1A, 2, 0, 0, tipo, 0, 0]) + firma.to_bytes(4, "little") + bytes(14) + b"\0\0"


FINE = bytes([127, 4, 0, 0, 0, 0])


def _edid(produttore=b"\x1e\x6d", numero=0x00012345, testo=b"ABC123\n      ", rotto=False) -> bytes:
    e = bytearray(128)
    e[0:8] = b"\x00\xff\xff\xff\xff\xff\xff\x00"
    e[8:10], e[10:12], e[12:16] = produttore, b"\x7f\x5b", numero.to_bytes(4, "little")
    e[72:77] = b"\x00\x00\x00\xff\x00"
    e[77:90] = testo
    e[127] = -sum(e) & 0xFF
    if rotto:
        e[20] ^= 1
    return bytes(e)


def _salute(ore=5000, cicli=300, scritti=123456789, alta=0) -> bytes:
    s = bytearray(512)
    s[48:56], s[112:120], s[128:136] = (v.to_bytes(8, "little") for v in (scritti, cicli, ore))
    s[136] = alta
    return bytes(s)


def _lancia(corpo: str, **dati: bytes) -> list[str]:
    vettori = "\n".join(f"static const unsigned char {n}[] = {{{','.join(map(str, d))}}};" for n, d in dati.items())
    return cc.esegui_nativo(f'''
#include <stdio.h>
#include "{SERVIZIO}/tpm_analisi.c"
#define Le16 PezziLe16
#define Le32 PezziLe32
#include "{SERVIZIO}/pezzi_analisi.c"
{vettori}
int main(void) {{
    IYAC_RAM r[4]; IYAC_EDID e; unsigned i, n; unsigned long long o, c, w; int ok;
    (void)r; (void)e; (void)i; (void)n; (void)o; (void)c; (void)w; (void)ok;
{corpo}
    return 0;
}}''').splitlines()


@CON_GCC
def test_banchi_di_ram_con_misure_e_seriali_di_fabbrica():
    tabella = (_banco(16384, "1A2B3C4D", "CMK32GX5 ") + _banco(0, "x", "vuoto") + _banco(0x7FFF, "00000000", "Grande", esteso=65536)
               + _banco(0x8000 | 2048, "SerNum01", "Vecchia") + FINE + _banco(8192, "DOPO", "la fine"))
    righe = _lancia('n = IyacSmbiosRam(t, sizeof(t), r, 4); for (i = 0; i < n; i++) printf("%s|%s|%u\\n", r[i].modello, r[i].seriale, r[i].mb);', t=tabella)
    assert righe == ["CMK32GX5|1A2B3C4D|16384", "Grande||65536", "Vecchia||2"]


@CON_GCC
def test_un_numero_di_testo_inventato_non_legge_la_struttura_dopo():
    storto = bytearray(_banco(8192, "SERIALE1", "MODELLO"))
    storto[0x18] = 9
    righe = _lancia('n = IyacSmbiosRam(t, sizeof(t), r, 4); printf("%u [%s] [%s]\\n", n, r[0].seriale, r[1].seriale);', t=bytes(storto) + _banco(8192, "ALTRO", "B") + FINE)
    assert righe == ["2 [] [ALTRO]"]


@CON_GCC
def test_il_processore_dichiarato_deve_essere_quello_vero():
    righe = _lancia('''printf("%d %d %d %d\\n", IyacSmbiosCpuUguale(a, sizeof(a), 0xB0671u), IyacSmbiosCpuUguale(a, sizeof(a), 0xA0655u),
        IyacSmbiosCpuUguale(z, sizeof(z), 0xB0671u), IyacSmbiosCpuUguale(g, sizeof(g), 0xB0671u));''',
                    a=_cpu(0) + _cpu(0xB0671) + FINE, z=_cpu(0) + FINE, g=_cpu(0x1234, tipo=6) + FINE)
    assert righe == ["1 0 -1 -1"]            # uguale, diverso, non dichiarato, non è un processore centrale


@CON_GCC
def test_edid_buono_rotto_senza_seriale_e_corto():
    righe = _lancia('''const unsigned char *v[] = {a, b, c1}; for (i = 0; i < 3; i++) { IyacEdidLeggi(v[i], 128, &e); printf("%d %s [%s]\\n", e.valido, e.modello, e.seriale); }
    IyacEdidLeggi(a, 127, &e); printf("%d [%s] [%s]\\n", e.valido, e.modello, e.seriale);''',
                    a=_edid(), b=_edid(rotto=True), c1=_edid(numero=0x01010101, testo=b"0000000000000"))
    assert righe == ["1 GSM5B7F [00012345:ABC123]", "0 GSM5B7F [00012345:ABC123]", "1 GSM5B7F []", "0 [] []"]


@CON_GCC
def test_contaore_nvme_vero_vuoto_o_inventato():
    righe = _lancia('''ok = IyacNvmeSalute(a, 512, &o, &c, &w); printf("%d %llu %llu %llu\\n", ok, o, c, w);
    printf("%d %d %d %d\\n", IyacNvmeSalute(z, 512, &o, &c, &w), IyacNvmeSalute(p, 512, &o, &c, &w), IyacNvmeSalute(x, 512, &o, &c, &w), IyacNvmeSalute(a, 511, &o, &c, &w));''',
                    a=_salute(), z=bytes(512), p=b"\xff" * 512, x=_salute(alta=1))
    assert righe == ["1 5000 300 123456789", "0 0 0 0"]


@CON_GCC
def test_uuid_di_fabbrica_uguale_su_ogni_scheda():
    def sistema(uuid: bytes) -> bytes:
        return bytes([1, 0x1B, 1, 0, 0, 0, 0, 1]) + uuid + bytes(3) + b"SER-1\0\0" + FINE

    righe = _lancia('''IYAC_SMBIOS_ID s; IyacSmbiosIdentita(a, sizeof(a), &s); printf("%u ", s.segnaposto); IyacSmbiosIdentita(b, sizeof(b), &s); printf("%u\\n", s.segnaposto);''',
                    a=sistema(bytes.fromhex("00020003000400050006000700080009")), b=sistema(bytes(range(1, 17))))
    assert righe == ["4 0"]


def test_solo_lettura_e_nessun_seriale_in_chiaro():
    assert not re.search(r"RegSetValue|RegCreateKey|RegDelete|WriteFile|IOCTL_STORAGE_PROTOCOL_COMMAND|KEY_(WRITE|ALL)|Registry|IyacDrv", PEZZI_C)
    assert set(re.findall(r"IOCTL_\w+", PEZZI_C)) == {"IOCTL_STORAGE_QUERY_PROPERTY"}
    assert not re.search(r"IyacJsonStr\w*\([^;]*seriale", PEZZI_C)           # il seriale esce solo come SHA-256
    assert PEZZI_C.count("SecureZeroMemory(") == 2


def test_agganci_e_progetto():
    progetto = (SERVIZIO / "iyac_servizio.vcxproj").read_text(encoding="utf-8")
    assert 'Include="pezzi.c"' in progetto and 'Include="pezzi_analisi.c"' in progetto
    assert "IyacPezziScrivi(j, tabella ? buffer + 8 : NULL" in ct.sorgente("servizio/hwid.c")
    dischi = ct.sorgente("servizio/dma.c").split("static void IyacDmaScriviDischi", 1)[1]
    assert dischi.index("IyacPezziContaore(j, h);") < dischi.index("CloseHandle(h);\n        IyacJsonRaw")


@pytest.mark.skipif(cc.MINGW is None, reason="mingw non installato")
def test_compila_con_mingw():
    assert cc.controlla_servizio(["pezzi.c", "pezzi_analisi.c", "hwid.c", "dma.c", "tpm_analisi.c"]) == []
