# iYokai Desktop

Programma per PC di iYokai (SPEC D.1-D.11, #108). Python dalla 3.12 alla 3.14, nessuna libreria obbligatoria. Su Windows e macOS, con `pip install keyring`, il codice personale sta nel deposito delle credenziali del sistema (Gestore credenziali, Portachiavi); senza `keyring` resta in un file.

## Cosa fa

| Voce | Comando | Come |
|---|---|---|
| D.1 Collegamento | `collega`, `dispositivi`, `riepilogo` | Il programma mostra un codice breve: lo scrivi nell'app iYokai e confermi. Il codice del dispositivo lo crea il programma e non lascia il PC (il servizio conserva solo l'impronta). `dispositivi` elenca e scollega (`--revoca N`), `riepilogo` mostra server, avvisi e dispositivi in una chiamata. |
| D.2 Stato (rich presence) | `presenza` | Canale locale (IPC) del client Discord. Testi, immagini, 2 bottoni, timer. |
| D.3 Rotazione | `rotazione a b c --ogni 30` | Minimo 20 secondi (limite di Discord). |
| D.4 Profili | `profilo salva\|elenco\|elimina` | File sul PC. |
| D.5 Notifiche | `avvisi` | Menzioni, risposte, parole chiave, promemoria, assistenza. Si accendono con `/desktop avvisi`. |
| D.6 Storico menzioni | `menzioni [--apri N]` | Salto al messaggio con il link di Discord. |
| D.7 Storico comandi e azioni | `storico` | I tuoi comandi (se hai acceso lo storico) e le azioni del bot per te. |
| D.8 Traduzione e testi pronti | `traduci`, `traduci-appunti`, `incolla NOME` | Il testo tradotto va negli appunti: lo incolli tu. |
| D.9 Pannello staff | `staff blocca\|sblocca\|timeout\|annuncio\|azioni` | Lo fa il bot, con i tuoi permessi veri nel server. |
| D.10 I miei server | `server` | I server dove c'è iYokai, quelli dove sei staff, link al pannello. |
| D.11 Approvazione di Discord | `avanzate` | Notifiche del client e controllo della voce: spente, «da attivare». |

## La finestra (`gui`)

`python -m iyokai_desktop gui` apre la finestra (serve `pip install -r desktop/requisiti-gui.txt`; la riga di comando resta
senza librerie). Pagine: Home (riepilogo con ETag, server, avvisi non letti), Avvisi (filtri, «Apri messaggio», «Segna
letto»), Streamer (dirette di Twitch e Kick, vedi sotto), Comandi e Wiki (vedi sotto), Stato (editor con anteprima, profili, rotazione), Strumenti (traduzione, risposte pronte), Dispositivi,
Impostazioni (lingua tra le 10, tema chiaro/scuro/sistema, avvio con Windows, tasti rapidi, non disturbare). Alla prima
apertura chiede l'indirizzo del servizio e mostra il codice breve. `--nascosto` parte solo con l'icona nella barra,
`--autotest` costruisce ogni pagina ed esce con 0 (lo usa la costruzione su Windows).
Solo su Windows: notifiche native con «Apri» e «Segna letto», tasti globali (RegisterHotKey, mai hook della tastiera),
avvio con Windows (chiave HKCU Run, spento di base). Altrove le notifiche passano dalla barra e gli altri tre sono spenti.
I testi stanno in `iyokai_desktop/lingue/<lingua>.json` (le 10 del bot); il programma non importa il bot.
Costruzione: `costruzione/costruisci.ps1` (Nuitka + Inno Setup per utente, senza amministratore); firma spenta, vedi
`costruzione/FIRMA.md`. Prove: `pip install -r desktop/requisiti-prove-gui.txt`, poi
`QT_QPA_PLATFORM=offscreen python3 -m pytest -q tests/test_desktop_gui_*.py`.

## Streamer (pagina `Streamer`)

Dirette di Twitch e Kick in schede (anteprima, titolo, categoria, spettatori, da quanto): sezioni iYokai, Popolari (con
categorie), Preferiti (stella, al massimo 50) e Ricerca (3-50 caratteri, una ogni 2 secondi). «Guarda» apre il lettore:
una finestra con QtWebView (su Windows WebView2) che carica la pagina del pannello `/hub/guarda/<piattaforma>/<canale>`
in https (Twitch accetta il suo lettore solo da una pagina del nostro dominio: mai file:// né localhost; sopra il lettore
non c'è niente). Se QtWebView manca (serve `PySide6-Addons`) la stessa pagina si apre nel browser. «Apri su Twitch» /
«Apri su Kick» c'è sempre. «In griglia» sceglie fino a 6 canali e «Griglia» apre `/hub/griglia`. Il pannello chiede
l'accesso con Discord la prima volta, dentro il lettore. Gli avvisi `streamer` (un preferito va in diretta) compaiono nel
centro avvisi e come notifica di Windows con «Guarda» e «Apri su…». Le anteprime si tengono solo in memoria.

## Clip (pagina `Clip`)

Registrazione continua in memoria, come Medal: un buffer a segmenti di 2 secondi (30, 60 o 120 secondi da ricordare) del
gioco o dello schermo, con audio del PC e microfono su due tracce separate. Su Windows: cattura con `ddagrab` (schermo) o
`gfxcapture` (finestra in primo piano) di ffmpeg, codifica hardware NVENC, AMF o QSV con ripiego su x264. ffmpeg è un
processo esterno incluso nella build (`ffmpeg\ffmpeg.exe` accanto al programma, già nell'installatore: chi installa non fa niente).
Per costruire non serve metterlo a mano: `costruisci.ps1` scarica da solo, se manca in `costruzione\ffmpeg\`, la build fissata
(BtbN FFmpeg-Builds, rilascio datato, Windows x64 GPL, con ddagrab, gfxcapture, NVENC, AMF, QSV e x264) e la usa solo se lo SHA-256
coincide con quello scritto nello script; copia anche la licenza (`LICENSE-ffmpeg.txt`). Una `ffmpeg.exe` già in quella cartella vince
(non sta nel repository). Per cambiare versione si cambiano insieme rilascio, nome dello zip e SHA-256. Il buffer sta in una cartella a parte
e si cancella allo spegnimento. Il tasto rapido «salva clip» (`Ctrl+Alt+C`, RegisterHotKey) unisce gli ultimi secondi senza
fermare il gioco; la cartella è quella del gioco in primo piano (solo il nome del processo, mai il titolo né il percorso).
Galleria locale con editor semplice: titolo, taglio (clip nuova, l'originale resta), miniatura.
**Condividi**: il programma comprime la clip sotto i 100 MB (limite del server del bot) solo se serve: bitrate calcolato
dalla durata, x264 in due passaggi, codificatore hardware in uno con un secondo tentativo più basso; le tracce audio si
mescolano in una sola perché Discord riproduce la prima. Se anche a 720p e 30 fotogrammi resta oltre i 100 MB, **non
carica**: spiega il limite e propone le alternative (accorciare, abbassare la qualità, YouTube quando sarà attivo). Poi
manda la clip al bot (`POST /api/desktop/clip`, ambito base), sceglie server e canale tra quelli dove il bot c'è e dove si
può scrivere (`GET /api/desktop/clip/destinazioni`), chiede l'inoltro (`POST /api/desktop/clip/<codice>/condividi`) e
mostra il link `/clip/<codice>` da copiare. Mai il token dell'account Discord: solo il codice del dispositivo e l'API del bot.
Fuori da Windows la cattura non parte (lo dice); galleria, taglio e condivisione funzionano ovunque.

### Buffer lungo, due tasti, momenti salienti (CL3)

Il buffer può ricordare da 30 secondi a **15 minuti** (30, 60, 120, 300, 600, 900): sempre su disco, a segmenti da 2 secondi, mai in
memoria. Il bitrate viene da una tabella per qualità (1080p60 25 Mbit/s, 1080p30 15, 720p60 12, 720p30 8; ogni traccia audio
128 kbit/s). Accanto alla durata la pagina dice quanto pesa il buffer pieno, **quanti MB al secondo scrive e quanti GB all'ora**:
su un SSD è una scrittura continua. Non si accende senza il **doppio della stima di spazio libero**. Il disco si sceglie
(di base la cartella dei dati); dentro stanno solo `clip_buffer` e `clip_sessioni`.

Due tasti, solo `RegisterHotKey` (mai un hook), che si registrano **solo mentre il buffer è acceso** e rubano il tasto a tutto
il sistema (F11 serve ai browser). Si cambiano nelle Impostazioni; F1-F24 da soli valgono solo per questi due.
- **`F10` clip rapida**: gli ultimi 30, 60 o 120 secondi (scelta a parte dal buffer).
- **`F11` momenti salienti**: congela il buffer in una sessione (hard link dei segmenti: niente copia, il buffer riparte) e
  segna l'istante. Premuto di seguito allunga la stessa sessione. «Auto» (di base): sopra un gioco a schermo intero **segna
  soltanto** (una notifica lo dice), altrimenti apre l'**editor**; si può fissare «apri sempre» o «segna soltanto».

L'editor (finestra a parte, anche dalla scheda «Momenti salienti» della pagina Clip) mostra linea del tempo con segnalibri,
miniature ogni N secondi (nessun video: `QtMultimedia` non c'è nel pacchetto) e fino a 20 parti: si aggiungono, si spostano
inizio e fine, si tolgono. Si salvano come clip **separate**, **unite** in una o **tutto** il buffer congelato. Il taglio di
base non ricodifica e va al segmento da 2 secondi più vicino; «Taglio preciso» ricodifica il video e parte dove hai scelto.
Le clip entrano nella galleria e si condividono come le altre. Le sessioni si cancellano da sole dopo 2, 3 (di base), 7, 14 o
30 giorni e quando superano un tetto di spazio (10, 30 di base, 60 o 120 GB).

## Comandi e Wiki (pagine `Comandi` e `Wiki`)

«Comandi» mostra l'indice dei comandi di iYokai per un server (e per un canale, se scrivi l'ID): per ognuno «puoi usarlo» o il
motivo per cui no (lo calcola il bot con i controlli veri: permessi, ruoli, politica del server, moduli, premium). Di base si
vedono solo i comandi che puoi usare; «Mostra anche quelli che non posso usare» li mette in grigio con il motivo. La scheda
ha descrizione, opzioni, alias del server e un modulo che costruisce il testo («/gruppo comando opzione:valore»): «Copia» lo
mette negli appunti. «Incolla in Discord» è acceso di base (lo spegni in Impostazioni): porta Discord in primo piano e preme
solo Ctrl+V, mai Invio: lo rileggi e lo invii tu (solo Windows, con l'app Discord). Preferiti (stella) e Recenti restano su
questo PC. «Wiki» ha una pagina per comando nella lingua del programma e ne tiene una copia su questo PC (`wiki-<lingua>.json`):
si legge anche senza rete.

## Primo avvio

1. `python -m iyokai_desktop configura --servizio https://INDIRIZZO_DEL_PANNELLO --app-id ID_APPLICAZIONE`
   L'ID è quello dell'applicazione Discord della rich presence (Developer Portal). Le immagini dello stato si
   caricano lì in «Rich Presence > Art Assets».
2. `python -m iyokai_desktop collega` (con `--nome "Il mio PC"` se vuoi un nome diverso da quello del computer): il
   programma mostra un codice come `ABC-DEF`. Nell'app iYokai scrivi `/desktop collega codice:ABC-DEF`, controlla il
   nome del dispositivo e premi Conferma. Il codice vale 5 minuti.
   Collegamento a mano (codice lungo): `/desktop collega` senza codice, poi `collega --manuale` e incolla.
3. Per le notifiche: `/desktop avvisi` con acceso, `/desktop parole` per le parole chiave.
4. Le azioni sui server (`staff …`) servono dell'ambito staff: `/desktop staff` sul dispositivo, con conferma.
   `/desktop dispositivi` (o `dispositivi` nel programma) mostra e scollega i dispositivi; un dispositivo senza uso per
   90 giorni scade da solo.

Si avvia dalla cartella `desktop/`. La logica sta in `iyokai_desktop/libreria.py` (nessuna stampa): la riga di comando la
usa, la finestra la usa allo stesso modo.

## Tasto rapido per la traduzione

Il programma non ascolta la tastiera. Si assegna una scorciatoia del sistema al comando `traduci-appunti`:
Windows (collegamento con «Tasto di scelta rapida»), macOS (Automazioni rapide), Linux (scorciatoie del desktop).
Copi il testo, premi il tasto, incolli la traduzione.

## Aggiornamenti e licenza (AG, D163)

Il programma controlla il manifesto firmato (`/api/desktop/versione`), scarica l'installatore con ripresa, ne verifica
dimensione e SHA-256 (e Authenticode, se il rilascio è firmato) e lo lancia in silenzio: l'installatore chiude e riapre il
programma. In Impostazioni si sceglie il canale (`stabile` o `prova`) e se aggiornare da soli. Sotto la versione minima il
servizio risponde 426 e il programma si aggiorna prima di continuare. All'avvio controlla anche i file installati
(`integrita.json`, firmato). La licenza è legata all'account Discord: al massimo 2 PC Windows e 2 telefoni Android (D179; se hai già il massimo, il programma lo dice e il codice breve resta valido: togli un dispositivo da Discord con `/desktop dispositivi` o dalla pagina Dispositivi di un altro PC); se l'owner la revoca o
l'account è in blacklist, i dispositivi si spengono. Come si firma un rilascio: `costruzione/FIRMA.md`.

## Tornei (pagina `Tornei`, D166)

Moduli **spenti di base**: `Tornei`, `Registrazione delle partite` e `Anticheat` (questo resta «in arrivo»: non si attiva e non
installa niente). Ogni accensione mostra i documenti (da scorrere fino in fondo), chiede la durata e si spegne da sola alla
scadenza; in basso, sempre, si vede cosa è acceso e fino a quando (e «Registrazione in corso»). Prima si accende il modulo
(documento del programma), poi si sceglie il torneo: col codice dato al briefing o da quelli a cui sei già iscritto. I documenti del
torneo si leggono e si accettano: il consenso lo tiene il servizio (rotte `/api/ac/`), per torneo e modulo, e si spegne anche
lì quando spegni il modulo. Poi match attivo, regolamento e classifica. Le partite si registrano **sul tuo PC** (cartella
`tornei_registrazioni/` nella cartella dei dati o del buffer): a ogni pezzo chiuso il servizio riceve solo la sua impronta SHA-256;
i pezzi restano 30 giorni (e finché c'è una richiesta aperta) e si caricano **solo se il servizio ha una richiesta** (un
moderatore o il regolamento), verso indirizzi firmati; senza rete si riprende dal pezzo mancante. Il punteggio arriva dal gioco
(CS2: copia il file di configurazione mostrato nella pagina nella cartella `cfg`; il programma ascolta solo su `127.0.0.1` con un
token; l'ID Discord dell'avversario si scrive a mano) oppure lo scrive il capitano con l'indirizzo della schermata caricata su
Discord (il programma non scrive su Discord); l'avversario conferma o contesta.

## La logica in Rust (D237, #189)

`rust/` ha tre pacchetti: `nucleo` (le regole, senza `unsafe` e senza finestra), `windows` (le chiamate a Windows: l'`unsafe` sta solo qui) e
`modulo` (li dà al programma di oggi come modulo Python `iyokai_nativo`). In fondo a ogni file Python, `nativo.usa(...)` mette la funzione in
Rust al posto di quella in Python se il modulo c'è; se manca, il programma funziona come prima. `costruisci.ps1 -Rust` lo compila e lo mette dentro.

Prove: `tests/test_desktop_nativo.py` confronta le due versioni su dati veri e rotti apposta; `tests/test_desktop_nativo_windows.py` fa lo stesso
con le chiamate a Windows, su Windows (nella CI: `desktop-windows.yml`).

## Regole

- Nessun uso del token dell'account Discord e nessuna azione a nome tuo (Discord lo vieta).
- Il codice del dispositivo sta nel deposito delle credenziali del sistema (con `keyring`), altrimenti in `codice.txt` nella cartella delle impostazioni (accesso solo tuo); un `codice.txt` vecchio passa al deposito alla prima lettura. Nessun segreto nel programma.
- Il servizio si raggiunge solo in https (http solo su localhost).
- Il salto al messaggio apre solo link `https://discord.com/channels/...`.

## Prove

Dalla cartella principale del progetto: `python3 -m pytest -q tests/test_desktop_prog_*.py`.

## Clip oltre i 100 MB (D181)
Sopra il limite di Discord il programma comprime come prima (se ci sta); se non ci sta, o se vuoi la clip com'è, nella pagina Clip compare «Carica l'originale sulla piattaforma» con l'account tuo (collegato) o quello di iYokai. Il bot pubblica il file (passa da un file temporaneo e non resta nel bot), il programma mostra il link e lo copia negli appunti. L'originale non compresso resta sempre sul tuo PC. Sono accese solo le piattaforme con caricamento ufficiale e link (YouTube, X) e solo dopo l'approvazione dell'app: finché sono spente il bottone non c'è.
