"""
ac_driver/tests/test_ac_input_bios.py
=====================================
AC6 voce 4: schede madri modificate (K2Mobo, D187 §7.1). Eventi del PCR0 dal log TCG, modello della scheda da SMBIOS
tipo 2 e mouse PS/2 dagli ID hardware: analisi pura (`bios_analisi.c`) provata con gcc; il resto è controllo statico e
la sezione `bios_impronta` accettata dal server.
Funzioni coperte: SPEC D.18, D187 (FIRMWARE_SMM.md 7.1), AC6 voce 4.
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

ANALISI_C = ct.RADICE / "servizio" / "bios_analisi.c"
BIOS_C = ct.sorgente("servizio/bios.c")

PROVA = r'''
#include <stdio.h>
#include <string.h>
#include "%(analisi)s"

static unsigned char log[4096], out[8192];
static unsigned n;
static void u8(unsigned v) { log[n++] = (unsigned char)v; }
static void u16(unsigned v) { u8(v); u8(v >> 8); }
static void u32(unsigned v) { u16(v); u16(v >> 16); }
static void riempi(unsigned v, unsigned k) { while (k--) u8(v); }

/* Primo evento (vecchio formato) con Spec ID Event03: SHA-1 (20) e SHA-256 (32). */
static void spec(void)
{
    n = 0;
    u32(0); u32(3); riempi(0, 20); u32(16 + 4 + 4 + 4 + 8 + 1);
    memcpy(log + n, "Spec ID Event03", 16); n += 16;
    u32(0); u8(0); u8(2); u8(0); u8(2); u32(2); u16(0x0004); u16(20); u16(0x000B); u16(32); u8(0);
}
static void ev2(unsigned pcr, unsigned tipo, unsigned v, unsigned dati)
{
    u32(pcr); u32(tipo); u32(2); u16(0x0004); riempi(v, 20); u16(0x000B); riempi(v + 1, 32); u32(dati); riempi(0xEE, dati);
}
static void ev1(unsigned pcr, unsigned tipo, unsigned v, unsigned dati)
{
    u32(pcr); u32(tipo); riempi(v, 20); u32(dati); riempi(0xEE, dati);
}
static void stampa(const char *nome, unsigned len)
{
    IYAC_TCG_PCR0 r;
    int ok = IyacTcgPcr0(log, len, out, sizeof(out), &r);
    printf("%%s %%d %%u %%u %%u %%d %%u %%u\n", nome, ok, r.algoritmo, r.eventi, r.byte, r.troncato, r.byte ? out[4] : 0,
           r.byte ? out[0] : 0);
}

int main(void)
{
    unsigned char tab[256];
    unsigned m = 0;
    char prod[64], mod[64];
    unsigned short h1[] = { 'A','C','P','I','\\','P','N','P','0','F','1','3',0 };
    unsigned short h2[] = { '*','p','n','p','0','f','0','3',0 };
    unsigned short h3[] = { 'A','C','P','I','\\','V','E','N','_','P','N','P','&','D','E','V','_','0','F','1','3',0 };
    unsigned short h4[] = { 'H','I','D','\\','V','I','D','_','0','4','6','D',0 };
    unsigned short h5[] = { 'A','C','P','I','\\','P','N','P','0','3','0','3',0 };

    /* A: crypto agile, due eventi PCR0 (uno EV_NO_ACTION, scartato) e uno PCR7. Si prende SHA-256. */
    spec(); ev2(0, 8, 0x10, 5); ev2(0, 3, 0x20, 0); ev2(7, 0x80000001u, 0x30, 3); ev2(0, 0x80000008u, 0x40, 0);
    stampa("A", n);
    /* B: coda di zeri dopo l'ultimo evento: va bene. */
    riempi(0, 16); stampa("B", n);
    /* C: un evento che dice di essere più lungo del log: rotto, niente impronta. */
    spec(); ev2(0, 8, 0x10, 5); u32(0); u32(8); u32(2); u16(0x0004); riempi(1, 20); u16(0x000B); riempi(2, 32); u32(9999);
    stampa("C", n);
    /* D: algoritmo sconosciuto in un evento: rotto. */
    spec(); u32(0); u32(8); u32(1); u16(0x0012); riempi(1, 48); u32(0); stampa("D", n);
    /* E: vecchio formato solo SHA-1. */
    n = 0; ev1(0, 8, 0x50, 4); ev1(0, 3, 0x60, 0); ev1(4, 5, 0x70, 2); ev1(0, 1, 0x80, 0); stampa("E", n);
    /* F: troppo corto. */
    stampa("F", 10);
    /* G: uscita piena: troncato. */
    {
        IYAC_TCG_PCR0 r;
        spec(); ev2(0, 8, 0x10, 0); ev2(0, 8, 0x11, 0);
        int ok = IyacTcgPcr0(log, n, out, 40, &r);
        printf("G %%d %%u %%d\n", ok, r.eventi, r.troncato);
    }

    /* SMBIOS: tipo 0 poi tipo 2 con produttore e prodotto, poi fine. */
    tab[m++] = 0; tab[m++] = 4; tab[m++] = 0; tab[m++] = 0; memcpy(tab + m, "X\0\0", 3); m += 3;
    tab[m++] = 2; tab[m++] = 8; tab[m++] = 1; tab[m++] = 0; tab[m++] = 1; tab[m++] = 2; tab[m++] = 0; tab[m++] = 0;
    memcpy(tab + m, "Prova Srl \0Z1 Pro\0\0", 19); m += 19;
    tab[m++] = 127; tab[m++] = 4; tab[m++] = 2; tab[m++] = 0; tab[m++] = 0; tab[m++] = 0;
    printf("S %%d", IyacSmbiosScheda(tab, m, prod, mod));
    printf(" %%d %%d\n", strcmp(prod, "Prova Srl") == 0, strcmp(mod, "Z1 Pro") == 0);
    printf("T %%d %%d\n", IyacSmbiosScheda(tab, 12, prod, mod), IyacSmbiosScheda(tab, 3, prod, mod));
    printf("H %%d %%d %%d %%d %%d\n", IyacHwidMousePs2(h1), IyacHwidMousePs2(h2), IyacHwidMousePs2(h3), IyacHwidMousePs2(h4),
           IyacHwidMousePs2(h5));
    return 0;
}
''' % {"analisi": str(ANALISI_C)}


@pytest.fixture(scope="module")
def esito() -> dict[str, list[int]]:
    if cc.GCC is None:
        pytest.skip("gcc non installato")
    righe = cc.esegui_nativo(PROVA).split("\n")
    return {r.split()[0]: [int(x) for x in r.split()[1:]] for r in righe if r.strip()}


def test_crypto_agile_prende_solo_il_pcr0_con_sha256(esito):
    # ok, algoritmo, eventi, byte, troncato, primo byte dell'impronta, primo byte del tipo
    assert esito["A"] == [1, 0x0B, 2, 2 * 36, 0, 0x11, 8]
    assert esito["B"] == esito["A"]


def test_un_log_rotto_non_da_impronta(esito):
    assert esito["C"] == [0, 0, 0, 0, 0, 0, 0]
    assert esito["D"] == [0, 0, 0, 0, 0, 0, 0]
    assert esito["F"] == [0, 0, 0, 0, 0, 0, 0]


def test_vecchio_formato_sha1(esito):
    assert esito["E"] == [1, 0x04, 2, 2 * 24, 0, 0x50, 8]


def test_uscita_piena_e_troncata(esito):
    assert esito["G"] == [1, 1, 1]


def test_scheda_da_smbios_tipo_2(esito):
    assert esito["S"] == [1, 1, 1]
    assert esito["T"] == [0, 0]


def test_mouse_ps2_dagli_id_hardware(esito):
    assert esito["H"] == [1, 1, 1, 0, 0]


def test_il_contenuto_degli_eventi_non_si_copia():
    analisi = ANALISI_C.read_text(encoding="utf-8")
    assert analisi.count("memcpy(") == 1 and "memcpy(out + r->byte + 4, digest, dim)" in analisi
    assert "Tbsi_Get_TCG_Log" in BIOS_C and "SPDRP_HARDWAREID" in BIOS_C
    assert not re.search(r"Tbsip_Submit_Command|SetupDiSetDeviceRegistryProperty|RegSetValue", BIOS_C)


def test_agganci_minimi():
    rapporto = ct.sorgente("servizio/rapporto.c")
    assert "IyacScriviBiosImpronta(out, &global);" in rapporto
    progetto = (ct.RADICE / "servizio" / "iyac_servizio.vcxproj").read_text(encoding="utf-8")
    assert 'Include="bios.c"' in progetto and 'Include="bios_analisi.c"' in progetto and "tbs.lib" in progetto


def test_segnali_con_peso_e_testo():
    from core import ac_rischio_logic as K

    nomi = set(re.findall(r'segnali\[\(\*n\)\+\+\] = "([a-z0-9_]+)"', BIOS_C))
    nomi |= {"emulazione_usb_legacy_insolita_per_la_scheda", "bios_impronta_diversa_dalla_versione",
             "mouse_ps2_insolito_per_la_scheda", "sezione_mancante_bios_impronta"}
    assert "bios_log_tcg_non_valido" in nomi
    assert sorted(nomi - set(K.SEGNALI)) == []
    radice = ct.RADICE.parent / "locales"
    for lingua in ("it", "en-US", "de", "es-ES", "fr", "ja", "ko", "ru", "uk", "zh-CN"):
        testi = json.loads((radice / lingua / "testi.json").read_text(encoding="utf-8"))
        assert sorted(n for n in nomi if f"ac_segnale_{n}" not in testi) == [], lingua


def test_il_server_accetta_la_sezione_bios_impronta():
    pytest.importorskip("aiohttp", reason="lato server del bot: gira nella suite del bot su Linux, non nel lavoro Windows dell'AC")
    import copy

    from core import ac_confronti_logic as C
    from core import ac_rapporto_logic as R
    from tests.test_ac_rapporto import _abi2

    r = _abi2()
    letto = R.leggi_rapporto(r)
    assert letto.scartati == 0 and letto.mancanti == ()
    assert letto.dati["bios_impronta"]["scheda"]["prodotto"] == "Z1"
    tipi = {v.tipo for v in C.voci(letto.dati)}
    assert "ps2" in tipi
    senza = copy.deepcopy(r)
    del senza["bios_impronta"]
    assert "bios_impronta" in R.leggi_rapporto(senza).mancanti
