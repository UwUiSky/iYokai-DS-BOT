-- iYokai AC immacolato (#179, D172, D197): niente chiave fissa del PC. Ogni torneo ha le sue build (una per giocatore) e ogni build
-- registra una chiave del torneo, nata nel servizio a ogni torneo e cancellata alla pulizia. La fiducia al primo uso non c'è più.
-- `ac_build`: il segreto della build NON resta qui: solo la sua impronta SHA-256 e la chiave pubblica che verifica la sua firma.
-- La build vale finché il torneo non è chiuso (`tornei.stato`), poi resta solo per ricevere il rapporto della pulizia.
-- `ac_manomissioni`: impronta di una build di un altro torneo o di un altro giocatore, file alterato, firma non valida (una build
-- vecchia della stessa persona e dello stesso torneo NON lo è: è un ricambio non finito, `ac_sessioni.scadute`):
-- una riga per torneo e persona (la prima prova), da cui parte l'esclusione di lui e della sua squadra (non un ban).
-- `ac_pulizie`: il rapporto finale della pulizia (copie dei file trovate sui dischi), per lo staff del torneo.
DROP TABLE IF EXISTS ac_chiavi_pc;

-- La colonna la aggiunge anche la scheda TR1 (1071): stessa definizione, si può eseguire due volte.
ALTER TABLE tornei ADD COLUMN IF NOT EXISTS ac_richiesto BOOLEAN NOT NULL DEFAULT FALSE;

-- Riserva delle varianti del driver (aggiunta del 13/12/2026): l'owner fa attestare un lotto al mese; a ogni download il server ne
-- sceglie una a caso tra le attive. Una variante studiata o aggirata si ritira subito. Non è legata a un torneo.
CREATE TABLE IF NOT EXISTS ac_driver_varianti (
    id            BIGSERIAL PRIMARY KEY,
    sha_driver    TEXT   NOT NULL UNIQUE CHECK (sha_driver ~ '^[0-9a-f]{64}$'),
    lotto         TEXT   NOT NULL CHECK (lotto ~ '^[0-9]{4}-[0-9]{2}(-[a-z0-9]{1,8})?$'),
    attestata_il  TIMESTAMPTZ NOT NULL,
    stato         TEXT   NOT NULL DEFAULT 'attiva' CHECK (stato IN ('attiva', 'ritirata')),
    ritirata_il   TIMESTAMPTZ,
    motivo_ritiro TEXT   CHECK (motivo_ritiro IS NULL OR length(motivo_ritiro) <= 200),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ac_driver_varianti_stato ON ac_driver_varianti (stato);

-- Il download chiede una build: il servizio si ricostruisce per ogni download, con il driver scelto a caso dalla riserva.
CREATE TABLE IF NOT EXISTS ac_richieste_build (
    id         BIGSERIAL PRIMARY KEY,
    torneo_id  BIGINT NOT NULL REFERENCES tornei (id) ON DELETE CASCADE,
    user_id    BIGINT NOT NULL,
    sha_driver TEXT   NOT NULL CHECK (sha_driver ~ '^[0-9a-f]{64}$'),
    stato      TEXT   NOT NULL DEFAULT 'in_coda' CHECK (stato IN ('in_coda', 'fatta')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX IF NOT EXISTS ac_richieste_build_aperta ON ac_richieste_build (torneo_id, user_id) WHERE stato = 'in_coda';
CREATE INDEX IF NOT EXISTS ac_richieste_build_coda ON ac_richieste_build (stato, created_at);
CREATE INDEX IF NOT EXISTS ac_richieste_build_utente ON ac_richieste_build (user_id);

CREATE TABLE IF NOT EXISTS ac_build (
    id               BIGSERIAL PRIMARY KEY,
    torneo_id        BIGINT NOT NULL REFERENCES tornei (id) ON DELETE CASCADE,
    user_id          BIGINT NOT NULL,
    sha_driver       TEXT   NOT NULL CHECK (sha_driver ~ '^[0-9a-f]{64}$'),
    sha_servizio     TEXT   NOT NULL CHECK (sha_servizio ~ '^[0-9a-f]{64}$'),
    variante         TEXT   NOT NULL CHECK (variante ~ '^[0-9a-f]{64}$'),
    segreto_impronta TEXT   NOT NULL UNIQUE CHECK (segreto_impronta ~ '^[0-9a-f]{64}$'),
    chiave_build     TEXT   NOT NULL UNIQUE CHECK (chiave_build ~ '^[0-9a-f]{128}$'),
    manifesto        JSONB  NOT NULL,
    firma            TEXT   NOT NULL CHECK (length(firma) <= 200),
    scaricata_il     TIMESTAMPTZ,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (torneo_id, user_id, variante)
);
CREATE INDEX IF NOT EXISTS ac_build_persona ON ac_build (torneo_id, user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ac_build_utente ON ac_build (user_id);

CREATE TABLE IF NOT EXISTS ac_sessioni (
    torneo_id  BIGINT  NOT NULL REFERENCES tornei (id) ON DELETE CASCADE,
    user_id    BIGINT  NOT NULL,
    build_id   BIGINT  NOT NULL REFERENCES ac_build (id) ON DELETE CASCADE,
    chiave     TEXT    NOT NULL CHECK (chiave ~ '^[0-9a-f]{128}$'),
    tpm        BOOLEAN NOT NULL DEFAULT FALSE,
    scadute    INTEGER NOT NULL DEFAULT 0 CHECK (scadute >= 0),   -- dati di una build già sostituita (non manomissione): segnale allo staff oltre la tolleranza
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (torneo_id, user_id)
);
CREATE INDEX IF NOT EXISTS ac_sessioni_utente ON ac_sessioni (user_id);

CREATE TABLE IF NOT EXISTS ac_pulizie (
    id            BIGSERIAL PRIMARY KEY,
    torneo_id     BIGINT NOT NULL REFERENCES tornei (id) ON DELETE CASCADE,
    user_id       BIGINT NOT NULL,
    copie_trovate JSONB  NOT NULL DEFAULT '[]'::jsonb,
    file_rimossi  INTEGER NOT NULL DEFAULT 0 CHECK (file_rimossi >= 0),
    al_riavvio    INTEGER NOT NULL DEFAULT 0 CHECK (al_riavvio >= 0),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (torneo_id, user_id)
);
CREATE INDEX IF NOT EXISTS ac_pulizie_utente ON ac_pulizie (user_id);

CREATE TABLE IF NOT EXISTS ac_manomissioni (
    id         BIGSERIAL PRIMARY KEY,
    torneo_id  BIGINT NOT NULL REFERENCES tornei (id) ON DELETE CASCADE,
    user_id    BIGINT NOT NULL,
    causa      TEXT   NOT NULL CHECK (causa IN ('altro_torneo', 'altro_giocatore', 'file_alterato', 'firma_non_valida')),
    dettaglio  JSONB  NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (torneo_id, user_id)
);
CREATE INDEX IF NOT EXISTS ac_manomissioni_utente ON ac_manomissioni (user_id);

-- D187: domande a sorpresa del server ogni pochi minuti; risponde solo il servizio della build della sessione, a tempo misurato.
CREATE TABLE IF NOT EXISTS ac_domande (
    id          BIGSERIAL PRIMARY KEY,
    torneo_id   BIGINT NOT NULL REFERENCES tornei (id) ON DELETE CASCADE,
    user_id     BIGINT NOT NULL,
    build_id    BIGINT NOT NULL REFERENCES ac_build (id) ON DELETE CASCADE,
    sfida       TEXT   NOT NULL CHECK (sfida ~ '^[0-9a-f]{64}$'),
    esito       TEXT   NOT NULL DEFAULT 'in_attesa' CHECK (esito IN ('in_attesa', 'giusta', 'tardiva', 'sbagliata', 'mancata')),
    ms          INTEGER CHECK (ms IS NULL OR ms >= 0),
    prossima_s  INTEGER NOT NULL CHECK (prossima_s > 0),   -- dopo quanti secondi la prossima (a caso, non si vede)
    emessa_il   TIMESTAMPTZ NOT NULL DEFAULT now(),
    risposta_il TIMESTAMPTZ,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ac_domande_persona ON ac_domande (torneo_id, user_id, emessa_il DESC);
CREATE INDEX IF NOT EXISTS ac_domande_utente ON ac_domande (user_id);
