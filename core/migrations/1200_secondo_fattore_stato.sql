-- B12 (#150): il codice TOTP usato, gli errori di fila e il blocco sopravvivono al riavvio. Una riga sola.
CREATE TABLE IF NOT EXISTS secondo_fattore_stato (
    id smallint PRIMARY KEY DEFAULT 1 CHECK (id = 1),
    ultimo_passo bigint NOT NULL DEFAULT 0,
    errori integer NOT NULL DEFAULT 0,
    bloccato_fino double precision NOT NULL DEFAULT 0
);
