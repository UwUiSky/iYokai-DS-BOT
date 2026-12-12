-- D195 (#94): data di nascita dichiarata sul sito per usare il bot NSFW. Una riga per persona, che non la cambia piu.
-- La correzione e il blocco li fa solo lo staff e restano scritti in nsfw_eta_registro.
CREATE TABLE IF NOT EXISTS nsfw_eta (
    user_id        BIGINT      PRIMARY KEY,
    data_nascita   DATE,
    dichiarata_il  TIMESTAMPTZ,
    versione_testo TEXT,
    esito          TEXT        NOT NULL CHECK (esito IN ('maggiorenne', 'minorenne')),
    bloccato       BOOLEAN     NOT NULL DEFAULT FALSE,
    motivo         TEXT,
    aggiornato_il  TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (esito <> 'minorenne' OR bloccato)
);

CREATE TABLE IF NOT EXISTS nsfw_eta_registro (
    id        BIGSERIAL   PRIMARY KEY,
    user_id   BIGINT      NOT NULL,
    staff_id  BIGINT      NOT NULL,
    guild_id  BIGINT,
    azione    TEXT        NOT NULL CHECK (azione IN ('segnala_minorenne', 'sblocca', 'correggi')),
    motivo    TEXT        NOT NULL,
    creato_il TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_nsfw_eta_registro_utente ON nsfw_eta_registro (user_id);
