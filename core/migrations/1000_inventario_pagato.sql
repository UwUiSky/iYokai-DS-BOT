-- #174 (EC1, voce 1): prezzo davvero pagato del pezzo, per la rivendita (offerta lampo + rivendita non crea monete).
-- NULL = pezzo di prima della correzione o senza prezzo noto: vale il minimo tra prezzo di oggi e prezzo pieno.
ALTER TABLE economia_inventario ADD COLUMN IF NOT EXISTS pagato_min INTEGER;
