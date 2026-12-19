-- D204 (#94): verifica dell'età con selfie, tramite un fornitore esterno. Del selfie non si tiene niente:
-- solo l'esito, l'età stimata (se il fornitore la dà), la data e il fornitore.
CREATE TABLE IF NOT EXISTS nsfw_eta_verifica (
    user_id       BIGINT PRIMARY KEY,
    esito         TEXT NOT NULL CHECK (esito IN ('maggiorenne', 'minorenne')),
    eta_stimata   SMALLINT,
    fornitore     TEXT NOT NULL,
    verificata_il TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Una sessione di verifica: monouso, legata alla persona, scade. Lo stato che torna nell'indirizzo si tiene solo come impronta.
CREATE TABLE IF NOT EXISTS nsfw_eta_sessioni (
    sessione_id TEXT PRIMARY KEY,
    fornitore   TEXT NOT NULL,
    user_id     BIGINT NOT NULL,
    riferimento TEXT NOT NULL,
    stato_hash  TEXT NOT NULL UNIQUE,
    creata_il   TIMESTAMPTZ NOT NULL DEFAULT now(),
    scade_il    TIMESTAMPTZ NOT NULL,
    usata       BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE INDEX IF NOT EXISTS nsfw_eta_sessioni_utente ON nsfw_eta_sessioni (user_id, creata_il DESC);
