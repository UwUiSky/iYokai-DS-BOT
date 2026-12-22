/*
 * ac_driver/strumenti/fuzz_ioctl.c
 * ================================
 * Fuzzer degli IOCTL di iYokai AC. SOLO in una macchina virtuale con un'istantanea pronta, Driver Verifier acceso e il debug
 * del kernel collegato: un errore del driver ferma il PC (docs/VERIFICA_SICUREZZA.md, sezione 3). Mai su un PC in uso.
 * Si rifiuta di partire senza «--sono-in-una-vm» e su un PC che non dichiara un hypervisor.
 *
 *   x86_64-w64-mingw32-gcc -O1 -D_WIN32_WINNT=0x0A00 fuzz_ioctl.c -o fuzz_ioctl.exe
 *   psexec -s -i fuzz_ioctl.exe --sono-in-una-vm [secondi] [seme]
 *
 * Il servizio deve essere fermo (il device si apre una volta sola). Ogni 100.000 richieste scrive a che punto è e il seme,
 * per rifare la stessa prova. La sonda sui dispositivi PCI (IOCTL_IYAC_PCI_PROBE) si manda solo con i permessi a 0.
 * Dipende da: include/iyac_ioctl.h
 */
#include <windows.h>
#include <winioctl.h>
#include <cpuid.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "../include/iyac_ioctl.h"

static const DWORD CODICI[] = {
    IOCTL_IYAC_GET_VERSION, IOCTL_IYAC_GET_SYSTEM_STATE, IOCTL_IYAC_ENUM_PCI, IOCTL_IYAC_GET_FIRMWARE, IOCTL_IYAC_ENUM_MODULES,
    IOCTL_IYAC_PROTECT_SELF, IOCTL_IYAC_GET_INTEGRITY, IOCTL_IYAC_GET_BOOTINFO, IOCTL_IYAC_GET_EVENTS, IOCTL_IYAC_PCI_EXT,
    IOCTL_IYAC_PCI_PROBE, IOCTL_IYAC_GET_SMM, IOCTL_IYAC_SMM_SAMPLE, IOCTL_IYAC_GET_IOMMU,
};
#define N_CODICI (sizeof(CODICI) / sizeof(CODICI[0]))
#define USCITA_MAX (256u * 1024u)
#define GUARDIA 0xEEu

static const DWORD LUNGHI[] = {0, 1, 7, 8, 12, 15, 16, 17, 19, 20, 21, 23, 24, 25, 32, 64, 4095, 4096, 65536};
#define N_LUNGHI (sizeof(LUNGHI) / sizeof(LUNGHI[0]))

static unsigned long long g_seme;

static unsigned Caso(void)
{
    g_seme ^= g_seme << 13;
    g_seme ^= g_seme >> 7;
    g_seme ^= g_seme << 17;
    return (unsigned)(g_seme >> 11);
}

static int InMacchinaVirtuale(void)
{
    unsigned a = 0, b = 0, c = 0, d = 0;
    return __get_cpuid(1, &a, &b, &c, &d) && (c & (1u << 31)) != 0;
}

static DWORD Ingresso(DWORD codice, unsigned char *dentro)
{
    DWORD lungo = LUNGHI[Caso() % N_LUNGHI];
    for (DWORD i = 0; i < lungo; i++)
        dentro[i] = (unsigned char)Caso();
    if (lungo >= sizeof(IYAC_HEADER) && Caso() % 4) {
        IYAC_HEADER h = {lungo, IYAC_ABI_VERSION};
        memcpy(dentro, &h, sizeof(h));
    }
    if (lungo >= 16 && Caso() % 2)
        memset(dentro + 12, 0, lungo - 12);
    if (codice == IOCTL_IYAC_PCI_PROBE && lungo >= sizeof(IYAC_PROBE_IN))
        ((IYAC_PROBE_IN *)dentro)->Flags = 0;      /* niente letture né scritture sui dispositivi */
    return lungo;
}

/* 0 se la risposta rispetta il contratto. */
static int Controlla(BOOL ok, DWORD resi, DWORD fuori, const unsigned char *uscita)
{
    if (resi > fuori || (!ok && resi != 0))
        return 1;
    for (DWORD i = resi; i < resi + 64 && i < USCITA_MAX; i++)
        if (uscita[i] != GUARDIA)
            return 2;                              /* scritto oltre quello che ha dichiarato */
    if (ok && resi >= sizeof(IYAC_HEADER)) {
        const IYAC_HEADER *h = (const IYAC_HEADER *)uscita;
        if (h->Size != resi || h->Version != IYAC_ABI_VERSION)
            return 3;
    }
    return 0;
}

int main(int argc, char **argv)
{
    if (argc < 2 || strcmp(argv[1], "--sono-in-una-vm") != 0 || !InMacchinaVirtuale()) {
        fprintf(stderr, "Solo in una macchina virtuale con un'istantanea pronta: aggiungi --sono-in-una-vm (docs/VERIFICA_SICUREZZA.md).\n");
        return 2;
    }
    DWORD secondi = argc > 2 ? strtoul(argv[2], NULL, 10) : 600;
    g_seme = argc > 3 ? strtoull(argv[3], NULL, 10) : GetTickCount64() * 2654435761ull;
    if (g_seme == 0)
        g_seme = 1;
    HANDLE device = CreateFileW(IYAC_USER_DEVICE_PATH, GENERIC_READ | GENERIC_WRITE, 0, NULL, OPEN_EXISTING, 0, NULL);
    if (device == INVALID_HANDLE_VALUE) {
        fprintf(stderr, "Device non aperto (errore %lu): serve SYSTEM, il driver caricato e il servizio fermo.\n", GetLastError());
        return 2;
    }
    unsigned char *dentro = malloc(65536), *uscita = malloc(USCITA_MAX);
    if (dentro == NULL || uscita == NULL)
        return 2;
    unsigned long long fine = GetTickCount64() + 1000ull * secondi, quante = 0, buone = 0;
    printf("seme %llu, %lu secondi\n", g_seme, secondi);
    while (GetTickCount64() < fine) {
        DWORD codice = Caso() % 4 ? CODICI[Caso() % N_CODICI] : (DWORD)CTL_CODE(IYAC_DEVICE_TYPE, Caso() % 0x1000, Caso() % 4, Caso() % 4);
        DWORD in = Ingresso(codice, dentro), fuori = Caso() % 3 ? USCITA_MAX - 64 : LUNGHI[Caso() % N_LUNGHI], resi = 0;
        memset(uscita, GUARDIA, USCITA_MAX);
        BOOL ok = DeviceIoControl(device, codice, in ? dentro : NULL, in, fuori ? uscita : NULL, fuori, &resi, NULL);
        int male = Controlla(ok, resi, fuori, uscita);
        if (male) {
            printf("CONTRATTO ROTTO (%d): codice %08lx, in %lu, fuori %lu, resi %lu\n", male, codice, in, fuori, resi);
            return 1;
        }
        buone += ok ? 1 : 0;
        if (++quante % 100000 == 0) {
            printf("%llu richieste, %llu accettate, seme %llu\n", quante, buone, g_seme);
            fflush(stdout);
        }
    }
    printf("Finito: %llu richieste, %llu accettate, nessun contratto rotto.\n", quante, buone);
    CloseHandle(device);
    return 0;
}
