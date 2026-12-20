/*
 * ac_driver/servizio/sessione.c
 * =============================
 * Comando SESSIONE (D197): la chiave che firma i rapporti nasce qui, per il torneo della build (nel TPM se c'è, altrimenti in
 * memoria, mai su disco). Il servizio firma la sfida del server con il segreto della build; il server registra la chiave solo se
 * la firma vale con la chiave pubblica della build che ha dato a QUEL giocatore per QUEL torneo.
 * Con la chiave nasce anche la AIK effimera del TPM: area pubblica ed EK vanno al server, che risponde con la credenziale
 * per il comando ATTIVA (D205).
 * DOMANDA (D187): le domande a sorpresa del server, firmate con lo stesso segreto.
 * Funzioni coperte: SPEC D.18 (#179, D187, D197, D205)
 */
#include "iyac_servizio.h"
#include "iyac_build.h"

/* Il testo firmato, uguale a core/ac_build_logic.messaggio_sessione. */
#define IYAC_SESSIONE_TESTO_MAX 400u

BOOL IyacSessioneComando(IYAC_CONTESTO *c, const char *arg, size_t len, IYAC_JSON *out)
{
    unsigned long long torneo = 0;
    size_t i = 0;
    char sfida[IYAC_NONCE_HEX_CHARS + 1];
    char chiave[129];
    char variante[65];
    char testo[IYAC_SESSIONE_TESTO_MAX];
    BYTE impronta[32];
    BYTE firma[64];
    char firmaHex[129];
    const char *fornitore;
    int n;

    /* <torneo decimale> <sfida 64 hex minuscoli>: niente altro. */
    while (i < len && i < 20 && arg[i] >= '0' && arg[i] <= '9') {
        torneo = torneo * 10ull + (unsigned long long)(arg[i] - '0');
        i++;
    }
    if (i == 0 || arg[0] == '0' || i >= len || arg[i] != ' ' || len - i - 1 != IYAC_NONCE_HEX_CHARS ||
        !IyacNonceValido(arg + i + 1, IYAC_NONCE_HEX_CHARS)) {
        return FALSE;
    }
    CopyMemory(sfida, arg + i + 1, IYAC_NONCE_HEX_CHARS);
    sfida[IYAC_NONCE_HEX_CHARS] = '\0';

    if (IYAC_BUILD_TORNEO == 0ull) {
        IyacJsonRaw(out, "{\"sessione\":\"errore\",\"codice\":");
        IyacJsonUInt(out, IYAC_ERR_BUILD_SENZA_SEGRETO);
        IyacJsonRaw(out, "}");
        return TRUE;
    }
    if (torneo != IYAC_BUILD_TORNEO) {
        IyacJsonRaw(out, "{\"sessione\":\"errore\",\"codice\":");
        IyacJsonUInt(out, IYAC_ERR_TORNEO_DIVERSO);
        IyacJsonRaw(out, "}");
        return TRUE;
    }
    /* Una chiave nuova a ogni SESSIONE: quella di prima muore qui (il server tiene solo l'ultima). Anche la AIK (D205). */
    IyacTpmChiudi();
    if (!IyacFirmaNuova(&c->firma) || !IyacVarianteCalcola(impronta)) {
        IyacFirmaChiudi(&c->firma);
        IyacJsonRaw(out, "{\"sessione\":\"errore\",\"codice\":");
        IyacJsonUInt(out, GetLastError() != 0 ? GetLastError() : ERROR_INTERNAL_ERROR);
        IyacJsonRaw(out, "}");
        return TRUE;
    }
    IyacHexEncode(c->firma.publicKey, 64, chiave);
    IyacHexEncode(impronta, 32, variante);
    fornitore = c->firma.tpm ? "tpm" : "software";
    n = sprintf_s(testo, sizeof(testo), "IYAC-SESSIONE 1\n%llu\n%s\n%s\n%s\n%s", torneo, sfida, chiave, fornitore, variante);
    if (n <= 0 || !IyacBuildFirma((const BYTE *)testo, (size_t)n, firma)) {
        IyacFirmaChiudi(&c->firma);
        IyacJsonRaw(out, "{\"sessione\":\"errore\",\"codice\":");
        IyacJsonUInt(out, IYAC_ERR_BUILD_SENZA_SEGRETO);
        IyacJsonRaw(out, "}");
        return TRUE;
    }
    IyacHexEncode(firma, 64, firmaHex);
    IyacJsonRaw(out, "{");
    IyacJsonKey(out, "sessione"); IyacJsonStr(out, "ok", 4);
    IyacJsonKey(out, "chiave"); IyacJsonStr(out, chiave, 128);
    IyacJsonKey(out, "fornitore"); IyacJsonStr(out, fornitore, 16);
    IyacJsonKey(out, "build"); IyacJsonStr(out, variante, 64);
    IyacJsonKey(out, "firma_build"); IyacJsonStr(out, firmaHex, 128);
    IyacTpmSessione(out);   /* AIK nuova ed EK: il server risponde con la credenziale da attivare (ATTIVA, D205) */
    IyacJsonRaw(out, "}");
    SecureZeroMemory(testo, sizeof(testo));
    return TRUE;
}

/* DOMANDA <torneo> <sfida 64 hex> (D187): la domanda a sorpresa del server. Solo questa build sa firmarla col suo segreto; il
 * server misura il tempo dall'emissione all'arrivo (un servizio messo in pausa o emulato risponde tardi o sbagliato). */
BOOL IyacDomandaComando(const char *arg, size_t len, IYAC_JSON *out)
{
    unsigned long long torneo = 0;
    size_t i = 0;
    char sfida[IYAC_NONCE_HEX_CHARS + 1];
    char variante[65];
    char testo[200];
    BYTE impronta[32];
    BYTE firma[64];
    char firmaHex[129];
    int n;

    while (i < len && i < 20 && arg[i] >= '0' && arg[i] <= '9') {
        torneo = torneo * 10ull + (unsigned long long)(arg[i] - '0');
        i++;
    }
    if (i == 0 || arg[0] == '0' || i >= len || arg[i] != ' ' || len - i - 1 != IYAC_NONCE_HEX_CHARS ||
        !IyacNonceValido(arg + i + 1, IYAC_NONCE_HEX_CHARS)) {
        return FALSE;
    }
    CopyMemory(sfida, arg + i + 1, IYAC_NONCE_HEX_CHARS);
    sfida[IYAC_NONCE_HEX_CHARS] = '\0';
    /* Due controlli separati: IYAC_BUILD_TORNEO è una costante di costruzione (in sviluppo vale 0). */
    if (IYAC_BUILD_TORNEO == 0ull) {
        IyacJsonRaw(out, "{\"domanda\":\"errore\",\"codice\":");
        IyacJsonUInt(out, IYAC_ERR_BUILD_SENZA_SEGRETO);
        IyacJsonRaw(out, "}");
        return TRUE;
    }
    if (torneo != IYAC_BUILD_TORNEO || !IyacVarianteCalcola(impronta)) {
        IyacJsonRaw(out, "{\"domanda\":\"errore\",\"codice\":");
        IyacJsonUInt(out, IYAC_ERR_TORNEO_DIVERSO);
        IyacJsonRaw(out, "}");
        return TRUE;
    }
    IyacHexEncode(impronta, 32, variante);
    n = sprintf_s(testo, sizeof(testo), "IYAC-DOMANDA 1\n%llu\n%s\n%s", torneo, sfida, variante);
    if (n <= 0 || !IyacBuildFirma((const BYTE *)testo, (size_t)n, firma)) {
        IyacJsonRaw(out, "{\"domanda\":\"errore\",\"codice\":");
        IyacJsonUInt(out, IYAC_ERR_BUILD_SENZA_SEGRETO);
        IyacJsonRaw(out, "}");
        return TRUE;
    }
    IyacHexEncode(firma, 64, firmaHex);
    IyacJsonRaw(out, "{");
    IyacJsonKey(out, "domanda"); IyacJsonStr(out, "ok", 4);
    IyacJsonKey(out, "firma"); IyacJsonStr(out, firmaHex, 128);
    IyacJsonRaw(out, "}");
    return TRUE;
}
