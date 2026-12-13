# Befehlsliste — iYokai

Datei, erzeugt von `scripts/elenco_comandi_per_lingua.py` aus dem echten Befehlsbaum. Namen und Beschreibungen sind die, die Discord im Client in dieser Sprache zeigt. Nicht von Hand ändern: nach jeder Änderung an den Befehlen neu erzeugen.

**Gesamt: 1240 Befehle in 63 Gruppen.**

## admin-ki

- **`/admin-ki aktivieren`** — Schaltet die KI im Server ein oder aus (Zustimmung nötig).
- **`/admin-ki bauen`** — Die KI schlägt Rollen und Kanäle aus einer Beschreibung vor; du bestätigst.
- **`/admin-ki boss festlegen`** — Kanal, Tage, Uhrzeit und Belohnungen des World Boss.
- **`/admin-ki boss starten`** — Lässt den World Boss sofort erscheinen.
- **`/admin-ki datenschutz`** — Nutzernachrichten an die KI, Gedächtnis und Antwortlänge.
- **`/admin-ki dungeon geschichten`** — Wie viele Dungeon-Geschichten für das Server-Thema bereitstehen.
- **`/admin-ki dungeon starten`** — Startet ein Gruppen-Dungeon in einem Kanal.
- **`/admin-ki figur`** — Installiert, entfernt oder löscht eine KI-Figur des Servers.
- **`/admin-ki funktionen`** — Schaltet automatische Funktionen ein: Antwort auf Erwähnung, Flaggen.
- **`/admin-ki grenzen`** — Ausgabenlimit und Kontingente: pro Nutzer, Funktion, Bilder.
- **`/admin-ki kanal`** — Schaltet die KI in einem Kanal aus oder wieder ein.
- **`/admin-ki lore`** — Ton und Setting des Servers für jeden KI-Text.
- **`/admin-ki moderation`** — Die KI meldet dem Team verdächtige Nachrichten eines Kanals.
- **`/admin-ki rätsel entfernen`** — Entfernt ein Rätsel.
- **`/admin-ki rätsel erstellen`** — Versteckt ein Rätsel mit Code und Belohnung für den Server.
- **`/admin-ki rätsel liste`** — Die Rätsel des Servers (der Code bleibt geheim).
- **`/admin-ki schalter`** — Schaltet eine KI-Funktion einzeln aus oder wieder ein.
- **`/admin-ki status`** — KI-Status im Server: Anbieter, Auswahl und Nutzung im Monat.
- **`/admin-ki stimme festlegen`** — Yokais Stimme: ein/aus, Tonfall und Kanäle für Begrüßungen.
- **`/admin-ki stimme sprechen`** — Yokai spricht eine Ansage in einem Kanal.
- **`/admin-ki team erste-antwort`** — Schaltet die erste automatische KI-Antwort in einem Ticket-Panel ein/aus.
- **`/admin-ki team protokoll-suchen`** — Durchsucht die Protokolle mit einer Frage (wer, was, wann).
- **`/admin-ki team regel`** — Sag, was du von AutoMod willst: ich schlage die Regel vor, du aktivierst sie.
- **`/admin-ki team ticket-zusammenfassung`** — Schaltet die KI-Zusammenfassung im Log beim Schließen eines Tickets ein/aus.
- **`/admin-ki team vorfall`** — Fasst die letzten Sicherheitsereignisse des Servers zusammen.
- **`/admin-ki verboten`** — Wörter oder Themen, die die KI ablehnen soll.
- **`/admin-ki wissen entfernen`** — Entfernt einen Eintrag aus der Wissensdatenbank.
- **`/admin-ki wissen hinzufügen`** — Fügt der Wissensdatenbank einen Eintrag hinzu.
- **`/admin-ki wissen liste`** — Die Einträge der Wissensdatenbank.
- **`/admin-ki übersetzung`** — Übersetzt jede Nachricht eines Kanals automatisch in eine Sprache.
- **`/admin-ki übersicht festlegen`** — Server-Zusammenfassung: Kanal, Uhrzeit, Häufigkeit und gelesene Kanäle.
- **`/admin-ki übersicht vorschau`** — Zeigt dir die aktuelle Zusammenfassung, ohne sie zu veröffentlichen.

## admin-meldungen

- **`/admin-meldungen alle-stoppen`** — Löscht alle Hinweise des Servers oder eines Kanals (mit Bestätigung).
- **`/admin-meldungen bekannter-feed`** — Anime- und Manga-News oder Gratisspiele aus bereits gewählten Feeds.
- **`/admin-meldungen bluesky`** — Meldet neue Beiträge eines Bluesky-Profils.
- **`/admin-meldungen format`** — Text oder Embed, gespeichertes Embed als Vorlage, YouTube-Shorts.
- **`/admin-meldungen live-rolle ankündigung`** — Kündigt in einem Kanal an, wer live geht.
- **`/admin-meldungen live-rolle ausgeschlossene`** — Mitglieder oder Rollen, die die Rolle einer Regel nie erhalten.
- **`/admin-meldungen live-rolle ausnahmen`** — Mitglieder, die die Rolle auch ohne die Wörter oder das Spiel erhalten.
- **`/admin-meldungen live-rolle entfernen`** — Entfernt eine Regel der «Live»-Rolle.
- **`/admin-meldungen live-rolle filter`** — Titelwörter, Spiele und benötigte Rolle einer Regel.
- **`/admin-meldungen live-rolle hinzufügen`** — Neue Regel: gibt wer live geht eine Rolle.
- **`/admin-meldungen live-rolle liste`** — Die Regeln der «Live»-Rolle des Servers.
- **`/admin-meldungen livestream`** — Prüft jetzt, ob ein Twitch-, Kick- oder YouTube-Kanal live ist.
- **`/admin-meldungen nachricht`** — Ändert den Text eines Hinweises (auch Twitch, YouTube, Kick).
- **`/admin-meldungen picarto`** — Meldet, wenn ein Picarto-Kanal live geht.
- **`/admin-meldungen plattformen entfernen`** — Entfernt einen Hinweis oder Webhook.
- **`/admin-meldungen plattformen feed`** — Folge einem RSS-/Atom-Feed.
- **`/admin-meldungen plattformen liste`** — Listet die Hinweise des Servers auf.
- **`/admin-meldungen plattformen live-rolle`** — Rolle für wer live ist.
- **`/admin-meldungen plattformen optionen`** — Optionen eines Hinweises: Rolle, Streamende, Knopf.
- **`/admin-meldungen plattformen rauswurf`** — Meldet, wenn ein Kick-Kanal live geht.
- **`/admin-meldungen plattformen social-anleitung`** — Hinweise für TikTok, Instagram und X.
- **`/admin-meldungen plattformen twitch`** — Meldet, wenn ein Twitch-Streamer live geht.
- **`/admin-meldungen plattformen webhook`** — Erstellt einen Webhook zum Veröffentlichen aus externen Diensten.
- **`/admin-meldungen plattformen youtube-live`** — Meldet, wenn ein YouTube-Kanal live geht.
- **`/admin-meldungen podcast`** — Sucht einen Podcast nach Name und meldet neue Folgen.
- **`/admin-meldungen subreddit`** — Meldet neue Beiträge eines Subreddits, als Text oder Embed.
- **`/admin-meldungen twitch-ereignisse`** — Erstellt Discord-Events aus dem Kalender eines Twitch-Kanals.
- **`/admin-meldungen verschieben`** — Verschiebt einen Hinweis in einen anderen Kanal.
- **`/admin-meldungen youtube`** — Fügt einen YouTube-Kanal über jeden Link hinzu: Video, Short, @Name, Playlist.

## admin-automatik

- **`/admin-automatik antworten anzeigen`** — Detail einer automatischen Antwort, auch der Rohtext.
- **`/admin-automatik antworten ausschließen`** — Nutzer, Kanäle und Rollen, die keine Antwort auslösen (10 pro Liste).
- **`/admin-automatik antworten bearbeiten`** — Ändert Antwort, Modus oder Limits einer automatischen Antwort.
- **`/admin-automatik antworten erstellen`** — Erstellt eine automatische Antwort.
- **`/admin-automatik antworten globale`** — Schaltet die automatischen Owner-Antworten in diesem Server ein/aus.
- **`/admin-automatik antworten leeren`** — Löscht alle automatischen Antworten des Servers.
- **`/admin-automatik antworten liste`** — Zeigt die automatischen Antworten des Servers.
- **`/admin-automatik antworten löschen`** — Löscht eine automatische Antwort.
- **`/admin-automatik auslöser entfernen`** — Entfernt einen Auslöser.
- **`/admin-automatik auslöser hinzufügen`** — Startet einen Tag automatisch: Reaktion, Intervall, Uhrzeit, Knopf, Rolle.
- **`/admin-automatik auslöser jetzt-starten`** — Startet einen Auslöser sofort, zum Testen.
- **`/admin-automatik auslöser liste`** — Die Auslöser des Servers.
- **`/admin-automatik planen`** — Plant eine sichere Aktion für später (Rolle, Nachricht, Kanal entsperren): bis zu 5.
- **`/admin-automatik skript fehler`** — Die letzten 10 Fehler des Skripts eines Tags.
- **`/admin-automatik slash entfernen`** — Entfernt einen Server-Befehl.
- **`/admin-automatik slash liste`** — Die Befehle und Menüs des Servers.
- **`/admin-automatik slash menü`** — Rechtsklick-Menüeinträge (auf Nutzer oder Nachricht), die mit einem Tag antworten.
- **`/admin-automatik slash veröffentlichen`** — Erstellt einen Server-Befehl, der mit einem Tag antwortet.

## admin-automod

- **`/admin-automod ausnahmen-liste kanal-entfernen`** — Hebt die Ausnahme eines Kanals auf.
- **`/admin-automod ausnahmen-liste kanal-hinzufügen`** — Nimmt einen Kanal von allen erweiterten AutoMod-Filtern aus.
- **`/admin-automod ausnahmen-liste rolle-entfernen`** — Hebt die Ausnahme einer Rolle auf.
- **`/admin-automod ausnahmen-liste rolle-hinzufügen`** — Nimmt eine Rolle von allen erweiterten AutoMod-Filtern aus.
- **`/admin-automod bereinigung`** — Räumt einen Kanal regelmäßig auf, nach Nachrichtentyp.
- **`/admin-automod bilder`** — Einstellungen des Filters für verdächtige Bilder.
- **`/admin-automod gruppe`** — Schaltet alle Regeln einer Gruppe ein oder aus.
- **`/admin-automod hass basis`** — Schaltet die Basisliste der Hassbeleidigungen ein oder aus.
- **`/admin-automod hass namen`** — Prüft Spitznamen und Anzeigenamen beim Beitritt und bei Änderungen.
- **`/admin-automod hass sperre`** — Vorbeugende Sperre von Hassäußerungen.
- **`/admin-automod hass status`** — Zeigt, wie die verbotenen Wörter eingestellt sind.
- **`/admin-automod hass test`** — Testet einen Text gegen die verbotenen Wörter, ohne zu handeln.
- **`/admin-automod hass verwarnungen`** — Verwarnungen für Hasswörter vor dem Timeout.
- **`/admin-automod hass wort`** — Fügt ein eigenes oder erlaubtes Wort hinzu oder entfernt es.
- **`/admin-automod hinweis`** — Benachrichtigt, wessen Nachricht AutoMod gelöscht hat.
- **`/admin-automod hitze`** — Hitze: Regeln geben Punkte, die mit der Zeit sinken; an der Schwelle folgt eine Strafe.
- **`/admin-automod listen`** — Öffnet das Panel der benannten Listen: Wörter und Domains.
- **`/admin-automod protokollkanal`** — Legt den Kanal für das Log der erweiterten AutoMod-Aktionen fest.
- **`/admin-automod regeln`** — Öffnet das AutoMod-Regelpanel: Bedingungen und Aktionen.
- **`/admin-automod stumm-dauer`** — Legt die Timeout-Dauer der AutoMod-Aktion 'mute' fest.
- **`/admin-automod sync`** — Erzwingt eine manuelle Synchronisierung der AutoMod-Regeln.
- **`/admin-automod verstoß-entfernen`** — Entfernt einen Verstoß aus dem AutoMod-Register.
- **`/admin-automod verstöße`** — Zeigt die AutoMod-Verstöße eines Nutzers, seitenweise.
- **`/admin-automod wörter entfernen`** — Entfernt ein verbotenes Wort.
- **`/admin-automod wörter hinzufügen`** — Fügt ein verbotenes Wort hinzu.
- **`/admin-automod wörter liste`** — Zeigt die konfigurierten verbotenen Wörter.
- **`/admin-automod zurücksetzen`** — Setzt einen Zähler der AutoMod-Regeln zurück.
- **`/admin-automod zustand`** — Zeigt die aktuelle Konfiguration der erweiterten AutoMod-Filter.
- **`/admin-automod übersicht`** — Übersicht der AutoMod-Verstöße des Servers, seitenweise.

## admin-automod-filter

- **`/admin-automod-filter aktionen-setzen`** — Legt fest, welche Aktionen bei einem erweiterten Filter ausgeführt werden.
- **`/admin-automod-filter anti-anhang`** — Konfiguriert Anti-Anhangsspam (zu viele Anhänge in kurzer Zeit).
- **`/admin-automod-filter anti-erwähnung`** — Konfiguriert Anti-Massenerwähnung (zu viele Nutzer in einer Nachricht).
- **`/admin-automod-filter anti-großbuchstaben`** — Konfiguriert Anti-Caps (zu viele Großbuchstaben).
- **`/admin-automod-filter anti-link-domain`** — Fügt eine Domain der Link-Erlaubnis-/Sperrliste hinzu oder entfernt sie.
- **`/admin-automod-filter anti-link-modus`** — Legt den Modus des Linkfilters fest.
- **`/admin-automod-filter anti-spam-emoji`** — Konfiguriert Anti-Spam für Emoji (zu viele Emoji in einer Nachricht).
- **`/admin-automod-filter anti-spam-nachrichten`** — Konfiguriert Anti-Spam für Nachrichten (zu viele in kurzer Zeit).
- **`/admin-automod-filter anti-spam-sticker`** — Konfiguriert Anti-Spam für Sticker (zu viele in kurzer Zeit).
- **`/admin-automod-filter anti-zalgo`** — Schaltet Anti-Zalgo ein/aus (Text mit ungewöhnlichen Diakritika).
- **`/admin-automod-filter einladungen`** — Schaltet die automatische Sperre von Discord-Einladungen ein/aus.
- **`/admin-automod-filter inhalt`** — Von den Filtern geprüfte Embeds und Weiterleitungen; verbotene Dateitypen.
- **`/admin-automod-filter medienkanal`** — Nur-Medien-Kanal, ohne Anhänge oder normal.
- **`/admin-automod-filter nachrichten`** — Wiederholte, zu kurze Nachrichten, Links und Erwähnungen über die Zeit (0 = aus).
- **`/admin-automod-filter notfall`** — Kanalsperre bei zu vielen Erwähnungen und AutoMod-Panikmodus.
- **`/admin-automod-filter phishing`** — Schaltet die Sperre von Phishing-Links ein/aus (Fake-Geschenke, Fake-Logins).
- **`/admin-automod-filter textform`** — Grenzen der Nachrichtenform: Zeilenumbrüche, Länge, Spoiler (0 = aus).

## admin-backup

- **`/admin-backup abbrechen`** — Stoppt das laufende Laden (was schon getan ist, bleibt).
- **`/admin-backup befördern`** — Befördert DIESEN Server (bisher Backup) zum neuen Main, wenn der ursprüngliche verloren ist.
- **`/admin-backup chat laden`** — Lädt einen gespeicherten Chat in einen Kanal, auch einen anderen.
- **`/admin-backup chat speichern`** — Speichert die letzten Nachrichten eines Kanals (bis zu 1000), um sie später neu zu laden.
- **`/admin-backup erstellen`** — Bereitet das Backup vor: Verbindungscode und Link für den neuen Server.
- **`/admin-backup exportieren`** — Exportiert Struktur, Kanäle, Rollen, Banne oder Reaktionen in eine Datei.
- **`/admin-backup haupt`** — Registriert diesen Server als 'main' für das Backup-System.
- **`/admin-backup importieren`** — Importiert die Struktur aus einer JSON-Datei, mit Wahl dessen, was angewendet wird.
- **`/admin-backup kopieren kanal`** — Kopiert einen Kanal mit Rechten; eine Kategorie mit ihren Kanälen.
- **`/admin-backup kopieren rolle`** — Kopiert eine Rolle mit Rechten und, nach Wahl, den Kanalrechten.
- **`/admin-backup laden`** — Lädt eine gespeicherte Kopie in diesen Server, mit Wahl der Teile.
- **`/admin-backup liste`** — Die gespeicherten Kopien mit Datum; mit einer Nummer, was eine Kopie enthält.
- **`/admin-backup löschen`** — Löscht eine gespeicherte Kopie oder alle (mit Bestätigung).
- **`/admin-backup register`** — Wer Backups, Vorlagen und Synchronisationen genutzt hat (letzte 20, 365 Tage).
- **`/admin-backup sammlung`** — Öffentliche Vorlagensammlung: Liste, Abstimmung, Nutzung und Vorschlag.
- **`/admin-backup speichern`** — Speichert eine datierte Kopie der Struktur dieses Servers.
- **`/admin-backup status`** — Fortschritt des letzten Ladens in diesem Server.
- **`/admin-backup verbinden`** — Verbindet DIESEN Server als Backup mit dem vom Hauptserver erhaltenen Code.
- **`/admin-backup vorlage`** — Vorlagen: fertige, eigene oder von Discord. Liste, Steckbrief, Nutzung und Teilen.
- **`/admin-backup wiederherstellung modus`** — Wähle, wie dieser Server die Nutzerwiederherstellung per OAuth2 handhabt.
- **`/admin-backup wiederherstellung nutzerliste`** — Stellt in DIESEM Server die Nutzer des letzten Snapshots eines anderen Servers wieder her.

## admin-willkommen

- **`/admin-willkommen abschied`** — Konfiguriert die Abschiedsnachricht.
- **`/admin-willkommen bild`** — Fügt dem Willkommen ein Bild mit Avatar, Name und Mitgliedsnummer hinzu.
- **`/admin-willkommen bilder`** — Eigene Willkommensbilder (höchstens 10): bei jedem Beitritt wird eines zufällig gewählt.
- **`/admin-willkommen boost`** — Konfiguriert die Boost-Nachricht.
- **`/admin-willkommen embed`** — Nutzt ein gespeichertes Embed für Willkommen, DM oder Abschied.
- **`/admin-willkommen extra`** — Willkommen: DM, Varianten, Reaktionen; Bann- und Abschiedsnachrichten.
- **`/admin-willkommen nachricht`** — Konfiguriert die Willkommensnachricht.
- **`/admin-willkommen thema-hinweis`** — Meldet in einem Kanal, wenn sich das Thema eines Kanals ändert.
- **`/admin-willkommen vorschau`** — Zeigt eine Vorschau, wie eine Nachricht aussähe.

## admin-bot

- **`/admin-bot alias entfernen`** — Entfernt einen Alias (ein Standard-Alias wird nur hier ausgeschaltet).
- **`/admin-bot alias hinzufügen`** — Erstellt oder ändert einen Alias: ein Kurzname für einen Befehl.
- **`/admin-bot alias liste`** — Zeigt die Aliasse des Servers.
- **`/admin-bot alias präfix`** — Zeigt oder fügt ein Präfix neben «!» für Aliasse und eigene Befehle hinzu.
- **`/admin-bot einrichtung aktivieren`** — Schaltet die Bot-Module nach Kategorie ein oder aus.
- **`/admin-bot einrichtung bot-identität`** — Name und Logo der anderen iYokai-Bots in diesem Server.
- **`/admin-bot einrichtung einrichtungsassistent`** — Konfiguriert Rollen und Bot-Module Schritt für Schritt, eine Kategorie nach der anderen.
- **`/admin-bot einrichtung geführter`** — Ersteinrichtung oder Änderung, Schritt für Schritt und mit Übersicht.
- **`/admin-bot premium aussehen`** — Avatar, Banner und Beschreibung des Bots in diesem Server (Premium).
- **`/admin-bot premium einlösen`** — Löse einen Premium-Code für diesen Server ein.
- **`/admin-bot premium entsperren`** — Schaltet ein Premium-Modul 30 Tage lang mit Münzen der Server-Kasse frei.
- **`/admin-bot premium marke`** — Nutze einen Bot mit deinem Namen und Avatar (Premium).
- **`/admin-bot premium platz-freigeben`** — Entferne deinen Premium-Platz von diesem Server.
- **`/admin-bot premium schlüssel`** — Nutze deinen API-Schlüssel für KI-Dienste: gibt die VIP-Stufe.
- **`/admin-bot premium status`** — Zeigt, wie Premium in diesem Server freigeschaltet ist.
- **`/admin-bot premium zuweisen`** — Setze einen deiner Premium-Plätze auf diesen Server.
- **`/admin-bot richtlinie befehl`** — Schaltet einen einzelnen Befehl aus oder wieder ein.
- **`/admin-bot richtlinie diagnose`** — Findet heraus, warum ein Befehl hier nicht funktioniert.
- **`/admin-bot richtlinie erforderliche-rolle`** — Wer einen Befehl nutzt, braucht eine bestimmte Rolle.
- **`/admin-bot richtlinie ignorieren`** — Der Bot ignoriert eine Rolle oder einen Nutzer.
- **`/admin-bot richtlinie kanäle`** — Wo der Bot auf Befehle antwortet.
- **`/admin-bot richtlinie liste`** — Zeigt die Befehlsrichtlinie und setzt auf Wunsch eine Liste zurück.
- **`/admin-bot sprache setzen`** — Legt die Sprache dieses Servers fest.
- **`/admin-bot sprache zeigen`** — Zeigt die für diesen Server eingestellte Sprache.

## admin-bot-konfig

- **`/admin-bot-konfig antworten`** — Bot-Antworten: privat, nach einer Weile gelöscht, Farben.
- **`/admin-bot-konfig aufräumen`** — Gelöschte Kanäle und Rollen: was aus der Konfiguration bereinigt wird und wann (nach 7 Tagen).
- **`/admin-bot-konfig berechtigungen`** — Zeigt die Berechtigungsstufe eines Mitglieds und warum.
- **`/admin-bot-konfig bot-spitzname`** — Ändert den Namen des Bots in diesem Server.
- **`/admin-bot-konfig export`** — Exportiert die Konfiguration dieses Servers in eine Datei.
- **`/admin-bot-konfig import`** — Importiert eine mit /admin-bot-konfig export exportierte Konfiguration.
- **`/admin-bot-konfig meldekanal`** — Legt den Meldungskanal fest.
- **`/admin-bot-konfig synchronisieren`** — Schreibt die Befehlsrechte dieses Servers neu.
- **`/admin-bot-konfig team`** — Admin-, Mod- und Bann-Rollen des Bots: Liste und Auswahl.
- **`/admin-bot-konfig verlauf`** — Zeigt die letzten Konfigurationsänderungen.
- **`/admin-bot-konfig vorschlagskanal`** — Legt den Vorschlagskanal fest.
- **`/admin-bot-konfig zurückrollen`** — Stellt den vorherigen Wert einer Änderung wieder her.
- **`/admin-bot-konfig zurücksetzen`** — Setzt die Konfiguration dieses Servers zurück (und auf Wunsch alle Daten nach 30 Tagen).

## admin-wirtschaft

- **`/admin-wirtschaft ankündigungen clan-aus`** — Deaktiviert die automatische Ansage der Top-3-Gilden.
- **`/admin-wirtschaft ankündigungen clan-setzen`** — Legt den Kanal für die Ansage der Top-3-Gilden des Monats fest.
- **`/admin-wirtschaft ankündigungen sieger-aus`** — Deaktiviert die Ansage der Monatssieger.
- **`/admin-wirtschaft ankündigungen sieger-setzen`** — Legt den Kanal für die Ansage der Monatssieger fest.
- **`/admin-wirtschaft belohnungen`** — Tagesbelohnung, Tagesserie, wöchentlich, monatlich und Arbeit.
- **`/admin-wirtschaft drop`** — Zufalls-Drops: Wahrscheinlichkeit, Beträge, Pause und Kanal.
- **`/admin-wirtschaft grenzen`** — Startguthaben, Guthabenlimit, Spieleinsätze und Guthaben der Gehenden.
- **`/admin-wirtschaft inventare-leeren`** — Leert die Inventare des ganzen Servers (Servername eingeben).
- **`/admin-wirtschaft lobby-vergeben`** — Teilnahmepreis: gibt Coins an alle, die JETZT im Sprachkanal sind, aus der Server-Kasse.
- **`/admin-wirtschaft münzen`** — Ändert das Guthaben eines Mitglieds.
- **`/admin-wirtschaft premium-kasse`** — Schaltet einen Monat Premium-Bot frei und zahlt aus der Kasse.
- **`/admin-wirtschaft rolle`** — Gibt allen Mitgliedern einer Rolle Münzen oder nimmt sie ihnen.
- **`/admin-wirtschaft schenkbar`** — Legt fest, ob ein Shop-Gegenstand verschenkt werden kann.
- **`/admin-wirtschaft shop-bearbeiten`** — Ändert einen Shop-Gegenstand (Preis, Bestand, benötigte Rolle...).
- **`/admin-wirtschaft shop-entfernen`** — Entfernt einen Gegenstand aus dem Shop.
- **`/admin-wirtschaft shop-hinzufügen`** — Fügt dem Shop einen Gegenstand hinzu.
- **`/admin-wirtschaft sieger-vergeben`** — Siegerpreis: gibt einem Mitglied Coins aus der Server-Kasse.
- **`/admin-wirtschaft statistiken`** — Münzen im Umlauf im Server und ihre Verteilung.
- **`/admin-wirtschaft status`** — Alle Wirtschaftsregeln auf einmal.
- **`/admin-wirtschaft truhe`** — Lässt Münztruhen in einem Kanal erscheinen.
- **`/admin-wirtschaft zurücksetzen`** — Setzt die Guthaben des ganzen Servers zurück (Servername eingeben).

## admin-wirtschaft-shop

- **`/admin-wirtschaft-shop angebot blitz`** — Startet ein zeitlich begrenztes Blitzangebot mit Kaufknopf.
- **`/admin-wirtschaft-shop angebot schließen`** — Beendet das Blitzangebot eines Gegenstands sofort.
- **`/admin-wirtschaft-shop ereignis bonus`** — Lass einen zeitlich begrenzten Bonus im Chat: der Erste verdient eine Weile mehr.
- **`/admin-wirtschaft-shop ereignis code`** — Wirf einen Code in den Chat: wer ihn zuerst tippt, gewinnt die Münzen.
- **`/admin-wirtschaft-shop ereignis schließen`** — Beendet das laufende Münzevent.
- **`/admin-wirtschaft-shop ereignis server`** — Zeitbonus für den ganzen Server, sofort (Arbeit und Belohnung).
- **`/admin-wirtschaft-shop ereignis starten`** — Startet das Event: wer im Kanal schreibt, erhält Münzen.
- **`/admin-wirtschaft-shop ereignis tombola`** — Eine von der Server-Kasse bezahlte Tombola: wer klickt, kann den Preis gewinnen.
- **`/admin-wirtschaft-shop ereignis zufällige`** — Schaltet die Zufallsevents des Servers in einem Kanal ein/aus.
- **`/admin-wirtschaft-shop fonds geben`** — Gib einem Mitglied einen an den Preisfonds gespendeten Gegenstand.
- **`/admin-wirtschaft-shop gegenstand-aktion`** — Was ein Shop-Gegenstand bei Benutzung tut: Münzen, eine Rolle oder eine Kreatur.
- **`/admin-wirtschaft-shop gehälter auto`** — Zahlt die Gehälter automatisch zu einer (UTC-)Stunde und setzt die Münzen pro Nachricht.
- **`/admin-wirtschaft-shop gehälter entfernt`** — Entfernt das Gehalt oder die Steuer einer Rolle.
- **`/admin-wirtschaft-shop gehälter festlegen`** — Gehalt (positiv) oder Steuer (negativ) für eine Rolle.
- **`/admin-wirtschaft-shop gehälter liste`** — Gehälter und Steuern pro Rolle und die Nachrichtenregeln.
- **`/admin-wirtschaft-shop gehälter lotterie`** — Lotteriepreis und erstatteter Verlustanteil.
- **`/admin-wirtschaft-shop gewinn erstellen`** — Erstelle einen Verdienstbefehl: wer ihn nutzt, erhält Münzen, mit Pause.
- **`/admin-wirtschaft-shop gewinn löschen`** — Lösche einen Verdienstbefehl des Servers.
- **`/admin-wirtschaft-shop rezept erstellen`** — Erstellt ein Rezept: bestimmte Gegenstände werden zu einem anderen.
- **`/admin-wirtschaft-shop rezept löschen`** — Löscht ein Rezept.
- **`/admin-wirtschaft-shop rotation gegenstand`** — Nimmt einen Gegenstand in die Rotation auf (oder heraus).
- **`/admin-wirtschaft-shop rotation wieviele`** — Wie viele rotierende Gegenstände täglich in der Auslage sind (0 = aus).
- **`/admin-wirtschaft-shop stimme-abgeben`** — Die Belohnung des Servers für Bot-Votes (ohne Werte: der Status).

## admin-spiele

- **`/admin-spiele aussetzung`** — Sperre eine Person vom Spiel, schalte sie wieder frei oder entscheide über ihren Antrag.
- **`/admin-spiele auto foto-entfernen`** — Entfernt das Foto eines Mitgliederautos (eines oder alle).
- **`/admin-spiele dienste`** — Schaltet externe Dienste ein/aus: Lemmy-Bilder und GIF-Suche.
- **`/admin-spiele karten pakete`** — Welche Kartenpakete im Server aktiv sind.
- **`/admin-spiele leinwand einstellungen`** — Pause, Kosten zum Überspringen und öffentliche Seite der Leinwand.
- **`/admin-spiele leinwand entsperren`** — Hebt die Sperre einer Person für die Pixelleinwand auf.
- **`/admin-spiele leinwand nutzer-entfernen`** — Entfernt alle von einer Person gesetzten Pixel von der Leinwand.
- **`/admin-spiele leinwand sperren`** — Sperrt eine Person für die Pixelleinwand.
- **`/admin-spiele leinwand zurücksetzen`** — Leert die ganze Pixelleinwand des Servers.
- **`/admin-spiele punktestände zurücksetzen`** — Setzt die Punkte eines Wettkampfs zurück (mit Bestätigung).
- **`/admin-spiele quiz auflisten`** — Die vom Server geladenen Quizfragen.
- **`/admin-spiele quiz entfernen`** — Entfernt eine vom Server geladene Frage.
- **`/admin-spiele quiz laden`** — Lädt Quizfragen aus einer CSV- oder JSON-Datei.
- **`/admin-spiele quiz regeln`** — Quizregeln: Punkte, Zeit, gezeigte Antwort, der Bot spielt mit.
- **`/admin-spiele telefon kanal`** — Der Telefonkanal des Servers.
- **`/admin-spiele telefon register`** — Die letzten Anrufe des Servers: nur Server, Uhrzeit und Dauer.
- **`/admin-spiele telefon sperren`** — Sperrt oder entsperrt eine Person oder einen anderen Server fürs Telefon.
- **`/admin-spiele telefon zustimmung`** — Schaltet das Telefon ein oder aus: standardmäßig aus.
- **`/admin-spiele tippen auflisten`** — Die Tipptexte des Servers.
- **`/admin-spiele tippen entfernen`** — Entfernt einen Tipptext.
- **`/admin-spiele tippen hinzufügen`** — Fügt einen Text für das Tippspiel hinzu (Fenster).
- **`/admin-spiele zählspiel importieren`** — Bringt Punktestände aus einer CSV- oder JSON-Datei in einen Kanal.
- **`/admin-spiele zählspiel kanal`** — Wähle die Zählkanäle (bis zu 10) und die Art.
- **`/admin-spiele zählspiel meilenstein`** — Rolle oder Nachricht, wenn das Zählen eine Zahl erreicht.
- **`/admin-spiele zählspiel regeln`** — Strafe nach einem Fehler und Rolle des zuletzt Zählenden.

## admin-verlosung

- **`/admin-verlosung abbrechen`** — Bricht eine laufende Verlosung ab, ohne Gewinner.
- **`/admin-verlosung bearbeiten`** — Ändert Dauer, Gewinner, Preis oder Bild einer Verlosung.
- **`/admin-verlosung geführter`** — Erstellt eine Verlosung Schritt für Schritt: Preis, Dauer, Kanal und Bedingungen.
- **`/admin-verlosung geplante`** — Geplante Verlosungen: auflisten (auch fehlerhafte) oder abbrechen.
- **`/admin-verlosung liste`** — Die laufenden Verlosungen im Server.
- **`/admin-verlosung optionen`** — Aussehen, Nachrichten, Log und ausgeschlossene Rollen der Verlosungen.
- **`/admin-verlosung schließen`** — Beendet eine Verlosung vorzeitig und zieht die Gewinner.
- **`/admin-verlosung starten`** — Startet eine Verlosung.
- **`/admin-verlosung teilnehmer`** — Wer an einer Verlosung teilnimmt, in Seiten zu 20.
- **`/admin-verlosung vorlage`** — Verlosungsvorlagen: speichern, auflisten, löschen, starten.

## admin-einladungen

- **`/admin-einladungen angleichen`** — Liest die Einladungen von Discord neu und vergleicht sie mit den gespeicherten Beitritten.
- **`/admin-einladungen ausschließen`** — Verbirgt Mitglieder oder Rollen in der Einladungsrangliste.
- **`/admin-einladungen bonus`** — Fügt einem Mitglied Einladungen hinzu oder nimmt sie (Team-Punkte).
- **`/admin-einladungen codes`** — Die von einem Mitglied erstellten Einladungscodes, in Seiten zu 10.
- **`/admin-einladungen einstellungen`** — Einladungsregister, persönlicher Link und nicht gezählte Beitritte.
- **`/admin-einladungen erstellen`** — Erstellt eine Einladung ohne Ablauf, mit Name und Rolle.
- **`/admin-einladungen exportieren`** — Exportiert Beitritte, Rangliste oder Codes in eine Datei.
- **`/admin-einladungen label`** — Gibt einem Code einen Namen, mit einer Rolle für Beitretende.
- **`/admin-einladungen löschen`** — Löscht Einladungen: eine, wenig genutzte oder die eines Kanals.
- **`/admin-einladungen statistiken`** — Wie viele durch Einladungen gewonnene Mitglieder bleiben und aktiv sind.
- **`/admin-einladungen zurücksetzen`** — Löscht den Einladungsverlauf und die Boni des Servers.

## admin-stufen

- **`/admin-stufen ankündigung`** — Wo und wann Level-ups angesagt werden.
- **`/admin-stufen anzeigen`** — Zeigt die Stufeneinstellungen dieses Servers.
- **`/admin-stufen ausschließen`** — Ein Kanal, eine Kategorie oder eine Rolle gibt keine XP (erneut ausführen zum Aufheben).
- **`/admin-stufen belohnungen entfernen`** — Entfernt eine konfigurierte Belohnungsrolle.
- **`/admin-stufen belohnungen hinzufügen`** — Weist eine Rolle zu, wer eine Stufe erreicht.
- **`/admin-stufen belohnungen liste`** — Zeigt die konfigurierten Belohnungsrollen dieses Servers.
- **`/admin-stufen belohnungen modus`** — Belohnungsrollen: alle behalten oder nur die höchste.
- **`/admin-stufen diagnose`** — Erklärt, warum ein Mitglied in einem Kanal keine XP bekommt.
- **`/admin-stufen fortschritt`** — Schaltet Missionen, Serien, Meilensteine und Pässe ein/aus und setzt das Serverziel.
- **`/admin-stufen karte`** — Zeigt oder verbirgt in diesem Server Bildhintergründe von Karten und Profilen.
- **`/admin-stufen laden`** — Fragt vor jedem Shop-Kauf nach Bestätigung (abschaltbar).
- **`/admin-stufen mitglied`** — Ändert XP und Stufe eines Mitglieds.
- **`/admin-stufen multiplikator`** — XP-Multiplikator in einem Kanal oder für eine Rolle (Faktor 1 = hebt die Regel auf).
- **`/admin-stufen rollen-rangliste`** — Eine Rolle für den Ersten der XP-Rangliste, die Top 3 oder Top 10 (stündlich aktualisiert).
- **`/admin-stufen xp`** — Wie viele XP und Coins man verdient und wie Multiplikatoren sich summieren.
- **`/admin-stufen zurücksetzen auto`** — Setzt zurück, wer geht oder gebannt wird; sperrt XP und Resets für den Owner.
- **`/admin-stufen zurücksetzen importieren`** — Lädt XP aus einer von einem anderen Bot exportierten JSON- oder CSV-Datei.
- **`/admin-stufen zurücksetzen server`** — Setzt die XP des ganzen Servers zurück (erst eine Sicherheitskopie).
- **`/admin-stufen zurücksetzen wiederherstellen`** — Stellt die XP aus einer Sicherheitskopie wieder her (30 Tage gültig).

## admin-stufen-gewinn

- **`/admin-stufen-gewinn befehle`** — Schaltet XP für Slash-Befehle ein/aus (standardmäßig aus).
- **`/admin-stufen-gewinn formel`** — Wählt die Stufenkurve und berechnet alle Stufen neu.
- **`/admin-stufen-gewinn kanäle`** — Gibt XP in allen Kanälen außer den ausgeschlossenen oder nur in denen der Liste.
- **`/admin-stufen-gewinn kontexte`** — Ob Threads, Forenbeiträge und Chats der Sprachkanäle XP geben.
- **`/admin-stufen-gewinn nachrichten`** — XP pro Nachricht: fest oder pro Wort, plus Bonus für lange Nachrichten oder mit Bildern.
- **`/admin-stufen-gewinn präfixe`** — Präfixe anderer Bots: Nachrichten, die so beginnen, geben keine XP.
- **`/admin-stufen-gewinn reaktionen`** — XP für gegebene und erhaltene Reaktionen (standardmäßig aus).
- **`/admin-stufen-gewinn sprachkanal`** — Sprach-XP: Mindestpersonen im Kanal und Anti-Farm-Kontrolle.

## admin-stufen-ruf

- **`/admin-stufen-ruf belohnung`** — Rollen bei einer Rufschwelle (ohne Schwelle: die Liste).
- **`/admin-stufen-ruf einstellungen`** — Schaltet den Ruf ein und wähle Name, Pause, Limits, Rollen und «Danke».
- **`/admin-stufen-ruf festlegen`** — Legt die Rufpunkte eines Mitglieds fest.
- **`/admin-stufen-ruf löschen`** — Setzt den Ruf eines Mitglieds auf null.
- **`/admin-stufen-ruf zurücksetzen`** — Setzt den Ruf des ganzen Servers zurück (Bestätigungswort nötig).

## admin-protokoll

- **`/admin-protokoll ereignisse`** — Schaltet jedes einzelne Log-Ereignis ein oder aus.
- **`/admin-protokoll exportieren`** — Exportiert den vollständigen Ereignisverlauf des Servers als JSON-Datei.
- **`/admin-protokoll format`** — Schreibe den Text eines Log-Ereignisses selbst, mit Platzhaltern. Ohne Text: zurück zum alten.
- **`/admin-protokoll forum-erstellen`** — Erstellt ein privates Log-Forum: ein Beitrag je Typ.
- **`/admin-protokoll forumansicht`** — Ein Forum mit einem Beitrag pro Kanal oder Fall. Ohne Forum ist die Ansicht aus.
- **`/admin-protokoll ignorieren`** — Was die Logs nicht erfassen (Kanäle, Nutzer, Rollen; Texte nur bei Nachrichten).
- **`/admin-protokoll kanal`** — Legt den Kanal (oder das Forum) der Server-Logs fest.
- **`/admin-protokoll kanalarchiv`** — Lädt die letzten Nachrichten eines Kanals in eine Datei, auch gerade gelöschte.
- **`/admin-protokoll kanäle-erstellen`** — Erstellt eine private Kategorie mit einem Kanal je Log-Typ.
- **`/admin-protokoll route`** — Sendet nur einen Ereignistyp in einen eigenen Kanal. Ohne Kanal: zurück zum Gruppenkanal.
- **`/admin-protokoll schnappschuss`** — Ein Kanal auf einer privaten, ablaufenden Webseite. Erstellen, auflisten oder entfernen.
- **`/admin-protokoll status`** — Zeigt, wohin die Server-Logs gehen.
- **`/admin-protokoll suchen kanal`** — Zeigt den Ereignisverlauf eines Kanals.
- **`/admin-protokoll suchen nutzer`** — Zeigt den Ereignisverlauf eines Nutzers.
- **`/admin-protokoll suchen rolle`** — Zeigt den Ereignisverlauf einer Rolle.
- **`/admin-protokoll webhook`** — Sendet Logs über einen Kanal-Webhook, gruppiert, mit eigenen Limits.

## admin-nachrichten

- **`/admin-nachrichten angeheftet entfernen`** — Entfernt die Sticky-Nachricht eines Kanals.
- **`/admin-nachrichten angeheftet festlegen`** — Legt die Sticky-Nachricht eines Kanals fest.
- **`/admin-nachrichten angeheftet liste`** — Listet die angehefteten Nachrichten des Servers auf.
- **`/admin-nachrichten auto`** — Automatismen: Zitate, Linkkorrektur, Ankündigungsveröffentlichung, Kürzer.
- **`/admin-nachrichten embed bearbeiten`** — Ändert ein gespeichertes Embed (und die bereits veröffentlichte Nachricht).
- **`/admin-nachrichten embed erstellen`** — Erstellt ein Embed und zeigt die Vorschau.
- **`/admin-nachrichten embed farbe`** — Die Standardfarbe deiner Embeds (leer zum Entfernen).
- **`/admin-nachrichten embed json`** — Importiert ein Embed aus JSON oder exportiert es in eine Datei.
- **`/admin-nachrichten embed liste`** — Zeigt die gespeicherten Embeds.
- **`/admin-nachrichten embed löschen`** — Löscht ein gespeichertes Embed (die veröffentlichte Nachricht bleibt).
- **`/admin-nachrichten embed schaltflächen`** — Fügt die Knöpfe eines Embeds hinzu oder entfernt sie (Link oder Tag zeigen).
- **`/admin-nachrichten embed veröffentlichen`** — Sendet ein gespeichertes Embed in einen Kanal.
- **`/admin-nachrichten erinnerung`** — Fürs Team: die in diesem Server gesetzten Erinnerungen.
- **`/admin-nachrichten geplante abbrechen`** — Bricht eine geplante Nachricht ab.
- **`/admin-nachrichten geplante erstellen`** — Plant eine Nachricht.
- **`/admin-nachrichten geplante liste`** — Zeigt die geplanten Nachrichten dieses Servers.
- **`/admin-nachrichten geplante überspringen`** — Überspringt die nächste Runde einer sich wiederholenden Nachricht.
- **`/admin-nachrichten schreiben`** — Lässt den Bot in einem Kanal eine Nachricht schreiben.

## admin-nachrichten-tags

- **`/admin-nachrichten-tags aktionen`** — Sichere Tag-Aktionen: Rolle, Nachricht, Reaktion (bis zu 3).
- **`/admin-nachrichten-tags alias`** — Alternative Namen eines Tags (höchstens 3).
- **`/admin-nachrichten-tags antworten`** — Gib einem Tag bis zu 5 Antworten, jede mit eigenem Gewicht.
- **`/admin-nachrichten-tags bearbeiten`** — Ändert einen benutzerdefinierten Befehl.
- **`/admin-nachrichten-tags ersetzen`** — Ändert einen Text in allen Tags, nach der Vorschau.
- **`/admin-nachrichten-tags erstellen`** — Erstellt einen benutzerdefinierten Befehl.
- **`/admin-nachrichten-tags ersteller`** — Wähle die Rolle, die eigene Tags mit /werkzeuge-server tag erstellen erstellen darf.
- **`/admin-nachrichten-tags exportieren`** — Exportiert die Server-Tags in einen Code oder eine Datei.
- **`/admin-nachrichten-tags gruppen`** — Regeln pro Tag-Gruppe: nur ein Kanal und/oder eine benötigte Rolle.
- **`/admin-nachrichten-tags importieren`** — Importiert Tags aus einem Code oder einer JSON-Datei.
- **`/admin-nachrichten-tags info`** — Steckbrief eines Tags: Autor, Nutzungen, alternative Namen und Rohtext.
- **`/admin-nachrichten-tags liste`** — Zeigt die benutzerdefinierten Befehle des Servers.
- **`/admin-nachrichten-tags löschen`** — Löscht einen benutzerdefinierten Befehl.
- **`/admin-nachrichten-tags optionen`** — Wie sich ein Tag verhält: Recht, Ziel, wo es antwortet.
- **`/admin-nachrichten-tags präfix`** — Fügt neben «!» ein Präfix hinzu, um Befehle durch Schreiben im Kanal zu nutzen.
- **`/admin-nachrichten-tags verbote`** — Verbietet ein Tag für eine Rolle, einen Kanal oder Nutzer (höchstens 10 pro Liste).

## admin-module

- **`/admin-module bewerbungen erstellen`** — Erstellt ein Formular oder eine Bewerbung.
- **`/admin-module bewerbungen liste`** — Die Formulare dieses Servers.
- **`/admin-module bewerbungen löschen`** — Löscht ein Formular und seine Antworten.
- **`/admin-module geburtstage kanal`** — Wähle den Wunschkanal (leer zum Ausschalten).
- **`/admin-module geburtstage mitglied`** — Erfasst den Geburtstag eines Mitglieds (nur Tag und Monat).
- **`/admin-module geburtstage rolle`** — Eine Rolle für 24 Stunden für Geburtstagskinder (leer zum Entfernen).
- **`/admin-module geburtstage status`** — Wie die Geburtstagswünsche eingestellt sind.
- **`/admin-module starboard ausgeschlossene`** — Kanäle, die nie im Starboard landen (höchstens 25).
- **`/admin-module starboard deaktivieren`** — Schaltet das Starboard aus.
- **`/admin-module starboard festlegen`** — Wähle den Starboard-Kanal und die Sternschwelle.
- **`/admin-module starboard schwelle`** — Ändert, wie viele Sterne fürs Starboard nötig sind.
- **`/admin-module starboard status`** — Wie das Starboard eingestellt ist.
- **`/admin-module statistiken diagnose`** — Warum werden die Statistiken nicht gezählt?
- **`/admin-module statistiken einstellungen`** — Statistikfilter: Kanäle, Mitglieder, Rollen, wer sie sieht.
- **`/admin-module statistiken exportieren`** — Exportiert Statistiken, Zähler und Regeln des Servers als ZIP-Datei.
- **`/admin-module statistiken liste`** — Zeigt Regeln und Ausschlüsse der Statistiken.
- **`/admin-module statistiken rolle-löschen`** — Löscht eine Regel der Aktivitätsrollen.
- **`/admin-module statistiken rolle-vergeben`** — Gib aktiven Mitgliedern eine Rolle und nimm sie, wenn sie aufhören.
- **`/admin-module umfragen gewichte`** — Gib der Stimme einer Rolle in Umfragen ein Gewicht (max. 25 Rollen).
- **`/admin-module zitate aktion`** — Exportiert, importiert oder löscht die Zitate (JSON).
- **`/admin-module zähler bearbeiten`** — Ändert das Label oder Ziel eines Zählers.
- **`/admin-module zähler erstellen`** — Erstellt einen Kanal, der eine Zahl anzeigt.
- **`/admin-module zähler kategorie`** — Erstellt eine Kategorie mit den meistgenutzten Zählern.
- **`/admin-module zähler liste`** — Zeigt die Zähler des Servers.
- **`/admin-module zähler löschen`** — Hört auf, einen Zähler zu aktualisieren (der Kanal bleibt).
- **`/admin-module zähler zurücksetzen`** — Hört auf, alle Zähler zu aktualisieren (die Kanäle bleiben).

## admin-musik

- **`/admin-musik anfragekanal`** — Kanal, in dem ein Titel zum Einreihen getippt wird, mit Player.
- **`/admin-musik einstellungen`** — Ändert die Musikeinstellungen des Servers.
- **`/admin-musik klang-rollen`** — Wer einen Klang nutzen darf: erlaubte oder verbotene Rollen.
- **`/admin-musik klang-teilen`** — Lege fest, ob Server-Klänge in anderen Servern genutzt werden und umgekehrt.
- **`/admin-musik übersicht`** — Zeigt alle Musikeinstellungen des Servers.

## admin-rollen

- **`/admin-rollen auswahl`** — Rollen, die Mitglieder sich selbst mit /werkzeuge rolle nehmen.
- **`/admin-rollen auto entfernen`** — Entfernt eine Rolle, die Beitretenden automatisch gegeben wird.
- **`/admin-rollen auto hinzufügen`** — Fügt eine Rolle hinzu, die Beitretenden automatisch gegeben wird.
- **`/admin-rollen auto liste`** — Zeigt die automatischen Rollen des Servers.
- **`/admin-rollen auto merken`** — Gibt Rollen zurück, wenn jemand geht und innerhalb einer Zeit wiederkommt.
- **`/admin-rollen auto rollen-merken`** — Wähle, welche Rollen Rückkehrern zurückgegeben werden und welche nie.
- **`/admin-rollen auto synchronisieren`** — Gibt die automatischen Rollen auch den bereits im Server befindlichen Mitgliedern.
- **`/admin-rollen bearbeiten`** — Ändert Name, Farbe und Optionen einer Rolle.
- **`/admin-rollen diagnose`** — Finde heraus, warum der Bot eine Rolle nicht vergeben kann.
- **`/admin-rollen entfernen`** — Nimmt einem Mitglied eine oder mehrere Rollen, auch zeitlich begrenzt.
- **`/admin-rollen erstellen`** — Erstellt eine neue Rolle.
- **`/admin-rollen geben`** — Gibt einem Mitglied eine oder mehrere Rollen, auch zeitlich begrenzt.
- **`/admin-rollen masse-stoppen`** — Stoppt den laufenden Massenvorgang.
- **`/admin-rollen masse`** — Gibt oder nimmt vielen Mitgliedern zugleich eine Rolle, mit Filtern.
- **`/admin-rollen sprachkanal`** — Eine Rolle für wer in einem Sprachkanal ist.
- **`/admin-rollen zurücksetzen`** — Nimmt einem Mitglied alle Rollen, mit Bestätigung.

## admin-rollen-menü

- **`/admin-rollen-menü bearbeiten`** — Ändert Titel, Beschreibung oder Verhalten eines bereits veröffentlichten Menüs.
- **`/admin-rollen-menü bild`** — Setzt ein Bild in die Menünachricht (Anhang oder Adresse).
- **`/admin-rollen-menü entfernen`** — Entfernt eine Option aus einem Rollenmenü.
- **`/admin-rollen-menü erstellen`** — Erstellt ein neues Rollenmenü.
- **`/admin-rollen-menü extra-rollen`** — Eine Menüoption gibt auch weitere Rollen (höchstens 5 insgesamt).
- **`/admin-rollen-menü farben`** — Nutzt die Rollen eines «unique»-Menüs als Namensfarbpalette.
- **`/admin-rollen-menü geführt`** — Erstellt ein Rollenmenü in Schritten: Typ, Text, Kanal, Rollen und Emoji.
- **`/admin-rollen-menü gruppe`** — Verbindet mehrere Menüs: zusammen behält man nur eine Rolle. Leerer Name: trennen.
- **`/admin-rollen-menü hinzufügen`** — Fügt einem Rollenmenü eine Option hinzu.
- **`/admin-rollen-menü kanal`** — Erstellt einen Kanal für Rollenmenüs: alle lesen, nur der Bot schreibt.
- **`/admin-rollen-menü leeren`** — Löscht alle Rollenmenüs des Servers oder eines Kanals.
- **`/admin-rollen-menü liste`** — Zeigt die Rollenmenüs des Servers, mit IDs.
- **`/admin-rollen-menü löschen`** — Löscht ein Rollenmenü.
- **`/admin-rollen-menü option`** — Ändert Emoji, Label, Beschreibung, Farbe oder Platz einer Menüoption.
- **`/admin-rollen-menü persönlich`** — Gibt oder nimmt einem Mitglied die persönliche Rolle (Name und Farbe von ihm gewählt).
- **`/admin-rollen-menü reparieren`** — Setzt die Bot-Reaktionen auf einem Reaktionsmenü zurück, wenn jemand sie entfernt hat.
- **`/admin-rollen-menü verschieben`** — Hängt ein Reaktionsmenü an eine bereits geschriebene Nachricht oder verschiebt es.
- **`/admin-rollen-menü viele-hinzufügen`** — Fügt einem Menü mehrere Emoji-Rolle-Paare auf einmal hinzu.
- **`/admin-rollen-menü vorlage`** — Erstellt ein Menü aus einer Vorlage: Verifizierung, Benachrichtigungen, Farben, Interessen.
- **`/admin-rollen-menü zugang`** — Beschränkt ein Menü auf bestimmte Rollen oder schließt andere aus.

## admin-sicherheit

- **`/admin-sicherheit alt liste`** — Die von der Web-Prüfung gefundenen Doppelkonten.
- **`/admin-sicherheit eskalation aktivieren`** — Aktiviert die Eskalationsleiter.
- **`/admin-sicherheit eskalation deaktivieren`** — Deaktiviert die Eskalationsleiter.
- **`/admin-sicherheit eskalation reset-tage-setzen`** — Tage guter Führung, um den Zähler zurückzusetzen.
- **`/admin-sicherheit eskalation schritt-entfernen`** — Entfernt eine Stufe aus der eigenen Leiter.
- **`/admin-sicherheit eskalation schritt-setzen`** — Konfiguriert die Aktion für eine Stufe der Leiter.
- **`/admin-sicherheit eskalation zurücksetzen`** — Setzt den Verstoßzähler eines Mitglieds zurück.
- **`/admin-sicherheit eskalation zustand`** — Zeigt die konfigurierte Eskalationsleiter.
- **`/admin-sicherheit globaler-bann aktivieren`** — Tritt dem Netzwerk globaler Banne bei (senden und empfangen).
- **`/admin-sicherheit globaler-bann deaktivieren`** — Verlässt das Netzwerk globaler Banne.
- **`/admin-sicherheit globaler-bann prüfen`** — Von wie vielen Netzwerk-Servern dieser Nutzer per Spam-Falle gebannt wurde.
- **`/admin-sicherheit globaler-bann zustand`** — Zeigt Status und jüngste Geschichte des globalen Banns.
- **`/admin-sicherheit heatmap`** — Zeigt, welche Rollen kritische Rechte haben und wer sie besitzt.
- **`/admin-sicherheit netzwerk bann`** — Freiwilliges Bann-Netzwerk: beitreten, Vorschlag oder automatisch wählen, abbrechen.
- **`/admin-sicherheit netzwerk einstellungen`** — Schutznetz: Hinweise anderer Server und Sicherheits-Timeouts.
- **`/admin-sicherheit netzwerk timeout-entfernen`** — Hebt das vom Netzwerk verhängte Timeout für ein kompromittiertes Konto auf.
- **`/admin-sicherheit panik aktivieren`** — Aktiviert die Panik: Vollsperre mit den Notfallregeln.
- **`/admin-sicherheit panik einrichten`** — Panik-Einstellungen: benachrichtigte Rollen, ausgenommene Kategorien, Entsperrung, Regeln.
- **`/admin-sicherheit panik entfernen`** — Beendet die Panik und öffnet den Server wie zuvor.
- **`/admin-sicherheit panik status`** — Zeigt, ob der Server gesperrt ist, und die Panik-Einstellungen.
- **`/admin-sicherheit punkte`** — Berechnet den Sicherheitswert des Servers mit Tipps.
- **`/admin-sicherheit spamfalle`** — Konfiguriert Fallen- und Log-Kanäle der Spam-Falle.

## admin-sicherheit-antinuke

- **`/admin-sicherheit-antinuke aktivieren`** — Schaltet Anti-Nuke ein oder aus.
- **`/admin-sicherheit-antinuke alarmkanal`** — Wählt, wohin die Anti-Nuke-Alarme gehen (Kanal oder Forum).
- **`/admin-sicherheit-antinuke freigeben`** — Hebt die Quarantäne des Urhebers eines Falls auf und gibt die Rollen zurück.
- **`/admin-sicherheit-antinuke fälle`** — Register der gestoppten Angriffe: Liste oder Detail eines Falls.
- **`/admin-sicherheit-antinuke grenzwerte`** — Konfiguriert die Erkennungsschwelle für eine Kategorie.
- **`/admin-sicherheit-antinuke strafaktion`** — Was dem Urheber einer destruktiven Massenaktion geschieht.
- **`/admin-sicherheit-antinuke vertraut-entfernen`** — Entfernt einen Nutzer, Bot oder Webhook aus der Anti-Nuke-Vertrauensliste.
- **`/admin-sicherheit-antinuke vertraut-hinzufügen`** — Nimmt einen Nutzer, Bot oder Webhook von den Anti-Nuke-Prüfungen aus.
- **`/admin-sicherheit-antinuke vertraut-liste`** — Listet auf, wer von Anti-Nuke-Prüfungen ausgenommen ist und mit welchen Grenzen.
- **`/admin-sicherheit-antinuke wiederherstellung`** — Schaltet die automatische Neuerstellung gelöschter Kanäle/Rollen bei einem Angriff ein/aus.
- **`/admin-sicherheit-antinuke wächter`** — Schutz vor Einzelaktionen: Rollenrechte, Rollen an Mitglieder, Links, Bots.
- **`/admin-sicherheit-antinuke zustand`** — Zeigt die aktuelle Anti-Nuke-Konfiguration.

## admin-sicherheit-antiraid

- **`/admin-sicherheit-antiraid aktivieren`** — Schaltet Anti-Raid ein oder aus.
- **`/admin-sicherheit-antiraid avatar-prüfung`** — Schaltet die Erkennung fehlender Avatare ein/aus.
- **`/admin-sicherheit-antiraid beitrittsfilter`** — Aktion für einen Beitrittsfilter (gilt auch außerhalb eines Raids).
- **`/admin-sicherheit-antiraid beitrittsrate`** — Konfiguriert das Beitrittslimit in einem Zeitraum.
- **`/admin-sicherheit-antiraid freigeben`** — Hebt die Quarantäne eines Mitglieds auf (der richtige Weg, bei aktiver Sperre).
- **`/admin-sicherheit-antiraid kontoalter`** — Mindestalter des Kontos, um nicht als verdächtig zu gelten.
- **`/admin-sicherheit-antiraid liste`** — Datei mit allen Raid-Konten der letzten Stunden.
- **`/admin-sicherheit-antiraid lockdown-aktion`** — Was bei einem erkannten Raid geschieht.
- **`/admin-sicherheit-antiraid melden`** — Meldet den Bot-Verwaltern einen nicht erkannten Raid.
- **`/admin-sicherheit-antiraid meldungskanal`** — Kanal für Sicherheitsalarme (Anti-Raid + Anti-Nuke).
- **`/admin-sicherheit-antiraid nutzername-prüfung`** — Schaltet die Erkennung verdächtiger Nutzernamensmuster ein/aus.
- **`/admin-sicherheit-antiraid quarantäne-halten`** — Verhindert, dass Nichtvertraute die Quarantäne von Hand aufheben.
- **`/admin-sicherheit-antiraid rollen-ping`** — Team-Rollen, die beim ersten Alarm eines Raids gepingt werden (leer: keine).
- **`/admin-sicherheit-antiraid signale`** — Raid-Signale bei den letzten Beitritten und Aktion gegen früher Beigetretene.
- **`/admin-sicherheit-antiraid stufe`** — Alarmstufen: normal, Alarm, hoch, Sperre.
- **`/admin-sicherheit-antiraid verbotene-namen`** — Liste verbotener Wörter oder Muster (mit *) in den Namen Beitretender.
- **`/admin-sicherheit-antiraid zustand`** — Zeigt die aktuelle Anti-Raid-Konfiguration.

## admin-sicherheit-prüfung

- **`/admin-sicherheit-prüfung einrichtung`** — Konfiguriert die Verifizierung.
- **`/admin-sicherheit-prüfung erlaubnisliste-entfernen`** — Entfernt einen Nutzer von der Erlaubnisliste.
- **`/admin-sicherheit-prüfung erlaubnisliste-hinzufügen`** — Fügt einen Nutzer der Erlaubnisliste hinzu.
- **`/admin-sicherheit-prüfung handbuch`** — Verifiziert ein Mitglied von Hand, ohne Prüfungen.
- **`/admin-sicherheit-prüfung optionen`** — Rolle «nicht verifiziert» und Extra-Rollen.
- **`/admin-sicherheit-prüfung panel`** — Veröffentlicht das Verifizierungspanel.
- **`/admin-sicherheit-prüfung senden`** — Sendet einem Mitglied erneut die Nachricht zur Verifizierung.
- **`/admin-sicherheit-prüfung sperrliste-entfernen`** — Entfernt einen Nutzer von der Sperrliste.
- **`/admin-sicherheit-prüfung sperrliste-hinzufügen`** — Fügt einen Nutzer der Sperrliste hinzu.
- **`/admin-sicherheit-prüfung statistiken`** — Beitritte, Austritte, Captchas und Prüfungen.
- **`/admin-sicherheit-prüfung versuche`** — Verifizierungsversuche eines Nutzers.
- **`/admin-sicherheit-prüfung zeiten`** — Erinnerung, Höchstzeit, Aktion bei Scheitern, Prüfung nur bei Verdächtigen.

## admin-ticket

- **`/admin-ticket alle-schließen`** — Schließt die offenen Tickets (bis zu 25 auf einmal).
- **`/admin-ticket antworten artikel`** — Wissensdatenbank: neuer Artikel, korrigieren oder löschen.
- **`/admin-ticket antworten bearbeiten`** — Korrigiere eine Standardantwort.
- **`/admin-ticket antworten liste`** — Listet die Standardantworten des Servers auf.
- **`/admin-ticket antworten löschen`** — Löscht eine Standardantwort.
- **`/admin-ticket antworten standard`** — Vom Team gelernte Standardantworten.
- **`/admin-ticket archiv`** — Kanal, in dem der Bot das Transkript jedes geschlossenen Tickets archiviert.
- **`/admin-ticket aussetzen`** — Setzt das Öffnen von Tickets aus (ohne Grund: wieder aufnehmen).
- **`/admin-ticket auto-schließung`** — Schließt seit N Minuten stille Tickets (0 = aus).
- **`/admin-ticket bloxlink`** — Bloxlink-Schlüssel des Servers setzen oder entfernen (für das Roblox-Profil in Tickets).
- **`/admin-ticket einrichtung`** — Konfiguriert die Kategorie (und optional die Support-Rolle) für Tickets.
- **`/admin-ticket grenze`** — Wie viele offene Tickets jeder Nutzer gleichzeitig haben darf (Standard 1).
- **`/admin-ticket kategorie entfernen`** — Entfernt eine Ticket-Kategorie.
- **`/admin-ticket kategorie hinzufügen`** — Fügt eine Ticket-Kategorie hinzu (oder aktualisiert sie).
- **`/admin-ticket kategorie liste`** — Listet die konfigurierten Ticket-Kategorien auf.
- **`/admin-ticket labels entfernen`** — Entfernt ein Label (verschwindet von Tickets, die es haben).
- **`/admin-ticket labels hinzufügen`** — Erstellt ein farbiges Ticket-Label (max. 25).
- **`/admin-ticket labels liste`** — Listet die Ticket-Labels auf.
- **`/admin-ticket mahnung`** — Mahnung nach N Minuten ohne Team (0 = aus).
- **`/admin-ticket modmail aktivieren`** — Schaltet ModMail ein oder aus (Tickets per DM).
- **`/admin-ticket modmail optionen`** — ModMail-Optionen: anonyme Antworten, Weiterleitung, Bestätigung.
- **`/admin-ticket modmail sperren`** — Sperrt oder entsperrt einen Nutzer für ModMail.
- **`/admin-ticket panel`** — Veröffentlicht das Panel zum Öffnen von Tickets in diesem Kanal.
- **`/admin-ticket protokoll`** — Welche Ticket-Aktionen ins Log gehen und in welchen Kanal.
- **`/admin-ticket rolle entfernen`** — Entfernt eine Support-Rolle.
- **`/admin-ticket rolle hinzufügen`** — Fügt eine Support-Rolle hinzu.
- **`/admin-ticket rolle liste`** — Listet die konfigurierten Support-Rollen auf.
- **`/admin-ticket schwarze-liste`** — Nutzer und Rollen, die keine Tickets öffnen dürfen.
- **`/admin-ticket stats`** — Statistiken des Ticketsystems.
- **`/admin-ticket stimme-abgeben`** — Sternebewertung per DM beim Schließen.

## admin-ticket-optionen

- **`/admin-ticket-optionen anzeigen`** — Alle Optionen eines Panels.
- **`/admin-ticket-optionen berechtigungen`** — Rechte des Nutzers, Beobachter, Rollen währenddessen, Team.
- **`/admin-ticket-optionen grenzen`** — Obergrenze offener Tickets, Pause und ausgenommene Rollen.
- **`/admin-ticket-optionen hinweise`** — Wen man beim Öffnen benachrichtigt und erste angeheftete Nachricht.
- **`/admin-ticket-optionen kanal`** — Kanalname, Reservekategorien und Tickets als private Threads.
- **`/admin-ticket-optionen nachrichten`** — DM an den Nutzer und Texte für Übernahme und Freigabe.
- **`/admin-ticket-optionen regeln`** — Regeln: wenn seit N Minuten niemand schreibt, schließen, löschen oder schreiben.
- **`/admin-ticket-optionen schließung`** — Bestätigung, Zwei-Schritt-Schließung, Geschlossene, Namen.
- **`/admin-ticket-optionen wartend`** — Verschiebt Tickets, die auf den Nutzer warten, in eine Kategorie.
- **`/admin-ticket-optionen zeiten`** — Öffnungszeiten und was außerhalb der Zeiten geschieht.
- **`/admin-ticket-optionen zugang`** — Wer öffnen darf: Regeln pro Rolle, von oben gelesen.
- **`/admin-ticket-optionen übernahme`** — Übernahme: Kategorie, exklusiv, automatische Zuweisung.

## admin-ticket-panels

- **`/admin-ticket-panels aussehen`** — Knopffarbe, Menütext und Eröffnungsnachricht eines Panels.
- **`/admin-ticket-panels duplizieren`** — Dupliziert ein konfiguriertes Panel oder kopiert eine Schnellantwort auf ein anderes Panel.
- **`/admin-ticket-panels entfernen`** — Löscht ein Panel und sein Formular.
- **`/admin-ticket-panels erstellen`** — Erstellt ein Ticket-Panel.
- **`/admin-ticket-panels formular-entfernen`** — Entfernt eine Frage aus dem Formular.
- **`/admin-ticket-panels formular-hinzufügen`** — Fügt dem Formular eine Frage hinzu (max. 5).
- **`/admin-ticket-panels formular-kopieren`** — Kopiert das Formular eines Panels auf ein anderes (ersetzt dessen Fragen).
- **`/admin-ticket-panels formular-zeigen`** — Zeigt die Formularfragen eines Panels.
- **`/admin-ticket-panels grund-entfernen`** — Entfernt einen Schnellgrund vom Panel (ohne Nummer: listet sie auf).
- **`/admin-ticket-panels grund-hinzufügen`** — Fügt dem Panel einen Schnellgrund hinzu (max. 24).
- **`/admin-ticket-panels liste`** — Listet die Ticket-Panels des Servers auf.
- **`/admin-ticket-panels veröffentlichen`** — Veröffentlicht hier die Knöpfe eines oder mehrerer Panels.
- **`/admin-ticket-panels vorlage`** — Importiert eine fertige Panel-Vorlage (Formular, Gründe, Antworten).

## admin-turnier

- **`/admin-turnier code`** — Erzeugt den Turniercode für die Spieler beim Briefing.
- **`/admin-turnier dokument`** — Legt EULA, Verträge, Datenschutz oder Regeln dieses Turniers fest.
- **`/admin-turnier einstellungen`** — Mikrofonregel und Prüftage der Aufzeichnungen.
- **`/admin-turnier erstellen`** — Erstellt ein Turnier (Entwurf, bis du es öffnest).
- **`/admin-turnier liste`** — Alle Turniere des Servers.
- **`/admin-turnier partie ansicht`** — Zeitlich begrenzte Links (15 Minuten) zu den Teilen eines Spielers.
- **`/admin-turnier partie beenden`** — Beendet das Spiel: iYokai AC hält an.
- **`/admin-turnier partie entscheiden`** — Entscheidet ein Ergebnis als Moderator (mit schriftlicher Begründung).
- **`/admin-turnier partie erstellen`** — Erstellt ein Spiel mit den erwarteten Spielern.
- **`/admin-turnier partie erzeugen`** — Erstellt die Spiele aus den Anmeldungen: Jeder gegen jeden oder K.-o.
- **`/admin-turnier partie starten`** — Startet das Spiel: nur wenn alle zugestimmt haben.
- **`/admin-turnier partie urteile`** — Die Urteile eines Spiels (Verdächtige zuerst).
- **`/admin-turnier rangliste`** — Veröffentlicht die Live-Rangliste in diesem Kanal (bei jedem Ergebnis aktualisiert).
- **`/admin-turnier schließen`** — Schließt das Turnier.
- **`/admin-turnier speicher`** — Der S3-Speicher des Servers für Aufzeichnungen: einrichten, Status oder entfernen.
- **`/admin-turnier team`** — Team-Kanal des Turniers für Anti-Cheat-Hinweise
- **`/admin-turnier variante entfernen`** — Entfernt eine Programmvariante aus dem Turnier.
- **`/admin-turnier variante hinzufügen`** — Fügt eine für das Turnier gültige Programmvariante hinzu.
- **`/admin-turnier variante liste`** — Die für das Turnier gültigen Programmvarianten.
- **`/admin-turnier öffnen`** — Öffnet das Turnier: Spieler können sich anmelden.

## admin-sprachkanäle

- **`/admin-sprachkanäle einrichtung`** — Konfiguriert den Generator-Kanal und die Kategorie der temporären Sprachkanäle.
- **`/admin-sprachkanäle erstellen`** — Erstellt Kategorie und Generator-Kanal und konfiguriert alles auf einmal.
- **`/admin-sprachkanäle generator`** — Weitere Generator-Kanäle mit eigenen Regeln.
- **`/admin-sprachkanäle limit`** — Legt die Höchstzahl temporärer Sprachkanäle pro Kategorie fest.
- **`/admin-sprachkanäle optionen`** — Name neuer Kanäle, Sperre, Register, Kopie, Panel.
- **`/admin-sprachkanäle panel`** — Veröffentlicht das Panel zur manuellen Erstellung eines Sprachkanals.
- **`/admin-sprachkanäle plattformen`** — Konfiguriert die Infokrollen PC/Konsole/Mobil für temporäre Sprachkanäle.

## ki

- **`/ki erklären`** — Erklärt eine Nachricht (per Link) in einfachen Worten.
- **`/ki figur-erstellen`** — Erstellt eine KI-Figur zum Chatten.
- **`/ki figur`** — Sprich mit einer KI-Figur des Servers.
- **`/ki fragmente`** — Die Lore-Fragmente, die du gesammelt hast.
- **`/ki geist`** — Dein Yokai-Geist: wächst mit deiner Aktivität.
- **`/ki hinweis`** — Folge bis zu 3 Wörtern: ich melde mich, wenn viel darüber geredet wird.
- **`/ki lore`** — Lore-Steckbrief zu einem Namen, Ort oder Yokai.
- **`/ki paket`** — Kauft 5 zusätzliche KI-Bilder mit den Münzen des Servers.
- **`/ki präferenz`** — Deine KI-Einstellungen: Antworten für dich und von anderen imitierbarer Stil.
- **`/ki rätsel`** — Löse ein Rätsel des Servers mit dem Code.
- **`/ki schreiben`** — Schreibt einen gewünschten Text: Gedicht, Erklärung, Antwort.
- **`/ki sprechen`** — Yokai spricht einen Satz in diesem Kanal oder privat.
- **`/ki stil`** — Eine neue Nachricht in deinem Stil (oder dem einer freigebenden Person).
- **`/ki vergrößern`** — Vergrößert und säubert ein hochgeladenes Bild.
- **`/ki vorstellen`** — Erzeugt ein Bild aus einer Beschreibung.
- **`/ki zusammenfassen`** — Zusammenfassung der letzten Nachrichten eines Kanals.
- **`/ki übersetzen`** — Übersetzt einen Text in die gewählte Sprache.

## founder

- **`/founder backup automatisch`** — Automatische Kopien der Struktur in Abständen.
- **`/founder backup berechtigungen`** — Wer Backups erstellen und wer sie laden darf (nur der Owner).
- **`/founder backup kanal-synchronisation`** — Kopiert Nachrichten zwischen zwei deiner Kanäle, in eine oder beide Richtungen.
- **`/founder backup synchronisation`** — Hält Banne und Rollen mit einem anderen deiner Server gleich.
- **`/founder moderation immune`** — Rollen, die die manuelle Moderation nicht anfasst (nur der Owner).

## spass

- **`/spass 8ball`** — Stelle der magischen 8-Kugel eine Frage.
- **`/spass bewerten`** — Bewertet etwas von 0 bis 10.
- **`/spass fakt`** — Zeigt eine zufällige Wissenswertes.
- **`/spass messen`** — Misst von 0 bis 100 %, wie viel von etwas in dir steckt.
- **`/spass münzwurf`** — Wirf eine Münze: Kopf oder Zahl.
- **`/spass nummer`** — Eine Zufallszahl in einem Bereich.
- **`/spass ship`** — Berechnet die Verträglichkeit zweier Nutzer.
- **`/spass streich`** — Ein harmloser Streich für einen Nutzer.
- **`/spass telefon anrufen`** — Ruft einen zufälligen anderen Server an (standardmäßig aus).
- **`/spass telefon auflegen`** — Beende den laufenden Anruf.
- **`/spass telefon melden`** — Meldet den Anruf, sperrt den anderen Server und legt auf.
- **`/spass text`** — Schreibe einen Text in einem besonderen Stil.
- **`/spass witz`** — Erzählt einen zufälligen Witz.
- **`/spass wählen`** — Ich wähle zufällig unter den eingegebenen Optionen.
- **`/spass würfeln`** — Würfle einen Würfel.
- **`/spass zitate fall`** — Zeigt ein zufälliges Zitat: vom Server oder aus berühmten.
- **`/spass zitate hinzufügen`** — Speichert ein Zitat des Servers.
- **`/spass zitate löschen`** — Löscht ein von dir gespeichertes Zitat.
- **`/spass zitate suchen`** — Sucht ein Wort in den Zitaten des Servers.
- **`/spass zufällig`** — Würdest du eher, Thema, Rat, magischer Gegenstand, Klasse.

## spiele

- **`/spiele akronyme`** — Erfinde Sätze zu den gegebenen Buchstaben und stimme für den besten.
- **`/spiele herausforderungen blackjack`** — Blackjack gegen die Bank: Karte, halten, verdoppeln, aufgeben.
- **`/spiele herausforderungen duell`** — Fordere ein Mitglied zum Duell heraus: der Sieger bekommt den Einsatz.
- **`/spiele herausforderungen duelle`** — Duell-Rangliste und deine letzten Duelle.
- **`/spiele herausforderungen höher-tiefer`** — Höher oder tiefer? Der Preis wächst mit jeder richtigen Antwort.
- **`/spiele herausforderungen kreaturen`** — Deine Fantasiekreaturen: Stärke und Siege.
- **`/spiele herausforderungen schlacht`** — Rundenkampf gegen ein Mitglied: Angriff, Abwehr, Fähigkeiten, auch mit Einsatz.
- **`/spiele herausforderungen schlachten`** — Gewonnene und verlorene Schlachten eines Mitglieds und die Besten des Servers.
- **`/spiele herausforderungen tictactoe`** — Tic-Tac-Toe gegen ein Mitglied, auch mit Einsatz.
- **`/spiele herausforderungen turm`** — Steige den Turm hinauf: jede Etage bringt mehr, kann aber einstürzen.
- **`/spiele herausforderungen vier-gewinnt`** — Vier gewinnt gegen ein Mitglied, auch mit Einsatz.
- **`/spiele herausforderungen zusammenstoß`** — Lass deine Kreatur gegen die eines Mitglieds kämpfen, mit Einsatz.
- **`/spiele karte`** — Errate die gezogene Karte: Farbe, Symbol oder Wert.
- **`/spiele karten starten`** — Kartenspiel: vervollständige den Satz mit der lustigsten Karte.
- **`/spiele kartenstapel`** — Ein 52er-Kartenstapel für den Server: ziehen, mischen, prüfen.
- **`/spiele leinwand ansehen`** — Sieh die Pixelleinwand des Servers oder einen vergrößerten Bereich.
- **`/spiele leinwand färben`** — Färbe ein Pixel der Leinwand (zwischen Pixeln gibt es eine Pause).
- **`/spiele leinwand pixel`** — Wer ein Pixel gefärbt hat und wann.
- **`/spiele leinwand status`** — Deine Pause, deine Pixel und was das Überspringen kostet.
- **`/spiele leiter`** — Glücksleiter: je höher du steigst, desto mehr bringt es.
- **`/spiele lied-raten`** — Errate das Lied an einem kurzen Ausschnitt, im Sprachkanal.
- **`/spiele minensuche`** — Minensuche: tippe auf Spoiler und meide die Minen.
- **`/spiele quiz rangliste`** — Quiz-Rangliste: diese Woche oder insgesamt.
- **`/spiele quiz starten`** — Startet ein Fragequiz im Kanal.
- **`/spiele rekord`** — Die 10 größten Gewinne des Servers.
- **`/spiele roulette`** — Roulette: Farbe, gerade/ungerade, Dutzend, Spalte oder Zahl.
- **`/spiele schere-stein-papier`** — Schere, Stein, Papier gegen den Bot.
- **`/spiele smash`** — Smash or Pass: eine erwachsene AniList-Figur (nur Kanäle mit Altersgrenze).
- **`/spiele spielen`** — Spiele deine Coins: Münzwurf, Würfel oder Slot.
- **`/spiele spinner`** — Dreh den Spinner: wer ihn am längsten dreht, gewinnt.
- **`/spiele statistiken`** — Deine Partien, Gewinne und Verluste pro Spiel.
- **`/spiele tageswürfel`** — Ein Wurf pro Tag von 1 bis 100 und die Server-Rangliste.
- **`/spiele tippen`** — Tippwettkampf: tippe den im Bild gezeigten Text ab.
- **`/spiele zählspiel benachrichtige-mich`** — Ich melde mich im Kanal, wenn das Zählen eine Zahl erreicht.
- **`/spiele zählspiel rangliste`** — Wer die meisten richtigen Zahlen gezählt hat.

## spiele-tiere

- **`/spiele-tiere adoptieren`** — Adoptiere ein Tier aus der Warteschlange (freier Platz nötig).
- **`/spiele-tiere adoptionen`** — Tiere, die auf eine Familie warten.
- **`/spiele-tiere aktivität`** — Eine Aktivität mit einem gesunden Tier: bringt Münzen (alle 2 Stunden).
- **`/spiele-tiere angeln aktivieren`** — Angelfähigkeiten: werden mit Punkten der Herausforderungen freigeschaltet.
- **`/spiele-tiere angeln anleitung`** — Dein Fischlager und die Arten, die du schon gefunden hast.
- **`/spiele-tiere angeln aquarium`** — Dein Aquarium: gefundene Arten und wie viele du hast.
- **`/spiele-tiere angeln chronik`** — Die letzten Fänge und Verkäufe (30 Tage).
- **`/spiele-tiere angeln geräte`** — Der Ausrüstungsladen: bezahlt mit den beim Angeln gefundenen Perlen.
- **`/spiele-tiere angeln netzwerk`** — Hole die Fische ab, die dein Netz in deiner Abwesenheit gefangen hat (ein Wurf pro Stunde).
- **`/spiele-tiere angeln rangliste`** — Die besten Angler von heute.
- **`/spiele-tiere angeln saison`** — Der Monatspass: alle 100 Angelpunkte eine Belohnung (kostenlose Spur).
- **`/spiele-tiere angeln verkaufen`** — Verkauft alle Fische im Lager.
- **`/spiele-tiere angeln werfen`** — Wirf die Angel an einem Ort aus (alle 15 Minuten).
- **`/spiele-tiere kaufen`** — Kauft ein Tier zur Pflege.
- **`/spiele-tiere liste`** — Deine Tiere: Hunger, Sauberkeit, Spiel und Stufe.
- **`/spiele-tiere pflege`** — Füttere, putze oder spiele mit einem Tier (einmal pro Stunde je Art).
- **`/spiele-tiere platz`** — Kauft einen zusätzlichen Platz für ein weiteres Tier (höchstens 2 mehr).
- **`/spiele-tiere ringkampf`** — Lass dein Tier gegen das eines anderen Mitglieds kämpfen (ohne Einsatz).
- **`/spiele-tiere sitter`** — Bezahle einen Tiersitter: die Bedürfnisse des Tieres bleiben für die gewählten Tage gedeckt.
- **`/spiele-tiere treffen`** — Lass zwei Tiere sich treffen: sie spielen zusammen und es kann ein Junges geben.
- **`/spiele-tiere verlassen`** — Gib eines deiner Tiere in die Adoptionswarteschlange des Servers.

## spiele-welt

- **`/spiele-welt abenteuer`** — Eine Geschichte mit Entscheidungen: das Ende gibt Münzen (einmal alle 6 Stunden).
- **`/spiele-welt auto ansehen`** — Der Steckbrief eines Garagenautos, mit Foto.
- **`/spiele-welt auto foto-entfernen`** — Entfernt das Foto eines deiner Autos.
- **`/spiele-welt auto foto`** — Setze das Foto deines Autos (nur das neu kodierte Bild wird gespeichert).
- **`/spiele-welt auto garage`** — Die Autos deiner Garage (oder die eines anderen Mitglieds).
- **`/spiele-welt auto katalog`** — Die Sammlerautos, die du kaufen kannst.
- **`/spiele-welt auto kaufen`** — Kauft ein Sammlerauto für deine Garage.
- **`/spiele-welt auto verbessern`** — Verbessere ein Teil deines Autos mit Münzen.
- **`/spiele-welt auto wettkampf`** — Rennen mit einem deiner Autos gegen die Bank oder ein Mitglied, auch mit Einsatz.
- **`/spiele-welt autoverkauf`** — Verkauft einen Gegenstand von selbst, wenn der Tageskurs die Schwelle erreicht.
- **`/spiele-welt bauernhof`** — Pflanze in deinem Garten und ernte, wenn es reif ist (3 Plätze).
- **`/spiele-welt börse aufträge`** — Deine automatischen Aufträge (mit einer Nummer brichst du ab).
- **`/spiele-welt börse preise`** — Die Preise der Spielbörse und deine Papiere.
- **`/spiele-welt börse reihenfolge`** — Ein automatischer Auftrag: kauft oder verkauft, wenn der Preis die Schwelle erreicht.
- **`/spiele-welt börse tauschen`** — Kaufe oder verkaufe Papiere der Spielbörse zum aktuellen Preis.
- **`/spiele-welt figur`** — Sprich mit einer Figur: eine Frage am Tag, ein Geschenk bei guter Antwort.
- **`/spiele-welt haus`** — Dein Haus: richte es mit Jetons ein (die Münze aller Server).
- **`/spiele-welt livestream`** — Deine Serie von heute: mehr Tage am Stück, mehr Münzen.
- **`/spiele-welt urlaub`** — Hält die Serie der Tagesbelohnung an, während du weg bist.

## spiele-lobby

- **`/spiele-lobby bingo`** — Mitglieder-Bingo: vervollständige eine Reihe der Karte und gewinne den Pott.
- **`/spiele-lobby bombe`** — Schneide den richtigen Draht: wer die Bombe zündet, scheidet aus, der Letzte gewinnt.
- **`/spiele-lobby galgenmännchen`** — Gruppen-Galgenmännchen: ratet das Wort gemeinsam und gewinnt einen Preis.
- **`/spiele-lobby kampf`** — Kampf mit bis zu 6 nach eigenen Regeln: Leben, Runden und Gegenstände.
- **`/spiele-lobby karten`** — Rundenkarten: gleiche Farbe oder gleiche Zahl, wer die Karten los ist, gewinnt.
- **`/spiele-lobby quiz`** — Zeitquiz mit Münzpreis: fünf Fragen, vier Antworten.
- **`/spiele-lobby rennen`** — Tierrennen: wer zuerst ankommt, nimmt den Pott.
- **`/spiele-lobby ringkampf`** — Kampf mit bis zu 6 mit deinem Tier: der Letzte im Stand nimmt den Pott.
- **`/spiele-lobby roulette`** — Mehrspieler-Roulette: gleicher Einsatz für alle, nur eine Runde.
- **`/spiele-lobby trommel`** — Eine Trommel mit einer roten Kugel: wer sie findet, scheidet aus, der Letzte nimmt den Pott.

## hilfe

- **`/hilfe`** — Sag, was du tun willst: ich zeige dir die richtigen Befehle.

## bilder

- **`/bilder beitrag`** — Ein Bild aus einer Lemmy-Community (standardmäßig aus: der Admin schaltet es ein).
- **`/bilder bild-suchen`** — Sucht ein SFW-Bild auf Pixabay.
- **`/bilder effekt`** — Avatar-Effekt: Regenbogen, R.I.P., gesucht, Ping, Sepia, Neon...
- **`/bilder foto`** — Ein schönes Foto: Essen oder gute Laune.
- **`/bilder fusion`** — Zwei Pokémon: der verschmolzene Name und ihre offiziellen Bilder nebeneinander.
- **`/bilder gif aktion`** — Ein Aktions-GIF an einen Nutzer: Umarmung, Kuss, Ohrfeige...
- **`/bilder gif datenschutz`** — Wähle, wer GIF-Aktionen an dir ausführen darf.
- **`/bilder gif präferenzen`** — Deine GIF-Vorlieben: Genre, Lieblingsfiguren, Anime oder nicht.
- **`/bilder gif reaktion`** — Ein Reaktions-GIF: weinen, tanzen, lachen...
- **`/bilder gif suchen`** — Sucht ein GIF mit Wörtern (standardmäßig aus: Bot-Schlüssel nötig).
- **`/bilder graustufen`** — Wandelt ein Bild in Graustufen um.
- **`/bilder invertieren`** — Invertiert die Farben eines Bildes.
- **`/bilder meme`** — Erstellt ein Meme mit Text oben/unten.
- **`/bilder tier`** — Zeigt zufällige Tierbilder (bis zu 5).
- **`/bilder verpixeln`** — Verpixelt ein Bild.
- **`/bilder weichzeichnen`** — Wendet einen Weichzeichner auf ein Bild an.
- **`/bilder xkcd`** — Ein xkcd-Comic: der neueste oder der mit der gewählten Nummer.

## stufe

- **`/stufe belohnungen`** — Zeigt die Belohnungsrollen der Stufen und die aktiven XP-Multiplikatoren.
- **`/stufe berechnen`** — Wie viele Nachrichten oder Sprachminuten bis zu einer Stufe fehlen.
- **`/stufe bestenliste`** — Zeigt die Server-Rangliste.
- **`/stufe buchungen`** — Die letzten Bewegungen deiner Münzen (30 Tage gespeichert).
- **`/stufe fortschritt`** — Missionen, Serien, Meilensteine und 90-Tage-Pässe in einem Menü.
- **`/stufe neue-stufen`** — Die letzten 25 Level-ups des Servers.
- **`/stufe profil`** — Zeigt das Profil eines Mitglieds; mit «presentazione» änderst du dein eigenes.
- **`/stufe rang`** — Zeigt die Rangkarte: Stufe, XP, Platz und Coins.
- **`/stufe ruf anzeigen`** — Ruf und Platz eines Mitglieds (ohne Namen: deiner).
- **`/stufe ruf entfernen`** — Nimm einem Mitglied Rufpunkte (nur mit der vom Server gewählten Rolle).
- **`/stufe ruf geben`** — Gib einem Mitglied Rufpunkte.
- **`/stufe ruf rangliste`** — Rufrangliste des Servers.
- **`/stufe ruf register`** — Wer Ruf gegeben oder genommen hat (deiner; das Team sieht auch den anderer).
- **`/stufe sammlung ausrüsten`** — Setze ein Abzeichen oder einen Hintergrund aufs Profil (ohne Gegenstand entfernst du es).
- **`/stufe sammlung kaufen`** — Kaufe ein Abzeichen oder einen Hintergrund mit deinen Coins.
- **`/stufe sammlung laden`** — Zeigt Abzeichen und Hintergründe im Angebot und die, die du hast.
- **`/stufe sozial daten-löschen`** — Löscht deine Spieldaten in diesem Server (Münzen, Tiere, Fische...).
- **`/stufe sozial entsperren`** — Entsperre einen Nutzer (ohne Namen: die Liste der Gesperrten).
- **`/stufe sozial freund`** — Frage ein Mitglied, ob es dein Freund wird (unter Freunden fallen keine Zahlungsgebühren an).
- **`/stufe sozial freunde`** — Deine Freunde, und entferne einen.
- **`/stufe sozial halten`** — Halte deine Ehe lebendig (gilt 14 Tage).
- **`/stufe sozial heiraten`** — Schlage die Ehe vor (je 200 Münzen an die Kasse); sie muss gepflegt werden.
- **`/stufe sozial scheiden`** — Beende deine Ehe.
- **`/stufe sozial sperren`** — Sperre einen Nutzer: keine Anfragen, Geschenke, Zahlungen oder Herausforderungen von ihm.
- **`/stufe zeilen`** — Wähle, welche Zeilen deine Übersicht zeigt und in welcher Reihenfolge.

## mod-bann

- **`/mod-bann bann`** — Bannt ein Mitglied dauerhaft.
- **`/mod-bann einspruch kanal`** — Wählt den Team-Kanal für Einsprüche (leer zum Ausschalten).
- **`/mod-bann einspruch liste`** — Zeigt die letzten Einsprüche des Servers.
- **`/mod-bann einspruch timeout`** — Schaltet Einsprüche auch für Timeouts ein oder aus.
- **`/mod-bann entbannen`** — Hebt den Bann eines Nutzers auf.
- **`/mod-bann masse bann`** — Bannt mehrere Nutzer zugleich, auch außerhalb des Servers (IDs oder Erwähnungen).
- **`/mod-bann masse beigetreten`** — Bannt oder wirft raus, wer in den letzten Minuten beigetreten ist (nach Bestätigung).
- **`/mod-bann masse einladung`** — Bannt oder wirft raus, wer mit einer bestimmten Einladung beigetreten ist (nach Bestätigung).
- **`/mod-bann masse entbannen`** — Hebt den Bann mehrerer Nutzer zugleich auf (IDs).
- **`/mod-bann masse rauswurf`** — Wirft mehrere Mitglieder zugleich raus (IDs oder Erwähnungen).
- **`/mod-bann rauswurf`** — Wirft ein Mitglied aus dem Server.
- **`/mod-bann softbann`** — Bannt und entbannt ein Mitglied sofort, um seine letzten Nachrichten zu löschen.
- **`/mod-bann suchen`** — Sucht in den Bannen des Servers nach Name, ID oder Grund.
- **`/mod-bann zeitbann`** — Bannt ein Mitglied für eine bestimmte Dauer.

## mod-kanäle

- **`/mod-kanäle ausdruck`** — Fügt dem Server ein Emoji oder einen Sticker aus einer Datei oder einem Emoji hinzu.
- **`/mod-kanäle chat-exportieren`** — Sendet die letzten Nachrichten eines Kanals als Textdatei (nur an dich).
- **`/mod-kanäle entsperren`** — Hebt die Schreibsperre in einem Kanal auf.
- **`/mod-kanäle langsammodus`** — Langsammodus eines Kanals oder einer Kategorie. Ohne Werte: zeigt Kanäle mit Langsammodus.
- **`/mod-kanäle leeren`** — Löscht eine Anzahl Nachrichten, mit optionalen Filtern.
- **`/mod-kanäle reaktionen`** — Entfernt die Reaktionen der letzten Nachrichten eines Kanals, ohne sie zu löschen.
- **`/mod-kanäle sperre aktivieren`** — Sperrt alle Kanäle, Einladungen und Beitritte des Servers.
- **`/mod-kanäle sperre entfernen`** — Öffnet den Server wie vor der Sperre.
- **`/mod-kanäle sperre kanäle`** — Sperrt nur einige Kanäle (per Menü gewählt) oder die gespeicherte Gruppe.
- **`/mod-kanäle sperre status`** — Zeigt, ob eine Sperre aktiv ist, seit wann und bis wann.
- **`/mod-kanäle sperren`** — Sperrt das Schreiben in einem Kanal.
- **`/mod-kanäle sprachkanal alle-verschieben`** — Verschiebt alle Mitglieder eines Sprachkanals in einen anderen.
- **`/mod-kanäle sprachkanal stummschalten`** — Schaltet das Mikrofon eines Mitglieds im Sprachkanal stumm oder wieder an.
- **`/mod-kanäle sprachkanal taub-stellen`** — Schaltet den Ton eines Mitglieds im Sprachkanal taub oder wieder an.
- **`/mod-kanäle sprachkanal trennen`** — Trennt ein Mitglied vom Sprachkanal.
- **`/mod-kanäle sprachkanal verschieben`** — Verschiebt ein Mitglied in einen anderen Sprachkanal.
- **`/mod-kanäle sprachkanal wo`** — Zeigt, in welchem Sprachkanal ein Mitglied ist, und fordere eine Meldung beim Beitritt an.
- **`/mod-kanäle thread`** — Erstellt, archiviert oder löscht einen Thread.

## mod-fälle

- **`/mod-fälle auslastung`** — Team-Auslastung und vorgeschlagene Schichten. Nur für Admins, nie öffentlich.
- **`/mod-fälle einladung`** — Zeigt, was hinter einer Einladung steckt: Server, Kanal, Ersteller.
- **`/mod-fälle fall aktive`** — Noch laufende Strafen: Zeitbann, Timeout, Stumm, zeitliche Sperre.
- **`/mod-fälle fall ansehen`** — Zeigt die Details eines einzelnen Falls.
- **`/mod-fälle fall chat`** — Sendet das Register der letzten Nachrichten des mit einem Fall gespeicherten Kanals.
- **`/mod-fälle fall chronik`** — Zeigt den Fallverlauf eines Mitglieds.
- **`/mod-fälle fall dauer`** — Ändert die Dauer eines noch laufenden Zeitbanns, Timeouts oder Mutes.
- **`/mod-fälle fall erfassen`** — Erfasst einen Fall ohne die Aktion auszuführen (Strafe außerhalb des Bots).
- **`/mod-fälle fall exportieren`** — Sendet die Fälle und Notizen eines Mitglieds als Textdatei.
- **`/mod-fälle fall grund`** — Ändert den Grund eines bereits erfassten Falls.
- **`/mod-fälle fall löschen`** — Löscht einen Fall («Server verwalten» nötig).
- **`/mod-fälle fall team-rangliste`** — Rangliste der Moderatoren nach Aktionen, oder die Fälle eines einzelnen.
- **`/mod-fälle fall test`** — Hängt einen Beweis (Bild, PDF oder TXT) an einen Fall; ohne Datei zeigt es die vorhandenen.
- **`/mod-fälle fall verbergen`** — Blendet einen Fall aus (zählt nicht in Ranglisten und Hinweisen) oder reaktiviert ihn.
- **`/mod-fälle gründe bearbeiten`** — Ändert Text, Schwere oder Strafe eines Schnellgrunds («Server verwalten» nötig).
- **`/mod-fälle gründe entfernen`** — Entfernt einen Schnellgrund («Server verwalten» nötig).
- **`/mod-fälle gründe hinzufügen`** — Fügt einen Schnellgrund für das Feld «motivo» hinzu («Server verwalten» nötig).
- **`/mod-fälle gründe liste`** — Zeigt die Schnellgründe des Servers.
- **`/mod-fälle hinweise alle-zurücksetzen`** — Entfernt die aktiven Warnungen des ganzen Servers («Server verwalten» nötig).
- **`/mod-fälle hinweise entfernen`** — Entfernt eine einzelne Warnung (nach Fallnummer).
- **`/mod-fälle hinweise liste`** — Alle aktiven Warnungen des Servers, seitenweise.
- **`/mod-fälle hinweise rangliste`** — Die Mitglieder mit den meisten aktiven Warnungen.
- **`/mod-fälle hinweise zurücksetzen`** — Entfernt alle aktiven Warnungen eines Mitglieds («Server verwalten» nötig).
- **`/mod-fälle mitglieder`** — Durchsucht die Servermitglieder mit Filtern.
- **`/mod-fälle namen`** — Zeigt die Namen und Spitznamen, die ein Mitglied hatte.
- **`/mod-fälle notiz auflisten`** — Listet die Notizen zu einem Nutzer auf.
- **`/mod-fälle notiz bearbeiten`** — Ändert den Text einer Notiz.
- **`/mod-fälle notiz entfernen`** — Entfernt eine Notiz (die Nummer steht in der Notizenliste).
- **`/mod-fälle notiz hinzufügen`** — Fügt eine Notiz zu einem Nutzer hinzu.
- **`/mod-fälle notiz leeren`** — Löscht alle Notizen eines Mitglieds («Server verwalten» nötig).
- **`/mod-fälle risiko`** — Risikowert eines Mitglieds mit Gründen. Nur eine Entscheidungshilfe.
- **`/mod-fälle steckbrief`** — Der Steckbrief eines Nutzers: Daten, Fälle, Notizen und Risiko (auch außerhalb des Servers).

## mod-sanktionen

- **`/mod-sanktionen anwenden`** — Verhängt die Strafe eines Schnellgrunds, die du vor der Bestätigung ändern kannst.
- **`/mod-sanktionen freilassen`** — Hebt die Quarantäne eines Mitglieds auf und gibt die früheren Rollen zurück.
- **`/mod-sanktionen masse timeout`** — Versetzt mehrere Mitglieder zugleich in Timeout (max. 28 Tage).
- **`/mod-sanktionen masse warnung`** — Gibt mehreren Mitgliedern zugleich eine Warnung.
- **`/mod-sanktionen optionen aktionen`** — Gibt einer Rolle das Recht für nur eine Moderationsaktion (oder nimmt es).
- **`/mod-sanktionen optionen aussehen`** — Wählt Farbe und Symbol eines Falltyps im Moderationslog.
- **`/mod-sanktionen optionen dm`** — Legt fest, ob der Nutzer bei einer Aktionsart eine DM erhält.
- **`/mod-sanktionen optionen festlegen`** — Nachrichten bei Bann, Timeout, externe Fälle, Hinweise. Leer: zeigt die Optionen.
- **`/mod-sanktionen optionen gedächtnis`** — Schaltet den Namensverlauf und die Rückgabe von Spitzname und Sprach-Stummschaltung ein.
- **`/mod-sanktionen optionen hinweise`** — Schreibt den Strafhinweis in einen Kanal statt in die private Nachricht.
- **`/mod-sanktionen optionen stumm-status`** — Wählt oder erstellt die Stumm-Rolle und setzt die Sperre auf allen Kanälen neu.
- **`/mod-sanktionen quarantäne`** — Nimmt einem Mitglied die Rollen und gibt die Quarantäne-Rolle (auch zeitlich begrenzt).
- **`/mod-sanktionen shadowban entfernen`** — Hebt den Shadowban auf und gibt die früheren Rollen zurück.
- **`/mod-sanktionen shadowban geben`** — Nimmt Mitgliedern jeden Kanal außer zwei eigenen (auch zeitlich begrenzt).
- **`/mod-sanktionen shadowban kanäle`** — Wählt oder erstellt die zwei eigenen Shadowban-Kanäle.
- **`/mod-sanktionen spitzname`** — Ändert oder löscht den Spitznamen eines Mitglieds.
- **`/mod-sanktionen stumm`** — Schaltet ein Mitglied mit einer eigenen Rolle stumm (Alternative zum Timeout).
- **`/mod-sanktionen stummschaltung-aufheben`** — Entfernt die Stumm-Rolle von einem Mitglied.
- **`/mod-sanktionen timeout-aufheben`** — Hebt das Timeout eines Mitglieds auf.
- **`/mod-sanktionen timeout`** — Versetzt ein Mitglied in Timeout (max. 28 Tage).
- **`/mod-sanktionen warnung`** — Gibt einem Mitglied eine Warnung.

## münzen

- **`/münzen abholen`** — Hole das Gehalt deiner Rollen ab (und zahle die Steuern).
- **`/münzen arbeiten`** — Arbeite, um ein paar Coins zu verdienen.
- **`/münzen benutzen`** — Benutze einen Gegenstand aus deinem Inventar.
- **`/münzen gegenstand`** — Der Steckbrief eines Shop-Gegenstands.
- **`/münzen inventar`** — Die Gegenstände, die du gekauft hast.
- **`/münzen kasse`** — Zeigt den Stand der Server-Kasse.
- **`/münzen konto arbeit`** — Dein aktueller Job und wie weit die Beförderung entfernt ist.
- **`/münzen konto bank`** — Deine Bank: ansehen, einzahlen oder abheben (Diebstähle betreffen nur Bargeld).
- **`/münzen konto einlage`** — Sperre Bankmünzen für 7 Tage und erhalte 10 % mehr (ECO-005).
- **`/münzen konto einnahmen`** — Wie man in diesem Server Münzen verdient.
- **`/münzen konto erstattung`** — Hole einen Teil deiner Spielverluste zurück, wenn der Server erstattet.
- **`/münzen konto kündigen`** — Kündige den Job und fange wieder als Praktikant an.
- **`/münzen konto lotterie`** — Kaufe die heutigen Lotterielose oder sieh die letzten Ziehungen.
- **`/münzen konto prestige`** — Fange von vorn an für einen dauerhaften Bonus (+5 % auf Arbeit und Belohnung pro Stufe).
- **`/münzen konto stimme-abgeben`** — Löse die Belohnung fürs Voten des Bots ein oder wähle die automatische Einlösung.
- **`/münzen konto verbessern`** — Verbessere Arbeit oder periodische Belohnung: mehr Stufen, mehr Münzen.
- **`/münzen kontostand`** — Zeigt deine Coins.
- **`/münzen markt annehmen`** — Nimm das Angebot eines Mitglieds auf deine Anzeige an (ohne Mitglied: Angebote ansehen).
- **`/münzen markt bieten`** — Mache ein niedrigeres Angebot: die Münzen bleiben verwahrt, bis geantwortet wird.
- **`/münzen markt fonds`** — Die an den Preisfonds des Servers gespendeten Gegenstände.
- **`/münzen markt kaufen`** — Kaufe eine Anzeige zum genannten Preis.
- **`/münzen markt liste`** — Die Marktanzeigen (auch nur die eines Mitglieds).
- **`/münzen markt spenden`** — Spende Münzen oder einen Gegenstand an den Preisfonds des Servers.
- **`/münzen markt verkaufen`** — Stelle einen eigenen Gegenstand für andere Mitglieder zum Verkauf.
- **`/münzen markt zurückziehen`** — Ziehe eine Anzeige (oder ein Angebot) zurück: Gegenstand und Münzen gehen an die Berechtigten.
- **`/münzen monatlich`** — Hole die Monatsbelohnung ab.
- **`/münzen risiko abenteuer`** — Ein vorsichtigerer Ausflug: weniger Lohn, klappt öfter.
- **`/münzen risiko betteln`** — Bettle um Almosen: ein kleiner Betrag, manchmal nichts.
- **`/münzen risiko coup`** — Ein riskanter Coup: hoher Lohn bei Erfolg, Strafe bei Misserfolg.
- **`/münzen risiko diebstahl`** — Versuche, einem Mitglied Bargeld zu stehlen (nur wenn der Server es erlaubt).
- **`/münzen risiko graben`** — Gräbt nach Münzen (manchmal ein Schatz).
- **`/münzen risiko kuscheln`** — Kuschle den Bot: er lässt dir ein paar Münzen da.
- **`/münzen risiko meme`** — Poste ein Meme: die gewählte Art ändert Risiko und Belohnung.
- **`/münzen risiko rubbeln`** — Rubbellos: ein Los für 20 Münzen, wähle ein Feld.
- **`/münzen risiko schatulle`** — Öffne eine Überraschungstruhe für 100 Münzen.
- **`/münzen risiko suchen`** — Sucht Münzen an einem Ort deiner Wahl.
- **`/münzen risiko verdienen`** — Nutzt einen vom Server erstellten Verdienstbefehl (ohne Namen: die Liste).
- **`/münzen risiko ziel`** — Ein Ziel erscheint nach ein paar Sekunden: klicke rechtzeitig.
- **`/münzen schenken`** — Verschenke einen Gegenstand aus deinem Inventar an ein anderes Mitglied.
- **`/münzen shop erstellen`** — Stellt mit einem Rezept einen Gegenstand aus anderen her.
- **`/münzen shop kaufen`** — Kaufe einen Gegenstand aus dem Shop.
- **`/münzen shop liste`** — Zeigt die im Shop verfügbaren Gegenstände.
- **`/münzen shop rezepte`** — Die Rezepte des Servers: was man woraus herstellt.
- **`/münzen täglich`** — Hole die Tagesbelohnung ab.
- **`/münzen verkaufen`** — Verkaufe einen Gegenstand für die Hälfte seines Preises.
- **`/münzen verlassen`** — Lasse Münzen in diesem Kanal liegen: wer zuerst kommt, nimmt sie.
- **`/münzen wartezeiten`** — Wann du daily und work wieder nutzen kannst.
- **`/münzen wöchentlich`** — Hole die Wochenbelohnung ab.
- **`/münzen zahlen`** — Überweise Coins an einen anderen Nutzer.

## münzen-clan

- **`/münzen-clan auflösen`** — Löse deine Gilde auf.
- **`/münzen-clan befördern`** — Ändere die Rolle eines Mitglieds deiner Gilde.
- **`/münzen-clan boost einzeln`** — Kaufe einen persönlichen ×2-Boost für 24 Std. auf deinen Gilden-Sprachtick.
- **`/münzen-clan boost gilde`** — Kaufe einen ×2-Boost für 24 Std. für ALLE Mitglieder, aus der Schatzkammer.
- **`/münzen-clan einladen`** — Lade ein Mitglied in deine Gilde ein.
- **`/münzen-clan erstellen`** — Erstellt eine neue Gilde/einen Clan.
- **`/münzen-clan info`** — Zeigt die Informationen einer Gilde.
- **`/münzen-clan kanal-kaufen`** — Schalte einen neuen Extra-Kanal für deine Gilde frei.
- **`/münzen-clan mitglieder`** — Zeigt die Mitglieder einer Gilde.
- **`/münzen-clan rangliste`** — Gilden-Rangliste nach XP (monatlich oder gesamt).
- **`/münzen-clan rauswerfen`** — Wirf ein Mitglied aus deiner Gilde.
- **`/münzen-clan schatzkammer spenden`** — Spende persönliche Coins an die Schatzkammer deiner Gilde.
- **`/münzen-clan schatzkammer übertragen`** — Überträgt Coins aus der Schatzkammer in eine andere DEINER Gilden (auch auf einem anderen Server).
- **`/münzen-clan verlassen`** — Verlasse die Gilde, der du angehörst.

## musik

- **`/musik beitreten`** — Lässt den Musikbot deinem Kanal beitreten, ohne zu spielen.
- **`/musik fortsetzen`** — Setzt die pausierte Wiedergabe fort.
- **`/musik genre`** — Wähle im Menü eine Playlist nach Genre.
- **`/musik klang-andere`** — Wähle einen Klang aus den Soundboards anderer Server und sende ihn in den Sprachkanal.
- **`/musik klang-stoppen`** — Stoppt den gerade gestarteten Klang in deinem Sprachkanal.
- **`/musik klang`** — Spielt einen Soundeffekt in deinem Sprachkanal.
- **`/musik lautstärke lauter`** — Erhöht die Lautstärke.
- **`/musik lautstärke leiser`** — Verringert die Lautstärke.
- **`/musik lautstärke setzen`** — Setzt die Lautstärke auf einen bestimmten Wert (0-200).
- **`/musik läuft-gerade`** — Zeigt den laufenden Titel mit Fortschrittsbalken.
- **`/musik mischen`** — Mischt die Reihenfolge der Titel in der Warteschlange.
- **`/musik nonstop an`** — Aktiviert die Dauerschleife der aktuellen Warteschlange.
- **`/musik nonstop aus`** — Deaktiviert die Dauerschleife.
- **`/musik pause`** — Pausiert die Wiedergabe.
- **`/musik radio`** — Sucht ein Radio aus aller Welt und reiht es ein.
- **`/musik schleife titel`** — Schaltet die Wiederholung des aktuellen Titels ein/aus.
- **`/musik schleife warteschlange`** — Schaltet die Wiederholung der ganzen Warteschlange ein/aus.
- **`/musik stopp`** — Stoppt die Wiedergabe und leert die Warteschlange.
- **`/musik titel gehe-zu`** — Springt zu einer Stelle: 1:30, +0:30 vor, -0:15 zurück.
- **`/musik titel karaoke`** — Zeigt die Zeilen des Titels während des Spielens, im Takt.
- **`/musik titel neustart`** — Startet den laufenden Titel von vorn.
- **`/musik titel suchen`** — Sucht einen Titel und wähle unter 10 Ergebnissen.
- **`/musik titel text`** — Zeigt den Text des laufenden Titels.
- **`/musik trennen`** — Trennt den Musikbot vom Sprachkanal.
- **`/musik verlauf`** — Zeigt die zuletzt gespielten Titel.
- **`/musik warteschlange anzeigen`** — Zeigt die Wiedergabe-Warteschlange.
- **`/musik warteschlange aufräumen`** — Entfernt die Titel von Nutzern, die nicht mehr im Sprachkanal sind.
- **`/musik warteschlange entfernen`** — Entfernt einen Titel aus der Warteschlange.
- **`/musik warteschlange leeren`** — Leert die Warteschlange, ohne den laufenden Titel anzutasten.
- **`/musik warteschlange letzte`** — Entfernt den letzten Titel, den du eingereiht hast.
- **`/musik warteschlange meine`** — Entfernt alle deine Titel aus der Warteschlange.
- **`/musik warteschlange nach-oben`** — Holt einen Titel nach oben, direkt nach dem laufenden.
- **`/musik warteschlange sofort`** — Startet sofort einen Titel der Warteschlange und überspringt den laufenden.
- **`/musik warteschlange springen-zu`** — Springt direkt zu Titel Nummer N der Warteschlange.
- **`/musik warteschlange suchen`** — Sucht einen Titel in der Warteschlange nach Name.
- **`/musik warteschlange verschieben`** — Verschiebt einen Titel der Warteschlange an eine andere Position.
- **`/musik warteschlange vorschauen`** — Reiht die Vorschau-Titel des Bot-Owners ein.
- **`/musik warteschlange wiederherstellen`** — Reiht die gespeicherten Titel deines Sprachkanals wieder ein (nach einem Neustart).
- **`/musik warteschlange überspringen`** — Entfernt einen Positionsbereich und/oder die Titel eines Nutzers.
- **`/musik wiedergabe`** — Spielt ein Lied oder eine Playlist.
- **`/musik zurück`** — Zurück zum vorherigen Titel.
- **`/musik überspringen`** — Überspringt den laufenden Titel.

## musik-playlists

- **`/musik-playlists aktualisieren`** — Liest den Link neu ein, aus dem du eine Playlist gespeichert hast.
- **`/musik-playlists empfangen`** — Speichert eine Kopie einer per Code geteilten Playlist.
- **`/musik-playlists entfernen`** — Entfernt einen Titel aus einer deiner Playlists.
- **`/musik-playlists erstellen`** — Erstellt eine leere Playlist.
- **`/musik-playlists exportieren`** — Lädt eine deiner Playlists als Datei herunter.
- **`/musik-playlists hinzufügen`** — Fügt einer deiner Playlists einen Titel (oder Link) hinzu.
- **`/musik-playlists importieren`** — Speichert eine Playlist aus einer exportierten Datei.
- **`/musik-playlists laden`** — Reiht eine deiner gespeicherten Playlists ein.
- **`/musik-playlists liste`** — Deine gespeicherten Playlists, oder die Titel einer.
- **`/musik-playlists löschen`** — Löscht eine deiner gespeicherten Playlists.
- **`/musik-playlists server-laden`** — Reiht eine Server-Playlist ein.
- **`/musik-playlists server-liste`** — Die Playlists des Servers.
- **`/musik-playlists server-löschen`** — Löscht eine Server-Playlist.
- **`/musik-playlists server-speichern`** — Speichert die Warteschlange als Server-Playlist.
- **`/musik-playlists speichern`** — Speichert die Warteschlange deines Kanals als Playlist.
- **`/musik-playlists teilen`** — Erstellt einen Code, um eine deiner Playlists zu teilen.
- **`/musik-playlists umbenennen`** — Benennt eine deiner Playlists um.
- **`/musik-playlists zusammenarbeiten`** — Wer eine deiner Playlists bearbeiten darf.

## owner

- **`/owner datenschutz ablehnen`** — Lehnt einen Antrag ab und nennt den Grund.
- **`/owner datenschutz anfragen`** — Ausstehende Anträge auf Datenlöschung.
- **`/owner datenschutz genehmigen`** — Führt eine Löschung aus, benachrichtigt.
- **`/owner desktop lizenz`** — Desktop-Lizenz einer Person.
- **`/owner fallenbilder`** — Bibliothek der Fallenbilder.
- **`/owner hasswörter`** — Wörterbibliothek.
- **`/owner ki netzwerk-boss`** — Veröffentlicht oder beendet den Netzwerk-Boss.
- **`/owner ki vorlage`** — Modell, Stufe und Typen eines Anbieters; Limit.
- **`/owner ki wartung`** — Versetzt die KI überall in Wartung.
- **`/owner modul entladen`** — Entlädt eine Erweiterung.
- **`/owner modul laden`** — Lädt eine Erweiterung.
- **`/owner modul neuladen`** — Lädt eine Erweiterung neu.
- **`/owner netzwerk`** — Sperrt Server, die fehlerhaft melden.
- **`/owner nsfw entsperren`** — Eine Person im NSFW-Bot entsperren (Grund Pflicht, protokolliert).
- **`/owner nsfw korrigieren`** — Das angegebene Geburtsdatum korrigieren (Nachweis im Grund, protokolliert).
- **`/owner nsfw status`** — Status der Altersangabe einer Person.
- **`/owner premium abonnements`** — Aktive Abonnements eines Servers.
- **`/owner premium erlaubnisliste-entfernen`** — Entfernt einen Server von der Premium-Erlaubnisliste.
- **`/owner premium erlaubnisliste-hinzufügen`** — Fügt einen Server der Premium-Erlaubnisliste hinzu.
- **`/owner premium erlaubnisliste-zeigen`** — Listet die Server der Premium-Erlaubnisliste auf.
- **`/owner premium gewähren`** — Gewährt einem Server Premium oder erstellt einen einlösbaren Code.
- **`/owner premium liste`** — Zeigt den Premium-Status aller Module.
- **`/owner premium panel`** — Panel der Premium-Module.
- **`/owner premium plan`** — Pläne: Limits, Preise, Rabatte, vergebene Stufen.
- **`/owner premium umschalten`** — Macht ein Modul premium oder nicht.
- **`/owner premium widerrufen`** — Widerruft das Abonnement eines Moduls.
- **`/owner premium zustand-alle`** — Premium-Status aller Server des Bots.
- **`/owner sperrliste nutzer-entfernen`** — Entfernt einen Nutzer.
- **`/owner sperrliste nutzer-hinzufügen`** — Sperrt einen Nutzer für den Bot.
- **`/owner sperrliste nutzer-liste`** — Gesperrte Nutzer.
- **`/owner sperrliste server-entfernen`** — Entfernt einen Server.
- **`/owner sperrliste server-hinzufügen`** — Sperrt einen Server (der Bot verlässt ihn).
- **`/owner sperrliste server-liste`** — Gesperrte Server.
- **`/owner system anfragen-kanal`** — Legt den Anfragekanal fest.
- **`/owner system ankündigen`** — Sendet eine Ansage an alle Server.
- **`/owner system eval`** — Führt Python-Code aus.
- **`/owner system fall-code`** — Wem ein Fallcode gehört (Datenlöschung).
- **`/owner system gilde-verlassen`** — Der Bot verlässt einen Server.
- **`/owner system globale-antworten`** — Globale Autoantworten (höchstens 20).
- **`/owner system konto-signale`** — IP und Geräte-Fingerabdruck einer Person.
- **`/owner system netzwerk-bann`** — Globaler Bann im iYokai-Netzwerk (mit Bestätigung).
- **`/owner system notfallschlüssel`** — Notfallschlüssel, um die Kontrolle zurückzugewinnen.
- **`/owner system shell`** — Führt einen Shell-Befehl aus.
- **`/owner system speicherstatus`** — RAM-Verbrauch des Prozesses.
- **`/owner system stats`** — Globale Bot-Statistiken.
- **`/owner system vpn-chronik`** — Server-und-IP-Verlauf (VPN).

## owner-radio

- **`/owner-radio genre`** — Playlists des Menüs /musik genre.
- **`/owner-radio knoten`** — Zeigt die Lavalink-Knoten jedes Musikbots (ohne Passwort).
- **`/owner-radio land`** — Land der Musiksuche (standardmäßig keines).
- **`/owner-radio lokal-hinzufügen`** — Fügt der Radio-Playlist eine unveröffentlichte Datei hinzu.
- **`/owner-radio neu-verbinden`** — Verbindet ausgefallene Lavalink-Knoten neu.
- **`/owner-radio ordner`** — Owner-Ordner: Liste, neu einlesen, Vorschauen.
- **`/owner-radio protokoll`** — Log-Ende des lokalen Lavalink (ohne Schlüssel).
- **`/owner-radio quelle`** — Schaltet eine Musikquelle bei laufendem Bot ein oder aus.
- **`/owner-radio quellen`** — Zeigt den Status der Musikquellen (an, Schlüssel ja/nein, Pause).
- **`/owner-radio start`** — Tritt dem geteilten Radio an der aktuellen Stelle bei.
- **`/owner-radio status`** — Wie viele Musikplayer gerade spielen.
- **`/owner-radio stopp`** — Verlässt das Radio auf diesem Server.
- **`/owner-radio titel-auflisten`** — Zeigt die Radio-Playlist.
- **`/owner-radio titel-entfernen`** — Entfernt einen Titel aus der Radio-Playlist.
- **`/owner-radio titel-hinzufügen`** — Fügt der Radio-Playlist einen Titel hinzu.
- **`/owner-radio wort-sperren`** — In Titeln verbotene Wörter im ganzen Bot.

## ticket

- **`/ticket antworten`** — Antworte dem Nutzer dieser ModMail-Unterhaltung.
- **`/ticket assistent`** — Antwort des KI-Assistenten (fürs Team: Entwurf und Zuordnung).
- **`/ticket dm-schließen`** — Schließe diese ModMail-Unterhaltung.
- **`/ticket entfernen`** — Entferne einen Nutzer oder eine Rolle aus diesem Ticket.
- **`/ticket erreichbar`** — Tritt dem bei jedem neuen Ticket benachrichtigten Team bei oder verlasse es.
- **`/ticket erzwingen-schließen`** — Schließe dieses Ticket sofort, ohne Wartezeit.
- **`/ticket fertig`** — Schreibt eine Schnellantwort (genehmigter Artikel) ins Ticket.
- **`/ticket freigeben`** — Gib die Übernahme dieses Tickets ab.
- **`/ticket hinzufügen`** — Füge diesem Ticket einen Nutzer oder eine Rolle hinzu.
- **`/ticket mitschrift`** — Erhalte die Mitschrift, ohne das Ticket zu schließen.
- **`/ticket notizen`** — Privater Team-Thread, um über das Ticket zu sprechen.
- **`/ticket offenhalten`** — Nimm dieses Ticket aus der automatischen Schließung (oder wieder hinein).
- **`/ticket pause-aufheben`** — Hebt die Pause zwischen zwei Tickets für einen Nutzer auf.
- **`/ticket priorität`** — Lege die Priorität dieses Tickets fest.
- **`/ticket schließen-erfragen`** — Frage den Nutzer, ob das Ticket geschlossen werden kann.
- **`/ticket schließen`** — Schließe dieses Ticket.
- **`/ticket umbenennen`** — Benenne dieses Ticket um.
- **`/ticket wiedereröffnen`** — Öffne dieses geschlossene Ticket erneut (wenn das Panel den Kanal behält).
- **`/ticket öffnen`** — Öffne ein Ticket (das Team auch für einen Nutzer oder aus einer Nachricht).
- **`/ticket übergeben`** — Übergib die Übernahme an einen Kollegen.
- **`/ticket übernehmen`** — Übernimm dieses Ticket.

## turnier

- **`/turnier abmelden`** — Du meldest dich von einem Turnier ab.
- **`/turnier anfechten`** — Du fichtst ein Ergebnis an: die Moderatoren entscheiden.
- **`/turnier anmelden`** — Du meldest dich für ein offenes Turnier an.
- **`/turnier bestätigen`** — Du bestätigst das vom Gegner gemeldete Ergebnis.
- **`/turnier daten`** — Sieh, was iYokai AC über dich hat: Zustimmungen, Urteile, Meldungen.
- **`/turnier ergebnis`** — Du meldest das Ergebnis deines Spiels mit Screenshot.
- **`/turnier liste`** — Die offenen Turniere dieses Servers.
- **`/turnier löschen`** — Du löschst deine iYokai-AC-Urteile und -Meldungen.
- **`/turnier rangliste`** — Die Rangliste eines Turniers.
- **`/turnier widerrufen`** — Du widerrufst deine Zustimmung zu iYokai AC für ein Turnier.
- **`/turnier zustimmung`** — Lies, was iYokai AC erfasst, und entscheide, ob du zustimmst.

## werkzeuge

- **`/werkzeuge befehl-anfragen`** — Schlage einen neuen Befehl für den Bot vor.
- **`/werkzeuge datenschutz exportieren`** — Erhalte eine Kopie der Daten, die der Bot über dich speichert.
- **`/werkzeuge datenschutz löschen`** — Beantrage die Löschung deiner persönlichen Daten.
- **`/werkzeuge datenschutz statistiken`** — Zeigt deinen Namen in den Statistik-Ranglisten oder bleibt anonym.
- **`/werkzeuge erinnerer abbrechen`** — Bricht eine Erinnerung oder alle deine ab.
- **`/werkzeuge erinnerer liste`** — Zeigt deine ausstehenden Erinnerungen.
- **`/werkzeuge erinnerer setzen`** — Stellt eine Erinnerung ein.
- **`/werkzeuge formular`** — Fülle ein Formular oder eine Bewerbung dieses Servers aus.
- **`/werkzeuge identität farbe`** — Wähle deine Namensfarbe aus der Palette des Servers.
- **`/werkzeuge identität meine-rolle`** — Ändert Name und Farbe deiner persönlichen Rolle (wenn das Team sie dir erlaubt hat).
- **`/werkzeuge info`** — Infos zum Bot: Version, Einladung und Support.
- **`/werkzeuge meine-strafen`** — Die Strafen, die du in diesem Server erhalten hast (nur du siehst sie).
- **`/werkzeuge melden`** — Melde einen Nutzer dem Server-Team.
- **`/werkzeuge neuigkeiten`** — Die letzten Neuigkeiten des Bots.
- **`/werkzeuge ping`** — Prüft, ob iYokai Main online ist, und seine Latenz.
- **`/werkzeuge prüfung`** — Verifiziere dich in diesem Server (wie der Knopf im Panel).
- **`/werkzeuge rolle`** — Nimm oder gib die wählbaren Rollen des Servers.
- **`/werkzeuge serverstatistik`** — Serverstatistiken: Wachstum, Aktivität von Kanälen und Mitgliedern.
- **`/werkzeuge snipe bearbeiten`** — Zeigt die letzte in diesem Kanal bearbeitete Nachricht.
- **`/werkzeuge snipe nachricht`** — Zeigt die letzte in diesem Kanal gelöschte Nachricht.
- **`/werkzeuge snipe reaktion`** — Zeigt die letzte in diesem Kanal entfernte Reaktion.
- **`/werkzeuge sprache`** — Zeigt oder ändert deine persönliche Sprache (Italienisch oder Englisch).
- **`/werkzeuge steckbrief berechtigungen`** — Rechte eines Mitglieds oder des Bots in einem Kanal.
- **`/werkzeuge steckbrief dienstalter`** — Älteste oder neueste Konten, erste oder letzte Beitretende.
- **`/werkzeuge steckbrief einladung`** — Steckbrief einer Einladung: Server, Kanal, Mitglieder, Ablauf.
- **`/werkzeuge steckbrief emoji`** — Steckbrief eines Emojis: ID, Datum, animiert, Bild.
- **`/werkzeuge steckbrief kanal`** — Steckbrief eines Kanals.
- **`/werkzeuge steckbrief mitglieder`** — Die Mitglieder einer Rolle, oder alle in einer Datei.
- **`/werkzeuge steckbrief nutzer`** — Steckbrief eines Mitglieds: ID, Daten und Rollen.
- **`/werkzeuge steckbrief rolle`** — Steckbrief einer Rolle: Mitglieder, Farbe, Datum, Rechte.
- **`/werkzeuge steckbrief rollen`** — Alle Rollen mit ID, Mitgliedern und Farbe.
- **`/werkzeuge steckbrief server`** — Steckbrief des Servers: Besitzer, Datum, Zahlen, Boosts.
- **`/werkzeuge vorschlagen`** — Schlage eine Idee für diesen Server vor.
- **`/werkzeuge werkzeuge avatar`** — Der Avatar eines Mitglieds groß, vom Server oder global.
- **`/werkzeuge werkzeuge stoppuhr`** — Eine Stoppuhr mit den Knöpfen Runde und Stopp.
- **`/werkzeuge werkzeuge zeichen`** — Name, Code und Unicode-Kategorie der Zeichen eines Textes.

## werkzeuge-server

- **`/werkzeuge-server einladungen chronik`** — Wer ein Mitglied eingeladen hat und die letzten Personen, die es gebracht hat.
- **`/werkzeuge-server einladungen codes`** — Deine Einladungscodes, in Seiten zu 10.
- **`/werkzeuge-server einladungen link`** — Dein persönlicher Einladungslink, der über die Bot-Website läuft.
- **`/werkzeuge-server einladungen nutzer`** — Wie viele Personen ein Mitglied eingeladen hat.
- **`/werkzeuge-server einladungen rangliste`** — Die 10 Mitglieder, die am meisten Personen eingeladen haben.
- **`/werkzeuge-server ereignisse abbrechen`** — Sagt ein Event ab: Angemeldete können nichts mehr ändern.
- **`/werkzeuge-server ereignisse bearbeiten`** — Ändert Titel, Datum, Plätze oder Beschreibung eines Events.
- **`/werkzeuge-server ereignisse erstellen`** — Erstellt ein Event mit Anmeldungen, Plätzen und Erinnerung.
- **`/werkzeuge-server ereignisse liste`** — Die nächsten Events oder die Angemeldeten eines Events.
- **`/werkzeuge-server geburtstag anzeigen`** — Zeigt deinen Geburtstag oder den eines Mitglieds.
- **`/werkzeuge-server geburtstag entfernen`** — Löscht deinen Geburtstag.
- **`/werkzeuge-server geburtstag festlegen`** — Erfasst deinen Geburtstag (nur Tag und Monat).
- **`/werkzeuge-server geburtstag nächste`** — Die nächsten Geburtstage des Servers.
- **`/werkzeuge-server sterne fall`** — Eine zufällige Nachricht aus dem Starboard.
- **`/werkzeuge-server sterne rangliste`** — Wer im Starboard die meisten Sterne erhalten hat.
- **`/werkzeuge-server tag bearbeiten`** — Ändert den Text eines Tags, das du erstellt hast.
- **`/werkzeuge-server tag benutzen`** — Nutzt einen benutzerdefinierten Befehl dieses Servers.
- **`/werkzeuge-server tag erstellen`** — Erstellt ein eigenes Tag (die vom Server gewählte Rolle nötig).
- **`/werkzeuge-server tag löschen`** — Löscht ein Tag, das du erstellt hast.
- **`/werkzeuge-server tag nehmen`** — Übernimm ein Tag, dessen Autor den Server verlassen hat.
- **`/werkzeuge-server tag test`** — Testet ein Tag-Skript: speichert nichts und schreibt keine echten Daten.
- **`/werkzeuge-server umfragen bearbeiten`** — Ändert Frage, Optionen oder Dauer einer offenen Knopf-Umfrage.
- **`/werkzeuge-server umfragen erstellen`** — Erstellt eine Umfrage (bis zu 10 Optionen).
- **`/werkzeuge-server umfragen schaltflächen`** — Erstellt eine Knopf-Umfrage (bis zu 20 Optionen).
- **`/werkzeuge-server umfragen verwalten`** — Liste, Zusammenfassung oder Schließen der Knopf-Umfragen.

## werkzeuge-web

- **`/werkzeuge-web film`** — Infos zu einem Film oder einer TV-Serie.
- **`/werkzeuge-web kürzen`** — Kürzt einen Link (wenn der Server den Befehl aktiviert hat).
- **`/werkzeuge-web notfall`** — Die Notrufnummern eines Landes.
- **`/werkzeuge-web preis`** — Der Preis einer Kryptowährung.
- **`/werkzeuge-web rotationen`** — Splatoon-3-Rotationen und der wöchentliche World-of-Warcraft-Reset.
- **`/werkzeuge-web spiel`** — Ein Steam-Spiel: Preis, Datum und Genres.
- **`/werkzeuge-web steckbrief`** — Der Steckbrief eines Pokémon, Anime, einer Karte oder eines Spielers.
- **`/werkzeuge-web suchen`** — Suche alles: eine schnelle Antwort, das Web oder Videos.
- **`/werkzeuge-web wetter`** — Das Wetter einer Stadt: jetzt und die nächsten Tage.
- **`/werkzeuge-web wiki`** — Die Zusammenfassung eines Wikipedia-Artikels.
- **`/werkzeuge-web wörterbuch`** — Die Bedeutung eines Wortes aus dem Wiktionary.

## sprachkanäle

- **`/sprachkanäle bitrate`** — Legt die Audioqualität des Kanals fest (kbps).
- **`/sprachkanäle einladen`** — Sendet einem Nutzer eine Einladung in deinen Kanal.
- **`/sprachkanäle entsperren`** — Entsperrt den Kanal.
- **`/sprachkanäle erlauben`** — Erlaube einem Nutzer oder einer Rolle den Zutritt, auch wenn der Kanal gesperrt ist.
- **`/sprachkanäle gehen`** — Wechsle in einen Sprachkanal, den du betreten kannst.
- **`/sprachkanäle limit`** — Legt das Nutzerlimit des Kanals fest.
- **`/sprachkanäle rauswurf`** — Wirf einen Nutzer aus deinem Kanal.
- **`/sprachkanäle sperren`** — Sperrt den Kanal (keine neuen Beitritte).
- **`/sprachkanäle status`** — Schreibe, was ihr im Kanal tut (leer: entfernt).
- **`/sprachkanäle transfer`** — Übertrage den Besitz des Kanals.
- **`/sprachkanäle umbenennen`** — Benenne deinen Sprachkanal um.
- **`/sprachkanäle verbergen`** — Verbirgt den Kanal vor Nichtbeteiligten oder zeigt ihn.
- **`/sprachkanäle verweigern`** — Verbiete einem Nutzer oder einer Rolle den Zutritt zum Kanal.
- **`/sprachkanäle übernehmen`** — Übernimm den Kanal, wenn der Besitzer nicht mehr da ist.

## Direkte Befehle (gleiche Funktion wie der lange Befehl)

- **`/ban`** — Bannt ein Mitglied dauerhaft.
- **`/kick`** — Wirft ein Mitglied aus dem Server.
- **`/mute`** — Schaltet ein Mitglied mit einer eigenen Rolle stumm (Alternative zum Timeout).
- **`/pause`** — Pausiert die Wiedergabe.
- **`/play`** — Spielt ein Lied oder eine Playlist.
- **`/queue`** — Zeigt die Wiedergabe-Warteschlange.
- **`/resume`** — Setzt die pausierte Wiedergabe fort.
- **`/shadowban`** — Nimmt Mitgliedern jeden Kanal außer zwei eigenen (auch zeitlich begrenzt).
- **`/skip`** — Überspringt den laufenden Titel.
- **`/stop`** — Stoppt die Wiedergabe und leert die Warteschlange.

## Menü „Apps“ (Rechtsklick)

- **Kanalstatistiken**
- **Mitgliedsstatistiken**
- **Moderationsakte**
- **Nachricht melden**
- **Sichere Kopie anfordern**
- **Ticket öffnen**
- **Verlosung neu ziehen**
- **Zeiten in meiner Zeitzone**
- **Zitat speichern**

## iYokai App (eigene App, auf dem Nutzer installiert)

- **Als Lesezeichen speichern**
- **Als Schnellantwort speichern**
- **An iYokai-Netzwerk melden**
- **Bereinigter Text**
- **Erinnere mich**
- **Erklären oder zusammenfassen**
- **Links prüfen**
- **Meme aus diesem Bild**
- **Profil**
- **Sprachnachricht transkribieren**
- **Zitat als Bild**
- **`/antwort benutzen`** — Schreibt eine deiner Schnellantworten als App-Antwort.
- **`/antwort entfernen`** — Entfernt eine Schnellantwort.
- **`/antwort liste`** — Deine Schnellantworten.
- **`/antwort speichern`** — Speichert eine Schnellantwort (Text, oder Embed mit Titel, Farbe und Bild).
- **`/assistent`** — Dein persönlicher Assistent: frag, wie etwas geht.
- **`/chronik liste`** — Deine letzten Befehle.
- **`/chronik zurücksetzen`** — Löscht deinen Befehlsverlauf.
- **`/desktop geräte`** — Die mit iYokai Desktop verbundenen Geräte: ansehen und trennen.
- **`/desktop hinweise`** — Schaltet Hinweise für Erwähnungen und Antworten im Programm ein oder aus.
- **`/desktop status`** — Wie iYokai Desktop verbunden ist und welche Hinweise du hast.
- **`/desktop team`** — Erlaubt einem Gerät, auf Servern zu handeln, auf denen du im Team bist, oder nimmt es zurück.
- **`/desktop trennen`** — Widerruft den Code: das Programm kommt nicht mehr rein.
- **`/desktop verbinden`** — Verbindet iYokai Desktop: gib den kurzen Code ein, den das Programm zeigt.
- **`/desktop wörter`** — Die Schlüsselwörter, die dich benachrichtigen (kommagetrennt; leer entfernt sie).
- **`/einstellungen antworten`** — Befehlsantworten sieht nur du, oder alle sehen sie.
- **`/einstellungen anzeigen`** — Deine aktuellen Einstellungen.
- **`/einstellungen chronik`** — Deine letzten Befehle speichern (Ausschalten löscht den Verlauf).
- **`/einstellungen dm`** — Darf die App dir per DM schreiben (Erinnerungen, Erinnere-mich)?
- **`/einstellungen profil`** — Andere sehen dein globales Profil (Stufe, Clan, Medaillen).
- **`/einstellungen sprache`** — Italienisch oder Englisch für Antworten, die nur du siehst.
- **`/erinnerung abbrechen`** — Bricht eine deiner Erinnerungen ab.
- **`/erinnerung erstellen`** — Ich schreibe dir per DM nach der gewählten Zeit.
- **`/erinnerung liste`** — Zeigt deine ausstehenden Erinnerungen.
- **`/finden`** — Sucht eine Funktion der iYokai-App: Befehle und Nachrichtenmenüs.
- **`/kanal erinnerung`** — Der Bot schreibt nach der gewählten Zeit eine Erinnerung in diesen Kanal.
- **`/kanal suchen`** — Sucht einen Text in den letzten Nachrichten des Kanals.
- **`/kanal zusammenfassen`** — Fasst die letzten Nachrichten des Kanals zusammen.
- **`/kanal übersetzen`** — Übersetzt die letzten Nachrichten des Kanals in deine Sprache.
- **`/lesezeichen entfernen`** — Entfernt ein Lesezeichen.
- **`/lesezeichen liste`** — Zeigt deine Lesezeichen, die neuesten zuerst.
- **`/notizen entfernen`** — Entfernt eine Notiz oder einen Listeneintrag.
- **`/notizen hinzufügen`** — Fügt eine Notiz oder einen Listeneintrag hinzu.
- **`/notizen liste`** — Zeigt deine Notizen oder eine Liste.
- **`/playlist anzeigen`** — Zeigt die Titel einer deiner Playlists.
- **`/playlist entfernen`** — Entfernt einen Titel aus einer deiner Playlists.
- **`/playlist erstellen`** — Erstellt eine leere Playlist.
- **`/playlist hinzufügen`** — Fügt einer deiner Playlists einen Titel hinzu.
- **`/playlist liste`** — Deine Playlists.
- **`/playlist löschen`** — Löscht eine deiner Playlists.
- **`/profil`** — Steckbrief eines Nutzers; dein globales Profil und die Rangkarte.
- **`/radio uhrzeit`** — Was gerade im iYokai-Radio läuft, mit Link zur Textsuche.
- **`/spass bild`** — Sucht ein für alle geeignetes Bild auf Pixabay.
- **`/spass effekt`** — Avatar-Effekt: Regenbogen, R.I.P., gesucht, triggered.
- **`/spass einschätzen`** — Bewertet etwas von 0 bis 10.
- **`/spass kugel8`** — Stelle der magischen 8-Kugel eine Frage.
- **`/spass meme`** — Ein Meme mit Text oben und unten, auf einem Bild oder Avatar.
- **`/spass münze`** — Wirf eine Münze: Kopf oder Zahl.
- **`/spass nummer`** — Eine Zufallszahl in einem Bereich.
- **`/spass schere`** — Schere, Stein, Papier gegen den Bot.
- **`/spass ship`** — Berechnet die Verträglichkeit zweier Nutzer.
- **`/spass text`** — Schreibe einen Text in einem besonderen Stil.
- **`/spass tier`** — Zeigt das Bild eines zufälligen Tiers.
- **`/spass wissenswertes`** — Zeigt eine zufällige Wissenswertes.
- **`/spass witz`** — Erzählt einen zufälligen Witz.
- **`/spass wählen`** — Ich wähle zufällig unter den eingegebenen Optionen.
- **`/spass würfel`** — Würfle einen Würfel oder eine Formel wie 3d6+2.
- **`/spass zitat`** — Zeigt ein zufälliges Zitat.
- **`/spass zufällig`** — Würdest du eher, Thema, Rat, magischer Gegenstand.
- **`/support antworten`** — Schreibe dem Team in deiner offenen Anfrage.
- **`/support liste`** — Deine letzten Supportanfragen.
- **`/support öffnen`** — Öffnet eine Supportanfrage beim iYokai-Team.
- **`/werkzeuge berechnen`** — Berechnet einen Ausdruck, z. B. (2+3)*4 oder sqrt(16).
- **`/werkzeuge farbe`** — Zeigt eine Farbe in HEX, RGB und HSL.
- **`/werkzeuge qr`** — Erstellt einen QR-Code aus einem Text oder Link.
- **`/werkzeuge umrechnen`** — Rechnet Längen, Gewichte, Volumen, Geschwindigkeit, Daten und Temperaturen um.
- **`/werkzeuge zeitzone`** — Wie spät es in einer anderen Zeitzone ist.
- **iYokai-Netzwerkstatus**
- **Übersetzen**

## iYokai NSFW (eigene App, nur altersbeschränkte Kanäle)

- **`/nsfw suchen`** — Veröffentlicht hier einen Inhalt mit einem vom Server erlaubten Tag.
- **`/nsfw-admin aktivieren`** — Schaltet die NSFW-Instanz in diesem Server ein oder aus.
- **`/nsfw-admin autopost-stoppen`** — Stoppt die automatische Veröffentlichung (leer: alle).
- **`/nsfw-admin autopost`** — Veröffentlicht automatisch in einem Kanal mit Altersgrenze.
- **`/nsfw-admin minderjährig-melden`** — Meldet ein Konto als minderjährig: Es wird im NSFW-Bot sofort gesperrt.
- **`/nsfw-admin status`** — Zeigt die NSFW-Einstellungen des Servers.
- **`/nsfw-admin tag-entfernen`** — Entfernt ein Tag aus der erlaubten Liste des Servers.
- **`/nsfw-admin tag-hinzufügen`** — Fügt der erlaubten Liste des Servers ein Tag hinzu.

