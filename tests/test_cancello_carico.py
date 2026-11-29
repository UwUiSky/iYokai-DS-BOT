"""
tests/test_cancello_carico.py
=============================
Il cancello dei download e' uno solo per tutto il bot (#69): `leggi_allegato`, ticket e ModMail (`conserva`), backup
(`preparare_allegati`, `scarica_file`) e gestore degli errori. Test di carico con oggetti finti: 50 allegati insieme
non superano 4 download in volo ne' 48 MiB.
Funzioni coperte: SPEC §8.16 (D74); SICUREZZA.md §7
"""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from core import allegati_cancello as ac
from core import allegati_sicuri as al
from core.i18n import t
from tests.support.discord_fakes import fake_interaction

MIB = 1024 * 1024


class _Allegato:
    """Un allegato finto che misura quanti download sono in corso insieme e quanti byte."""

    def __init__(self, misura, size=1 * MIB, nome="a.png"):
        self.misura, self.size, self.filename, self.content_type = misura, size, nome, "image/png"
        self.read = AsyncMock(side_effect=self._leggi)

    async def _leggi(self):
        m = self.misura
        m.in_volo += 1
        m.byte += self.size
        m.massimo = max(m.massimo, m.in_volo)
        m.massimo_byte = max(m.massimo_byte, m.byte)
        await asyncio.sleep(0.01)
        m.in_volo -= 1
        m.byte -= self.size
        return b"x"


def _misura():
    return SimpleNamespace(in_volo=0, byte=0, massimo=0, massimo_byte=0)


async def test_50_allegati_insieme_mai_piu_di_4_download_e_48_mib(monkeypatch):
    monkeypatch.setattr(ac, "cancello", ac.CancelloDownload())
    m = _misura()
    allegati = [_Allegato(m, size=4 * MIB) for _ in range(50)]
    esiti = await asyncio.gather(*(ac.leggi_allegato(a) for a in allegati), return_exceptions=True)
    letti = [e for e in esiti if e == b"x"]
    respinti = [e for e in esiti if isinstance(e, ac.AllegatiSottoCarico)]
    assert len(letti) + len(respinti) == 50 and letti and respinti  # chi non ha posto non scarica nulla
    assert m.massimo <= ac.CONTEMPORANEI and m.massimo_byte <= ac.MAX_BYTE_IN_VOLO
    assert sum(a.read.await_count for a in allegati) == len(letti)  # un rifiutato non ha mai chiamato read()
    assert ac.cancello.in_attesa == 0 and ac.cancello.byte_in_volo == 0


async def test_raid_in_ticket_e_nei_log_insieme_condividono_gli_stessi_tetti(monkeypatch):
    """`conserva` (ticket) e `leggi_allegato` (comandi, log) usano lo stesso oggetto: i tetti si sommano."""
    monkeypatch.setattr(ac, "cancello", ac.CancelloDownload())
    monkeypatch.setattr(al, "cancello", ac.cancello)
    monkeypatch.setattr(al, "salva", AsyncMock(return_value=None))
    monkeypatch.setattr(al, "salva_senza_byte", AsyncMock(return_value=al.Copia(1, "a", "x", 1, "scheda", None, False)))
    m = _misura()
    allegati = [_Allegato(m, size=2 * MIB) for _ in range(40)]
    lavori = [al.conserva(a, 1, 2, 3, 4, al.ORIGINE_TICKET) for a in allegati[:20]]
    lavori += [ac.leggi_allegato(a) for a in allegati[20:]]
    await asyncio.gather(*lavori, return_exceptions=True)
    assert m.massimo <= ac.CONTEMPORANEI and m.massimo_byte <= ac.MAX_BYTE_IN_VOLO


async def test_conserva_senza_posto_non_scarica_resta_la_scheda_e_lo_dice(monkeypatch):
    monkeypatch.setattr(al, "cancello", ac.CancelloDownload(soglia_coda=0))
    scheda = al.Copia(5, "a.png", "non_verificato", 10, "scheda", None, False)
    senza_byte = AsyncMock(return_value=scheda)
    monkeypatch.setattr(al, "salva_senza_byte", senza_byte)
    salva = AsyncMock()
    monkeypatch.setattr(al, "salva", salva)
    a = _Allegato(_misura(), size=10)
    copia = await al.conserva(a, 1, 2, 3, 4, al.ORIGINE_MODMAIL)
    assert copia.sotto_carico and copia.id == 5
    a.read.assert_not_awaited()
    salva.assert_not_awaited()
    senza_byte.assert_awaited_once()


async def test_conserva_con_posto_scarica_e_non_segna_il_carico(monkeypatch):
    monkeypatch.setattr(al, "cancello", ac.CancelloDownload())
    ok = al.Copia(6, "a.png", "png", 1, "salvata", None, True)
    monkeypatch.setattr(al, "salva", AsyncMock(return_value=ok))
    a = _Allegato(_misura(), size=10)
    copia = await al.conserva(a, 1, 2, 3, 4, al.ORIGINE_TICKET)
    assert copia is ok and not copia.sotto_carico
    a.read.assert_awaited_once()


async def test_backup_dei_messaggi_senza_posto_non_scarica_e_scrive_la_riga(monkeypatch):
    from core import backup_messages_logic as bm

    monkeypatch.setattr(ac, "cancello", ac.CancelloDownload(soglia_coda=0))
    a = _Allegato(_misura(), size=10, nome="foto.png")
    file, righe = await bm.preparare_allegati([a], 1)
    a.read.assert_not_awaited()
    assert file == [] and righe == [t("allegato_non_copiato_carico_nome", "it", nome="foto.png")]


async def test_backup_scarica_file_senza_posto_non_apre_nessuna_connessione(monkeypatch):
    import aiohttp

    from core import backup_struttura_logic as bs

    monkeypatch.setattr(ac, "cancello", ac.CancelloDownload(soglia_coda=0))
    aperte = []
    monkeypatch.setattr(aiohttp, "ClientSession", lambda *a, **k: aperte.append(1))
    assert await bs.scarica_file("https://cdn.discordapp.com/attachments/1/2/a.png", 1000) is None
    assert aperte == []


async def test_il_gestore_degli_errori_dice_di_riprovare(monkeypatch):
    from discord import app_commands

    from core import premium

    monkeypatch.setattr(premium, "lingua_interazione", AsyncMock(return_value="it"))
    ix = fake_interaction()
    ix.response.is_done.return_value = False
    errore = app_commands.CommandInvokeError(SimpleNamespace(name="x"), ac.AllegatiSottoCarico("a.png"))
    await premium.handle_app_command_error(ix, errore)
    assert ix.response.send_message.await_args.args[0] == t("err_allegati_sotto_carico", "it")
