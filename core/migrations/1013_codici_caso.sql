-- D185 (#182): il codice di caso che prende il posto del nome di chi chiede la cancellazione dei dati nei messaggi salvati.
-- Il collegamento codice -> ID Discord lo legge solo il proprietario del bot (per le richieste delle autorità).
CREATE TABLE IF NOT EXISTS codici_caso (
    codice    TEXT        PRIMARY KEY,
    user_id   BIGINT      NOT NULL UNIQUE,
    creato_il TIMESTAMPTZ NOT NULL DEFAULT now()
);
