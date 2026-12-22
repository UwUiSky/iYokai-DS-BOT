-- I contatori contro la forza bruta per rete (accessi, verifica, codici nuovi) reggono a un riavvio (W12).
ALTER TABLE pannello_limiti DROP CONSTRAINT IF EXISTS pannello_limiti_ambito_check;
ALTER TABLE pannello_limiti ADD CONSTRAINT pannello_limiti_ambito_check CHECK (ambito IN ('server', 'utente', 'rete'));
