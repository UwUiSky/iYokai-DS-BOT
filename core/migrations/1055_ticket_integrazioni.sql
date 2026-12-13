-- TKT-088 (#157, D66): chiave del servizio esterno scelta dal server (oggi solo Bloxlink), salvata cifrata.
-- La chiave sta solo in `cifrato` (AES-256-GCM, chiave nel file .env, mai qui). Se il servizio la rifiuta (401/403)
-- `attiva` passa a FALSE e il server deve inserirla di nuovo.
CREATE TABLE IF NOT EXISTS ticket_integrazioni (
    guild_id      BIGINT NOT NULL,
    servizio      TEXT NOT NULL CHECK (servizio IN ('bloxlink')),
    cifrato       TEXT NOT NULL,
    attiva        BOOLEAN NOT NULL DEFAULT TRUE,
    spenta_il     TIMESTAMPTZ,
    aggiornata_da BIGINT,
    aggiornata_il TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (guild_id, servizio)
);
