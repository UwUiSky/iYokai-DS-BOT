-- Chi è stato bannato dal server principale (#173, D169): il segno non dipende dal token OAuth e non va via
-- con la cancellazione dei dati dell'utente (serve al server per non farlo rientrare con il ripristino).
CREATE TABLE IF NOT EXISTS restore_ban_server (
    source_guild_id BIGINT      NOT NULL,
    user_id         BIGINT      NOT NULL,
    banned_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (source_guild_id, user_id)
);

-- I bannati di prima (stato sul token) diventano segno di ban; il token cifrato si toglie.
INSERT INTO restore_ban_server (source_guild_id, user_id)
SELECT source_guild_id, user_id FROM restore_oauth_tokens WHERE status = 'banned_blacklisted'
ON CONFLICT DO NOTHING;
DELETE FROM restore_oauth_tokens WHERE status = 'banned_blacklisted';
