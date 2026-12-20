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
    ordine = ["IyacRapportoCostruisci(", "IyacAvvioImposta(FALSE, NULL, 0, 0)", "IyacDriverFerma(", "IyacPulServizio(IYAC_DRIVER_SERVICE_NAME",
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


def _corpo(nome: str) -> str:
    inizio = PUL.index(nome)
    return PUL[inizio : PUL.index("\n}\n", inizio)]


def test_una_copia_e_nostra_per_impronta_o_per_avviso():
    file = _corpo("static void IyacPulFile(")
    assert "pe == 2" in file and "memcmp(sha, p->sha[i], 32)" in file
    assert "IYAC_PULIZIA_COPIE_MAX" in _corpo("static void IyacPulAggiungi(") and '".iyavv"' in PUL


def test_controllo_e_cancellazione_sullo_stesso_handle():
    """Il servizio è SYSTEM: niente corse col percorso (una giunzione messa dopo il controllo farebbe cancellare altro)."""
    apri = _corpo("static HANDLE IyacPulApri(")
    assert "GENERIC_READ | DELETE" in apri and "FILE_FLAG_OPEN_REPARSE_POINT | FILE_FLAG_SEQUENTIAL_SCAN" in apri
    assert ": FILE_SHARE_READ, NULL, OPEN_EXISTING" in apri                       # nessuno scrive o cancella mentre si controlla
    assert "FileAttributeTagInfo" in apri and "FILE_ATTRIBUTE_REPARSE_POINT" in apri and "IyacPulStessoPercorso(h, path)" in apri
    stesso = _corpo("static BOOL IyacPulStessoPercorso(")
    assert "GetFinalPathNameByHandleW" in stesso and "_wcsicmp(f, path) == 0" in stesso and "UNC" in stesso
    file = _corpo("static void IyacPulFile(")
    assert file.index("IyacPulApri(path, FALSE)") < file.index("IyacPulPeH(h)") < file.index("IyacPulShaH(h, sha)") < file.index("IyacPulCancellaH(h)")
    assert "IyacPulPe(path" not in PUL and "IyacPulSha(path, sha)" not in file
    cancella = _corpo("static BOOL IyacPulCancellaH(")
    assert "FILE_DISPOSITION_FLAG_DELETE | FILE_DISPOSITION_FLAG_POSIX_SEMANTICS" in cancella and "FileDispositionInfo," in cancella
    senza = ct.senza_commenti(PUL)
    assert "DeleteFileW" not in senza and "SetFileAttributesW" not in senza


def test_al_riavvio_solo_nelle_cartelle_nostre_e_le_copie_in_uso_vanno_allo_staff():
    senza = ct.senza_commenti(PUL)
    assert senza.count("MOVEFILE_DELAY_UNTIL_REBOOT") == 2                              # file installati e cartella del servizio
    assert "MOVEFILE_DELAY_UNTIL_REBOOT" in _corpo("static void IyacPulCancellaNostro(")
    assert "MOVEFILE_DELAY_UNTIL_REBOOT" in _corpo("static void IyacPulInstallati(")
    file = _corpo("static void IyacPulFile(")
    assert "MoveFileEx" not in file and "&p->nonTolte" in file and "ERROR_SHARING_VIOLATION" in file
    assert '"copie_non_tolte"' in _corpo("static void IyacPulSezione(")
    inst = _corpo("static void IyacPulInstallati(")
    assert "IyacPulCancellaNostro(p, pieno)" in inst and "FILE_ATTRIBUTE_REPARSE_POINT" in inst


def test_installa_rende_la_cartella_del_servizio_solo_per_amministratori():
    ps = ct.sorgente("strumenti/installa.ps1")
    assert "function Test-CartellaProtetta" in ps and "S-1-5-18" in ps and "S-1-5-32-544" in ps and "ReparsePoint" in ps
    assert "if (-not (Test-CartellaProtetta $destinazione)) { throw" in ps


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
    assert "if ($nostro) { $copie += $voce }" in ps          # le copie fuori dalle nostre cartelle solo elencate, mai cancellate per percorso


def test_la_domanda_a_sorpresa_si_firma_col_segreto_della_build():
    s = ct.sorgente("servizio/sessione.c")
    corpo = s[s.index("BOOL IyacDomandaComando("):]
    assert '"IYAC-DOMANDA 1\\n%llu\\n%s\\n%s"' in corpo and "IyacBuildFirma(" in corpo and "IyacVarianteCalcola(" in corpo
    assert "torneo != IYAC_BUILD_TORNEO" in corpo and "IyacNonceValido(" in corpo
    assert 'memcmp(req, "DOMANDA ", 8) == 0' in ct.sorgente("servizio/pipe.c")
