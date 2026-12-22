-- Impronta della rete di chi chiede il codice (W3): una sola rete non riempie il posto di tutti.
ALTER TABLE desktop_accoppiamenti ADD COLUMN IF NOT EXISTS rete TEXT;
