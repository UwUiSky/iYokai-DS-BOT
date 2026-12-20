"""
tests/test_caccia_ac_pc.py
==========================
Difetti trovati dalla caccia sul lato PC di iYokai AC (#179, D197, D198). Ogni test fallisce finché il difetto c'è.
Funzioni coperte: SPEC D.19, D.20 (#179)
"""

import pytest

from desktop.iyokai_desktop import ac_avvio as A
from desktop.iyokai_desktop import cartella_sicura as CS
from desktop.iyokai_desktop.servizio import ErroreServizio
from desktop.iyokai_desktop.tornei_flusso import Flusso
from tests.test_desktop_ac_avvio import NONCE, _client, _rapporto_testo

BASE = "O:BAD:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)"


# ------------------------------------------------------------------ D198: SDDL della cartella del programma
@pytest.mark.parametrize("ace", [
    "(A;;DC;;;BU)",          # SDDL «DC» = 0x2 = FILE_ADD_FILE: gli utenti creano file (DLL) nella cartella del programma elevato
    "(A;CI;DC;;;AU)",
    "(A;;RPDC;;;BU)",        # «RP» = 0x10 = FILE_WRITE_EA
])
def test_cartella_del_programma_con_diritto_di_creare_file_non_e_sicura(ace):
    """Le sigle SDDL hanno i valori di Windows (CC=0x1, DC=0x2, LC=0x4, SW=0x8, RP=0x10, WP=0x20): non quelli della tabella `_DIRITTI`."""
    assert CS.sddl_non_scrivibile_dagli_utenti(BASE + ace) is False


def test_cartella_del_programma_solo_lettura_ed_esecuzione_resta_sicura():
    """«CCLCSWRPLORC» è lettura/elenco/esecuzione: non deve bloccare la modalità torneo (oggi CC e WP valgono come scrittura)."""
    assert CS.sddl_non_scrivibile_dagli_utenti(BASE + "(A;OICI;CCSWLORC;;;BU)") is True


# ------------------------------------------------------------------ D197: fine torneo dopo una pulizia riuscita
def test_fine_torneo_si_chiude_anche_se_il_bot_non_riceve_il_rapporto_della_pulizia():
    """
    La PULIZIA riesce (il servizio si cancella), ma la POST del rapporto finale al bot fallisce (rete). La persona riprova dal popup: il
    servizio non c'è più, la PULIZIA non può riuscire mai più e il torneo resta aperto per sempre (niente riavvio, seguiti, popup fisso).
    """
    testo = _rapporto_testo(pulizia={"copie_trovate": [], "copie_non_tolte": [], "file_rimossi": 3, "al_riavvio": 0,
                                     "riavvio_necessario": True})
    ac, pipe = _client(testo, OSError("pipe non c'è più"), {"riavvio": "ok", "codice": 0, "copertura": {}},
                       OSError("pipe non c'è più"), OSError("pipe non c'è più"))

    class Srv:
        def __init__(self):
            self.prove = 0

        def ac_nonce(self):
            return NONCE

        def _chiama(self, metodo, percorso, *a, **kw):
            if percorso != "/api/ac/pulizia":
                return {}   # D210: l'autorizzazione della pulizia (qui senza messaggio: la pipe finta non la chiede)
            self.prove += 1
            if self.prove == 1:
                raise ErroreServizio("rete_non_raggiungibile")
            return {}

    srv, segnati = Srv(), []
    f = Flusso(ac, lambda: 0.0, segna=segnati.append, servizio_di=lambda: srv, seguiti={5})
    f.aggiorna([], [], [{"id": 5, "nome": "Coppa"}], None)
    with pytest.raises(Exception):
        f.conferma_fine(5)          # prima prova: pulizia fatta, rapporto perso per la rete
    try:
        f.conferma_fine(5)          # seconda prova dal popup
    except A.ErroreAc:
        pass
    assert segnati == [5] and 5 not in f.seguiti, "dopo una PULIZIA riuscita il torneo non si chiude mai più"


# ------------------------------------------------------------------ D197: riavvio finale dopo la PULIZIA
@pytest.mark.parametrize("dopo", [
    OSError("pipe chiusa"),                                              # pipe.c: dopo PULIZIA c->endRequested = TRUE, la pipe non si riapre
    {"riavvio": "errore", "codice": 0x20000001, "copertura": {}},        # avvio.c: anche vivo, la PULIZIA ha cancellato TorneoAperto -> torneo_chiuso
])
def test_dopo_la_pulizia_il_riavvio_finale_parte(dopo):
    """
    `Flusso.conferma_fine` chiede `RIAVVIO ora` DOPO la `PULIZIA`: ma la PULIZIA chiude il servizio (endRequested) e cancella
    HKLM\\SOFTWARE\\iYokai\\AC (IyacAvvioRiavvia rifiuta con IYAC_ERR_TORNEO_CHIUSO). Il riavvio finale non parte mai: errore alla persona.
    """
    testo = _rapporto_testo(pulizia={"copie_trovate": [], "copie_non_tolte": [], "file_rimossi": 3, "al_riavvio": 1,
                                     "riavvio_necessario": True})
    ac, pipe = _client(testo, dopo)

    class Srv:
        def ac_nonce(self):
            return NONCE

        def _chiama(self, *a, **kw):
            return {}

    f = Flusso(ac, lambda: 0.0, servizio_di=lambda: Srv(), seguiti={5})
    f.aggiorna([], [], [{"id": 5, "nome": "Coppa"}], None)
    assert f.conferma_fine(5) == ["pulizia", "riavvio"]


# ------------------------------------------------------------------ D198: installatore per macchina
def test_l_installatore_da_amministratore_non_lancia_file_della_cartella_dell_utente():
    """
    `TogliVecchiaInstallazionePerUtente` (setup elevato, PrivilegesRequired=admin) fa `Exec` di
    `{localappdata}\\Programs\\iYokai Desktop\\unins000.exe`: un file che ogni programma dell'utente può sostituire. Gira da amministratore.
    """
    from pathlib import Path
    import re

    iss = (Path(__file__).resolve().parents[1] / "desktop" / "costruzione" / "iyokai-desktop.iss").read_text(encoding="utf-8")
    assert re.search(r"PrivilegesRequired\s*=\s*admin", iss)
    corpo = iss.split("procedure TogliVecchiaInstallazionePerUtente", 1)[1].split("\nend;", 1)[0]
    assert not ("{localappdata}" in corpo and re.search(r"\bExec\s*\(", corpo)), "eseguibile preso da %LOCALAPPDATA% lanciato da amministratore"
