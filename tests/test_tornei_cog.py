"""
tests/test_tornei_cog.py
========================
`/torneo` e `/admin-torneo` (D164): informativa entro i limiti di Discord in tutte le lingue, bottoni del consenso solo per chi ha
chiesto, «Non accetto» non registra nulla, comandi dell'organizzatore con le risposte giuste e i tetti sugli elenchi.
"""

from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from cogs.tornei import tornei as cog
from core import iyokai_ac_logic as L
from core import iyokai_ac_servizio as S
from core.i18n import LINGUE
from core.repositories.tornei_repo import TorneiRepository


@pytest.fixture(autouse=True)
def _nessuno_in_blacklist(monkeypatch):
    """Le finestre passano da BaseView: qui nessuno è in blacklist (il controllo vero ha i suoi test)."""
    from unittest.mock import AsyncMock

    monkeypatch.setattr("core.ui_base._utente_o_server_in_blacklist", AsyncMock(return_value=False))


AMB = {"AC_PARTNER_ALFA_NOME": "Casa Alfa", "AC_PARTNER_ALFA_URL": "https://alfa.example/ac", "AC_PARTNER_ALFA_SEGRETO": "s"}
G, U = 800, 31


@pytest.fixture
def repo(clean_db, monkeypatch):
    r = TorneiRepository(pool_provider=lambda: clean_db)
    monkeypatch.setattr(S, "repo", r)
    monkeypatch.setattr(cog, "repo", r)
    for k, v in AMB.items():
        monkeypatch.setenv(k, v)
    return r


def _i(uid=U):
    i = MagicMock()
    i.user.id, i.guild.id, i.locale = uid, G, discord.Locale.italian
    i.response.send_message, i.response.edit_message, i.response.defer = AsyncMock(), AsyncMock(), AsyncMock()
    i.response.is_done = MagicMock(return_value=False)
    i.followup.send = AsyncMock()
    return i


def _cog():
    return cog.TorneiCog(MagicMock())


@pytest.mark.parametrize("lingua", LINGUE)
def test_l_informativa_sta_nei_limiti_e_dice_cosa_non_prende(lingua):
    dich = {"versione": "v", "raccolta": list(L.DATI_RACCOLTI), "non_rileva": list(L.NON_RILEVA), "partner": ["Casa Alfa", "Casa Beta"],
            "giorni": 90, "durata": {"predefinita": 180}, "documenti": {d: "x" * 3000 for d in L.DOCUMENTI}}
    testo = cog.testo_dichiarazione(dich, lingua)
    assert 0 < len(testo) <= 2000 and "v" in testo and "Casa Alfa" in testo and "180" in testo and "ac_" not in testo
    embed = cog.embed_documenti(dich, lingua)
    assert len(embed.fields) == 4 and all(len(f.value) <= 1000 for f in embed.fields) and len(embed) <= 6000
    assert cog.embed_documenti({"documenti": {}}, lingua) is None


async def _aperto(repo, partner="ALFA"):
    t = await S.crea_torneo(G, 1, "Coppa", "Gioco", "Regole", partner, ambiente=AMB)
    await S.imposta_stato(t["id"], G, "aperto")
    await S.iscrivi(t["id"], G, U)
    return await repo.torneo(t["id"])


async def test_il_consenso_si_da_solo_col_bottone_e_solo_chi_ha_chiesto(repo):
    t = await _aperto(repo)
    i = _i()
    await _cog().consenso.callback(_cog(), i, t["id"])
    vista = i.response.send_message.call_args.kwargs["view"]
    assert [b.label for b in vista.children][:2] == ["Accetto (solo controllo)", "Accetto e invio a Casa Alfa"]
    assert i.response.send_message.call_args.kwargs["ephemeral"] is True and await repo.ultimo_consenso(U, t["id"], "tornei") is None
    altro = _i(uid=99)
    assert await vista.interaction_check(altro) is False and await repo.ultimo_consenso(U, t["id"], "tornei") is None
    risposta = _i()
    await vista._con_partner(risposta)
    riga = await repo.ultimo_consenso(U, t["id"], "tornei")
    assert L.COSA_INVIO_PARTNER in riga["cosa"] and riga["durata_minuti"] == L.DURATA_PREDEFINITA


async def test_non_accetto_non_registra_nulla(repo):
    t = await _aperto(repo)
    i = _i()
    await _cog().consenso.callback(_cog(), i, t["id"])
    vista = i.response.send_message.call_args.kwargs["view"]
    await vista._rifiuto(_i())
    assert await repo.ultimo_consenso(U, t["id"], "tornei") is None


async def test_consenso_senza_iscrizione_o_in_un_altro_server(repo):
    t = await S.crea_torneo(G, 1, "Coppa", "Gioco", ambiente=AMB)
    await S.imposta_stato(t["id"], G, "aperto")
    i = _i()
    await _cog().consenso.callback(_cog(), i, t["id"])
    assert "iscritto" in i.response.send_message.call_args.args[0]
    i2 = _i()
    i2.guild.id = G + 1
    await _cog().consenso.callback(_cog(), i2, t["id"])
    assert "non trovato" in i2.response.send_message.call_args.args[0].lower()


async def test_comandi_dell_organizzatore_e_elenchi_tagliati(repo):
    c = _cog()
    i = _i(1)
    await c.crea.callback(c, i, "Coppa", "Gioco", "Regole", "alfa", True)
    assert "creato" in i.response.send_message.call_args.args[0]
    t = (await repo.tornei_server(G))[0]
    assert t["privato"] is True and list(t["partner"]) == ["ALFA"]
    i = _i(1)
    await c.crea.callback(c, i, "X", "Y", "", "sconosciuto", False)
    assert "non è configurato" in i.response.send_message.call_args.args[0]
    i = _i(1)
    await c.apri.callback(c, i, t["id"])
    i = _i(1)
    await c.codice.callback(c, i, t["id"], 5)
    assert "Codice del torneo" in i.response.send_message.call_args.args[0]
    i = _i(1)
    await c.documento.callback(c, i, t["id"], "eula", "Testo")
    assert "Nuova versione" in i.response.send_message.call_args.args[0]
    i = _i(1)
    await c.documento.callback(c, i, t["id"], "boh", "Testo")
    assert "eula" in i.response.send_message.call_args.args[0]
    for n in range(30):
        await repo.crea_torneo(guild_id=G, organizzatore_id=1, nome=f"T{n}", gioco="g", regole="", privato=False, partner=[], documenti={}, versione="v")
    i = _i(1)
    await c.elenco_admin.callback(c, i)
    assert len(i.response.send_message.call_args.args[0]) <= 2000 and i.response.send_message.call_args.args[0].count("\n") < cog.MAX_RIGHE


async def test_dati_e_cancellazione_con_conferma(repo):
    t = await _aperto(repo)
    await S.accetta_consenso(U, t["id"], t["versione_informativa"], False, ambiente=AMB)
    i = _i()
    await _cog().dati.callback(_cog(), i)
    testo = i.followup.send.call_args.args[0]
    assert "Coppa" in testo and "accetta" in testo and len(testo) <= 1900
    i = _i()
    await _cog().cancella.callback(_cog(), i)
    vista = i.response.send_message.call_args.kwargs["view"]
    assert await vista.interaction_check(_i(uid=5)) is False
    await vista._si(_i())
    assert (await repo.ultimo_consenso(U, t["id"], "tornei"))["azione"] == "revoca"


# ------------------------------------------------------------------ varianti del programma (D172)
UNO = "ab" * 32


async def test_le_varianti_del_torneo_si_aggiungono_si_vedono_e_si_tolgono(repo):  # noqa: F811
    t = await _aperto(repo)
    c = _cog()
    i = _i()
    await c.variante_aggiungi.callback(c, i, t["id"], UNO.upper(), 48)
    assert i.response.send_message.await_args.args[0].find("48") >= 0
    assert len(await repo.varianti_torneo(t["id"])) == 1
    i = _i()
    await c.variante_elenco.callback(c, i, t["id"])
    testo = i.response.send_message.await_args.args[0]
    assert UNO in testo and "<t:" in testo and len(testo) <= 1900
    i = _i()
    await c.variante_togli.callback(c, i, t["id"], UNO)
    assert await repo.varianti_torneo(t["id"]) == []
    i = _i()
    await c.variante_elenco.callback(c, i, t["id"])
    assert "Nessuna variante" in i.response.send_message.await_args.args[0]


async def test_le_varianti_rifiutano_impronte_storte_altri_server_e_togli_inesistente(repo):  # noqa: F811
    t = await _aperto(repo)
    c = _cog()
    for comando, args in ((c.variante_aggiungi, (t["id"], "xyz", 24)), (c.variante_togli, (t["id"], UNO)),
                          (c.variante_elenco, (999999,)), (c.variante_aggiungi, (999999, UNO, 24))):
        i = _i()
        await comando.callback(c, i, *args)
        assert i.response.send_message.await_count == 1 and "ac_" not in i.response.send_message.await_args.args[0]
        assert await repo.varianti_torneo(t["id"]) == []
    altro = _i()
    altro.guild.id = G + 1  # un altro server non vede né tocca le varianti
    await S.aggiungi_variante(t["id"], G, UNO, 24)
    await c.variante_elenco.callback(c, altro, t["id"])
    assert UNO not in altro.response.send_message.await_args.args[0]
    await c.variante_togli.callback(c, altro, t["id"], UNO)
    assert len(await repo.varianti_torneo(t["id"])) == 1


async def test_il_comando_staff_imposta_e_toglie_il_canale_dello_staff(repo):  # noqa: F811
    t = await _aperto(repo)
    c = _cog()
    i = _i()
    canale = MagicMock()
    canale.id = 4242
    await c.staff_canale.callback(c, i, t["id"], canale)
    assert "<#4242>" in i.response.send_message.await_args.args[0]
    assert (await repo.torneo(t["id"]))["canale_staff_id"] == 4242
    i = _i()
    await c.staff_canale.callback(c, i, t["id"], None)
    assert (await repo.torneo(t["id"]))["canale_staff_id"] is None
    i = _i()
    i.guild.id = G + 1  # un altro server non lo tocca
    await c.staff_canale.callback(c, i, t["id"], canale)
    assert (await repo.torneo(t["id"]))["canale_staff_id"] is None and "ac_" not in i.response.send_message.await_args.args[0]
