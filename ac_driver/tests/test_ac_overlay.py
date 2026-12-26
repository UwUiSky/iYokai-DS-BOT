"""
ac_driver/tests/test_ac_overlay.py
==================================
Voce 5 di AC1 (D188): overlay nascosti. Il servizio, solo a torneo aperto, fa l'inventario delle finestre di altri
processi sopra il gioco (affinità di visualizzazione, trasparenza, copertura) e cerca chi tiene un handle sugli
oggetti di comunicazione degli overlay noti. L'elenco degli overlay sta in un file di dati, non nel codice.
La parte pura (`overlay_analisi.c`) gira davvero con gcc; il resto è controllo statico dei sorgenti.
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

OV = ct.sorgente("servizio/overlay.c")
DATI = ct.RADICE / "servizio" / "dati" / "overlay_noti.txt"
ANALISI_C = ct.RADICE / "servizio" / "overlay_analisi.c"

PROVA = r'''
#include <stdio.h>
#include <string.h>
#include "%(analisi)s"

int main(void) {
    static IYAC_OV_DATI d;
    static char file[65536]; FILE *f = fopen("%(dati)s", "rb"); unsigned n;
    long gioco[4] = {0, 0, 1920, 1080}, a[4];
    if (!f) return 2;
    n = (unsigned)fread(file, 1, sizeof(file), f); fclose(f);
    IyacOverlayCarica(file, n, &d);
    printf("1 %%u %%u %%u\n", d.nProgrammi, d.nOggetti, d.righeScartate);
    printf("2 %%d %%d %%d\n", IyacOverlayProgrammaNoto(&d, "Discord.exe") >= 0, IyacOverlayProgrammaNoto(&d, "cheat.exe"), IyacOverlayCercaNome(&d, "steam") >= 0);
    printf("3 %%d %%d %%d %%d\n", IyacOverlayCorrisponde("Discord*", "DiscordOverlay_x"), IyacOverlayCorrisponde("a?c", "ABC"), IyacOverlayCorrisponde("a*b*c", "axxbyyc"), IyacOverlayCorrisponde("abc", "abcd"));
    { const char *t = "programma|x|a.exe\noggetto|x|sezione|S*\nbaubau\noggetto|x|boh|S\nprogramma||b.exe\noggetto|x|pipe|\n# commento\n\n";
      IyacOverlayCarica(t, (unsigned)strlen(t), &d);
      printf("4 %%u %%u %%u\n", d.nProgrammi, d.nOggetti, d.righeScartate); }
    { char grande[20000]; unsigned i, l = 0;
      for (i = 0; i < 300; i++) l += (unsigned)sprintf(grande + l, "oggetto|x|sezione|M%%u\n", i);
      IyacOverlayCarica(grande, l, &d);
      printf("5 %%u\n", d.nOggetti); }
    a[0] = 0; a[1] = 0; a[2] = 1920; a[3] = 1080; printf("6 %%u ", IyacOverlayCopertura(a, gioco));
    a[2] = 960; printf("%%u ", IyacOverlayCopertura(a, gioco));
    a[0] = 2000; a[2] = 2500; printf("%%u\n", IyacOverlayCopertura(a, gioco));
    { long vuoto[4] = {0, 0, 0, 0}; a[0] = 0; a[2] = 100; printf("7 %%u\n", IyacOverlayCopertura(a, vuoto)); }
    printf("8 %%u %%u %%u %%u\n",
        IyacOverlayGiudicaFinestra(IYAC_OV_F_ESCLUSA_CATTURA | IYAC_OV_F_COPRE_GIOCO),
        IyacOverlayGiudicaFinestra(IYAC_OV_F_ESCLUSA_CATTURA),
        IyacOverlayGiudicaFinestra(IYAC_OV_F_TRASPARENTE | IYAC_OV_F_COPRE_GIOCO | IYAC_OV_F_IN_PRIMO_PIANO),
        IyacOverlayGiudicaFinestra(IYAC_OV_F_TRASPARENTE | IYAC_OV_F_COPRE_GIOCO | IYAC_OV_F_IN_PRIMO_PIANO | IYAC_OV_F_PROGRAMMA_NOTO));
    /* esclusa dalla cattura resta un segnale anche per un programma noto */
    printf("9 %%u\n", IyacOverlayGiudicaFinestra(IYAC_OV_F_ESCLUSA_CATTURA | IYAC_OV_F_COPRE_GIOCO | IYAC_OV_F_PROGRAMMA_NOTO));
    return 0;
}
''' % {"analisi": ANALISI_C.as_posix(), "dati": DATI.as_posix()}  # barre in avanti: niente «\\i» nelle stringhe C su Windows


@pytest.fixture(scope="module")
def esito() -> dict[str, list[str]]:
    if cc.GCC is None:
        pytest.skip("gcc non installato")
    righe = cc.esegui_nativo(PROVA).split("\n")
    return {r.split()[0]: r.split()[1:] for r in righe if r.strip()}


def test_il_file_dei_dati_si_legge_senza_scarti(esito):
    programmi, oggetti, scartate = (int(x) for x in esito["1"])
    assert programmi >= 6 and oggetti >= 8 and scartate == 0


def test_programmi_noti_e_modelli_con_jolly(esito):
    assert esito["2"] == ["1", "-1", "1"]
    assert esito["3"] == ["1", "1", "1", "0"]


def test_righe_sbagliate_si_scartano_e_si_contano(esito):
    # buone: 1 programma, 1 oggetto; scartate: «baubau», tipo sconosciuto, nome vuoto, modello vuoto
    assert esito["4"] == ["1", "1", "4"]


def test_i_tetti_valgono(esito):
    assert esito["5"] == ["64"]


def test_copertura_della_finestra_sul_gioco(esito):
    assert esito["6"] == ["100", "50", "0"]
    assert esito["7"] == ["0"]


def test_giudizio_sulla_finestra(esito):
    # esclusa sul gioco (1), esclusa altrove (2), trasparente sul gioco non nota (4), idem ma di un programma noto (0)
    assert esito["8"] == ["1", "2", "4", "0"]
    assert esito["9"] == ["1"]


# ---------------------------------------------------------------- sorgenti

def test_i_nomi_degli_overlay_stanno_nel_file_dei_dati_non_nel_codice():
    codice = ct.senza_commenti(OV) + ct.senza_commenti(ct.sorgente("servizio/overlay_analisi.c"))
    for nome in ("discord", "steam", "medal", "overwolf", "nvidia"):
        assert nome not in codice.lower(), nome
    testo = DATI.read_text(encoding="utf-8")
    for nome in ("discord", "steam", "medal", "gamebar", "overwolf"):
        assert f"programma|{nome}|" in testo
    assert "PROVVISORI" in testo


def test_il_servizio_non_guarda_dentro_i_processi_altrui():
    testo = ct.senza_commenti(OV)
    for vietato in ("ReadProcessMemory", "PROCESS_VM_", "PROCESS_ALL_ACCESS", "DuplicateHandle", "WriteProcessMemory",
                    "SetWindowDisplayAffinity", "GetWindowTextW", "GetWindowTextA", "SetWindowPos", "PostMessage", "SendMessage"):
        assert vietato not in testo, vietato
    assert "PROCESS_QUERY_LIMITED_INFORMATION" in testo
    # Finestre e affinità le guarda iYokai Desktop nella sessione dell'utente (desktop/iyokai_desktop/ac_overlay.py, D197).
    desktop = (ct.RADICE.parent / "desktop" / "iyokai_desktop" / "ac_overlay.py").read_text(encoding="utf-8")
    for vietato in ("ReadProcessMemory", "WriteProcessMemory", "SetWindowDisplayAffinity", "GetWindowTextW", "SetWindowPos",
                    "PostMessage", "SendMessage", "DuplicateHandle", "GetDIBits", "BitBlt"):
        assert vietato not in desktop, vietato
    assert "GetWindowDisplayAffinity" in desktop and "0x1000" in desktop       # PROCESS_QUERY_LIMITED_INFORMATION


def test_tutto_parte_solo_a_torneo_aperto():
    assert "IyacAvvioTorneoAperto" in ct.corpo_funzione(OV, "IyacOverlayCampiona")
    assert "IyacAvvioTorneoAperto" in ct.corpo_funzione(OV, "IyacOverlayScrivi")
    assert "IyacOverlayCampiona" in ct.corpo_funzione(ct.sorgente("servizio/campionatore.c"), "IyacCampionatoreFilo")


def test_gli_oggetti_si_aprono_con_permessi_minimi_e_si_chiudono():
    scansione = ct.corpo_funzione(OV, "IyacOvScansioneOggetti")
    assert "CloseHandle(aperti[d])" in scansione and "HeapFree(GetProcessHeap(), 0, tab)" in scansione
    # La tabella si legge dopo aver aperto gli oggetti: letta prima, i nostri handle non ci sono e nessuno si riconosce mai.
    assert scansione.index("IyacOvApri(") < scansione.index("IyacOvTabellaHandle(")
    apri = ct.corpo_funzione(OV, "IyacOvApri")
    assert "apri(h, 0, &oa)" in apri                     # nessun permesso richiesto: serve solo l'indirizzo dell'oggetto
    assert "IYAC_OV_TABELLA_MAX" in OV and "IYAC_OV_TROVATI_MAX" in OV


def test_chi_tiene_l_oggetto_e_estraneo_solo_se_non_e_overlay_ne_gioco():
    corpo = ct.corpo_funzione(OV, "IyacOvProprietari")
    assert "pid == g_ov.giocoPid" in corpo and "IyacOverlayProgrammaNoto" in corpo
    assert "pid == 4" in corpo and "pid == mio" in corpo
    assert "estraneo[k] = FALSE" in corpo                 # processo protetto: non è un'accusa


def test_comando_gioco_e_rapporto():
    pipe = ct.sorgente("servizio/pipe.c")
    assert 'memcmp(req, "GIOCO ", 6)' in pipe and "IyacOverlayImpostaGioco(pid)" in pipe
    assert "0x3FFFFFFFu" in pipe                          # tetto sul numero
    assert "IyacScriviOverlay(out, &global)" in ct.sorgente("servizio/rapporto.c")
    for nome in ("overlay_toccato_da_estraneo", "overlay_dati_assenti", "gioco_non_indicato"):
        assert nome in OV


def test_installatore_e_progetti():
    assert "overlay_noti" in (ct.RADICE / "strumenti" / "installa.ps1").read_text(encoding="utf-8")
    proj = (ct.RADICE / "servizio" / "iyac_servizio.vcxproj").read_text(encoding="utf-8")
    assert "overlay.c" in proj and "overlay_analisi.c" in proj and "dwmapi.lib" in proj
