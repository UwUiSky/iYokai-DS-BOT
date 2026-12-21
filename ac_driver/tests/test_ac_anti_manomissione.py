"""
ac_driver/tests/test_ac_anti_manomissione.py
============================================
Anti-manomissione del servizio AC (#179, D164, D190, D210, D213), controlli sui sorgenti C (qui non c'è Windows): l'auto-controllo gira
all'avvio e prima di ogni comando che usa i segreti; a manomissione l'avviso si firma UNA volta con la chiave di sessione, poi chiave,
AIK e buffer segreti sono azzerati, nessuna nuova firma e il servizio si ferma. Nessuna azione distruttiva, nessun cambio di cripto, il
debugger del kernel resta solo un segnale del rapporto. La prova vera (debugger agganciato, patch del codice) è su Windows.
Funzioni coperte: SPEC D.18 (anti-manomissione del servizio).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import contratto as ct  # noqa: E402

AUTO = ct.sorgente("servizio/autocontrollo.c")
AUTO_PULITO = ct.senza_commenti(AUTO)
ANALISI = ct.senza_commenti(ct.sorgente("servizio/autocontrollo_analisi.c"))
MAIN = ct.sorgente("servizio/main.c")
PIPE = ct.sorgente("servizio/pipe.c")
RAPPORTO = ct.sorgente("servizio/rapporto.c")
CRIPTO = ct.sorgente("servizio/cripto.c")
TPM = ct.sorgente("servizio/tpm.c")
INTEST = ct.sorgente("servizio/iyac_servizio.h")
PROGETTO = ct.RADICE / "servizio" / "iyac_servizio.vcxproj"


def _corpo_da(testo: str, intestazione: str) -> str:
    """Il corpo di una funzione che contiene `{` annidati: dalla sua riga alla `}` a inizio riga."""
    i = testo.index(intestazione)
    return testo[i:testo.index("\n}\n", i)]


def test_i_nuovi_file_sono_nel_progetto_e_il_codice_ha_la_docstring():
    prog = PROGETTO.read_text(encoding="utf-8")
    assert 'ClCompile Include="autocontrollo.c"' in prog and 'ClCompile Include="autocontrollo_analisi.c"' in prog
    assert AUTO.lstrip().startswith("/*\n * ac_driver/servizio/autocontrollo.c\n")
    assert "Funzioni coperte: SPEC D.18" in AUTO[:1800]


def test_il_codice_errore_e_nuovo_e_il_contesto_tiene_lo_stato():
    numeri = ct.macro(INTEST)
    codici = [v for k, v in numeri.items() if k.startswith("IYAC_ERR_")]
    assert numeri["IYAC_ERR_MANOMESSO"] == 0x20000009 and codici.count(0x20000009) == 1
    contesto = INTEST[INTEST.index("typedef struct _IYAC_CONTESTO"):INTEST.index("} IYAC_CONTESTO;")]
    assert "DWORD manomissione;" in contesto and "char notizia[IYAC_NOTIZIA_MAX];" in contesto and "size_t notiziaLen;" in contesto


def test_il_servizio_si_controlla_all_avvio_prima_del_driver_e_di_ogni_comando():
    apri = _corpo_da(MAIN, "static BOOL IyacSessioneApri")
    assert apri.index("IyacManomissioneControlla(c, TRUE, NULL)") < apri.index("IyacDriverAvvia(")
    gestisci = _corpo_da(PIPE, "static BOOL IyacGestisci")
    primo_comando = gestisci.index('IyacComando(req, len, "TORNEO sfida")')
    assert gestisci.index("IyacManomissioneControlla(c, usaSegreti, nonceRapporto)") < primo_comando
    assert gestisci.index("IyacManomissioneRisposta(c, out)") < primo_comando


def test_i_comandi_che_usano_i_segreti_sono_quelli_giusti_e_vengono_rifiutati():
    corpo = ct.corpo_funzione(PIPE, "IyacComandoUsaSegreti")
    for prefisso in ("SESSIONE ", "ATTIVA ", "DOMANDA ", "RAPPORTO "):
        assert f'"{prefisso}"' in corpo
    for non_segreti in ("PULIZIA", "FINE", "RIAVVIO", "AVVIO", "STATO"):
        assert f'"{non_segreti}' not in corpo, "chi non usa segreti resta servito: nessun giocatore resta con il driver all'avvio"
    gestisci = _corpo_da(PIPE, "static BOOL IyacGestisci")
    assert re.search(r"if \(IyacManomissioneControlla\(c, usaSegreti, nonceRapporto\) != 0 && usaSegreti\) \{\s*IyacManomissioneRisposta\(c, out\);\s*return TRUE;", gestisci)
    assert "usaSegreti" in gestisci and "IyacNonceValido(req + 9, IYAC_NONCE_HEX_CHARS)" in gestisci


def test_l_avviso_si_firma_una_volta_poi_si_azzera_tutto():
    corpo = _corpo_da(AUTO, "DWORD IyacManomissioneControlla")
    assert corpo.index("IyacManoNotizia(c, nonceHex)") < corpo.index("IyacManoAzzera(c)")
    assert "c->manomissione == 0" in corpo   # solo alla prima volta: niente seconda firma
    notizia = _corpo_da(AUTO, "static void IyacManoNotizia")
    assert notizia.count("IyacFirmaFirma(") == 1 and "c->firma.ready" in notizia
    assert AUTO_PULITO.count("IyacFirmaFirma(") == 1
    azzera = _corpo_da(AUTO, "static void IyacManoAzzera")
    assert "IyacFirmaChiudi(&c->firma)" in azzera and "IyacTpmChiudi()" in azzera
    assert "SecureZeroMemory(c->sfidaTorneo, sizeof(c->sfidaTorneo))" in azzera and "c->sfidaValida = FALSE" in azzera


def test_dopo_la_manomissione_niente_nuova_chiave_ne_firma_della_build_ne_aik():
    nuova = _corpo_da(CRIPTO, "BOOL IyacFirmaNuova")
    assert nuova.index("IyacManomesso()") < nuova.index("IyacFirmaChiudi(f)")
    build = _corpo_da(CRIPTO, "BOOL IyacBuildFirma")
    assert build.index("IyacManomesso()") < build.index("IyacBuildSegreto[i]")
    aik = _corpo_da(TPM, "static SECURITY_STATUS IyacTpmAik")
    assert aik.index("IyacManomesso()") < aik.index("NCryptOpenStorageProvider")


def test_il_rapporto_porta_i_segnali_e_il_servizio_si_ferma_con_il_suo_codice():
    assert RAPPORTO.index("IyacManomissioneSegnali(") < RAPPORTO.index('IyacJsonKey(out, "segnali")')
    risposta = _corpo_da(AUTO, "void IyacManomissioneRisposta")
    assert "c->endRequested = TRUE" in risposta
    assert "g_contesto.manomissione != 0 ? IYAC_ERR_MANOMESSO : result" in MAIN
    prova = _corpo_da(MAIN, "static int IyacProva")
    assert prova.index("c.manomissione != 0") < prova.index("IyacJsonInit(&report")


def test_i_tre_segnali_hanno_i_nomi_attesi_e_stanno_nel_rapporto_come_gli_altri():
    for nome in ("servizio_manomesso", "debugger_utente_agganciato", "integrita_servizio_fallita"):
        assert f'"{nome}"' in ANALISI
    # stessa catena di firma del rapporto: la chiave di sessione e il formato FIRMA/CHIAVE/FORNITORE della pipe
    notizia = _corpo_da(AUTO, "static void IyacManoNotizia")
    for riga in ('"\\nFIRMA "', '"\\nCHIAVE "', 'c->firma.tpm ? "\\nFORNITORE tpm\\n" : "\\nFORNITORE software\\n"'):
        assert riga in notizia


def test_il_debugger_si_cerca_solo_sul_nostro_processo_con_i_controlli_noti():
    corpo = ct.corpo_funzione(AUTO, "IyacManoDebugger")
    assert "IsDebuggerPresent()" in corpo and "CheckRemoteDebuggerPresent(GetCurrentProcess()" in corpo
    assert corpo.count("qip(GetCurrentProcess()") == 3
    for classe in ("IYAC_PROCESS_DEBUG_PORT", "IYAC_PROCESS_DEBUG_OBJECT_HANDLE", "IYAC_PROCESS_DEBUG_FLAGS"):
        assert classe in corpo
    numeri = dict(re.findall(r"#define (IYAC_PROCESS_DEBUG_\w+)\s+(0x[0-9A-Fa-f]+|\d+)u", AUTO_PULITO))
    assert {k: int(v, 0) for k, v in numeri.items()} == {"IYAC_PROCESS_DEBUG_PORT": 7, "IYAC_PROCESS_DEBUG_OBJECT_HANDLE": 0x1E,
                                                          "IYAC_PROCESS_DEBUG_FLAGS": 0x1F}
    # le risposte passano dalle funzioni pure che non accusano su un errore
    for f in ("IyacManoPortaAgganciata(", "IyacManoOggettoAgganciato(", "IyacManoFlagsAgganciati("):
        assert f in corpo
    # lo stato del sistema (debugger del kernel, test signing) non entra: resta un segnale del rapporto
    for estraneo in ("KernelDebugger", "IOCTL_IYAC", "IyacDriverQuery", "CodeIntegrity", "SystemKernelDebuggerInformation"):
        assert estraneo not in AUTO_PULITO and estraneo not in ANALISI, estraneo
    assert 'IyacSegnale(global, "debugger_kernel_attivo")' in RAPPORTO and 'debugger_kernel_attivo' not in AUTO


def test_l_integrita_confronta_il_codice_in_memoria_col_file_senza_scrivere_nulla():
    corpo = ct.corpo_funzione(AUTO, "IyacManoIntegritaCodice")
    assert "GetModuleHandleW(NULL)" in corpo and "GetModuleFileNameW(NULL" in corpo
    assert "IMAGE_SCN_MEM_EXECUTE" in corpo and "IMAGE_SCN_MEM_WRITE" in corpo
    assert "IYAC_MANO_NON_VERIFICABILE" in corpo
    apertura = re.search(r"CreateFileW\((.*?)\);", AUTO_PULITO, flags=re.S).group(1)
    assert "GENERIC_READ" in apertura and "GENERIC_WRITE" not in apertura and "OPEN_EXISTING" in apertura
    assert "IMAGE_DIRECTORY_ENTRY_BASERELOC" in AUTO_PULITO and "IMAGE_REL_BASED_DIR64" in AUTO_PULITO and "IyacManoConfronta(" in AUTO_PULITO
    # il file non si guarda se non si legge, mai un errore diventa un'accusa: l'integrità fallisce solo con «diversa»
    misura = _corpo_da(AUTO, "static DWORD IyacManoMisura")
    assert "IyacManoIntegritaCodice() == IYAC_MANO_DIVERSA" in misura


def test_nessuna_azione_distruttiva_ne_logica_di_piattaforma():
    for nome, testo in (("autocontrollo.c", AUTO_PULITO), ("autocontrollo_analisi.c", ANALISI)):
        for vietata in ("DeleteFile", "remove(", "unlink", "ExitWindowsEx", "InitiateSystemShutdown", "InitiateShutdown", "TerminateProcess",
                        "ExitProcess", "abort(", "DeleteService", "ControlService", "MoveFileEx", "RemoveDirectory", "SetFileInformationByHandle",
                        "WriteFile", "CopyFile", "RaiseException", "DebugBreak", "__fastfail", "NtRaiseHardError", "NtTerminateProcess",
                        "RegDeleteKey", "RegDeleteValue", "RegSetValue", "ChangeServiceConfig", "BCDEdit", "wine", "Wine", "Linux", "linux",
                        "IsWow64", "GetProcAddress(GetModuleHandleW(L\"ntdll.dll\"), \"NtSetInformation"):
            assert vietata not in testo, (nome, vietata)
    # il servizio ha una sola GetProcAddress nel nuovo file: NtQueryInformationProcess (sola lettura)
    assert re.findall(r'GetProcAddress\([^,]+,\s*"(\w+)"\)', AUTO_PULITO) == ["NtQueryInformationProcess"]
    # nessun ban, nessuna segnalazione automatica a Discord: solo l'avviso nella risposta della pipe
    assert "http" not in AUTO_PULITO.lower() and "socket" not in AUTO_PULITO.lower()


def test_la_cripto_non_cambia():
    for presente in ("NCRYPT_ECDSA_P256_ALGORITHM", "BCRYPT_ECDSA_P256_ALGORITHM", "BCRYPT_ECDSA_PRIVATE_P256_MAGIC", "BCRYPT_SHA256_ALG_HANDLE"):
        assert presente in CRIPTO, presente
    for nuova in ("P384", "P521", "SHA1", "SHA512", "AES", "MD5", "BCRYPT_SHA384", "BCRYPT_SHA512"):
        assert nuova not in AUTO_PULITO and nuova not in ANALISI, nuova
    assert "Sha256" not in AUTO_PULITO or "IyacSha256(" not in AUTO_PULITO   # il nuovo codice non tocca l'impronta della build


def test_non_si_toccano_i_file_dell_utente_il_file_aperto_e_il_nostro_eseguibile():
    # l'unico file aperto da autocontrollo.c è quello restituito da GetModuleFileNameW(NULL, ...)
    assert AUTO_PULITO.count("CreateFileW(") == 1
    corpo = ct.corpo_funzione(AUTO, "IyacManoIntegritaCodice")
    assert corpo.index("GetModuleFileNameW(NULL") < corpo.index("CreateFileW(")


def test_nessun_controllo_di_hook_sulle_dll_di_sistema():
    """Antivirus e strumenti di sicurezza inseriscono hook nelle DLL di Windows: sarebbero falsi positivi. Si guarda solo il NOSTRO codice."""
    assert re.findall(r'GetModuleHandleW\((L"[^"]*"|NULL)\)', AUTO_PULITO) == ['L"ntdll.dll"', "NULL"]
