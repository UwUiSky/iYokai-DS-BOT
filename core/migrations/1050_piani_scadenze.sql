-- #151: le concessioni (Ultra = VIP 5, VIP = VIP 20) si leggono anche per scadenza (elenco di quelle in scadenza).
CREATE INDEX IF NOT EXISTS idx_piani_concessioni_scade ON piani_concessioni (scade_il) WHERE scade_il IS NOT NULL;
