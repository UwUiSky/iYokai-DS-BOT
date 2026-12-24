"""
ac_driver/tests/test_ac_bit_driver.py
=====================================
I due bit nuovi del driver arrivano allo staff: IYAC_PROBE_BAR_OUT_OF_RESOURCES nella sonda diventa il segnale
«bar_fuori_risorse», IYAC_LOG_SYSTEM_VOLUME assente nel registro diventa «registro_senza_volume_sistema». Le righe
dell'intestazione sono le stesse del ramo del driver (nessun conflitto all'unione).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import contratto as ct  # noqa: E402

IOCTL_H = ct.sorgente("include/iyac_ioctl.h")
PROGETTO = ct.RADICE.parent


def test_le_righe_dell_intestazione_sono_quelle_del_driver():
    righe = IOCTL_H.splitlines()
    assert "#define IYAC_LOG_SYSTEM_VOLUME      0x10u   /* volume di sistema risolto da \\SystemRoot; senza, ogni immagine " \
           "di utente su un volume si registra */" in righe
    assert "#define IYAC_PROBE_BAR_OUT_OF_RESOURCES 0x0200u  /* un BAR fuori dalle risorse date da Windows a QUESTO dispositivo" in righe
    n = ct.macro(IOCTL_H)
    assert n["IYAC_LOG_SYSTEM_VOLUME"] == 0x10 and n["IYAC_PROBE_BAR_OUT_OF_RESOURCES"] == 0x0200
    assert n["IYAC_PROBE_BAR_OUT_OF_RESOURCES"] not in {v for k, v in n.items() if k.startswith("IYAC_PROBE_") and
                                                         k != "IYAC_PROBE_BAR_OUT_OF_RESOURCES" and "ALLOW" not in k}


def test_il_servizio_trasforma_i_bit_in_segnali():
    sonda = ct.corpo_funzione(ct.sorgente("servizio/pcie.c"), "IyacSondaFunzione")
    assert 'if (out.Flags & IYAC_PROBE_BAR_OUT_OF_RESOURCES) IyacAggiungiSegnale(segnali, n, max, "bar_fuori_risorse");' in sonda
    eventi = ct.sorgente("servizio/eventi.c")
    assert "g_stato.volumeSistema = (out->Flags & IYAC_LOG_SYSTEM_VOLUME) != 0;" in ct.corpo_funzione(eventi, "IyacEventiAggiorna")
    assert 'IyacJsonKey(j, "volume_sistema"); IyacJsonBool(j, s->volumeSistema);' in eventi
    registro = ct.corpo_funzione(ct.sorgente("servizio/rapporto.c"), "IyacScriviRegistro")
    assert 'else if (!s.volumeSistema) IyacSegnale(global, "registro_senza_volume_sistema");' in registro


def test_il_server_conosce_i_segnali_e_il_campo():
    sys.path.insert(0, str(PROGETTO))
    from core import ac_rapporto_logic as R
    from core import ac_rischio_logic as K

    assert K.SEGNALI["bar_fuori_risorse"][0] >= K.SOGLIA_AVVISO          # da solo è già un avviso per lo staff
    assert 0 < K.SEGNALI["registro_senza_volume_sistema"][0] < K.SOGLIA_AVVISO   # può essere un guasto: pesa con gli altri
    assert R._SPEC["registro"]["volume_sistema"] == "b"
    for cartella in filter(Path.is_dir, (PROGETTO / "locales").iterdir()):
        testi = json.loads((cartella / "testi.json").read_text(encoding="utf-8"))
        assert testi["ac_segnale_bar_fuori_risorse"] and testi["ac_segnale_registro_senza_volume_sistema"], cartella.name
