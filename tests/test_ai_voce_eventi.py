"""
tests/test_ai_voce_eventi.py
============================
La voce nella vita del server (VO2, #142): interruttori degli eventi (spenti di partenza), saluti nella lingua del
saluto, frasi nelle lingue, pausa per evento e aggancio dei cog. Database vero, Discord e motore finti.
"""

import random
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

from cogs.ai import voce
from core import voce_eventi_logic as ev
from core import voice_saluti_logic as saluti
from core.database import db
from core.i18n import t
from core.repositories.ai_voce_repo import ai_voce_repo
from core.voice_client import ServizioVoce, imposta_servizio_voce
from tests.support.discord_fakes import fake_interaction, fake_text_channel
from tests.test_ai_voce import MotoreFinto

G = 9301


@pytest.fixture
def repo(clean_db, monkeypatch):
    monkeypatch.setattr(ai_voce_repo, "_pool_provider", lambda: clean_db)
    monkeypatch.setattr(db, "_pool", clean_db, raising=False)
    yield ai_voce_repo
    imposta_servizio_voce(None)
    ev.registra_bot(None)


def _cog():
    cog = voce.AiVoceCog.__new__(voce.AiVoceCog)
    cog.bot = MagicMock()
    cog.pause = ev.PausaEventi()
    return cog


# ------------------------------------------------------------ logica
def test_codice_lingua_dal_locale():
    assert ev.codice_lingua("en-US") == "en" and ev.codice_lingua("zh-CN") == "zh" and ev.codice_lingua("xx") == "en"


def test_ogni_evento_ha_frasi_in_tutte_le_lingue():
    for lingua in ("it", "en-US", "de", "es-ES", "fr", "ja", "ko", "ru", "uk", "zh-CN"):
        for e in ev.EVENTI:
            if e == "saluti" or e in ev.NARRATI or e in ev.PROPRI:
                continue
            for chiave in (f"voce_ev_{e}_nome_1", f"voce_ev_{e}_nome_2", f"voce_ev_{e}_tutti"):
                testo = t(chiave, lingua, nome="Anna", livello=3)
                assert testo != chiave and "{" not in testo, (lingua, chiave)


def test_frase_senza_nome_pronunciabile_e_fissa():
    frase, fissa = ev.frase_evento("compleanno", "it", ["x_y_z"], random.Random(1))
    assert fissa is True and "festeggiati" in frase
    frase, fissa = ev.frase_evento("livello", "en-US", ["Anna"], random.Random(1), livello=7)
    assert fissa is False and "Anna" in frase and "7" in frase


def test_evento_sconosciuto_e_rifiutato():
    with pytest.raises(ValueError):
        ev.frase_evento("inventato", "it")


def test_pausa_per_server_ed_evento():
    p = ev.PausaEventi()
    assert p.ammesso(1, "livello", 100.0) is True
    assert p.ammesso(1, "livello", 110.0) is False      # dentro la pausa
    assert p.ammesso(2, "livello", 110.0) is True       # altro server
    assert p.ammesso(1, "compleanno", 110.0) is True    # altro evento
    assert p.ammesso(1, "livello", 100.0 + ev.PAUSE["livello"] + 1) is True


def test_saluto_inglese_risponde_in_inglese():
    assert saluti.lingua_del_saluto("good morning") == "en" and saluti.lingua_del_saluto("buongiorno") == "it"
    frase, fissa = saluti.frase_saluto("buongiorno", ["Anna", "Luca"], random.Random(1), lingua="en")
    assert "Anna and Luca" in frase and "Good morning" in frase and fissa is False
    frase, fissa = saluti.frase_saluto("ciao", [], random.Random(1), lingua="en")
    assert "everyone" in frase and fissa is True


def test_raccolta_tiene_la_lingua():
    r = saluti.RaccoltaSaluti()
    ora = datetime.now(timezone.utc)
    assert r.aggiungi(5, "ciao", "Anna", ora, "en") is True
    assert r.chiudi_con_lingua(5, ora) == ("ciao", ["Anna"], "en")


# ------------------------------------------------------------ database
async def test_eventi_spenti_di_partenza_e_interruttore(repo):
    assert (await repo.config(G)).eventi == ()
    await repo.imposta(G, attiva=True)
    assert (await repo.config(G)).evento_acceso("livello") is False
    c = await repo.imposta_evento(G, "livello", True)
    assert c.evento_acceso("livello") is True and c.evento_acceso("giveaway") is False
    c = await repo.imposta_evento(G, "livello", True)  # due volte: una sola riga
    assert c.eventi == ("livello",)
    c = await repo.imposta_evento(G, "livello", False)
    assert c.eventi == ()


async def test_evento_acceso_ma_voce_spenta_non_parla(repo):
    c = await repo.imposta_evento(G + 1, "livello", True)
    assert c.attiva is False and c.evento_acceso("livello") is False


async def test_evento_non_valido_nel_repo(repo):
    with pytest.raises(ValueError):
        await repo.imposta_evento(G, "inventato", True)


async def test_migrazione_accende_i_saluti_di_chi_aveva_canali(clean_db):
    await clean_db.execute("INSERT INTO ai_voce_config (guild_id, attiva, canali_saluti) VALUES ($1, true, ARRAY[5]::bigint[])", G + 2)
    sql = open("core/migrations/1070_ai_voce_eventi.sql", encoding="utf-8").read()
    await clean_db.execute(sql)
    assert (await clean_db.fetchval("SELECT eventi FROM ai_voce_config WHERE guild_id=$1", G + 2)) == ["saluti"]


# ------------------------------------------------------------ cog
async def test_saluti_solo_con_interruttore_acceso(repo, monkeypatch):
    cog = _cog()
    cog.raccolta = saluti.RaccoltaSaluti()
    import asyncio
    creati = []
    monkeypatch.setattr(asyncio, "create_task", lambda c: (creati.append(1), c.close()))
    msg = MagicMock(content="buongiorno")
    msg.guild.id, msg.channel.id, msg.author.bot = G + 3, 77, False
    msg.author.display_name = "Anna"
    await repo.imposta(G + 3, attiva=True, canali_saluti=[77])
    await cog.on_message(msg)
    assert creati == []                                   # canale scelto ma saluti spenti
    await repo.imposta_evento(G + 3, "saluti", True)
    await cog.on_message(msg)
    assert creati == [1]


async def test_imposta_evento_dal_comando(repo):
    cog = _cog()
    i = fake_interaction()
    i.guild_id = G + 4
    await repo.imposta(G + 4, attiva=True)
    await voce.AiVoceCog.voce_imposta.callback(cog, i, evento="saluti", acceso=True)
    assert (await repo.config(G + 4)).evento_acceso("saluti")
    await voce.AiVoceCog.voce_imposta.callback(cog, i, evento="saluti", acceso=False)
    assert not (await repo.config(G + 4)).evento_acceso("saluti")


async def test_evento_vocale_rispetta_interruttore_pausa_e_motore(repo, monkeypatch):
    parla = AsyncMock(return_value=True)
    monkeypatch.setattr(voce, "parla", parla)
    cog = _cog()
    canale = fake_text_channel()
    await repo.imposta(G + 5, attiva=True)
    imposta_servizio_voce(ServizioVoce(MotoreFinto(), None))
    assert await cog.evento_vocale(G + 5, "livello", canale, ["Anna"], "it", livello=4) is False  # interruttore spento
    await repo.imposta_evento(G + 5, "livello", True)
    assert await cog.evento_vocale(G + 5, "livello", canale, ["Anna"], "it", livello=4) is True
    assert "Anna" in parla.await_args.args[2] and parla.await_args.kwargs["lingua"] == "it"
    assert await cog.evento_vocale(G + 5, "livello", canale, ["Anna"], "it", livello=5) is False  # pausa
    imposta_servizio_voce(ServizioVoce(None, None))
    assert await cog.evento_vocale(G + 5, "compleanno", canale, [], "it") is False               # motore spento: niente testo in più


async def test_aggancio_senza_cog_non_fa_niente(repo):
    ev.registra_bot(None)
    assert ev.lancia_evento_vocale(G, "livello", MagicMock()) is False
    bot = MagicMock()
    bot.get_cog.return_value = MagicMock()          # evento_vocale non è una coroutine
    ev.registra_bot(bot)
    assert ev.lancia_evento_vocale(G, "livello", MagicMock()) is False


async def test_aggancio_lancia_il_vocale(repo):
    cog = MagicMock()
    cog.evento_vocale = AsyncMock(return_value=True)
    bot = MagicMock()
    bot.get_cog.return_value = cog
    ev.registra_bot(bot)
    assert ev.lancia_evento_vocale(G, "livello", MagicMock(), ["Anna"], None, livello=3) is True
    import asyncio
    await asyncio.sleep(0)
    cog.evento_vocale.assert_awaited_once()


# ------------------------------------------------------------ benvenuto dopo la verifica (voce 2)
from cogs.security.verify import VerifyCog  # noqa: E402
from tests.test_verify_risposta_subito import Scenario, scenario  # noqa: E402,F401


async def test_verifica_riuscita_lancia_il_benvenuto_nella_lingua_del_client(scenario, clean_db, monkeypatch):
    import discord
    from core.repositories.greetings_repo import greetings_repo
    canale = MagicMock(spec=discord.TextChannel)
    scenario.server.get_channel = MagicMock(return_value=canale)
    monkeypatch.setattr(greetings_repo, "get_config", AsyncMock(return_value=MagicMock(welcome_channel_id=555)))
    lancio = MagicMock(return_value=True)
    monkeypatch.setattr(ev, "lancia_evento_vocale", lancio)
    await scenario.configura(captcha=False)
    esito = await scenario.cog.run_checks_and_finalize(scenario.server, scenario.utente, True, lingua_client="ja")
    assert esito.success
    args = lancio.call_args.args
    assert args[1] == "benvenuto" and args[2] is canale and args[4] == "ja"


async def test_verifica_senza_canale_di_benvenuto_non_lancia_niente(scenario, clean_db, monkeypatch):
    from core.repositories.greetings_repo import greetings_repo
    monkeypatch.setattr(greetings_repo, "get_config", AsyncMock(return_value=MagicMock(welcome_channel_id=None)))
    lancio = MagicMock()
    monkeypatch.setattr(ev, "lancia_evento_vocale", lancio)
    await scenario.configura(captcha=False)
    esito = await scenario.cog.run_checks_and_finalize(scenario.server, scenario.utente, True)
    assert esito.success
    lancio.assert_not_called()


async def test_benvenuto_dalla_verifica_parla_solo_con_interruttore(repo, monkeypatch):
    parla = AsyncMock(return_value=True)
    monkeypatch.setattr(voce, "parla", parla)
    imposta_servizio_voce(ServizioVoce(MotoreFinto(), None))
    await repo.imposta(G + 6, attiva=True)
    cog = _cog()
    assert await cog.evento_vocale(G + 6, "benvenuto", fake_text_channel(), ["Giulia"], "it") is False
    await repo.imposta_evento(G + 6, "benvenuto", True)
    assert await cog.evento_vocale(G + 6, "benvenuto", fake_text_channel(), ["Giulia"], "it") is True
    assert "Giulia" in parla.await_args.args[2] and parla.await_args.kwargs["lingua"] == "it"


async def test_lingua_senza_voce_ricade_sull_inglese_o_tace(repo, monkeypatch):
    """Il motore dice solo l'italiano: una lingua che non sa dire non diventa un messaggio di solo testo in piu'."""
    parla = AsyncMock(return_value=True)
    monkeypatch.setattr(voce, "parla", parla)
    imposta_servizio_voce(ServizioVoce(MotoreFinto(), None))
    await repo.imposta(G + 7, attiva=True)
    await repo.imposta_evento(G + 7, "benvenuto", True)
    assert await _cog().evento_vocale(G + 7, "benvenuto", fake_text_channel(), ["Giulia"], "ja") is False
    parla.assert_not_awaited()


# ------------------------------------------------------------ agganci negli altri cog (voce 3)
from tests.test_birthdays import _Scena as _ScenaCompleanno  # noqa: E402
from tests.test_giveaway_extra import GiveawayOpzioni, _scena_fine, concludi  # noqa: E402
from tests.test_leveling_premi_b2 import annuncio, premi, scena  # noqa: E402,F401
import cogs.utility.reminders as _mod_promemoria  # noqa: E402
import core.birthday_worker as _mod_compleanni  # noqa: E402
import core.giveaway_fine as _mod_giveaway  # noqa: E402
from tests.support.area import area

_mod_livelli = area("cogs.leveling.leveling")  # noqa: E402


async def test_compleanno_lancia_la_voce_con_i_nomi(monkeypatch):
    lancio = MagicMock()
    monkeypatch.setattr(_mod_compleanni, "lancia_evento_vocale", lancio)
    s = _ScenaCompleanno()
    await s.worker.tick(s.bot, s.ora)
    args = lancio.call_args.args
    assert args[:3] == (1, "compleanno", s.canale) and len(args[3]) == 2


async def test_compleanno_senza_festeggiati_non_lancia(monkeypatch):
    lancio = MagicMock()
    monkeypatch.setattr(_mod_compleanni, "lancia_evento_vocale", lancio)
    s = _ScenaCompleanno(utenti=())
    await s.worker.tick(s.bot, s.ora)
    lancio.assert_not_called()


async def test_livello_lancia_la_voce_solo_nei_canali_di_testo(annuncio, monkeypatch):
    cog, guild, membro, premi, _ = annuncio
    lancio = MagicMock()
    monkeypatch.setattr(_mod_livelli, "lancia_evento_vocale", lancio)
    canale = fake_text_channel()
    canale.send = AsyncMock()
    await cog._annuncia_level_up(membro, guild, canale, 5, _mod_livelli.LevelingSettings(), 4)
    assert lancio.call_args.args[:2] == (guild.id, "livello") and lancio.call_args.kwargs == {"livello": 5}
    lancio.reset_mock()
    privato = MagicMock()
    privato.send = AsyncMock()
    await cog._annuncia_level_up(membro, guild, privato, 6, _mod_livelli.LevelingSettings(), 5)
    lancio.assert_not_called()                          # non e' un canale di testo (es. messaggi privati)


async def test_giveaway_lancia_la_voce_dopo_l_annuncio(monkeypatch):
    lancio = MagicMock()
    monkeypatch.setattr(_mod_giveaway, "lancia_evento_vocale", lancio)
    giveaway, guild, canale, membro, _ = _scena_fine()
    await concludi(canale, guild, giveaway, [5], GiveawayOpzioni(guild_id=1), "it")
    assert lancio.call_args.args[1] == "giveaway" and lancio.call_args.args[2] is canale


async def test_giveaway_senza_vincitori_resta_muto(monkeypatch):
    lancio = MagicMock()
    monkeypatch.setattr(_mod_giveaway, "lancia_evento_vocale", lancio)
    giveaway, guild, canale, membro, _ = _scena_fine()
    await concludi(canale, guild, giveaway, [], GiveawayOpzioni(guild_id=1), "it")
    lancio.assert_not_called()


async def test_promemoria_in_privato_lancia_la_voce_senza_il_testo_dell_utente(monkeypatch):
    lancio = MagicMock()
    monkeypatch.setattr(_mod_promemoria, "lancia_evento_vocale", lancio)
    monkeypatch.setattr(_mod_promemoria, "lingua_server", AsyncMock(return_value="it"))
    dm = MagicMock()
    utente = MagicMock(display_name="Anna")
    utente.send = AsyncMock(return_value=MagicMock(channel=dm))
    bot = MagicMock()
    bot.get_user.return_value = utente
    cog = _mod_promemoria.RemindersCog(bot)
    await cog.handle_reminder_fire(G, 5, {"message": "segreto da non dire"})
    args = lancio.call_args.args
    assert args == (G, "promemoria", dm, ["Anna"])


# ------------------------------------------------------------ buongiorno programmato
async def test_buongiorno_una_volta_al_giorno_nell_ora_scelta(repo, monkeypatch):
    import discord
    parla = AsyncMock(return_value=True)
    monkeypatch.setattr(voce, "parla", parla)
    imposta_servizio_voce(ServizioVoce(MotoreFinto(), None))
    gid = G + 8
    canale = MagicMock(spec=discord.TextChannel)
    canale.guild.id = gid
    cog = _cog()
    cog.bot.get_channel.return_value = canale
    await repo.imposta(gid, attiva=True, canale_buongiorno=42, ora_buongiorno=8)
    mattina = datetime(2026, 12, 13, 8, 10, tzinfo=timezone.utc)
    assert await cog.dici_buongiorno(mattina) == 0                    # interruttore spento
    await repo.imposta_evento(gid, "buongiorno", True)
    assert await cog.dici_buongiorno(datetime(2026, 12, 13, 7, 55, tzinfo=timezone.utc)) == 0   # non e' ancora l'ora
    assert await cog.dici_buongiorno(mattina) == 1
    assert await cog.dici_buongiorno(mattina) == 0                    # gia' detto oggi
    assert "Buongiorno a tutti" in parla.await_args.args[2]
    assert await cog.dici_buongiorno(datetime(2026, 12, 14, 8, 1, tzinfo=timezone.utc)) == 1     # il giorno dopo


async def test_buongiorno_senza_canale_o_ora_non_parte(repo):
    gid = G + 9
    await repo.imposta(gid, attiva=True)
    await repo.imposta_evento(gid, "buongiorno", True)
    assert await repo.buongiorno_da_dire(8, datetime(2026, 12, 13).date()) == []


async def test_segna_buongiorno_vale_una_volta_sola(repo):
    gid = G + 10
    oggi = datetime(2026, 12, 13).date()
    await repo.imposta(gid, attiva=True)
    assert await repo.segna_buongiorno(gid, oggi) is True
    assert await repo.segna_buongiorno(gid, oggi) is False


async def test_comando_imposta_canale_e_ora_del_buongiorno(repo):
    i = fake_interaction()
    i.guild_id = G + 11
    canale = MagicMock(id=4242)
    await voce.AiVoceCog.voce_imposta.callback(_cog(), i, evento="buongiorno", acceso=True, canale=canale, ora=9)
    c = await repo.config(G + 11)
    assert (c.canale_buongiorno, c.ora_buongiorno, c.evento_acceso("buongiorno")) == (4242, 9, False)  # voce ancora spenta
    assert "buongiorno" in c.eventi


# ------------------------------------------------------------ voce 4: annunci dello staff (gia' coperti da /admin-ai voce parla)
async def test_annuncio_dello_staff_e_un_vocale_con_traduzione_per_ognuno(repo, monkeypatch):
    parla = AsyncMock(return_value=True)
    monkeypatch.setattr(voce, "parla", parla)
    monkeypatch.setattr(voce, "controlla_testo", AsyncMock(return_value=None))
    import discord
    canale = MagicMock(spec=discord.TextChannel)
    i = fake_interaction()
    i.guild_id = G + 12
    await voce.AiVoceCog.voce_parla.callback(_cog(), i, "Stasera torneo alle nove", canale)
    assert parla.await_args.args[2:4] == ("Stasera torneo alle nove", "ANNOUNCEMENT")
    assert "aivc:tl" in {b.custom_id for b in voce.VocaleView().children}   # «Nella mia lingua»: traduzione per ognuno


# ------------------------------------------------------------ voce 5: AI a voce
def test_limite_per_utente_condiviso():
    r = {}
    assert voce.limite_utente(r, 1) is None
    assert voce.limite_utente(r, 1) is not None          # troppo presto
    assert voce.limite_utente(r, 2) is None              # un'altra persona


async def test_vocale_in_privato_mai_nel_canale(repo, monkeypatch):
    import discord
    parla = AsyncMock(return_value=True)
    monkeypatch.setattr(voce, "parla", parla)
    imposta_servizio_voce(ServizioVoce(MotoreFinto(), None))
    bot = MagicMock()
    bot.get_cog.return_value = None
    voce._RECENTI_APP.clear()
    utente = MagicMock(id=71)
    dm = MagicMock()
    utente.create_dm = AsyncMock(return_value=dm)
    await repo.imposta(G + 13, attiva=True)
    msg = await voce.vocale_in_privato(bot, utente, "Ciao a tutti, questa e' la risposta", guild_id=G + 13, lingua_ui="it")
    assert parla.await_args.args[1] is dm and "privato" in msg
    # troppo presto
    assert await voce.vocale_in_privato(bot, utente, "Ciao a tutti, ancora", guild_id=G + 13, lingua_ui="it") == voce.t("ai_voce_aspetta_secondi", "it", secondi=30)
    # messaggi privati chiusi
    voce._RECENTI_APP.clear()
    utente.create_dm = AsyncMock(side_effect=discord.HTTPException(MagicMock(status=403, reason="x"), "chiusi"))
    assert await voce.vocale_in_privato(bot, utente, "Ciao a tutti, di nuovo", guild_id=G + 13, lingua_ui="it") == voce.t("ai_voce_dm_chiuso", "it")


async def test_vocale_in_privato_rispetta_voce_spenta_e_lingua(repo, monkeypatch):
    parla = AsyncMock(return_value=True)
    monkeypatch.setattr(voce, "parla", parla)
    imposta_servizio_voce(ServizioVoce(MotoreFinto(), None))
    bot = MagicMock()
    bot.get_cog.return_value = None
    voce._RECENTI_APP.clear()
    utente = MagicMock(id=72)
    utente.create_dm = AsyncMock()
    # voce spenta nel server
    assert await voce.vocale_in_privato(bot, utente, "Ciao a tutti", guild_id=G + 14, lingua_ui="it") == voce.t("ai_voce_la_voce_di_yokai_non_e_accesa_in", "it")
    # fuori da un server: nessun controllo del server, ma una lingua senza voce resta solo testo
    assert await voce.vocale_in_privato(bot, utente, "Hello everyone this is the English answer", guild_id=None, lingua_ui="it") == voce.t(voce.SPENTA, "it")
    parla.assert_not_awaited()


async def test_leggi_ad_alta_voce_taglia_filtra_e_manda_nei_privati(repo, monkeypatch):
    invio = AsyncMock(return_value="fatto")
    monkeypatch.setattr(voce, "vocale_in_privato", invio)
    monkeypatch.setattr(voce, "controlla_testo", AsyncMock(return_value=None))
    i = fake_interaction()
    i.guild_id = G + 15
    lungo = ("Una frase lunga. " * 40)
    await voce.leggi_ad_alta_voce(i, MagicMock(content=lungo, embeds=[]))
    assert len(invio.await_args.args[2]) <= voce.MAX_TESTO and invio.await_args.kwargs["guild_id"] == G + 15
    # senza testo
    i2 = fake_interaction()
    await voce.leggi_ad_alta_voce(i2, MagicMock(content="", embeds=[]))
    assert i2.response.send_message.await_count == 1 and invio.await_count == 1
    # parola vietata del server: si ferma prima della voce
    monkeypatch.setattr(voce, "controlla_testo", AsyncMock(return_value="ai_voce_testo_non_trasformabile"))
    i3 = fake_interaction()
    i3.guild_id = G + 15
    await voce.leggi_ad_alta_voce(i3, MagicMock(content="testo qualsiasi", embeds=[]))
    assert invio.await_count == 1 and i3.response.send_message.await_count == 1


async def test_scrivi_a_voce_manda_anche_il_vocale(monkeypatch):
    from cogs.ai import summaries
    invio = AsyncMock(return_value="fatto in privato")
    monkeypatch.setattr(voce, "vocale_in_privato", invio)
    risposta = MagicMock(testo="La risposta", da_cache=False)
    monkeypatch.setattr(summaries, "chiedi", AsyncMock(return_value=(risposta, None)))
    monkeypatch.setattr(summaries, "embed_risposta", MagicMock(return_value=MagicMock()))
    cog = summaries.AiRiassuntiCog.__new__(summaries.AiRiassuntiCog)
    i = fake_interaction()
    await summaries.AiRiassuntiCog.scrivi.callback(cog, i, "Scrivi una poesia", False, True)
    assert invio.await_args.args[2] == "La risposta"
    i2 = fake_interaction()
    invio.reset_mock()
    await summaries.AiRiassuntiCog.scrivi.callback(cog, i2, "Scrivi una poesia", False, False)
    invio.assert_not_awaited()


# ------------------------------------------------------------ dungeon e boss raccontati
def test_dungeon_e_boss_dicono_il_testo_della_libreria_con_audio_fisso():
    assert ev.frase_evento("dungeon", "it", [], testo="La porta si apre.") == ("La porta si apre.", True)
    assert ev.frase_evento("boss", "en-US", [], testo="Gashadokuro. Un teschio.") == ("Gashadokuro. Un teschio.", True)


async def test_stanza_del_dungeon_lancia_il_racconto(monkeypatch):
    from cogs.ai import dungeon
    lancio = MagicMock()
    monkeypatch.setattr(dungeon, "lancia_evento_vocale", lancio)
    messaggio = MagicMock()
    messaggio.edit = AsyncMock()
    monkeypatch.setattr(dungeon, "_messaggio", AsyncMock(return_value=messaggio))
    monkeypatch.setattr(dungeon, "embed_stanza", MagicMock(return_value=MagicMock()))
    monkeypatch.setattr(dungeon, "lingua_risposta", AsyncMock(return_value="it"))
    nodo = MagicMock(testo="Una porta antica.", finale=True, scelte=())
    p = MagicMock(guild_id=G + 16)
    await dungeon._mostra_stanza(MagicMock(), p, MagicMock(), nodo, 2)
    assert lancio.call_args.args[:2] == (G + 16, "dungeon") and lancio.call_args.kwargs == {"testo": "Una porta antica."}


async def test_eventi_narrati_hanno_interruttore_e_pausa(repo, monkeypatch):
    parla = AsyncMock(return_value=True)
    monkeypatch.setattr(voce, "parla", parla)
    imposta_servizio_voce(ServizioVoce(MotoreFinto(), None))
    await repo.imposta(G + 17, attiva=True)
    cog = _cog()
    assert await cog.evento_vocale(G + 17, "dungeon", fake_text_channel(), [], "it", testo="Una porta antica.") is False
    await repo.imposta_evento(G + 17, "dungeon", True)
    assert await cog.evento_vocale(G + 17, "dungeon", fake_text_channel(), [], "it", testo="Una porta antica.") is True
    assert parla.await_args.args[2] == "Una porta antica." and parla.await_args.kwargs["fisso"] is True
    assert await cog.evento_vocale(G + 17, "dungeon", fake_text_channel(), [], "it", testo="Altra stanza.") is False   # pausa


async def test_assistente_dell_app_a_voce_manda_il_vocale_nei_privati(monkeypatch):
    from cogs.user_app import assistente_app as app
    invio = AsyncMock(return_value="fatto")
    monkeypatch.setattr(voce, "vocale_in_privato", invio)
    monkeypatch.setattr(app, "servizio_ai", lambda: MagicMock(richiedi=AsyncMock(return_value=MagicMock(testo="Usa /promemoria."))))
    cog = app.AssistenteAppCog.__new__(app.AssistenteAppCog)
    cog.bot = MagicMock()
    cog._comandi_e_menu = lambda: ([], [])
    async def senza_ids():
        return {}
    cog._ids = senza_ids
    i = fake_interaction()
    await app.AssistenteAppCog.assistente.callback(cog, i, "Come ricordo?", True)
    assert invio.await_args.args[2] == "Usa /promemoria." and invio.await_args.kwargs["guild_id"] is None
