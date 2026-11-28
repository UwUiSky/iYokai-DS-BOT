-- Alias a prefisso (#167): i nomi brevi che un server dà ai comandi veri (`!p` = `/music play`).
-- Una riga per alias del server. `percorso` NULL = alias di base spento in questo server.
-- Nessun dato di persone: `creato_da` è chi l'ha impostato (staff).
CREATE TABLE IF NOT EXISTS alias_comandi (
    guild_id    BIGINT      NOT NULL,
    alias       TEXT        NOT NULL,
    percorso    TEXT,
    creato_da   BIGINT      NOT NULL DEFAULT 0,
    creato_il   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (guild_id, alias),
    CONSTRAINT alias_comandi_nome_check CHECK (char_length(alias) BETWEEN 1 AND 16),
    CONSTRAINT alias_comandi_percorso_check CHECK (percorso IS NULL OR char_length(percorso) BETWEEN 1 AND 100)
);
