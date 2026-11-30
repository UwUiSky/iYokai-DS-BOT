-- iYokai Desktop, blocco DK0 (#108): più dispositivi a persona, ciascuno con il suo nome e i suoi ambiti
-- (`base`, `staff`), e l'accoppiamento con codice breve. I token già emessi diventano il dispositivo «Programma»
-- con il solo ambito `base`: lo staff si riaccende a parte, con conferma.
-- La scadenza (`scade_il`) ora è «90 giorni senza uso»: ogni uso la sposta in avanti.

ALTER TABLE desktop_tokens ADD COLUMN IF NOT EXISTS id BIGSERIAL;
ALTER TABLE desktop_tokens DROP CONSTRAINT IF EXISTS desktop_tokens_pkey;
ALTER TABLE desktop_tokens ADD PRIMARY KEY (id);
ALTER TABLE desktop_tokens ADD COLUMN IF NOT EXISTS nome TEXT NOT NULL DEFAULT 'Programma';
ALTER TABLE desktop_tokens ADD COLUMN IF NOT EXISTS ambiti TEXT[] NOT NULL DEFAULT '{base}';
CREATE INDEX IF NOT EXISTS desktop_tokens_utente ON desktop_tokens (user_id);

-- Il programma chiede un codice breve; la persona lo scrive nell'app. Il token lo crea il programma e qui arriva solo
-- la sua impronta: il token in chiaro non passa mai dal servizio. Dura 5 minuti e si cancella quando il programma lo ritira.
CREATE TABLE IF NOT EXISTS desktop_accoppiamenti (
    id           TEXT PRIMARY KEY,
    codice_hash  TEXT NOT NULL UNIQUE,
    token_hash   TEXT NOT NULL,
    nome         TEXT NOT NULL,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    scade_il     TIMESTAMPTZ NOT NULL,
    user_id      BIGINT
);
