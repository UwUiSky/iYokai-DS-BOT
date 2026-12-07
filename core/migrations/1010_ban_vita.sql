-- D183 (#182): chi è bannato dalla rete iYokai resta segnato a vita. Solo ID Discord, numero del ban, data e motivo.
-- Non si cancella con la richiesta di cancellazione dei dati né con la scadenza delle copie.
CREATE TABLE IF NOT EXISTS ban_vita (
    user_id   BIGINT      PRIMARY KEY,
    numero    BIGSERIAL   NOT NULL UNIQUE,
    creato_il TIMESTAMPTZ NOT NULL DEFAULT now(),
    motivo    TEXT        NOT NULL CHECK (char_length(motivo) BETWEEN 1 AND 200)
);
