-- Copie dei dati di ogni server nel suo canale `database-server` (D234): dove si mandano e cosa si è mandato per ultimo.
CREATE TABLE IF NOT EXISTS copie_server (
    guild_id   BIGINT PRIMARY KEY,
    channel_id BIGINT      NOT NULL,
    impronta   TEXT        NOT NULL DEFAULT '',   -- SHA-256 dei dati dell'ultima copia: se non cambia niente non se ne manda un'altra
    ultima_il  TIMESTAMPTZ
);
