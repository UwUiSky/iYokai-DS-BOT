-- TKT-073 (#157, D66): canale scelto dal server dove il bot manda la copia del transcript alla chiusura del ticket.
-- NULL = nessun canale di archivio. Non è un dato personale: solo l'id del canale.
ALTER TABLE ticket_trascrizioni_opzioni ADD COLUMN IF NOT EXISTS canale_archivio_id BIGINT;
