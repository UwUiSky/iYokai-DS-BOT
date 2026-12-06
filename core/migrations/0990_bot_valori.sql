-- Valori che il bot sceglie da solo e deve ritrovare al riavvio (AU, #108): per ora l'ID del canale «archivio clip» che crea lui.
-- Globale: nessun dato di utenti.
CREATE TABLE IF NOT EXISTS bot_valori (
    chiave     TEXT PRIMARY KEY,
    valore     TEXT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
