"""
tests/test_copia_server.py
==========================
La copia dei dati di un server: cosa contiene e cosa no, ripristino su PostgreSQL vero, canale privato, bottoni.
Funzioni coperte: SPEC D.22 (D234)
"""

from __future__ import annotations

import datetime as dt
import re
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from core import copia_server
from core import copia_server_logic as logica
from core.database import db
from core.repositories.copie_server_repo import copie_server_repo
from tests.support.discord_fakes import fake_guild, fake_interaction, fake_member, fake_text_channel

CHIAVE = "k" * 40
A, B = 111_000_111, 222_000_222
FONDATORE, ADMIN = 10, 20
ORA = dt.datetime(2026, 12, 28, 3, tzinfo=dt.timezone.utc)


@pytest.fixture
def pool(clean_db, monkeypatch):
    monkeypatch.setattr(db, "_pool", clean_db)
    monkeypatch.setenv("COPIE_DB_CHIAVE", CHIAVE)
    monkeypatch.setattr(copia_server, "PAUSA_TRA_SERVER", 0)
    monkeypatch.setattr(copia_server, "_a_mano", {})
    db.dimentica_server(A)
    return clean_db


async def _semina(conn, g: int) -> None:
    await conn.execute("""INSERT INTO guild_config (guild_id, settings, modules) VALUES ($1, '{"colore": "rosso"}', '{"leveling": true}')""", g)
    await conn.execute("INSERT INTO leveling_totals (guild_id, user_id, xp_total) VALUES ($1, 1, 100), ($1, 2, 200)", g)
    clan = await conn.fetchval("INSERT INTO clans (guild_id, tag, name, owner_id, officialize_deadline) VALUES ($1, 'KIT', 'Kitsune', 1, now()) RETURNING id", g)
    await conn.execute("INSERT INTO clan_treasury_ledger (clan_id, amount, reason) VALUES ($1, 5, 'prova')", clan)
    await conn.execute("INSERT INTO custom_commands (guild_id, name, response) VALUES ($1, 'ciao', 'Benvenuto')", g)
    await conn.execute("INSERT INTO tag_alias (guild_id, alias, name) VALUES ($1, 'salve', 'ciao')", g)
    await conn.execute("INSERT INTO moderation_cases (guild_id, case_number, user_id, moderator_id, action_type) VALUES ($1, 1, 2, $2, 'warn')", g, ADMIN)


async def _foto(conn, g: int) -> dict:
    """Tutto ciò che la copia contiene, riga per riga."""
    return {t.nome: sorted(r[0] for r in await conn.fetch(f"SELECT to_jsonb({t.nome})::text FROM {t.nome} WHERE {logica._filtro(t)}", g))
            for t in logica.tabelle_incluse()}


# ------------------------------------------------------------------ cosa c'è dentro
def test_le_cose_riservate_restano_fuori():
    dentro = {t.nome for t in logica.tabelle_incluse()}
    vietate = {"verify_ip", "verify_impronte", "verify_doppi", "verify_vpn", "custom_webhooks", "log_webhooks", "whitelabel_bots",
               "restore_oauth_tokens", "command_permission_tokens", "ticket_drive", "ticket_integrazioni", "ai_chiavi_proprie",
               "premium_codes", "module_subscriptions", "guild_premium_status", "copie_server", "log_messaggi_testi"}
    assert not dentro & vietate and not [n for n in dentro if n.startswith(("ac_", "tornei", "premium_", "nsfw_"))]
    assert {"guild_config", "leveling_totals", "clans", "moderation_cases", "tickets", "custom_commands", "shop_items"} <= dentro
    assert logica.SOLO_AGGIUNTA <= dentro and logica.DENTRO <= dentro


@pytest.mark.asyncio
async def test_nessuna_colonna_segreta_nella_copia(pool):
    """Una tabella nuova con un segreto, un IP o un file cifrato va messa in FUORI."""
    dentro = {t.nome for t in logica.tabelle_incluse()}
    sospette = {(r["table_name"], r["column_name"]) for r in await pool.fetch(
        "SELECT table_name, column_name FROM information_schema.columns WHERE table_schema = 'public'")
        if r["table_name"] in dentro and re.search(r"token|cifrat|encrypt|segret|secret|webhook|(^|_)ip(_|$)|hash|impronta", r["column_name"])}
    assert sospette <= {("ai_misteri", "codice_hash")}, sospette


@pytest.mark.asyncio
async def test_le_figlie_escluse_sono_messe_da_parte(pool):
    """Se si svuota una madre, la cancellazione a cascata non deve portarsi via righe che la copia non ha."""
    dentro = {t.nome for t in logica.tabelle_incluse()}
    svuotate = dentro - logica.SOLO_AGGIUNTA
    legami = await pool.fetch("SELECT conrelid::regclass::text f, confrelid::regclass::text m FROM pg_constraint WHERE contype = 'f'")
    perse = {r["f"] for r in legami if r["m"] in svuotate and r["f"] not in svuotate}
    assert perse == set(logica.DA_PARTE)


# ------------------------------------------------------------------ andata e ritorno
@pytest.mark.asyncio
async def test_il_ripristino_riporta_tutto_com_era_e_non_tocca_gli_altri_server(pool):
    for g in (A, B):
        await _semina(pool, g)
    prima, altro = await _foto(pool, A), await _foto(pool, B)
    copia = await logica.crea(pool, A, CHIAVE, ORA)
    assert b"Kitsune" not in copia.dati and copia.righe == sum(map(len, prima.values()))

    await pool.execute("UPDATE guild_config SET settings = '{}', modules = '{}' WHERE guild_id = $1", A)
    await pool.execute("UPDATE leveling_totals SET xp_total = 9 WHERE guild_id = $1", A)
    await pool.execute("DELETE FROM custom_commands WHERE guild_id = $1", A)
    await pool.execute("INSERT INTO moderation_cases (guild_id, case_number, user_id, moderator_id, action_type) VALUES ($1, 2, 3, 4, 'ban')", A)
    creata, rimesse, totale = await logica.ripristina(pool, A, copia.dati, CHIAVE)

    dopo = await _foto(pool, A)
    casi = dopo.pop("moderation_cases")
    assert creata == ORA and totale == copia.righe and rimesse == totale - 1        # il caso 1 c'era già
    assert set(prima.pop("moderation_cases")) < set(casi) and len(casi) == 2        # il ban fatto dopo la copia resta
    assert dopo == prima and await _foto(pool, B) == altro
    assert await pool.fetchval("SELECT count(*) FROM clan_treasury_ledger") == 2     # non è nella copia, ma non si perde


@pytest.mark.asyncio
async def test_dopo_il_ripristino_gli_id_nuovi_non_si_scontrano(pool):
    await _semina(pool, A)
    copia = await logica.crea(pool, A, CHIAVE, ORA)
    await logica.ripristina(pool, A, copia.dati, CHIAVE)
    await pool.execute("INSERT INTO custom_commands (guild_id, name, response) VALUES ($1, 'nuovo', 'x')", A)


@pytest.mark.asyncio
async def test_un_id_preso_da_un_altro_server_non_ferma_il_ripristino(pool):
    await _semina(pool, A)
    copia = await logica.crea(pool, A, CHIAVE, ORA)
    clan = await pool.fetchval("SELECT id FROM clans WHERE guild_id = $1", A)
    await pool.execute("DELETE FROM clans WHERE guild_id = $1", A)
    await pool.execute("INSERT INTO clans (id, guild_id, tag, name, owner_id, officialize_deadline) VALUES ($1, $2, 'ALT', 'Altro', 9, now())", clan, B)
    await logica.ripristina(pool, A, copia.dati, CHIAVE)
    assert await pool.fetchval("SELECT guild_id FROM clans WHERE id = $1", clan) == B
    assert await pool.fetchval("SELECT count(*) FROM leveling_totals WHERE guild_id = $1", A) == 2


@pytest.mark.asyncio
async def test_il_file_di_un_altro_server_o_rovinato_non_si_apre(pool):
    await _semina(pool, A)
    copia = await logica.crea(pool, A, CHIAVE, ORA)
    prima = await _foto(pool, A)
    for guild, dati, chiave in ((B, copia.dati, CHIAVE), (A, copia.dati[:-1], CHIAVE), (A, copia.dati, "z" * 40), (A, b"altro", CHIAVE)):
        with pytest.raises(logica.CopiaRotta):
            await logica.ripristina(pool, guild, dati, chiave)
    assert await _foto(pool, A) == prima


@pytest.mark.asyncio
async def test_chi_ha_chiesto_di_essere_dimenticato_non_torna(pool):
    await _semina(pool, A)
    copia = await logica.crea(pool, A, CHIAVE, ORA)
    await pool.execute("DELETE FROM leveling_totals WHERE user_id = 1")
    await pool.execute("INSERT INTO data_deletion_requests (user_id, stato, deciso_il, esito) VALUES (1, 'eseguita', $1, '{}')", ORA + dt.timedelta(days=1))
    await logica.ripristina(pool, A, copia.dati, CHIAVE)
    assert [r["user_id"] for r in await pool.fetch("SELECT user_id FROM leveling_totals WHERE guild_id = $1", A)] == [2]


@pytest.mark.asyncio
async def test_senza_cambiamenti_niente_copia_nuova(pool):
    await _semina(pool, A)
    copia = await logica.crea(pool, A, CHIAVE, ORA)
    assert await logica.crea(pool, A, CHIAVE, ORA + dt.timedelta(days=1), copia.impronta) is None
    await pool.execute("UPDATE leveling_totals SET xp_total = 101 WHERE guild_id = $1 AND user_id = 1", A)
    assert await logica.crea(pool, A, CHIAVE, ORA, copia.impronta) is not None


# ------------------------------------------------------------------ canale e bottoni
class Messaggio(SimpleNamespace):
    pass


def _server(guild_id: int = A):
    guild = fake_guild(guild_id, "Volpi", owner_id=FONDATORE)
    guild.filesize_limit, guild.unavailable = 10_000, False
    guild.default_role, guild.me = MagicMock(spec=discord.Role), MagicMock(spec=discord.Member)
    guild.me.guild_permissions = discord.Permissions(manage_channels=True)
    canale, mandati, canali = fake_text_channel(777, copia_server.NOME_CANALE), [], {}

    async def _send(testo, *, files, view, allowed_mentions, silent):
        mandati.append(Messaggio(author=SimpleNamespace(id=1), created_at=ORA, attachments=[
            SimpleNamespace(filename=f.filename, read=AsyncMock(return_value=f.fp.read())) for f in files]))

    async def _crea(nome, **kw):
        canali[777] = canale
        return canale

    canale.send = AsyncMock(side_effect=_send)
    guild.create_text_channel = AsyncMock(side_effect=_crea)
    guild.get_channel = canali.get
    return SimpleNamespace(guild=guild, canale=canale, mandati=mandati, canali=canali)


def _tocco(s, chi: int, admin: bool = True):
    i = fake_interaction(guild=s.guild, user=fake_member(user_id=chi))
    i.permissions = discord.Permissions(administrator=admin)
    i.client.user.id = 1
    i.message = s.mandati[-1] if s.mandati else None
    return i


@pytest.mark.asyncio
async def test_il_setup_crea_un_canale_privato_e_manda_la_prima_copia(pool):
    s = _server()
    await _semina(pool, A)
    await copia_server.prima_copia(s.guild)
    nome, opzioni = s.guild.create_text_channel.call_args.args[0], s.guild.create_text_channel.call_args.kwargs
    assert nome == "database-server" and set(opzioni["overwrites"]) == {s.guild.default_role, s.guild.me}
    assert opzioni["overwrites"][s.guild.default_role].view_channel is False and opzioni["overwrites"][s.guild.me].view_channel is True
    assert len(s.mandati) == 1 and max([len(await a.read()) for a in s.mandati[0].attachments]) <= 9_900
    await copia_server.prima_copia(s.guild)                                         # setup rifatto: stesso canale, niente doppioni
    assert s.guild.create_text_channel.await_count == 1 and len(s.mandati) == 1


@pytest.mark.asyncio
async def test_un_canale_cancellato_lo_rifa_solo_il_setup(pool):
    s = _server()
    await _semina(pool, A)
    bot = SimpleNamespace(guilds=[s.guild])
    await copia_server.tutti(bot, ORA)                                              # configurato da prima: il canale nasce da solo
    assert len(s.mandati) == 1
    s.canali.clear()
    await copia_server.tutti(bot, ORA + dt.timedelta(days=1))
    assert s.guild.create_text_channel.await_count == 1 and len(s.mandati) == 1
    await copia_server.prima_copia(s.guild)
    assert s.guild.create_text_channel.await_count == 2 and len(s.mandati) == 2      # canale nuovo: la copia si rimanda


@pytest.mark.asyncio
async def test_il_giro_della_notte_non_si_ferma_a_un_server_rotto(pool):
    rotto, sano, mai_configurato = _server(A), _server(B), _server(333_000_333)
    await _semina(pool, A)
    await _semina(pool, B)
    rotto.canale.send.side_effect = discord.DiscordException("rete giù")
    bot = SimpleNamespace(guilds=[rotto.guild, sano.guild, mai_configurato.guild])
    await copia_server.tutti(bot, ORA)
    await copia_server.tutti(bot, ORA + dt.timedelta(hours=1))
    assert len(sano.mandati) == 1 and rotto.canale.send.await_count == 2             # il rotto si riprova, il sano no
    assert not mai_configurato.guild.create_text_channel.called
    assert (await copie_server_repo.leggi(A))["impronta"] == ""


@pytest.mark.asyncio
async def test_solo_il_fondatore_ripristina_e_prima_si_salva(pool):
    s = _server()
    await _semina(pool, A)
    await copia_server.prima_copia(s.guild)
    vista = copia_server.VistaCopia()
    intruso = _tocco(s, ADMIN)
    await vista.ripristina.callback(intruso)
    assert "fondatore" in intruso.response.send_message.call_args.args[0] and "view" not in intruso.response.send_message.call_args.kwargs

    await pool.execute("UPDATE leveling_totals SET xp_total = 9 WHERE guild_id = $1", A)
    capo = _tocco(s, FONDATORE)
    await vista.ripristina.callback(capo)
    conferma = capo.response.send_message.call_args.kwargs["view"]
    assert await pool.fetchval("SELECT max(xp_total) FROM leveling_totals") == 9     # senza conferma non succede niente
    capo2 = _tocco(s, FONDATORE)
    capo2.edit_original_response = AsyncMock()
    await conferma.conferma.callback(capo2)
    assert await pool.fetchval("SELECT max(xp_total) FROM leveling_totals") == 200 and len(s.mandati) == 2
    assert await copia_server.esegui_ripristino(capo2, s.mandati[1])                 # si torna indietro con la copia appena salvata
    assert await pool.fetchval("SELECT max(xp_total) FROM leveling_totals") == 9 and not copia_server._in_corso


@pytest.mark.asyncio
async def test_se_non_si_puo_salvare_adesso_non_si_ripristina(pool):
    s = _server()
    await _semina(pool, A)
    await copia_server.prima_copia(s.guild)
    await pool.execute("UPDATE leveling_totals SET xp_total = 9 WHERE guild_id = $1", A)
    s.canale.send.side_effect = discord.DiscordException("rete giù")
    await copia_server.esegui_ripristino(_tocco(s, FONDATORE), s.mandati[0])
    assert await pool.fetchval("SELECT max(xp_total) FROM leveling_totals") == 9
    altro = _tocco(s, ADMIN)                                                         # non è più il fondatore quando conferma
    assert "fondatore" in await copia_server.esegui_ripristino(altro, s.mandati[0])
    s.mandati[0].author.id = 99                                                      # messaggio di qualcun altro
    s.canale.send.reset_mock()
    await copia_server.esegui_ripristino(_tocco(s, FONDATORE), s.mandati[0])
    assert not s.canale.send.called


@pytest.mark.asyncio
async def test_copia_a_mano_solo_admin_e_una_volta_all_ora(pool):
    s = _server()
    await _semina(pool, A)
    await copia_server.prima_copia(s.guild)
    vista = copia_server.VistaCopia()
    await pool.execute("UPDATE leveling_totals SET xp_total = 9 WHERE guild_id = $1", A)
    await vista.adesso.callback(_tocco(s, 30, admin=False))
    assert len(s.mandati) == 1
    for _ in range(2):
        await vista.adesso.callback(_tocco(s, ADMIN))
    assert len(s.mandati) == 2


def test_i_bottoni_restano_vivi_dopo_un_riavvio():
    vista = copia_server.VistaCopia()
    assert vista.is_persistent() and {b.custom_id for b in vista.children} == {copia_server.ID_RIPRISTINA, copia_server.ID_ADESSO}
