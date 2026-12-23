"""
tests/test_copia_server.py
==========================
La copia di un server: cosa contiene e cosa no, ripristino su PostgreSQL vero, forum dell'owner, bottoni.
Funzioni coperte: SPEC D.22 (D234)
"""

from __future__ import annotations

import datetime as dt
import itertools
import json
import re
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from core import copia_server
from core import copia_server_logic as logica
from core.config import config
from core.database import db
from core.repositories.copie_server_repo import copie_server_repo
from tests.support.discord_fakes import fake_guild, fake_interaction, fake_member

CHIAVE = "k" * 40
A, B = 111_000_111, 222_000_222
ADMIN = 20
ORA = dt.datetime(2026, 12, 28, 3, tzinfo=dt.timezone.utc)


@pytest.fixture
def pool(clean_db, monkeypatch):
    monkeypatch.setattr(db, "_pool", clean_db)
    monkeypatch.setenv("COPIE_DB_CHIAVE", CHIAVE)
    monkeypatch.setattr(copia_server, "PAUSA_TRA_SERVER", 0)
    monkeypatch.setattr(copia_server, "avvisi_owner", MagicMock())
    db.dimentica_server(A)
    db.dimentica_server(config.MAIN_GUILD_ID)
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
    copia, righe = await logica.crea(pool, A, CHIAVE, ORA)
    assert b"Kitsune" not in copia and righe == sum(map(len, prima.values()))

    await pool.execute("UPDATE guild_config SET settings = '{}', modules = '{}' WHERE guild_id = $1", A)
    await pool.execute("UPDATE leveling_totals SET xp_total = 9 WHERE guild_id = $1", A)
    await pool.execute("DELETE FROM custom_commands WHERE guild_id = $1", A)
    await pool.execute("INSERT INTO moderation_cases (guild_id, case_number, user_id, moderator_id, action_type) VALUES ($1, 2, 3, 4, 'ban')", A)
    aperta = logica.apri(copia, CHIAVE)
    rimesse, totale = await logica.ripristina(pool, A, aperta)

    dopo = await _foto(pool, A)
    casi = dopo.pop("moderation_cases")
    assert (aperta.creata, aperta.origine) == (ORA, A) and totale == righe and rimesse == totale - 1        # il caso 1 c'era già
    assert set(prima.pop("moderation_cases")) < set(casi) and len(casi) == 2        # il ban fatto dopo la copia resta
    assert dopo == prima and await _foto(pool, B) == altro
    assert await pool.fetchval("SELECT count(*) FROM clan_treasury_ledger") == 2     # non è nella copia, ma non si perde


@pytest.mark.asyncio
async def test_dopo_il_ripristino_gli_id_nuovi_non_si_scontrano(pool):
    await _semina(pool, A)
    copia, righe = await logica.crea(pool, A, CHIAVE, ORA)
    await logica.ripristina(pool, A, logica.apri(copia, CHIAVE))
    await pool.execute("INSERT INTO custom_commands (guild_id, name, response) VALUES ($1, 'nuovo', 'x')", A)


@pytest.mark.asyncio
async def test_un_id_preso_da_un_altro_server_non_ferma_il_ripristino(pool):
    await _semina(pool, A)
    copia, righe = await logica.crea(pool, A, CHIAVE, ORA)
    clan = await pool.fetchval("SELECT id FROM clans WHERE guild_id = $1", A)
    await pool.execute("DELETE FROM clans WHERE guild_id = $1", A)
    await pool.execute("INSERT INTO clans (id, guild_id, tag, name, owner_id, officialize_deadline) VALUES ($1, $2, 'ALT', 'Altro', 9, now())", clan, B)
    await logica.ripristina(pool, A, logica.apri(copia, CHIAVE))
    assert await pool.fetchval("SELECT guild_id FROM clans WHERE id = $1", clan) == B
    assert await pool.fetchval("SELECT count(*) FROM leveling_totals WHERE guild_id = $1", A) == 2


@pytest.mark.asyncio
async def test_un_file_rovinato_o_di_un_altra_chiave_non_si_apre(pool):
    await _semina(pool, A)
    copia, _ = await logica.crea(pool, A, CHIAVE, ORA)
    for dati, chiave in ((copia[:-1], CHIAVE), (copia, "z" * 40), (b"altro", CHIAVE)):
        with pytest.raises(logica.CopiaRotta):
            logica.apri(dati, chiave)
    assert logica.apri_json(logica.cifra_json({"nome": "Volpi 狐"}, CHIAVE), CHIAVE) == {"nome": "Volpi 狐"}


@pytest.mark.asyncio
async def test_ruoli_e_canali_rifatti_si_ritrovano_per_nome(pool):
    """Dopo un attacco il server si rifà: stessi nomi, ID nuovi. Le impostazioni devono puntare a quelli nuovi."""
    ruolo, canale, sparito, resta = (900_000_000_000_000_000 + n for n in range(4))
    nuovo_ruolo, nuovo_canale = 910_000_000_000_000_001, 910_000_000_000_000_002
    impostazioni = {"ruolo": ruolo, "canali": [str(canale), sparito], str(canale): True, "testo": f"Vai in <#{canale}>", "resta": resta}
    await pool.execute("INSERT INTO guild_config (guild_id, settings) VALUES ($1, $2::text::jsonb)", A, json.dumps(impostazioni))
    await pool.execute("INSERT INTO level_reward_roles (guild_id, level_threshold, role_id) VALUES ($1, 5, $2)", A, ruolo)
    vecchi = {ruolo: ["ruolo", "Volpe"], canale: ["text", "chat"], sparito: ["voice", "chat"], resta: ["ruolo", "Staff"]}
    copia, _ = await logica.crea(pool, A, CHIAVE, ORA, vecchi)
    aperta = logica.apri(copia, CHIAVE)
    mappa = logica.mappa_nuovi(aperta.nomi, {nuovo_ruolo: ["ruolo", "Volpe"], nuovo_canale: ["text", "chat"], resta: ["ruolo", "Capi"]})
    assert mappa == {ruolo: nuovo_ruolo, canale: nuovo_canale}
    await logica.ripristina(pool, A, aperta, mappa)
    dopo = json.loads(await pool.fetchval("SELECT settings FROM guild_config WHERE guild_id = $1", A))
    assert dopo == {"ruolo": nuovo_ruolo, "canali": [str(nuovo_canale), sparito], str(nuovo_canale): True,
                    "testo": f"Vai in <#{nuovo_canale}>", "resta": resta}
    assert await pool.fetchval("SELECT role_id FROM level_reward_roles WHERE guild_id = $1", A) == nuovo_ruolo


@pytest.mark.asyncio
async def test_su_un_server_nuovo_i_dati_si_spostano(pool):
    await _semina(pool, A)
    copia, righe = await logica.crea(pool, A, CHIAVE, ORA)
    rimesse, totale = await logica.ripristina(pool, B, logica.apri(copia, CHIAVE))
    assert rimesse == totale == righe
    assert sum(map(len, (await _foto(pool, A)).values())) == 0 and sum(map(len, (await _foto(pool, B)).values())) == righe


@pytest.mark.asyncio
async def test_chi_ha_chiesto_di_essere_dimenticato_non_torna(pool):
    await _semina(pool, A)
    copia, righe = await logica.crea(pool, A, CHIAVE, ORA)
    await pool.execute("DELETE FROM leveling_totals WHERE user_id = 1")
    await pool.execute("INSERT INTO data_deletion_requests (user_id, stato, deciso_il, esito) VALUES (1, 'eseguita', $1, '{}')", ORA + dt.timedelta(days=1))
    await logica.ripristina(pool, A, logica.apri(copia, CHIAVE))
    assert [r["user_id"] for r in await pool.fetch("SELECT user_id FROM leveling_totals WHERE guild_id = $1", A)] == [2]


# ------------------------------------------------------------------ il forum dell'owner
class Forum:
    """Il server dell'owner con il suo forum e i post, quanto basta."""

    def __init__(self):
        self.post, self.creati, self.rotto_per = {}, 0, set()
        self.numeri = itertools.count(5000)  # un ID di Discord non si riusa mai
        self.casa = fake_guild(config.MAIN_GUILD_ID, "Casa", owner_id=config.OWNER_ID)
        self.casa.default_role, self.casa.me = MagicMock(spec=discord.Role), MagicMock(spec=discord.Member)
        self.casa.filesize_limit, self.casa.unavailable = 10_000, False
        self.forum = MagicMock(spec=discord.ForumChannel, id=777, guild=self.casa)
        self.forum.create_thread, self.forum.get_thread = AsyncMock(side_effect=self._nuovo), lambda numero: None
        self.casa.create_forum = AsyncMock(side_effect=self._crea_forum)
        self.casa.get_channel = lambda numero: self.forum if self.creati and numero == 777 else None
        self.server = {}
        self.bot = MagicMock(fetch_channel=AsyncMock(side_effect=self._prendi))
        self.bot.user.id, self.bot.get_guild = 1, lambda numero: {self.casa.id: self.casa, **self.server}.get(numero)

    def entra(self, guild_id, nome="Volpi"):
        g = fake_guild(guild_id, nome)
        g.unavailable, g.me = False, MagicMock(spec=discord.Member)
        g.me.guild_permissions = discord.Permissions.none()
        g.roles, g.channels, g.categories, g.emojis, g.stickers, g.members = [], [], [], [], [], []
        g.default_role = MagicMock(spec=discord.Role, permissions=discord.Permissions.none())
        g.verification_level = g.default_notifications = g.explicit_content_filter = SimpleNamespace(value=0)
        g.afk_timeout, g.afk_channel, g.system_channel = 300, None, None
        self.server[guild_id] = g
        self.bot.guilds = list(self.server.values())
        return g

    async def _crea_forum(self, nome, **opzioni):
        self.creati += 1
        return self.forum

    async def _prendi(self, numero):
        if numero not in self.post:
            raise discord.NotFound(MagicMock(status=404, reason=""), "")
        return self.post[numero]

    async def _nuovo(self, *, name, content, files, view, allowed_mentions):
        p = MagicMock(spec=discord.Thread, id=next(self.numeri))
        p.name, p.messaggi, p.scritti = name, [], []

        async def manda(testo, *, files=(), **_):
            if p.name.split()[-1] in self.rotto_per:
                raise discord.DiscordException("rete giù")
            p.scritti.append(testo)
            if files:
                p.messaggi.append(MagicMock(author=SimpleNamespace(id=1), channel=p, attachments=[
                    SimpleNamespace(filename=f.filename, read=AsyncMock(return_value=f.fp.read())) for f in files]))

        async def rinomina(*, name):
            p.name = name

        async def cancella():
            del self.post[p.id]

        p.send, p.edit, p.delete = manda, rinomina, AsyncMock(side_effect=cancella)
        await manda(content, files=files)
        self.post[p.id] = p
        return SimpleNamespace(thread=p)


@pytest.mark.asyncio
async def test_un_post_per_server_e_una_copia_al_giorno(pool):
    f = Forum()
    await _semina(pool, A)
    f.entra(A, "Volpi"), f.entra(B, "Corvi")
    for ore in (0, 1, 5):
        await copia_server.tutti(f.bot, ORA + dt.timedelta(hours=ore))
    assert f.creati == 1 and [p.name for p in f.post.values()] == [f"Volpi · {A}", f"Corvi · {B}"]
    permessi = f.casa.create_forum.call_args.kwargs["overwrites"]
    assert permessi[f.casa.default_role].view_channel is False and permessi[f.casa.me].view_channel is True
    volpi = next(iter(f.post.values()))
    nomi = [a.filename for a in volpi.messaggi[0].attachments]
    assert len(volpi.messaggi) == 1 and nomi[0].startswith(f"server_{A}_") and nomi[-1].startswith(f"dati_{A}_")
    f.server[A].name = "Volpi rosse"
    await copia_server.tutti(f.bot, ORA + dt.timedelta(days=1))
    assert len(volpi.messaggi) == 2 and volpi.name == f"Volpi rosse · {A}" and len(f.post) == 2
    del f.post[volpi.id]                                                            # post cancellato a mano: se ne fa uno nuovo
    await copia_server.tutti(f.bot, ORA + dt.timedelta(days=2))
    assert [p.name for p in f.post.values()][-1] == f"Volpi rosse · {A}"
    assert not copia_server.avvisi_owner.caduto.called


@pytest.mark.asyncio
async def test_un_server_rotto_non_ferma_gli_altri_e_si_riprova(pool):
    f = Forum()
    f.entra(A), f.entra(B)
    await copia_server.tutti(f.bot, ORA)
    f.rotto_per = {str(A)}
    domani = ORA + dt.timedelta(days=1)
    await copia_server.tutti(f.bot, domani)
    assert [len(p.messaggi) for p in f.post.values()] == [1, 2] and copia_server.avvisi_owner.caduto.called
    f.rotto_per = set()
    await copia_server.tutti(f.bot, domani + dt.timedelta(hours=1))
    assert [len(p.messaggi) for p in f.post.values()] == [2, 2] and copia_server.avvisi_owner.tornato.called


@pytest.mark.asyncio
async def test_senza_server_dell_owner_o_senza_comunita_si_avvisa(pool):
    f = Forum()
    f.entra(A)
    f.casa.create_forum.side_effect = discord.HTTPException(MagicMock(status=400, reason=""), "")
    await copia_server.tutti(f.bot, ORA)
    assert "Comunità" in copia_server.avvisi_owner.caduto.call_args.args[2]
    f.bot.get_guild = lambda numero: None
    await copia_server.tutti(f.bot, ORA)
    assert "MAIN_GUILD_ID" in copia_server.avvisi_owner.caduto.call_args.args[2] and not f.post


@pytest.mark.asyncio
async def test_quando_si_cancellano_i_dati_di_un_server_va_via_anche_il_post(pool):
    from core.azzeramento_dati_logic import _cancella_dati

    f = Forum()
    f.entra(A)
    await copia_server.tutti(f.bot, ORA)
    async with pool.acquire() as conn:
        await _cancella_dati(conn, A)
    f.server.clear()
    f.bot.guilds = []
    await copia_server.tutti(f.bot, ORA + dt.timedelta(hours=1))
    assert not f.post and await copie_server_repo.tutti() == {}


# ------------------------------------------------------------------ il ripristino, solo dell'owner
@pytest.mark.asyncio
async def test_ripristina_i_dati_e_prima_salva_com_e_adesso(pool):
    f = Forum()
    await _semina(pool, A)
    g = f.entra(A)
    await copia_server.tutti(f.bot, ORA)
    post = next(iter(f.post.values()))
    await pool.execute("UPDATE leveling_totals SET xp_total = 9 WHERE guild_id = $1", A)
    await copia_server._in_sottofondo(f.bot, post.messaggi[0], g, copia_server.SOLO_DATI, "it")
    assert "ripristinato" in post.scritti[-1] and await pool.fetchval("SELECT max(xp_total) FROM leveling_totals") == 200
    await copia_server._in_sottofondo(f.bot, post.messaggi[1], g, copia_server.SOLO_DATI, "it")
    assert await pool.fetchval("SELECT max(xp_total) FROM leveling_totals") == 9    # la copia fatta prima permette di tornare indietro
    f.rotto_per = {str(A)}
    with pytest.raises(discord.DiscordException):
        await copia_server.ripristina(f.bot, post.messaggi[0], g, copia_server.SOLO_DATI, "it")
    assert await pool.fetchval("SELECT max(xp_total) FROM leveling_totals") == 9    # se non si può salvare adesso, non si tocca niente


@pytest.mark.asyncio
async def test_ripristina_tutto_rifa_prima_il_server(pool, monkeypatch):
    f = Forum()
    await _semina(pool, A)
    g = f.entra(A)
    await copia_server.tutti(f.bot, ORA)
    passi = []

    class Finto:
        def __init__(self, guild, dati, parti, **opzioni):
            passi.append((guild.id, dati["nome"], opzioni["pericolosi_ok"]))

        async def esegui(self):
            return copia_server.struttura.RiepilogoCaricamento(creati=3)

    monkeypatch.setattr(copia_server.struttura, "Caricatore", Finto)
    messaggio = next(iter(f.post.values())).messaggi[0]
    esito = await copia_server.ripristina(f.bot, messaggio, g, copia_server.TUTTO, "it")
    assert passi == [(A, "Volpi", True)] and "righe rimesse" in esito
    altro = f.entra(B)
    with pytest.raises(logica.CopiaRotta, match="esiste ancora"):                  # i dati non si copiano su un secondo server
        await copia_server.ripristina(f.bot, messaggio, altro, copia_server.TUTTO, "it")
    del f.server[A]
    await copia_server.ripristina(f.bot, messaggio, altro, copia_server.TUTTO, "it")
    assert await pool.fetchval("SELECT count(*) FROM leveling_totals WHERE guild_id = $1", B) == 2


@pytest.mark.asyncio
async def test_i_bottoni_sono_solo_dell_owner_e_vogliono_il_codice(pool, monkeypatch):
    f = Forum()
    f.entra(A)
    await copia_server.tutti(f.bot, ORA)
    post = next(iter(f.post.values()))
    bottone = copia_server.VistaCopia().children[0]

    def tocco(chi):
        i = fake_interaction(guild=f.casa, user=fake_member(user_id=chi))
        i.client, i.channel, i.message = f.bot, post, post.messaggi[0]
        i.response.send_modal = AsyncMock()
        return i

    intruso = tocco(ADMIN)
    await bottone.callback(intruso)
    assert not intruso.response.send_modal.called and intruso.response.send_message.called
    owner = tocco(config.OWNER_ID)
    await bottone.callback(owner)
    finestra = owner.response.send_modal.call_args.args[0]
    assert finestra.server.default == str(A)

    avviati = AsyncMock()
    monkeypatch.setattr(copia_server, "_in_sottofondo", avviati)
    monkeypatch.setattr(copia_server.owner_totp, "richiedi", AsyncMock(return_value=False))
    finestra.server._value, finestra.codice._value = str(A), "000000"
    await finestra.on_submit(tocco(config.OWNER_ID))
    assert not avviati.called                                                       # codice sbagliato
    copia_server.owner_totp.richiedi.return_value = True
    finestra.server._value = "123456789012345678"
    await finestra.on_submit(tocco(config.OWNER_ID))
    assert not avviati.called                                                       # il bot non è in quel server
    finestra.server._value = str(A)
    await finestra.on_submit(tocco(config.OWNER_ID))
    await finestra.on_submit(tocco(config.OWNER_ID))                                # doppio tocco: uno solo
    assert avviati.call_count == 1
    copia_server._in_corso.clear()


def test_i_bottoni_restano_vivi_dopo_un_riavvio():
    vista = copia_server.VistaCopia()
    assert vista.is_persistent() and [b.custom_id.rsplit(":", 1)[1] for b in vista.children] == ["tutto", "server", "dati"]


@pytest.mark.asyncio
async def test_un_pezzo_si_puo_sempre_rileggere_e_con_il_bot_carico_si_dice_di_riprovare(pool, monkeypatch):
    """Anche in un server con 100 MB per file i pezzi restano sotto il tetto dei download, se no la copia non si riaprirebbe."""
    from core import allegati_cancello

    f = Forum()
    f.casa.filesize_limit = 100 * 1024 * 1024
    misure = []
    vero = copia_server._file_della_copia

    async def spia(guild, adesso, misura):
        misure.append(misura)
        return await vero(guild, adesso, misura)

    monkeypatch.setattr(copia_server, "_file_della_copia", spia)
    f.entra(A)
    await copia_server.tutti(f.bot, ORA)
    assert misure and misure[0] < allegati_cancello.MAX_BYTE_IN_VOLO
    monkeypatch.setattr(allegati_cancello, "cancello", allegati_cancello.CancelloDownload(max_in_attesa=0))
    messaggio = next(iter(f.post.values())).messaggi[0]
    with pytest.raises(copia_server.CopiaRotta, match="riprova"):
        await copia_server.ripristina(f.bot, messaggio, f.server[A], copia_server.SOLO_DATI, "it")
