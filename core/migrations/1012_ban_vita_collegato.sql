-- D184 (#182): un secondo account bannato in automatico resta collegato al ban dell'account di prima.
ALTER TABLE ban_vita ADD COLUMN IF NOT EXISTS collegato_a BIGINT;
