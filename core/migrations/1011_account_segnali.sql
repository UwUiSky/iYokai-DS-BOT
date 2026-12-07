-- D183 (#182): IP e impronta del dispositivo di chi si verifica dal sito o dal programma Desktop, per riconoscere i
-- secondi account dei bannati. Il valore è cifrato (AES-256-GCM, chiave fuori dal database); l'impronta (HMAC) serve al
-- confronto e non si inverte. Li legge solo il proprietario del bot.
CREATE TABLE IF NOT EXISTS account_segnali (
    user_id   BIGINT      NOT NULL,
    tipo      TEXT        NOT NULL CHECK (tipo IN ('ip', 'dispositivo')),
    impronta  TEXT        NOT NULL CHECK (char_length(impronta) = 64),
    cifrato   TEXT        NOT NULL,
    fonte     TEXT        NOT NULL CHECK (fonte IN ('verifica_web', 'desktop')),
    primo_il  TIMESTAMPTZ NOT NULL DEFAULT now(),
    ultimo_il TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, tipo, impronta)
);
CREATE INDEX IF NOT EXISTS idx_account_segnali_impronta ON account_segnali (tipo, impronta);
