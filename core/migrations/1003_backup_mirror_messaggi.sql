-- Messaggi copiati dallo specchio: per ogni messaggio del server principale, l'id della copia nel backup.
-- Serve a portare nel backup anche le cancellazioni e le modifiche (GDPR). Solo id, nessun testo.
CREATE TABLE IF NOT EXISTS backup_mirror_messaggi (
    fonte           TEXT        NOT NULL,
    main_message_id BIGINT      NOT NULL,
    main_channel_id BIGINT      NOT NULL,
    main_guild_id   BIGINT      NOT NULL,
    copia_id        BIGINT      NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (fonte, main_message_id)
);
CREATE INDEX IF NOT EXISTS idx_backup_mirror_messaggi_server ON backup_mirror_messaggi (main_guild_id);
CREATE INDEX IF NOT EXISTS idx_backup_mirror_messaggi_data ON backup_mirror_messaggi (created_at);
