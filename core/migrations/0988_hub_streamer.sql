-- Hub degli streamer (D158, #108): il canale che la persona collega (Kick con lo slug dichiarato e verificato; per
-- Twitch il canale viene dai ruoli collegati e qui resta solo la scelta «mostra») e i preferiti.
-- `mostra` falso = la persona non vuole comparire nella sezione «iYokai», nemmeno se un server segue il suo canale.
CREATE TABLE IF NOT EXISTS hub_canali (
    user_id     BIGINT NOT NULL,
    piattaforma TEXT   NOT NULL CHECK (piattaforma IN ('twitch', 'kick')),
    canale      TEXT   NOT NULL DEFAULT '',
    mostra      BOOLEAN NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, piattaforma)
);
CREATE INDEX IF NOT EXISTS hub_canali_canale ON hub_canali (piattaforma, canale) WHERE canale <> '';

CREATE TABLE IF NOT EXISTS hub_preferiti (
    user_id     BIGINT NOT NULL,
    piattaforma TEXT   NOT NULL CHECK (piattaforma IN ('twitch', 'kick')),
    canale      TEXT   NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, piattaforma, canale)
);
