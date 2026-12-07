-- iYokai Desktop, D179 (#181): ogni dispositivo ha la sua piattaforma (`windows` o `android`) e il tetto si conta per
-- piattaforma: di base 2 PC Windows e 2 telefoni Android per persona. I dispositivi già collegati sono Windows.
-- `desktop_licenze.max_dispositivi` ora vale per piattaforma (di base 2, prima 3 in tutto): le righe rimaste al vecchio
-- predefinito (3) passano al nuovo. `desktop_accoppiamenti.esito` dice al programma che il codice non è stato accettato
-- perché la persona ha già il massimo (il codice resta valido: si toglie un dispositivo e si riscrive).

ALTER TABLE desktop_tokens ADD COLUMN IF NOT EXISTS piattaforma TEXT NOT NULL DEFAULT 'windows'
    CHECK (piattaforma IN ('windows', 'android'));
ALTER TABLE desktop_accoppiamenti ADD COLUMN IF NOT EXISTS piattaforma TEXT NOT NULL DEFAULT 'windows'
    CHECK (piattaforma IN ('windows', 'android'));
ALTER TABLE desktop_accoppiamenti ADD COLUMN IF NOT EXISTS esito TEXT;
ALTER TABLE desktop_licenze ALTER COLUMN max_dispositivi SET DEFAULT 2;
UPDATE desktop_licenze SET max_dispositivi = 2 WHERE max_dispositivi = 3;
