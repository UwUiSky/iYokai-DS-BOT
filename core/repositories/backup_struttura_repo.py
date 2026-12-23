"""
core/repositories/backup_struttura_repo.py
==========================================
Copie datate della struttura e chat salvate (al massimo 10 per server), modelli con codice,
stato dei caricamenti con annullo e registro di chi usa il backup (365 giorni).
Funzioni coperte: SPEC §11.15, §11.16, M 12.17, NF-39, BKP-009, BKP-010, BKP-019
"""

from __future__ import annotations

import json
import secrets
from dataclasses import dataclass
from datetime import datetime

MAX_COPIE_PER_SERVER = 10  # predefinito; il tetto vero dipende dal livello del server (core/comandi/piani.py, CFG-040)


async def _massimo(guild_id: int) -> int:
    from core import piani

    return await piani.limite_server_sicuro(guild_id, "backup_copie")
# Un caricamento senza notizie da tanto è morto con il bot: non blocca il prossimo.
MINUTI_CARICAMENTO_MORTO = 30
GIORNI_CESTINO = 7  # una copia cancellata si può ancora recuperare per questi giorni
GIORNI_PROTETTE = 14  # dopo un attacco le copie di prima non si sovrascrivono per questi giorni
GIORNI_STESSO_ATTACCO = 3  # un attacco che continua non protegge le copie già rovinate
COPIE_PROTETTE = 2  # le ultime due: la più recente può essere stata fatta ad attacco già iniziato
MINIMO_PER_DANNO = 6  # sotto questi canali e ruoli una differenza grande è normale
MASSIMO_CESTINO = 50  # per server: creare e cancellare a ripetizione non deve riempire il database


@dataclass(frozen=True)
class CopiaStruttura:
    id: int
    nome: str
    creato_il: datetime
    codice_modello: str | None
    chat: bool = False
    automatica: bool = False


@dataclass(frozen=True)
class StatoCaricamento:
    id: int
    fonte: str
    stato: str
    passo: str
    fatti: int
    totale: int
    annulla: bool
    creato_il: datetime


def _quante_parti(dati: dict) -> int:
    return sum(len(dati.get(parte) or ()) for parte in ("ruoli", "categorie", "canali"))


def ha_perso_molto(prima: dict, adesso: dict) -> bool:
    """Il server ha perso più di metà di ruoli e canali tra una copia e l'altra: può essere un attacco non riconosciuto."""
    quante = _quante_parti(prima)
    return quante >= MINIMO_PER_DANNO and _quante_parti(adesso) * 2 < quante


class BackupStrutturaRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self):
        return self._pool_provider()

    # copie ------------------------------------------------------------
    async def salva_struttura(self, guild_id: int, nome: str, created_by: int, dati: dict) -> int | None:
        """Id della copia nuova, o None se il server ha già 10 copie."""
        massimo = await _massimo(guild_id)
        async with self._pool.acquire() as conn, conn.transaction():
            await conn.execute("SELECT pg_advisory_xact_lock(hashtext('backup_strutture'), $1::int)", guild_id % (1 << 31))
            quante = await conn.fetchval("SELECT count(*) FROM backup_strutture WHERE guild_id = $1 AND eliminata_il IS NULL", guild_id)
            if quante >= massimo:
                return None
            return await conn.fetchval(
                "INSERT INTO backup_strutture (guild_id, nome, created_by, dati) VALUES ($1, $2, $3, $4::jsonb) RETURNING id",
                guild_id, nome[:50], created_by, json.dumps(dati, ensure_ascii=False),
            )

    async def salva_automatica(self, guild_id: int, nome: str, dati: dict, tieni: int) -> int | None:
        """
        BKP-008: una copia automatica; le automatiche più vecchie oltre `tieni` si sovrascrivono.
        Mai una copia fatta a mano si tocca: se il server è pieno di quelle, None. Se dall'ultima copia c'è stato un
        attacco, le copie di prima si proteggono: quelle nuove, del server devastato, non le cancellano.
        """
        dati = {**dati, "automatica": True}
        massimo = await _massimo(guild_id)
        async with self._pool.acquire() as conn, conn.transaction():
            await conn.execute("SELECT pg_advisory_xact_lock(hashtext('backup_strutture'), $1::int)", guild_id % (1 << 31))
            await self._proteggi_se_attaccato(conn, guild_id, dati)
            fisse = await conn.fetchval(  # quelle che la rotazione non tocca: fatte a mano o protette
                "SELECT count(*) FROM backup_strutture WHERE guild_id = $1 AND eliminata_il IS NULL "
                "AND ((dati->>'automatica' = 'true') IS NOT TRUE OR protetta_fino > now())", guild_id,
            )
            if fisse >= massimo:
                return None
            await conn.execute(
                "DELETE FROM backup_strutture WHERE id IN (SELECT id FROM backup_strutture "
                "WHERE guild_id = $1 AND eliminata_il IS NULL AND dati->>'automatica' = 'true' "
                "AND (protetta_fino > now()) IS NOT TRUE ORDER BY creato_il DESC, id DESC OFFSET $2)",
                guild_id, max(0, min(tieni, massimo - fisse) - 1),
            )
            return await conn.fetchval(
                "INSERT INTO backup_strutture (guild_id, nome, created_by, dati) VALUES ($1, $2, 0, $3::jsonb) RETURNING id",
                guild_id, nome[:50], json.dumps(dati, ensure_ascii=False),
            )

    async def _proteggi_se_attaccato(self, conn, guild_id: int, adesso: dict) -> None:
        """Dopo un caso dell'anti-nuke, o una perdita improvvisa di ruoli e canali, blocca le ultime copie automatiche."""
        ultima = await conn.fetchrow(
            "SELECT creato_il, dati FROM backup_strutture WHERE guild_id = $1 AND eliminata_il IS NULL "
            "AND dati->>'automatica' = 'true' ORDER BY creato_il DESC, id DESC LIMIT 1",
            guild_id,
        )
        gia_protette = await conn.fetchval(
            "SELECT EXISTS (SELECT 1 FROM backup_strutture WHERE guild_id = $1 AND eliminata_il IS NULL "
            "AND protetta_fino > now() + make_interval(days => $2))", guild_id, GIORNI_PROTETTE - GIORNI_STESSO_ATTACCO,
        )
        if ultima is None or gia_protette:
            return
        attaccato = await conn.fetchval(
            "SELECT EXISTS (SELECT 1 FROM nuke_cases WHERE guild_id = $1 AND created_at >= $2)", guild_id, ultima["creato_il"]
        )
        if not attaccato and not ha_perso_molto(json.loads(ultima["dati"]), adesso):
            return
        await conn.execute(
            "UPDATE backup_strutture SET protetta_fino = now() + make_interval(days => $2) WHERE (protetta_fino > now()) IS NOT TRUE AND id IN ("
            "SELECT id FROM backup_strutture WHERE guild_id = $1 AND eliminata_il IS NULL AND dati->>'automatica' = 'true' "
            "ORDER BY creato_il DESC, id DESC LIMIT $3)",
            guild_id, GIORNI_PROTETTE, COPIE_PROTETTE,
        )

    async def lista_strutture(self, guild_id: int) -> list[CopiaStruttura]:
        righe = await self._pool.fetch(
            "SELECT id, nome, creato_il, codice_modello, (dati->>'tipo' = 'chat') IS TRUE AS chat, (dati->>'automatica' = 'true') IS TRUE AS automatica FROM backup_strutture "
            "WHERE guild_id = $1 AND eliminata_il IS NULL ORDER BY creato_il DESC LIMIT $2",
            guild_id, max(MAX_COPIE_PER_SERVER, await _massimo(guild_id)),
        )
        return [CopiaStruttura(**dict(r)) for r in righe]

    async def ultima_automatica(self, guild_id: int) -> tuple[int, datetime, dict] | None:
        """
        SIC-016: la copia automatica da riprendere dopo un attacco (mai una fatta a mano): (id, data, dati) o None.
        Se ce ne sono di protette è la più recente di quelle: le copie dopo sono del server già devastato.
        """
        riga = await self._pool.fetchrow(
            "SELECT id, creato_il, dati FROM backup_strutture WHERE guild_id = $1 AND eliminata_il IS NULL "
            "AND dati->>'automatica' = 'true' ORDER BY (protetta_fino > now()) IS TRUE DESC, creato_il DESC, id DESC LIMIT 1",
            guild_id,
        )
        return None if riga is None else (riga["id"], riga["creato_il"], json.loads(riga["dati"]))

    async def leggi_struttura(self, guild_id: int, copia_id: int) -> dict | None:
        dati = await self._pool.fetchval(
            "SELECT dati FROM backup_strutture WHERE guild_id = $1 AND id = $2 AND eliminata_il IS NULL", guild_id, copia_id
        )
        return json.loads(dati) if dati is not None else None

    async def elimina_struttura(self, guild_id: int, copia_id: int) -> bool:
        """Mette la copia nel cestino per GIORNI_CESTINO giorni."""
        esito = await self._pool.execute(
            "UPDATE backup_strutture SET eliminata_il = now() WHERE guild_id = $1 AND id = $2 AND eliminata_il IS NULL",
            guild_id, copia_id,
        )
        await self._sfoltisci_cestino(guild_id)
        return esito.endswith(" 1")

    async def elimina_tutte(self, guild_id: int) -> int:
        """BKP-007: mette nel cestino tutte le copie del server; quante."""
        esito = await self._pool.execute(
            "UPDATE backup_strutture SET eliminata_il = now() WHERE guild_id = $1 AND eliminata_il IS NULL", guild_id
        )
        await self._sfoltisci_cestino(guild_id)
        return int(esito.rsplit(" ", 1)[-1])

    async def _sfoltisci_cestino(self, guild_id: int) -> None:
        await self._pool.execute(
            "DELETE FROM backup_strutture WHERE id IN (SELECT id FROM backup_strutture WHERE guild_id = $1 "
            "AND eliminata_il IS NOT NULL ORDER BY eliminata_il DESC, id DESC OFFSET $2)",
            guild_id, MASSIMO_CESTINO,
        )

    async def recupera(self, guild_id: int) -> int:
        """Riporta le copie cancellate da meno di GIORNI_CESTINO giorni; quante."""
        esito = await self._pool.execute(
            "UPDATE backup_strutture SET eliminata_il = NULL "
            "WHERE guild_id = $1 AND eliminata_il > now() - make_interval(days => $2)",
            guild_id, GIORNI_CESTINO,
        )
        return int(esito.rsplit(" ", 1)[-1])

    async def purga_cestino(self) -> int:
        """Toglie per sempre le copie rimaste nel cestino oltre il tempo."""
        esito = await self._pool.execute(
            "DELETE FROM backup_strutture WHERE eliminata_il <= now() - make_interval(days => $1)", GIORNI_CESTINO
        )
        return int(esito.rsplit(" ", 1)[-1])

    async def leggi_con_data(self, guild_id: int, copia_id: int) -> tuple[str, datetime, dict] | None:
        """BKP-006: nome, data e dati di una copia."""
        riga = await self._pool.fetchrow(
            "SELECT nome, creato_il, dati FROM backup_strutture WHERE guild_id = $1 AND id = $2 AND eliminata_il IS NULL",
            guild_id, copia_id
        )
        return (riga["nome"], riga["creato_il"], json.loads(riga["dati"])) if riga is not None else None

    # modelli (NF-39) --------------------------------------------------
    async def pubblica_modello(self, guild_id: int, copia_id: int) -> str | None:
        """Dà alla copia un codice condivisibile (lo stesso se lo ha già). None se non c'è o è una chat."""
        codice = secrets.token_urlsafe(9)
        return await self._pool.fetchval(
            "UPDATE backup_strutture SET codice_modello = COALESCE(codice_modello, $3) "
            "WHERE guild_id = $1 AND id = $2 AND eliminata_il IS NULL AND (dati->>'tipo') IS DISTINCT FROM 'chat' "
            "RETURNING codice_modello",
            guild_id, copia_id, codice,
        )

    async def ritira_modello(self, guild_id: int, copia_id: int) -> bool:
        esito = await self._pool.execute(
            "UPDATE backup_strutture SET codice_modello = NULL "
            "WHERE guild_id = $1 AND id = $2 AND codice_modello IS NOT NULL",
            guild_id, copia_id,
        )
        await self._pool.execute(
            "DELETE FROM backup_strutture WHERE id IN (SELECT id FROM backup_strutture WHERE guild_id = $1 "
            "AND eliminata_il IS NOT NULL ORDER BY eliminata_il DESC, id DESC OFFSET $2)",
            guild_id, MASSIMO_CESTINO,
        )
        return esito.endswith(" 1")

    async def leggi_modello(self, codice: str) -> tuple[str, dict] | None:
        riga = await self._pool.fetchrow(
            "SELECT nome, dati FROM backup_strutture WHERE codice_modello = $1 AND eliminata_il IS NULL", codice
        )
        return (riga["nome"], json.loads(riga["dati"])) if riga is not None else None

    # caricamenti (BKP-009/010) ----------------------------------------
    async def avvia_caricamento(self, guild_id: int, created_by: int, fonte: str, totale: int) -> int | None:
        """Id del caricamento, o None se ce n'è già uno in corso nel server."""
        async with self._pool.acquire() as conn, conn.transaction():
            await conn.execute(
                "UPDATE backup_caricamenti SET stato = 'fallito', aggiornato_il = now() "
                "WHERE guild_id = $1 AND stato = 'in_corso' "
                "AND aggiornato_il < now() - make_interval(mins => $2)",
                guild_id, MINUTI_CARICAMENTO_MORTO,
            )
            return await conn.fetchval(
                "INSERT INTO backup_caricamenti (guild_id, created_by, fonte, totale) VALUES ($1, $2, $3, $4) "
                "ON CONFLICT (guild_id) WHERE stato = 'in_corso' DO NOTHING RETURNING id",
                guild_id, created_by, fonte[:100], totale,
            )

    async def aggiorna_caricamento(self, caricamento_id: int, passo: str, fatti: int, totale: int) -> bool:
        """Salva il passo; restituisce True se qualcuno ha chiesto di annullare."""
        return bool(await self._pool.fetchval(
            "UPDATE backup_caricamenti SET passo = $2, fatti = $3, totale = $4, aggiornato_il = now() "
            "WHERE id = $1 RETURNING annulla",
            caricamento_id, passo, fatti, totale,
        ))

    async def chiudi_caricamento(self, caricamento_id: int, stato: str) -> None:
        await self._pool.execute(
            "UPDATE backup_caricamenti SET stato = $2, aggiornato_il = now() WHERE id = $1",
            caricamento_id, stato,
        )

    async def chiedi_annullo(self, guild_id: int) -> bool:
        esito = await self._pool.execute(
            "UPDATE backup_caricamenti SET annulla = true WHERE guild_id = $1 AND stato = 'in_corso'", guild_id
        )
        return esito.endswith(" 1")

    async def ultimo_caricamento(self, guild_id: int) -> StatoCaricamento | None:
        riga = await self._pool.fetchrow(
            "SELECT id, fonte, stato, passo, fatti, totale, annulla, creato_il FROM backup_caricamenti "
            "WHERE guild_id = $1 ORDER BY creato_il DESC LIMIT 1",
            guild_id,
        )
        return StatoCaricamento(**dict(riga)) if riga is not None else None

    # registro (BKP-019) -----------------------------------------------
    async def registra(self, guild_id: int, user_id: int, azione: str, dettaglio: str = "") -> None:
        await self._pool.execute(
            "INSERT INTO backup_registro (guild_id, user_id, azione, dettaglio) VALUES ($1, $2, $3, $4)",
            guild_id, user_id, azione[:40], dettaglio[:200],
        )

    async def leggi_registro(self, guild_id: int, limite: int = 20) -> list[dict]:
        righe = await self._pool.fetch(
            "SELECT user_id, azione, dettaglio, creato_il FROM backup_registro "
            "WHERE guild_id = $1 ORDER BY creato_il DESC LIMIT $2",
            guild_id, limite,
        )
        return [dict(r) for r in righe]


def _get_pool():
    from core.database import db

    return db.pool


backup_struttura_repo = BackupStrutturaRepository(pool_provider=_get_pool)
