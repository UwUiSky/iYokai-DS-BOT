-- TKT-073 (#157): Google Drive come archivio dei transcript dei ticket.
-- `cifrato` = il token di rinnovo di Google (AES-256-GCM, chiave nel file .env, mai qui). Il token d'accesso non si salva.
-- `attiva` passa a FALSE se Google rifiuta il token: il server deve ricollegare.
CREATE TABLE IF NOT EXISTS ticket_drive (
    guild_id     BIGINT PRIMARY KEY,
    cifrato      TEXT NOT NULL,
    cartella_id  TEXT,
    attiva       BOOLEAN NOT NULL DEFAULT TRUE,
    spenta_il    TIMESTAMPTZ,
    collegata_da BIGINT,
    collegata_il TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Stati monouso del collegamento (10 minuti): solo l'impronta del segreto e quella della sessione del pannello.
CREATE TABLE IF NOT EXISTS ticket_drive_stati (
    impronta         TEXT PRIMARY KEY,
    guild_id         BIGINT NOT NULL,
    discord_user_id  BIGINT NOT NULL,
    sessione_impronta TEXT NOT NULL,
    scade_il         TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS ticket_drive_stati_scade ON ticket_drive_stati (scade_il);
