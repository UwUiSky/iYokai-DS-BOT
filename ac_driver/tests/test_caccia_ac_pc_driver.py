"""
ac_driver/tests/test_caccia_ac_pc_driver.py
===========================================
Difetti trovati dalla caccia nel driver (AC6, #179). Il test fallisce finché il difetto c'è.
Funzioni coperte: SPEC D.18 (#179, D190)
"""

import re
from pathlib import Path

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
