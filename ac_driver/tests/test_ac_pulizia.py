"""
ac_driver/tests/test_ac_pulizia.py
==================================
Comando PULIZIA (D197): via driver, servizio, file, registro e chiave del torneo; copie sui dischi fissi cercate con un tetto di
tempo, senza giunzioni, cancellate (o al riavvio) e messe nel rapporto finale firmato. Funzioni coperte: SPEC D.18 (#179, D197).
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import contratto as ct  # noqa: E402

PUL = ct.sorgente("servizio/pulizia.c")


def test_il_rapporto_si_scrive_prima_di_togliere_i_file_e_si_firma_dopo():
    corpo = PUL[PUL.index("BOOL IyacPuliziaComando("):]
    ordine = ["IyacRapportoCostruisci(", "IyacAvvioImposta(FALSE)", "IyacDriverFerma(", "IyacPulServizio(IYAC_DRIVER_SERVICE_NAME",
              "IyacPulInstallati(", "IyacPulDischi(", "IyacAvvioPulisciRegistro()", "IyacFirmaCancellaVecchia()",
              "IyacPulServizio(IYAC_SERVICE_NAME", "IyacFirmaFirma(", "IyacFirmaChiudi(&c->firma)", "c->endRequested = TRUE"]
    posizioni = [corpo.index(x) for x in ordine]
    assert posizioni == sorted(posizioni)
    assert '"pulizia"' in corpo and "\\nFIRMA " in corpo


def test_la_ricerca_ha_un_tetto_e_non_segue_giunzioni():
    disco = ct.corpo_funzione(PUL, "IyacPulDisco")
    assert "FILE_ATTRIBUTE_REPARSE_POINT" in disco and "p->scadenza" in disco and "tempoScaduto" in disco
    assert "IyacPulDisco(" not in disco.split("{", 1)[1]                               # pila esplicita, niente ricorsione
    assert "DRIVE_FIXED" in ct.corpo_funzione(PUL, "IyacPulDischi")
    assert "IYAC_PULIZIA_FILE_MAX_BYTES" in ct.corpo_funzione(PUL, "IyacPulFile")


def test_una_copia_e_nostra_per_impronta_o_per_avviso_e_il_file_in_uso_va_al_riavvio():
    file = ct.corpo_funzione(PUL, "IyacPulFile")
    assert "pe == 2" in file and "memcmp(sha, p->sha[i], 32)" in file and "IYAC_PULIZIA_COPIE_MAX" in file
    assert '".iyavv"' in PUL
    assert "MOVEFILE_DELAY_UNTIL_REBOOT" in ct.corpo_funzione(PUL, "IyacPulCancella")


def test_il_nome_dell_utente_non_esce():
    corpo = ct.corpo_funzione(PUL, "IyacPulPercorso")
    assert 'L"\\\\Users\\\\"' in corpo and "L'*'" in corpo and "IYAC_PUL_PERCORSO_RAPP" in corpo


def test_dopo_la_pulizia_il_registro_non_si_ricrea():
    avvio = ct.sorgente("servizio/avvio.c")
    assert "if (g_registroPulito)" in ct.corpo_funzione(avvio, "IyacRegScrivi")
    assert "g_registroPulito = TRUE" in ct.corpo_funzione(avvio, "IyacAvvioPulisciRegistro")


def test_disinstalla_fa_lo_stesso_a_mano():
    ps = ct.sorgente("strumenti/disinstalla.ps1")
    for pezzo in ("sc.exe", "delete", "HKLM:\\SOFTWARE\\iYokai\\AC", "iYokaiAC-firma-rapporti", "ReparsePoint", "DriveType = 3",
                  ".iyavv", "MoveFileEx", "AddMinutes($Minuti)"):
        assert pezzo in ps, pezzo


def test_la_domanda_a_sorpresa_si_firma_col_segreto_della_build():
    s = ct.sorgente("servizio/sessione.c")
    corpo = s[s.index("BOOL IyacDomandaComando("):]
    assert '"IYAC-DOMANDA 1\\n%llu\\n%s\\n%s"' in corpo and "IyacBuildFirma(" in corpo and "IyacVarianteCalcola(" in corpo
    assert "torneo != IYAC_BUILD_TORNEO" in corpo and "IyacNonceValido(" in corpo
    assert 'memcmp(req, "DOMANDA ", 8) == 0' in ct.sorgente("servizio/pipe.c")
