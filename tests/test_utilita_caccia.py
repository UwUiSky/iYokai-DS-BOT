"""
tests/test_utilita_caccia.py
============================
Correzioni dalla caccia a utilità e NSFW (issue #176, scheda UT1): una classe per voce.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from tests.support.discord_fakes import fake_guild, fake_interaction, fake_member, fake_role


def _bot(posizione=10):
    ruolo = fake_role(role_id=900, name="Bot", position=posizione)
    return fake_member(
        user_id=999, name="Yokai Bot", bot=True, roles=[ruolo],
        guild_permissions=discord.Permissions(manage_roles=True),
    )


def _utente(posizione=3):
    return fake_member(user_id=42, name="admin", roles=[fake_role(role_id=901, name="Admin bot", position=posizione)])


# ------------------------------------------------------------------ 1. ruolo premio del giveaway
@pytest.mark.asyncio
async def test_consegna_non_da_un_ruolo_con_permessi_pericolosi():
    from core.giveaway_fine import dai_ruolo_premio

    ruolo = fake_role(role_id=77, name="Moderatore", position=2, permissions=discord.Permissions(ban_members=True))
    guild = fake_guild(1, me=_bot())
    guild.get_role = MagicMock(return_value=ruolo)
    membro = _utente()
    membro.add_roles = AsyncMock()
    guild.get_member = MagicMock(return_value=membro)
    riusciti, falliti = await dai_ruolo_premio(guild, SimpleNamespace(id=4, ruolo_premio=77), [42])
    assert (riusciti, falliti) == (0, 1)
    membro.add_roles.assert_not_awaited()


@pytest.mark.asyncio
async def test_consegna_normale_resta_possibile():
    from core.giveaway_fine import dai_ruolo_premio

    ruolo = fake_role(role_id=77, name="Fan", position=2)
    guild = fake_guild(1, me=_bot())
    guild.get_role = MagicMock(return_value=ruolo)
    membro = _utente()
    membro.add_roles = AsyncMock()
    guild.get_member = MagicMock(return_value=membro)
    assert await dai_ruolo_premio(guild, SimpleNamespace(id=4, ruolo_premio=77), [42]) == (1, 0)


def test_motivo_per_attore_guarda_gerarchia_e_permessi_di_chi_crea():
    from core.giveaway_logic import motivo_ruolo_per_attore

    guild = fake_guild(1, me=_bot())
    utente = _utente(posizione=3)
    sopra = fake_role(role_id=5, name="Capo", position=5)
    pericoloso = fake_role(role_id=6, name="Mod", position=2, permissions=discord.Permissions(manage_roles=True))
    buono = fake_role(role_id=7, name="Fan", position=2)
    assert motivo_ruolo_per_attore(guild, sopra, utente) is not None
    assert motivo_ruolo_per_attore(guild, pericoloso, utente) is not None
    assert motivo_ruolo_per_attore(guild, buono, utente) is None


@pytest.mark.asyncio
async def test_il_comando_di_conteggio_rifiuta_il_ruolo_pericoloso(monkeypatch):
    import cogs.utility.conteggio as modulo

    repo = MagicMock()
    repo.imposta_regole = AsyncMock(return_value=True)
    monkeypatch.setattr(modulo, "counting_game_repo", repo)
    db = MagicMock()
    db.is_module_active_for_guild = AsyncMock(return_value=True)
    monkeypatch.setattr(modulo, "db", db)
    cog = modulo.ConteggioCog(MagicMock())
    guild = fake_guild(1, me=_bot())
    pericoloso = fake_role(role_id=6, name="Mod", position=2, permissions=discord.Permissions(ban_members=True))
    i = fake_interaction(guild=guild, user=_utente())
    canale = MagicMock()
    canale.id = 5
    await cog.conteggio_regole.callback(cog, i, canale, None, pericoloso, False)
    repo.imposta_regole.assert_not_awaited()
    i.response.send_message.assert_awaited_once()


# ------------------------------------------------------------------ 2. compleanni
@pytest.fixture
def repo_compleanni(clean_db):
    from core.repositories.birthday_repo import BirthdayRepository

    return BirthdayRepository(pool_provider=lambda: clean_db)


@pytest.mark.asyncio
async def test_cambiare_la_data_non_riannuncia_lo_stesso_anno(repo_compleanni):
    from datetime import date

    repo = repo_compleanni
    oggi = date(2026, 12, 6)
    await repo.set_birthday(1, 5, 6, 12)
    assert await repo.claim_due(1, oggi) == [5]
    await repo.set_birthday(1, 5, 7, 12)  # cambia data
    await repo.set_birthday(1, 5, 6, 12)  # torna a oggi
    assert await repo.claim_due(1, oggi) == []
    assert await repo.claim_due(1, date(2027, 12, 6)) == [5]  # l'anno dopo gli auguri tornano


# ------------------------------------------------------------------ 3. promemoria con i DM chiusi
def _scena_promemoria(monkeypatch, *, puo_scrivere):
    from cogs.utility import reminders as mod
    from tests.support.discord_fakes import fake_text_channel

    monkeypatch.setattr(mod, "lingua_server", AsyncMock(return_value="it"))
    monkeypatch.setattr(mod, "scheduler", MagicMock(schedule=AsyncMock(), list_pending_for_user=AsyncMock(return_value=[])))
    canale = fake_text_channel(111)
    canale.send = AsyncMock()
    canale.permissions_for = MagicMock(return_value=discord.Permissions(send_messages=puo_scrivere))
    guild = fake_guild(666)
    guild.get_channel.return_value = canale
    guild.get_member.return_value = fake_member(555)
    utente = MagicMock()
    utente.send = AsyncMock(side_effect=discord.Forbidden(MagicMock(status=403, reason="x"), "dm chiusi"))
    bot = MagicMock()
    bot.get_user.return_value = utente
    bot.get_guild.return_value = guild
    return mod, mod.RemindersCog(bot), canale


@pytest.mark.asyncio
async def test_dm_chiusi_senza_permesso_nel_canale_niente_testo(monkeypatch):
    mod, cog, canale = _scena_promemoria(monkeypatch, puo_scrivere=False)
    await cog.handle_reminder_fire(666, 555, {"message": "compra qui https://truffa.example", "channel_id": 111})
    canale.send.assert_awaited_once()
    inviato = canale.send.await_args.args[0]
    assert "<@555>" in inviato and "truffa" not in inviato


@pytest.mark.asyncio
async def test_dm_chiusi_con_permesso_il_testo_arriva(monkeypatch):
    mod, cog, canale = _scena_promemoria(monkeypatch, puo_scrivere=True)
    await cog.handle_reminder_fire(666, 555, {"message": "acqua", "channel_id": 111})
    assert "acqua" in canale.send.await_args.args[0]


@pytest.mark.asyncio
async def test_dm_chiusi_con_ripetizione_la_serie_si_ferma_e_lo_dice(monkeypatch):
    mod, cog, canale = _scena_promemoria(monkeypatch, puo_scrivere=False)
    await cog.handle_reminder_fire(666, 555, {"message": "acqua", "channel_id": 111, "ripeti": 3600, "serie": "abc123"})
    mod.scheduler.schedule.assert_not_awaited()
    canale.send.assert_awaited_once()
    assert "acqua" not in canale.send.await_args.args[0]


@pytest.mark.asyncio
async def test_ripetizione_normale_riprogramma_il_giro_dopo_la_consegna(monkeypatch):
    mod, cog, canale = _scena_promemoria(monkeypatch, puo_scrivere=True)
    cog.bot.get_user.return_value.send = AsyncMock()  # DM aperti
    await cog.handle_reminder_fire(666, 555, {"message": "acqua", "channel_id": 111, "ripeti": 3600, "serie": "abc123", "giro": 2})
    mod.scheduler.schedule.assert_awaited_once()
    assert mod.scheduler.schedule.await_args.args[4]["giro"] == 3


# ------------------------------------------------------------------ 4. spegnimento durante un promemoria ripetuto
@pytest.mark.asyncio
async def test_spegnimento_durante_la_consegna_non_raddoppia_la_serie(clean_db, monkeypatch):
    import asyncio
    from datetime import datetime, timedelta, timezone

    import core.database as dbm
    from cogs.utility import reminders as mod
    from core.scheduler import scheduler

    class _Db:
        pool = clean_db

    monkeypatch.setattr(dbm, "db", _Db())
    monkeypatch.setattr(mod, "lingua_server", AsyncMock(return_value="it"))
    guild = MagicMock()
    guild.get_member.return_value = object()
    utente = MagicMock()
    utente.send = AsyncMock(side_effect=asyncio.CancelledError())
    bot = MagicMock()
    bot.get_guild.return_value = guild
    bot.get_user.return_value = utente
    cog = mod.RemindersCog(bot)
    scheduler.register_handler(mod.REMINDER_ACTION_TYPE, cog.handle_reminder_fire)
    await scheduler.schedule(1, 5, mod.REMINDER_ACTION_TYPE, datetime.now(timezone.utc) - timedelta(seconds=1),
                             {"message": "acqua", "channel_id": 2, "ripeti": 3600})
    with pytest.raises(asyncio.CancelledError):
        await scheduler._esegui_prossima_azione()
    utente.send = AsyncMock()
    await scheduler._esegui_prossima_azione()
    assert len(await scheduler.list_pending_for_user(5, mod.REMINDER_ACTION_TYPE)) == 1


@pytest.mark.asyncio
async def test_messaggio_programmato_rifatto_dopo_lo_spegnimento_non_raddoppia(clean_db, monkeypatch):
    from datetime import datetime, timedelta, timezone

    import core.database as dbm
    from cogs.utility import scheduled_messages as sm
    from core.scheduler import scheduler

    class _Db:
        pool = clean_db

    monkeypatch.setattr(dbm, "db", _Db())
    canale = MagicMock(spec=discord.TextChannel)
    canale.id = 5
    canale.send = AsyncMock(return_value=MagicMock(id=900))
    cog = sm.ScheduledMessagesCog(MagicMock())
    cog.bot.get_guild.return_value = MagicMock(get_channel=lambda _id: canale)
    monkeypatch.setattr(sm.everyone, "decidi", AsyncMock(return_value=sm.everyone.Esito.NESSUNA_MENZIONE))
    quando = datetime.now(timezone.utc) - timedelta(seconds=5)
    payload = {"channel_id": 5, "message": "ciao", "ripeti": 3600, "quando": quando.isoformat()}
    await cog.handle_scheduled_message_fire(1, 2, payload)
    await cog.handle_scheduled_message_fire(1, 2, payload)  # rifatto dopo uno spegnimento a metà
    assert len(await scheduler.list_pending_for_guild(1, sm.SCHEDULED_MESSAGE_ACTION_TYPE)) == 1


# ------------------------------------------------------------------ 5. dati degli script dei tag
@pytest.mark.asyncio
async def test_creatore_non_staff_tocca_solo_le_sue_chiavi(clean_db):
    from core import tag_script_logic as ts
    from core.repositories.tag_script_repo import TagScriptRepository

    repo = TagScriptRepository(lambda: clean_db)
    staff = repo.archivio(1, 1000, autore=10, massimo_autore=None)
    await ts.esegui("{dati:set|premio_settimana|Nitro}", ts.Contesto(archivio=staff))
    utente = repo.archivio(1, 1000, autore=20, massimo_autore=ts.MAX_CHIAVI_AUTORE)
    r = await ts.esegui("[{dati:get|premio_settimana}]", ts.Contesto(archivio=utente))
    assert "Nitro" not in r.testo  # non legge la chiave dello staff
    r = await ts.esegui("{dati:set|premio_settimana|niente}", ts.Contesto(archivio=utente))
    assert r.errore is not None and r.errore.chiave == "tag_script_dati_altrui"
    await ts.esegui("{dati:del|premio_settimana}", ts.Contesto(archivio=utente))
    assert await repo.leggi_dato(1, "premio_settimana") == "Nitro"  # intatta
    # le proprie chiavi vanno, e lo staff le vede tutte
    await ts.esegui("{dati:set|mio|1}", ts.Contesto(archivio=utente))
    r = await ts.esegui("{dati:get|mio}", ts.Contesto(archivio=utente))
    assert r.testo.strip() == "1"
    r = await ts.esegui("{dati:get|mio}", ts.Contesto(archivio=staff))
    assert r.testo.strip() == "1"


# ------------------------------------------------------------------ 6. menzioni dei tag
def test_tag_di_un_creatore_non_staff_menziona_solo_chi_lo_usa_e_il_bersaglio():
    from cogs.utility.custom_commands import CustomCommandsCog

    guild = fake_guild(1)
    staff = fake_member(10, guild_permissions=discord.Permissions(manage_guild=True))
    semplice = fake_member(20)
    guild.get_member = MagicMock(side_effect=lambda uid: {10: staff, 20: semplice}.get(uid))
    invoca, bersaglio = fake_member(30), fake_member(31)

    da_utente = CustomCommandsCog._menzioni(SimpleNamespace(created_by=20, ping_ruoli=False), guild, invoca, bersaglio)
    assert da_utente.everyone is False and da_utente.roles is False
    assert [u.id for u in da_utente.users] == [30, 31]
    da_staff = CustomCommandsCog._menzioni(SimpleNamespace(created_by=10, ping_ruoli=False), guild, invoca, bersaglio)
    assert da_staff.users is True  # il tag dello staff può citare chi vuole (D12)
    creatore_uscito = CustomCommandsCog._menzioni(SimpleNamespace(created_by=99, ping_ruoli=False), guild, invoca, None)
    assert [u.id for u in creatore_uscito.users] == [30]


# ------------------------------------------------------------------ 7. frasi fisse
def test_giveaway_stato_usa_le_parole_della_lingua():
    from cogs.utility.giveaway_extra import _riga_stato

    opzioni = SimpleNamespace(colore=None, bottone_emoji=None, bottone_testo=None, canale_log=None,
                              ruoli_esclusi=[], msg_conferma="x", msg_dm=None)
    assert _riga_stato(opzioni, "{conferma}/{dm}", si="yes", no="no") == "yes/-"


@pytest.mark.parametrize("percorso,frase", [
    ("cogs/nsfw/ricerca.py", '"Istanza NSFW accesa."'),
    ("cogs/nsfw/ricerca.py", 'or "nessuno"'),
    ("cogs/utility/starboard.py", '"sì" if'),
    ("cogs/utility/giveaway_extra.py", '"sì" if'),
])
def test_frasi_fisse_tolte_dal_codice(percorso, frase):
    from pathlib import Path

    assert frase not in (Path(__file__).parent.parent / percorso).read_text(encoding="utf-8")


@pytest.mark.parametrize("percorso", ["cogs/utility/reminders.py", "cogs/utility/scheduled_messages.py"])
def test_la_durata_si_scrive_sempre_con_la_lingua(percorso):
    import re
    from pathlib import Path

    codice = (Path(__file__).parent.parent / percorso).read_text(encoding="utf-8")
    assert not re.search(r"format_duration\([^(),]*\)", codice)


# ------------------------------------------------------------------ plausibile: riestrazione doppia
@pytest.mark.asyncio
async def test_due_riestrazioni_insieme_ne_vale_una_sola(clean_db):
    from core.repositories.giveaway_repo import GiveawayRepository

    repo = GiveawayRepository(pool_provider=lambda: clean_db)
    from tests.test_giveaway_extra import _nuovo

    gid = await _nuovo(repo)
    for uid in (1, 2, 3, 4):
        await repo.add_entry(gid, uid)
    await repo.segna_vincitori(gid, [2])
    letti = await repo.get_vincitori(gid)  # le due riestrazioni leggono lo stesso stato
    assert await repo.segna_vincitori(gid, [3], vincitori_letti=letti) is True
    assert await repo.segna_vincitori(gid, [4], vincitori_letti=letti) is False  # la seconda arriva tardi
    assert await repo.get_vincitori(gid) == [3]


# ------------------------------------------------------------------ plausibile: vincitore uscito dal server
@pytest.mark.asyncio
async def test_estrazione_salta_chi_e_uscito_dal_server():
    import random

    from core.giveaway_fine import estrai_tra_i_presenti

    presenti = {1, 2, 3}
    guild = MagicMock()
    guild.get_member = MagicMock(side_effect=lambda uid: object() if uid in presenti else None)

    async def fetch(uid):
        raise discord.NotFound(MagicMock(status=404, reason="x"), "uscito")

    guild.fetch_member = fetch
    entries = [(1, 1), (2, 1), (3, 1), (8, 5), (9, 5)]  # 8 e 9 sono usciti e pesano di più
    for seme in range(20):
        vincitori = await estrai_tra_i_presenti(guild, entries, 2, random.Random(seme))
        assert set(vincitori) <= presenti and len(vincitori) == 2
    assert len(await estrai_tra_i_presenti(guild, entries, 5, random.Random(1))) == 3  # non c'è altro


@pytest.mark.asyncio
async def test_estrazione_con_errore_di_rete_non_esclude():
    import random

    from core.giveaway_fine import estrai_tra_i_presenti

    guild = MagicMock()
    guild.get_member = MagicMock(return_value=None)

    async def fetch(uid):
        raise discord.HTTPException(MagicMock(status=500, reason="x"), "boh")

    guild.fetch_member = fetch
    assert await estrai_tra_i_presenti(guild, [(1, 1)], 1, random.Random(1)) == [1]


# ------------------------------------------------------------------ plausibile: permessi di chi pubblica
def _canale_senza_permesso_utente():
    from tests.support.discord_fakes import fake_text_channel

    canale = fake_text_channel(5)
    canale.permissions_for = MagicMock(
        side_effect=lambda chi: discord.Permissions.all() if chi.id == 999 else discord.Permissions(view_channel=True))
    canale.mention = "<#5>"
    return canale


def test_utente_puo_scrivere():
    from core.embed_builder_logic import utente_puo_scrivere

    canale = _canale_senza_permesso_utente()
    assert utente_puo_scrivere(canale, fake_member(1)) is False
    assert utente_puo_scrivere(canale, fake_member(999)) is True


@pytest.mark.asyncio
async def test_embed_programmato_e_sticky_rifiutano_chi_non_puo_scrivere_nel_canale(monkeypatch):
    import cogs.utility.embed_builder as eb
    import cogs.utility.scheduled_messages as sm
    import cogs.utility.sticky_messages as st

    canale = _canale_senza_permesso_utente()
    guild = fake_guild(1, me=_bot())
    db = MagicMock()
    db.is_module_active_for_guild = AsyncMock(return_value=True)
    for modulo in (eb, sm, st):
        monkeypatch.setattr(modulo, "db", db)
    repo_sticky = MagicMock(get_sticky=AsyncMock(return_value=None), set_sticky=AsyncMock())
    monkeypatch.setattr(st, "sticky_message_repo", repo_sticky)
    programma = AsyncMock()
    monkeypatch.setattr(sm.scheduler, "schedule", programma)

    cog = sm.ScheduledMessagesCog(MagicMock())
    i = fake_interaction(guild=guild, user=fake_member(1))
    await cog.set_scheduled_message.callback(cog, i, canale, "1h", "ciao")
    programma.assert_not_awaited()
    i.response.send_message.assert_awaited_once()

    cog = st.StickyMessagesCog(MagicMock())
    i = fake_interaction(guild=guild, user=fake_member(1))
    await cog.set_sticky.callback(cog, i, canale, "ciao", None)
    repo_sticky.set_sticky.assert_not_awaited()
    i.response.send_message.assert_awaited_once()

    repo_embed = MagicMock(get=AsyncMock(return_value=SimpleNamespace(data="{}")))
    monkeypatch.setattr(eb, "saved_embed_repo", repo_embed)
    cog = eb.EmbedBuilderCog(MagicMock())
    i = fake_interaction(guild=guild, user=fake_member(1))
    await cog.pubblica.callback(cog, i, "avviso", canale, None, "classico")
    repo_embed.get.assert_not_awaited()
    i.response.send_message.assert_awaited_once()


# ------------------------------------------------------------------ plausibile: {invitante} nel nome visibile
def test_un_nome_visibile_con_un_segnaposto_non_viene_riempito():
    from core.greetings_logic import render_template

    testo = render_template(
        "Ciao {displayname}, ti ha invitato {invitante}", user_mention="<@1>", username="a", server_name="S",
        member_count=3, display_name="{invitante}", invitante="<@999>")
    assert testo == "Ciao {invitante}, ti ha invitato <@999>"
