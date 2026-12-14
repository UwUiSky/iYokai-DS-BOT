-- TR1 (#179, D202): la piattaforma del giocatore nei tornei. L'anticheat vale solo per chi gioca da PC.
-- `piattaforme_ammesse`: scelte da chi organizza (di partenza solo PC, come prima). `regola_controlli`: testo facoltativo per i controlli dello staff
-- (screen o registrazione) al posto dell'anticheat; non è un controllo automatico. `tornei_iscritti.piattaforma`: dichiarata all'iscrizione.
ALTER TABLE tornei ADD COLUMN IF NOT EXISTS piattaforme_ammesse TEXT[] NOT NULL DEFAULT ARRAY['pc']::TEXT[];
ALTER TABLE tornei ADD COLUMN IF NOT EXISTS regola_controlli TEXT;
ALTER TABLE tornei_iscritti ADD COLUMN IF NOT EXISTS piattaforma TEXT NOT NULL DEFAULT 'pc';

-- Storico delle correzioni a mano dello staff: da quale piattaforma a quale, chi e quando.
CREATE TABLE IF NOT EXISTS tornei_piattaforme_storico (
    id         BIGSERIAL PRIMARY KEY,
    torneo_id  BIGINT NOT NULL REFERENCES tornei (id) ON DELETE CASCADE,
    user_id    BIGINT NOT NULL,
    da         TEXT NOT NULL,
    a          TEXT NOT NULL,
    staff_id   BIGINT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS tornei_piattaforme_storico_torneo ON tornei_piattaforme_storico (torneo_id, user_id);

-- Indizio facoltativo: solo i TIPI di account di gioco collegati al profilo Discord (per esempio xbox, steam), letti con il permesso OAuth
-- «connections». Mai nomi, ID o token. Lo staff li vede accanto al nome, nessuna decisione automatica.
CREATE TABLE IF NOT EXISTS tornei_account_tipi (
    user_id        BIGINT PRIMARY KEY,
    tipi           TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    controllato_il TIMESTAMPTZ NOT NULL DEFAULT now()
);
