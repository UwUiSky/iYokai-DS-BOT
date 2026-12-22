"""
tests/test_sicurezza_lacune_sc5.py
==================================
Lacune SC5 (#150): sincronia dei ban tra server, gilde, tempban, vocali temporanei.
Funzioni coperte: SPEC §11.16, §25
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord
import pytest

import cogs.utility.backup as backup_module
from cogs.utility.backup import BackupCog
from core import server_sync_logic as sync
from tests.support.discord_fakes import fake_role
from tests.test_server_sync_logic import A, B, _Bot, _Server, _interazione, repos  # noqa: F401

AUTORE = 500


def _prepara(monkeypatch, *, autore=AUTORE, staff=True, ban_b_motivo=None, ban_b=True):
    """Server A e B in sincronia dei ban, con registro, livello e ban di B finti."""
    a, b = _Server(A), _Server(B)

    async def resolve(guild, azione, target_id=None, **kw):
        return None if autore is None else (autore, target_id)

    async def livello(guild, membro, lv):
        return staff and membro is not None and membro.id == AUTORE

    async def fetch_ban(utente):
        if not ban_b:
            raise discord.NotFound(SimpleNamespace(status=404, reason=""), "no")
        return SimpleNamespace(reason=ban_b_motivo, user=utente)

    b.fetch_ban = fetch_ban
    righe = []

    async def log(guild, embed):
        righe.append((guild.id, embed.description))

    monkeypatch.setattr(backup_module, "resolve_voce", resolve)
    monkeypatch.setattr(backup_module.command_access, "ha_livello", livello)
    monkeypatch.setattr(backup_module, "post_to_mod_log", log)
    monkeypatch.setattr(backup_module, "lingua_server", AsyncMock(return_value="it"))
    b.membri[AUTORE] = SimpleNamespace(id=AUTORE, top_role=fake_role(B * 10 + 3, "Mod", position=20))
    return a, b, righe


async def _attiva(cog, a):
    await cog.sincronia.callback(cog, _interazione(a), SimpleNamespace(value="attiva"), str(B), True, False)


async def test_ban_di_A_non_tocca_lo_staff_di_B(repos, monkeypatch):
    a, b, righe = _prepara(monkeypatch)
    cog = BackupCog(_Bot(a, b))
    await _attiva(cog, a)
    b.membri[77] = SimpleNamespace(id=77, top_role=fake_role(B * 10 + 5, "Admin", position=40))
    await cog.on_member_ban(a, SimpleNamespace(id=77))
    assert 77 not in b.bannati
    assert righe and righe[0][0] == B  # una riga nel log di B con il motivo


async def test_ban_si_copia_se_autore_staff_e_bersaglio_sotto(repos, monkeypatch):
    a, b, righe = _prepara(monkeypatch)
    cog = BackupCog(_Bot(a, b))
    await _attiva(cog, a)
    b.membri[78] = SimpleNamespace(id=78, top_role=fake_role(B * 10 + 6, "Utente", position=5))
    await cog.on_member_ban(a, SimpleNamespace(id=78))
    await cog.on_member_ban(a, SimpleNamespace(id=79))  # non membro di B: si copia
    assert b.bannati == [78, 79] and not righe


async def test_ban_non_si_copia_se_autore_non_staff_in_B(repos, monkeypatch):
    a, b, righe = _prepara(monkeypatch, staff=False)
    cog = BackupCog(_Bot(a, b))
    await _attiva(cog, a)
    await cog.on_member_ban(a, SimpleNamespace(id=79))
    assert b.bannati == [] and righe


async def test_ban_non_si_copia_se_il_registro_non_si_legge(repos, monkeypatch):
    a, b, righe = _prepara(monkeypatch, autore=None)
    cog = BackupCog(_Bot(a, b))
    await _attiva(cog, a)
    await cog.on_member_ban(a, SimpleNamespace(id=79))
    assert b.bannati == [] and righe


async def test_ban_non_tocca_il_proprietario_di_B(repos, monkeypatch):
    a, b, righe = _prepara(monkeypatch)
    cog = BackupCog(_Bot(a, b))
    await _attiva(cog, a)
    await cog.on_member_ban(a, SimpleNamespace(id=b.owner_id))
    assert b.bannati == []


async def test_ban_non_tocca_chi_sta_sopra_il_bot_o_pari_all_autore(repos, monkeypatch):
    a, b, righe = _prepara(monkeypatch)
    cog = BackupCog(_Bot(a, b))
    await _attiva(cog, a)
    b.membri[80] = SimpleNamespace(id=80, top_role=fake_role(B * 10 + 7, "SopraAutore", position=30))
    b.membri[81] = SimpleNamespace(id=81, top_role=fake_role(B * 10 + 8, "AltoBot", position=60))
    await cog.on_member_ban(a, SimpleNamespace(id=80))
    await cog.on_member_ban(a, SimpleNamespace(id=81))
    assert b.bannati == []


async def test_sban_di_A_non_toglie_il_ban_deciso_in_B(repos, monkeypatch):
    a, b, righe = _prepara(monkeypatch, ban_b_motivo="spam in B")
    cog = BackupCog(_Bot(a, b))
    await _attiva(cog, a)
    await cog.on_member_unban(a, SimpleNamespace(id=88))
    assert b.sbannati == []


async def test_sban_di_A_toglie_il_ban_nato_dalla_sincronia(repos, monkeypatch):
    a, b, righe = _prepara(monkeypatch, ban_b_motivo=sync.motivo_ban(A, "S"))
    cog = BackupCog(_Bot(a, b))
    await _attiva(cog, a)
    await cog.on_member_unban(a, SimpleNamespace(id=88))
    assert b.sbannati == [88]


async def test_sban_nato_da_un_altro_server_non_si_toglie(repos, monkeypatch):
    a, b, righe = _prepara(monkeypatch, ban_b_motivo=sync.motivo_ban(999, "Altro"))
    cog = BackupCog(_Bot(a, b))
    await _attiva(cog, a)
    await cog.on_member_unban(a, SimpleNamespace(id=88))
    assert b.sbannati == []


async def test_sban_con_autore_non_staff_non_si_copia(repos, monkeypatch):
    a, b, righe = _prepara(monkeypatch, staff=False, ban_b_motivo=sync.motivo_ban(A, "S"))
    cog = BackupCog(_Bot(a, b))
    await _attiva(cog, a)
    await cog.on_member_unban(a, SimpleNamespace(id=88))
    assert b.sbannati == [] and righe


def test_motivo_ban_riconoscibile():
    m = sync.motivo_ban(A, "S" * 600)
    assert len(m) == 512 and sync.ban_nato_dalla_sincronia(m, A) and not sync.ban_nato_dalla_sincronia(m, B)
    assert not sync.ban_nato_dalla_sincronia(None, A)


# ---------------------------------------------------------------------------
# SC5-5: tempban e sban fatto a mano
# ---------------------------------------------------------------------------
from datetime import datetime, timedelta, timezone  # noqa: E402
from unittest.mock import MagicMock  # noqa: E402

import cogs.moderation.actions as actions  # noqa: E402
import cogs.moderation.ban_appeal as ban_appeal_module  # noqa: E402
from core.repositories.moderation_repo import moderation_repo  # noqa: E402
from core.scheduler import scheduler  # noqa: E402
from tests.support.discord_fakes import fake_member  # noqa: E402
from tests.test_moderation_appelli import G, UTENTE, amb  # noqa: E402,F401


async def _tempban_con_scadenza(motivo="1 giorno"):
    caso = await moderation_repo.create_case(guild_id=G, user_id=UTENTE, moderator_id=1, action_type="tempban", reason=motivo)
    numero = getattr(caso, "case_number", caso)
    await scheduler.schedule(G, UTENTE, actions.SCHEDULED_TEMPBAN_EXPIRE, datetime.now(timezone.utc) + timedelta(days=1),
                             {"case_number": numero, "modo": actions.MODO_FUORI})
    return numero


def _cog(bot, monkeypatch):
    sbanna = AsyncMock()
    monkeypatch.setattr(actions.bot_roles, "sbanna", sbanna)
    monkeypatch.setattr(actions, "post_to_mod_log", AsyncMock())
    cog = actions.ModerationActionsCog.__new__(actions.ModerationActionsCog)
    cog.bot = bot
    bot.user.id = 999
    return cog, sbanna


async def test_sban_manuale_cancella_la_scadenza_del_tempban(amb, monkeypatch):
    server, _, bot = amb
    await _tempban_con_scadenza()
    server.fetch_ban = AsyncMock(side_effect=discord.NotFound(MagicMock(status=404), "no"))
    await ban_appeal_module.chiudi_casi_dopo_sban(server, fake_member(UTENTE), 999)
    assert await scheduler.list_pending_for_user(UTENTE, actions.SCHEDULED_TEMPBAN_EXPIRE, 10) == []


async def test_scadenza_non_sbanna_se_il_caso_e_chiuso(amb, monkeypatch):
    server, _, bot = amb
    numero = await _tempban_con_scadenza()
    await moderation_repo.revoke_case(G, numero, revoked_by=1)
    cog, sbanna = _cog(bot, monkeypatch)
    server.fetch_ban = AsyncMock(return_value=SimpleNamespace(reason="1 giorno", user=None))
    await cog.handle_tempban_expire(G, UTENTE, {"case_number": numero, "modo": actions.MODO_FUORI})
    assert not sbanna.await_count


async def test_scadenza_non_sbanna_un_ban_di_un_altro_motivo(amb, monkeypatch):
    server, _, bot = amb
    numero = await _tempban_con_scadenza()
    cog, sbanna = _cog(bot, monkeypatch)
    server.fetch_ban = AsyncMock(return_value=SimpleNamespace(reason="Ban permanente a mano", user=None))
    await cog.handle_tempban_expire(G, UTENTE, {"case_number": numero, "modo": actions.MODO_FUORI})
    assert not sbanna.await_count


async def test_scadenza_sbanna_il_ban_del_tempban(amb, monkeypatch):
    server, _, bot = amb
    numero = await _tempban_con_scadenza()
    cog, sbanna = _cog(bot, monkeypatch)
    server.fetch_ban = AsyncMock(return_value=SimpleNamespace(reason="1 giorno", user=None))
    await cog.handle_tempban_expire(G, UTENTE, {"case_number": numero, "modo": actions.MODO_FUORI})
    assert sbanna.await_count == 1


# ---------------------------------------------------------------------------
# SC5-2/3/4: gilde (/monete-clan crea e sciogli)
# ---------------------------------------------------------------------------
from core import gilda_nome_logic as gnl  # noqa: E402


@pytest.fixture
def ambiente(monkeypatch):
    stato = {"clan": None, "prenotati": set(), "gilde": 0}
    repo = MagicMock()
    repo.get_member_clan_in_guild = AsyncMock(side_effect=lambda g, u: stato["clan"])
    repo.is_tag_taken = AsyncMock(return_value=False)

    async def prenota(guild_id, user_id, ore):
        if user_id in stato["prenotati"]:
            return False
        stato["prenotati"].add(user_id)
        return True

    async def rilascia(guild_id, user_id):
        stato["prenotati"].discard(user_id)

    repo.prenota_creazione = AsyncMock(side_effect=prenota)
    repo.rilascia_creazione = AsyncMock(side_effect=rilascia)
    repo.conta_gilde = AsyncMock(side_effect=lambda g: stato["gilde"])

    async def crea(guild_id, **kw):
        stato["clan"] = SimpleNamespace(id=1, owner_id=5, category_id=900, tag=kw["tag"], name=kw["name"])
        return 1
    repo.create_clan = AsyncMock(side_effect=crea)
    repo.set_category_id = AsyncMock()
    repo.list_members = AsyncMock(return_value=[])

    async def cancella(_):
        stato["clan"] = None
    repo.delete_clan = AsyncMock(side_effect=cancella)
    monkeypatch.setattr(lv, "guild_clan_repo", repo)
    monkeypatch.setattr(lv.db, "is_module_active_for_guild", AsyncMock(return_value=True))
    for nome in ("sync_member_clan_role", "clear_member_clan_presence", "clear_clan_officers_presence"):
        monkeypatch.setattr(lv, nome, AsyncMock())
    monkeypatch.setattr(lv, "testo_per", AsyncMock(side_effect=lambda i, k, **kw: f"{k} {kw}"))
    monkeypatch.setattr(lv, "motivo_registro", AsyncMock(return_value="motivo"))
    categoria = MagicMock(channels=[], delete=AsyncMock())
    guild = MagicMock(id=10, default_role=object(), me=object())
    guild.create_category = AsyncMock(return_value=categoria)
    guild.get_channel = MagicMock(return_value=categoria)
    utente = MagicMock(spec=discord.Member, id=5)
    inter = MagicMock(guild=guild, user=utente)
    inter.response.defer = AsyncMock()
    inter.followup.send = AsyncMock()
    return SimpleNamespace(cog=lv.LevelingCog.__new__(lv.LevelingCog), guild=guild, inter=inter, utente=utente, stato=stato)


async def test_gilda_una_creazione_ogni_24_ore(ambiente):
    a = ambiente
    for _ in range(10):
        await lv.LevelingCog.clan_crea.callback(a.cog, a.inter, "AAA", "Gilda")
        await lv.LevelingCog.clan_sciogli.callback(a.cog, a.inter)
    assert a.guild.create_category.await_count == 1


async def test_gilda_tetto_per_server(ambiente):
    a = ambiente
    a.stato["gilde"] = gnl.MAX_GILDE_PER_SERVER
    await lv.LevelingCog.clan_crea.callback(a.cog, a.inter, "AAA", "Gilda")
    assert a.guild.create_category.await_count == 0
    assert "leveling_gilda_troppe" in a.inter.followup.send.await_args.args[0]
    assert a.stato["prenotati"] == set()  # il rifiuto non consuma la creazione del giorno


async def test_gilda_creazione_fallita_rilascia_la_pausa(ambiente):
    a = ambiente
    a.guild.create_category = AsyncMock(side_effect=discord.HTTPException(MagicMock(status=500, reason=""), "x"))
    await lv.LevelingCog.clan_crea.callback(a.cog, a.inter, "AAA", "Gilda")
    assert a.stato["prenotati"] == set()


async def test_gilda_nome_pulito_e_messaggio_senza_menzioni(ambiente):
    a = ambiente
    nome = "<@111111111111111111> Lupi discord.gg/abc\u200b\u202e"
    await lv.LevelingCog.clan_crea.callback(a.cog, a.inter, "LUP", nome)
    nome_categoria = a.guild.create_category.await_args.kwargs["name"]
    assert "\u202e" not in nome_categoria and "discord.gg" not in nome_categoria and "<@" not in nome_categoria
    assert nome_categoria == "[LUP] Lupi"
    kw = a.inter.followup.send.await_args.kwargs
    assert kw["allowed_mentions"].users is False and kw["allowed_mentions"].roles is False


async def test_gilda_nome_che_imita_lo_staff_rifiutato(ambiente):
    a = ambiente
    await lv.LevelingCog.clan_crea.callback(a.cog, a.inter, "AAA", "Staff iYokai")
    await lv.LevelingCog.clan_crea.callback(a.cog, a.inter, "MOD", "Lupi")
    assert a.guild.create_category.await_count == 0 and a.stato["prenotati"] == set()


async def test_gilda_sciolta_senza_menzioni(ambiente):
    a = ambiente
    await lv.LevelingCog.clan_crea.callback(a.cog, a.inter, "AAA", "Gilda")
    await lv.LevelingCog.clan_sciogli.callback(a.cog, a.inter)
    assert a.inter.followup.send.await_args.kwargs["allowed_mentions"].users is False


async def test_gilda_il_capo_non_gestisce_i_canali_della_categoria(ambiente):
    a = ambiente
    await lv.LevelingCog.clan_crea.callback(a.cog, a.inter, "BBB", "Gilda")
    overwrites = a.guild.create_category.await_args.kwargs["overwrites"]
    assert not overwrites[a.utente].manage_channels


def test_nome_gilda_logica_pura():
    assert gnl.valida_gilda("AAA", "Lupi d'argento") == ("Lupi d'argento", None)
    assert gnl.valida_gilda("AAA", "Mоd squad")[1] == gnl.ERRORE_NOME_STAFF  # o cirillica
    assert gnl.valida_gilda("AAA", "Moderatori")[0] == "Moderatori"  # parola intera: «mod» non basta dentro un'altra
    assert gnl.valida_gilda("AAA", "\u202e\u200b <@1>")[1] == gnl.ERRORE_NOME_VUOTO
    assert len(gnl.nome_categoria("AAAAA", "x" * 64)) <= 100


# SC5-3: la gestione dei canali solo sui canali, non sulla categoria
import core.guild_clan_role_service as rs  # noqa: E402


def _canale(overwrites=None):
    c = MagicMock()
    c.overwrites = overwrites or {}
    c.overwrites_for = MagicMock(side_effect=lambda m: (overwrites or {}).get(m, discord.PermissionOverwrite()))
    c.set_permissions = AsyncMock()
    return c


@pytest.fixture
def senza_pausa(monkeypatch):
    monkeypatch.setattr(rs, "PAUSA_CHIAMATE_SECONDI", 0)


async def test_ufficiale_sulla_categoria_non_gestisce_i_canali(senza_pausa):
    membro = MagicMock(spec=discord.Member)
    c1, c2 = _canale(), _canale({membro: discord.PermissionOverwrite(manage_channels=True)})
    categoria = MagicMock(channels=[c1, c2])
    categoria.set_permissions = AsyncMock()
    await rs.grant_officer_access(categoria, membro)
    assert categoria.set_permissions.await_args.kwargs["overwrite"].manage_channels is None
    assert c1.set_permissions.await_args.kwargs["overwrite"].manage_channels is True  # canale già comprato
    c2.set_permissions.assert_not_awaited()  # lo aveva già


async def test_chi_esce_perde_anche_la_gestione_dei_canali(senza_pausa):
    membro = MagicMock(spec=discord.Member)
    c1 = _canale({membro: discord.PermissionOverwrite(manage_channels=True)})
    c2 = _canale()
    categoria = MagicMock(channels=[c1, c2])
    categoria.set_permissions = AsyncMock()
    await rs.revoke_access(categoria, membro)
    c1.set_permissions.assert_awaited_once_with(membro, overwrite=None)
    c2.set_permissions.assert_not_awaited()


async def test_gilda_esistente_corretta_una_volta_sola(senza_pausa):
    capo = MagicMock(spec=discord.Member)
    bot = MagicMock(spec=discord.Member)
    guild = MagicMock(me=bot)
    canale = _canale()
    categoria = MagicMock(channels=[canale])
    categoria.overwrites = {capo: discord.PermissionOverwrite(view_channel=True, manage_channels=True),
                            bot: discord.PermissionOverwrite(manage_channels=True)}
    categoria.overwrites_for = MagicMock(side_effect=lambda m: categoria.overwrites[m])

    async def imposta(membro, overwrite=None):
        categoria.overwrites[membro] = overwrite
    categoria.set_permissions = AsyncMock(side_effect=imposta)
    assert await rs.ripara_gilda(guild, categoria) == 1
    assert canale.set_permissions.await_args.args[0] is capo  # prima il canale...
    assert categoria.overwrites[capo].manage_channels is None and categoria.overwrites[capo].view_channel  # ...poi la categoria
    assert categoria.overwrites[bot].manage_channels  # il bot non si tocca
    chiamate = categoria.set_permissions.await_count
    assert await rs.ripara_gilda(guild, categoria) == 0 and categoria.set_permissions.await_count == chiamate


async def test_compra_canale_da_la_gestione_a_capo_e_ufficiali(ambiente, monkeypatch, senza_pausa):
    a = ambiente
    ufficiale = MagicMock(spec=discord.Member, id=6)
    simple = SimpleNamespace
    a.stato["clan"] = simple(id=1, owner_id=5, category_id=900, tag="AAA", name="G", channels_unlocked=0,
                             total_voice_ticks=10**9, treasury_balance=10**9)
    repo = lv.guild_clan_repo
    repo.get_member = AsyncMock(return_value=simple(role="owner"))
    repo.unlock_channel = AsyncMock(return_value=True)
    repo.list_members = AsyncMock(return_value=[simple(user_id=5, role="owner"), simple(user_id=6, role="admin"),
                                                simple(user_id=7, role="member")])
    nuovo = MagicMock()
    nuovo.set_permissions = AsyncMock()
    a.guild.create_text_channel = AsyncMock(return_value=nuovo)
    a.guild.get_member = MagicMock(side_effect=lambda uid: {5: a.utente, 6: ufficiale}.get(uid))
    categoria = a.guild.get_channel.return_value
    categoria.overwrites = {}
    monkeypatch.setattr(lv, "ripara_gilda", AsyncMock())
    monkeypatch.setattr(lv, "lingua_server", AsyncMock(return_value="it"))
    await lv.LevelingCog.clan_compra_canale.callback(a.cog, a.inter, "testuale", "chat")
    assert {c.args[0] for c in nuovo.set_permissions.await_args_list} == {a.utente, ufficiale}


# ---------------------------------------------------------------------------
# SC5-6: vocali temporanei (pausa sul generatore, nome filtrato)
# ---------------------------------------------------------------------------
import cogs.voice_temp.voice_temp as vt  # noqa: E402
from tests.support.area import area

lv = area("cogs.leveling.leveling")  # noqa: E402


def _cog_vocale(monkeypatch, *, suoi=()):
    cog = vt.VoiceTempCog.__new__(vt.VoiceTempCog)
    cog.bot = MagicMock()
    cog._ultime_creazioni = vt.BoundedCache(max_size=100)
    crea = AsyncMock(return_value=MagicMock())
    monkeypatch.setattr(vt, "_create_temp_channel", crea)
    monkeypatch.setattr(vt.VoiceTempCog, "_sposta", AsyncMock())
    monkeypatch.setattr(vt.voice_temp_repo, "canali_di", AsyncMock(return_value=list(suoi)))
    monkeypatch.setattr(vt, "motivo_registro", AsyncMock(return_value="m"))
    return cog, crea


async def test_generatore_una_creazione_per_pausa(monkeypatch):
    cog, crea = _cog_vocale(monkeypatch)
    guild, membro = MagicMock(id=1), MagicMock(id=2)
    for _ in range(5):
        await cog._crea_dal_generatore(guild, membro, MagicMock(), MagicMock())
    assert crea.await_count == 1
    await cog._crea_dal_generatore(guild, MagicMock(id=3), MagicMock(), MagicMock())  # un'altra persona
    assert crea.await_count == 2


async def test_generatore_dopo_la_pausa_si_crea_di_nuovo(monkeypatch):
    cog, crea = _cog_vocale(monkeypatch)
    guild, membro = MagicMock(id=1), MagicMock(id=2)
    await cog._crea_dal_generatore(guild, membro, MagicMock(), MagicMock())
    cog._ultime_creazioni.set((1, 2), vt.time.monotonic() - vt.PAUSA_GENERATORE_SECONDI - 1)
    await cog._crea_dal_generatore(guild, membro, MagicMock(), MagicMock())
    assert crea.await_count == 2


async def test_generatore_nella_pausa_riporta_nel_suo_canale(monkeypatch):
    cog, crea = _cog_vocale(monkeypatch, suoi=[77])
    suo = MagicMock(spec=discord.VoiceChannel)
    guild, membro = MagicMock(id=1), MagicMock(id=2)
    membro.move_to = AsyncMock()
    guild.get_channel = MagicMock(return_value=suo)
    await cog._crea_dal_generatore(guild, membro, MagicMock(), MagicMock())
    await cog._crea_dal_generatore(guild, membro, MagicMock(), MagicMock())
    assert crea.await_count == 1
    membro.move_to.assert_awaited_once()
    assert membro.move_to.await_args.args[0] is suo


@pytest.mark.parametrize("nome", ["entra su discord.gg/abc", "\u202e\u200b", "sala badword qui"])
async def test_vocali_rename_rifiuta_nomi_non_ammessi(monkeypatch, nome):
    from core.automod_parole_logic import costruisci
    cog = vt.VoiceTempCog.__new__(vt.VoiceTempCog)
    canale = MagicMock()
    monkeypatch.setattr(vt.VoiceTempCog, "_get_managed_channel_or_reply", AsyncMock(return_value=canale))
    filtro = costruisci(False, ("badword",), ())
    monkeypatch.setattr(vt, "filtro_del_server", AsyncMock(return_value=(filtro, None)))
    monkeypatch.setattr(vt, "testo_per", AsyncMock(return_value="no"))
    rinomina = AsyncMock()
    monkeypatch.setattr(vt, "rename_channel", rinomina)
    inter = MagicMock(guild=MagicMock(id=1))
    inter.response.send_message = AsyncMock()
    await vt.VoiceTempCog.rename.callback(cog, inter, nome)
    inter.response.send_message.assert_awaited_once()
    rinomina.assert_not_awaited()


async def test_vocali_rename_nome_pulito_passa(monkeypatch):
    from core.automod_parole_logic import costruisci
    cog = vt.VoiceTempCog.__new__(vt.VoiceTempCog)
    canale = MagicMock(id=5)
    monkeypatch.setattr(vt.VoiceTempCog, "_get_managed_channel_or_reply", AsyncMock(return_value=canale))
    monkeypatch.setattr(vt, "filtro_del_server", AsyncMock(return_value=(costruisci(False), None)))
    monkeypatch.setattr(vt, "testo_per", AsyncMock(return_value="ok"))
    monkeypatch.setattr(vt, "motivo_registro", AsyncMock(return_value="m"))
    monkeypatch.setattr(vt.rename_tracker, "seconds_until_allowed", lambda _id: 0)
    rinomina = AsyncMock()
    monkeypatch.setattr(vt, "rename_channel", rinomina)
    inter = MagicMock(guild=MagicMock(id=1))
    inter.response.defer = AsyncMock()
    inter.followup.send = AsyncMock()
    await vt.VoiceTempCog.rename.callback(cog, inter, "Sala \u200bdei lupi")
    assert rinomina.await_args.args[1] == "Sala dei lupi"
