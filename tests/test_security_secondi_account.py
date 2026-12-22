"""
tests/test_security_secondi_account.py
======================================
D184 (#182): un account nuovo con la stessa impronta del dispositivo di un bannato dalla rete riceve il ban esteso,
collegato al ban. Con la sola IP uguale va in quarantena e lo staff decide.
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from core import account_segnali, ban_vita, oauth_crypto, secondi_account
from core.repositories.account_segnali_repo import AccountSegnaliRepository
from core.repositories.ban_vita_repo import BanVitaRepository
from tests.support.discord_fakes import fake_guild, fake_member, fake_text_channel

CHIAVE = "k" * 40
DISP = "cd34" * 16
IP = "9.9.9.9"
VECCHIO, NUOVO, GUILD, LOG = 910001, 910002, 9600, 9601


@pytest.fixture
def mondo(monkeypatch, clean_db):
    monkeypatch.setattr(account_segnali, "_chiave_cifratura", lambda: oauth_crypto.generate_key())
    monkeypatch.setattr("core.repositories.account_segnali_repo.account_segnali_repo", AccountSegnaliRepository(lambda: clean_db))
    monkeypatch.setattr("core.repositories.ban_vita_repo.ban_vita_repo", BanVitaRepository(lambda: clean_db))
    import core.database as database_module

    monkeypatch.setattr(database_module.db, "_pool", clean_db)
    guild = fake_guild(guild_id=GUILD, name="Server", owner_id=1)
    log = fake_text_channel(LOG)
    log.send = AsyncMock()
    guild.get_channel = MagicMock(side_effect=lambda cid: log if cid == LOG else None)
    membro = fake_member(NUOVO)
    membro.guild = guild
    membro.send = AsyncMock()
    banna = AsyncMock()
    monkeypatch.setattr("core.bot_roles.banna", banna)
    quarantena = AsyncMock(return_value=MagicMock(in_quarantena=True, completo=True))
    monkeypatch.setattr("core.security_quarantine.metti_in_quarantena", quarantena)
    monkeypatch.setattr(secondi_account, "_canale_avvisi", AsyncMock(return_value=log))
    return type("M", (), dict(guild=guild, membro=membro, log=log, banna=banna, quarantena=quarantena))


async def _bannato_con(*, ip=None, dispositivo=None):
    await account_segnali.registra(VECCHIO, ip, dispositivo, "desktop", CHIAVE)
    await ban_vita.segna(VECCHIO, "truffe ripetute su piu server")


async def _nuovo_con(*, ip=None, dispositivo=None):
    await account_segnali.registra(NUOVO, ip, dispositivo, "desktop", CHIAVE)


@pytest.mark.asyncio
async def test_stessa_impronta_del_dispositivo_ban_esteso_e_collegato(mondo):
    await _bannato_con(ip="8.8.8.8", dispositivo=DISP)
    await _nuovo_con(ip="1.1.1.1", dispositivo=DISP)
    esito = await secondi_account.controlla(mondo.guild, mondo.membro)
    assert esito.azione == "ban" and esito.altro_user_id == VECCHIO
    mondo.banna.assert_awaited_once()
    assert "ban" in mondo.banna.await_args.kwargs["reason"].lower() and len(mondo.banna.await_args.kwargs["reason"]) <= 512
    segno = await ban_vita.segno_di(NUOVO)
    assert segno is not None and segno["collegato_a"] == VECCHIO
    mondo.log.send.assert_awaited()
    mondo.quarantena.assert_not_awaited()


@pytest.mark.asyncio
async def test_il_messaggio_privato_parte_prima_del_ban_e_si_cancella_se_il_ban_fallisce(mondo):
    await _bannato_con(dispositivo=DISP)
    await _nuovo_con(dispositivo=DISP)
    ordine = []
    messaggio = MagicMock()
    messaggio.delete = AsyncMock()
    mondo.membro.send = AsyncMock(side_effect=lambda **k: ordine.append("dm") or messaggio)
    mondo.banna.side_effect = lambda *a, **k: ordine.append("ban")
    await secondi_account.controlla(mondo.guild, mondo.membro)
    assert ordine == ["dm", "ban"]
    # ban che fallisce: DM cancellato, nessun segno scritto
    import discord

    await ban_vita_cancella()
    mondo.banna.side_effect = discord.HTTPException(MagicMock(status=500), "no")
    esito = await secondi_account.controlla(mondo.guild, mondo.membro)
    messaggio.delete.assert_awaited()
    assert esito.azione == "ban_fallito" and await ban_vita.segno_di(NUOVO) is None


async def ban_vita_cancella():
    from core.repositories.ban_vita_repo import ban_vita_repo

    await ban_vita_repo._pool.execute("DELETE FROM ban_vita WHERE user_id = $1", NUOVO)


@pytest.mark.asyncio
async def test_sola_ip_uguale_quarantena_e_avviso_senza_ban(mondo):
    await _bannato_con(ip=IP, dispositivo=DISP)
    await _nuovo_con(ip=IP, dispositivo="ef56" * 16)
    esito = await secondi_account.controlla(mondo.guild, mondo.membro)
    assert esito.azione == "quarantena" and esito.altro_user_id == VECCHIO
    mondo.quarantena.assert_awaited_once()
    mondo.banna.assert_not_awaited()
    assert await ban_vita.segno_di(NUOVO) is None
    testo = mondo.log.send.await_args.kwargs["embed"].description
    assert str(VECCHIO) in testo and "n." in testo  # il ban collegato


@pytest.mark.asyncio
async def test_nessuna_corrispondenza_non_fa_niente(mondo):
    await _bannato_con(ip="8.8.8.8", dispositivo=DISP)
    await _nuovo_con(ip="1.1.1.1", dispositivo="ef56" * 16)
    assert (await secondi_account.controlla(mondo.guild, mondo.membro)).azione is None
    mondo.banna.assert_not_awaited(); mondo.quarantena.assert_not_awaited(); mondo.log.send.assert_not_awaited()


@pytest.mark.asyncio
async def test_chi_e_gia_segnato_o_e_il_proprietario_non_si_tocca(mondo):
    await _bannato_con(dispositivo=DISP)
    await _nuovo_con(dispositivo=DISP)
    await ban_vita.segna(NUOVO, "gia segnato da prima")
    assert (await secondi_account.controlla(mondo.guild, mondo.membro)).azione is None
    proprietario = fake_member(1)
    proprietario.guild = mondo.guild
    await account_segnali.registra(1, None, DISP, "desktop", CHIAVE)
    assert (await secondi_account.controlla(mondo.guild, proprietario)).azione is None
    mondo.banna.assert_not_awaited()


@pytest.mark.asyncio
async def test_il_bannato_originale_non_si_confronta_con_se_stesso(mondo):
    await _bannato_con(dispositivo=DISP)
    vecchio = fake_member(VECCHIO)
    vecchio.guild = mondo.guild
    assert (await secondi_account.controlla(mondo.guild, vecchio)).azione is None


@pytest.mark.asyncio
async def test_ban_esteso_crea_il_caso_di_moderazione(mondo, clean_db):
    await _bannato_con(dispositivo=DISP)
    await _nuovo_con(dispositivo=DISP)
    await secondi_account.controlla(mondo.guild, mondo.membro)
    riga = await clean_db.fetchrow("SELECT action_type, user_id FROM moderation_cases WHERE guild_id = $1", GUILD)
    assert riga is not None and riga["action_type"] == "ban" and riga["user_id"] == NUOVO


def test_i_testi_ci_sono_in_tutte_le_lingue():
    import json
    from pathlib import Path

    chiavi = ("secacc_motivo_ban", "secacc_motivo_quarantena", "secacc_dm_ban", "secacc_avviso_ban",
              "secacc_avviso_quarantena", "secacc_esito_ban", "secacc_esito_quarantena")
    for cartella in Path(__file__).resolve().parents[1].joinpath("locales").iterdir():
        if cartella.is_dir():
            testi = json.loads((cartella / "testi.json").read_text(encoding="utf-8"))
            assert all(str(testi.get(k, "")).strip() for k in chiavi), cartella.name


# ------------------------------------------------------------------ nella verifica dal sito
@pytest.mark.asyncio
async def test_la_verifica_dal_sito_ferma_il_secondo_account(monkeypatch, clean_db):
    from core import panel_bridge
    from tests.test_verify_vpn_flusso import GUILD as G, _ambiente, _prepara

    monkeypatch.setattr(account_segnali, "_chiave_cifratura", lambda: oauth_crypto.generate_key())
    monkeypatch.setattr("core.repositories.account_segnali_repo.account_segnali_repo", AccountSegnaliRepository(lambda: clean_db))
    monkeypatch.setattr("core.repositories.ban_vita_repo.ban_vita_repo", BanVitaRepository(lambda: clean_db))
    banna = AsyncMock()
    monkeypatch.setattr("core.bot_roles.banna", banna)
    monkeypatch.setattr(secondi_account, "_canale_avvisi", AsyncMock(return_value=None))
    amb = _ambiente(monkeypatch, clean_db)
    await _prepara(clean_db)
    await _bannato_con(dispositivo=DISP)
    await _nuovo_con(dispositivo=DISP)  # lo stesso PC, collegato col Desktop: identificativo della macchina
    ok, testo = await panel_bridge.verifica_web(
        amb.bot, CHIAVE, G, NUOVO, "9.9.9.9", "Firefox", "it-IT", impronta_dispositivo="ef56" * 16
    )
    assert not ok and "bannato dalla rete iYokai" in testo
    banna.assert_awaited_once()
    assert amb.cog.run_checks_and_finalize.await_count == 0


@pytest.mark.asyncio
async def test_la_verifica_dal_sito_con_lo_stesso_browser_non_banna(monkeypatch, clean_db):
    """L'impronta del browser e' debole (stesso modello di telefono = stessa impronta): solo avviso, la verifica continua."""
    from core import panel_bridge
    from tests.test_verify_vpn_flusso import GUILD as G, _ambiente, _prepara

    monkeypatch.setattr(account_segnali, "_chiave_cifratura", lambda: oauth_crypto.generate_key())
    monkeypatch.setattr("core.repositories.account_segnali_repo.account_segnali_repo", AccountSegnaliRepository(lambda: clean_db))
    monkeypatch.setattr("core.repositories.ban_vita_repo.ban_vita_repo", BanVitaRepository(lambda: clean_db))
    banna = AsyncMock()
    monkeypatch.setattr("core.bot_roles.banna", banna)
    quarantena = AsyncMock(return_value=MagicMock(in_quarantena=True))
    monkeypatch.setattr("core.security_quarantine.metti_in_quarantena", quarantena)
    monkeypatch.setattr(secondi_account, "_canale_avvisi", AsyncMock(return_value=None))
    amb = _ambiente(monkeypatch, clean_db)
    await _prepara(clean_db)
    await account_segnali.registra(VECCHIO, None, DISP, "verifica_web", CHIAVE)
    await ban_vita.segna(VECCHIO, "truffe ripetute su piu server")
    ok, testo = await panel_bridge.verifica_web(
        amb.bot, CHIAVE, G, NUOVO, "9.9.9.9", "Firefox", "it-IT", impronta_dispositivo=DISP
    )
    assert ok, testo  # D216: il solo browser non ferma la verifica
    banna.assert_not_awaited()
    quarantena.assert_not_awaited()


@pytest.mark.asyncio
async def test_la_verifica_dal_sito_in_quarantena_resta_in_attesa(monkeypatch, clean_db):
    from core import panel_bridge
    from tests.test_verify_vpn_flusso import GUILD as G, _ambiente, _prepara

    monkeypatch.setattr(account_segnali, "_chiave_cifratura", lambda: oauth_crypto.generate_key())
    monkeypatch.setattr("core.repositories.account_segnali_repo.account_segnali_repo", AccountSegnaliRepository(lambda: clean_db))
    monkeypatch.setattr("core.repositories.ban_vita_repo.ban_vita_repo", BanVitaRepository(lambda: clean_db))
    quarantena = AsyncMock(return_value=MagicMock(in_quarantena=True))
    monkeypatch.setattr("core.security_quarantine.metti_in_quarantena", quarantena)
    monkeypatch.setattr(secondi_account, "_canale_avvisi", AsyncMock(return_value=None))
    amb = _ambiente(monkeypatch, clean_db)
    await _prepara(clean_db)
    await _bannato_con(ip="9.9.9.9", dispositivo=DISP)
    ok, testo = await panel_bridge.verifica_web(amb.bot, CHIAVE, G, NUOVO, "9.9.9.9", "Firefox", "it-IT")
    assert not ok and "in attesa" in testo
    quarantena.assert_awaited_once()
    assert amb.cog.run_checks_and_finalize.await_count == 0


# ------------------------------------------------------------------ all'ingresso
@pytest.mark.asyncio
async def test_all_ingresso_si_controlla_solo_se_il_server_usa_la_verifica(mondo, clean_db):
    import core.database as database_module
    from cogs.security.alt_detection import AltDetectionCog

    cog = AltDetectionCog(MagicMock())
    await _bannato_con(dispositivo=DISP)
    await _nuovo_con(dispositivo=DISP)
    await cog.on_member_join(mondo.membro)  # modulo spento: niente
    mondo.banna.assert_not_awaited()
    await database_module.db.set_module_active_for_guild(GUILD, "verify", True)
    await cog.on_member_join(mondo.membro)
    mondo.banna.assert_awaited_once()


@pytest.mark.asyncio
async def test_stessa_impronta_del_browser_solo_avviso(mondo):
    """W5, D216: due telefoni dello stesso modello hanno la stessa impronta del browser: per quella solo un avviso."""
    await account_segnali.registra(VECCHIO, None, DISP, "verifica_web", CHIAVE)
    await ban_vita.segna(VECCHIO, "truffe ripetute su piu server")
    await account_segnali.registra(NUOVO, None, DISP, "verifica_web", CHIAVE)
    esito = await secondi_account.controlla(mondo.guild, mondo.membro)
    assert esito.azione == "avviso"
    mondo.banna.assert_not_awaited()
    mondo.quarantena.assert_not_awaited()


def test_browser_e_ip_insieme_restano_quarantena():
    righe = [{"tipo": "browser", "altro": 1, "numero": 1}, {"tipo": "ip", "altro": 2, "numero": 2}]
    assert secondi_account.decidi(righe).azione == "quarantena"
    assert secondi_account.decidi(righe[:1]).azione == "avviso"
