-- Clip di iYokai Desktop (CL2, #108, D159): il file sta nel canale «archivio clip» del server del bot; qui restano solo gli ID.
-- `codice` è quello di /clip/<codice>. Le condivisioni sono i messaggi fatti nei server; le segnalazioni «qualità troppo bassa»
-- contano una persona una volta sola. I connettori social tengono il token CIFRATO (core/oauth_crypto.py).
CREATE TABLE IF NOT EXISTS clip (
    id            BIGSERIAL PRIMARY KEY,
    codice        TEXT   NOT NULL UNIQUE,
    user_id       BIGINT NOT NULL,
    titolo        TEXT   NOT NULL,
    gioco         TEXT   NOT NULL DEFAULT '',
    durata_s      INTEGER NOT NULL DEFAULT 0,
    dimensione    BIGINT NOT NULL,
    tipo          TEXT   NOT NULL CHECK (tipo IN ('mp4', 'webm')),
    channel_id    BIGINT NOT NULL,
    message_id    BIGINT NOT NULL,
    attachment_id BIGINT NOT NULL,
    filename      TEXT   NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS clip_utente ON clip (user_id, created_at DESC);

CREATE TABLE IF NOT EXISTS clip_condivisioni (
    id         BIGSERIAL PRIMARY KEY,
    clip_id    BIGINT NOT NULL REFERENCES clip (id) ON DELETE CASCADE,
    guild_id   BIGINT NOT NULL,
    channel_id BIGINT NOT NULL,
    message_id BIGINT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS clip_condivisioni_clip ON clip_condivisioni (clip_id);

CREATE TABLE IF NOT EXISTS clip_segnalazioni (
    clip_id    BIGINT NOT NULL REFERENCES clip (id) ON DELETE CASCADE,
    user_id    BIGINT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (clip_id, user_id)
);

CREATE TABLE IF NOT EXISTS clip_connettori (
    user_id       BIGINT NOT NULL,
    piattaforma   TEXT   NOT NULL,
    token_cifrato TEXT   NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, piattaforma)
);
