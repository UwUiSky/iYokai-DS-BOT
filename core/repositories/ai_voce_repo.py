"""
core/repositories/ai_voce_repo.py
=================================
Scelte della voce di Yokai per server (accesa, tono, canali dei saluti) il testo dietro ogni vocale e le sue traduzioni per lingua.
Funzioni coperte: SPEC §14.19, §25.102, §25.103, §25.105 (AI-R-109, AI-R-110, AI-R-112)
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import asyncpg

from core.voce_eventi_logic import EVENTI
from core.voice_profile import tono_valido


@dataclass(frozen=True)
class ConfigVoce:
    guild_id: int
    attiva: bool = False
    tono: str = "scherzosa"
    canali_saluti: tuple[int, ...] = ()
    eventi: tuple[str, ...] = ()
    canale_buongiorno: int | None = None
    ora_buongiorno: int | None = None
    buongiorno_ultimo: date | None = None

    def evento_acceso(self, evento: str) -> bool:
        """Un evento parla solo con la voce accesa nel server e il suo interruttore acceso."""
        return self.attiva and evento in self.eventi


@dataclass(frozen=True)
class Vocale:
    message_id: int
    guild_id: int | None
    channel_id: int
    testo: str
    lingua: str


MAX_TRADUZIONE = 2000
_CAMPI = {"attiva", "tono", "canali_saluti", "canale_buongiorno", "ora_buongiorno", "buongiorno_ultimo"}


class AiVoceRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self) -> asyncpg.Pool:
        return self._pool_provider()

    async def config(self, guild_id: int) -> ConfigVoce:
        r = await self._pool.fetchrow("SELECT * FROM ai_voce_config WHERE guild_id = $1", guild_id)
        if r is None:
            return ConfigVoce(guild_id=guild_id)
        return ConfigVoce(guild_id, r["attiva"], r["tono"], tuple(r["canali_saluti"]), tuple(r["eventi"]),
                          r["canale_buongiorno"], r["ora_buongiorno"], r["buongiorno_ultimo"])

    async def imposta_evento(self, guild_id: int, evento: str, acceso: bool) -> ConfigVoce:
        """Accende o spegne un evento (un solo punto per comandi e pannello); l'aggiornamento è unico, senza leggere prima."""
        if evento not in EVENTI:
            raise ValueError(evento)  # errore di programmazione, mai mostrato agli utenti
        if acceso:
            await self._pool.execute(
                "INSERT INTO ai_voce_config (guild_id, eventi) VALUES ($1, ARRAY[$2]::text[]) ON CONFLICT (guild_id) DO UPDATE SET "
                "eventi = CASE WHEN $2 = ANY(ai_voce_config.eventi) THEN ai_voce_config.eventi ELSE array_append(ai_voce_config.eventi, $2) END, "
                "aggiornato_il = now()", guild_id, evento)
        else:
            await self._pool.execute(
                "UPDATE ai_voce_config SET eventi = array_remove(eventi, $2), aggiornato_il = now() WHERE guild_id = $1", guild_id, evento)
        return await self.config(guild_id)

    async def buongiorno_da_dire(self, ora_utc: int, oggi: date) -> list[ConfigVoce]:
        """I server col buongiorno acceso, canale scelto, in questa ora UTC e non ancora detto oggi."""
        righe = await self._pool.fetch(
            "SELECT guild_id FROM ai_voce_config WHERE attiva AND 'buongiorno' = ANY(eventi) AND canale_buongiorno IS NOT NULL "
            "AND ora_buongiorno IS NOT NULL AND ora_buongiorno = $1 AND (buongiorno_ultimo IS NULL OR buongiorno_ultimo < $2)", ora_utc, oggi)
        return [await self.config(r["guild_id"]) for r in righe]

    async def segna_buongiorno(self, guild_id: int, oggi: date) -> bool:
        """True solo la prima volta del giorno (vale una volta sola anche con due giri insieme)."""
        r = await self._pool.execute(
            "UPDATE ai_voce_config SET buongiorno_ultimo = $2 WHERE guild_id = $1 AND (buongiorno_ultimo IS NULL OR buongiorno_ultimo < $2)", guild_id, oggi)
        return r.endswith("1")

    async def imposta(self, guild_id: int, **campi) -> ConfigVoce:
        """Il solo punto che cambia le scelte della voce (comandi e pannello)."""
        if not campi or set(campi) - _CAMPI:
            raise ValueError(f"Campi della voce non validi: {sorted(set(campi) - _CAMPI)}")
        if "tono" in campi and campi["tono"] != tono_valido(campi["tono"]):
            raise ValueError("Tono non valido.")
        nomi = list(campi)
        valori = [list(v) if k == "canali_saluti" else v for k, v in campi.items()]
        await self._pool.execute(
            f"INSERT INTO ai_voce_config (guild_id, {', '.join(nomi)}) VALUES ($1, {', '.join(f'${i + 2}' for i in range(len(nomi)))}) "
            f"ON CONFLICT (guild_id) DO UPDATE SET {', '.join(f'{n} = EXCLUDED.{n}' for n in nomi)}, aggiornato_il = now()",
            guild_id, *valori,
        )
        return await self.config(guild_id)

    async def salva_vocale(self, message_id: int, guild_id: int | None, channel_id: int, testo: str, lingua: str) -> None:
        await self._pool.execute(
            "INSERT INTO ai_vocali (message_id, guild_id, channel_id, testo, lingua) VALUES ($1, $2, $3, $4, $5) "
            "ON CONFLICT (message_id) DO UPDATE SET testo = EXCLUDED.testo, lingua = EXCLUDED.lingua",
            message_id, guild_id, channel_id, testo[:1000], lingua,
        )

    async def vocale(self, message_id: int) -> Vocale | None:
        r = await self._pool.fetchrow("SELECT * FROM ai_vocali WHERE message_id = $1", message_id)
        return None if r is None else Vocale(r["message_id"], r["guild_id"], r["channel_id"], r["testo"], r["lingua"])

    async def traduzione(self, message_id: int, lingua: str) -> str | None:
        return await self._pool.fetchval("SELECT testo FROM ai_voce_traduzioni WHERE message_id = $1 AND lingua = $2", message_id, lingua)

    async def salva_traduzione(self, message_id: int, lingua: str, guild_id: int | None, testo: str) -> None:
        """Una per vocale e lingua; il testo si taglia a 2000. Se il vocale non c'è più (scaduto) non salva niente."""
        await self._pool.execute(
            "INSERT INTO ai_voce_traduzioni (message_id, lingua, guild_id, testo) "
            "SELECT $1, $2, $3, $4 WHERE EXISTS (SELECT 1 FROM ai_vocali WHERE message_id = $1) "
            "ON CONFLICT (message_id, lingua) DO NOTHING",
            message_id, lingua[:10], guild_id, testo[:MAX_TRADUZIONE],
        )


def _get_pool() -> asyncpg.Pool:
    from core.database import db

    return db.pool


ai_voce_repo = AiVoceRepository(pool_provider=_get_pool)
