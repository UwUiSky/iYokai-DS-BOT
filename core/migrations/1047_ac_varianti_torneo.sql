-- iYokai AC (#179, D172): ogni torneo ha le sue varianti del programma (impronta SHA-256 dei file) con una finestra di validità.
-- Un rapporto firmato da una variante che non è in elenco, scaduta o non ancora valida si rifiuta. Nessun dato di persone.
CREATE TABLE IF NOT EXISTS ac_varianti_torneo (
    id         BIGSERIAL PRIMARY KEY,
    torneo_id  BIGINT NOT NULL REFERENCES tornei (id) ON DELETE CASCADE,
    sha256     TEXT   NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
    valida_da  TIMESTAMPTZ NOT NULL DEFAULT now(),
    scade_il   TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (torneo_id, sha256),
    CHECK (scade_il > valida_da)
);
