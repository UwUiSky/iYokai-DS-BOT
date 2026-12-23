🇬🇧 [Read this page in English](Alerts.md)

# Avvisi

Il bot scrive in un canale quando qualcuno va in diretta o pubblica qualcosa.

Tutti i comandi: [Comandi degli avvisi](Comandi-Avvisi.md).

## Come si configura

1. Accendi il modulo **Avvisi e feed** con `/admin-bot setup attiva`.
2. Aggiungi quello che vuoi seguire (tabella).
3. `/admin-alert piattaforme opzioni`: ruolo da avvisare, bottone «Guarda», messaggio a fine diretta, filtri per parola o gioco.
4. `/admin-alert messaggio`: scrivi il testo come vuoi tu.
5. `/admin-alert diretta`: prova subito un canale.

| Cosa | Comando |
|---|---|
| Dirette Twitch | `/admin-alert piattaforme twitch` |
| Dirette YouTube | `/admin-alert piattaforme youtube-live` |
| Dirette Kick | `/admin-alert piattaforme kick` |
| Dirette Picarto | `/admin-alert picarto` |
| Video di YouTube | `/admin-alert youtube`, con qualsiasi link del canale |
| Bluesky | `/admin-alert bluesky` |
| Reddit | `/admin-alert subreddit` |
| Podcast | `/admin-alert podcast` |
| Notizie anime e manga, giochi gratis | `/admin-alert feed-noto` |
| Qualsiasi sito con un feed RSS o Atom | `/admin-alert piattaforme feed` |
| Un servizio tuo | `/admin-alert piattaforme webhook` |

Il controllo passa ogni 1-5 minuti, secondo la piattaforma. Un server ha fino a 25 avvisi per tipo e 50 in tutto; quattro volte tanto con [Premium](Premium.md).

`/admin-alert piattaforme elenco` mostra tutti gli avvisi con il loro codice (per esempio `TW-2`): serve per gli altri comandi.

## Ruolo «in diretta»

`/admin-alert ruolo-live aggiungi` dà un ruolo a chi del server sta trasmettendo, e lo toglie alla fine. Si basa sullo stato mostrato da Discord: la persona deve avere collegato Twitch o YouTube al suo profilo, e il proprietario del bot deve avere acceso l'intent delle presenze.

## Cosa non fa

- TikTok, Instagram e X non danno un accesso libero ai loro contenuti. Il bot non aggira i blocchi: `/admin-alert piattaforme guida-social` spiega come usare un servizio esterno con un webhook.
- Twitch, Kick e YouTube funzionano se il proprietario del bot ha messo le loro chiavi.
- Non avvisa di ciò che è uscito **prima** di aggiungere l'avviso.
