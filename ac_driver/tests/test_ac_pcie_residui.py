"""
ac_driver/tests/test_ac_pcie_residui.py
=======================================
AC4 voce 1 (D190, DMA_COERENZA.md 7): SR-IOV, errori AER della porta, VPD e ROM (solo lettura del registro),
firma del profilo Xilinx serie 7, tempi casuali delle sonde, domande vere e false.
L'analisi pura gira davvero con gcc; il resto è controllo statico.
Funzioni coperte: SPEC D.18, D190.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import compilatori as cc  # noqa: E402
import contratto as ct  # noqa: E402

ANALISI_C = ct.RADICE / "servizio" / "pcie_analisi.c"
PCIE = ct.sorgente("servizio/pcie.c")

PROVA = r'''
#include <stdio.h>
#include <string.h>
#include "%(analisi)s"

static void w16(unsigned char *c, unsigned o, unsigned v) { c[o] = v & 255; c[o + 1] = (v >> 8) & 255; }
static void w32(unsigned char *c, unsigned o, unsigned v) { w16(c, o, v & 0xFFFF); w16(c, o + 2, v >> 16); }
static void ext(unsigned char *c, unsigned off, unsigned id, unsigned next) { w32(c, off, id | (1 << 16) | (next << 20)); }

/* Endpoint Gen2 x1 con VPD (0x03) a 0x40, PCIe a 0x50, ROM e catena estesa data dal chiamante. */
static void base(unsigned char *c) {
    memset(c, 0, 4096);
    c[0x06] = 0x10; c[0x34] = 0x40;
    c[0x40] = 0x03; c[0x41] = 0x50;
    c[0x50] = 0x10; c[0x51] = 0x00;
    w16(c, 0x52, 2);
    w32(c, 0x5C, 2 | (1 << 4));
    w16(c, 0x62, 2 | (1 << 4));
}

int main(void) {
    static unsigned char d[4096], p[4096];
    IYAC_PCIE_INFO i, i2;
    unsigned off;

    /* 1: VPD, ROM spenta, Xilinx7 compatibile; SR-IOV coerente. */
    base(d); w32(d, 0x30, 0xF0000000u);
    ext(d, 0x100, 0x0010, 0x180);
    w16(d, 0x108, 0); w16(d, 0x10E, 4); w16(d, 0x110, 0); w16(d, 0x114, 0x80); w16(d, 0x116, 1); w16(d, 0x11A, 0x1234);
    ext(d, 0x180, 0x0001, 0);
    IyacPcieAnalizza(d, 4096, &i);
    printf("1 %%u %%u %%u %%u %%u %%u %%u %%x\n", i.vpd, i.romBar, i.romAbilitata, i.xilinx7, i.sriov, i.sriovTotali, IyacPcieConfronta(&i, NULL) & (IYAC_PCIE_S_SRIOV_INCOERENTE | IYAC_PCIE_S_ROM_ACCESA), i.sriovIdVf);

    /* 2: ROM accesa dal firmware; SR-IOV con più VF del massimo. */
    w32(d, 0x30, 0xF0000001u); w16(d, 0x110, 9);
    IyacPcieAnalizza(d, 4096, &i);
    printf("2 %%u %%x\n", i.romAbilitata, IyacPcieConfronta(&i, NULL) & (IYAC_PCIE_S_SRIOV_INCOERENTE | IYAC_PCIE_S_ROM_ACCESA));

    /* 3: Gen3 x16 non è un blocco serie 7. */
    base(d); w32(d, 0x5C, 3 | (16 << 4));
    IyacPcieAnalizza(d, 4096, &i);
    printf("3 %%u\n", i.xilinx7);

    /* 4: AER della porta. */
    base(p); ext(p, 0x100, 0x0001, 0);
    IyacPcieAnalizza(p, 4096, &i);
    printf("4a %%u\n", IyacPcieAerPorta(&i));
    w32(p, 0x104, 0x10); w32(p, 0x110, 1);
    IyacPcieAnalizza(p, 4096, &i);
    printf("4b %%u\n", IyacPcieAerPorta(&i));
    IyacPcieAnalizza(p, 256, &i2);
    printf("4c %%u\n", IyacPcieAerPorta(&i2));

    /* 5: firma delle capacità: uguale per lo stesso layout, diversa se cambia un offset. */
    base(d); ext(d, 0x100, 0x0001, 0x140); ext(d, 0x140, 0x0003, 0);
    IyacPcieAnalizza(d, 4096, &i);
    base(p); ext(p, 0x100, 0x0001, 0x140); ext(p, 0x140, 0x0003, 0);
    IyacPcieAnalizza(p, 4096, &i2);
    printf("5a %%d\n", i.firma == i2.firma);
    base(p); ext(p, 0x100, 0x0001, 0x150); ext(p, 0x150, 0x0003, 0);
    IyacPcieAnalizza(p, 4096, &i2);
    printf("5b %%d\n", i.firma == i2.firma);

    /* 6: tempi e tipi: sempre dentro i limiti, e tutti e due i tipi escono. */
    { unsigned k, min = 999, max = 0, v = 0, f = 0;
      for (k = 0; k < 100000; k++) { unsigned x = k * 2654435761u; unsigned a = IyacSondaAttesaSecondi(x);
        if (a < min) min = a; if (a > max) max = a; if (IyacSondaTipo(x) == IYAC_SONDA_VERA) v++; else f++; }
      printf("6 %%u %%u %%d\n", min, max, v > 1000 && f > 1000); }

    /* 7: impronta stabile: cambia con l'ID, non con comando e stato. */
    base(d); w16(d, 0, 0x10EE); w16(d, 2, 0x7011);
    { unsigned a = IyacPcieImprontaStabile(d, 256); unsigned b, c;
      w16(d, 4, 7); w16(d, 6, 0x10 | 0x8000); b = IyacPcieImprontaStabile(d, 256);
      w16(d, 2, 0x7012); c = IyacPcieImprontaStabile(d, 256);
      printf("7 %%d %%d %%u\n", a == b, a == c, IyacPcieImprontaStabile(d, 8)); }

    /* 8: domanda falsa: dword riservato a 0 = giusto, diverso da 0 = sbagliato; senza spazio esteso = niente. */
    base(d); ext(d, 0x100, 0x0001, 0);
    IyacPcieAnalizza(d, 4096, &i);
    { unsigned r8 = IyacPcieDomandaFalsa(d, 4096, &i, 12345, &off);
      printf("8a %%u %%d\n", r8, off >= 0x300 && off < 4096 && (off & 3) == 0); }
    { unsigned o2 = off; w32(d, o2, 0xDEADBEEF); printf("8b %%u\n", IyacPcieDomandaFalsa(d, 4096, &i, 12345, &off)); }
    IyacPcieAnalizza(d, 256, &i2);
    printf("8c %%u\n", IyacPcieDomandaFalsa(d, 256, &i2, 1, &off));
    return 0;
}
'''


@pytest.fixture(scope="module")
def esito() -> dict[str, list[str]]:
    if cc.GCC is None:
        pytest.skip("gcc non installato")
    righe = cc.esegui_nativo(PROVA % {"analisi": str(ANALISI_C)}).splitlines()
    return {r.split()[0]: r.split()[1:] for r in righe}


def test_sriov_vpd_rom_e_profilo(esito):
    assert esito["1"] == ["1", "1", "0", "1", "1", "4", "0", "1234"]
    assert esito["2"] == ["1", "600"]            # ROM accesa (0x400) + SR-IOV incoerente (0x200)
    assert esito["3"] == ["0"]


def test_aer_della_porta(esito):
    assert esito["4a"] == ["0"] and esito["4b"] == ["3"] and esito["4c"] == ["0"]


def test_firma_delle_capacita(esito):
    assert esito["5a"] == ["1"] and esito["5b"] == ["0"]


def test_tempi_casuali_e_tipi(esito):
    assert esito["6"] == ["20", "179", "1"]


def test_impronta_stabile_e_domanda_falsa(esito):
    assert esito["7"] == ["1", "0", "0"]
    assert esito["8a"] == ["1", "1"] and esito["8b"] == ["2"] and esito["8c"] == ["0"]


def test_i_nomi_dei_segnali_nuovi_ci_sono():
    testo = (ct.RADICE / "servizio" / "pcie_analisi.c").read_text(encoding="utf-8")
    for bit in re.findall(r"#define (IYAC_PCIE_S_\w+)\s+0x", (ct.RADICE / "servizio" / "pcie_analisi.h").read_text(encoding="utf-8")):
        assert f"case {bit}:" in testo, bit


def test_le_domande_a_caso_sono_solo_letture_e_solo_con_le_sonde_accese():
    corpo = ct.corpo_funzione(PCIE, "IyacPcieCampiona")
    assert corpo.index("IyacSondeAccese()") < corpo.index("IyacLeggiFunzioni(")
    assert "IOCTL_IYAC_PCI_PROBE" not in corpo and "WRITE" not in corpo
    assert "BCRYPT_USE_SYSTEM_PREFERRED_RNG" in PCIE
    assert "IyacPcieCampiona(g_driver)" in ct.sorgente("servizio/campionatore.c")


def test_i_campi_nuovi_vanno_nel_rapporto():
    for chiave in ("vpd", "rom_registro", "rom_abilitata", "sriov", "firma_capacita", "compatibile_xilinx7", "aer_porta", "sonde_casuali"):
        assert f'"{chiave}"' in PCIE, chiave
