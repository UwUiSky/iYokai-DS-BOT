"""
ac_driver/tests/test_ac_input_dma.py
====================================
AC6 voce 3: DMA che manca (D190). Il driver legge i registri d'errore dell'IOMMU in sola lettura (prova con gcc e lo stub
del kernel), il servizio confronta due letture con il registro WHEA (analisi pura con gcc) e manda solo impronte di
DSN, MAC e seriali dei dischi per il confronto dei cloni sul server.
Funzioni coperte: SPEC D.18, D190 (DMA_COERENZA.md 7.4, 7.5), AC6 voce 3.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import compilatori as cc  # noqa: E402
import contratto as ct  # noqa: E402

IOMMU_C = ct.sorgente("driver/iommu.c")
DMA_C = ct.sorgente("servizio/dma.c")
ANALISI_C = ct.RADICE / "servizio" / "dma_analisi.c"

# ------------------------------------------------------------------ driver: registri IOMMU con lo stub del kernel
PROVA_IOMMU = r'''
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "iyac.h"
#ifdef CON_HV
#undef __cpuid
#define __cpuid(r, l) ((r)[2] = (int)0x80000000)
#endif

static unsigned char dmar[256], ivrs[256];
static unsigned nDmar, nIvrs;
static unsigned char pagIntel[0x1000], pagAmd[0x3000];
static int mappe, smappe, allocati, liberati, flagSbagliati;
static PHYSICAL_MEMORY_RANGE ram[2];

PVOID ExAllocatePool2(ULONGLONG f, SIZE_T s, ULONG tag) { (void)f; (void)tag; allocati++; return calloc(1, s); }
void ExFreePoolWithTag(PVOID p, ULONG tag) { (void)tag; liberati++; free(p); }
void ExFreePool(PVOID p) { (void)p; liberati++; }
void RtlZeroMemory(PVOID d, SIZE_T n) { memset(d, 0, n); }
PPHYSICAL_MEMORY_RANGE MmGetPhysicalMemoryRanges(void) { allocati++; return ram; }
PVOID MmMapIoSpaceEx(PHYSICAL_ADDRESS a, SIZE_T n, ULONG f)
{
    if (f != (PAGE_READONLY | PAGE_NOCACHE)) flagSbagliati++;
    mappe++;
    if (a.QuadPart == 0xFED90000LL && n == 0x1000) return pagIntel;
    if (a.QuadPart == 0xFEB80000LL && n == 0x3000) return pagAmd;
    return NULL;
}
void MmUnmapIoSpace(PVOID p, SIZE_T n) { (void)p; (void)n; smappe++; }
ULONG READ_REGISTER_ULONG(volatile ULONG *p) { return *p; }
NTSTATUS AuxKlibGetSystemFirmwareTable(ULONG prov, ULONG sig, PVOID buf, ULONG len, ULONG *out)
{
    const unsigned char *t = sig == 0x52414D44UL ? dmar : sig == 0x53525649UL ? ivrs : NULL;
    unsigned n = sig == 0x52414D44UL ? nDmar : nIvrs;
    if (prov != 0x41435049UL || t == NULL || n == 0) return STATUS_NOT_FOUND;
    *out = n;
    if (buf == NULL || len < n) return STATUS_BUFFER_TOO_SMALL;
    memcpy(buf, t, n);
    return STATUS_SUCCESS;
}

#include "iommu.c"

static void u32(unsigned char *p, unsigned v) { p[0] = v; p[1] = v >> 8; p[2] = v >> 16; p[3] = v >> 24; }
static void u64(unsigned char *p, unsigned long long v) { u32(p, (unsigned)v); u32(p + 4, (unsigned)(v >> 32)); }
static void drhd(unsigned long long base, unsigned seg) {
    unsigned char *s = dmar + nDmar;
    s[0] = 0; s[1] = 0; s[2] = 16; s[3] = 0; s[6] = seg; s[7] = 0; u64(s + 8, base); nDmar += 16;
}

int main(void)
{
    static IYAC_IOMMU_OUT o;
    IYAC_IOMMU_UNIT *u;
    nDmar = 48;
    drhd(0xFED90000ull, 0);     /* buona */
    drhd(0x5000ull, 0);         /* sotto 1 MB */
    drhd(0xFED91010ull, 0);     /* non allineata */
    drhd(0x40000000ull, 1);     /* dentro la RAM */
    nIvrs = 48;
    ivrs[48] = 0x11; ivrs[50] = 40; u64(ivrs + 56, 0xFEB80000ull); nIvrs += 40;
    ram[0].BaseAddress.QuadPart = 0x100000; ram[0].NumberOfBytes.QuadPart = 0x7FF00000;   /* fino a 2 GB */

    /* CAP: FRO = 0x200 / 16 = 0x20 (bit 33:24), NFR = 3 (bit 47:40 = 2). GSTS.TES acceso. */
    u32(pagIntel + 0x08, 0x20000000u); u32(pagIntel + 0x0C, 0x200u); u32(pagIntel + 0x1C, 0x80000000u);
    u32(pagIntel + 0x34, 0x2u);
    u32(pagIntel + 0x210 + 8, 0x0100u); u32(pagIntel + 0x210 + 12, 0xC0000005u);   /* registro 1: F, T, motivo 5 */
    u32(pagIntel + 0x220 + 8, 0x0200u); u32(pagIntel + 0x220 + 12, 0x00000006u);   /* registro 2: vuoto (F = 0) */
    u32(pagAmd + 0x2000, 0x11); u32(pagAmd + 0x2008, 0x22); /* buffer dei comandi: non si legge */
    u32(pagAmd + 0x2010, 0x40); u32(pagAmd + 0x2018, 0x80); u32(pagAmd + 0x2020, 0x1);

    if (IyacIommuCollect(&o) != STATUS_SUCCESS) return 2;
    printf("G %u %u %d %d %d %d\n", o.Flags, o.UnitCount, mappe, smappe, flagSbagliati, allocati - liberati);
    u = &o.Units[0];
    printf("I %u %u %u %u", u->Flags, u->FaultRecords, u->FaultCount, u->Status);
    if (u->FaultCount) printf(" %u %u %u %u", u->Faults[0].Index, u->Faults[0].SourceId, u->Faults[0].Reason, u->Faults[0].Flags);
    printf("\n");
    printf("R %u %u %u\n", o.Units[1].Flags, o.Units[2].Flags, o.Units[3].Flags);
    printf("S %u\n", o.Units[3].Segment);
    u = &o.Units[4];
    printf("A %u %u %u %u\n", u->Flags, u->EventHead, u->EventTail, u->Status);
    return 0;
}
'''


def _iommu(extra: list[str] | None = None) -> dict[str, list[int]]:
    if cc.GCC is None:
        pytest.skip("gcc non installato")
    righe = cc.esegui_driver(PROVA_IOMMU, extra).split("\n")
    return {r.split()[0]: [int(x) for x in r.split()[1:]] for r in righe if r.strip()}


@pytest.fixture(scope="module")
def iommu() -> dict[str, list[int]]:
    return _iommu()


def test_le_unita_si_trovano_in_dmar_e_ivrs(iommu):
    n = ct.macro(ct.INTESTAZIONE.read_text(encoding="utf-8"))
    flags, unita, mappe, smappe, sbagliati, aperti = iommu["G"]
    assert flags == n["IYAC_IOMMU_DMAR"] | n["IYAC_IOMMU_IVRS"] and unita == 5
    assert mappe == smappe == 2 and sbagliati == 0 and aperti == 0   # solo le basi buone, sola lettura, tutto liberato


def test_intel_si_leggono_solo_i_registri_d_errore_pieni(iommu):
    n = ct.macro(ct.INTESTAZIONE.read_text(encoding="utf-8"))
    flags, record, letti, stato, indice, sid, motivo, f = iommu["I"]
    assert flags == n["IYAC_IOMMU_U_INTEL"] | n["IYAC_IOMMU_U_LETTO"] | n["IYAC_IOMMU_U_TRADUZIONE"]
    assert (record, letti, stato) == (3, 1, 2)
    assert (indice, sid, motivo, f) == (1, 0x100, 5, 3)


def test_basi_sospette_non_si_mappano(iommu):
    n = ct.macro(ct.INTESTAZIONE.read_text(encoding="utf-8"))
    rifiutata = n["IYAC_IOMMU_U_INTEL"] | n["IYAC_IOMMU_U_BASE_RIFIUTATA"]
    assert iommu["R"] == [rifiutata, rifiutata, rifiutata]
    assert iommu["S"] == [1]


def test_amd_solo_testa_coda_e_stato(iommu):
    n = ct.macro(ct.INTESTAZIONE.read_text(encoding="utf-8"))
    assert iommu["A"] == [n["IYAC_IOMMU_U_AMD"] | n["IYAC_IOMMU_U_LETTO"], 0x40, 0x80, 1]


def test_con_un_hypervisor_non_si_mappa_nulla():
    esito = _iommu(["-DCON_HV"])
    n = ct.macro(ct.INTESTAZIONE.read_text(encoding="utf-8"))
    flags, unita, mappe, smappe, _, aperti = esito["G"]
    assert flags & n["IYAC_IOMMU_HYPERVISOR"] and unita == 5 and mappe == smappe == 0 and aperti == 0
    assert esito["I"][2] == 0


def test_il_driver_non_scrive_mai_nei_registri():
    assert not re.search(r"WRITE_REGISTER|WRITE_PORT|__outbyte|MmMapIoSpace\(", IOMMU_C)
    assert "PAGE_READONLY | PAGE_NOCACHE" in IOMMU_C and "__try" in IOMMU_C
    assert "MmUnmapIoSpace(mapped, bytes)" in IOMMU_C


# ------------------------------------------------------------------ servizio: analisi pura
PROVA_DMA = r'''
#include <stdio.h>
#include <string.h>
#include "%(analisi)s"
int main(void)
{
    static IYAC_DMA_FOTO a, b;
    unsigned char mac[6] = { 0x00, 0x1B, 0x21, 0xAA, 0xBB, 0xCC };
    unsigned char loc[6] = { 0x02, 0x1B, 0x21, 0xAA, 0xBB, 0xCC };
    unsigned char multi[6] = { 0x01, 0, 0, 0, 0, 1 };
    unsigned char vuoto[6] = { 0 };
    unsigned i;
    IyacDmaFotoAggiungi(&a, 0, 1, 0x100, 5);
    IyacDmaFotoAggiungi(&a, 0, 2, 0x200, 6);
    IyacDmaFotoAggiungi(&b, 0, 2, 0x200, 6);
    IyacDmaFotoAggiungi(&b, 1, 0, 0x300, 7);
    printf("F %%u %%u %%u %%u\n", IyacDmaSpariti(&a, &b), IyacDmaNuovi(&a, &b),
           IyacDmaCancellatiSenzaWhea(&a, &b, 10, 10), IyacDmaCancellatiSenzaWhea(&a, &b, 10, 11));
    for (i = 0; i < 300; i++) IyacDmaFotoAggiungi(&a, 9, i, i, 1);
    printf("T %%u\n", a.n);
    printf("W %%u %%u\n", IyacDmaAttesaSecondi(0), IyacDmaAttesaSecondi(0xFFFFFFFFu));
    printf("M %%u %%d %%d %%d %%d %%d\n", IyacMacOui(mac), IyacMacLocale(mac), IyacMacLocale(loc), IyacMacValido(mac),
           IyacMacValido(multi), IyacMacValido(vuoto));
    printf("D %%d %%d %%d %%u %%d %%d\n", IyacDsnDaMac(0xFEAABBCCu, 0x001B21FFu, mac), IyacDsnDaMac(0xFFAABBCCu, 0x001B21FFu, mac),
           IyacDsnDaMac(0x12345678u, 0x001B21FFu, mac), IyacDsnOui(0x001B21FFu), IyacDsnVuoto(0, 0), IyacDsnVuoto(1, 0));
    return 0;
}
''' % {"analisi": str(ANALISI_C)}


@pytest.fixture(scope="module")
def dma() -> dict[str, list[int]]:
    if cc.GCC is None:
        pytest.skip("gcc non installato")
    righe = cc.esegui_nativo(PROVA_DMA).split("\n")
    return {r.split()[0]: [int(x) for x in r.split()[1:]] for r in righe if r.strip()}


def test_errori_spariti_senza_whea_sono_il_segnale(dma):
    assert dma["F"] == [1, 1, 1, 0]          # se WHEA ha scritto, gli errori li ha gestiti Windows


def test_la_foto_ha_un_tetto(dma):
    assert dma["T"] == [128]


def test_attesa_casuale_tra_20_e_119_secondi(dma):
    assert dma["W"] == [20, 20 + 0xFFFFFFFF % 100]


def test_mac_e_dsn(dma):
    assert dma["M"] == [0x001B21, 0, 1, 1, 0, 0]
    assert dma["D"] == [1, 1, 0, 0x001B21, 1, 0]


# ------------------------------------------------------------------ servizio: controlli statici
def _segnali_dma() -> set[str]:
    return set(re.findall(r'IyacDmaSegnale\([^;"]*"([a-z0-9_]+)"', DMA_C))


def test_ogni_segnale_dma_e_dei_confronti_ha_peso_e_testo():
    from core import ac_confronti_logic as C
    from core import ac_rischio_logic as K

    nomi = _segnali_dma() | set(C.SEGNALI) | {"sezione_mancante_iommu", "sezione_mancante_identita"}
    assert len(_segnali_dma()) >= 4
    assert sorted(nomi - set(K.SEGNALI)) == []
    radice = ct.RADICE.parent / "locales"
    for lingua in ("it", "en-US", "de", "es-ES", "fr", "ja", "ko", "ru", "uk", "zh-CN"):
        testi = json.loads((radice / lingua / "testi.json").read_text(encoding="utf-8"))
        assert sorted(n for n in nomi if f"ac_segnale_{n}" not in testi) == [], lingua


def test_il_filo_legge_solo_a_torneo_aperto_e_a_tempi_casuali():
    corpo = DMA_C.split("IyacDmaFilo", 1)[1]
    assert "IyacAvvioTorneoAperto()" in corpo and "BCryptGenRandom" in DMA_C and "IyacDmaAttesaSecondi" in corpo


def test_seriali_mac_e_dsn_escono_solo_come_impronte():
    assert '"dsn:%04X:%04X:"' in DMA_C and '"mac:%04X:%04X:"' in DMA_C and '"disco:' in DMA_C
    assert "SecureZeroMemory" in DMA_C
    chiavi = set(re.findall(r'IyacJsonKey\(j, "([a-z_0-9]+)"\)', DMA_C))
    assert not chiavi & {"seriale", "mac_indirizzo", "dsn_valore", "indirizzo"}
    assert {"sha256", "oui"} <= chiavi


def test_i_dischi_si_aprono_senza_accesso():
    assert re.search(r'CreateFileW\(nome, 0,', DMA_C)


def test_agganci_minimi():
    main = ct.sorgente("servizio/main.c")
    rapporto = ct.sorgente("servizio/rapporto.c")
    assert "IyacDmaAvvia(" in main and "IyacDmaFerma()" in main
    assert "IyacScriviDma(" in rapporto
    assert "IOCTL_IYAC_GET_IOMMU" in ct.sorgente("driver/ioctl.c")


def test_il_server_accetta_iommu_e_identita():
    pytest.importorskip("aiohttp", reason="lato server del bot: gira nella suite del bot su Linux, non nel lavoro Windows dell'AC")
    import copy

    from core import ac_rapporto_logic as R
    from core import ac_rischio_logic as K
    from tests.test_ac_rapporto import _abi2

    r = _abi2()
    r["segnali"] = []
    r["iommu"]["sorgenti"] = [{"sid": 256, "volte": 2, "dispositivo_presente": False}]
    r["identita"]["mac"] = [{"ven": 0x8086, "dev": 0x15B8, "usb": False, "sha256": "cd" * 32, "oui": 0x001B21, "locale": False}]
    letto = R.leggi_rapporto(r)
    assert letto.scartati == 0 and letto.mancanti == ()
    assert letto.dati["identita"]["mac"][0]["sha256"] == "cd" * 32
    forte = copy.deepcopy(r)
    forte["segnali"] = ["iommu_errore_cancellato_senza_whea"]
    assert K.valuta(R.leggi_rapporto(forte)).punteggio == K.SEGNALI["iommu_errore_cancellato_senza_whea"][0]
    for sezione in ("iommu", "identita"):
        senza = copy.deepcopy(r)
        del senza[sezione]
        assert sezione in R.leggi_rapporto(senza).mancanti
