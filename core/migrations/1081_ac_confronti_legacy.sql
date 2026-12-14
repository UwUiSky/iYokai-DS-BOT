-- iYokai AC (#179, D187 §7.1, AC6 voce 4): i confronti tra PC accettano anche l'emulazione USB legacy per modello di scheda.
ALTER TABLE ac_confronti DROP CONSTRAINT IF EXISTS ac_confronti_tipo_check;
ALTER TABLE ac_confronti ADD CONSTRAINT ac_confronti_tipo_check
    CHECK (tipo IN ('dsn', 'mac', 'disco', 'input_seriale', 'input_forma', 'input_stringhe',
                    'dsn_mac', 'dsn_oui', 'mac_oui', 'bios', 'ps2', 'usb_legacy'));
