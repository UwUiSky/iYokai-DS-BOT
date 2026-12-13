-- VO2 (#142): la voce nella vita del server. Ogni evento ha il suo interruttore (spento di partenza); il «buongiorno»
-- programmato ha canale, ora (UTC) e il giorno dell'ultimo invio.
ALTER TABLE ai_voce_config
    ADD COLUMN IF NOT EXISTS eventi            TEXT[] NOT NULL DEFAULT '{}',
    ADD COLUMN IF NOT EXISTS canale_buongiorno BIGINT,
    ADD COLUMN IF NOT EXISTS ora_buongiorno    SMALLINT CHECK (ora_buongiorno BETWEEN 0 AND 23),
    ADD COLUMN IF NOT EXISTS buongiorno_ultimo DATE;
-- Chi aveva già dei canali per i saluti li tiene accesi.
UPDATE ai_voce_config SET eventi = ARRAY['saluti'] WHERE canali_saluti <> '{}' AND NOT ('saluti' = ANY(eventi));
