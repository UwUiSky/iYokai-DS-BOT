-- SC3-7 (#150, D208): un account Twitch dà il ruolo collegato a UN solo account Discord.
-- Prima si tolgono i doppioni tenendo il collegamento più vecchio (prima i finiti, poi i primi passi a metà).
DELETE FROM ruoli_collegati_twitch r
 USING ruoli_collegati_twitch p
 WHERE r.twitch_id = p.twitch_id
   AND r.user_id <> p.user_id
   AND ((p.collegato_il IS NULL), p.creato_il, p.user_id) < ((r.collegato_il IS NULL), r.creato_il, r.user_id);
CREATE UNIQUE INDEX IF NOT EXISTS ruoli_collegati_twitch_twitch_id_unico ON ruoli_collegati_twitch (twitch_id);
