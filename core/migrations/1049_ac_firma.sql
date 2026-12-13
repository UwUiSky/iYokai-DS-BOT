-- iYokai AC (#179, D164): nonce monouso a tempo per il rapporto firmato, e chiave pubblica del PC (fiducia al primo uso).
-- Del nonce si tiene solo l'impronta SHA-256. La chiave è pubblica: serve a riconoscere lo stesso PC.
CREATE TABLE IF NOT EXISTS ac_nonce (
    impronta   TEXT PRIMARY KEY CHECK (impronta ~ '^[0-9a-f]{64}$'),
    user_id    BIGINT NOT NULL,
    scade_il   TIMESTAMPTZ NOT NULL,
    usato_il   TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ac_nonce_user_idx ON ac_nonce (user_id, created_at);

CREATE TABLE IF NOT EXISTS ac_chiavi_pc (
    id         BIGSERIAL PRIMARY KEY,
    user_id    BIGINT NOT NULL,
    chiave     TEXT NOT NULL UNIQUE CHECK (chiave ~ '^[0-9a-f]{128}$'),
    tpm        BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    ultimo_uso TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ac_chiavi_pc_user_idx ON ac_chiavi_pc (user_id);
