-- TR1 (#179, D201): chi ha ammesso a mano un ritardatario in un torneo con l'AC (dopo il giro T-10) e quando.
-- Una riga per persona e torneo: il giro T-10 salta chi è qui. Lo storico resta con il torneo.
CREATE TABLE IF NOT EXISTS tornei_ammissioni (
    torneo_id  BIGINT NOT NULL REFERENCES tornei (id) ON DELETE CASCADE,
    user_id    BIGINT NOT NULL,
    staff_id   BIGINT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (torneo_id, user_id)
);
CREATE INDEX IF NOT EXISTS tornei_ammissioni_utente ON tornei_ammissioni (user_id);
