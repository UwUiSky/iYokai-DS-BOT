-- Accessi al pannello web (W9): le reti già viste da ogni persona (solo impronta) e l'avviso in privato per una rete nuova.
CREATE TABLE IF NOT EXISTS web_panel_reti (
    user_id BIGINT NOT NULL,
    rete_hash TEXT NOT NULL,
    visto_il TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, rete_hash)
);
CREATE TABLE IF NOT EXISTS web_panel_avviso_accesso (
    user_id BIGINT PRIMARY KEY,
    attivo BOOLEAN NOT NULL DEFAULT TRUE,
    ultimo_il TIMESTAMPTZ
);
