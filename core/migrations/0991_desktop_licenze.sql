-- iYokai Desktop, licenza legata all'account Discord (AG, D163, #108): piano, stato (attiva o revocata dall'owner) e
-- quanti dispositivi può avere la persona. Senza riga vale il predefinito: piano gratis, attiva, 3 dispositivi.
-- Una revoca non si cancella con la richiesta di oblio (misura contro gli abusi, come user_blacklist).

CREATE TABLE IF NOT EXISTS desktop_licenze (
    user_id          BIGINT PRIMARY KEY,
    piano            TEXT NOT NULL DEFAULT 'gratis' CHECK (piano IN ('gratis', 'premium')),
    stato            TEXT NOT NULL DEFAULT 'attiva' CHECK (stato IN ('attiva', 'revocata')),
    max_dispositivi  INTEGER NOT NULL DEFAULT 3 CHECK (max_dispositivi BETWEEN 1 AND 10),
    motivo           TEXT,
    aggiornata_da    BIGINT,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
