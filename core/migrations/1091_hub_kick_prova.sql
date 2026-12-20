-- SC3-5 (#150, D207): il canale Kick dichiarato compare nell'hub solo dopo la prova (un codice breve nella descrizione del canale).
-- Le dichiarazioni già fatte restano ma NON sono provate: spariscono dalla sezione «iYokai» finché la persona non le prova.
ALTER TABLE hub_canali ADD COLUMN IF NOT EXISTS kick_provato BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE hub_canali ADD COLUMN IF NOT EXISTS kick_codice TEXT NOT NULL DEFAULT '';
ALTER TABLE hub_canali ADD COLUMN IF NOT EXISTS kick_codice_scade TIMESTAMPTZ;
