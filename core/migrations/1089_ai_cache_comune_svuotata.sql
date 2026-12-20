-- Sicurezza AI (SC2-1): la libreria comune (guild_id 0) poteva contenere risposte nate dalle domande libere delle
-- persone, anche avvelenate. Ora ci entra solo ciò che lo dichiara; le voci vecchie si buttano (sono solo una cache).
DELETE FROM ai_cache WHERE guild_id = 0;
