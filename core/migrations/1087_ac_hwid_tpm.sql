-- iYokai AC (#179, D205): HWID cambiati o falsificati, TPM e attivazione della AIK.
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

-- ac_tpm_attivazioni (D205): la AIK effimera della sessione, da legare all'EK. Il server fa MakeCredential con un segreto
-- casuale monouso, tiene solo il suo SHA-256 e una scadenza; il servizio lo apre nel TPM (ActivateCredential) e lo rimanda.
-- Solo una AIK attivata nella sessione in corso (stessa chiave del torneo) rende «valida» la quote. Una riga per persona e
-- torneo: la sessione nuova la sostituisce, la pulizia la toglie. Scade a 120 giorni come ac_sessioni (data_registry).
CREATE TABLE IF NOT EXISTS ac_tpm_attivazioni (
    torneo_id      BIGINT      NOT NULL REFERENCES tornei (id) ON DELETE CASCADE,
    user_id        BIGINT      NOT NULL,
    chiave         TEXT        NOT NULL CHECK (chiave ~ '^[0-9a-f]{128}$'),
    aik_nome       TEXT        NOT NULL CHECK (aik_nome ~ '^[0-9a-f]{44,132}$'),
    ek_sha256      TEXT        NOT NULL CHECK (ek_sha256 ~ '^[0-9a-f]{64}$'),
    segreto_sha256 TEXT        CHECK (segreto_sha256 IS NULL OR segreto_sha256 ~ '^[0-9a-f]{64}$'),
    scade          TIMESTAMPTZ NOT NULL,
    attivata_il    TIMESTAMPTZ,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (torneo_id, user_id)
);
CREATE INDEX IF NOT EXISTS ac_tpm_attivazioni_utente ON ac_tpm_attivazioni (user_id);
