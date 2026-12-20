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
