-- TR1 (#179, D197): registrazione cifrata dell'intera sessione di un giocatore in un torneo con l'AC.
-- Una sessione per torneo e giocatore. La chiave di cifratura nasce nel servizio, qui resta avvolta (mai in chiaro) e il PC la riceve a ogni ripresa.
-- I pezzi sono in catena: ogni `catena` dipende dalla precedente, dal numero e dall'impronta del pezzo; la `firma` è un HMAC della catena con la chiave di firma della sessione.
CREATE TABLE IF NOT EXISTS tornei_sessioni_reg (
    id             BIGSERIAL PRIMARY KEY,
    torneo_id      BIGINT NOT NULL REFERENCES tornei (id) ON DELETE CASCADE,
    user_id        BIGINT NOT NULL,
    chiave_avvolta TEXT   NOT NULL,
    stato          TEXT   NOT NULL DEFAULT 'aperta' CHECK (stato IN ('aperta', 'chiusa')),
    ultimo_numero  INTEGER NOT NULL DEFAULT -1,
    ultima_catena  TEXT   NOT NULL DEFAULT '',
    byte_totali    BIGINT NOT NULL DEFAULT 0,
    creata_il      TIMESTAMPTZ NOT NULL DEFAULT now(),
    chiusa_il      TIMESTAMPTZ,
    scade_il       TIMESTAMPTZ,
    UNIQUE (torneo_id, user_id)
);
CREATE INDEX IF NOT EXISTS tornei_sessioni_reg_scadenza ON tornei_sessioni_reg (scade_il) WHERE scade_il IS NOT NULL;

CREATE TABLE IF NOT EXISTS tornei_sessioni_pezzi (
    sessione_id BIGINT  NOT NULL REFERENCES tornei_sessioni_reg (id) ON DELETE CASCADE,
    numero      INTEGER NOT NULL CHECK (numero >= 0),
    byte        BIGINT  NOT NULL CHECK (byte > 0),
    sha256      TEXT    NOT NULL,
    catena      TEXT    NOT NULL,
    firma       TEXT    NOT NULL,
    caricato    BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (sessione_id, numero)
);
