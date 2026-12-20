"""
tests/test_data_registry_lore_server.py
=======================================
I mostri e le storie fatti con la lore di un server (tema che finisce con «#<server>») vanno via quando il server
esce; la libreria comune e quella di un altro server restano. Le stanze seguono la loro storia.
Funzioni coperte: SPEC privacy (registro dei dati), D209
"""

from core.data_registry import tabella

SERVER = 12


async def test_la_libreria_della_lore_va_via_con_il_server(clean_db, db_pool):
    async with db_pool.acquire() as conn:
        for tema in ("bosco:it", f"bosco:it#{SERVER}", "bosco:it#112", f"bosco:it#{SERVER}0"):
            await conn.execute("INSERT INTO ai_mostri (tema, nome) VALUES ($1, 'kappa')", tema)
            storia = await conn.fetchval("INSERT INTO ai_storie (tema, titolo) VALUES ($1, 'grotta') RETURNING id", tema)
            await conn.execute("INSERT INTO ai_storie_nodi (storia_id, nodo, testo) VALUES ($1, 'inizio', 'buio')", storia)

        for nome in ("ai_mostri", "ai_storie"):
            await conn.execute(tabella(nome).sql_cancella_server(), SERVER)
        assert tabella("ai_storie_nodi").sql_cancella_server() is None  # vanno via con la storia

        attesi = ["bosco:it", "bosco:it#112", f"bosco:it#{SERVER}0"]
        assert sorted(r["tema"] for r in await conn.fetch("SELECT tema FROM ai_mostri")) == attesi
        assert sorted(r["tema"] for r in await conn.fetch("SELECT tema FROM ai_storie")) == attesi
        assert await conn.fetchval("SELECT count(*) FROM ai_storie_nodi") == 3
