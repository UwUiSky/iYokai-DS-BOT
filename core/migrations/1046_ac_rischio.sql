-- iYokai AC (#179, D189, D190 §8): punteggio di rischio del rapporto e profili di riferimento per scheda madre e BIOS.
-- Il profilo non ha dati di persone: `chiave` = CPU + impronta delle tavole ACPI stabili, `variante` = impronta di ciò che si ricorda.
-- Si riempie con i soli rapporti puliti (ABI 2, nessun segnale). Un profilo vale solo con abbastanza campioni e una variante dominante.
ALTER TABLE ac_verdetti ADD COLUMN IF NOT EXISTS rischio INTEGER CHECK (rischio IS NULL OR rischio BETWEEN 0 AND 100);
ALTER TABLE ac_verdetti ADD COLUMN IF NOT EXISTS livello_rischio TEXT CHECK (livello_rischio IS NULL OR livello_rischio IN ('ok', 'avviso', 'alto'));
ALTER TABLE ac_verdetti ADD COLUMN IF NOT EXISTS segnali_rischio JSONB;

CREATE TABLE IF NOT EXISTS ac_profili_scheda (
    chiave     TEXT NOT NULL CHECK (chiave ~ '^[0-9a-f]{64}$'),
    variante   TEXT NOT NULL CHECK (variante ~ '^[0-9a-f]{64}$'),
    contenuto  JSONB NOT NULL,
    campioni   INTEGER NOT NULL DEFAULT 1 CHECK (campioni >= 1),
    aggiornato TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (chiave, variante)
);
