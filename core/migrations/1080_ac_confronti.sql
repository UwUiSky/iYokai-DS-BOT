-- iYokai AC (#179, D187 §7.1, D190 §7.5, AC6): confronti tra PC diversi fatti dal server.
-- Una riga = una persona ha mandato quel valore per quella chiave: impronte di DSN, MAC, seriali di dischi e
-- dispositivi di input (cloni); forme dei dispositivi di input, OUI, impronta del firmware per versione del BIOS e mouse PS/2
-- per modello di scheda (maggioranze). DSN, MAC e seriali solo come HMAC-SHA256 con la chiave segreta del server
-- (AC_CONFRONTI_CHIAVE), mai lo SHA-256 mandato dal PC (si inverte provando i valori). Scade a 90 giorni (data_registry).
CREATE TABLE IF NOT EXISTS ac_confronti (
    tipo    TEXT NOT NULL CHECK (tipo IN ('dsn', 'mac', 'disco', 'input_seriale', 'input_forma', 'input_stringhe',
                                          'dsn_mac', 'dsn_oui', 'mac_oui', 'bios', 'ps2')),
    chiave  TEXT NOT NULL CHECK (length(chiave) BETWEEN 1 AND 80),
    valore  TEXT NOT NULL CHECK (length(valore) BETWEEN 1 AND 80),
    user_id BIGINT NOT NULL,
    visto   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tipo, chiave, valore, user_id)
);
CREATE INDEX IF NOT EXISTS ac_confronti_utente ON ac_confronti (user_id);
CREATE INDEX IF NOT EXISTS ac_confronti_visto ON ac_confronti (visto);
