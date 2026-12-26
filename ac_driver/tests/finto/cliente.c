/*
 * ac_driver/tests/finto/cliente.c
 * ===============================
 * Al posto del Desktop, solo per le prove: manda sulla pipe del servizio ogni file indicato e scrive la risposta in `<file>.r`.
 * Funzioni coperte: D237
 */
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>

int main(int n, char **a)
{
    static char dati[1 << 20], risposta[1 << 21];
    int i, giri;
    if (n == 1) {   /* senza file resta acceso (Wine si spegne se c'è solo un servizio) e tiene tre oggetti come quelli degli overlay */
        CreateFileMappingW(INVALID_HANDLE_VALUE, NULL, PAGE_READWRITE, 0, 64, L"DiscordOverlay \u00E8 \u5996");
        CreateMutexA(NULL, FALSE, "DiscordOverlay_Mutex");
        CreateEventA(NULL, FALSE, FALSE, "SteamXOverlayProva");
        CreateFileW(L"C:\\giochi\\copia \u00E8 qui\\in_uso.exe", GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, 0, NULL);
        Sleep(600000);
    }
    for (i = 1; i < n; i++) {
        char nome[600];
        DWORD byte, modo = PIPE_READMODE_MESSAGE, letti = 0;
        HANDLE p = INVALID_HANDLE_VALUE;
        FILE *f = fopen(a[i], "rb");
        if (f == NULL) return 2;
        byte = (DWORD)fread(dati, 1, sizeof(dati), f);
        fclose(f);
        for (giri = 0; giri < 60 && p == INVALID_HANDLE_VALUE; giri++) {
            p = CreateFileA("\\\\.\\pipe\\iyokai-ac", GENERIC_READ | FILE_WRITE_DATA | FILE_WRITE_ATTRIBUTES, 0, NULL, OPEN_EXISTING, 0, NULL);
            if (p == INVALID_HANDLE_VALUE) Sleep(50);
        }
        if (p == INVALID_HANDLE_VALUE) return 3;
        SetNamedPipeHandleState(p, &modo, NULL, NULL);
        if (!WriteFile(p, dati, byte, &byte, NULL) || !ReadFile(p, risposta, sizeof(risposta), &letti, NULL)) letti = 0;
        CloseHandle(p);
        sprintf(nome, "%s.r", a[i]);
        f = fopen(nome, "wb");
        fwrite(risposta, 1, letti, f);
        fclose(f);
    }
    return 0;
}
