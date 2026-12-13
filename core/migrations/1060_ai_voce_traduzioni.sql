-- VO1 (#142): traduzione del testo di un vocale, salvata per lingua (un solo conto per lingua, poi si riusa).
-- Sparisce con il vocale (ON DELETE CASCADE) e con il server.
CREATE TABLE IF NOT EXISTS ai_voce_traduzioni (
    message_id BIGINT NOT NULL REFERENCES ai_vocali (message_id) ON DELETE CASCADE,
    lingua     TEXT NOT NULL CHECK (char_length(lingua) BETWEEN 2 AND 10),
    guild_id   BIGINT,
    testo      TEXT NOT NULL CHECK (char_length(testo) <= 2000),
    creato_il  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (message_id, lingua)
);
CREATE INDEX IF NOT EXISTS ai_voce_traduzioni_guild ON ai_voce_traduzioni (guild_id);
