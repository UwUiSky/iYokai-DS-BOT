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


# ---- W3: cartelle di Windows solo sul volume di sistema, nessuno scarto tra processi diversi ----

import test_ac_registro as tr  # noqa: E402

_IMG = r'''
    IMAGE_INFO info; UNICODE_STRING n; ULONG prima;
    memset(&info, 0, sizeof(info)); info.ImageSize = 100000;
#define IMG(pid, testo) do { n.Buffer = (PWSTR)(testo); n.Length = (USHORT)(wcslen_((const WCHAR *)(testo)) * 2); n.MaximumLength = n.Length; g_cbImg(&n, (HANDLE)(ULONG_PTR)(pid), &info); } while (0)
#define SALTATA(testo) do { ULONG s0 = g_Log->NextSeq; LONG k0 = g_Log->UserImagesSkipped; IMG(100, testo); CONTROLLA(g_Log->NextSeq == s0 && g_Log->UserImagesSkipped == k0 + 1); } while (0)
#define REGISTRATA(testo) do { ULONG s0 = g_Log->NextSeq; IMG(100, testo); CONTROLLA(g_Log->NextSeq == s0 + 1); } while (0)
'''


def test_sc4_dll_di_utente_fuori_dal_volume_di_sistema_si_registra():
    """La prova della caccia SC4 rovesciata: ora ogni caso entra nel registro."""
    out = tr._prova(_IMG + r'''
    IyacLogInit();
    CONTROLLA(g_Log->Flags & IYAC_LOG_SYSTEM_VOLUME);
    prima = g_Log->NextSeq;
    IMG(100, L"\\Device\\HarddiskVolume3\\Users\\pippo\\cheat0.dll");
    IMG(100, L"\\Device\\HarddiskVolume7\\Windows\\System32\\cheat1.dll");                  /* chiavetta USB */
    IMG(100, L"\\Device\\CdRom1\\Windows\\System32\\cheat2.dll");                           /* ISO montato senza admin */
    IMG(100, L"\\Device\\HarddiskVolume3\\Windows\\System32\\spool\\drivers\\color\\cheat3.dll"); /* scrivibile dagli utenti */
    IMG(100, L"\\Device\\Mup\\windows\\system32\\cheat4.dll");                              /* \\windows\system32 in rete */
    CONTROLLA(g_Log->NextSeq == prima + 5 && g_Log->UserImagesSkipped == 0);
    /* La stessa DLL caricata prima in un processo qualunque, poi nel gioco (pid 777): il gioco compare. */
    IMG(500, L"\\Device\\HarddiskVolume3\\Users\\pippo\\aim.dll");
    IMG(777, L"\\Device\\HarddiskVolume3\\Users\\pippo\\aim.dll");
    CONTROLLA(g_Log->NextSeq == prima + 7);
    ''')
    assert out.strip().endswith("OK")


def test_cartelle_di_windows_vere_e_trucchi_sui_nomi():
    out = tr._prova(_IMG + r'''
    IyacLogInit();
    SALTATA(L"\\Device\\HarddiskVolume3\\Windows\\System32\\kernel32.dll");
    SALTATA(L"\\Device\\HARDDISKVOLUME3\\WINDOWS\\SysWOW64\\ntdll.dll");
    SALTATA(L"\\Device\\HarddiskVolume3\\Windows\\WinSxS\\amd64_x\\comctl32.dll");
    SALTATA(L"\\SystemRoot\\System32\\ntdll.dll");                                    /* collegamento del kernel */
    SALTATA(L"\\Device\\HarddiskVolume3\\Windows\\System32\\taskschd.dll");           /* non è System32\Tasks\ */
    SALTATA(L"\\Device\\HarddiskVolume3\\Windows\\System32\\spoolss.dll");            /* non è System32\spool\ */
    /* sottocartelle scrivibili dagli utenti (lista unica in registro.c) */
    REGISTRATA(L"\\Device\\HarddiskVolume3\\Windows\\System32\\Tasks\\x.dll");
    REGISTRATA(L"\\Device\\HarddiskVolume3\\Windows\\Temp\\x.dll");
    REGISTRATA(L"\\Device\\HarddiskVolume3\\Windows\\Tracing\\x.dll");
    REGISTRATA(L"\\Device\\HarddiskVolume3\\Windows\\System32\\Microsoft\\Crypto\\RSA\\MachineKeys\\x.dll");
    REGISTRATA(L"\\SystemRoot\\System32\\spool\\drivers\\color\\x.dll");
    REGISTRATA(L"\\Device\\HarddiskVolume3\\Windows\\SysWOW64\\Tasks\\x.dll");
    REGISTRATA(L"\\Device\\HarddiskVolume3\\Windows\\System32\\com\\dmp\\x.dll");
    /* altri volumi e nomi che imitano */
    REGISTRATA(L"\\Device\\HarddiskVolume30\\Windows\\System32\\x.dll");
    REGISTRATA(L"\\Device\\HarddiskVolume3\\Windows.old\\System32\\x.dll");
    REGISTRATA(L"\\Device\\HarddiskVolume3\\Windowsx\\System32\\x.dll");
    REGISTRATA(L"\\??\\C:\\Windows\\System32\\x.dll");
    REGISTRATA(L"\\Device\\HarddiskVolume3\\Windows\\System32\\..\\..\\Users\\x.dll");
    REGISTRATA(L"\\Device\\HarddiskVolume3\\Windows\\System32\\.\\x.dll");
    REGISTRATA(L"\\Device\\HarddiskVolume3\\Windows\\System32\\Microsoft\\Crypto\\RSA\\MACHIN~1\\x.dll"); /* nome corto */
    REGISTRATA(L"\\Device\\HarddiskVolume3\\Windows\\System32\\x.dll:flusso");
    REGISTRATA(L"\\Device\\HarddiskVolume3\\Windows\\System32\\\\x.dll");
    REGISTRATA(L"\\Device\\HarddiskVolume3");
    REGISTRATA(L"\\Device\\HarddiskVolume3\\Windows");
    ''')
    assert out.strip().endswith("OK")


def test_senza_volume_di_sistema_ogni_immagine_su_un_volume_si_registra():
    out = tr._prova(_IMG + r'''
    g_linkRotti = 1;
    IyacLogInit();
    CONTROLLA(!(g_Log->Flags & IYAC_LOG_SYSTEM_VOLUME) && (g_Log->Flags & IYAC_LOG_ACTIVE));
    REGISTRATA(L"\\Device\\HarddiskVolume3\\Windows\\System32\\kernel32.dll");
    SALTATA(L"\\SystemRoot\\System32\\ntdll.dll");
    ''')
    assert out.strip().endswith("OK")


def test_systemroot_diretto_e_collegamenti_in_cerchio():
    out = tr._prova(_IMG + r'''
    g_link[0][1] = L"\\Device\\HarddiskVolume2\\WINNT";
    IyacLogInit();
    CONTROLLA(g_Log->Flags & IYAC_LOG_SYSTEM_VOLUME);
    SALTATA(L"\\Device\\HarddiskVolume2\\winnt\\system32\\kernel32.dll");
    REGISTRATA(L"\\Device\\HarddiskVolume2\\Windows\\System32\\kernel32.dll");
    REGISTRATA(L"\\Device\\HarddiskVolume3\\Windows\\System32\\kernel32.dll");
    IyacLogShutdown();
    g_link[0][1] = L"\\Device\\A\\Windows"; g_link[1][0] = L"\\Device\\A"; g_link[1][1] = L"\\Device\\A";
    IyacLogInit();
    CONTROLLA(!(g_Log->Flags & IYAC_LOG_SYSTEM_VOLUME));
    IyacLogShutdown();
    g_link[0][1] = L"\\Device\\BootDevice";                                            /* niente cartella: non vale */
    g_link[1][0] = L"\\Device\\BootDevice"; g_link[1][1] = L"\\Device\\HarddiskVolume3";
    IyacLogInit();
    CONTROLLA(!(g_Log->Flags & IYAC_LOG_SYSTEM_VOLUME));
    ''')
    assert out.strip().endswith("OK")


def test_stessa_dll_stesso_processo_una_volta_pid_riusato_di_nuovo():
    out = tr._prova(_IMG + r'''
    IyacLogInit();
    processo(777, 4, L"\\Device\\HarddiskVolume3\\Giochi\\gioco.exe");
    prima = g_Log->NextSeq;
    IMG(777, L"\\Device\\HarddiskVolume3\\Users\\pippo\\aim.dll");
    IMG(777, L"\\Device\\HarddiskVolume3\\Users\\pippo\\aim.dll");                    /* stesso processo: una volta */
    CONTROLLA(g_Log->NextSeq == prima + 1);
    g_cbProc(NULL, (HANDLE)(ULONG_PTR)777, NULL);                                    /* il processo esce */
    processo(777, 4, L"\\Device\\HarddiskVolume3\\Giochi\\gioco.exe");                /* il pid torna per un altro */
    prima = g_Log->NextSeq;
    IMG(777, L"\\Device\\HarddiskVolume3\\Users\\pippo\\aim.dll");
    CONTROLLA(g_Log->NextSeq == prima + 1);
    ''')
    assert out.strip().endswith("OK")


def test_la_lista_delle_cartelle_scrivibili_e_una_sola_e_commentata():
    registro = ct.sorgente("driver/registro.c")
    assert registro.count("g_UserWritableDirs[] = {") == 1
    lista = registro[registro.index("g_UserWritableDirs[] = {"):]
    lista = lista[:lista.index("};")]
    for cartella in ("system32\\\\spool\\\\", "system32\\\\tasks\\\\", "temp\\\\", "tracing\\\\",
                     "system32\\\\microsoft\\\\crypto\\\\rsa\\\\machinekeys\\\\"):
        assert f'L"{cartella}"' in lista, cartella
    assert lista.count("/*") >= 5                          # ogni gruppo dice perché c'è
    assert "BCryptGenRandom" in registro                    # impronta con un seme casuale
