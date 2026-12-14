-- TR1 (#179, D197): chi esce da un torneo con l'AC perché non ha accettato l'anticheat entro 10 minuti dall'inizio, con la sua squadra.
-- Non è un ban (D164, D190): vale solo per quel torneo. `squadra_di` è chi ha causato l'uscita quando la persona è fuori «per la squadra».
CREATE TABLE IF NOT EXISTS tornei_esclusi (
    torneo_id  BIGINT NOT NULL REFERENCES tornei (id) ON DELETE CASCADE,
    user_id    BIGINT NOT NULL,
    motivo     TEXT   NOT NULL DEFAULT 'rifiuto_ac',
    squadra_di BIGINT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (torneo_id, user_id)
);
CREATE INDEX IF NOT EXISTS tornei_esclusi_utente ON tornei_esclusi (user_id);
