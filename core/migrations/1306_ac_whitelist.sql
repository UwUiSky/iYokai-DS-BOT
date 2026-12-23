-- iYokai AC (#179, D233): la whitelist del ban dell'hardware e chi la può cambiare ovunque.
-- ac_ban_fidati: le persone scelte dal proprietario del bot; tolgono un ban e cambiano la whitelist in tutti i server.
CREATE TABLE IF NOT EXISTS ac_ban_fidati (
    user_id     BIGINT PRIMARY KEY,
    aggiunto_da BIGINT      NOT NULL,
    aggiunto_il TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ac_whitelist: chi il ban dell'hardware non ferma. `guild_id`: il server del suo admin; 0 = ovunque (proprietario o persona di fiducia).
CREATE TABLE IF NOT EXISTS ac_whitelist (
    guild_id  BIGINT      NOT NULL,
    user_id   BIGINT      NOT NULL,
    deciso_da BIGINT      NOT NULL,
    deciso_il TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, guild_id)
);
CREATE INDEX IF NOT EXISTS ac_whitelist_server ON ac_whitelist (guild_id, deciso_il);

ALTER TABLE ac_ban_eventi DROP CONSTRAINT IF EXISTS ac_ban_eventi_azione_check;
ALTER TABLE ac_ban_eventi ADD CONSTRAINT ac_ban_eventi_azione_check
    CHECK (azione IN ('ban', 'sblocco', 'hardware_nuovo', 'tentativo', 'collegato', 'sospetto', 'whitelist', 'whitelist_tolta'));
