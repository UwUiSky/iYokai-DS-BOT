-- iYokai AC (#187, D235): i confronti tra PC accettano anche nome e risposta DDC dei monitor, per modello.
ALTER TABLE ac_confronti DROP CONSTRAINT IF EXISTS ac_confronti_tipo_check;
ALTER TABLE ac_confronti ADD CONSTRAINT ac_confronti_tipo_check
    CHECK (tipo IN ('dsn', 'mac', 'disco', 'input_seriale', 'input_forma', 'input_stringhe',
                    'dsn_mac', 'dsn_oui', 'mac_oui', 'bios', 'ps2', 'usb_legacy', 'ek', 'tpm_produttore',
                    'scheda', 'uuid', 'ram', 'monitor', 'monitor_nome', 'monitor_ddc'));
