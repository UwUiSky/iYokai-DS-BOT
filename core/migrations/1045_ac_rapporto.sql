-- iYokai AC ABI 2 (#179, D187-D190): il rapporto ripulito resta accanto al verdetto, per il punteggio di rischio e per lo staff.
-- Scade con il verdetto (90 giorni). Solo i campi noti: i campi sconosciuti sono stati scartati prima di salvare.
ALTER TABLE ac_verdetti ADD COLUMN IF NOT EXISTS rapporto JSONB;
ALTER TABLE ac_verdetti ADD COLUMN IF NOT EXISTS abi INTEGER CHECK (abi IS NULL OR abi BETWEEN 1 AND 2);
