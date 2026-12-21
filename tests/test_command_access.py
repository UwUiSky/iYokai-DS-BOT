"""
tests/test_command_access.py
============================
Controllo di accesso ai gruppi di comandi (D24, D16): decisione pura,
check dei gruppi, rifiuto che risponde una volta sola.
Funzioni coperte: NF-05 (issue #76)
"""

from __future__ import annotations

import itertools
import types

import discord
import pytest
from discord import app_commands

from core import command_access as ca
from core.command_access import Livello, decidi_accesso
from core.i18n import t
from tests.support.discord_fakes import fake_guild, fake_interaction, fake_member, fake_role

OWNER_BOT = 1
OWNER_SERVER = 2
UTENTE = 3
RUOLO = 500

PERMESSO = {
    Livello.ADMIN: "manage_guild",
    Livello.SECURITY: "administrator",
    Livello.LOG: "manage_guild",
    Livello.MOD: "moderate_members",
    Livello.MODBAN: "ban_members",
}
CHIAVE = {
    Livello.ADMIN: ca.TipoRuolo.ADMIN,
    Livello.SECURITY: ca.TipoRuolo.ADMIN,
    Livello.LOG: ca.TipoRuolo.ADMIN,
    Livello.MOD: ca.TipoRuolo.MOD,
    Livello.MODBAN: ca.TipoRuolo.MODBAN,
}


def _decidi(livello, *, perm, ruolo, owner_server=False, ruolo_esiste=True, configurato=True,
            user_id=UTENTE):
    permessi = discord.Permissions(**{PERMESSO[livello]: True}) if perm else discord.Permissions.none()
    return decidi_accesso(
        livello,
        user_id=OWNER_SERVER if owner_server else user_id,
        owner_bot_id=OWNER_BOT,
        guild_owner_id=OWNER_SERVER,
        permessi=permessi,
        ruoli_utente_ids={RUOLO} if ruolo else set(),
        ruolo_configurato_id=RUOLO if configurato else None,
        ruolo_esiste=ruolo_esiste,
    )


@pytest.mark.parametrize(
    "livello,perm,ruolo,owner_server",
    list(itertools.product(PERMESSO, [True, False], [True, False], [True, False])),
)
def test_matrice_completa(livello, perm, ruolo, owner_server):
    atteso = perm or ruolo or owner_server
    assert _decidi(livello, perm=perm, ruolo=ruolo, owner_server=owner_server) is atteso


def test_modban_non_accetta_il_ruolo_mod_semplice():
    # il ruolo mod configurato NON basta per i comandi di ban
    assert _decidi(Livello.MODBAN, perm=False, ruolo=False) is False
    permessi = discord.Permissions.none()
    assert decidi_accesso(
        Livello.MODBAN, user_id=UTENTE, owner_bot_id=OWNER_BOT, guild_owner_id=OWNER_SERVER,
        permessi=permessi, ruoli_utente_ids={RUOLO}, ruolo_configurato_id=None,
    ) is False


def test_security_vuole_administrator_non_manage_guild():
    permessi = discord.Permissions(manage_guild=True)
    assert decidi_accesso(
        Livello.SECURITY, user_id=UTENTE, owner_bot_id=OWNER_BOT, guild_owner_id=OWNER_SERVER,
        permessi=permessi, ruoli_utente_ids=set(), ruolo_configurato_id=None,
    ) is False


@pytest.mark.parametrize("livello", list(PERMESSO))
def test_ruolo_configurato_ma_cancellato_non_vale(livello):
    assert _decidi(livello, perm=False, ruolo=True, ruolo_esiste=False) is False


@pytest.mark.parametrize("livello", list(PERMESSO))
def test_nessun_ruolo_configurato_solo_permessi_discord(livello):
    assert _decidi(livello, perm=True, ruolo=True, configurato=False) is True
    assert _decidi(livello, perm=False, ruolo=True, configurato=False) is False


def test_owner_del_bot_solo_con_il_suo_id():
    def f(uid, owner_server=False):
        return decidi_accesso(
            Livello.OWNER, user_id=uid, owner_bot_id=OWNER_BOT, guild_owner_id=OWNER_SERVER,
            permessi=discord.Permissions.all(), ruoli_utente_ids={RUOLO}, ruolo_configurato_id=RUOLO,
        )
    assert f(OWNER_BOT) is True
    assert f(UTENTE) is False
    assert f(OWNER_SERVER) is False  # nemmeno il proprietario del server


def test_owner_del_bot_non_salta_i_livelli_del_server():
    # l'owner del bot, senza permessi né ruolo nel server, non è admin lì
    assert _decidi(Livello.ADMIN, perm=False, ruolo=False, user_id=OWNER_BOT) is False


# ---- il check vero, con interazioni finte fedeli ----

class _FakeDb:
    def __init__(self, valori=None):
        self.valori = valori or {}
        self.scritti = []

    async def get_guild_setting(self, guild_id, key, default=None):
        return self.valori.get((guild_id, key), default)

    async def set_guild_setting(self, guild_id, key, value, changed_by=None):
        self.valori[(guild_id, key)] = value
        self.scritti.append((guild_id, key, value, changed_by))


@pytest.fixture
def finto_db(monkeypatch):
    d = _FakeDb()
    monkeypatch.setattr(ca, "db", d)
    monkeypatch.setattr(ca, "config", types.SimpleNamespace(OWNER_ID=OWNER_BOT))
    return d


def _interazione(*, perm=None, ruoli=(), guild_ruoli=(RUOLO,), user_id=UTENTE):
    ruoli_m = [fake_role(role_id=r) for r in ruoli]
    guild = fake_guild(guild_id=77, owner_id=OWNER_SERVER)
    guild.get_role.side_effect = lambda rid: fake_role(role_id=rid) if rid in guild_ruoli else None
    membro = fake_member(
        user_id=user_id, roles=ruoli_m,
        guild_permissions=discord.Permissions(**{perm: True}) if perm else discord.Permissions.none(),
    )
    return fake_interaction(guild=guild, user=membro)


async def test_check_ammette_con_permesso(finto_db):
    assert await ca.puo_usare(_interazione(perm="manage_guild"), Livello.ADMIN) is True


async def test_check_ammette_con_ruolo_configurato(finto_db):
    finto_db.valori[(77, ca.SETTING_ADMIN_ROLE)] = RUOLO
    assert await ca.puo_usare(_interazione(ruoli=[RUOLO]), Livello.ADMIN) is True


async def test_check_ruolo_cancellato_dal_server_non_vale(finto_db):
    finto_db.valori[(77, ca.SETTING_ADMIN_ROLE)] = RUOLO
    ix = _interazione(ruoli=[RUOLO], guild_ruoli=())
    assert await ca.puo_usare(ix, Livello.ADMIN) is False


async def test_check_nega_senza_nulla(finto_db):
    assert await ca.puo_usare(_interazione(), Livello.MOD) is False


async def test_check_in_dm_nega_con_messaggio_solo_server(finto_db):
    ix = fake_interaction()
    ix.guild = None
    with pytest.raises(ca.AccessoNegato) as exc:
        await ca.controlla(ix, Livello.ADMIN)
    assert "server" in exc.value.messaggio.lower()


async def test_check_owner_bot(finto_db):
    assert await ca.puo_usare(_interazione(user_id=OWNER_BOT), Livello.OWNER) is True
    assert await ca.puo_usare(_interazione(), Livello.OWNER) is False


async def test_rifiuto_solleva_accesso_negato_italiano(finto_db):
    with pytest.raises(ca.AccessoNegato) as exc:
        await ca.controlla(_interazione(), Livello.MODBAN)
    assert exc.value.livello is Livello.MODBAN
    assert "non puoi" in exc.value.messaggio.lower()
    assert isinstance(exc.value, app_commands.CheckFailure)


async def test_rifiuto_risponde_una_volta_sola_effimero(finto_db):
    from core.premium import handle_app_command_error

    ix = _interazione()
    with pytest.raises(ca.AccessoNegato) as exc:
        await ca.controlla(ix, Livello.MOD)
    # il check NON risponde da solo
    ix.response.send_message.assert_not_called()
    await handle_app_command_error(ix, exc.value)
    ix.response.send_message.assert_awaited_once()
    assert ix.response.send_message.await_args.kwargs["ephemeral"] is True
    ix.followup.send.assert_not_called()
    assert exc.value.messaggio in ix.response.send_message.await_args.args[0]


async def test_rifiuto_dopo_defer_usa_solo_followup(finto_db):
    from core.premium import handle_app_command_error

    ix = _interazione()
    ix.response.is_done.return_value = True
    await handle_app_command_error(ix, ca.AccessoNegato(Livello.MOD))
    ix.response.send_message.assert_not_called()
    ix.followup.send.assert_awaited_once()


# ---- impostazioni dei ruoli (D16: un solo punto) ----

async def test_leggi_ruolo_assente_e_none(finto_db):
    assert await ca.leggi_ruolo(77, ca.TipoRuolo.MOD) is None


async def test_imposta_e_leggi_ruolo(finto_db):
    guild = fake_guild(guild_id=77)
    ruolo = fake_role(role_id=RUOLO)
    guild.get_role.side_effect = lambda rid: ruolo if rid == RUOLO else None
    bannatore = fake_member(9, guild_permissions=discord.Permissions(ban_members=True))
    await ca.imposta_ruolo(guild, ca.TipoRuolo.MODBAN, ruolo, changed_by=9, autore=bannatore)
    assert finto_db.scritti == [(77, "modban_role_id", RUOLO, 9)]
    assert await ca.leggi_ruolo(77, ca.TipoRuolo.MODBAN) == RUOLO
    await ca.imposta_ruolo(guild, ca.TipoRuolo.MODBAN, None, changed_by=9)
    assert await ca.leggi_ruolo(77, ca.TipoRuolo.MODBAN) is None


async def test_imposta_rifiuta_everyone_e_ruoli_di_altri_server(finto_db):
    guild = fake_guild(guild_id=77)
    everyone = fake_role(role_id=77)
    with pytest.raises(ValueError):
        await ca.imposta_ruolo(guild, ca.TipoRuolo.ADMIN, everyone, changed_by=9)
    estraneo = fake_role(role_id=999)  # guild.get_role -> None
    with pytest.raises(ValueError):
        await ca.imposta_ruolo(guild, ca.TipoRuolo.ADMIN, estraneo, changed_by=9)
    assert finto_db.scritti == []


def test_chiavi_delle_impostazioni():
    assert ca.SETTING_ADMIN_ROLE == "admin_role_id"
    assert ca.SETTING_MOD_ROLE == "mod_role_id"
    assert ca.SETTING_MODBAN_ROLE == "modban_role_id"


# ---- il decorator e i gruppi ----

async def test_richiedi_come_check_di_un_comando(finto_db):
    @app_commands.command(name="prova", description="Prova")
    @ca.richiedi(Livello.MOD)
    async def prova(interaction: discord.Interaction):  # pragma: no cover
        pass

    assert len(prova.checks) == 1
    with pytest.raises(ca.AccessoNegato):
        await prova.checks[0](_interazione())
    assert await prova.checks[0](_interazione(perm="moderate_members")) is True


async def test_sottogruppo_eredita_il_controllo_del_padre(finto_db):
    padre = ca.GruppoYokai(name="padre", description="Padre", livello=Livello.MOD)
    figlio = ca.GruppoYokai(name="figlio", description="Figlio", parent=padre)
    with pytest.raises(ca.AccessoNegato):
        await figlio.interaction_check(_interazione())
    assert await figlio.interaction_check(_interazione(perm="moderate_members")) is True


# ---- valori strani nelle impostazioni ----

@pytest.mark.parametrize("valore", ["abc", "", [], {}, True, 1.5, -4, 0])
async def test_valore_corrotto_vale_non_configurato(finto_db, valore):
    finto_db.valori[(77, ca.SETTING_ADMIN_ROLE)] = valore
    assert await ca.leggi_ruolo(77, ca.TipoRuolo.ADMIN) is None
    # nessun errore all'utente: solo i permessi di Discord
    assert await ca.puo_usare(_interazione(ruoli=[RUOLO]), Livello.ADMIN) is False
    assert await ca.puo_usare(_interazione(perm="manage_guild"), Livello.ADMIN) is True


async def test_ruolo_uguale_a_guild_id_vale_non_configurato(finto_db):
    # l'id di @everyone è l'id del server: non deve far passare tutti
    finto_db.valori[(77, ca.SETTING_ADMIN_ROLE)] = 77
    assert await ca.leggi_ruolo(77, ca.TipoRuolo.ADMIN) is None
    ix = _interazione(ruoli=[77], guild_ruoli=(77,))
    assert await ca.puo_usare(ix, Livello.ADMIN) is False


# ---- autocomplete ----

async def test_autocomplete_protetto_non_mostra_nulla_a_chi_non_puo(finto_db):
    chiamate = []

    @ca.autocomplete_protetto(Livello.MOD)
    async def suggerisci(interaction: discord.Interaction, current: str):
        chiamate.append(current)
        return [app_commands.Choice(name="a", value="a")]

    assert await suggerisci(_interazione(), "x") == []
    assert chiamate == []
    scelte = await suggerisci(_interazione(perm="moderate_members"), "x")
    assert [c.name for c in scelte] == ["a"] and chiamate == ["x"]


async def test_autocomplete_protetto_funziona_su_un_metodo_e_in_dm(finto_db):
    class Cog:
        @ca.autocomplete_protetto(Livello.ADMIN)
        async def suggerisci(self, interaction: discord.Interaction, current: str):
            return [app_commands.Choice(name="a", value="a")]

    ix = fake_interaction()
    ix.guild = None
    assert await Cog().suggerisci(ix, "") == []
    assert len(await Cog().suggerisci(_interazione(perm="manage_guild"), "")) == 1


def test_autocomplete_protetto_conserva_la_firma():
    import inspect

    async def suggerisci(interaction: discord.Interaction, current: str):  # pragma: no cover
        return []

    avvolta = ca.autocomplete_protetto(Livello.MOD)(suggerisci)
    assert list(inspect.signature(avvolta).parameters) == ["interaction", "current"]


# ---- contatore errori in core/abbonamenti/premium.py ----

async def test_il_contatore_errori_non_cresce_sul_rifiuto_e_cresce_sugli_altri(finto_db):
    from core.bot_stats import error_counter
    from core.premium import handle_app_command_error

    prima = error_counter.count_in_window()
    await handle_app_command_error(_interazione(), ca.AccessoNegato(Livello.MOD))
    assert error_counter.count_in_window() == prima
    await handle_app_command_error(_interazione(), app_commands.AppCommandError("boom"))
    assert error_counter.count_in_window() == prima + 1


# ---- D28: il ruolo admin del bot (vale anche per SECURITY) ----
def test_errore_ruolo_admin():
    guild = fake_guild(guild_id=77, owner_id=1)
    gestore = fake_member(5, guild_permissions=discord.Permissions(manage_guild=True))
    amministratore = fake_member(6, guild_permissions=discord.Permissions(administrator=True))
    proprietario = fake_member(1)
    assert ca.errore_ruolo_admin(guild, gestore, None, RUOLO) == t("impval_ruolo_admin", "it")
    assert ca.errore_ruolo_admin(guild, None, None, RUOLO) == t("impval_ruolo_admin", "it")
    assert ca.errore_ruolo_admin(guild, gestore, RUOLO, RUOLO) is None  # invariato
    assert ca.errore_ruolo_admin(guild, gestore, RUOLO, None) is None  # toglierlo non apre nulla
    assert ca.errore_ruolo_admin(guild, amministratore, None, RUOLO) is None
    assert ca.errore_ruolo_admin(guild, proprietario, None, RUOLO) is None


async def test_imposta_ruolo_admin_senza_amministratore_rifiutato(finto_db):
    guild = fake_guild(guild_id=77, owner_id=1)
    ruolo = fake_role(role_id=RUOLO)
    guild.get_role.side_effect = lambda rid: ruolo if rid == RUOLO else None
    gestore = fake_member(5, guild_permissions=discord.Permissions(manage_guild=True))
    with pytest.raises(ca.RuoloAdminNegato):
        await ca.imposta_ruolo(guild, ca.TipoRuolo.ADMIN, ruolo, changed_by=5, autore=gestore)
    with pytest.raises(ca.RuoloAdminNegato):
        await ca.imposta_ruolo(guild, ca.TipoRuolo.ADMIN, ruolo, changed_by=5)
    assert finto_db.scritti == []
    moderatore = fake_member(7, guild_permissions=discord.Permissions(moderate_members=True))
    await ca.imposta_ruolo(guild, ca.TipoRuolo.MOD, ruolo, changed_by=7, autore=moderatore)
    amministratore = fake_member(6, guild_permissions=discord.Permissions(administrator=True))
    await ca.imposta_ruolo(guild, ca.TipoRuolo.ADMIN, ruolo, changed_by=6, autore=amministratore)
    assert await ca.leggi_ruolo(77, ca.TipoRuolo.ADMIN) == RUOLO


# ---- Livello.FOUNDER (D60): passa solo guild.owner_id ----

def _decidi_founder(user_id, *, perm_all=True, ruolo=True, guild_owner_id=OWNER_SERVER):
    return decidi_accesso(
        Livello.FOUNDER, user_id=user_id, owner_bot_id=OWNER_BOT, guild_owner_id=guild_owner_id,
        permessi=discord.Permissions.all() if perm_all else discord.Permissions.none(),
        ruoli_utente_ids={RUOLO} if ruolo else set(), ruolo_configurato_id=RUOLO,
    )


def test_founder_passa_solo_il_proprietario_del_server():
    assert _decidi_founder(OWNER_SERVER, perm_all=False, ruolo=False) is True
    assert _decidi_founder(UTENTE) is False  # nemmeno con administrator e ruolo admin del bot
    assert _decidi_founder(OWNER_BOT) is False  # nemmeno l'owner del bot
    assert _decidi_founder(OWNER_SERVER, guild_owner_id=None) is False


async def test_founder_il_check_rifiuta_un_amministratore_con_il_messaggio_giusto(finto_db):
    finto_db.valori[(77, ca.SETTING_ADMIN_ROLE)] = RUOLO
    inter = _interazione(perm="administrator", ruoli=[RUOLO])
    with pytest.raises(ca.AccessoNegato) as e:
        await ca.controlla(inter, Livello.FOUNDER)
    assert e.value.chiave == "accesso_founder"
    assert "proprietario del server" in e.value.messaggio


async def test_founder_il_check_ammette_il_proprietario(finto_db):
    assert await ca.puo_usare(_interazione(user_id=OWNER_SERVER), Livello.FOUNDER) is True
    assert await ca.puo_usare(_interazione(user_id=OWNER_BOT, perm="administrator"), Livello.FOUNDER) is False


# ---- blocco A, voce 3: ruoli mod e ban solo da chi ha già il permesso su Discord ----
def test_errore_ruolo_bot_mod_e_modban():
    guild = fake_guild(guild_id=77, owner_id=1)
    gestore = fake_member(5, guild_permissions=discord.Permissions(manage_guild=True))
    moderatore = fake_member(7, guild_permissions=discord.Permissions(moderate_members=True))
    bannatore = fake_member(8, guild_permissions=discord.Permissions(ban_members=True))
    amministratore = fake_member(6, guild_permissions=discord.Permissions(administrator=True))
    proprietario = fake_member(1)
    for tipo, giusto, sbagliato in (
        (ca.TipoRuolo.MOD, moderatore, bannatore),
        (ca.TipoRuolo.MODBAN, bannatore, moderatore),
    ):
        assert ca.errore_ruolo_bot(guild, tipo, giusto, None, RUOLO) is None
        assert ca.errore_ruolo_bot(guild, tipo, sbagliato, None, RUOLO) == t(ca.chiave_messaggio_ruolo_bot(tipo), "it")
        assert ca.errore_ruolo_bot(guild, tipo, gestore, None, RUOLO) == t(ca.chiave_messaggio_ruolo_bot(tipo), "it")
        assert ca.errore_ruolo_bot(guild, tipo, None, None, RUOLO) == t(ca.chiave_messaggio_ruolo_bot(tipo), "it")
        assert ca.errore_ruolo_bot(guild, tipo, amministratore, None, RUOLO) is None
        assert ca.errore_ruolo_bot(guild, tipo, proprietario, None, RUOLO) is None
        assert ca.errore_ruolo_bot(guild, tipo, gestore, RUOLO, RUOLO) is None  # invariato
        assert ca.errore_ruolo_bot(guild, tipo, gestore, RUOLO, None) is None  # toglierlo non apre nulla


async def test_imposta_ruolo_modban_senza_il_permesso_rifiutato_e_non_scrive(finto_db):
    guild = fake_guild(guild_id=77, owner_id=1)
    ruolo = fake_role(role_id=RUOLO)
    guild.get_role.side_effect = lambda rid: ruolo if rid == RUOLO else None
    helper = fake_member(5, guild_permissions=discord.Permissions(manage_guild=True, moderate_members=True))
    with pytest.raises(ca.RuoloBotNegato):
        await ca.imposta_ruolo(guild, ca.TipoRuolo.MODBAN, ruolo, changed_by=5, autore=helper)
    with pytest.raises(ca.RuoloBotNegato):
        await ca.imposta_ruolo(guild, ca.TipoRuolo.MODBAN, ruolo, changed_by=5)
    assert finto_db.scritti == []
    bannatore = fake_member(8, guild_permissions=discord.Permissions(ban_members=True))
    await ca.imposta_ruolo(guild, ca.TipoRuolo.MODBAN, ruolo, changed_by=8, autore=bannatore)
    assert await ca.leggi_ruolo(77, ca.TipoRuolo.MODBAN) == RUOLO
