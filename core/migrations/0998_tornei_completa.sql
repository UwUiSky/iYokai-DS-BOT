-- Tornei completi (#108, D167): lo spazio S3 del server che ospita (credenziali cifrate, mai riviste), gli oggetti caricati dai giocatori
-- (chiave, dimensione e impronte per la verifica vera), la regola del microfono, la finestra di revisione, l'orario previsto e le squadre.
ALTER TABLE tornei ADD COLUMN IF NOT EXISTS microfono TEXT NOT NULL DEFAULT 'facoltativo' CHECK (microfono IN ('richiesto', 'vietato', 'facoltativo'));
ALTER TABLE tornei ADD COLUMN IF NOT EXISTS revisione_giorni INTEGER NOT NULL DEFAULT 30 CHECK (revisione_giorni BETWEEN 1 AND 365);
ALTER TABLE tornei ADD COLUMN IF NOT EXISTS chiuso_il TIMESTAMPTZ;
ALTER TABLE tornei_match ADD COLUMN IF NOT EXISTS previsto_il TIMESTAMPTZ;
ALTER TABLE tornei_match_giocatori ADD COLUMN IF NOT EXISTS squadra SMALLINT CHECK (squadra IS NULL OR squadra BETWEEN 1 AND 16);

CREATE TABLE IF NOT EXISTS tornei_spazi (
    guild_id        BIGINT PRIMARY KEY,
    endpoint        TEXT   NOT NULL,
    regione         TEXT   NOT NULL,
    bucket          TEXT   NOT NULL,
    chiave_cifrata  TEXT   NOT NULL,   -- AES-GCM con OAUTH_ENCRYPTION_KEY, legata al server: mai in chiaro, mai rimandata
    segreto_cifrato TEXT   NOT NULL,
    vincola         BOOLEAN NOT NULL DEFAULT TRUE,  -- il servizio regge Content-Length e SHA-256 nella firma (visto dalla prova)
    provato_ok      BOOLEAN NOT NULL DEFAULT FALSE,
    provato_il      TIMESTAMPTZ,
    impostato_da    BIGINT NOT NULL,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS ac_oggetti (
    match_id   BIGINT NOT NULL REFERENCES tornei_match (id) ON DELETE CASCADE,
    user_id    BIGINT NOT NULL,
    numero     INTEGER NOT NULL CHECK (numero BETWEEN 0 AND 5000),
    torneo_id  BIGINT NOT NULL REFERENCES tornei (id) ON DELETE CASCADE,
    dove       TEXT   NOT NULL CHECK (dove IN ('s3', 'ripiego')),
    chiave     TEXT   NOT NULL,
    byte       BIGINT NOT NULL CHECK (byte > 0),
    sha256     TEXT   NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),   -- quella attesa (l'impronta di partita)
    stato      TEXT   NOT NULL DEFAULT 'firmato' CHECK (stato IN ('firmato', 'caricato', 'verificato')),
    sha_reale  TEXT   NOT NULL DEFAULT '',                           -- quella calcolata o letta dal servizio dopo il caricamento
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (match_id, user_id, numero)
);
CREATE INDEX IF NOT EXISTS ac_oggetti_torneo ON ac_oggetti (torneo_id);
UPDATE tornei SET chiuso_il = created_at WHERE stato = 'chiuso' AND chiuso_il IS NULL;
