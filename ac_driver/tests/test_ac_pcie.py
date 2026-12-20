"""
ac_driver/tests/test_ac_pcie.py
===============================
Voce 3 di AC1 (D189, D190): coerenza PCI Express. Il driver legge 4 KB per funzione e, solo se richiesto, fa
sonde su dispositivi senza driver; il servizio analizza la catena delle capacità, confronta il collegamento con
la porta sopra, controlla la funzione in Windows e porta tutto nel rapporto.
L'analisi pura (`pcie_analisi.c`) gira davvero con gcc; il resto è controllo statico dei sorgenti.
Funzioni coperte: SPEC D.18, D189, D190.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import compilatori as cc  # noqa: E402
import contratto as ct  # noqa: E402

SONDA = ct.sorgente("driver/sonda.c")
PCI = ct.sorgente("driver/pci.c")
IOCTL = ct.sorgente("driver/ioctl.c")
PCIE = ct.sorgente("servizio/pcie.c")
PIPE = ct.sorgente("servizio/pipe.c")
RAPPORTO = ct.sorgente("servizio/rapporto.c")
ANALISI_C = ct.RADICE / "servizio" / "pcie_analisi.c"


# ---------------------------------------------------------------- analisi pura (gira davvero)

PROVA = r'''
#include <stdio.h>
#include <string.h>
#include "%(analisi)s"

static void w16(unsigned char *c, unsigned o, unsigned v) { c[o] = v & 255; c[o + 1] = (v >> 8) & 255; }
static void w32(unsigned char *c, unsigned o, unsigned v) { w16(c, o, v & 0xFFFF); w16(c, o + 2, v >> 16); }

/* Funzione PCIe: capacità PM a 0x40, PCIe a 0x50, tipo, velocità e larghezza correnti e massime. */
static void base(unsigned char *c, unsigned tipo, unsigned velc, unsigned larc, unsigned velm, unsigned larm) {
    memset(c, 0, 4096);
    c[0x06] = 0x10;                 /* Status: lista capacità */
    c[0x34] = 0x40;
    c[0x40] = 0x01; c[0x41] = 0x50;
    c[0x50] = 0x10; c[0x51] = 0x00;
    w16(c, 0x52, 2 | (tipo << 4));
    w32(c, 0x5C, velm | (larm << 4));
    w16(c, 0x62, velc | (larc << 4));
}
static void ext(unsigned char *c, unsigned off, unsigned id, unsigned next) { w32(c, off, id | (1 << 16) | (next << 20)); }

int main(void) {
    static unsigned char dev[4096], porta[4096];
    IYAC_PCIE_INFO d, p;
    unsigned s;

    /* 1: endpoint x4 Gen3 sotto root port x4 Gen3, AER + DSN: tutto in regola. */
    base(dev, 0, 3, 4, 4, 4); ext(dev, 0x100, 0x0001, 0x140); ext(dev, 0x140, 0x0003, 0);
    w32(dev, 0x144, 0x11223344); w32(dev, 0x148, 0x55667788);
    base(porta, 4, 3, 4, 4, 4);
    IyacPcieAnalizza(dev, 4096, &d); IyacPcieAnalizza(porta, 256, &p);
    printf("1 %%u %%u %%u %%u %%u %%u\n", d.haPcie, d.spazioEsteso, d.nCap, d.aer, d.dsn, IyacPcieConfronta(&d, &p));

    /* 2: il dispositivo dice Gen3 x4, la porta vede Gen2 x1: collegamento diverso. */
    base(porta, 4, 1, 1, 4, 4);
    IyacPcieAnalizza(porta, 256, &p);
    s = IyacPcieConfronta(&d, &p);
    printf("2 %%u\n", s);

    /* 3: nessuna porta sopra. */
    printf("3 %%u\n", IyacPcieConfronta(&d, NULL));

    /* 4: anello nella catena (0x140 torna a 0x100). */
    base(dev, 0, 3, 4, 4, 4); ext(dev, 0x100, 0x0001, 0x140); ext(dev, 0x140, 0x0003, 0x100);
    IyacPcieAnalizza(dev, 4096, &d);
    printf("4 %%u %%u\n", d.catenaRotta, d.nCap);

    /* 5: puntatore fuori dai 4 KB e puntatore non allineato. */
    base(dev, 0, 3, 4, 4, 4); ext(dev, 0x100, 0x0001, 0xFFC); w32(dev, 0xFFC, 0x00010002 | (0xFFC << 20));
    IyacPcieAnalizza(dev, 4096, &d);
    printf("5 %%u\n", d.catenaRotta);

    /* 6: ATS presente e abilitato; DSN tutto zero. */
    base(dev, 0, 3, 4, 4, 4); ext(dev, 0x100, 0x000F, 0x140); w16(dev, 0x106, 0x8000); ext(dev, 0x140, 0x0003, 0);
    IyacPcieAnalizza(dev, 4096, &d);
    printf("6 %%u %%u %%u %%u\n", d.ats, d.atsAbilitato, d.dsnZero, IyacPcieConfronta(&d, NULL) & (IYAC_PCIE_S_ATS_ABILITATO | IYAC_PCIE_S_DSN_ZERO));
    /* ATS presente ma spento: non è un segnale. */
    w16(dev, 0x106, 0x0000);
    IyacPcieAnalizza(dev, 4096, &d);
    printf("6b %%u %%u\n", d.ats, d.atsAbilitato);

    /* 7: spazio esteso non letto (solo 256 byte) o tutto vuoto. */
    base(dev, 0, 3, 4, 4, 4);
    IyacPcieAnalizza(dev, 256, &d);
    printf("7 %%u %%u\n", d.spazioEsteso, (IyacPcieConfronta(&d, NULL) & IYAC_PCIE_S_SPAZIO_TRONCATO) != 0);
    IyacPcieAnalizza(dev, 4096, &d);
    printf("7b %%u %%u\n", d.catenaVuota, (IyacPcieConfronta(&d, NULL) & IYAC_PCIE_S_SENZA_CATENA) != 0);

    /* 8: endpoint integrato (RCiEP): niente confronto con la porta. */
    base(dev, 9, 0, 0, 0, 0); ext(dev, 0x100, 0x0001, 0);
    IyacPcieAnalizza(dev, 4096, &d);
    printf("8 %%u\n", IyacPcieConfronta(&d, NULL));

    /* 9: la porta sopra è un endpoint (tipo 0); il collegamento corrente supera il massimo. */
    base(dev, 0, 5, 4, 3, 4); ext(dev, 0x100, 0x0001, 0);
    base(porta, 0, 5, 4, 5, 4);
    IyacPcieAnalizza(dev, 4096, &d); IyacPcieAnalizza(porta, 256, &p);
    s = IyacPcieConfronta(&d, &p);
    printf("9 %%u %%u\n", (s & IYAC_PCIE_S_TIPO_PORTA_STRANO) != 0, (s & IYAC_PCIE_S_LINK_OLTRE_MASSIMO) != 0);

    /* 10: senza capacità PCIe e buffer corti non fanno danni; lista standard ad anello non si ferma. */
    memset(dev, 0, 4096); dev[0x06] = 0x10; dev[0x34] = 0x40; dev[0x40] = 0x01; dev[0x41] = 0x40;
    IyacPcieAnalizza(dev, 4096, &d);
    printf("10 %%u\n", d.haPcie);
    IyacPcieAnalizza(dev, 10, &d);
    printf("10b %%u\n", d.letto);
    IyacPcieAnalizza(NULL, 4096, &d);
    printf("10c %%u\n", d.letto);
    return 0;
}
''' % {"analisi": str(ANALISI_C)}


@pytest.fixture(scope="module")
def esito() -> dict[str, list[int]]:
    if cc.GCC is None:
        pytest.skip("gcc non installato")
    righe = cc.esegui_nativo(PROVA).split("\n")
    return {r.split()[0]: [int(x) for x in r.split()[1:]] for r in righe if r.strip()}


def test_un_dispositivo_in_regola_non_da_segnali(esito):
    assert esito["1"] == [1, 1, 2, 1, 1, 0]


def test_il_collegamento_diverso_dalla_porta_e_un_segnale(esito):
    assert esito["2"] == [1]          # IYAC_PCIE_S_LINK_DIVERSO


def test_senza_porta_sopra_si_segnala(esito):
    assert esito["3"] == [2]          # IYAC_PCIE_S_PORTA_ASSENTE


def test_anello_e_puntatore_fuori_posto_sono_catena_rotta(esito):
    assert esito["4"] == [1, 2]
    assert esito["5"] == [1]


def test_ats_abilitato_e_dsn_zero(esito):
    assert esito["6"] == [1, 1, 1, 0x10 | 0x20]
    assert esito["6b"] == [1, 0]


def test_spazio_troncato_e_catena_vuota(esito):
    assert esito["7"] == [0, 1]
    assert esito["7b"] == [1, 1]


def test_endpoint_integrato_non_si_confronta_con_una_porta(esito):
    assert esito["8"] == [0]


def test_porta_che_non_e_una_porta_e_link_oltre_il_massimo(esito):
    assert esito["9"] == [1, 1]


def test_dati_strani_non_fanno_danni(esito):
    assert esito["10"] == [0]
    assert esito["10b"] == [0]
    assert esito["10c"] == [0]


# ---------------------------------------------------------------- driver: lettura dei 4 KB

def test_i_4kb_si_leggono_a_pezzi_e_solo_con_la_capacita_pcie():
    corpo = ct.corpo_funzione(PCI, "IyacPciExtCollect")
    assert "IRP_MN_READ_CONFIG" in corpo and "IRP_MN_WRITE_CONFIG" not in corpo
    assert "IyacPciFindExpressCap" in corpo
    assert "IYAC_PCI_EXT_BYTES" in corpo
    assert "In->Reserved != 0" in corpo


def test_la_lista_delle_capacita_ha_un_tetto_di_passi():
    corpo = ct.corpo_funzione(PCI, "IyacPciFindExpressCap")
    assert "steps < 48" in corpo


def test_il_driver_valida_gli_ingressi_nuovi():
    assert "IyacReadFixedInput" in IOCTL
    corpo = ct.corpo_funzione(IOCTL, "IyacReadFixedInput")
    assert "InputLength != Size" in corpo and "IYAC_ABI_VERSION" in corpo
    for nome in ("IOCTL_IYAC_PCI_EXT", "IOCTL_IYAC_PCI_PROBE"):
        assert f"case {nome}:" in IOCTL


# ---------------------------------------------------------------- driver: sonde (D190)

def test_la_scrittura_esiste_solo_in_sonda_c():
    for percorso in (ct.RADICE / "driver").glob("*.c"):
        testo = ct.senza_commenti(percorso.read_text(encoding="utf-8"))
        assert ("IRP_MN_WRITE_CONFIG" in testo) == (percorso.name == "sonda.c"), percorso.name


def test_si_scrive_un_solo_byte_il_latency_timer():
    corpo = ct.corpo_funzione(SONDA, "IyacWriteLatency")
    assert "IYAC_CFG_LATENCY, &Value, 1," in corpo
    assert len(re.findall(r"IRP_MN_WRITE_CONFIG", ct.senza_commenti(SONDA))) == 1
    assert "#define IYAC_CFG_LATENCY        0x0Du" in SONDA


def test_si_ripristina_sempre_il_valore_di_prima():
    corpo = ct.corpo_funzione(SONDA, "IyacWriteProbe")
    scrittura = corpo.index("IyacWriteLatency(Pdo, test)")
    ripristino = corpo.index("IyacWriteLatency(Pdo, (UCHAR)before)")
    assert ripristino > scrittura
    # il ripristino non sta dentro il ramo «scrittura riuscita»: si tenta comunque
    ramo = corpo[scrittura:ripristino]
    assert ramo.count("{") == ramo.count("}")
    assert "IYAC_PROBE_RESTORED" in corpo
    assert "before == IYAC_LATENCY_TEST_A" in corpo   # il valore di prova è diverso da quello di prima


def test_le_sonde_rifiutano_dispositivi_con_driver_e_fuori_dalla_d0():
    corpo = ct.corpo_funzione(SONDA, "IyacPciProbe")
    assert corpo.index("IyacPciHasDriver") < corpo.index("IyacReadBarHead")
    assert corpo.index("IyacPciHasDriver") < corpo.index("IyacWriteProbe")
    assert corpo.index("IYAC_PROBE_NOT_D0") < corpo.index("IyacReadBarHead")
    assert "IYAC_PROBE_NOT_ENDPOINT" in corpo
    assert "IYAC_PROBE_NOT_PCIE" in corpo                       # niente scrittura senza la capacità PCIe
    assert "(In->Flags & ~(IYAC_PROBE_ALLOW_BAR | IYAC_PROBE_ALLOW_WRITE)) != 0" in corpo
    assert "InterlockedCompareExchange(&g_ProbeBusy" in corpo   # una sonda alla volta
    assert "IYAC_CMD_MEMORY_ENABLE" in corpo
    assert "(raw & 1u) != 0" in corpo                           # mai BAR di porte


def test_la_lettura_dei_bar_e_prudente():
    corpo = ct.corpo_funzione(SONDA, "IyacReadBarHead")
    assert "IyacOverlapsRam" in corpo and "PAGE_READONLY" in corpo
    assert "__try" in corpo and "__except" in corpo
    assert "MmUnmapIoSpace" in corpo
    assert "IYAC_PROBE_BYTES" in corpo
    assert "IYAC_BAR_MIN_ADDRESS" in SONDA
    ram = ct.corpo_funzione(SONDA, "IyacOverlapsRam")
    assert "MmGetPhysicalMemoryRanges" in ram and "return TRUE" in ram.split("MmGetPhysicalMemoryRanges")[1]
    # niente WRITE_REGISTER_*, niente mappature scrivibili
    testo = ct.senza_commenti(SONDA)
    assert "WRITE_REGISTER" not in testo and "PAGE_READWRITE" not in testo


def test_le_sonde_non_toccano_i_registri_di_controllo():
    testo = ct.senza_commenti(SONDA)
    assert not re.search(r"IyacConfigIo\([^)]*IRP_MN_WRITE_CONFIG,\s*(IYAC_CFG_COMMAND|IYAC_CFG_BAR0)", testo)
    assert not re.search(r"IRP_MN_WRITE_CONFIG,\s*0x(04|10|3C)\b", testo)


# ---------------------------------------------------------------- servizio

def test_le_sonde_del_servizio_sono_spente_di_serie_e_solo_a_torneo_aperto():
    # D210: fuori dal torneo spente; a torneo aperto (firmato dal server) accese finché un'autorizzazione non le spegne
    assert "g_sondeSpente = 0" in PCIE
    assert "IyacAvvioTorneoAperto" in ct.corpo_funzione(PCIE, "IyacSondeImposta")
    assert "IyacAvvioTorneoAperto" in ct.corpo_funzione(PCIE, "IyacSondeAccese")
    assert "SONDE accendi" in PIPE and "SONDE spegni" in PIPE


def test_il_servizio_sonda_solo_funzioni_senza_driver_ed_endpoint():
    corpo = ct.corpo_funzione(PCIE, "IyacPcieScrivi")
    assert "!tutte[i].hasDriver && tutte[i].tipoHeader == 0" in corpo
    assert "IyacSondeAccese()" in corpo


def test_il_servizio_chiede_solo_i_permessi_previsti():
    corpo = ct.corpo_funzione(PCIE, "IyacSondaFunzione")
    assert "IYAC_PROBE_ALLOW_BAR | IYAC_PROBE_ALLOW_WRITE" in corpo
    for nome in ("sonda_scrittura_accettata", "sonda_ripristino_fallito", "bar_identita_vuoto", "sonda_non_eseguita"):
        assert nome in corpo


def test_la_funzione_in_windows_si_controlla_per_classe():
    corpo = ct.corpo_funzione(PCIE, "IyacFunzionePresente")
    assert "!f->hasDriver" in corpo                  # senza driver ci pensa «senza_driver»
    for classe in ("0x02", "0x08", "0x03"):
        assert classe in corpo
    assert "NetCfgInstanceId" in PCIE and "GetAdaptersAddresses" in PCIE and "CM_Get_Child" in PCIE


def test_il_rapporto_include_pcie_e_i_segnali_hanno_un_tetto():
    assert "IyacScriviPcie(out, d, &global)" in RAPPORTO
    for nome in ("funzione_windows_assente", "pcie_link_incoerente", "pcie_ats_abilitato"):
        assert nome in PCIE
    assert re.search(r"IYAC_SIGNALS_MAX \d+", RAPPORTO)


def test_i_nomi_dei_segnali_pcie_sono_tutti_definiti():
    analisi = ANALISI_C.read_text(encoding="utf-8")
    bit = re.findall(r"#define (IYAC_PCIE_S_\w+)\s+0x", (ct.RADICE / "servizio" / "pcie_analisi.h").read_text(encoding="utf-8"))
    assert len(bit) == 11
    for b in bit:
        assert f"case {b}:" in analisi


def test_i_file_nuovi_sono_nei_progetti():
    assert "sonda.c" in (ct.RADICE / "driver" / "iyac_driver.vcxproj").read_text(encoding="utf-8")
    proj = (ct.RADICE / "servizio" / "iyac_servizio.vcxproj").read_text(encoding="utf-8")
    assert "pcie.c" in proj and "pcie_analisi.c" in proj and "setupapi.lib" in proj
