-- TR1 (#179, D197): orari previsti del torneo e «torneo con l'AC». L'inizio previsto dà i tempi del flusso (consenso entro 10 minuti,
-- riavvio a 5 minuti); la fine prevista è solo un'indicazione: la fine vera è `/admin-torneo chiudi` (`chiuso_il`).
ALTER TABLE tornei ADD COLUMN IF NOT EXISTS inizio_previsto TIMESTAMPTZ;
ALTER TABLE tornei ADD COLUMN IF NOT EXISTS fine_prevista TIMESTAMPTZ;
ALTER TABLE tornei ADD COLUMN IF NOT EXISTS ac_richiesto BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE tornei DROP CONSTRAINT IF EXISTS tornei_orari_coerenti;
ALTER TABLE tornei ADD CONSTRAINT tornei_orari_coerenti CHECK (fine_prevista IS NULL OR inizio_previsto IS NULL OR fine_prevista > inizio_previsto);
-- Il giro del bot a T-10 (esclusione di chi non ha accettato l'AC) gira una volta sola per torneo: si segna qui quando è stato fatto.
ALTER TABLE tornei ADD COLUMN IF NOT EXISTS consenso_controllato_il TIMESTAMPTZ;
