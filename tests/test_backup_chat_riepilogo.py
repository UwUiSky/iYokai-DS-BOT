"""
tests/test_backup_chat_riepilogo.py
===================================
Il riepilogo della ricarica di una chat passa da `_esegui` e arriva nel canale nella lingua del server (#173 voce 3).
"""
import pytest

import cogs.utility.backup as bk
from core.backup_messages_logic import RiepilogoChat


class _Canale:
    def __init__(self):
        self.inviati = []

    async def send(self, testo):
        self.inviati.append(testo)


async def _esegui(monkeypatch, riepilogo, lingua):
    stati = []

    async def chiudi(cid, stato):
        stati.append(stato)

    monkeypatch.setattr(bk.backup_struttura_repo, "chiudi_caricamento", chiudi)
    canale = _Canale()

    async def lavoro(avanza):
        return riepilogo

    await bk.BackupCog(bot=None)._esegui(lavoro, None, 1, canale, lingua)
    return stati, canale.inviati


@pytest.mark.asyncio
async def test_il_riepilogo_arriva_nel_canale_e_il_lavoro_finisce(monkeypatch):
    stati, inviati = await _esegui(monkeypatch, RiepilogoChat(copiati=42, saltati=2, falliti=1, allegati_come_scheda=3), "it")
    assert stati == ["finito"]
    assert "42" in inviati[0] and "interrotto da un errore" not in inviati[0]
    assert "Vuoti, saltati: 2" in inviati[0] and "Non inviati: 1" in inviati[0]


@pytest.mark.asyncio
async def test_il_riepilogo_segue_la_lingua_del_server(monkeypatch):
    _stati, inviati = await _esegui(monkeypatch, RiepilogoChat(copiati=5, annullato=True), "en-US")
    assert "5" in inviati[0]
    assert "Vuoti" not in inviati[0] and "annullata" not in inviati[0]
    assert "cancel" in inviati[0].lower()


def test_testo_senza_lingua_resta_in_italiano():
    assert "Messaggi ricaricati: 7" in RiepilogoChat(copiati=7).testo()
