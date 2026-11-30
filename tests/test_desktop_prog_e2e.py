"""
tests/test_desktop_prog_e2e.py
==============================
Blocco DK0 (#108): il programma vero (libreria e servizio) contro l'interfaccia vera (aiohttp, PostgreSQL): collegamento con
codice breve, elenco dispositivi, riepilogo con ETag, revoca. Prova che i due lati parlano lo stesso protocollo.
"""

import asyncio
from threading import Event

from core import desktop_logic as dl
from desktop.iyokai_desktop import libreria
from desktop.iyokai_desktop.impostazioni import Impostazioni
from tests.test_desktop_api import ME, mondo  # noqa: F401 - `mondo` è una fixture


async def test_collegamento_completo_dal_programma_all_interfaccia(mondo, tmp_path, monkeypatch):
    monkeypatch.setattr("core.desktop_api.avvisa_nuovo_dispositivo", lambda *a: asyncio.sleep(0, True))
    base = str(mondo.client.make_url("")).rstrip("/")
    i = Impostazioni(tmp_path, None)
    i.imposta_servizio(base)
    programma = libreria.Programma(i)
    visto = asyncio.get_running_loop().create_future()
    loop = asyncio.get_running_loop()

    def mostra(codice, secondi):
        loop.call_soon_threadsafe(visto.set_result, codice)

    lavoro = asyncio.create_task(asyncio.to_thread(programma.accoppia, "PC di prova", mostra, Event()))
    codice = await asyncio.wait_for(visto, 10)
    assert not i.codice()  # finché la persona non scrive il codice, il programma non ha nulla
    esito, nome, _ = await mondo.repo.completa_accoppiamento(ME, dl.impronta_codice(dl.normalizza_codice(codice)))
    assert (esito, nome) == ("ok", "PC di prova")
    assert await asyncio.wait_for(lavoro, 20) == "PC di prova"
    assert i.codice().startswith("dsk_")

    # Con il codice appena nato il programma parla con l'interfaccia.
    elenco = await asyncio.to_thread(programma.dispositivi)
    assert [(d["nome"], d["questo"]) for d in elenco] == [("Programma", False), ("PC di prova", True)]
    primo = await asyncio.to_thread(programma.riepilogo)
    assert primo["api"] == 2 and primo["dispositivi"] == 2 and primo["server"][0]["nome"] == "Casa"
    etag_prima = programma._etag
    assert await asyncio.to_thread(programma.riepilogo) == primo and programma._etag == etag_prima  # 304: stesso riepilogo
    await mondo.repo.imposta_menzioni(ME, True)
    assert (await asyncio.to_thread(programma.riepilogo))["avvisi"] is True and programma._etag != etag_prima

    # Il programma scollega se stesso dall'elenco e il codice smette di valere.
    await asyncio.to_thread(programma.revoca_dispositivo, [d["id"] for d in elenco if d["questo"]][0])
    try:
        await asyncio.to_thread(programma.dispositivi)
        raise AssertionError("il codice revocato non doveva funzionare")
    except Exception as errore:  # noqa: BLE001
        assert getattr(errore, "codice", None) == "token_non_valido"
