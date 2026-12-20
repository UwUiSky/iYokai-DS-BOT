"""
ac_driver/tests/test_ac_avvio.py
================================
Voce 1 di AC1 (D188): avvio del driver con Windows solo finché il torneo è aperto, riavvio con avviso
(«Riavvia ora» o 5 minuti, rimandabile una volta), il rapporto dice se il driver è partito con Windows.
Controlli statici sui sorgenti C e sugli script (qui non si compila: la prova vera è su Windows).
Funzioni coperte: SPEC D.18, D188.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import contratto as ct  # noqa: E402

AVVIO = ct.sorgente("servizio/avvio.c")
PIPE = ct.sorgente("servizio/pipe.c")
RAPPORTO = ct.sorgente("servizio/rapporto.c")
INTEST_SERVIZIO = ct.sorgente("servizio/iyac_servizio.h")
NUMERI_SERVIZIO = ct.macro(INTEST_SERVIZIO)


def test_il_servizio_cambia_solo_il_tipo_di_avvio_del_proprio_driver():
    corpo = ct.corpo_funzione(AVVIO, "IyacAvvioImposta")
    assert corpo.count("ChangeServiceConfigW") == 1
    assert "OpenServiceW(scm, IYAC_DRIVER_SERVICE_NAME, SERVICE_CHANGE_CONFIG)" in corpo
    assert "apri ? SERVICE_SYSTEM_START : SERVICE_DEMAND_START" in corpo
    # tutti gli altri campi restano come sono
    chiamata = re.search(r"ChangeServiceConfigW\((.*?)\);", corpo, flags=re.S).group(1)
    argomenti = [a.strip() for a in chiamata.split(",")]
    assert argomenti[1] == "SERVICE_NO_CHANGE" and argomenti[3] == "SERVICE_NO_CHANGE"
    assert all(a == "NULL" for a in argomenti[4:])
    for vietata in ("DeleteService", "ControlService", "CreateServiceW", "ChangeServiceConfig2"):
        assert vietata not in AVVIO


def test_prima_di_aprire_si_controlla_che_il_driver_sia_dove_lo_cerca_il_caricatore():
    corpo = ct.corpo_funzione(AVVIO, "IyacAvvioImposta")
    assert corpo.index("IyacDriverNelPercorsoDiAvvio()") < corpo.index("ChangeServiceConfigW")
    assert "\\\\drivers\\\\iyac.sys" in ct.corpo_funzione(AVVIO, "IyacDriverNelPercorsoDiAvvio")


def test_chiudere_il_torneo_rimette_su_richiesta_ma_non_azzera_i_rinvii():
    """Il conto dei rinvii è per torneo (lo toglie la PULIZIA): chiudi + apri non regala un altro rinvio (#179)."""
    corpo = ct.corpo_funzione(AVVIO, "IyacAvvioImposta")
    assert "IYAC_REG_TORNEO_APERTO, apri ? 1u : 0u" in corpo
    assert "IYAC_REG_RIAVVIO_RINVII" not in corpo and "IYAC_REG_RIAVVIO_FORZATO" not in corpo


def test_il_riavvio_e_con_avviso_forzato_solo_a_t5_e_rimandabile_una_volta():
    corpo = ct.corpo_funzione(AVVIO, "IyacAvviaConto")
    # InitiateSystemShutdownEx(macchina, messaggio, secondi, forza, riavvia, motivo)
    chiamata = re.search(r"InitiateSystemShutdownExW\((.*?)\)\s*\)", corpo, flags=re.S).group(1)
    argomenti = [a.strip() for a in chiamata.split(",")]
    assert argomenti[2] == "secondi", "il conto alla rovescia deve avere sempre un tempo"
    assert argomenti[3] == "forzato", "si chiudono i programmi solo nel riavvio forzato di T-5 (D197)"
    assert argomenti[4] == "TRUE"
    assert NUMERI_SERVIZIO["IYAC_RIAVVIO_ORA_S"] > 0, "anche «Riavvia ora» dà un avviso"
    assert NUMERI_SERVIZIO["IYAC_RIAVVIO_ATTESA_S"] == 300
    assert NUMERI_SERVIZIO["IYAC_RIAVVIO_FORZATO_S"] >= 60, "il riavvio forzato ha almeno un minuto di avviso"
    assert NUMERI_SERVIZIO["IYAC_RIAVVIO_RINVII_MAX"] == 1
    funzione = ct.corpo_funzione(AVVIO, "IyacAvvioRiavvia")
    assert funzione.index("IyacAvvioTorneoAperto()") < funzione.index("IyacAvviaConto")
    # ora e attesa mai forzati; forzato solo se il driver non è già partito con Windows
    assert "IyacAvviaConto(IYAC_RIAVVIO_ORA_S, FALSE)" in funzione and "IyacAvviaConto(IYAC_RIAVVIO_ATTESA_S, FALSE)" in funzione
    forzato = funzione[funzione.index("case IYAC_RIAVVIO_FORZATO"):funzione.index("case IYAC_RIAVVIO_RIMANDA")]
    assert forzato.index("cop.partitoConWindows") < forzato.index("IYAC_ERR_RIAVVIO_INUTILE") < forzato.index("IyacAvviaConto(IYAC_RIAVVIO_FORZATO_S, TRUE)")
    # il rinvio si conta PRIMA del nuovo conto e solo se non è già stato usato; dopo il forzato resta forzato
    rimanda = funzione[funzione.index("case IYAC_RIAVVIO_RIMANDA"):]
    assert rimanda.index("IYAC_ERR_RINVIO_USATO") < rimanda.index("IyacRegScrivi") < rimanda.index("AbortSystemShutdownW") < rimanda.index("IyacAvviaConto")
    assert "IyacAvviaConto(secondiRinvio, forzato == 1u)" in rimanda
    assert "ExitWindowsEx" not in AVVIO and "NtShutdownSystem" not in AVVIO


def test_i_comandi_di_avvio_e_riavvio_passano_dal_controllo_del_client():
    assert PIPE.index("IyacClientAmmesso(pipe, &c->clientSessione)") < PIPE.index("IyacGestisci(c, request, bytes, &response)")
    for comando in ("AVVIO apri", "AVVIO chiudi", "RIAVVIO ora", "RIAVVIO attesa", "RIAVVIO rimanda", "RIAVVIO forzato"):
        assert f'"{comando}"' in PIPE
    # confronto esatto: lunghezza uguale e memcmp, niente prefissi
    assert "len == n && memcmp(req, testo, n) == 0" in PIPE


def test_a_fine_sessione_un_driver_ad_avvio_con_windows_non_si_ferma():
    corpo = ct.corpo_funzione(ct.sorgente("servizio/driver_io.c"), "IyacDriverFerma")
    assert "SERVICE_SYSTEM_START" in corpo
    assert corpo.index("SERVICE_SYSTEM_START") < corpo.index("SERVICE_CONTROL_STOP")


def test_il_rapporto_dice_se_il_driver_e_partito_con_windows():
    assert 'IyacJsonKey(j, "copertura")' in RAPPORTO
    assert '"copertura_avvio_assente"' in RAPPORTO
    corpo = ct.corpo_funzione(AVVIO, "IyacCoperturaJson")
    for chiave in ("torneo_aperto", "tipo_avvio", "caricato_dopo_secondi", "partito_con_windows", "riavvio_necessario", "rinvii"):
        assert f'"{chiave}"' in corpo
    cop = ct.corpo_funzione(AVVIO, "IyacAvvioCopertura")
    # «partito con Windows» = StartType 1 E caricato presto (non basta uno solo dei due)
    assert "c->tipoAvvio == SERVICE_SYSTEM_START && c->caricatoDopoSecondi <= IYAC_BOOT_ENTRO_SECONDI" in cop
    assert NUMERI_SERVIZIO["IYAC_BOOT_ENTRO_SECONDI"] <= 120
    # con il torneo aperto lo start 0 è voluto: il segnale vecchio vale solo fuori dal torneo
    assert "!IyacAvvioTorneoAperto()" in ct.corpo_funzione(RAPPORTO, "IyacScriviSistema")


def test_il_driver_riferisce_il_tempo_di_caricamento_senza_indirizzi():
    driver = ct.sorgente("driver/driver.c")
    entry = ct.corpo_funzione(driver, "DriverEntry")
    assert entry.index("KeQueryInterruptTime()") < entry.index("WdfDriverCreate")
    assert "LoadTime100ns" in entry
    ioctl = ct.sorgente("driver/ioctl.c")
    ramo = ioctl[ioctl.index("case IOCTL_IYAC_GET_BOOTINFO"):]
    ramo = ramo[:ramo.index("break;\n    }")]
    assert "IyacRequireNoInput" in ramo and "STATUS_BUFFER_TOO_SMALL" in ramo and "RtlZeroMemory(&local" in ramo


def test_senza_cng_all_avvio_il_driver_parte_lo_stesso():
    entry = ct.corpo_funzione(ct.sorgente("driver/driver.c"), "DriverEntry")
    dopo = entry[entry.index("BCryptOpenAlgorithmProvider"):]
    dopo = dopo[:dopo.index("WDF_DRIVER_CONFIG_INIT")]
    assert "return" not in dopo, "un errore di CNG non deve far fallire DriverEntry"
    sha = ct.corpo_funzione(ct.sorgente("driver/driver.c"), "IyacSha256")
    assert "BCryptOpenAlgorithmProvider" in sha and "STATUS_DEVICE_NOT_READY" in sha


def test_installa_resta_su_richiesta_e_il_passaggio_ad_avvio_sta_solo_nello_script_del_torneo():
    installa = ct.sorgente("strumenti/installa.ps1")
    assert "'boot'" not in installa and "start=', 'boot'" not in installa
    assert "System32\\drivers\\iyac.sys" in installa
    torneo = ct.sorgente("strumenti/avvio_torneo.ps1")
    assert re.findall(r"'start=', '(\w+)'", torneo) == ["system", "demand"]
    assert torneo.count("iYokaiAcDrv") == 2, "lo script tocca solo il servizio del driver"
    assert "iYokaiAC'" not in torneo.replace("iYokaiAcDrv", "")
    disinstalla = ct.sorgente("strumenti/disinstalla.ps1")
    assert "System32\\drivers\\iyac.sys" in disinstalla


def test_il_progetto_del_servizio_compila_il_file_nuovo():
    proj = ct.sorgente("servizio/iyac_servizio.vcxproj")
    for sorgente in sorted((ct.RADICE / "servizio").glob("*.c")):
        assert f'<ClCompile Include="{sorgente.name}" />' in proj, f"{sorgente.name} non è nel progetto"
    for sorgente in sorted((ct.RADICE / "driver").glob("*.c")):
        assert f'<ClCompile Include="{sorgente.name}" />' in ct.sorgente("driver/iyac_driver.vcxproj"), sorgente.name


def test_il_torneo_scade_da_solo_e_il_driver_torna_su_richiesta():
    """Se il Desktop non manda mai «AVVIO chiudi», dopo IYAC_TORNEO_ORE_MAX il driver torna su richiesta (D188)."""
    assert "#define IYAC_TORNEO_ORE_MAX      72u" in INTEST_SERVIZIO
    aperto = ct.corpo_funzione(AVVIO, "IyacAvvioTorneoAperto")
    assert "IyacOraUnix() > scadenza" in aperto and "IyacAvvioImposta(FALSE, NULL, 0, 0)" in aperto
    imposta = ct.corpo_funzione(AVVIO, "IyacAvvioImposta")
    # D210: la scadenza viene dal messaggio firmato dal server, mai oltre il tetto di 72 ore
    assert "IYAC_REG_TORNEO_SCADENZA, apri ? (DWORD)scadenza : 0u" in imposta and "IYAC_TORNEO_ORE_MAX * 3600ull" in imposta
