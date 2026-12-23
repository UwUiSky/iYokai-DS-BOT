-- Dopo un attacco le ultime copie automatiche non si sovrascrivono fino a questa data.
ALTER TABLE backup_strutture ADD COLUMN IF NOT EXISTS protetta_fino timestamptz;
