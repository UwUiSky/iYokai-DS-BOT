-- iYokai AC (#179, D231, D232): contaore dei dischi, confronti di scheda madre, RAM e monitor, ban dell'hardware.
-- `contatori`: ore accese, accensioni e dati scritti dei dischi interni, con modello e seriale solo in HMAC. Fuori da `valori`
-- perché cambiano a ogni sessione.
ALTER TABLE ac_hwid ADD COLUMN IF NOT EXISTS contatori JSONB NOT NULL DEFAULT '[]'::jsonb;

ALTER TABLE ac_confronti DROP CONSTRAINT IF EXISTS ac_confronti_tipo_check;
ALTER TABLE ac_confronti ADD CONSTRAINT ac_confronti_tipo_check
    CHECK (tipo IN ('dsn', 'mac', 'disco', 'input_seriale', 'input_forma', 'input_stringhe',
                    'dsn_mac', 'dsn_oui', 'mac_oui', 'bios', 'ps2', 'usb_legacy', 'ek', 'tpm_produttore',
                    'scheda', 'uuid', 'ram', 'monitor'));

-- ac_ban (D232): chi è bannato dai tornei con l'anticheat, in tutti i server. Il primo ban e lo sblocco li decide il
-- proprietario del bot; un account che gioca con l'hardware di un bannato prende lo stesso ban (`collegato_a`).
CREATE TABLE IF NOT EXISTS ac_ban (
    user_id     BIGINT PRIMARY KEY,
    motivo      TEXT        NOT NULL CHECK (length(motivo) BETWEEN 1 AND 200),
    creato_da   BIGINT,
    collegato_a BIGINT,
    creato_il   TIMESTAMPTZ NOT NULL DEFAULT now(),
    tolto_il    TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS ac_ban_collegato ON ac_ban (collegato_a) WHERE collegato_a IS NOT NULL;

-- I pezzi di ogni bannato: solo HMAC-SHA256 con la chiave del server. Ogni PC nuovo del bannato si aggiunge da solo.
CREATE TABLE IF NOT EXISTS ac_ban_pezzi (
    user_id BIGINT      NOT NULL REFERENCES ac_ban (user_id) ON DELETE CASCADE,
    tipo    TEXT        NOT NULL CHECK (tipo IN ('scheda', 'tpm', 'windows', 'dischi', 'mac', 'ram', 'monitor')),
    valore  TEXT        NOT NULL CHECK (valore ~ '^[0-9a-f]{64}$'),
    creato  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, tipo, valore)
);
CREATE INDEX IF NOT EXISTS ac_ban_pezzi_valore ON ac_ban_pezzi (tipo, valore);

-- Lo storico: ogni ban, PC nuovo, tentativo, collegamento e sblocco. Si aggiunge soltanto.
CREATE TABLE IF NOT EXISTS ac_ban_eventi (
    id        BIGSERIAL PRIMARY KEY,
    user_id   BIGINT      NOT NULL,
    azione    TEXT        NOT NULL CHECK (azione IN ('ban', 'sblocco', 'hardware_nuovo', 'tentativo', 'collegato', 'sospetto')),
    dettaglio JSONB       NOT NULL DEFAULT '{}'::jsonb,
    creato    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ac_ban_eventi_utente ON ac_ban_eventi (user_id, id DESC);

-- Quando il PC di questa sessione è stato controllato contro i ban: una sessione nuova riparte da vuoto.
ALTER TABLE ac_sessioni ADD COLUMN IF NOT EXISTS pc_controllato_il TIMESTAMPTZ;
