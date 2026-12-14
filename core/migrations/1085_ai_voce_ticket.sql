-- VO3 (#142): interruttore `ticket` della voce (saluto all'apertura, sollecito e risposte standard in voce).
-- Chi aveva già la voce accesa teneva il saluto dei ticket: lo tiene acceso.
UPDATE ai_voce_config SET eventi = array_append(eventi, 'ticket') WHERE attiva AND NOT ('ticket' = ANY(eventi));
