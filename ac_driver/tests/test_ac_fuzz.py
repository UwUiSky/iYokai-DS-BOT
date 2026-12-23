"""
ac_driver/tests/test_ac_fuzz.py
===============================
Dati a caso contro iYokai AC (#150). Tre prove: gli analizzatori puri del servizio (SMBIOS, log TCG, PCI, USB, torneo, …)
sotto ASan e UBSan; il VERO `ioctl.c` del driver con lo stub del kernel, tutte le combinazioni storte di codice, lunghezza e
intestazione; il fuzzer da lanciare in macchina virtuale (`strumenti/fuzz_ioctl.c`), qui solo compilato.
Le prime due vogliono ASan, che c'è solo su Linux: girano nel lavoro `test` di bot.yml (lì uno strumento che manca è un
errore, non un salto), non in quello di Windows.
La CI di notte dà più tempo con `IYOKAI_FUZZ_SECONDI`.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from ac_driver.tests import compilatori as cc

RADICE = Path(__file__).resolve().parent.parent
SECONDI = int(os.environ.get("IYOKAI_FUZZ_SECONDI", "8"))
CLANG = shutil.which("clang")
# Il sanitizer da solo occupa anche 2,6 GB su certe macchine: si limita ogni nostra richiesta di memoria, non il totale.
TETTI_MEMORIA = ("-malloc_limit_mb=64", "-rss_limit_mb=0")
SOLO_LINUX = pytest.mark.skipif(not cc.SU_LINUX, reason="ASan e il fuzzer girano su Linux (bot.yml)")


def _manca(cosa: str) -> None:
    """Sul PC di chi sviluppa la prova si salta; nella CI no, se no nessuno si accorge che non gira più."""
    if os.environ.get("CI"):
        pytest.fail(cosa)
    pytest.skip(cosa)

# Semi: intestazioni vere, così il fuzzer parte già dentro i formati.
SEMI = {
    "smbios": b"\x00" + bytes([0, 24, 0, 0, 1, 2, 0, 0, 3]) + bytes(15) + b"Ditta\x00V1\x0001/01/2026\x00\x00" + bytes([127, 4, 0, 0, 0, 0]),
    "tcg": b"\x04" + bytes([0, 0, 0, 0, 3, 0, 0, 0]) + bytes(20) + (33).to_bytes(4, "little") + b"Spec ID Event03\x00" + bytes(17),
    "usb": b"\x01" + bytes([9, 2, 34, 0, 1, 1, 0, 160, 50, 9, 4, 0, 0, 1, 3, 1, 2, 0, 9, 33, 17, 1, 0, 1, 34, 52, 0, 7, 5, 129, 3, 4, 0, 10]),
    "pci": b"\x02" + b"\x86\x80\x34\x12\x06\x00\x10\x00" + bytes(44) + b"\x40" + bytes(11) + b"\x10\x00\x02\x00" + bytes(188) + b"\x01\x00\x02\x00" * 960,
    "overlay": "\x03Medal\nprogramma Medal.exe\nimpostazioni Medal\nsezione *medal*\n{\"overlay\": {\"enabled\": true}}".encode(),
    "ram": b"\x08" + bytes([17, 34, 17, 0]) + bytes(8) + b"\x00\x40" + bytes(9) + bytes([1, 2, 0, 3]) + bytes(7) + b"Ditta\x00A1B2\x00DDR5\x00\x00" + bytes([127, 4, 0, 0, 0, 0]),
    "torneo": b"\x07iYokai-AC-TORNEO 1\nAZIONE apri\nTORNEO 12\nBUILD " + b"a" * 64 + b"\nSESSIONE " + b"b" * 64 + b"\nFIRMA " + b"c" * 128,
}


@pytest.fixture(scope="module")
def fuzzer(tmp_path_factory) -> Path:
    if CLANG is None:
        _manca("clang non installato")
    uscita = tmp_path_factory.mktemp("fuzz") / "fuzz"
    r = subprocess.run(
        [CLANG, "-g", "-O1", "-fsanitize=fuzzer,address,undefined", "-fno-sanitize-recover=all",
         str(RADICE / "tests" / "fuzz_analisi.c"), *map(str, sorted((RADICE / "servizio").glob("*_analisi.c"))), "-lm", "-o", str(uscita)],
        capture_output=True, text=True, check=False,
    )
    if "libclang_rt" in r.stderr:
        _manca("manca la libreria del fuzzer (apt install libclang-rt-18-dev)")
    assert r.returncode == 0, r.stderr[-3000:]
    return uscita


@SOLO_LINUX
def test_nessun_dato_storto_fa_leggere_fuori_dal_buffer(fuzzer, tmp_path):
    corpo = tmp_path / "corpo"
    corpo.mkdir()
    for nome, dati in SEMI.items():
        (corpo / nome).write_bytes(dati)
    r = subprocess.run(
        [str(fuzzer), f"-max_total_time={SECONDI}", "-max_len=6000", "-timeout=5", "-print_final_stats=1", *TETTI_MEMORIA, f"-artifact_prefix={tmp_path}/", str(corpo)],
        capture_output=True, text=True, check=False, timeout=SECONDI + 120,
    )
    assert r.returncode == 0, r.stderr[-4000:]
    giri = int(re.search(r"number_of_executed_units:\s*(\d+)", r.stderr).group(1))
    assert giri > 1_000  # se il fuzzer non gira davvero il test non vale niente


IOCTL = r'''
#include "iyac.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#undef WdfRequestComplete

/* Una richiesta finta con i buffer della misura ESATTA: ASan vede ogni byte letto o scritto in più. METHOD_BUFFERED: è uno solo. */
static struct { unsigned char *buf; size_t in, out, misura; NTSTATUS stato; size_t info; int finita, allocati, dallUtente; } R;
IYAC_GLOBALS g_Iyac;
static PEPROCESS CHI = (PEPROCESS)0x1000, APRE = (PEPROCESS)0x1000;

%(finti)s

#include "ioctl.c"

static const ULONG CODICI[] = {
    IOCTL_IYAC_GET_VERSION, IOCTL_IYAC_GET_SYSTEM_STATE, IOCTL_IYAC_ENUM_PCI, IOCTL_IYAC_GET_FIRMWARE, IOCTL_IYAC_ENUM_MODULES,
    IOCTL_IYAC_PROTECT_SELF, IOCTL_IYAC_GET_INTEGRITY, IOCTL_IYAC_GET_BOOTINFO, IOCTL_IYAC_GET_EVENTS, IOCTL_IYAC_PCI_EXT,
    IOCTL_IYAC_PCI_PROBE, IOCTL_IYAC_GET_SMM, IOCTL_IYAC_SMM_SAMPLE, IOCTL_IYAC_GET_IOMMU,
};
#define N_CODICI (sizeof(CODICI) / sizeof(CODICI[0]))

static unsigned long long seme = 0x9E3779B97F4A7C15ull;
static unsigned Caso(void) { seme ^= seme << 13; seme ^= seme >> 7; seme ^= seme << 17; return (unsigned)(seme >> 11); }
static int riuscite, rifiutate;

static void Manda(ULONG codice, const void *dentro, size_t in, size_t out)
{
    memset(&R, 0, sizeof(R));
    R.dallUtente = 1;
    R.in = in; R.out = out; R.misura = in > out ? in : out;
    R.buf = malloc(R.misura ? R.misura : 1);
    memset(R.buf, 0xEE, R.misura);      /* byte sporchi: se escono senza essere azzerati si vedono */
    if (in) memcpy(R.buf, dentro, in);
    IyacEvtIoDeviceControl(NULL, (WDFREQUEST)&R, out, in, codice);
    if (R.finita != 1) { printf("richiesta chiusa %%d volte, codice %%x\n", R.finita, codice); exit(1); }
    if (R.allocati != 0) { printf("memoria persa, codice %%x\n", codice); exit(1); }
    if (R.info > out) { printf("escono %%zu byte su %%zu, codice %%x\n", R.info, out, codice); exit(1); }
    if (!NT_SUCCESS(R.stato) && R.info != 0) { printf("errore con dati in uscita, codice %%x\n", codice); exit(1); }
    if (NT_SUCCESS(R.stato) && R.info) {
        IYAC_HEADER *h = (IYAC_HEADER *)R.buf;
        if (h->Size != R.info || h->Version != IYAC_ABI_VERSION) { printf("intestazione storta, codice %%x\n", codice); exit(1); }
    }
    if (NT_SUCCESS(R.stato)) riuscite++; else rifiutate++;
    free(R.buf);
}

int main(void)
{
    g_Iyac.Opener = APRE;
    static const size_t LUNGHI[] = {0, 1, 7, 8, 12, 15, 16, 17, 19, 20, 21, 23, 24, 25, 32, 64, 4095, 4096, 65536};
    unsigned char *dentro = malloc(65536);
    for (unsigned giro = 0; giro < 60000; giro++) {
        size_t in = LUNGHI[Caso() %% (sizeof(LUNGHI) / sizeof(LUNGHI[0]))], out = LUNGHI[Caso() %% (sizeof(LUNGHI) / sizeof(LUNGHI[0]))];
        if (Caso() %% 3) out = 200000 + Caso() %% 7;
        if (Caso() %% 3 == 0) in = 0;                /* metà delle richieste non vuole niente in ingresso */
        for (size_t i = 0; i < in && i < 64; i++) dentro[i] = (unsigned char)Caso();
        if (in > 64) memset(dentro + 64, (int)Caso(), in - 64);
        if (in >= 8 && Caso() %% 4) {            /* spesso l'intestazione è giusta, così si arriva più in fondo */
            ULONG h[2] = {(ULONG)in, IYAC_ABI_VERSION};
            memcpy(dentro, h, 8);
        }
        if (in >= 16 && Caso() %% 2) memset(dentro + 12, 0, in < 64 ? in - 12 : 52);
        ULONG codice = Caso() %% 8 ? CODICI[Caso() %% N_CODICI] : (ULONG)CTL_CODE(IYAC_DEVICE_TYPE, Caso() %% 0x1000, Caso() %% 4, Caso() %% 4);
        Manda(codice, dentro, in, out);
    }
    if (riuscite < 1000 || rifiutate < 1000) { printf("prova vuota: %%d riuscite, %%d rifiutate\n", riuscite, rifiutate); exit(1); }
    int prima = riuscite;
    CHI = (PEPROCESS)0x2000;                     /* un altro processo con lo stesso handle */
    for (unsigned i = 0; i < N_CODICI; i++) Manda(CODICI[i], dentro, 0, 300000);
    CHI = NULL;
    for (unsigned i = 0; i < N_CODICI; i++) Manda(CODICI[i], dentro, 0, 300000);
    if (riuscite != prima) { printf("un processo estraneo ha avuto risposta\n"); return 1; }
    free(dentro);
    printf("ok, %%d riuscite e %%d rifiutate\n", riuscite, rifiutate);
    return 0;
}
'''

FINTI = r'''
NTSTATUS WdfRequestRetrieveInputBuffer(WDFREQUEST r, size_t minimo, PVOID *b, size_t *l)
{ (void)r; (void)l; if (R.in < minimo || R.in == 0) return STATUS_BUFFER_TOO_SMALL; *b = R.buf; return STATUS_SUCCESS; }
NTSTATUS WdfRequestRetrieveOutputBuffer(WDFREQUEST r, size_t minimo, PVOID *b, size_t *l)
{ (void)r; (void)l; if (R.out < minimo || R.out == 0) return STATUS_BUFFER_TOO_SMALL; *b = R.buf; return STATUS_SUCCESS; }
void WdfRequestCompleteWithInformation(WDFREQUEST r, NTSTATUS s, ULONG_PTR i) { (void)r; R.stato = s; R.info = i; R.finita++; }
void WdfRequestComplete(WDFREQUEST r, NTSTATUS s) { (void)r; R.stato = s; R.finita++; }
int WdfRequestGetRequestorMode(WDFREQUEST r) { (void)r; return R.dallUtente ? UserMode : KernelMode; }
PIRP WdfRequestWdmGetIrp(WDFREQUEST r) { return (PIRP)r; }
PEPROCESS IoGetRequestorProcess(PIRP i) { (void)i; return CHI; }
void ExAcquireFastMutex(FAST_MUTEX *m) { (void)m; }
void ExReleaseFastMutex(FAST_MUTEX *m) { (void)m; }
PVOID ExAllocatePool2(ULONGLONG f, SIZE_T n, ULONG t) { (void)f; (void)t; R.allocati++; return calloc(1, n); }
void ExFreePoolWithTag(PVOID p, ULONG t) { (void)t; R.allocati--; free(p); }
void RtlZeroMemory(PVOID p, SIZE_T n) { memset(p, 0, n); }
void RtlCopyMemory(PVOID a, const void *b, SIZE_T n) { memcpy(a, b, n); }
ULONGLONG KeQueryInterruptTime(void) { return 12345; }
/* Le raccolte vere hanno i loro test: qui ognuna riempie TUTTA la sua struttura, così un buffer troppo corto si vede. */
#define PIENA(p) memset((p), 0xAB, sizeof(*(p)))
VOID IyacSystemStateCollect(IYAC_SYSTEM_STATE_OUT *o) { PIENA(o); }
NTSTATUS IyacPciCollect(ULONG s, IYAC_PCI_OUT *o) { (void)s; PIENA(o); return STATUS_SUCCESS; }
NTSTATUS IyacFirmwareCollect(IYAC_FIRMWARE_OUT *o) { PIENA(o); return STATUS_SUCCESS; }
NTSTATUS IyacModulesCollect(ULONG s, IYAC_MODULE_OUT *o) { (void)s; PIENA(o); return STATUS_SUCCESS; }
VOID IyacLogCollect(ULONG s, IYAC_EVENT_OUT *o) { (void)s; PIENA(o); }
NTSTATUS IyacProtectOpener(VOID) { return STATUS_SUCCESS; }
VOID IyacIntegrityCollect(IYAC_INTEGRITY_OUT *o) { PIENA(o); }
NTSTATUS IyacPciExtCollect(const IYAC_PCIEXT_IN *i, IYAC_PCIEXT_OUT *o) { (void)i; PIENA(o); return STATUS_SUCCESS; }
NTSTATUS IyacPciProbe(const IYAC_PROBE_IN *i, IYAC_PROBE_OUT *o) { (void)i; PIENA(o); return STATUS_SUCCESS; }
NTSTATUS IyacSmmCollect(IYAC_SMM_OUT *o) { PIENA(o); return STATUS_SUCCESS; }
NTSTATUS IyacSmmSample(const IYAC_SMM_SAMPLE_IN *i, IYAC_SMM_SAMPLE_OUT *o) { (void)i; PIENA(o); return STATUS_SUCCESS; }
NTSTATUS IyacIommuCollect(IYAC_IOMMU_OUT *o) { PIENA(o); return STATUS_SUCCESS; }
'''


@SOLO_LINUX
def test_ogni_ioctl_storto_viene_rifiutato_senza_toccare_altra_memoria():
    if cc.GCC is None:
        _manca("gcc non installato")
    assert "ok" in cc.esegui_driver(IOCTL % {"finti": FINTI}, extra=["-g", "-fsanitize=address,undefined", "-fno-sanitize-recover=all"])


@pytest.mark.skipif(cc.MINGW is None, reason="mingw non installato (apt install gcc-mingw-w64-x86-64)")
def test_il_fuzzer_per_la_macchina_virtuale_si_compila(tmp_path):
    r = subprocess.run(
        [cc.MINGW, "-Wall", "-Wextra", "-Werror", "-Wno-unknown-pragmas", "-D_WIN32_WINNT=0x0A00",
         str(RADICE / "strumenti" / "fuzz_ioctl.c"), "-o", str(tmp_path / "f.exe")],
        capture_output=True, text=True, check=False,
    )
    assert r.returncode == 0, r.stderr[-3000:]
