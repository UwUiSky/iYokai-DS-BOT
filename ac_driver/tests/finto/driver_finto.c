/*
 * ac_driver/tests/finto/driver_finto.c
 * ====================================
 * Al posto di `servizio/driver_io.c`, solo per le prove: le risposte del driver vengono dal file indicato da IYAC_FINTO (voci
 * «codice, byte in ingresso, byte in uscita» e poi i dati). Lo stesso file lo legge il servizio in Rust con la funzione `finto`.
 * Funzioni coperte: D237
 */
#include "../servizio/iyac_servizio.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* `smm.c` e `overlay.c` si compilano con GetProcAddress al posto di questa: Wine non ha quelle funzioni, o le ha a metà: le dà la `tbs.dll` finta. */
FARPROC IyacFintoProcAddress(HMODULE m, const char *nome)
{
    if (strcmp(nome, "NtEnumerateSystemEnvironmentValuesEx") == 0) return GetProcAddress(GetModuleHandleA("tbs.dll"), "VariabiliUefi");
    if (strcmp(nome, "NtQueryDirectoryObject") == 0) return GetProcAddress(GetModuleHandleA("tbs.dll"), "ElencoOggetti");
    if (strcmp(nome, "NtQuerySystemInformation") == 0) return GetProcAddress(GetModuleHandleA("tbs.dll"), "InfoSistema");
    return GetProcAddress(m, nome);
}
void *__imp_IyacFintoProcAddress = (void *)IyacFintoProcAddress;   /* windows.h la dichiara come presa da una DLL */

static unsigned char *g_dati;
static size_t g_byte;

DWORD IyacDriverTipoAvvio(void)
{
    HKEY k;
    DWORD v = MAXDWORD, n = sizeof(v);
    if (RegOpenKeyExW(HKEY_LOCAL_MACHINE, L"SYSTEM\\CurrentControlSet\\Services\\iYokaiAcDrv", 0, KEY_READ, &k) == ERROR_SUCCESS) {
        if (RegQueryValueExW(k, L"Start", NULL, NULL, (BYTE *)&v, &n) != ERROR_SUCCESS) v = MAXDWORD;
        RegCloseKey(k);
    }
    return v;
}

BOOL IyacDriverQuery(IYAC_DRIVER *d, DWORD code, const void *in, DWORD inLen, void *out, DWORD outLen)
{
    size_t i = 0;
    UNREFERENCED_PARAMETER(d);
    if (out != NULL && outLen > 0) ZeroMemory(out, outLen);
    while (i + 12 <= g_byte) {
        DWORD testa[3];
        const unsigned char *dato = g_dati + i + 12;
        memcpy(testa, g_dati + i, sizeof(testa));
        if (testa[0] == code && testa[1] == inLen && (inLen == 0 || memcmp(dato, in, inLen) == 0)) {
            if (testa[2] != outLen) return FALSE;
            if (outLen > 0) memcpy(out, dato + inLen, outLen);
            return TRUE;
        }
        i += 12 + (size_t)testa[1] + testa[2];
    }
    return FALSE;
}

BOOL IyacDriverAvvia(IYAC_DRIVER *d)
{
    const char *nome = getenv("IYAC_FINTO");
    FILE *f = nome != NULL ? fopen(nome, "rb") : NULL;
    ZeroMemory(d, sizeof(*d));
    d->handle = INVALID_HANDLE_VALUE;
    if (f == NULL) return FALSE;
    fseek(f, 0, SEEK_END);
    g_byte = (size_t)ftell(f);
    rewind(f);
    g_dati = malloc(g_byte);
    g_byte = g_dati != NULL ? fread(g_dati, 1, g_byte, f) : 0;
    fclose(f);
    return IyacDriverQuery(d, IOCTL_IYAC_GET_VERSION, NULL, 0, &d->version, sizeof(d->version)) &&
           d->version.AbiVersion == IYAC_ABI_VERSION;
}

BOOL IyacDriverProteggi(IYAC_DRIVER *d)
{
    return IyacDriverQuery(d, IOCTL_IYAC_PROTECT_SELF, NULL, 0, NULL, 0);
}

void IyacDriverFerma(IYAC_DRIVER *d)
{
    UNREFERENCED_PARAMETER(d);
}
