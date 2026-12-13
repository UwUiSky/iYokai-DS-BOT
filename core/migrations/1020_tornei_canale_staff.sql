-- 1020_tornei_canale_staff.sql
-- Canale dello staff del torneo: gli avvisi dell'anti-cheat vanno anche lì (AC3, D190). Vuoto = nessun canale.
ALTER TABLE tornei ADD COLUMN IF NOT EXISTS canale_staff_id BIGINT;
