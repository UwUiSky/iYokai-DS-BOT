-- Registrazioni integrali delle partite (#108, D164): il video resta sul PC del giocatore. Durante il match il servizio riceve solo
-- l'impronta SHA-256 di ogni pezzo chiuso. Se un moderatore (o il regolamento) chiede la registrazione, il giocatore la carica nello spazio
-- del server che ospita e il servizio confronta ogni pezzo con l'impronta ricevuta in partita. Pezzo mancante, diverso o fuori tempo:
-- segnalazione ai moderatori, che decidono. Mai decisioni automatiche.
ALTER TABLE tornei ADD COLUMN IF NOT EXISTS registrazione_da_turno INTEGER CHECK (registrazione_da_turno IS NULL OR registrazione_da_turno BETWEEN 1 AND 1000);
ALTER TABLE tornei ADD COLUMN IF NOT EXISTS registrazione_giorni INTEGER NOT NULL DEFAULT 7 CHECK (registrazione_giorni BETWEEN 1 AND 30);

CREATE TABLE IF NOT EXISTS ac_impronte (
    match_id   BIGINT NOT NULL REFERENCES tornei_match (id) ON DELETE CASCADE,
    user_id    BIGINT NOT NULL,
    numero     INTEGER NOT NULL CHECK (numero BETWEEN 0 AND 5000),
    sha256     TEXT   NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (match_id, user_id, numero)
);

CREATE TABLE IF NOT EXISTS ac_richieste_registrazione (
    id          BIGSERIAL PRIMARY KEY,
    match_id    BIGINT NOT NULL REFERENCES tornei_match (id) ON DELETE CASCADE,
    user_id     BIGINT NOT NULL,
    richiesta_da BIGINT,                      -- il moderatore; vuoto se la chiede il regolamento
    motivo      TEXT   NOT NULL DEFAULT '',
    scade_il    TIMESTAMPTZ NOT NULL,
    stato       TEXT   NOT NULL DEFAULT 'in_attesa' CHECK (stato IN ('in_attesa', 'completata', 'segnalata')),
    problema    TEXT   NOT NULL DEFAULT '' CHECK (problema IN ('', 'mancanti', 'diverso', 'scaduta')),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (match_id, user_id)
);
CREATE INDEX IF NOT EXISTS ac_richieste_scadenza ON ac_richieste_registrazione (scade_il) WHERE stato = 'in_attesa';

CREATE TABLE IF NOT EXISTS ac_caricamenti (
    richiesta_id BIGINT NOT NULL REFERENCES ac_richieste_registrazione (id) ON DELETE CASCADE,
    numero       INTEGER NOT NULL CHECK (numero BETWEEN 0 AND 5000),
    sha256       TEXT   NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
    coincide     BOOLEAN NOT NULL,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (richiesta_id, numero)
);
