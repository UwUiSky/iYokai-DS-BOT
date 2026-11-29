"""
tests/test_backup_struttura_cog.py
==================================
I comandi /backup delle copie: livello di permesso, file importato non valido,
menu delle parti e caricamento in sottofondo con riepilogo nel canale.
Funzioni coperte: BKP-009, BKP-010, BKP-018, BKP-019, BKP-037, M 12.17
"""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest
from unittest.mock import AsyncMock

import cogs.utility.backup as backup_module
from cogs.utility.backup import BackupCog, ScegliPartiView
from core.database import Database
from core.repositories.backup_struttura_repo import BackupStrutturaRepository

GUILD = 920001


class _Risposte:
    def __init__(self):
        self.messaggi = []

    async def send_message(self, contenuto=None, **kw):
        self.messaggi.append((contenuto, kw))

    async def send(self, contenuto=None, **kw):
        self.messaggi.append((contenuto, kw))

    async def defer(self, **kw):
        pass

    async def edit_message(self, **kw):
        self.messaggi.append((kw.get("content"), kw))


class _Canale:
    def __init__(self):
        self.inviati = []

    async def send(self, testo):
        self.inviati.append(testo)


def _interazione(admin=True, owner=False):
    guild = SimpleNamespace(id=GUILD, owner_id=1 if owner else 2)
    return SimpleNamespace(
        guild=guild,
        user=SimpleNamespace(id=1, guild_permissions=SimpleNamespace(administrator=admin)),
        response=_Risposte(),
        followup=_Risposte(),
        channel=_Canale(),
    )


@pytest.fixture
async def ambiente(monkeypatch):
    database = Database()
    await database.connect()
    await database.run_migrations()
    repo = BackupStrutturaRepository(pool_provider=lambda: database.pool)
    monkeypatch.setattr(backup_module, "backup_struttura_repo", repo)
    monkeypatch.setattr(backup_module, "lingua_server", AsyncMock(return_value="it"))  # niente database in questi test
    monkeypatch.setattr(backup_module, "db", database)
    yield database, repo
    for tabella in ("backup_strutture", "backup_caricamenti", "backup_registro"):
        await database.pool.execute(f"DELETE FROM {tabella} WHERE guild_id = $1", GUILD)
    await database.pool.execute("DELETE FROM guild_config WHERE guild_id = $1", GUILD)
    await database.close()


async def test_admin_non_carica_al_livello_predefinito(ambiente):
    cog = BackupCog(bot=None)
    i = _interazione(admin=True, owner=False)
    await cog.carica.callback(cog, i, 1)
    assert "solo l'owner carica" in i.response.messaggi[0][0]


async def test_solo_l_owner_cambia_il_livello_e_finisce_nel_registro(ambiente):
    database, repo = ambiente
    cog = BackupCog(bot=None)
    scelta = SimpleNamespace(value="admin_tutto", name="Gli admin creano e caricano")
    i = _interazione(admin=True, owner=False)
    await cog.permessi.callback(cog, i, scelta)
    assert "Solo l'owner" in i.response.messaggi[0][0]
    i = _interazione(owner=True)
    await cog.permessi.callback(cog, i, scelta)
    assert await database.get_guild_setting(GUILD, "backup_livello_permessi") == "admin_tutto"
    assert (await repo.leggi_registro(GUILD))[0]["azione"] == "permessi"


async def test_file_non_valido_non_tocca_il_server(ambiente):
    cog = BackupCog(bot=None)
    i = _interazione(owner=True)

    class _File:
        size = 20
        filename = "x.json"

        async def read(self):
            return b'{"versione": 2}'

    await cog.importa.callback(cog, i, _File())
    assert "File non valido" in i.followup.messaggi[0][0]
    assert "view" not in i.followup.messaggi[0][1]


# BKP-004
async def test_menu_delle_parti_e_caricamento_con_riepilogo_nel_canale(ambiente, monkeypatch):
    _db, repo = ambiente
    cog = BackupCog(bot=None)
    dati = {"versione": 1, "ruoli": [{"nome": "r", "permessi": 0}], "ban": [{"user_id": 7}]}
    view = ScegliPartiView(cog, 1, dati, "copia #1")
    assert [o.value for o in view.menu.options] == ["ruoli", "ban"]
    assert view.scelte == {"ruoli"}  # i ban non partono se non li scegli

    class _Caricatore:
        def __init__(self, guild, dati, parti, avanza, scarica, tetto, solo_mancanti=False, pericolosi_ok=None):
            assert tetto is None  # l'owner del server non ha tetto
            self.avanza = avanza

        async def esegui(self):
            assert await self.avanza("ruoli", 1, 1) is False
            return SimpleNamespace(annullato=False, testo=lambda lingua="it": "Creati: 1")

    monkeypatch.setattr(backup_module.struttura, "Caricatore", _Caricatore)
    i = _interazione(owner=True)
    await view.conferma.callback(i)
    await asyncio.gather(*cog._lavori)
    assert "avviato" in i.response.messaggi[0][0]
    assert "Creati: 1" in i.channel.inviati[0]
    stato = await repo.ultimo_caricamento(GUILD)
    assert (stato.stato, stato.fatti) == ("finito", 1)
    assert (await repo.leggi_registro(GUILD))[0]["azione"] == "carica"


async def test_esporta_un_ruolo_senza_ruolo_spiega(ambiente):
    cog = BackupCog(bot=None)
    i = _interazione(owner=True)
    await cog.esporta.callback(cog, i, SimpleNamespace(value="ruolo", name="Un ruolo"), None, None, None, None)
    assert "Scegli il ruolo" in i.followup.messaggi[0][0]


# BKP-020, BKP-023
async def test_modello_si_pubblica_e_si_usa_senza_dati_personali(ambiente):
    _db, repo = ambiente
    copia = await repo.salva_struttura(
        GUILD, "base", 1, {"versione": 1, "ruoli": [{"nome": "r", "permessi": 0}], "ban": [{"user_id": 7}]}
    )
    cog = BackupCog(bot=None)
    i = _interazione(owner=True)
    await cog.modello.callback(cog, i, SimpleNamespace(value="pubblica", name="p"), copia, None)
    codice = (await repo.lista_strutture(GUILD))[0].codice_modello
    assert codice in i.response.messaggi[0][0]

    i = _interazione(owner=True)
    await cog.modello.callback(cog, i, SimpleNamespace(value="usa", name="u"), None, codice)
    view = i.followup.messaggi[0][1]["view"]
    assert "ban" not in view.dati and [o.value for o in view.menu.options] == ["ruoli"]

    i = _interazione(owner=True)
    await cog.modello.callback(cog, i, SimpleNamespace(value="ritira", name="r"), copia, None)
    assert await repo.leggi_modello(codice) is None


async def test_chat_e_struttura_non_si_scambiano(ambiente):
    _db, repo = ambiente
    chat = await repo.salva_struttura(GUILD, "chat", 1, {"versione": 1, "tipo": "chat", "messaggi": []})
    copia = await repo.salva_struttura(GUILD, "copia", 1, {"versione": 1, "ruoli": []})
    assert [c.chat for c in await repo.lista_strutture(GUILD)] == [False, True]
    assert await repo.pubblica_modello(GUILD, chat) is None  # una chat non diventa un modello
    cog = BackupCog(bot=None)
    i = _interazione(owner=True)
    await cog.carica.callback(cog, i, chat)
    assert "chat carica" in i.response.messaggi[0][0]
    i = _interazione(owner=True)
    i.channel = SimpleNamespace()
    await cog.chat_carica.callback(cog, i, copia, None)
    assert "non trovata" in i.response.messaggi[0][0]


async def test_file_importato_non_assegna_ruoli_ai_membri(ambiente):
    """L'esportazione non contiene i membri: un file che li ha non può dare ruoli a ID scelti da altri."""
    import json

    cog = BackupCog(bot=None)
    i = _interazione(owner=True)
    contenuto = json.dumps({
        "versione": 1, "ruoli": [{"nome": "Admin", "permessi": 8}],
        "membri": [{"user_id": 666, "nick": None, "ruoli": ["Admin"]}],
    }).encode()

    class _File:
        size = len(contenuto)
        filename = "modello.json"

        async def read(self):
            return contenuto

    await cog.importa.callback(cog, i, _File())
    view = i.followup.messaggi[0][1]["view"]
    assert "membri" not in view.dati
    assert "membri" not in [o.value for o in view.menu.options]


def test_tetto_e_il_ruolo_piu_alto_di_chi_carica_salvo_l_owner():
    """Al livello «admin_tutto» l'admin carica, ma non sopra il suo ruolo più alto."""
    alto = SimpleNamespace(name="Mod")
    i = _interazione(owner=False)
    i.user.top_role = alto
    i.guild.default_role = SimpleNamespace(name="@everyone")
    assert backup_module.tetto_di(i) is alto
    del i.user.top_role
    assert backup_module.tetto_di(i) is i.guild.default_role
    assert backup_module.tetto_di(_interazione(owner=True)) is None


async def test_stato_mostra_ora_ed_esito_dell_aggiornamento_automatico(ambiente):
    from core.repositories.backup_repo import BackupRepository

    database, _repo = ambiente
    repo_backup = BackupRepository(pool_provider=lambda: database.pool)
    backup_module.backup_repo, originale = repo_backup, backup_module.backup_repo
    try:
        await repo_backup.define_backup(GUILD, GUILD + 1)
        cog = BackupCog(bot=None)
        i = _interazione(admin=True)
        await cog.stato.callback(cog, i)
        assert "non ancora eseguito" in i.response.messaggi[0][0]

        await repo_backup.segna_allineamento(GUILD, "Allineato.")
        i = _interazione(admin=True)
        await cog.stato.callback(cog, i)
        assert "Allineato." in i.response.messaggi[0][0]
    finally:
        backup_module.backup_repo = originale
        await database.pool.execute("DELETE FROM backup_pairs WHERE main_guild_id = $1", GUILD)


async def test_info_mostra_i_conteggi_senza_caricare(ambiente):
    """BKP-006: `/admin-backup info` dice cosa c'è nella copia e non tocca il server."""
    _db, repo = ambiente
    cog = BackupCog(bot=None)
    dati = {"versione": 1, "ruoli": [{"nome": "r", "permessi": 0}] * 3, "canali": [{"nome": "c"}], "ban": [{"user_id": 7}]}
    copia = await repo.salva_struttura(GUILD, "prima", 1, dati)
    i = _interazione(owner=True)
    await cog.lista.callback(cog, i, copia)
    embed = i.response.messaggi[0][1]["embed"]
    assert "**ruoli**: 3" in embed.description and "**ban**: 1" in embed.description
    assert "thread" not in embed.description
    altra = _interazione(owner=True)
    await cog.lista.callback(cog, altra, copia + 999)
    assert "non trovata" in altra.response.messaggi[0][0].lower()


async def test_elimina_chiede_conferma_e_tutte_toglie_ogni_copia(ambiente):
    """BKP-007: una copia o tutte, solo dopo il bottone; chi non l'ha chiesto non conferma."""
    _db, repo = ambiente
    cog = BackupCog(bot=None)
    for n in ("a", "b", "c"):
        await repo.salva_struttura(GUILD, n, 1, {"versione": 1})
    copie = await repo.lista_strutture(GUILD)
    i = _interazione(owner=True)
    await cog.elimina.callback(cog, i, copie[0].id, False)
    vista = i.response.messaggi[0][1]["view"]
    assert len(await repo.lista_strutture(GUILD)) == 3  # niente senza conferma
    estraneo = _interazione(owner=True)
    estraneo.user.id = 99
    assert not await vista.interaction_check(estraneo)
    await vista.conferma.callback(_interazione(owner=True))
    assert len(await repo.lista_strutture(GUILD)) == 2
    i = _interazione(owner=True)
    await cog.elimina.callback(cog, i, None, True)
    await i.response.messaggi[0][1]["view"].conferma.callback(_interazione(owner=True))
    assert await repo.lista_strutture(GUILD) == []
    errore = _interazione(owner=True)
    await cog.elimina.callback(cog, errore, None, False)
    assert "view" not in errore.response.messaggi[0][1]


async def test_modello_pronto_elenco_e_scheda_senza_dati_personali(ambiente):
    """BKP-020/021/022: l'elenco ha i pronti e i miei codici; la scheda e «usa» accettano il nome."""
    _db, repo = ambiente
    cog = BackupCog(bot=None)
    i = _interazione(owner=True)
    await cog.modello.callback(cog, i, SimpleNamespace(value="elenco", name="e"), None, None)
    assert "Comunità" in i.response.messaggi[0][1]["embed"].description
    i = _interazione(owner=True)
    await cog.modello.callback(cog, i, SimpleNamespace(value="scheda", name="s"), None, "gioco")
    campo = i.followup.messaggi[0][1]["embed"].fields[0]
    assert "canali: 5" in campo.value and "ruoli: 2" in campo.value
    i = _interazione(owner=True)
    await cog.modello.callback(cog, i, SimpleNamespace(value="usa", name="u"), None, "Studio")
    assert [o.value for o in i.followup.messaggi[0][1]["view"].menu.options] == ["ruoli", "canali"]


async def test_modello_di_discord_da_link_e_codice_sbagliato(ambiente):
    """BKP-020: un link discord.new si legge con fetch_template; un indirizzo estraneo non parte."""
    from tests.test_backup_modelli import _modello_discord

    chiamate = []

    class _Bot:
        async def fetch_template(self, codice):
            chiamate.append(codice)
            return _modello_discord()

    cog = BackupCog(bot=_Bot())
    i = _interazione(owner=True)
    await cog.modello.callback(cog, i, SimpleNamespace(value="usa", name="u"), None, "https://discord.new/abcDEF1234")
    assert chiamate == ["abcDEF1234"]
    assert {o.value for o in i.followup.messaggi[0][1]["view"].menu.options} == {"impostazioni", "ruoli", "canali"}
    i = _interazione(owner=True)
    await cog.modello.callback(cog, i, SimpleNamespace(value="usa", name="u"), None, "https://evil.example/abcDEF1234")
    assert chiamate == ["abcDEF1234"] and "view" not in i.followup.messaggi[0][1]
