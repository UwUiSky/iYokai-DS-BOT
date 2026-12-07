-- #175 voce 2: l'annuncio del mercato porta il prezzo pagato (come economia_inventario.pagato_min, migrazione 1000).
ALTER TABLE economia_mercato ADD COLUMN IF NOT EXISTS pagato_min BIGINT;
