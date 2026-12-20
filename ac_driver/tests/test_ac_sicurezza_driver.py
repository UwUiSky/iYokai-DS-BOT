"""
ac_driver/tests/test_ac_sicurezza_driver.py
===========================================
Correzioni di sicurezza del driver dalla caccia SC4: dispositivo «senza driver» solo con la risposta certa
(SC4-4), lettura dei BAR solo dentro le risorse del dispositivo (SC4-3), cartelle di Windows solo sul volume
di sistema e senza le sottocartelle scrivibili dagli utenti, nessuno scarto tra processi diversi (W3).
Le funzioni vere dei sorgenti si compilano con lo stub del kernel e si provano su casi di esempio.
Funzioni coperte: SPEC D.18, D188, D189, D190.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import compilatori as cc  # noqa: E402
import contratto as ct  # noqa: E402

PCI = ct.sorgente("driver/pci.c")
SONDA = ct.sorgente("driver/sonda.c")

pytestmark = pytest.mark.skipif(cc.GCC is None or not cc.SU_LINUX, reason="serve gcc su Linux")


# ---- SC4-4: IyacPciHasDriver ----

def test_senza_driver_solo_con_la_risposta_certa_ogni_altro_errore_non_si_tocca():
    funzione = "BOOLEAN " + ct.corpo_funzione(PCI, "IyacPciHasDriver")
    programma = r'''
#include <stdio.h>
#include <string.h>
#include "iyac.h"
static NTSTATUS g_risposta;
void RtlZeroMemory(PVOID d, SIZE_T n) { memset(d, 0, n); }
NTSTATUS IoGetDeviceProperty(PDEVICE_OBJECT d, DEVICE_REGISTRY_PROPERTY p, ULONG n, PVOID b, ULONG *l)
{ (void)d; (void)p; (void)n; (void)b; *l = 0; return g_risposta; }
''' + funzione + r'''
#define CONTROLLA(c) do { if (!(c)) { printf("FALLITO riga %d: %s\n", __LINE__, #c); return 1; } } while (0)
int main(void)
{
    DEVICE_OBJECT pdo = { 0 };
    g_risposta = STATUS_OBJECT_NAME_NOT_FOUND;   CONTROLLA(!IyacPciHasDriver(&pdo));   /* l'unico «senza driver» */
    g_risposta = STATUS_SUCCESS;                 CONTROLLA(IyacPciHasDriver(&pdo));
    g_risposta = STATUS_BUFFER_TOO_SMALL;        CONTROLLA(IyacPciHasDriver(&pdo));
    g_risposta = STATUS_INVALID_DEVICE_REQUEST;  CONTROLLA(IyacPciHasDriver(&pdo));    /* dispositivo in rimozione */
    g_risposta = STATUS_INSUFFICIENT_RESOURCES;  CONTROLLA(IyacPciHasDriver(&pdo));
    g_risposta = STATUS_INVALID_PARAMETER;       CONTROLLA(IyacPciHasDriver(&pdo));
    g_risposta = STATUS_UNSUCCESSFUL;            CONTROLLA(IyacPciHasDriver(&pdo));
    puts("OK");
    return 0;
}
'''
    assert cc.esegui_driver(programma).strip().endswith("OK")


# ---- SC4-3: BAR letto solo dentro le risorse di QUEL dispositivo ----

PROVA_RISORSE = r'''
#include <stdio.h>
#include <string.h>
#include "iyac.h"
/* RtlCmDecodeMemIoResource come nel WDK: lunghezza dei descrittori di memoria, anche «large». */
ULONGLONG RtlCmDecodeMemIoResource(const CM_PARTIAL_RESOURCE_DESCRIPTOR *d, ULONGLONG *start)
{
    if (start) *start = (ULONGLONG)d->u.Generic.Start.QuadPart;
    if (d->Type == CmResourceTypeMemoryLarge) {
        if (d->Flags & CM_RESOURCE_MEMORY_LARGE_40) return (ULONGLONG)d->u.Memory40.Length40 << 8;
        if (d->Flags & CM_RESOURCE_MEMORY_LARGE_48) return (ULONGLONG)d->u.Memory48.Length48 << 16;
        if (d->Flags & CM_RESOURCE_MEMORY_LARGE_64) return (ULONGLONG)d->u.Memory64.Length64 << 32;
        return 0;
    }
    return d->u.Generic.Length;
}
void ExFreePoolWithTag(PVOID p, ULONG tag) { (void)tag; free(p); }
/* Liste finte: una sola lista completa con N descrittori, allocata della misura esatta (ASan vede ogni sforo). */
typedef struct { UCHAR tipo; USHORT flag; ULONGLONG inizio; ULONG lunghezza; } RIS;
static CM_RESOURCE_LIST *g_lista[2]; static ULONG g_byte[2]; static NTSTATUS g_esito[2];
static void lista(int quale, const RIS *r, ULONG n, ULONG taglio)
{
    ULONG byte = (ULONG)(offsetof(CM_RESOURCE_LIST, List) + offsetof(CM_FULL_RESOURCE_DESCRIPTOR, PartialResourceList.PartialDescriptors) + n * sizeof(CM_PARTIAL_RESOURCE_DESCRIPTOR));
    CM_RESOURCE_LIST *l = calloc(1, byte); ULONG i;
    l->Count = 1; l->List[0].PartialResourceList.Count = n;
    for (i = 0; i < n; i++) {
        CM_PARTIAL_RESOURCE_DESCRIPTOR *d = &l->List[0].PartialResourceList.PartialDescriptors[i];
        d->Type = r[i].tipo; d->Flags = r[i].flag; d->u.Generic.Start.QuadPart = (LONGLONG)r[i].inizio; d->u.Generic.Length = r[i].lunghezza;
    }
    if (taglio) { byte -= taglio; l = realloc(l, byte); }
    free(g_lista[quale]); g_lista[quale] = l; g_byte[quale] = byte; g_esito[quale] = STATUS_SUCCESS;
}
NTSTATUS IyacQueryResources(PDEVICE_OBJECT Pdo, DEVICE_REGISTRY_PROPERTY Property, CM_RESOURCE_LIST **List, ULONG *Bytes)
{
    int quale = (Property == DevicePropertyBootConfigurationTranslated) ? 1 : 0;
    CM_RESOURCE_LIST *copia;
    (void)Pdo; *List = NULL; *Bytes = 0;
    if (!NT_SUCCESS(g_esito[quale])) return g_esito[quale];
    copia = malloc(g_byte[quale]); memcpy(copia, g_lista[quale], g_byte[quale]);
    *List = copia; *Bytes = g_byte[quale];
    return STATUS_SUCCESS;
}
'''

PROVA_RISORSE_MAIN = r'''
#define CONTROLLA(c) do { if (!(c)) { printf("FALLITO riga %d: %s\n", __LINE__, #c); return 1; } } while (0)
int main(void)
{
    DEVICE_OBJECT pdo = { 0 }; ULONGLONG fisico = 0;
    RIS grezza[] = { { CmResourceTypePort, 0, 0xE000, 0x100 }, { CmResourceTypeMemory, 0, 0xF7000000ull, 0x1000 } };
    RIS tradotta[] = { { CmResourceTypePort, 0, 0xE000, 0x100 }, { CmResourceTypeMemory, 0, 0x1F7000000ull, 0x1000 } };
    lista(0, grezza, 2, 0); lista(1, tradotta, 2, 0);
    CONTROLLA(IyacBarPhysical(&pdo, 0xF7000000ull, &fisico) && fisico == 0x1F7000000ull);   /* si mappa il tradotto */
    CONTROLLA(IyacBarPhysical(&pdo, 0xF7000FF0ull, &fisico) && fisico == 0x1F7000FF0ull);   /* gli ultimi 16 byte */
    CONTROLLA(!IyacBarPhysical(&pdo, 0xF7000FF8ull, &fisico) && fisico == 0);              /* esce dalla risorsa */
    CONTROLLA(!IyacBarPhysical(&pdo, 0xFED40000ull, &fisico));                             /* il TPM: di un altro */
    CONTROLLA(!IyacBarPhysical(&pdo, 0xE000ull, &fisico));                                 /* porte: mai */
    CONTROLLA(!IyacBarPhysical(&pdo, 0xFFFFFFFFFFFFFFF8ull, &fisico));                     /* niente giri del contatore */
    /* il tradotto non corrisponde (tipo diverso nello stesso posto): nessuna lettura */
    { RIS t2[] = { { CmResourceTypeMemory, 0, 0xF7000000ull, 0x1000 }, { CmResourceTypePort, 0, 0xE000, 0x100 } }; lista(1, t2, 2, 0); }
    CONTROLLA(!IyacBarPhysical(&pdo, 0xF7000000ull, &fisico));
    /* tradotto più corto: nessuna lettura */
    { RIS t3[] = { { CmResourceTypePort, 0, 0xE000, 0x100 }, { CmResourceTypeMemory, 0, 0xF7000000ull, 0x8 } }; lista(1, t3, 2, 0); }
    CONTROLLA(!IyacBarPhysical(&pdo, 0xF7000000ull, &fisico));
    /* memoria «large» a 64 bit sopra i 4 GB */
    { RIS g4[] = { { CmResourceTypeMemoryLarge, CM_RESOURCE_MEMORY_LARGE_64, 0x4000000000ull, 1 } }; lista(0, g4, 1, 0); lista(1, g4, 1, 0); }
    CONTROLLA(IyacBarPhysical(&pdo, 0x4000001000ull, &fisico) && fisico == 0x4000001000ull);
    /* risorse nella finestra della piattaforma (APIC, TPM, HPET, flash): mai, anche se «sue» */
    { RIS p[] = { { CmResourceTypeMemory, 0, 0xFED40000ull, 0x5000 } }; lista(0, p, 1, 0); lista(1, p, 1, 0); }
    CONTROLLA(!IyacBarPhysical(&pdo, 0xFED40000ull, &fisico));
    /* lista dichiarata più lunga dei byte veri: nessuna lettura fuori (ASan) e nessun via libera */
    lista(0, grezza, 2, 8); lista(1, tradotta, 2, 0);
    CONTROLLA(!IyacBarPhysical(&pdo, 0xF7000000ull, &fisico));
    /* nessuna boot config o errore: nessuna lettura */
    lista(0, grezza, 2, 0); g_esito[0] = STATUS_OBJECT_NAME_NOT_FOUND;
    CONTROLLA(!IyacBarPhysical(&pdo, 0xF7000000ull, &fisico));
    lista(0, grezza, 2, 0); g_esito[1] = STATUS_INSUFFICIENT_RESOURCES;
    CONTROLLA(!IyacBarPhysical(&pdo, 0xF7000000ull, &fisico));
    /* sovrapposizione con le risorse di un altro dispositivo */
    lista(0, grezza, 2, 0);
    CONTROLLA(IyacCmOverlapsMemory(g_lista[0], g_byte[0], 0xF7000FF8ull, 16));
    CONTROLLA(IyacCmOverlapsMemory(g_lista[0], g_byte[0], 0xF6FFFFF8ull, 16));
    CONTROLLA(!IyacCmOverlapsMemory(g_lista[0], g_byte[0], 0xF7001000ull, 16));
    CONTROLLA(!IyacCmOverlapsMemory(g_lista[0], g_byte[0], 0xE000ull, 16));                /* le porte non contano */
    CONTROLLA(IyacCmOverlapsMemory(g_lista[0], g_byte[0] - 8, 0x10000000ull, 16));         /* lista rotta: «tocca» (non si legge) */
    puts("OK");
    return 0;
}
'''


def _macro_dei_sorgenti(*nomi: str) -> str:
    """Le righe #define dei sorgenti (pci.c, sonda.c) che servono alle funzioni estratte: i valori restano lì."""
    righe = [r for testo in (PCI, SONDA) for r in testo.splitlines()
             if any(re.match(rf"#define {n}\b", r) for n in nomi)]
    assert len(righe) == len(nomi), righe
    return "\n".join(righe) + "\n"


def _funzioni_risorse() -> str:
    return (_macro_dei_sorgenti("IYAC_CM_MAX_FULL", "IYAC_PLATFORM_WINDOW_START", "IYAC_PLATFORM_WINDOW_END", "IYAC_PROBE_BYTES")
            + "NTSTATUS " + ct.corpo_funzione(PCI, "IyacCmDescriptor") + "\n"
            + "BOOLEAN " + ct.corpo_funzione(PCI, "IyacCmOverlapsMemory") + "\n"
            + "static BOOLEAN " + ct.corpo_funzione(SONDA, "IyacInPlatformWindow") + "\n"
            + "static BOOLEAN " + ct.corpo_funzione(SONDA, "IyacBarPhysical") + "\n")


def test_il_bar_si_legge_solo_dentro_la_boot_config_del_dispositivo():
    programma = PROVA_RISORSE + _funzioni_risorse() + PROVA_RISORSE_MAIN
    assert cc.esegui_driver(programma, ["-fsanitize=address,undefined", "-fno-sanitize-recover=all"]).strip().endswith("OK")


def test_la_sonda_legge_solo_l_indirizzo_tradotto_e_segnala_il_bar_fuori_risorse():
    corpo = ct.corpo_funzione(SONDA, "IyacPciProbe")
    assert "IyacBarPhysical(pdo, base, &physical)" in corpo
    assert "IyacPciRangeUsedByOther(pdo, base, IYAC_PROBE_BYTES)" in corpo
    assert "IyacReadBarHead(physical," in corpo and "IyacReadBarHead(base" not in corpo
    assert corpo.index("IyacBarPhysical") < corpo.index("IyacReadBarHead")
    assert corpo.index("IyacPciRangeUsedByOther") < corpo.index("IyacReadBarHead")
    assert "IYAC_PROBE_BAR_OUT_OF_RESOURCES" in corpo
    assert "IYAC_PROBE_BAR_OUT_OF_RESOURCES" in ct.INTESTAZIONE.read_text(encoding="utf-8")


def test_le_risorse_degli_altri_si_controllano_e_nel_dubbio_non_si_legge():
    corpo = ct.corpo_funzione(PCI, "IyacPciRangeUsedByOther")
    assert "device == Self" in corpo                       # non sé stesso
    assert "IYAC_CFG_HEADER_TYPE_" in corpo                 # i bridge hanno le finestre del bus: si saltano
    assert "DevicePropertyBootConfiguration" in corpo and "IyacCmOverlapsMemory" in corpo
    assert "BOOLEAN used = TRUE;" in corpo                  # elenco non disponibile: «usato», non si legge
    query = ct.corpo_funzione(PCI, "IyacQueryResources")
    assert "IYAC_CM_MAX_BYTES" in query
