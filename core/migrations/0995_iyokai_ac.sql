-- iYokai AC (#108, D164): tornei, match e anti-cheat a consenso. Tutto dichiarato: niente si raccoglie senza una riga in ac_consensi.
-- `ac_consensi` si aggiunge soltanto (accetta / revoca): la storia non si riscrive. Un consenso è per UN modulo (tornei, registrazione,
-- anticheat) e per UNA sessione: porta la versione esatta di ogni documento accettato e una scadenza; alla scadenza il modulo non vale più.
-- `ac_verdetti` e `ac_segnalazioni` scadono (registro dati). `partner` è l'elenco delle CHIAVI dei partner (configurati dall'owner nel
-- .env) scelti per quel torneo: indirizzi e segreti non stanno mai qui.
CREATE TABLE IF NOT EXISTS tornei (
    id                   BIGSERIAL PRIMARY KEY,
    guild_id             BIGINT NOT NULL,
    organizzatore_id     BIGINT NOT NULL,
    nome                 TEXT   NOT NULL,
    gioco                TEXT   NOT NULL,
    regole               TEXT   NOT NULL DEFAULT '',
    stato                TEXT   NOT NULL DEFAULT 'bozza' CHECK (stato IN ('bozza', 'aperto', 'chiuso')),
    privato              BOOLEAN NOT NULL DEFAULT FALSE,
    partner              TEXT[] NOT NULL DEFAULT '{}',
    documenti            JSONB  NOT NULL DEFAULT '{}'::jsonb,
    versione_informativa TEXT   NOT NULL,
    giorni_registrazioni INTEGER NOT NULL DEFAULT 30,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS tornei_server ON tornei (guild_id, stato);

-- Il codice del torneo lo generano gli admin del server: si conserva solo l'impronta, vale fino a `scade_il`.
CREATE TABLE IF NOT EXISTS tornei_codici (
    id         BIGSERIAL PRIMARY KEY,
    torneo_id  BIGINT NOT NULL REFERENCES tornei (id) ON DELETE CASCADE,
    impronta   TEXT   NOT NULL UNIQUE,
    creato_da  BIGINT NOT NULL,
    scade_il   TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS tornei_iscritti (
    torneo_id  BIGINT NOT NULL REFERENCES tornei (id) ON DELETE CASCADE,
    user_id    BIGINT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (torneo_id, user_id)
);
CREATE INDEX IF NOT EXISTS tornei_iscritti_utente ON tornei_iscritti (user_id);

CREATE TABLE IF NOT EXISTS tornei_match (
    id         BIGSERIAL PRIMARY KEY,
    torneo_id  BIGINT NOT NULL REFERENCES tornei (id) ON DELETE CASCADE,
    nome       TEXT   NOT NULL,
    stato      TEXT   NOT NULL DEFAULT 'programmato' CHECK (stato IN ('programmato', 'in_corso', 'chiuso', 'annullato')),
    inizio     TIMESTAMPTZ,
    fine       TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS tornei_match_torneo ON tornei_match (torneo_id, stato);

CREATE TABLE IF NOT EXISTS tornei_match_giocatori (
    match_id BIGINT NOT NULL REFERENCES tornei_match (id) ON DELETE CASCADE,
    user_id  BIGINT NOT NULL,
    PRIMARY KEY (match_id, user_id)
);
CREATE INDEX IF NOT EXISTS tornei_match_giocatori_utente ON tornei_match_giocatori (user_id);

CREATE TABLE IF NOT EXISTS ac_consensi (
    id         BIGSERIAL PRIMARY KEY,
    user_id    BIGINT NOT NULL,
    torneo_id  BIGINT NOT NULL REFERENCES tornei (id) ON DELETE CASCADE,
    modulo     TEXT   NOT NULL CHECK (modulo IN ('tornei', 'registrazione', 'anticheat')),
    versione   TEXT   NOT NULL,
    documenti  JSONB  NOT NULL DEFAULT '{}'::jsonb,
    azione     TEXT   NOT NULL CHECK (azione IN ('accetta', 'revoca')),
    cosa       TEXT[] NOT NULL DEFAULT '{}',
    durata_minuti INTEGER NOT NULL DEFAULT 0,
    scade_il   TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ac_consensi_persona ON ac_consensi (user_id, torneo_id, modulo, id DESC);

CREATE TABLE IF NOT EXISTS ac_verdetti (
    id             BIGSERIAL PRIMARY KEY,
    match_id       BIGINT NOT NULL REFERENCES tornei_match (id) ON DELETE CASCADE,
    user_id        BIGINT NOT NULL,
    segnali        JSONB  NOT NULL DEFAULT '[]'::jsonb,
    esito          TEXT   NOT NULL CHECK (esito IN ('pulito', 'sospetto')),
    versione_client TEXT  NOT NULL DEFAULT '',
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ac_verdetti_match ON ac_verdetti (match_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ac_verdetti_utente ON ac_verdetti (user_id);

CREATE TABLE IF NOT EXISTS ac_segnalazioni (
    id            BIGSERIAL PRIMARY KEY,
    verdetto_id   BIGINT NOT NULL REFERENCES ac_verdetti (id) ON DELETE CASCADE,
    user_id       BIGINT NOT NULL,
    partner       TEXT   NOT NULL,
    payload       JSONB  NOT NULL DEFAULT '{}'::jsonb,
    stato         TEXT   NOT NULL DEFAULT 'in_coda' CHECK (stato IN ('in_coda', 'inviata', 'errore', 'non_configurato', 'annullata')),
    tentativi     INTEGER NOT NULL DEFAULT 0,
    ultimo_errore TEXT   NOT NULL DEFAULT '',
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    prossimo_invio TIMESTAMPTZ NOT NULL DEFAULT now(),
    inviata_il    TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS ac_segnalazioni_coda ON ac_segnalazioni (stato, prossimo_invio);
CREATE INDEX IF NOT EXISTS ac_segnalazioni_utente ON ac_segnalazioni (user_id);
