"""
tests/test_tornei_spazio_cog.py
===============================
I comandi nuovi di `/admin-torneo` (D167): `spazio` (modulo con i cinque campi, permesso riletto all'invio, mai chiave né segreto nelle risposte),
`impostazioni` (microfono e giorni di revisione), `match crea` con squadre e orario previsto, `match visione` con link a tempo.
"""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from cogs.tornei import tornei as cog
from core import ac_dettagli_servizio, ac_spazio_servizio as SV
from core import iyokai_ac_servizio as S
from core.iyokai_ac_logic import ErroreAC
from core.repositories.tornei_repo import TorneiRepository
from tests.test_tornei_cog import G, U, _cog, _i

SEGRETO = "segretissimo-di-prova-0123456789"
I1, I2, I3 = 111111111111111111, 222222222222222222, 333333333333333333


@pytest.fixture
def repo(clean_db, monkeypatch):
    r = TorneiRepository(pool_provider=lambda: clean_db)
    for modulo in (S, cog, SV, ac_dettagli_servizio):
        monkeypatch.setattr(modulo, "repo", r)
    return r


def _modulo(valori: dict, manage=True):
    m = cog._ModuloSpazio("it")
    for nome, v in valori.items():
        getattr(m, nome)._value = v
    i = _i()
    i.user.guild_permissions.manage_guild = manage
    return m, i


CAMPI = {"endpoint": "s3.esempio.org", "regione": "auto", "bucket": "registrazioni", "chiave": "AKIATESTTESTTEST", "segreto": SEGRETO}


async def test_il_comando_spazio_apre_il_modulo_mostra_lo_stato_e_toglie(repo, monkeypatch):
    i = _i()
    i.response.send_modal = AsyncMock()
    await _cog().spazio.callback(_cog(), i)
    assert isinstance(i.response.send_modal.call_args.args[0], cog._ModuloSpazio)
    assert len(i.response.send_modal.call_args.args[0].children) == 5  # il tetto di Discord: cinque campi
    i = _i()
    await _cog().spazio.callback(_cog(), i, "stato")
    assert "Nessuno spazio" in i.response.send_message.call_args.args[0]
    await repo.salva_spazio(G, "s3.esempio.org", "auto", "reg", "cifrata-chiave", "cifrata-segreto", True, True, U)
    i = _i()
    await _cog().spazio.callback(_cog(), i, "stato")
    testo = i.response.send_message.call_args.args[0]
    assert "s3.esempio.org" in testo and "reg" in testo and "cifrata" not in testo and "riuscita" in testo
    i = _i()
    await _cog().spazio.callback(_cog(), i, "togli")
    assert await repo.spazio(G) is None and "Spazio tolto" in i.response.send_message.call_args.args[0]
    i = _i()
    await _cog().spazio.callback(_cog(), i, "boh")
    assert "ac_regola_non_valida" not in i.response.send_message.call_args.args[0]  # un testo vero, non la chiave


async def test_il_modulo_rilegge_il_permesso_e_non_rimanda_i_segreti(repo, monkeypatch):
    chiamate = []

    async def finta(guild_id, user_id, *campi):
        chiamate.append((guild_id, user_id, campi))
        return {"impostato": True, "endpoint": "s3.esempio.org", "regione": "auto", "bucket": "registrazioni", "provato_ok": True, "vincola": True}

    monkeypatch.setattr(SV, "imposta_spazio", finta)
    m, i = _modulo(CAMPI, manage=False)
    await m.on_submit(i)
    assert chiamate == [] and "Solo chi può gestire" in i.response.send_message.call_args.args[0]
    m, i = _modulo(CAMPI)
    await m.on_submit(i)
    assert chiamate[0][2] == tuple(CAMPI.values())
    risposta = i.followup.send.call_args.args[0]
    assert "s3.esempio.org" in risposta and SEGRETO not in risposta and CAMPI["chiave"] not in risposta
    assert i.followup.send.call_args.kwargs["ephemeral"] is True and i.response.defer.await_count == 1


async def test_il_modulo_dice_perche_la_prova_e_fallita(repo, monkeypatch):
    async def rifiuta(*_):
        raise ErroreAC("ac_spazio_prova_fallita")

    monkeypatch.setattr(SV, "imposta_spazio", rifiuta)
    m, i = _modulo(CAMPI)
    await m.on_submit(i)
    assert "prova di collegamento non è riuscita" in i.followup.send.call_args.args[0]


async def test_impostazioni_del_torneo(repo):
    t = await S.crea_torneo(G, 1, "Coppa", "CS2")
    i = _i()
    await _cog().impostazioni.callback(_cog(), i, t["id"], "Vietato ", 12)
    assert "vietato" in i.response.send_message.call_args.args[0] and "12" in i.response.send_message.call_args.args[0]
    riga = await repo.torneo(t["id"])
    assert (riga["microfono"], riga["revisione_giorni"]) == ("vietato", 12)
    i = _i()
    await _cog().impostazioni.callback(_cog(), i, t["id"], "forse", None)
    assert (await repo.torneo(t["id"]))["microfono"] == "vietato" and i.response.send_message.call_args.kwargs["ephemeral"] is True


async def test_match_crea_con_squadre_e_orario(repo):
    t = await S.crea_torneo(G, 1, "Coppa", "CS2")
    await S.imposta_stato(t["id"], G, "aperto")
    for u in (I1, I2, I3):
        await S.iscrivi(t["id"], G, u)
    i = _i()
    await _cog().match_crea.callback(_cog(), i, t["id"], "Finale", f"<@{I1}> <@{I2}> | {I3}", (datetime.now(timezone.utc) + timedelta(days=10)).strftime("%Y-%m-%d 10:00"))
    m = (await repo.match_del_torneo(t["id"]))[0]
    assert await repo.squadre_match(m["id"]) == {I1: 1, I2: 1, I3: 2} and m["previsto_il"].astimezone(timezone.utc).hour == 10
    i = _i()
    await _cog().match_crea.callback(_cog(), i, t["id"], "Altro", f"{I1} {I2}", "domani")
    assert len(await repo.match_del_torneo(t["id"])) == 1 and "orario non è valido" in i.response.send_message.call_args.args[0]
    i = _i()
    await _cog().match_crea.callback(_cog(), i, t["id"], "Doppio", f"{I1} | {I1}", "")
    assert len(await repo.match_del_torneo(t["id"])) == 1


async def test_visione_mostra_quattro_link_per_volta(repo, monkeypatch):
    t = await S.crea_torneo(G, 1, "Coppa", "CS2")
    m = await repo.crea_match(t["id"], "Finale", [I1, I2])

    async def voci(bot, mod, match, giocatore, base):
        return [{"numero": n, "byte": 5 * 1048576, "stato": "verificato", "url": f"https://s3.esempio.org/x/{n}?X-Amz-Signature=ab"} for n in range(6)]

    monkeypatch.setattr(SV, "visione", voci)
    i = _i()
    i.guild.id = G
    await _cog().match_visione.callback(_cog(), i, m["id"], SimpleNamespace(id=I1), 0)
    testo = i.followup.send.call_args.args[0]
    assert testo.count("https://") == 4 and "<https://s3.esempio.org/x/0?" in testo and "da=4" in testo and "5.0 MB" in testo
    i = _i()
    await _cog().match_visione.callback(_cog(), i, m["id"], SimpleNamespace(id=I1), 4)
    assert i.followup.send.call_args.args[0].count("https://") == 2 and "da=" not in i.followup.send.call_args.args[0]
    i = _i()
    i.guild.id = G + 5  # un match di un altro server non si vede
    await _cog().match_visione.callback(_cog(), i, m["id"], SimpleNamespace(id=I1), 0)
    assert "https://" not in i.followup.send.call_args.args[0]
