-- iYokai AC (#179, D205): HWID cambiati o falsificati e TPM.
-- ac_hwid: le impronte degli identificativi del PC di una persona (EK, seriali e UUID SMBIOS, dischi, MAC, MachineGuid,
-- data di installazione di Windows), solo come HMAC-SHA256 con la chiave segreta del server, mai in chiaro. Una riga nuova
-- solo quando qualcosa cambia; altrimenti si aggiorna `visto`. Scade a 90 giorni (data_registry).
CREATE TABLE IF NOT EXISTS ac_hwid (
    id       BIGSERIAL PRIMARY KEY,
    user_id  BIGINT NOT NULL,
    valori   JSONB NOT NULL,
    tpm_tipo TEXT NOT NULL CHECK (length(tpm_tipo) BETWEEN 1 AND 32),
    creato   TIMESTAMPTZ NOT NULL DEFAULT now(),
    visto    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ac_hwid_utente ON ac_hwid (user_id, id DESC);
CREATE INDEX IF NOT EXISTS ac_hwid_visto ON ac_hwid (visto);

-- I confronti tra PC accettano anche l'EK (clone) e il costruttore del TPM per modello di scheda (maggioranza).
ALTER TABLE ac_confronti DROP CONSTRAINT IF EXISTS ac_confronti_tipo_check;
ALTER TABLE ac_confronti ADD CONSTRAINT ac_confronti_tipo_check
    CHECK (tipo IN ('dsn', 'mac', 'disco', 'input_seriale', 'input_forma', 'input_stringhe',
                    'dsn_mac', 'dsn_oui', 'mac_oui', 'bios', 'ps2', 'usb_legacy', 'ek', 'tpm_produttore'));
