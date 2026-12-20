"""
core/repositories/ac_tpm_repo.py
================================
Attivazione della AIK effimera della sessione (migrazione 1087, D205): la sfida di MakeCredential (impronta del segreto
monouso e scadenza) per torneo e persona, il consumo del segreto rimandato dal servizio e la AIK attivata della sessione
in corso. Valori come parametri.
Funzioni coperte: SPEC D.19 (#179, D205)
"""

from __future__ import annotations


class TpmRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self):
        return self._pool_provider()

    async def prepara(self, torneo_id: int, user_id: int, chiave: str, aik_nome: str, ek_sha256: str, segreto_sha256: str,
                      scade_secondi: int) -> None:
        """La sfida della sessione nuova: sostituisce la AIK di prima (attivata o no)."""
        await self._pool.execute(
            "INSERT INTO ac_tpm_attivazioni (torneo_id, user_id, chiave, aik_nome, ek_sha256, segreto_sha256, scade) "
            "VALUES ($1, $2, $3, $4, $5, $6, now() + make_interval(secs => $7)) "
            "ON CONFLICT (torneo_id, user_id) DO UPDATE SET chiave = EXCLUDED.chiave, aik_nome = EXCLUDED.aik_nome, "
            "ek_sha256 = EXCLUDED.ek_sha256, segreto_sha256 = EXCLUDED.segreto_sha256, scade = EXCLUDED.scade, attivata_il = NULL, "
            "created_at = now()", torneo_id, user_id, chiave, aik_nome, ek_sha256, segreto_sha256, scade_secondi)

    async def togli(self, torneo_id: int, user_id: int) -> None:
        """Sessione nuova senza TPM o senza AIK: la AIK di prima non vale più."""
        await self._pool.execute("DELETE FROM ac_tpm_attivazioni WHERE torneo_id = $1 AND user_id = $2", torneo_id, user_id)

    async def consuma(self, torneo_id: int, user_id: int, segreto_sha256: str) -> bool:
        """Il segreto giusto, non scaduto, una volta sola: la AIK diventa attivata. False altrimenti."""
        return await self._pool.fetchval(
            "UPDATE ac_tpm_attivazioni SET attivata_il = now(), segreto_sha256 = NULL "
            "WHERE torneo_id = $1 AND user_id = $2 AND segreto_sha256 = $3 AND attivata_il IS NULL AND scade > now() "
            "RETURNING TRUE", torneo_id, user_id, segreto_sha256) is True

    async def attivata(self, torneo_id: int, user_id: int, chiave: str):
        """La AIK attivata della sessione con questa chiave del torneo (`aik_nome`, `ek_sha256`), o None."""
        return await self._pool.fetchrow(
            "SELECT aik_nome, ek_sha256 FROM ac_tpm_attivazioni WHERE torneo_id = $1 AND user_id = $2 AND chiave = $3 "
            "AND attivata_il IS NOT NULL", torneo_id, user_id, chiave)

    async def stessa_ek(self, torneo_id: int, user_id: int, limite: int = 5):
        """Altre persone con la stessa EK attivata in un torneo aperto (`torneo_id`, `user_id`), le più recenti prima."""
        return await self._pool.fetch(
            "SELECT o.torneo_id, o.user_id FROM ac_tpm_attivazioni a "
            "JOIN ac_tpm_attivazioni o ON o.ek_sha256 = a.ek_sha256 AND o.user_id <> a.user_id AND o.attivata_il IS NOT NULL "
            "JOIN tornei t ON t.id = o.torneo_id AND t.stato = 'aperto' "
            "WHERE a.torneo_id = $1 AND a.user_id = $2 AND a.attivata_il IS NOT NULL ORDER BY o.attivata_il DESC LIMIT $3",
            torneo_id, user_id, limite)


def _get_pool():
    from core.database import db

    return db.pool


tpm_repo = TpmRepository(pool_provider=_get_pool)
