-- SCF4b W5 (#179, D210): la stessa EK del TPM in due sessioni dello stesso momento (persone diverse) è un segnale per lo staff.
-- Indice per cercare le altre attivazioni con la stessa EK senza leggere tutta la tabella.
CREATE INDEX IF NOT EXISTS ac_tpm_attivazioni_ek ON ac_tpm_attivazioni (ek_sha256);
