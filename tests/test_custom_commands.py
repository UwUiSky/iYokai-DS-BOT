"""
tests/test_custom_commands.py
=============================
NF-09 (#80) e M 10.15: comandi personalizzati (tag) con testo o embed, ruolo da
dare o togliere, pausa; uso con /tag usa e con il prefisso del server
(colonna guild_config.prefix, prima morta).
"""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest
from discord.ext import commands

import cogs.utility.custom_commands as modulo
from core import alias_servizio
from cogs.utility.custom_commands import CustomCommandsCog
from core.nome_logic import normalizza_nome
from core.custom_command_logic import (
    MAX_TAG,
    azione_ruolo,
    costruisci_risposta,
    nome_da_messaggio,
    pausa_residua,
    valida_prefisso,
)
from core.repositories.custom_command_repo import CustomCommandRepository
from tests.support.discord_fakes import (
    fake_guild,
    fake_interaction,
    fake_member,
    fake_message,
    fake_role,
    fake_text_channel,
)
from tests.support.percorsi import comando_nel_gruppo

ORA = datetime(2026, 10, 13, 12, 0, tzinfo=timezone.utc)


# ---------------------------------------------------------------- logica pura
@pytest.mark.parametrize("grezzo, atteso", [("Regole", "regole"), ("  ciao-mondo_1 ", "ciao-mondo_1"),
                                              ("a" * 33, None), ("", None), ("ci ao", None), ("a/b", None), ("è", None)])
def test_normalizza_nome(grezzo, atteso):
    assert normalizza_nome(grezzo) == atteso


@pytest.mark.parametrize("prefisso, valido", [("!", True), ("?!", True), (".", True), ("", False), ("abcd", False),
                                                ("a", False), ("1", False), (" ", False), ("/", False), ("@", False),
                                                ("#", False), ("<", False), ("!!!!", False)])
# CFG-017
def test_valida_prefisso(prefisso, valido):
    assert (valida_prefisso(prefisso) is None) is valido


def test_nome_da_messaggio():
    assert nome_da_messaggio("!regole", "!") == ("regole", "")
    assert nome_da_messaggio("!Regole  uno due", "!") == ("regole", "uno due")
    assert nome_da_messaggio("regole", "!") is None
    assert nome_da_messaggio("!", "!") is None
    assert nome_da_messaggio("!!x", "!") is None
    assert nome_da_messaggio("!regole", None) is None


def test_costruisci_risposta_senza_str_format_e_con_menzioni_neutre():
    testo = costruisci_risposta("Ciao {user}, {args} {x:>99999999} {sconosciuto}", {"user": "<@1>", "args": "@everyone <@&123456789012345678>"})
    assert "{x:>99999999}" in testo and "{sconosciuto}" in testo
    assert "@everyone" not in testo.replace("@​everyone", "")
    assert "<@&123456789012345678>" not in testo


def test_costruisci_risposta_resta_entro_2000():
    assert len(costruisci_risposta("{args}" * 50, {"args": "x" * 1000})) <= 2000


def test_pausa_residua():
    assert pausa_residua(None, ORA, 30) == 0
    assert pausa_residua(ORA - timedelta(seconds=10), ORA, 30) == pytest.approx(20)
    assert pausa_residua(ORA - timedelta(seconds=40), ORA, 30) == 0
    assert pausa_residua(ORA, ORA, 0) == 0


@pytest.mark.parametrize("azione, ha, atteso", [("dai", False, "dai"), ("dai", True, None), ("togli", True, "togli"),
                                                  ("togli", False, None), ("alterna", False, "dai"),
                                                  ("alterna", True, "togli"), ("nessuna", False, None)])
def test_azione_ruolo(azione, ha, atteso):
    assert azione_ruolo(azione, ha) == atteso


# --------------------------------------------------------------------- archivio
@pytest.fixture
def repo(clean_db):
    return CustomCommandRepository(pool_provider=lambda: clean_db)


async def _crea(repo, guild=1, nome="regole", **kw):
    campi = dict(response="Testo", use_embed=False, role_id=None, role_action="nessuna", cooldown_seconds=0,
                 ping_ruoli=False, created_by=7)
    campi.update(kw)
    return await repo.create_tag(guild, nome, **campi)


# UTL-004: cancellare un tag; UTL-005: elenco dei tag del server
@pytest.mark.asyncio
async def test_crea_leggi_elenca_elimina(repo):
    assert await _crea(repo) == "ok"
    assert await _crea(repo) == "esiste"
    tag = await repo.get_tag(1, "regole")
    assert tag.response == "Testo" and tag.use_embed is False
    assert [t.name for t in await repo.list_tags(1)] == ["regole"]
    assert await repo.delete_tag(1, "regole") is True
    assert await repo.delete_tag(1, "regole") is False
    assert await repo.get_tag(1, "regole") is None


@pytest.mark.asyncio
async def test_tetto_dei_tag_per_server(repo):
    for i in range(MAX_TAG):
        assert await _crea(repo, nome=f"t{i}") == "ok"
    assert await _crea(repo, nome="troppo") == "pieno"
    assert await _crea(repo, guild=2, nome="troppo") == "ok"


# UTL-002: modificare un tag (solo i campi dati)
@pytest.mark.asyncio
async def test_modifica_cambia_solo_i_campi_dati(repo):
    await _crea(repo, response="Vecchio", cooldown_seconds=30)
    assert await repo.update_tag(1, "regole", response="Nuovo") is True
    tag = await repo.get_tag(1, "regole")
    assert tag.response == "Nuovo" and tag.cooldown_seconds == 30
    assert await repo.update_tag(1, "assente", response="x") is False


# CFG-017
@pytest.mark.asyncio
async def test_prefisso_per_server(repo):
    assert await repo.get_prefix(1) is None
    await repo.set_prefix(1, "!")
    assert await repo.get_prefix(1) == "!"
    await repo.set_prefix(1, None)
    assert await repo.get_prefix(1) is None


@pytest.mark.asyncio
async def test_conteggio_usi(repo):
    await _crea(repo)
    await repo.add_use(1, "regole")
    await repo.add_use(1, "regole")
    assert (await repo.get_tag(1, "regole")).uses == 2


# -------------------------------------------------------------------------- cog
def _tag(**kw):
    base = dict(guild_id=1, name="regole", response="Ciao {user} {args}", use_embed=False, role_id=None,
                role_action="nessuna", cooldown_seconds=0, ping_ruoli=False, uses=0,
                permesso=None, bersaglio=False, cancella_innesco=False, invio="canale", canale_id=None, reazioni=[],
                si_cancella_dopo=None, cancella_messaggi=None, solo_nsfw=False, anche_modificati=False, gruppo=None, created_by=None,
                pausa_ambito="utente", ruoli_vietati=[], canali_vietati=[], utenti_vietati=[], embed_nome=None)
    base.update(kw)
    return SimpleNamespace(**base)


@pytest.fixture
def scena(monkeypatch):
    cog = CustomCommandsCog(MagicMock())
    repo = MagicMock()
    repo.get_tag = AsyncMock(return_value=_tag())
    repo.get_tag_o_alias = repo.get_tag
    repo.add_use = AsyncMock()
    repo.get_risposte = AsyncMock(return_value=[])
    repo.get_prefix = AsyncMock(return_value="!")
    repo.create_tag = AsyncMock(return_value="ok")
    repo.update_tag = AsyncMock(return_value=True)
    repo.set_prefix = AsyncMock()
    repo.list_tags = AsyncMock(return_value=[])
    monkeypatch.setattr(modulo, "custom_command_repo", repo)
    db_finto = MagicMock()
    db_finto.is_module_active_for_guild = AsyncMock(return_value=True)
    monkeypatch.setattr(modulo, "db", db_finto)
    monkeypatch.setattr(modulo, "lingua_server", AsyncMock(return_value="it"))  # niente database in questi test
    modulo._ultimo_uso.__init__(100)  # cache vuota
    alias_servizio.svuota_cache()
    monkeypatch.setattr(alias_servizio, "custom_command_repo", repo)
    cog.repo = repo
    return cog


def _interazione(utente=None):
    server = fake_guild()
    server.me.top_role = fake_role(900, "Bot", position=50)
    utente = utente or fake_member(5)
    utente.guild = server
    utente.add_roles = AsyncMock()
    utente.remove_roles = AsyncMock()
    utente.display_name = "Mario"
    i = fake_interaction(guild=server, user=utente)
    return i, server, utente


# UTL-026: argomenti dell'utente nella risposta, menzioni spente
@pytest.mark.asyncio
async def test_uso_con_slash_risponde_con_testo_senza_ping(scena):
    i, server, utente = _interazione()
    await scena.tag.callback(scena, i, "regole", "@everyone")
    kw = i.followup.send.await_args.kwargs
    testo = i.followup.send.await_args.args[0]
    assert "Mario" in testo or "<@5>" in testo
    assert "@everyone" not in testo.replace("@​everyone", "")
    assert kw["allowed_mentions"].everyone is False and kw["allowed_mentions"].roles is False
    scena.repo.add_use.assert_awaited_once()


@pytest.mark.asyncio
async def test_tag_inesistente(scena):
    scena.repo.get_tag.return_value = None
    i, *_ = _interazione()
    await scena.tag.callback(scena, i, "boh", "")
    assert i.response.send_message.await_args.kwargs["ephemeral"] is True


# UTL-012: pausa tra un uso e l'altro (per utente; canale e server in test_tag_extra_r2utl.py)
@pytest.mark.asyncio
async def test_pausa_blocca_il_secondo_uso(scena):
    scena.repo.get_tag.return_value = _tag(cooldown_seconds=60)
    i, *_ = _interazione()
    await scena.tag.callback(scena, i, "regole", "")
    i2, *_ = _interazione()
    await scena.tag.callback(scena, i2, "regole", "")
    assert i2.response.send_message.await_args.kwargs["ephemeral"] is True
    assert "attendere" in i2.response.send_message.await_args.args[0].lower() or "aspetta" in i2.response.send_message.await_args.args[0].lower()


# UTL-016: tag che dà o toglie un ruolo a chi lo usa
@pytest.mark.asyncio
async def test_tag_con_ruolo_lo_da(scena):
    i, server, utente = _interazione()
    ruolo = fake_role(10, "Gioco", position=1)
    server.get_role = lambda rid: ruolo
    scena.repo.get_tag.return_value = _tag(role_id=10, role_action="dai")
    await scena.tag.callback(scena, i, "regole", "")
    utente.add_roles.assert_awaited_once()


@pytest.mark.asyncio
async def test_ruolo_diventato_pericoloso_non_si_da_ma_il_tag_risponde(scena):
    i, server, utente = _interazione()
    ruolo = fake_role(10, "Admin", position=1, permissions=discord.Permissions(administrator=True))
    server.get_role = lambda rid: ruolo
    scena.repo.get_tag.return_value = _tag(role_id=10, role_action="dai")
    await scena.tag.callback(scena, i, "regole", "")
    utente.add_roles.assert_not_awaited()
    i.followup.send.assert_awaited()


# UTL-018: risposta del tag dentro un embed
@pytest.mark.asyncio
async def test_embed_tag(scena):
    scena.repo.get_tag.return_value = _tag(use_embed=True, response="x" * 1900)
    i, *_ = _interazione()
    await scena.tag.callback(scena, i, "regole", "")
    assert isinstance(i.followup.send.await_args.kwargs["embed"], discord.Embed)


@pytest.mark.asyncio
async def test_prefisso_nel_messaggio_attiva_il_tag(scena):
    server = fake_guild()
    server.me.top_role = fake_role(900, "Bot", position=50)
    canale = fake_text_channel()
    canale.send = AsyncMock()
    autore = fake_member(5)
    autore.guild = server
    autore.display_name = "Mario"
    msg = fake_message(1, author=autore, channel=canale, guild=server, content="!regole ciao")
    await scena.on_message(msg)
    canale.send.assert_awaited_once()
    assert canale.send.await_args.kwargs["allowed_mentions"].everyone is False


@pytest.mark.asyncio
async def test_prefisso_ignora_bot_e_messaggi_senza_prefisso(scena):
    server = fake_guild()
    canale = fake_text_channel()
    canale.send = AsyncMock()
    bot = fake_member(6, bot=True)
    await scena.on_message(fake_message(1, author=bot, channel=canale, guild=server, content="!regole"))
    umano = fake_member(5)
    await scena.on_message(fake_message(2, author=umano, channel=canale, guild=server, content="regole"))
    canale.send.assert_not_awaited()
    scena.repo.get_tag.assert_not_awaited()


@pytest.mark.asyncio
async def test_crea_rifiuta_nome_non_valido_e_ruolo_non_assegnabile(scena):
    i, server, utente = _interazione()
    utente.top_role = fake_role(800, "Admin", position=60)
    await scena.crea.callback(scena, i, "NOME CON SPAZI", "x", False, None, "nessuna", 0)
    scena.repo.create_tag.assert_not_awaited()
    ruolo = fake_role(10, "Gestito", position=1, managed=True)
    i2, server2, utente2 = _interazione()
    utente2.top_role = fake_role(800, "Admin", position=60)
    await scena.crea.callback(scena, i2, "ok", "x", False, ruolo, "dai", 0)
    scena.repo.create_tag.assert_not_awaited()


@pytest.mark.asyncio
async def test_crea_ruolo_senza_azione_o_azione_senza_ruolo_rifiutati(scena):
    i, server, utente = _interazione()
    utente.top_role = fake_role(800, "Admin", position=60)
    await scena.crea.callback(scena, i, "ok", "x", False, None, "dai", 0)
    scena.repo.create_tag.assert_not_awaited()


# UTL-001: creare un comando del server con una risposta di testo
@pytest.mark.asyncio
async def test_crea_ok_salva_ping_ruoli_secondo_i_permessi(scena):
    i, server, utente = _interazione(fake_member(5, guild_permissions=discord.Permissions(mention_everyone=True)))
    utente.top_role = fake_role(800, "Admin", position=60)
    await scena.crea.callback(scena, i, "ok", "x", False, None, "nessuna", 0)
    assert scena.repo.create_tag.await_args.kwargs["ping_ruoli"] is True


@pytest.mark.asyncio
async def test_prefisso_comando_valida(scena):
    i, *_ = _interazione()
    await scena.prefisso.callback(scena, i, "abc")
    scena.repo.set_prefix.assert_not_awaited()
    await scena.prefisso.callback(scena, i, "!")
    scena.repo.set_prefix.assert_awaited_once_with(i.guild.id, "!")


@pytest.mark.asyncio
async def test_albero_dei_comandi():
    bot = commands.Bot(command_prefix="!", intents=discord.Intents.default())
    await modulo.setup(bot)
    for nome in ("crea", "modifica", "elimina", "elenco", "prefisso"):
        assert comando_nel_gruppo("admin-tag", f"tag {nome}") is not None
    tag = comando_nel_gruppo("tag", "usa")
    opzioni = {o["name"]: o for o in tag.to_dict(bot.tree)["options"]}
    assert opzioni["nome"]["max_length"] == 32 and opzioni["argomenti"]["max_length"] <= 500
    crea = {o["name"]: o for o in comando_nel_gruppo("admin-tag", "tag crea").to_dict(bot.tree)["options"]}
    assert crea["testo"]["max_length"] == 4000 and crea["nome"]["max_length"] == 32


@pytest.mark.asyncio
async def test_il_tag_prenota_la_risposta_prima_di_toccare_i_ruoli(scena):
    """Dare il ruolo può durare più dei 3 secondi concessi: prima si fa defer, poi si chiama Discord."""
    i, server, utente = _interazione()
    ruolo = fake_role(10, "Giocatore", position=1)
    server.get_role = lambda rid: ruolo
    scena.repo.get_tag.return_value = _tag(role_id=10, role_action="dai")
    ordine = []
    i.response.defer = AsyncMock(side_effect=lambda *a, **k: ordine.append("defer"))
    utente.add_roles = AsyncMock(side_effect=lambda *a, **k: ordine.append("ruolo"))
    await scena.tag.callback(scena, i, "regole", "")
    assert ordine[:2] == ["defer", "ruolo"]


# UTL-006: cercare un tag per nome (completamento a 25 voci)
@pytest.mark.asyncio
async def test_search_names_tratta_percento_e_trattino_basso_come_testo(repo):
    for nome in ("a_b", "axb", "100%", "cento"):
        assert await _crea(repo, nome=nome) == "ok"
    assert await repo.search_names(1, "_") == ["a_b"]
    assert await repo.search_names(1, "%") == ["100%"]
    assert sorted(await repo.search_names(1, "")) == ["100%", "a_b", "axb", "cento"]


def test_il_prefisso_seguito_da_uno_spazio_non_e_un_comando():
    assert nome_da_messaggio("! regole", "!") is None
    assert nome_da_messaggio("!", "!") is None
    assert nome_da_messaggio("!regole uno due", "!") == ("regole", "uno due")


@pytest.mark.asyncio
@pytest.mark.parametrize("permessi,atteso", [
    (discord.Permissions(mention_everyone=True), True),
    (discord.Permissions(manage_guild=True), False),
])
async def test_crea_salva_il_ping_dei_ruoli_solo_se_chi_crea_puo(scena, permessi, atteso):
    i, server, utente = _interazione()
    utente.guild_permissions = permessi
    await scena.crea.callback(scena, i, "ok", "x", False, None, "nessuna", 0)
    assert scena.repo.create_tag.await_args.kwargs["ping_ruoli"] is atteso


@pytest.mark.asyncio
async def test_modifica_del_solo_embed_non_tocca_il_ping_dei_ruoli(scena):
    i, server, utente = _interazione()
    utente.guild_permissions = discord.Permissions(administrator=True)
    await scena.modifica.callback(scena, i, "regole", None, True, None, None, None)
    assert scena.repo.update_tag.await_args.kwargs == {"use_embed": True}
    i2, _, u2 = _interazione()
    u2.guild_permissions = discord.Permissions(administrator=True)
    await scena.modifica.callback(scena, i2, "regole", "nuovo testo", None, None, None, None)
    assert scena.repo.update_tag.await_args.kwargs["ping_ruoli"] is True


@pytest.mark.asyncio
async def test_risposta_vuota_dopo_i_segnaposto_ha_un_testo_di_ripiego(scena):
    scena.repo.get_tag.return_value = _tag(response="{args}")
    i, *_ = _interazione()
    await scena.tag.callback(scena, i, "regole", "")
    assert i.followup.send.await_args.args[0] == modulo.TESTO_VUOTO
    scena.repo.get_tag.return_value = _tag(response="{args}", use_embed=True)
    i2, *_ = _interazione()
    await scena.tag.callback(scena, i2, "regole", "")
    assert i2.followup.send.await_args.kwargs["embed"].description == modulo.TESTO_VUOTO


# -------------------------------------------------------------------------- D69 B19-B20: opzioni, pesi, testo lungo
# UTL-010: risposta scelta a caso tra più testi; UTL-033: tag oltre 2000 caratteri, diviso in più messaggi
def test_risposte_con_peso_e_testo_lungo():
    from core.custom_command_logic import dividi_testo, ha_il_permesso, leggi_risposta, scegli_pesata
    import discord, random
    assert leggi_risposta("3| ciao") == (3, "ciao") and leggi_risposta("ciao") == (1, "ciao") and leggi_risposta("   ") is None
    assert leggi_risposta("0| x") is None and leggi_risposta("100| x") is None and leggi_risposta("5|  ") is None
    assert scegli_pesata([], random.Random(1)) is None
    scelte = [scegli_pesata([(99, "a"), (1, "b")], random.Random(i)) for i in range(200)]
    assert scelte.count("a") > 150
    assert dividi_testo("breve") == ["breve"]
    lungo = ("riga " * 300 + "\n") * 2
    pezzi = dividi_testo(lungo)
    assert len(pezzi) == 2 and all(len(p) <= 2000 for p in pezzi)
    assert ha_il_permesso(discord.Permissions.none(), None) and not ha_il_permesso(discord.Permissions.none(), "ban_members")
    assert ha_il_permesso(discord.Permissions(ban_members=True), "ban_members") and ha_il_permesso(discord.Permissions(administrator=True), "ban_members")
    assert not ha_il_permesso(discord.Permissions(administrator=True), "permesso_inventato")


@pytest.mark.asyncio
async def test_repo_opzioni_risposte_e_canale_cancellato(repo):
    await _crea(repo, 1, "regole")
    assert await repo.update_tag(1, "regole", permesso="ban_members", invio="altro", canale_id=77, reazioni=["👍"], solo_nsfw=True) is True
    tag = await repo.get_tag(1, "regole")
    assert tag.permesso == "ban_members" and tag.invio == "altro" and tag.solo_nsfw and list(tag.reazioni) == ["👍"]
    assert await repo.set_risposte(1, "regole", [(3, "uno"), (1, "due")]) is True
    assert await repo.get_risposte(1, "regole") == [(3, "uno"), (1, "due")]
    assert await repo.set_risposte(1, "assente", [(1, "x")]) is False
    await repo.canale_cancellato(1, 77)
    tag = await repo.get_tag(1, "regole")
    assert tag.invio == "canale" and tag.canale_id is None
    await repo.delete_tag(1, "regole")
    assert await repo.get_risposte(1, "regole") == []  # le risposte seguono il tag


@pytest.mark.asyncio
async def test_tag_con_permesso_mancante_non_risponde_col_prefisso(scena):
    scena.repo.get_tag.return_value = _tag(permesso="ban_members")
    server = fake_guild()
    canale = fake_text_channel()
    canale.send = AsyncMock()
    autore = fake_member(5)
    autore.guild = server
    autore.guild_permissions = discord.Permissions.none()
    await scena.on_message(fake_message(1, author=autore, channel=canale, guild=server, content="!regole"))
    canale.send.assert_not_awaited()
    scena.repo.get_tag.return_value = _tag(permesso=None, cancella_innesco=True)
    msg = fake_message(2, author=autore, channel=canale, guild=server, content="!regole")
    msg.delete = AsyncMock()
    await scena.on_message(msg)
    canale.send.assert_awaited_once()
    msg.delete.assert_awaited_once()


# UTL-053: comando che parte anche sui messaggi modificati
def test_reazioni_e_nuovo_innesco():
    from core.custom_command_logic import e_nuovo_innesco, leggi_reazioni
    assert leggi_reazioni("👍 🎉") == ["👍", "🎉"] and leggi_reazioni("") == [] and leggi_reazioni("👍 👍") == ["👍"]
    assert leggi_reazioni("ciao") is None and leggi_reazioni("1 2 3 4 5 6") is None and leggi_reazioni("👍 x") is None
    assert leggi_reazioni("<:ok:123456789012345678>") == ["<:ok:123456789012345678>"] and leggi_reazioni("<:ok:1>") is None
    assert e_nuovo_innesco("ciao", "!regole", "!") and not e_nuovo_innesco("!regole", "!regole ora", "!")
    assert e_nuovo_innesco("!regole", "!altro", "!") and not e_nuovo_innesco("ciao", "ciao a tutti", "!") and not e_nuovo_innesco(None, "x", None)


# UTL-022: reazioni sulla risposta; UTL-023: risposta che si cancella da sola
@pytest.mark.asyncio
async def test_risposta_con_reazioni_e_cancellazione_prenotata(scena, monkeypatch):
    scena.repo.get_tag.return_value = _tag(reazioni=["👍"], si_cancella_dopo=30)
    prenota = AsyncMock()
    monkeypatch.setattr(modulo.scheduler, "schedule", prenota)
    server = fake_guild()
    canale = fake_text_channel()
    inviato = MagicMock()
    inviato.add_reaction = AsyncMock()
    inviato.channel.id, inviato.id = 5, 99
    canale.send = AsyncMock(return_value=inviato)
    autore = fake_member(5)
    autore.guild = server
    await scena.on_message(fake_message(1, author=autore, channel=canale, guild=server, content="!regole"))
    inviato.add_reaction.assert_awaited_once_with("👍")
    assert prenota.await_args.args[2] == modulo.AZIONE_CANCELLA_RISPOSTA and prenota.await_args.args[4] == {"channel_id": 5, "message_id": 99}


# UTL-025: tag che cancella N messaggi (con il permesso di chi lo usa)
@pytest.mark.asyncio
async def test_pulizia_solo_con_il_permesso_e_modifica_solo_se_richiesta(scena):
    server = fake_guild()
    canale = fake_text_channel()
    canale.send = AsyncMock()
    canale.purge = AsyncMock()
    autore = fake_member(5)
    autore.guild = server
    canale.permissions_for = MagicMock(return_value=discord.Permissions.none())
    scena.repo.get_tag.return_value = _tag(cancella_messaggi=5)
    await scena.on_message(fake_message(1, author=autore, channel=canale, guild=server, content="!regole"))
    canale.purge.assert_not_awaited()
    canale.send.assert_not_awaited()  # senza «Gestire i messaggi» il tag non parte
    canale.permissions_for = MagicMock(return_value=discord.Permissions(manage_messages=True))
    await scena.on_message(fake_message(2, author=autore, channel=canale, guild=server, content="!regole"))
    canale.purge.assert_awaited_once()
    assert canale.purge.await_args.kwargs["limit"] == 5 and canale.purge.await_args.kwargs["before"].id == 2
    # modifica: il tag senza anche_modificati non scatta
    scena.repo.get_tag.return_value = _tag()
    canale.send.reset_mock()
    prima = fake_message(3, author=autore, channel=canale, guild=server, content="ciao")
    dopo = fake_message(3, author=autore, channel=canale, guild=server, content="!regole")
    dopo.created_at = datetime.now(timezone.utc)
    await scena.on_message_edit(prima, dopo)
    canale.send.assert_not_awaited()
    scena.repo.get_tag.return_value = _tag(anche_modificati=True)
    await scena.on_message_edit(prima, dopo)
    canale.send.assert_awaited_once()
