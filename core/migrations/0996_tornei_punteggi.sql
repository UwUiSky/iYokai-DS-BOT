-- Punteggi e classifiche dei tornei (#108, D164): il formato del torneo, il turno del match, il risultato con la sua fonte e il suo
-- stato (ufficiale del gioco; dichiarato dal capitano con screenshot e confermato dall'avversario; contestato e deciso dai moderatori),
-- il messaggio Discord della classifica che si modifica a ogni risultato. Nessuna decisione automatica sulle persone.
ALTER TABLE tornei ADD COLUMN IF NOT EXISTS formato TEXT NOT NULL DEFAULT 'girone' CHECK (formato IN ('girone', 'eliminazione'));
ALTER TABLE tornei ADD COLUMN IF NOT EXISTS classifica_canale_id BIGINT;
ALTER TABLE tornei ADD COLUMN IF NOT EXISTS classifica_messaggio_id BIGINT;
ALTER TABLE tornei_match ADD COLUMN IF NOT EXISTS turno INTEGER NOT NULL DEFAULT 1;

CREATE TABLE IF NOT EXISTS tornei_risultati (
    match_id      BIGINT PRIMARY KEY REFERENCES tornei_match (id) ON DELETE CASCADE,
    fonte         TEXT   NOT NULL CHECK (fonte IN ('ufficiale', 'capitano', 'moderatori')),
    stato         TEXT   NOT NULL CHECK (stato IN ('in_attesa', 'confermato', 'contestato', 'deciso')),
    punteggi      JSONB  NOT NULL DEFAULT '{}'::jsonb,
    dichiarato_da BIGINT NOT NULL,
    screenshot    TEXT   NOT NULL DEFAULT '',
    confermato_da BIGINT,
    contestato_da BIGINT,
    motivo        TEXT   NOT NULL DEFAULT '',
    deciso_da     BIGINT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
