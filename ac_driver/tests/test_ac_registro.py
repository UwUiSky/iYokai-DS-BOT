"""
ac_driver/tests/test_ac_registro.py
===================================
Voce 2 di AC1 (D188): registro dall'avvio nel driver (processi, immagini, moduli già presenti) in un buffer
circolare con tetto, letto dal servizio e portato nel rapporto con i nomi utente nascosti.
La logica pura del driver (anello, filtri, percorsi) gira davvero: `registro.c` si compila con lo stub del
kernel in un piccolo programma. Il resto è controllo statico dei sorgenti.
Funzioni coperte: SPEC D.18, D188.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import compilatori as cc  # noqa: E402
import contratto as ct  # noqa: E402

REGISTRO = ct.sorgente("driver/registro.c")
SERVIZIO_EVENTI = ct.sorgente("servizio/eventi.c")
NUMERI = ct.macro(ct.INTESTAZIONE.read_text(encoding="utf-8"))

PROVA_REGISTRO = r'''
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <signal.h>
#include <unistd.h>
#include <sys/mman.h>
#include "iyac.h"

/* ---- finti del kernel ---- */
static ULONGLONG g_tempo = 1000;
static PCREATE_PROCESS_NOTIFY_ROUTINE_EX g_cbProc;
static PLOAD_IMAGE_NOTIFY_ROUTINE_EX g_cbImg;
static int g_rimossoProc, g_rimossoImg, g_liberati;
static int g_moduliFinti = 3;
/*
 * Modello dell'IRQL (come Driver Verifier, «IRQL checking»): a DISPATCH_LEVEL la memoria paginata può
 * essere fuori. Le allocazioni POOL_FLAG_PAGED stanno in pagine proprie; finché un blocco a spin è preso
 * sono senza accesso, e chi le tocca fa scattare SIGSEGV, che qui diventa «FALLITO» (sul PC vero: bugcheck 0xA).
 */
static KIRQL g_irql = PASSIVE_LEVEL;
#define PAGINATE_MAX 16
static struct { void *p; size_t n; } g_paginate[PAGINATE_MAX];
static void paginate_protezione(int prot) { int k; for (k = 0; k < PAGINATE_MAX; k++) if (g_paginate[k].p) mprotect(g_paginate[k].p, g_paginate[k].n, prot); }
static void segv(int sig) { static const char m[] = "FALLITO memoria paginata toccata a DISPATCH_LEVEL\n"; (void)sig; if (write(1, m, sizeof(m) - 1) < 0) {} _exit(3); }
PVOID ExAllocatePool2(ULONGLONG f, SIZE_T s, ULONG tag)
{
    int k; size_t n; void *p;
    (void)tag;
    if (f != POOL_FLAG_PAGED) return calloc(1, s);
    if (g_irql > APC_LEVEL) { puts("FALLITO pool paginato chiesto a DISPATCH_LEVEL"); exit(3); }
    signal(SIGSEGV, segv);
    n = (s + 4095) & ~(size_t)4095;
    p = mmap(NULL, n, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    for (k = 0; k < PAGINATE_MAX; k++) if (!g_paginate[k].p) { g_paginate[k].p = p; g_paginate[k].n = n; return p; }
    puts("FALLITO troppe allocazioni paginate nel finto"); exit(3);
}
void ExFreePoolWithTag(PVOID p, ULONG tag)
{
    int k; (void)tag; g_liberati++;
    for (k = 0; k < PAGINATE_MAX; k++) if (g_paginate[k].p == p) { munmap(p, g_paginate[k].n); g_paginate[k].p = NULL; return; }
    free(p);
}
void RtlZeroMemory(PVOID d, SIZE_T n) { memset(d, 0, n); }
void RtlCopyMemory(PVOID d, const void *s, SIZE_T n) { memcpy(d, s, n); }
KIRQL KeGetCurrentIrql(void) { return g_irql; }
void KeInitializeSpinLock(KSPIN_LOCK *l) { *l = 0; }
void KeAcquireSpinLock(KSPIN_LOCK *l, KIRQL *i)
{
    if (*l) { puts("FALLITO blocco gia' preso"); exit(3); }
    if (g_irql > DISPATCH_LEVEL) { puts("FALLITO blocco a spin sopra DISPATCH_LEVEL"); exit(3); }
    *l = 1; *i = g_irql; g_irql = DISPATCH_LEVEL;
    paginate_protezione(PROT_NONE);
}
void KeReleaseSpinLock(KSPIN_LOCK *l, KIRQL i)
{
    if (!*l || g_irql != DISPATCH_LEVEL) { puts("FALLITO rilascio senza blocco"); exit(3); }
    *l = 0; g_irql = i;
    if (g_irql <= APC_LEVEL) paginate_protezione(PROT_READ | PROT_WRITE);
}
static int g_mutex;
void ExInitializeFastMutex(FAST_MUTEX *m) { m->x = 0; }
void ExAcquireFastMutex(FAST_MUTEX *m) { if (m->x || g_irql > APC_LEVEL) { puts("FALLITO mutex"); exit(3); } m->x = 1; g_mutex = g_irql; g_irql = APC_LEVEL; }
void ExReleaseFastMutex(FAST_MUTEX *m) { if (!m->x || g_irql != APC_LEVEL) { puts("FALLITO rilascio mutex"); exit(3); } m->x = 0; g_irql = (KIRQL)g_mutex; }
ULONGLONG KeQueryInterruptTime(void) { return g_tempo += 10000; }
/* Collegamenti simbolici finti: \SystemRoot -> \Device\BootDevice\Windows -> \Device\HarddiskVolume3\Windows. */
static const WCHAR *g_link[4][2] = { { L"\\SystemRoot", L"\\Device\\BootDevice\\Windows" }, { L"\\Device\\BootDevice", L"\\Device\\HarddiskVolume3" } };
static int g_linkRotti;
static int uguali_(const UNICODE_STRING *a, const WCHAR *b) { USHORT i; for (i = 0; i < a->Length / 2; i++) if (a->Buffer[i] != b[i]) return 0; return b[a->Length / 2] == 0; }
NTSTATUS ZwOpenSymbolicLinkObject(HANDLE *h, ACCESS_MASK a, POBJECT_ATTRIBUTES o)
{
    int k; (void)a;
    *h = NULL;
    if (g_linkRotti) return STATUS_ACCESS_DENIED;
    if (!(o->Attributes & OBJ_KERNEL_HANDLE)) { puts("FALLITO handle non del kernel"); exit(3); }
    for (k = 0; k < 4; k++) if (g_link[k][0] && uguali_(o->ObjectName, g_link[k][0])) { *h = (HANDLE)(ULONG_PTR)(k + 1); return STATUS_SUCCESS; }
    return STATUS_OBJECT_TYPE_MISMATCH;     /* \Device\HarddiskVolumeN è un device, non un collegamento */
}
NTSTATUS ZwQuerySymbolicLinkObject(HANDLE h, PUNICODE_STRING t, ULONG *n)
{
    const WCHAR *d = g_link[(ULONG_PTR)h - 1][1]; size_t c = wcslen_(d);
    (void)n;
    if (c * 2 > t->MaximumLength) return STATUS_BUFFER_TOO_SMALL;
    memcpy(t->Buffer, d, c * 2); t->Length = (USHORT)(c * 2);
    return STATUS_SUCCESS;
}
NTSTATUS ZwClose(HANDLE h) { (void)h; return STATUS_SUCCESS; }
NTSTATUS BCryptGenRandom(BCRYPT_ALG_HANDLE a, PUCHAR b, ULONG n, ULONG f) { (void)a; if (f != BCRYPT_USE_SYSTEM_PREFERRED_RNG) { puts("FALLITO rng"); exit(3); } memset(b, 0x5A, n); return STATUS_SUCCESS; }
long InterlockedIncrement(volatile LONG *p) { return ++*p; }
long InterlockedExchange(volatile LONG *p, LONG v) { LONG o = *p; *p = v; return o; }
long InterlockedCompareExchange(volatile LONG *p, LONG e, LONG c) { (void)e; (void)c; return *p; }
NTSTATUS PsSetCreateProcessNotifyRoutineEx(PCREATE_PROCESS_NOTIFY_ROUTINE_EX r, BOOLEAN rimuovi) { if (rimuovi) { g_rimossoProc++; g_cbProc = NULL; } else g_cbProc = r; return STATUS_SUCCESS; }
NTSTATUS PsSetLoadImageNotifyRoutineEx(PLOAD_IMAGE_NOTIFY_ROUTINE_EX r, ULONG_PTR f) { if (f != 1) { puts("FALLITO flags immagini"); exit(3); } g_cbImg = r; return STATUS_SUCCESS; }
NTSTATUS PsRemoveLoadImageNotifyRoutine(PLOAD_IMAGE_NOTIFY_ROUTINE_EX r) { (void)r; g_rimossoImg++; g_cbImg = NULL; return STATUS_SUCCESS; }
NTSTATUS IyacQueryModules(AUX_MODULE_EXTENDED_INFO **m, ULONG *n)
{
    int i;
    AUX_MODULE_EXTENDED_INFO *v = calloc(g_moduliFinti, sizeof(*v));
    for (i = 0; i < g_moduliFinti; i++) { v[i].ImageSize = 4096 * (i + 1); snprintf((char *)v[i].FullPathName, 256, "\\SystemRoot\\system32\\drivers\\mod%d.sys", i); }
    *m = v; *n = g_moduliFinti; return STATUS_SUCCESS;
}

#include "registro.c"

#define CONTROLLA(c) do { if (!(c)) { printf("FALLITO riga %d: %s\n", __LINE__, #c); return 1; } } while (0)

static void processo(ULONG pid, ULONG padre, const WCHAR *percorso)
{
    UNICODE_STRING nome; PS_CREATE_NOTIFY_INFO info;
    memset(&info, 0, sizeof(info));
    info.ParentProcessId = (HANDLE)(ULONG_PTR)padre;
    info.CreationStatus = 0x1234;
    if (percorso) { nome.Buffer = (PWSTR)percorso; nome.Length = (USHORT)(wcslen_((const WCHAR *)percorso) * 2); nome.MaximumLength = nome.Length; info.ImageFileName = &nome; }
    g_cbProc(NULL, (HANDLE)(ULONG_PTR)pid, &info);
    if (info.CreationStatus != 0x1234) { puts("FALLITO: la callback ha toccato CreationStatus"); exit(3); }
}
'''


def _prova(corpo: str, moduli: int = 3) -> str:
    programma = PROVA_REGISTRO.replace("static int g_moduliFinti = 3;", f"static int g_moduliFinti = {moduli};")
    # wcslen a 16 bit (con -fshort-wchar la libreria non va bene)
    programma = programma.replace('#include "iyac.h"', '#include "iyac.h"\nstatic size_t wcslen_(const WCHAR *s) { size_t n = 0; while (s[n]) n++; return n; }', 1)
    return cc.esegui_driver(programma + "\nint main(void)\n{\n" + corpo + "\n    puts(\"OK\");\n    return 0;\n}\n")


pytestmark = pytest.mark.skipif(cc.GCC is None or not cc.SU_LINUX, reason="serve gcc su Linux")


def test_all_avvio_registra_i_moduli_gia_caricati_e_attiva_le_due_callback():
    out = _prova(r'''
    IYAC_EVENT_OUT *o = calloc(1, sizeof(*o));
    IyacLogInit();
    CONTROLLA(g_Log != NULL && g_cbProc != NULL && g_cbImg != NULL);
    IyacLogCollect(0, o);
    CONTROLLA(o->Flags == (IYAC_LOG_ACTIVE | IYAC_LOG_PROCESS_NOTIFY | IYAC_LOG_IMAGE_NOTIFY | IYAC_LOG_MODULES_DONE | IYAC_LOG_SYSTEM_VOLUME));
    CONTROLLA(o->NextSeq == 3 && o->Count == 3 && o->Dropped == 0);
    CONTROLLA(o->Records[0].Seq == 0 && o->Records[2].Seq == 2);
    CONTROLLA(o->Records[1].Kind == IYAC_EVENT_MODULE_AT_START && (o->Records[1].Flags & IYAC_EVENT_KERNEL_IMAGE));
    CONTROLLA(o->Records[1].ImageSize == 8192);
    CONTROLLA(o->Records[0].Path[0] == L'\\' && o->Records[0].Path[IYAC_EVENT_PATH_CHARS - 1] == 0);
    CONTROLLA(o->Records[2].Time100ns.Low > o->Records[0].Time100ns.Low);
    ''')
    assert out.strip().endswith("OK")


def test_processo_creato_e_chiuso_senza_toccare_l_esito_della_creazione():
    out = _prova(r'''
    IYAC_EVENT_OUT *o = calloc(1, sizeof(*o));
    IyacLogInit();
    processo(4242, 1000, L"\\Device\\HarddiskVolume3\\Giochi\\gioco.exe");
    processo(77, 4, NULL);
    g_cbProc(NULL, (HANDLE)(ULONG_PTR)4242, NULL);
    IyacLogCollect(3, o);
    CONTROLLA(o->Count == 3);
    CONTROLLA(o->Records[0].Kind == IYAC_EVENT_PROCESS_CREATE && o->Records[0].Pid == 4242 && o->Records[0].ParentPid == 1000);
    CONTROLLA(o->Records[0].Path[1] == L'D' && !(o->Records[0].Flags & IYAC_EVENT_PATH_MISSING));
    CONTROLLA(o->Records[1].Pid == 77 && (o->Records[1].Flags & IYAC_EVENT_PATH_MISSING));
    CONTROLLA(o->Records[2].Kind == IYAC_EVENT_PROCESS_EXIT && o->Records[2].Pid == 4242);
    ''')
    assert out.strip().endswith("OK")


def test_percorso_lungo_si_tronca_e_resta_terminato():
    out = _prova(r'''
    IYAC_EVENT_OUT *o = calloc(1, sizeof(*o));
    WCHAR lungo[400]; int i;
    for (i = 0; i < 399; i++) lungo[i] = L'a'; lungo[399] = 0;
    IyacLogInit();
    processo(5, 4, lungo);
    IyacLogCollect(3, o);
    CONTROLLA(o->Count == 1 && (o->Records[0].Flags & IYAC_EVENT_PATH_TRUNCATED));
    CONTROLLA(o->Records[0].Path[IYAC_EVENT_PATH_CHARS - 1] == 0 && o->Records[0].Path[IYAC_EVENT_PATH_CHARS - 2] == L'a');
    ''')
    assert out.strip().endswith("OK")


def test_anello_i_primi_eventi_restano_e_il_buffer_non_supera_il_tetto():
    out = _prova(r'''
    IYAC_EVENT_OUT *o = calloc(1, sizeof(*o));
    ULONG i, atteso = 0, visti = 0, saltati = 0, ultimo = 0;
    IyacLogInit();                                   /* 3 moduli: Seq 0..2 */
    for (i = 3; i < IYAC_EVENT_MAX + 500; i++) processo(i, 4, L"\\Device\\HarddiskVolume3\\a.exe");
    IyacLogCollect(0, o);
    CONTROLLA(o->NextSeq == IYAC_EVENT_MAX + 500);
    CONTROLLA(o->Dropped == 500);
    /* si legge tutto a pagine: i primi 1024 senza buchi, poi un salto, poi senza buchi fino all'ultimo */
    atteso = 0;
    for (;;) {
        IyacLogCollect(atteso, o);
        if (o->Count == 0) break;
        for (i = 0; i < o->Count; i++) {
            if (o->Records[i].Seq != atteso) { saltati += o->Records[i].Seq - atteso; }
            CONTROLLA(visti == 0 || o->Records[i].Seq > ultimo);
            ultimo = o->Records[i].Seq; atteso = ultimo + 1; visti++;
        }
    }
    CONTROLLA(visti == IYAC_EVENT_MAX);                       /* mai più del tetto */
    CONTROLLA(saltati == 500);                                /* il salto è esattamente ciò che è stato sovrascritto */
    CONTROLLA(ultimo == IYAC_EVENT_MAX + 500 - 1);
    IyacLogCollect(0, o);
    CONTROLLA(o->Records[0].Seq == 0);                       /* il primo evento dall'avvio c'è ancora */
    IyacLogCollect(IYAC_EVENT_HEAD, o);                       /* partendo dal tratto perso si riparte dal più vecchio rimasto */
    CONTROLLA(o->Records[0].Seq == IYAC_EVENT_MAX + 500 - IYAC_EVENT_RING);
    IyacLogCollect(o->NextSeq, o);
    CONTROLLA(o->Count == 0);
    IyacLogCollect(0xFFFFFFFFu, o);
    CONTROLLA(o->Count == 0);
    ''')
    assert out.strip().endswith("OK")


def test_immagini_i_driver_sempre_le_dll_di_windows_mai_le_altre_una_volta():
    out = _prova(r'''
    IYAC_EVENT_OUT *o = calloc(1, sizeof(*o));
    IMAGE_INFO info; UNICODE_STRING n; ULONG prima;
    memset(&info, 0, sizeof(info)); info.ImageSize = 100000;
#define IMG(pid, testo) do { n.Buffer = (PWSTR)(testo); n.Length = (USHORT)(wcslen_((const WCHAR *)(testo)) * 2); n.MaximumLength = n.Length; g_cbImg(&n, (HANDLE)(ULONG_PTR)(pid), &info); } while (0)
    IyacLogInit();
    prima = g_Log->NextSeq;
    IMG(100, L"\\Device\\HarddiskVolume3\\Windows\\System32\\kernel32.dll");      /* Windows: contata, non registrata */
    IMG(100, L"\\Device\\HarddiskVolume3\\WINDOWS\\SysWOW64\\ntdll.dll");          /* maiuscole */
    CONTROLLA(g_Log->NextSeq == prima && g_Log->UserImagesSkipped == 2);
    IMG(100, L"\\Device\\HarddiskVolume3\\Giochi\\strano.dll");                    /* di terzi: la prima volta sì */
    CONTROLLA(g_Log->NextSeq == prima + 1);
    IMG(100, L"\\Device\\HarddiskVolume3\\GIOCHI\\Strano.dll");                    /* stesso percorso (maiuscole diverse), stesso processo: no */
    CONTROLLA(g_Log->NextSeq == prima + 1 && g_Log->UserImagesSkipped == 3);
    IMG(200, L"\\Device\\HarddiskVolume3\\Giochi\\strano.dll");                    /* altro processo: si registra di nuovo (W3) */
    CONTROLLA(g_Log->NextSeq == prima + 2);
    IMG(200, L"\\Device\\HarddiskVolume3\\Giochi\\altro.dll");
    CONTROLLA(g_Log->NextSeq == prima + 3);
    info.SystemModeImage = 1;                                                       /* driver: sempre, anche in cartelle di Windows */
    IMG(0, L"\\Device\\HarddiskVolume3\\Windows\\System32\\drivers\\x.sys");
    IMG(0, L"\\Device\\HarddiskVolume3\\Windows\\System32\\drivers\\x.sys");
    CONTROLLA(g_Log->NextSeq == prima + 5);
    IyacLogCollect(prima + 4, o);
    CONTROLLA(o->Count == 1 && o->Records[0].Kind == IYAC_EVENT_IMAGE_LOAD && (o->Records[0].Flags & IYAC_EVENT_KERNEL_IMAGE));
    CONTROLLA(o->UserImagesSkipped == 3);
    ''')
    assert out.strip().endswith("OK")


def test_dopo_lo_scaricamento_le_callback_non_scrivono_piu_e_la_lettura_e_sicura():
    out = _prova(r'''
    IYAC_EVENT_OUT *o = calloc(1, sizeof(*o));
    PCREATE_PROCESS_NOTIFY_ROUTINE_EX vecchia;
    IyacLogInit();
    vecchia = g_cbProc;
    IyacLogShutdown();
    CONTROLLA(g_Log == NULL && g_rimossoProc == 1 && g_rimossoImg == 1 && g_liberati >= 1);
    IyacLogCollect(0, o);
    CONTROLLA(o->Count == 0 && o->NextSeq == 0 && o->Flags == 0);
    g_cbProc = vecchia;
    g_cbProc(NULL, (HANDLE)(ULONG_PTR)1, NULL);       /* una callback in ritardo non deve rompere nulla */
    IyacLogShutdown();                                   /* e scaricare due volte è innocuo */
    ''')
    assert out.strip().endswith("OK")


def test_il_modello_dell_irql_ferma_chi_tocca_memoria_paginata_sotto_lo_spinlock():
    """Il finto deve davvero accorgersene: se no il test di GET_EVENTS qui sotto non prova nulla."""
    with pytest.raises(AssertionError, match="memoria paginata toccata a DISPATCH_LEVEL"):
        _prova(r'''
    KSPIN_LOCK l; KIRQL q; ULONG *p = ExAllocatePool2(POOL_FLAG_PAGED, 64, 0);
    KeInitializeSpinLock(&l);
    KeAcquireSpinLock(&l, &q);
    p[0] = 1;
    KeReleaseSpinLock(&l, q);
    ''')


def test_get_events_in_memoria_paginata_nessuna_scrittura_sotto_lo_spinlock():
    """SC4-1: il buffer di lavoro dell'IOCTL è paginato. IyacLogCollect non lo tocca mai tenendo il blocco a spin."""
    out = _prova(r'''
    IYAC_EVENT_OUT *o = ExAllocatePool2(POOL_FLAG_PAGED, sizeof(IYAC_EVENT_OUT), 0);
    ULONG i;
    IyacLogInit();
    for (i = 0; i < 20; i++) processo(1000 + i, 4, L"\\Device\\HarddiskVolume3\\Giochi\\gioco.exe");
    IyacLogCollect(0, o);
    CONTROLLA(KeGetCurrentIrql() == PASSIVE_LEVEL);
    CONTROLLA(o->NextSeq == 23 && o->Count == IYAC_EVENT_PER_PAGE && o->Records[0].Seq == 0);
    CONTROLLA(o->Flags == (IYAC_LOG_ACTIVE | IYAC_LOG_PROCESS_NOTIFY | IYAC_LOG_IMAGE_NOTIFY | IYAC_LOG_MODULES_DONE | IYAC_LOG_SYSTEM_VOLUME));
    IyacLogCollect(8, o);
    CONTROLLA(o->Count == IYAC_EVENT_PER_PAGE && o->Records[0].Seq == 8 && o->Records[0].Pid == 1005);
    IyacLogCollect(20, o);
    CONTROLLA(o->Count == 3 && o->Records[2].Seq == 22);
    ExFreePoolWithTag(o, 0);
    ''')
    assert out.strip().endswith("OK")


def test_nessuna_scrittura_dell_uscita_dentro_il_blocco_a_spin():
    corpo = ct.corpo_funzione(REGISTRO, "IyacLogCollect")
    dentro = corpo[corpo.index("KeAcquireSpinLock"):corpo.index("KeReleaseSpinLock")]
    assert "Out->" not in dentro and "Out)" not in dentro
    assert "ExAcquireFastMutex(&log->CollectLock)" in corpo


def test_senza_memoria_il_driver_parte_senza_registro():
    out = _prova(r'''
    IYAC_EVENT_OUT *o = calloc(1, sizeof(*o));
    IyacLogCollect(0, o);                  /* mai inizializzato */
    CONTROLLA(o->Count == 0 && o->Flags == 0);
    ''')
    assert out.strip().endswith("OK")


def test_il_servizio_nasconde_il_nome_utente_nei_percorsi():
    """La funzione vera di `servizio/eventi.c` si compila da sola e si prova su percorsi di esempio."""
    funzione = ct.corpo_funzione(SERVIZIO_EVENTI, "IyacRedigiPercorso")
    programma = r'''
#include <stdio.h>
#include <stdint.h>
#include <string.h>
typedef uint16_t WCHAR; typedef int BOOL;
#define TRUE 1
#define FALSE 0
static int _wcsnicmp(const WCHAR *a, const WCHAR *b, size_t n)
{
    size_t i;
    for (i = 0; i < n; i++) {
        int x = a[i], y = b[i];
        if (x >= 'A' && x <= 'Z') x += 32;
        if (y >= 'A' && y <= 'Z') y += 32;
        if (x != y) return x < y ? -1 : 1;
        if (x == 0) return 0;
    }
    return 0;
}
''' + funzione + r'''
static void prova(const char *ingresso, const char *atteso, size_t dim)
{
    WCHAR in[300], out[300]; size_t i; char testo[300];
    for (i = 0; ingresso[i]; i++) in[i] = (WCHAR)ingresso[i];
    in[i] = 0;
    for (i = 0; i < 300; i++) out[i] = 0xAAAA;
    IyacRedigiPercorso(in, out, dim);
    for (i = 0; out[i] && i < 299; i++) testo[i] = (char)out[i];
    testo[i] = 0;
    if (strcmp(testo, atteso) != 0 || out[strlen(atteso)] != 0) { printf("FALLITO: '%s' -> '%s' (atteso '%s')\n", ingresso, testo, atteso); exit(3); }
}
int main(void)
{
    prova("\\Device\\HarddiskVolume3\\Users\\Mario\\AppData\\x.exe", "\\Device\\HarddiskVolume3\\Users\\*\\AppData\\x.exe", 300);
    prova("\\Device\\HarddiskVolume3\\USERS\\anna rossi\\Desktop\\a.exe", "\\Device\\HarddiskVolume3\\USERS\\*\\Desktop\\a.exe", 300);
    prova("\\Device\\HarddiskVolume3\\Giochi\\a.exe", "\\Device\\HarddiskVolume3\\Giochi\\a.exe", 300);
    prova("\\Users\\Mario", "\\Users\\*", 300);
    prova("\\Users\\", "\\Users\\*", 300);
    prova("\\Device\\X\\Users\\a\\Users\\b\\f", "\\Device\\X\\Users\\*\\Users\\*\\f", 300);
    prova("\\Device\\HarddiskVolume3\\Users\\Mario\\AppData\\x.exe", "\\Device\\Harddis", 16);  /* buffer piccolo: tagliato e terminato */
    prova("abc", "", 1);
    puts("OK");
    return 0;
}
'''
    programma = programma.replace("#include <string.h>\ntypedef", "#include <string.h>\n#include <stdlib.h>\ntypedef", 1)
    assert cc.esegui_nativo(programma).strip().endswith("OK")


# ---- controlli statici ----

def test_il_registro_osserva_soltanto():
    codice = ct.senza_commenti(REGISTRO)
    for vietato in ("CreationStatus", "ZwTerminateProcess", "PsSuspendProcess", "ObRegisterCallbacks", "KeStackAttachProcess"):
        assert vietato not in codice
    assert REGISTRO.count("PsSetCreateProcessNotifyRoutineEx(") == 2   # registra e rimuove
    assert "PsRemoveLoadImageNotifyRoutine(IyacImageNotify)" in REGISTRO


def test_i_dati_del_registro_sono_in_pool_non_paginato_con_tetto_fisso():
    assert "POOL_FLAG_NON_PAGED, sizeof(IYAC_LOG)" in REGISTRO
    assert NUMERI["IYAC_EVENT_MAX"] == NUMERI["IYAC_EVENT_HEAD"] + NUMERI["IYAC_EVENT_RING"] <= 4096
    assert "Records[IYAC_EVENT_MAX]" in REGISTRO
    # le callback e IyacLogAdd non sono in sezione paginabile: girano sotto un blocco a spin
    assert "alloc_text(PAGE, IyacLogAdd)" not in REGISTRO and "alloc_text(PAGE, IyacProcessNotify)" not in REGISTRO
    assert "alloc_text(PAGE, IyacLogCollect)" not in REGISTRO  # prende lo spinlock: niente memoria paginabile
    add = ct.corpo_funzione(REGISTRO, "IyacLogAdd")
    assert add.count("KeAcquireSpinLock") == 1
    dentro = add[add.index("KeAcquireSpinLock"):add.index("KeReleaseSpinLock")]
    assert "ExAllocate" not in dentro and "KeQuery" not in dentro and "Zw" not in dentro


def test_ioctl_degli_eventi_controlla_ingresso_e_uscita():
    ioctl = ct.sorgente("driver/ioctl.c")
    assert "IyacReadEventInput" in ioctl
    corpo = ct.corpo_funzione(ioctl, "IyacReadEventInput")
    assert "InputLength != sizeof(IYAC_EVENT_IN)" in corpo and "local.Reserved != 0" in corpo
    assert "local.Header.Size != sizeof(IYAC_EVENT_IN)" in corpo and "IYAC_ABI_VERSION" in corpo
    # copia in locale prima di toccare l'uscita (stesso buffer con METHOD_BUFFERED)
    assert corpo.index("RtlCopyMemory(&local") < corpo.index("local.Header.Size")
    ramo = ioctl[ioctl.index("case IOCTL_IYAC_GET_EVENTS"):]
    ramo = ramo[:ramo.index("break;\n    }")]
    assert ramo.index("IyacReadEventInput") < ramo.index("IyacGetOutput") and "STATUS_BUFFER_TOO_SMALL" in ramo


def test_il_driver_avvia_e_ferma_il_registro():
    driver = ct.sorgente("driver/driver.c")
    assert "IyacLogInit();" in ct.corpo_funzione(driver, "DriverEntry")
    assert "IyacLogShutdown();" in ct.corpo_funzione(driver, "IyacEvtDriverUnload")


def test_il_servizio_non_si_fida_del_driver_e_nasconde_i_nomi_utente():
    agg = ct.corpo_funzione(SERVIZIO_EVENTI, "IyacEventiAggiorna")
    assert "out->Count > IYAC_EVENT_PER_PAGE" in agg
    assert "r->Path[IYAC_EVENT_PATH_CHARS - 1] = L'\\0'" in agg
    assert "r->Seq < g_nextSeq" in agg
    assert "IYAC_EVENTI_PAGINE_MAX" in agg
    # ogni evento nel rapporto passa dalla redazione dei percorsi
    assert "IyacRedigiPercorso(r->Path" in ct.corpo_funzione(SERVIZIO_EVENTI, "IyacScriviEvento")
    rapporto = ct.sorgente("servizio/rapporto.c")
    assert 'IyacJsonKey(j, "registro")' in rapporto
    for segnale in ("registro_non_letto", "registro_non_attivo", "registro_eventi_persi", "registro_non_dall_avvio"):
        assert f'"{segnale}"' in rapporto
    assert NUMERI_SERVIZIO_RAPPORTO() <= 2000


def NUMERI_SERVIZIO_RAPPORTO() -> int:
    n = ct.macro(ct.sorgente("servizio/iyac_servizio.h"))
    return n["IYAC_EVENTI_RAPPORTO_HEAD"] + n["IYAC_EVENTI_RAPPORTO_RING"]


def test_il_campionatore_si_ferma_prima_del_driver():
    main = ct.sorgente("servizio/main.c")
    chiudi = ct.corpo_funzione(main, "IyacSessioneChiudi")
    assert chiudi.index("IyacCampionatoreFerma()") < chiudi.index("IyacDriverFerma(&c->driver)")
    assert "IyacCampionatoreAvvia(&c->driver)" in ct.corpo_funzione(main, "IyacSessioneApri")
    camp = ct.sorgente("servizio/campionatore.c")
    assert "WaitForSingleObject(g_thread" in camp and "TerminateThread" not in camp


def test_il_registro_e_nel_progetto_e_nelle_prove():
    assert 'Include="registro.c"' in ct.sorgente("driver/iyac_driver.vcxproj")
    progetto = ct.sorgente("docs/PROGETTO.md")
    assert "`GET_EVENTS`" in progetto
    assert "9.2" in ct.sorgente("docs/VERIFICA_SICUREZZA.md")
