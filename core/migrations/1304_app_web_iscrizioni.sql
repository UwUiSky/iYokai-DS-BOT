-- App web (D230): i telefoni e i browser che ricevono le notifiche di iYokai (Web Push).
CREATE TABLE IF NOT EXISTS app_web_iscrizioni (
    id         BIGSERIAL PRIMARY KEY,
    user_id    BIGINT NOT NULL,
    indirizzo  TEXT NOT NULL UNIQUE,
    chiave     TEXT NOT NULL,
    segreto    TEXT NOT NULL,
    sessione   TEXT NOT NULL,
    creata_il  TIMESTAMPTZ NOT NULL DEFAULT now(),
    vista_il   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS app_web_iscrizioni_utente ON app_web_iscrizioni (user_id);
