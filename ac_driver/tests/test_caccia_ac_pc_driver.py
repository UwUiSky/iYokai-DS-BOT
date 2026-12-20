"""
ac_driver/tests/test_caccia_ac_pc_driver.py
===========================================
Difetti trovati dalla caccia nel driver (AC6, #179). Il test fallisce finché il difetto c'è.
Funzioni coperte: SPEC D.18 (#179, D190)
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import contratto as ct  # noqa: E402

IOMMU = Path(__file__).resolve().parents[1] / "driver" / "iommu.c"


def test_amd_legge_il_registro_eventi_e_non_il_buffer_dei_comandi():
    """
    AMD IOMMU (spec 48882, Linux amd_iommu_types.h): 0x2000/0x2008 = testa/coda del BUFFER DEI COMANDI; il registro eventi è a
    0x2010 (testa) e 0x2018 (coda). Oggi EventHead/EventTail leggono 0x2000/0x2008: la coda si muove a ogni invalidazione di Windows
    e `eventi_amd_mossi` (dma.c) sale su ogni PC AMD con l'IOMMU acceso, mentre gli eventi veri non si vedono mai.
    """
    testo = IOMMU.read_text(encoding="utf-8")
    testa = re.search(r"EventHead\s*=\s*IyacIommuReg\(mapped,\s*(0x[0-9A-Fa-f]+)\)", testo).group(1)
    coda = re.search(r"EventTail\s*=\s*IyacIommuReg\(mapped,\s*(0x[0-9A-Fa-f]+)\)", testo).group(1)
    assert (int(testa, 16), int(coda, 16)) == (0x2010, 0x2018)


# ------------------------------------------------------------------ avvio.c e pulizia.c (#179, voce 9)
def _servizio(nome):
    return ct.sorgente("servizio/" + nome)


def test_chiudi_e_apri_non_azzerano_i_rinvii_del_torneo():
    corpo = ct.corpo_funzione(_servizio("avvio.c"), "IyacAvvioImposta")
    assert "IYAC_REG_RIAVVIO_RINVII" not in corpo


def test_dopo_shutdown_a_il_servizio_riprogramma_il_riavvio_forzato():
    avvio = _servizio("avvio.c")
    conto = ct.corpo_funzione(avvio, "IyacAvviaConto")
    assert "g_forzatoScade" in conto and "GetTickCount64" in conto           # il servizio ricorda quando doveva partire
    vigila = ct.corpo_funzione(avvio, "IyacAvvioVigila")
    assert "IyacAvvioTorneoAperto()" in vigila and "partitoConWindows" in vigila
    assert "IyacAvviaConto(IYAC_RIAVVIO_FORZATO_S, TRUE)" in vigila
    assert "IYAC_RIAVVIO_RIPROGRAMMA_MAX" in vigila                           # mai un ciclo infinito di riavvii
    assert "IyacAvvioVigila(g_driver)" in ct.corpo_funzione(_servizio("campionatore.c"), "IyacCampionatoreFilo")
    assert "IyacAvvioVigila" in _servizio("iyac_servizio.h")


def test_la_pulizia_ferma_i_fili_input_e_dma_prima_del_driver():
    sorgente = _servizio("pulizia.c")
    corpo = sorgente[sorgente.index("BOOL IyacPuliziaComando"):]   # `corpo_funzione` si ferma al primo blocco annidato
    assert corpo.index("IyacSmmFerma()") < corpo.index("IyacInputFerma()") < corpo.index("IyacDmaFerma()") < corpo.index("IyacCampionatoreFerma()")
    assert corpo.index("IyacDmaFerma()") < corpo.index("IyacAvvioImposta(FALSE, NULL, 0, 0)")
