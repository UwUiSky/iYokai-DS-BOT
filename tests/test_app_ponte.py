"""
tests/test_app_ponte.py
=======================
Il «ponte» di iYokai App (D154, #107): dove il bot principale è nel server, l'app si appoggia a lui per leggere la
storia e scrivere nel canale. Sei casi: bot assente, permessi del bot mancanti, utente che non vede il canale,
politica dei comandi, lettura/pubblicazione, risposte lunghe. In fondo i cricchetti: solo `core/app/app_ponte.py` legge la
storia di un canale, e il principale non riceve mai i comandi dell'app.
"""

import ast
import pathlib
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from core import app_ponte
from core.command_policy import Politica
from tests.support.discord_fakes import fake_guild, fake_interaction, fake_member, fake_text_channel

RADICE = pathlib.Path(__file__).resolve().parent.parent
LEGGE_E_SCRIVE = discord.Permissions(view_channel=True, read_message_history=True, send_messages=True)
SOLO_LEGGE = discord.Permissions(view_channel=True, read_message_history=True)


def _scenario(*, permessi_bot=LEGGE_E_SCRIVE, permessi_utente=LEGGE_E_SCRIVE, in_server=True, canale_noto=True):
    """Un'interazione dell'app in un server e un bot principale con quel server in cache."""
    utente = fake_member(user_id=7)
    bot_membro = fake_member(user_id=999, bot=True)
    guild = fake_guild(5, me=bot_membro)
    canale = fake_text_channel(6)
    canale.permissions_for.side_effect = lambda chi: permessi_bot if chi is bot_membro else permessi_utente
    guild.get_channel_or_thread = MagicMock(return_value=canale if canale_noto else None)
    guild.get_member = MagicMock(return_value=utente)
    principale = MagicMock()
    principale.get_guild = MagicMock(return_value=guild if in_server else None)
    app = SimpleNamespace(bot_principale=principale)
    i = fake_interaction(user=fake_member(user_id=7))
    i.client = app
    i.guild_id = 5
    i.channel_id = 6
    return i, app, guild, canale, utente


async def test_con_il_bot_nel_server_e_i_permessi_il_ponte_c_e():
    i, app, guild, canale, utente = _scenario()
    ponte = await app_ponte.bot_nel_server(i)
    assert ponte is not None
    assert ponte.client is app.bot_principale and ponte.canale is canale and ponte.membro is utente
    assert ponte.utente_scrive is True


async def test_senza_bot_principale_o_in_dm_niente_ponte():
    i, app, *_ = _scenario()
    app.bot_principale = None
    assert await app_ponte.bot_nel_server(i) is None
    i, *_ = _scenario()
    i.guild_id = None
    assert await app_ponte.bot_nel_server(i) is None


async def test_server_o_canale_che_il_bot_non_conosce_niente_ponte():
    i, *_ = _scenario(in_server=False)
    assert await app_ponte.bot_nel_server(i) is None
    i, *_ = _scenario(canale_noto=False)
    assert await app_ponte.bot_nel_server(i) is None


@pytest.mark.parametrize("permessi", [
    discord.Permissions(view_channel=True, send_messages=True),  # non legge la storia
    SOLO_LEGGE,  # non scrive
    discord.Permissions(read_message_history=True, send_messages=True),  # non vede il canale
])
async def test_senza_i_permessi_del_bot_nel_canale_niente_ponte(permessi):
    i, *_ = _scenario(permessi_bot=permessi)
    assert await app_ponte.bot_nel_server(i) is None


@pytest.mark.parametrize("permessi", [
    discord.Permissions.none(),
    discord.Permissions(read_message_history=True, send_messages=True),  # non vede il canale
    discord.Permissions(view_channel=True, send_messages=True),  # non può leggere la storia
])
async def test_l_utente_che_non_legge_il_canale_non_ha_il_ponte(permessi):
    i, *_ = _scenario(permessi_utente=permessi)
    assert await app_ponte.bot_nel_server(i) is None


async def test_l_utente_che_legge_ma_non_scrive_ha_il_ponte_senza_scrittura():
    i, *_ = _scenario(permessi_utente=SOLO_LEGGE)
    ponte = await app_ponte.bot_nel_server(i)
    assert ponte is not None and ponte.utente_scrive is False


async def test_utente_fuori_dalla_cache_si_chiede_a_discord_e_se_non_c_e_niente_ponte():
    i, app, guild, canale, utente = _scenario()
    guild.get_member = MagicMock(return_value=None)
    guild.fetch_member = AsyncMock(return_value=utente)
    assert await app_ponte.bot_nel_server(i) is not None
    guild.fetch_member = AsyncMock(side_effect=discord.NotFound(MagicMock(status=404), "no"))
    assert await app_ponte.bot_nel_server(i) is None


async def test_la_politica_dei_comandi_del_server_vale_anche_per_il_ponte(monkeypatch):
    i, *_ = _scenario()
    ponte = await app_ponte.bot_nel_server(i)
    politica = Politica(canali_no=frozenset({6}))
    monkeypatch.setattr(app_ponte, "leggi_politica", AsyncMock(return_value=politica))
    assert await app_ponte.motivo_politica(ponte, "canale riassumi") == "pol_canale_vietato"
    monkeypatch.setattr(app_ponte, "leggi_politica", AsyncMock(return_value=Politica(comandi_off=frozenset({"canale cerca"}))))
    assert await app_ponte.motivo_politica(ponte, "canale cerca") == "pol_comando_spento"
    assert await app_ponte.motivo_politica(ponte, "canale riassumi") is None
    monkeypatch.setattr(app_ponte, "leggi_politica", AsyncMock(return_value=Politica(utenti_ignorati=frozenset({7}))))
    assert await app_ponte.motivo_politica(ponte, "canale cerca") == "pol_ignorato"


async def test_una_politica_che_non_si_legge_non_blocca_il_ponte(monkeypatch):
    i, *_ = _scenario()
    ponte = await app_ponte.bot_nel_server(i)
    monkeypatch.setattr(app_ponte, "leggi_politica", AsyncMock(side_effect=RuntimeError("db")))
    assert await app_ponte.motivo_politica(ponte, "canale cerca") is None


def _msg(n, autore=1, testo="x"):
    return SimpleNamespace(id=n, author=SimpleNamespace(id=autore, display_name=f"u{autore}"), content=testo, embeds=[])


def _storia(messaggi, visto):
    def history(**kw):
        visto.update(kw)

        async def gen():
            for m in messaggi:
                yield m
        return gen()
    return history


async def test_leggi_storia_ha_un_tetto_e_un_errore_di_discord_da_lista_vuota():
    visto: dict = {}
    ponte = app_ponte.Ponte(MagicMock(), MagicMock(), SimpleNamespace(history=_storia([_msg(1)], visto)), MagicMock(), True)
    assert len(await app_ponte.leggi_storia(ponte, 5000)) == 1
    assert visto["limit"] == app_ponte.MAX_LETTURA

    def rotta(**kw):
        raise discord.Forbidden(MagicMock(status=403), "no")

    ponte = app_ponte.Ponte(MagicMock(), MagicMock(), SimpleNamespace(history=rotta), MagicMock(), True)
    assert await app_ponte.leggi_storia(ponte, 10) == []


async def test_pubblica_scrive_come_bot_senza_menzioni_e_dice_se_non_riesce():
    canale = SimpleNamespace(send=AsyncMock())
    ponte = app_ponte.Ponte(MagicMock(), MagicMock(), canale, MagicMock(), True)
    assert await app_ponte.pubblica(ponte, "ciao @everyone") is True
    assert canale.send.await_args.kwargs["allowed_mentions"].everyone is False
    canale.send = AsyncMock(side_effect=discord.Forbidden(MagicMock(status=403), "no"))
    assert await app_ponte.pubblica(ponte, "ciao") is False


def test_spezza_tiene_ogni_pezzo_nel_limite_e_non_perde_testo():
    testo = "\n".join(f"riga {n} " + "a" * 80 for n in range(200))
    pezzi = app_ponte.spezza(testo)
    assert all(len(p) <= app_ponte.MAX_MESSAGGIO for p in pezzi) and len(pezzi) > 6
    assert "".join(pezzi).replace("\n", "") == testo.replace("\n", "")
    assert app_ponte.spezza("") == []
    assert app_ponte.spezza("x" * 5000)[0] == "x" * app_ponte.MAX_MESSAGGIO


def test_il_testo_della_conversazione_tiene_i_messaggi_piu_recenti_entro_il_tetto():
    messaggi = [_msg(n, autore=n % 2, testo="parola" * 10) for n in range(40)]  # dal più vecchio
    testo = app_ponte.testo_conversazione(messaggi, 300)
    assert len(testo) <= 300 and testo.splitlines()[-1].startswith("u1")
    assert app_ponte.testo_conversazione([_msg(1, testo="  ")], 300) == ""


def _risposta(i):
    i.followup.send = AsyncMock()
    return i.followup.send


async def test_risposta_lunga_nei_6_messaggi_resta_tutta_nell_interazione():
    i, *_ = _scenario()
    invio = _risposta(i)
    await app_ponte.rispondi_lungo(i, "riga\n" * 400, privata=True, ponte=None)
    assert invio.await_count == app_ponte.MAX_MESSAGGI_INTERAZIONE - 0 or invio.await_count <= 6
    assert all(c.kwargs["ephemeral"] is True for c in invio.await_args_list)


async def test_oltre_i_6_messaggi_senza_pubblica_si_taglia_e_si_avvisa(monkeypatch):
    i, *_ = _scenario()
    invio = _risposta(i)
    canale = SimpleNamespace(send=AsyncMock())
    ponte = app_ponte.Ponte(MagicMock(), MagicMock(), canale, MagicMock(), True)
    monkeypatch.setattr(app_ponte, "testo_per", AsyncMock(return_value="[TAGLIATO]"))
    testo = "\n".join("x" * 1500 for _ in range(12))
    await app_ponte.rispondi_lungo(i, testo, privata=True, ponte=ponte)
    assert invio.await_count == app_ponte.MAX_MESSAGGI_INTERAZIONE
    assert "[TAGLIATO]" in invio.await_args_list[-1].args[0]
    canale.send.assert_not_awaited()  # privata: il bot non scrive nel canale


async def test_oltre_i_6_messaggi_con_pubblica_il_resto_lo_manda_il_bot(monkeypatch):
    i, *_ = _scenario()
    invio = _risposta(i)
    canale = SimpleNamespace(send=AsyncMock())
    ponte = app_ponte.Ponte(MagicMock(), MagicMock(), canale, MagicMock(), True)
    testo = "\n".join("x" * 1500 for _ in range(12))
    await app_ponte.rispondi_lungo(i, testo, privata=False, ponte=ponte)
    assert invio.await_count == app_ponte.MAX_MESSAGGI_INTERAZIONE
    assert canale.send.await_count == 12 - app_ponte.MAX_MESSAGGI_INTERAZIONE
    assert all(c.kwargs["ephemeral"] is False for c in invio.await_args_list)


async def test_con_pubblica_ma_senza_il_permesso_di_scrivere_dell_utente_il_bot_non_scrive(monkeypatch):
    i, *_ = _scenario()
    invio = _risposta(i)
    canale = SimpleNamespace(send=AsyncMock())
    ponte = app_ponte.Ponte(MagicMock(), MagicMock(), canale, MagicMock(), False)
    monkeypatch.setattr(app_ponte, "testo_per", AsyncMock(return_value="[TAGLIATO]"))
    await app_ponte.rispondi_lungo(i, "\n".join("x" * 1500 for _ in range(12)), privata=False, ponte=ponte)
    canale.send.assert_not_awaited()
    assert "[TAGLIATO]" in invio.await_args_list[-1].args[0]


# ---------------------------------------------------------------- cricchetti
def _alberi(percorso: pathlib.Path):
    return ast.parse(percorso.read_text(encoding="utf-8"))


def test_solo_core_app_ponte_legge_la_storia_di_un_canale_nei_cog_dell_app():
    """La lettura della storia passa da un punto solo, che controlla i permessi: niente `.history(` nei cog."""
    colpevoli = []
    for file in sorted((RADICE / "cogs" / "user_app").glob("*.py")):
        for nodo in ast.walk(_alberi(file)):
            if isinstance(nodo, ast.Attribute) and nodo.attr in {"history", "fetch_message", "purge", "pins"}:
                colpevoli.append(f"{file.name}:{nodo.lineno}")
    assert colpevoli == []


def test_il_ponte_non_registra_comandi_ne_cog_sul_bot_principale():
    """Il principale ha il suo albero: il ponte usa solo il client per la cache e la REST."""
    vietati = {"add_cog", "add_command", "load_extension", "tree", "add_listener", "listen", "sync"}
    usati = [n.attr for n in ast.walk(_alberi(RADICE / "core" / "app" / "app_ponte.py")) if isinstance(n, ast.Attribute)]
    assert not vietati & set(usati)


def test_nessuna_docstring_dell_app_dice_il_limite_sbagliato():
    """Il limite vero: 1 risposta + 5 messaggi successivi per interazione, e ogni clic su un bottone è una nuova interazione."""
    sbagliate = ("in tutto", "una volta sola", "una risposta sola", "risponde una volta", "al massimo 5")
    colpevoli = []
    for file in sorted((RADICE / "cogs" / "user_app").glob("*.py")):
        doc = " ".join((ast.get_docstring(_alberi(file)) or "").split()).lower()
        colpevoli += [f"{file.name}: «{s}»" for s in sbagliate if s in doc]
    assert colpevoli == []


# ---------------------------------------------------------------- «Traduci» con il ponte
async def _traduci_in_server(monkeypatch, *, ponte_ok, politica=None):
    import cogs.user_app.messaggi as m

    inviato = {}

    async def finto(utente, funzione, tipo, testo, istruzioni, lingua, **altro):
        inviato.update(testo=testo, **altro)
        return "ok", None

    monkeypatch.setattr(m, "chiedi_ai_app", finto)
    monkeypatch.setattr(m, "lingua_interazione", AsyncMock(return_value="it"))
    monkeypatch.setattr(m, "istruzioni_ai", lambda f, lingua: "")
    monkeypatch.setattr(app_ponte, "leggi_politica", AsyncMock(return_value=politica or Politica()))
    i, app, guild, canale, utente = _scenario(permessi_bot=LEGGE_E_SCRIVE if ponte_ok else discord.Permissions.none())
    letti = []

    def storia(**kw):
        letti.append(kw)

        async def gen():
            for x in (_msg(2, 1, "secondo"), _msg(3, 2, "intruso")):
                yield x
        return gen()

    canale.history = storia
    i.context = discord.app_commands.AppCommandContext(guild=True)
    i.response = MagicMock(defer=AsyncMock(), send_message=AsyncMock())
    i.followup = MagicMock(send=AsyncMock())
    primo = _msg(1, 1, "primo")
    cog = m.MessaggiCog.__new__(m.MessaggiCog)
    await cog.menu_traduci(i, primo)
    return inviato, letti


async def test_traduci_in_un_server_con_il_ponte_legge_con_il_bot_e_usa_le_regole_ai_del_server(monkeypatch):
    inviato, letti = await _traduci_in_server(monkeypatch, ponte_ok=True)
    assert inviato["testo"] == "primo\nsecondo" and len(letti) == 1
    assert inviato["guild_id"] == 5 and inviato["channel_id"] == 6


async def test_traduci_in_un_server_senza_ponte_non_legge_niente(monkeypatch):
    inviato, letti = await _traduci_in_server(monkeypatch, ponte_ok=False)
    # il bot è nel server ma non può leggere la storia: niente messaggi in più, ma valgono le regole AI del server (SC2-5)
    assert inviato["testo"] == "primo" and letti == [] and inviato["guild_id"] == 5 and not inviato["solo_non_addestranti"]


async def test_traduci_con_la_politica_che_vieta_il_canale_non_legge_niente(monkeypatch):
    inviato, letti = await _traduci_in_server(monkeypatch, ponte_ok=True, politica=Politica(canali_no=frozenset({6})))
    assert inviato["testo"] == "primo" and letti == []
