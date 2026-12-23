-- Le copie di ogni server nel forum del server dell'owner (D234): quale post, l'ultima copia, e se il post va tolto con i dati.
CREATE TABLE IF NOT EXISTS copie_server (
    guild_id    BIGINT PRIMARY KEY,
    thread_id   BIGINT      NOT NULL,
    ultima_il   TIMESTAMPTZ,
    da_togliere BOOLEAN     NOT NULL DEFAULT false
);
