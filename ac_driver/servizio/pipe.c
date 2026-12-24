/*
 * ac_driver/servizio/pipe.c
 * =========================
 * Pipe locale tra il servizio e il modulo AC di iYokai Desktop. ACL: SYSTEM e utenti interattivi (senza diritto di creare istanze),
 * rete negata, client remoti rifiutati, prima istanza obbligatoria e sempre un'istanza in attesa (SC4-5: il nome non resta libero).
 * Il client deve essere l'eseguibile del Desktop registrato dall'installatore (HKLM, solo admin).
 * Una richiesta per connessione, con tetti di byte e di tempo.
 * Funzioni coperte: SPEC D.18, D165.
 *
 * Comandi (testo ASCII):
 *   STATO                      -> {"stato":"attivo",...}
 *   RAPPORTO <nonce 64 hex>    -> riga 1 rapporto JSON, riga 2 "FIRMA <hex>", riga 3 "CHIAVE <hex>", riga 4 "FORNITORE tpm|software"
 *   ELENCO\n<elenco firmato>   -> {"elenco":"ok"|...}
 *   TORNEO sfida               -> {"torneo":"sfida","sfida","build","sessione","chiave_server"}: sfida monouso (10 minuti) per il
 *                              prossimo messaggio firmato dal server (D210)
 *   AVVIO apri|chiudi\n<firmato> -> {"avvio":"ok"|"errore",...}: driver con Windows finché il torneo è aperto (D188); solo con il
 *                              messaggio del server (D210), senza: IYAC_ERR_NON_AUTORIZZATO
 *   RIAVVIO ora|attesa|forzato|rimanda [secondi]\n<firmato> -> {"riavvio":"ok"|"errore",...}: riavvio con avviso, rimandabile una
 *                              volta; «forzato» (T-5, D197) chiude i programmi dopo un minuto di avviso. Sempre con l'autorizzazione
 *                              del server e solo dalla sessione console attiva (D210)
 *   SESSIONE <torneo> <sfida 64 hex> -> {"sessione":"ok","chiave","fornitore","build","firma_build","aik","ek_pub"}: chiave del
 *                              torneo nuova (D197) e AIK effimera del TPM con l'EK pubblico (D205; null senza TPM)
 *   ATTIVA <credenziale hex>   -> {"attiva":"ok","segreto"}|{"attiva":"errore","codice"}: ActivateCredential della AIK (D205)
 *   OVERLAY <struttura fissa>  -> {"overlay":"ok"|"rifiutato"}: inventario delle finestre fatto dal Desktop (segnale debole)
 *   INPUT <struttura fissa>    -> {"input":"ok"|"rifiutato"}: tempi e movimento di mouse e controller misurati dal Desktop (debole)
 *   SCHERMI <struttura fissa>  -> {"schermi":"ok"|"rifiutato"}: come rispondono i monitor sul canale DDC, letto dal Desktop (debole, D235)
 *   DOMANDA <torneo> <sfida 64 hex> -> {"domanda":"ok","firma"}: domanda a sorpresa del server firmata col segreto della build (D187)
 *   PULIZIA <nonce>[\n<sha256>]... -> rapporto finale firmato (4 righe) con la sezione "pulizia", poi via tutto (D197)
 *   SONDE accendi | SONDE spegni -> {"sonde":"ok"|"rifiutato"}: sonde sui dispositivi senza driver, solo a torneo aperto (D190)
 *   GIOCO <pid>               -> {"gioco":"ok"}: il processo del gioco, per l'inventario degli overlay (0 = nessuno)
 *   FINE                       -> OK, poi la sessione si chiude e il driver si scarica
 * A torneo aperto (D210) SONDE spegni, GIOCO 0, PULIZIA e FINE vogliono in coda «\n<firmato>», l'autorizzazione del server per
 * questa sessione (formato in torneo_analisi.h); senza, rifiutati con IYAC_ERR_NON_AUTORIZZATO.
 */
#include "iyac_servizio.h"
#include "overlay_analisi.h"
#include "pezzi_analisi.h"
#include "input_analisi.h"
#include "torneo_analisi.h"
#include <sddl.h>

/*
 * SC4-5: gli utenti interattivi hanno lettura (FILE_GENERIC_READ 0x120089), FILE_WRITE_DATA (0x2) e FILE_WRITE_ATTRIBUTES (0x100,
 * per il modo messaggio): NON FILE_APPEND_DATA (0x4), che su una pipe è FILE_CREATE_PIPE_INSTANCE. Nessuno crea istanze sue.
 */
#define IYAC_PIPE_SDDL L"D:P(D;;GA;;;NU)(A;;GA;;;SY)(A;;0x0012018B;;;IU)"
#define IYAC_PIPE_ISTANZE 2u
#define IYAC_PIPE_IO_TIMEOUT_MS 10000u
#define IYAC_PIPE_OUT_BUFFER (64u * 1024u)

typedef enum _IYAC_ATTESA { IYAC_ATTESA_OK, IYAC_ATTESA_STOP, IYAC_ATTESA_TEMPO, IYAC_ATTESA_ERRORE } IYAC_ATTESA;

/* Aspetta la fine di un'operazione overlapped, o lo stop del servizio, o il tempo massimo. */
static IYAC_ATTESA IyacAttendi(HANDLE pipe, OVERLAPPED *ov, HANDLE stopEvent, DWORD timeoutMs, DWORD *bytes)
{
    HANDLE events[2] = { ov->hEvent, stopEvent };
    DWORD wait = WaitForMultipleObjects(2, events, FALSE, timeoutMs);

    if (wait == WAIT_OBJECT_0) {
        if (GetOverlappedResult(pipe, ov, bytes, FALSE)) {
            return IYAC_ATTESA_OK;
        }
        return IYAC_ATTESA_ERRORE;
    }
    CancelIoEx(pipe, ov);
    GetOverlappedResult(pipe, ov, bytes, TRUE);
    return (wait == WAIT_OBJECT_0 + 1) ? IYAC_ATTESA_STOP : IYAC_ATTESA_TEMPO;
}

/* Il client è l'eseguibile del Desktop registrato, in una sessione utente (non la sessione 0)? */
static BOOL IyacClientAmmesso(HANDLE pipe, DWORD *sessioneClient)
{
    ULONG pid = 0;
    DWORD session = 0;
    HANDLE process;
    WCHAR image[MAX_PATH * 2];
    WCHAR expected[MAX_PATH * 2];
    DWORD imageLen = ARRAYSIZE(image);
    DWORD expectedBytes = sizeof(expected) - sizeof(WCHAR);
    DWORD type = 0;
    BOOL ok = FALSE;

    if (!GetNamedPipeClientProcessId(pipe, &pid) || pid == 0) return FALSE;
    if (!ProcessIdToSessionId(pid, &session) || session == 0) return FALSE;
    *sessioneClient = session;

    ZeroMemory(expected, sizeof(expected));
    if (RegGetValueW(HKEY_LOCAL_MACHINE, IYAC_REG_KEY, IYAC_REG_DESKTOP_EXE, RRF_RT_REG_SZ, &type, expected,
                     &expectedBytes) != ERROR_SUCCESS || expected[0] == L'\0') {
        return FALSE;  /* senza installazione registrata nessun client è ammesso */
    }

    process = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, pid);
    if (process == NULL) return FALSE;
    if (QueryFullProcessImageNameW(process, 0, image, &imageLen)) {
        ok = CompareStringOrdinal(image, -1, expected, -1, TRUE) == CSTR_EQUAL;
    }
    CloseHandle(process);
    return ok;
}

BOOL IyacNonceValido(const char *text, size_t len)
{
    size_t i;
    if (len != IYAC_NONCE_HEX_CHARS) return FALSE;
    for (i = 0; i < len; i++) {
        char c = text[i];
        if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'))) return FALSE;
    }
    return TRUE;
}

static BOOL IyacComando(const char *req, size_t len, const char *testo)
{
    size_t n = strlen(testo);
    return len == n && memcmp(req, testo, n) == 0;
}

/* I comandi che usano la chiave di sessione, la AIK o il segreto della build: con il servizio manomesso non si eseguono. */
static BOOL IyacComandoUsaSegreti(const char *req, size_t len)
{
    static const char *const prefissi[] = { "SESSIONE ", "ATTIVA ", "DOMANDA ", "RAPPORTO " };
    size_t k;

    for (k = 0; k < ARRAYSIZE(prefissi); k++) {
        size_t n = strlen(prefissi[k]);
        if (len >= n && memcmp(req, prefissi[k], n) == 0) return TRUE;
    }
    return FALSE;
}

/*
 * D210: i comandi che possono portare l'autorizzazione del server la hanno in coda, dopo «\nIYAC-TORNEO 1\n». Qui si separa il
 * comando dal messaggio firmato. Solo per questi comandi: gli altri (ELENCO, OVERLAY, INPUT, ...) restano interi.
 */
static void IyacSeparaFirmato(const char *req, size_t len, size_t *lenComando, const char **firmato, size_t *lenFirmato)
{
    static const char segno[] = "\n" IYAC_TORNEO_INTESTAZIONE "\n";
    static const char *const prefissi[] = { "AVVIO ", "RIAVVIO ", "SONDE ", "GIOCO ", "PULIZIA ", "FINE" };
    size_t i, k;
    BOOL ammesso = FALSE;

    *lenComando = len;
    *firmato = NULL;
    *lenFirmato = 0;
    for (k = 0; k < ARRAYSIZE(prefissi); k++) {
        size_t n = strlen(prefissi[k]);
        if (len >= n && memcmp(req, prefissi[k], n) == 0) ammesso = TRUE;
    }
    if (!ammesso || len < sizeof(segno) - 1) return;
    for (i = 0; i + sizeof(segno) - 1 <= len; i++) {
        if (memcmp(req + i, segno, sizeof(segno) - 1) == 0) {
            *lenComando = i;
            *firmato = req + i + 1;
            *lenFirmato = len - i - 1;
            return;
        }
    }
}

/* Il client della pipe è nella sessione console attiva (chi siede davanti al PC)? Un altro utente non riavvia il PC (D210). */
static BOOL IyacClientInConsole(const IYAC_CONTESTO *c)
{
    DWORD console = WTSGetActiveConsoleSessionId();
    return console != 0xFFFFFFFFu && c->clientSessione != 0 && c->clientSessione == console;
}

/* Rifiuto di un comando senza autorizzazione valida: `{"<chiave>":"rifiutato","codice":N}`. */
static void IyacRispostaRifiuto(IYAC_JSON *out, const char *chiave, DWORD codice)
{
    IyacJsonRaw(out, "{");
    IyacJsonKey(out, chiave); IyacJsonStr(out, "rifiutato", 12);
    IyacJsonKey(out, "codice"); IyacJsonUInt(out, codice);
    IyacJsonRaw(out, "}");
}

/* PULIZIA e FINE senza autorizzazione: una riga `{"errore":...}` come gli altri errori del servizio. */
static void IyacRispostaErroreAut(IYAC_JSON *out, DWORD codice)
{
    IyacJsonRaw(out, codice == IYAC_ERR_CHIAVE_TORNEO ? "{\"errore\":\"chiave_server_assente\"}" : "{\"errore\":\"non_autorizzato\"}");
}

/* Risposta dei comandi AVVIO e RIAVVIO: esito, codice d'errore e stato della copertura. */
static void IyacRispostaAvvio(IYAC_CONTESTO *c, IYAC_JSON *out, const char *chiave, DWORD errore)
{
    IYAC_COPERTURA cop;

    IyacAvvioCopertura(&c->driver, &cop);
    IyacJsonRaw(out, "{");
    IyacJsonKey(out, chiave); IyacJsonStr(out, errore == 0 ? "ok" : "errore", 8);
    IyacJsonKey(out, "codice"); IyacJsonUInt(out, errore);
    IyacJsonKey(out, "copertura"); IyacCoperturaJson(out, &cop);
    IyacJsonRaw(out, "}");
}

/* Prepara la risposta in `out`. Restituisce FALSE se il comando non è valido. */
static BOOL IyacGestisci(IYAC_CONTESTO *c, const char *intera, size_t lenIntera, IYAC_JSON *out)
{
    const char *req = intera;
    const char *firmato = NULL;
    size_t len = 0;
    size_t lenFirmato = 0;
    BOOL aperto;
    BOOL usaSegreti;
    const char *nonceRapporto;

    IyacSeparaFirmato(intera, lenIntera, &len, &firmato, &lenFirmato);
    aperto = IyacAvvioTorneoAperto();

    /* Anti-manomissione: prima di ogni comando il servizio guarda se stesso (il codice solo prima dei comandi con i segreti). Se è
     * manomesso i segreti sono già azzerati e questi comandi ricevono l'avviso, non il loro risultato. Gli altri restano serviti. */
    usaSegreti = IyacComandoUsaSegreti(req, len);
    nonceRapporto = (len == 9 + IYAC_NONCE_HEX_CHARS && memcmp(req, "RAPPORTO ", 9) == 0 &&
                     IyacNonceValido(req + 9, IYAC_NONCE_HEX_CHARS)) ? req + 9 : NULL;
    if (IyacManomissioneControlla(c, usaSegreti, nonceRapporto) != 0 && usaSegreti) {
        IyacManomissioneRisposta(c, out);
        return TRUE;
    }

    if (IyacComando(req, len, "TORNEO sfida")) {
        return IyacTorneoSfida(c, out);
    }

    if (len == 5 && memcmp(req, "STATO", 5) == 0) {
        ULONGLONG now = GetTickCount64();
        IyacJsonRaw(out, "{");
        IyacJsonKey(out, "stato"); IyacJsonStr(out, "attivo", 16);
        IyacJsonKey(out, "driver_abi"); IyacJsonUInt(out, c->driver.version.AbiVersion);
        IyacJsonKey(out, "secondi_attivo"); IyacJsonUInt(out, (now - c->startTick) / 1000ull);
        IyacJsonKey(out, "secondi_rimasti"); IyacJsonUInt(out, (IYAC_SESSION_MAX_MS - (now - c->startTick)) / 1000ull);
        IyacJsonKey(out, "elenco"); IyacJsonStr(out, IyacElencoStatoTesto(c->elenco.stato), 32);
        IyacJsonKey(out, "firma_tpm"); IyacJsonBool(out, c->firma.tpm);
        {
            IYAC_COPERTURA cop;
            IyacAvvioCopertura(&c->driver, &cop);
            IyacJsonKey(out, "copertura"); IyacCoperturaJson(out, &cop);
        }
        IyacJsonRaw(out, "}");
        return TRUE;
    }

    if (IyacComando(req, len, "AVVIO apri") || IyacComando(req, len, "AVVIO chiudi")) {
        /* D210: aprire e chiudere il torneo lo decide il server, mai la pipe da sola. */
        BOOL apri = IyacComando(req, len, "AVVIO apri");
        unsigned long long scadenza = 0;
        DWORD errore = IyacTorneoAutorizza(c, firmato, lenFirmato, apri ? IYAC_AZ_APRI : IYAC_AZ_CHIUDI, &scadenza);
        if (errore == 0) {
            errore = IyacAvvioImposta(apri, firmato, lenFirmato, scadenza) ? 0 : GetLastError();
            if (errore == 0 && !apri) IyacSondeImposta(FALSE);
            if (errore == 0 && apri) IyacSondeImposta(TRUE);
        }
        IyacRispostaAvvio(c, out, "avvio", errore);
        return TRUE;
    }

    if (len >= 7 && len <= 16 && memcmp(req, "GIOCO ", 6) == 0) {
        DWORD pid = 0;
        size_t i;
        for (i = 6; i < len; i++) {
            if (req[i] < '0' || req[i] > '9') return FALSE;
            pid = pid * 10u + (DWORD)(req[i] - '0');
            if (pid > 0x3FFFFFFFu) return FALSE;
        }
        if (pid == 0 && aperto) {
            DWORD errore = IyacTorneoAutorizza(c, firmato, lenFirmato, IYAC_AZ_GIOCO_0, NULL);
            if (errore != 0) {
                IyacRispostaRifiuto(out, "gioco", errore);
                return TRUE;
            }
        }
        IyacOverlayImpostaGioco(pid);
        IyacJsonRaw(out, "{\"gioco\":\"ok\"}");
        return TRUE;
    }

    if (IyacComando(req, len, "SONDE accendi") || IyacComando(req, len, "SONDE spegni")) {
        BOOL accendi = IyacComando(req, len, "SONDE accendi");
        BOOL ok;
        if (!accendi && aperto) {
            DWORD errore = IyacTorneoAutorizza(c, firmato, lenFirmato, IYAC_AZ_SONDE_SPEGNI, NULL);
            if (errore != 0) {
                IyacRispostaRifiuto(out, "sonde", errore);
                return TRUE;
            }
        }
        ok = IyacSondeImposta(accendi);
        IyacJsonRaw(out, "{");
        IyacJsonKey(out, "sonde"); IyacJsonStr(out, ok ? "ok" : "rifiutato", 12);
        IyacJsonKey(out, "accese"); IyacJsonBool(out, IyacSondeAccese());
        IyacJsonRaw(out, "}");
        return TRUE;
    }

    if (len >= 8 && memcmp(req, "RIAVVIO ", 8) == 0) {
        /* D210: il riavvio vuole l'autorizzazione del server per questa sessione e chi chiede deve sedere davanti al PC. */
        DWORD errore = IyacClientInConsole(c) ? 0 : IYAC_ERR_NON_CONSOLE;
        if (errore == 0) errore = IyacTorneoAutorizza(c, firmato, lenFirmato, IYAC_AZ_RIAVVIO, NULL);
        if (errore != 0) {
            IyacRispostaAvvio(c, out, "riavvio", errore);
            return TRUE;
        }
    }

    if (IyacComando(req, len, "RIAVVIO ora") || IyacComando(req, len, "RIAVVIO attesa") ||
        IyacComando(req, len, "RIAVVIO forzato") || IyacComando(req, len, "RIAVVIO rimanda")) {
        IYAC_RIAVVIO_MODO modo = IyacComando(req, len, "RIAVVIO ora") ? IYAC_RIAVVIO_ORA
                               : IyacComando(req, len, "RIAVVIO attesa") ? IYAC_RIAVVIO_ATTESA
                               : IyacComando(req, len, "RIAVVIO forzato") ? IYAC_RIAVVIO_FORZATO
                               : IYAC_RIAVVIO_RIMANDA;
        IyacRispostaAvvio(c, out, "riavvio", IyacAvvioRiavvia(&c->driver, modo, IYAC_RIAVVIO_ATTESA_S));
        return TRUE;
    }

    if (len >= 18 && len <= 20 && memcmp(req, "RIAVVIO rimanda ", 16) == 0) {
        DWORD secondi = 0;
        size_t i;
        for (i = 16; i < len; i++) {
            if (req[i] < '0' || req[i] > '9') return FALSE;
            secondi = secondi * 10u + (DWORD)(req[i] - '0');
        }
        if (secondi < IYAC_RINVIO_MIN_S || secondi > IYAC_RINVIO_MAX_S) return FALSE;
        IyacRispostaAvvio(c, out, "riavvio", IyacAvvioRiavvia(&c->driver, IYAC_RIAVVIO_RIMANDA, secondi));
        return TRUE;
    }

    if (len > 9 && len <= 9 + 20 + 1 + IYAC_NONCE_HEX_CHARS && memcmp(req, "SESSIONE ", 9) == 0) {
        return IyacSessioneComando(c, req + 9, len - 9, out);
    }

    if (len > 7 && len <= 7 + 2048 && memcmp(req, "ATTIVA ", 7) == 0) {
        return IyacTpmAttivaComando(req + 7, len - 7, out);
    }

    if (len > 8 && len <= 8 + 20 + 1 + IYAC_NONCE_HEX_CHARS && memcmp(req, "DOMANDA ", 8) == 0) {
        return IyacDomandaComando(req + 8, len - 8, out);
    }

    if (len == 6 + sizeof(IYAC_AIN_RISULTATO) && memcmp(req, "INPUT ", 6) == 0) {
        BOOL ok = IyacInputDalDesktop((const BYTE *)req + 6, (unsigned)(len - 6));
        IyacJsonRaw(out, ok ? "{\"input\":\"ok\"}" : "{\"input\":\"rifiutato\"}");
        return TRUE;
    }

    if (len == 8 + sizeof(IYAC_SCHERMI) && memcmp(req, "SCHERMI ", 8) == 0) {
        BOOL ok = IyacSchermiDalDesktop((const BYTE *)req + 8, (unsigned)(len - 8));
        IyacJsonRaw(out, ok ? "{\"schermi\":\"ok\"}" : "{\"schermi\":\"rifiutato\"}");
        return TRUE;
    }

    if (len == 8 + sizeof(IYAC_AIU_RISULTATO) && memcmp(req, "OVERLAY ", 8) == 0) {
        BOOL ok = IyacOverlayDalDesktop((const BYTE *)req + 8, (unsigned)(len - 8));
        IyacJsonRaw(out, ok ? "{\"overlay\":\"ok\"}" : "{\"overlay\":\"rifiutato\"}");
        return TRUE;
    }

    if (len >= 8 + IYAC_NONCE_HEX_CHARS && memcmp(req, "PULIZIA ", 8) == 0) {
        if (aperto) {
            DWORD errore = IyacTorneoAutorizza(c, firmato, lenFirmato, IYAC_AZ_PULIZIA, NULL);
            if (errore != 0) {
                IyacRispostaErroreAut(out, errore);
                return TRUE;
            }
        }
        return IyacPuliziaComando(c, req + 8, len - 8, out);
    }

    if (len == 9 + IYAC_NONCE_HEX_CHARS && memcmp(req, "RAPPORTO ", 9) == 0) {
        char nonce[IYAC_NONCE_HEX_CHARS + 1];
        IYAC_JSON report;
        BYTE signature[64];
        char hex[129];

        if (!IyacNonceValido(req + 9, IYAC_NONCE_HEX_CHARS)) return FALSE;
        if (!c->firma.ready) {
            IyacJsonRaw(out, "{\"errore\":\"firma_non_disponibile\"}");
            return TRUE;
        }
        CopyMemory(nonce, req + 9, IYAC_NONCE_HEX_CHARS);
        nonce[IYAC_NONCE_HEX_CHARS] = '\0';
        if (!IyacJsonInit(&report, IYAC_REPORT_MAX_BYTES - 1024)) return FALSE;
        IyacRapportoCostruisci(&c->driver, &c->elenco, nonce, &c->firma, &report);
        if (!IyacFirmaFirma(&c->firma, (const BYTE *)report.data, report.len, signature)) {
            IyacJsonFree(&report);
            IyacJsonRaw(out, "{\"errore\":\"firma_fallita\"}");
            return TRUE;
        }
        IyacJsonRaw(out, report.data);
        IyacJsonRaw(out, "\nFIRMA ");
        IyacHexEncode(signature, 64, hex);
        IyacJsonRaw(out, hex);
        IyacJsonRaw(out, "\nCHIAVE ");
        IyacHexEncode(c->firma.publicKey, 64, hex);
        IyacJsonRaw(out, hex);
        IyacJsonRaw(out, c->firma.tpm ? "\nFORNITORE tpm\n" : "\nFORNITORE software\n");
        IyacJsonFree(&report);
        return TRUE;
    }

    if (len >= 7 && memcmp(req, "ELENCO\n", 7) == 0) {
        IYAC_ELENCO_STATO stato = IyacElencoCarica(&c->elenco, (const BYTE *)req + 7, len - 7);
        IyacJsonRaw(out, "{");
        IyacJsonKey(out, "elenco"); IyacJsonStr(out, IyacElencoStatoTesto(stato), 32);
        IyacJsonRaw(out, "}");
        return TRUE;
    }

    if (len == 4 && memcmp(req, "FINE", 4) == 0) {
        if (aperto) {
            DWORD errore = IyacTorneoAutorizza(c, firmato, lenFirmato, IYAC_AZ_FINE, NULL);
            if (errore != 0) {
                IyacRispostaErroreAut(out, errore);
                return TRUE;
            }
        }
        c->endRequested = TRUE;
        IyacJsonRaw(out, "OK");
        return TRUE;
    }
    return FALSE;
}

/* Tempo che resta prima della scadenza della sessione o del limite di inattività. */
static DWORD IyacTempoRimasto(const IYAC_CONTESTO *c)
{
    ULONGLONG now = GetTickCount64();
    ULONGLONG sessionEnd = c->startTick + IYAC_SESSION_MAX_MS;
    ULONGLONG idleEnd = c->lastActivityTick + IYAC_IDLE_MAX_MS;
    ULONGLONG end = (sessionEnd < idleEnd) ? sessionEnd : idleEnd;
    if (now >= end) return 0;
    return (DWORD)(end - now);
}

/*
 * Un'istanza della pipe. SC4-5: la prima con FILE_FLAG_FIRST_PIPE_INSTANCE (se il nome è già di qualcun altro non si parte),
 * le altre si creano PRIMA di servire il client corrente, così il nome non resta mai libero; al massimo 2 istanze, entrambe
 * nostre. Gli utenti non possono creare istanze (niente FILE_CREATE_PIPE_INSTANCE nell'ACL).
 */
static HANDLE IyacCreaIstanza(SECURITY_ATTRIBUTES *sa, BOOL prima)
{
    HANDLE istanza = CreateNamedPipeW(IYAC_PIPE_NAME,
                            PIPE_ACCESS_DUPLEX | FILE_FLAG_OVERLAPPED | (prima ? FILE_FLAG_FIRST_PIPE_INSTANCE : 0u),
                            PIPE_TYPE_MESSAGE | PIPE_READMODE_MESSAGE | PIPE_WAIT | PIPE_REJECT_REMOTE_CLIENTS,
                            IYAC_PIPE_ISTANZE, IYAC_PIPE_OUT_BUFFER, IYAC_REQUEST_MAX_BYTES, 0, sa);
    /* Un solo valore di errore per chi chiama (anche per /analyze, C6387). */
    return (istanza == NULL) ? INVALID_HANDLE_VALUE : istanza;
}

/* Una richiesta di un client già collegato: controllo del client, lettura, risposta, attesa della chiusura. */
static void IyacServiUno(IYAC_CONTESTO *c, HANDLE pipe, OVERLAPPED *ov, char *request)
{
    DWORD bytes = 0;
    IYAC_JSON response;
    BOOL valid;

    c->clientSessione = 0;
    if (!IyacClientAmmesso(pipe, &c->clientSessione)) {
        return;
    }
    /* Lettura della richiesta: un messaggio solo, entro il tetto. */
    ResetEvent(ov->hEvent);
    if (!ReadFile(pipe, request, IYAC_REQUEST_MAX_BYTES, &bytes, ov)) {
        DWORD err = GetLastError();
        if (err != ERROR_IO_PENDING ||
            IyacAttendi(pipe, ov, c->stopEvent, IYAC_PIPE_IO_TIMEOUT_MS, &bytes) != IYAC_ATTESA_OK) {
            return;   /* anche ERROR_MORE_DATA: messaggio troppo grande, rifiutato */
        }
    }
    request[bytes] = '\0';

    if (!IyacJsonInit(&response, IYAC_REPORT_MAX_BYTES)) {
        return;
    }
    valid = IyacGestisci(c, request, bytes, &response);
    if (!valid) {
        response.len = 0;
        response.data[0] = '\0';
        IyacJsonRaw(&response, "{\"errore\":\"comando_non_valido\"}");
    } else {
        c->lastActivityTick = GetTickCount64();
    }

    ResetEvent(ov->hEvent);
    if (!WriteFile(pipe, response.data, (DWORD)response.len, &bytes, ov)) {
        if (GetLastError() == ERROR_IO_PENDING) {
            IyacAttendi(pipe, ov, c->stopEvent, IYAC_PIPE_IO_TIMEOUT_MS, &bytes);
        }
    }
    IyacJsonFree(&response);

    /* Si aspetta che il client chiuda (così ha letto tutto), poi si scollega. */
    ResetEvent(ov->hEvent);
    if (!ReadFile(pipe, request, 1, &bytes, ov) && GetLastError() == ERROR_IO_PENDING) {
        IyacAttendi(pipe, ov, c->stopEvent, IYAC_PIPE_IO_TIMEOUT_MS, &bytes);
    }
    SecureZeroMemory(request, IYAC_REQUEST_MAX_BYTES + 1);
}

/* Serve le connessioni finché non arriva lo stop, FINE, la scadenza o un errore. 0 = fine normale. */
DWORD IyacPipeServi(IYAC_CONTESTO *c)
{
    PSECURITY_DESCRIPTOR sd = NULL;
    SECURITY_ATTRIBUTES sa;
    OVERLAPPED ov;
    char *request;
    HANDLE pipe = INVALID_HANDLE_VALUE;
    DWORD result = ERROR_SUCCESS;

    if (!ConvertStringSecurityDescriptorToSecurityDescriptorW(IYAC_PIPE_SDDL, SDDL_REVISION_1, &sd, NULL)) {
        return GetLastError();
    }
    sa.nLength = sizeof(sa);
    sa.lpSecurityDescriptor = sd;
    sa.bInheritHandle = FALSE;

    request = (char *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, IYAC_REQUEST_MAX_BYTES + 1);
    ZeroMemory(&ov, sizeof(ov));
    ov.hEvent = CreateEventW(NULL, TRUE, FALSE, NULL);
    if (request == NULL || ov.hEvent == NULL) {
        result = ERROR_NOT_ENOUGH_MEMORY;
        goto done;
    }

    pipe = IyacCreaIstanza(&sa, TRUE);
    if (pipe == INVALID_HANDLE_VALUE) {
        /* Nome già occupato da qualcun altro: ci si ferma (nel dubbio non si serve). */
        result = GetLastError();
        goto done;
    }

    while (!c->endRequested) {
        HANDLE prossima;
        DWORD bytes = 0;
        DWORD remaining = IyacTempoRimasto(c);
        IYAC_ATTESA wait;

        if (remaining == 0) {
            break;  /* sessione scaduta o nessuna richiesta da troppo tempo */
        }

        ResetEvent(ov.hEvent);
        if (!ConnectNamedPipe(pipe, &ov)) {
            DWORD err = GetLastError();
            if (err == ERROR_IO_PENDING) {
                wait = IyacAttendi(pipe, &ov, c->stopEvent, remaining, &bytes);
                if (wait != IYAC_ATTESA_OK) {
                    if (wait == IYAC_ATTESA_ERRORE) {
                        DisconnectNamedPipe(pipe);   /* la stessa istanza torna in attesa: il nome resta nostro */
                        continue;
                    }
                    break;  /* stop del servizio o tempo scaduto */
                }
            } else if (err != ERROR_PIPE_CONNECTED) {
                DisconnectNamedPipe(pipe);
                continue;
            }
        }

        /* SC4-5: la prossima istanza nasce prima di servire questa, così nessuno può prendere il nome nel frattempo. */
        prossima = IyacCreaIstanza(&sa, FALSE);
        IyacServiUno(c, pipe, &ov, request);
        DisconnectNamedPipe(pipe);
        CloseHandle(pipe);
        pipe = prossima;
        if (pipe == INVALID_HANDLE_VALUE) {
            result = GetLastError();   /* senza un'istanza in attesa non si continua */
            break;
        }
    }

done:
    if (pipe != INVALID_HANDLE_VALUE && pipe != NULL) CloseHandle(pipe);
    if (ov.hEvent != NULL) CloseHandle(ov.hEvent);
    if (request != NULL) HeapFree(GetProcessHeap(), 0, request);
    LocalFree(sd);
    return result;
}
