-- B9 (#150): le copie cancellate restano recuperabili 7 giorni (poi le toglie il giro di retention).
ALTER TABLE backup_strutture ADD COLUMN IF NOT EXISTS eliminata_il timestamptz;
