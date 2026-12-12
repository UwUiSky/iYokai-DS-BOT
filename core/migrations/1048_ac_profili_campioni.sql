-- iYokai AC (#179, D190 §8): un profilo di scheda conta PERSONE diverse, non rapporti. Così una sola persona (o un client
-- modificato) che manda tanti rapporti «puliti» non può rendere «normale» il proprio BIOS modificato.
CREATE TABLE IF NOT EXISTS ac_profili_campioni (
    chiave   TEXT NOT NULL,
    variante TEXT NOT NULL,
    user_id  BIGINT NOT NULL,
    creato   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (chiave, variante, user_id),
    FOREIGN KEY (chiave, variante) REFERENCES ac_profili_scheda (chiave, variante) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ac_profili_campioni_utente ON ac_profili_campioni (user_id);
