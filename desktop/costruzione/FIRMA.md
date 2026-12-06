# Firma del programma (facoltativa, spenta)

Stato: **l'owner per ora non firma.** Senza firma, Windows SmartScreen mostra «Windows ha protetto il PC» al primo avvio
dell'installatore: si va su «Ulteriori informazioni» e «Esegui comunque». Lo script `costruisci.ps1` ha il passo di firma
dietro `-Firma`; `firma.ps1` legge gli argomenti di `signtool` da `SIGNTOOL_ARGOMENTI` (mai nel repository).

## Opzioni gratuite (verificate il 30/11/2026)
1. **SignPath Foundation** (certificato gratuito per progetti open source). Condizioni dal loro sito: licenza open source
   approvata dall'OSI per **tutti** i componenti, nessun componente proprietario, progetto attivo e già rilasciato,
   firma solo di binari costruiti dal proprio sorgente, nome prodotto e versione coerenti nei metadati, approvazione
   manuale di ogni rilascio, autenticazione a due fattori per tutta la squadra, pagina «Code signing policy» sul sito.
   **Non adatta oggi**: il bot e il programma non sono open source. Diventa possibile solo se l'owner pubblica il
   programma per PC (cartella `desktop/`) con una licenza OSI, separata dal bot.
   https://signpath.org/terms
2. **Microsoft Store** (la firma la mette Microsoft sul pacchetto pubblicato). La registrazione come sviluppatore
   individuale è gratuita (annunciata a Build 2025, estesa a settembre 2025). Costa lavoro: pacchetto MSIX o invio
   dell'installatore Win32, controlli di certificazione, scheda dello store. Cambia anche il modo di installare e di
   aggiornare (lo gestisce lo store). Da verificare nella guida di pubblicazione di Microsoft prima di partire.
   https://blogs.windows.com/windowsdeveloper/2025/09/10/free-developer-registration-for-individual-developers-on-microsoft-store/

## Opzioni a pagamento (se l'owner cambia idea)
Azure Trusted Signing (proposta iniziale) o un certificato di firma del codice di una autorità riconosciuta. In entrambi
i casi basta mettere gli argomenti di `signtool` (o il suo sostituto) in `SIGNTOOL_ARGOMENTI` come segreto del flusso di
lavoro e usare `-Firma`.

## ffmpeg nella build (AU, D161)

`costruisci.ps1` scarica ffmpeg da solo (versione e SHA-256 fissati nello script, GPL, licenza copiata accanto). Va firmato solo
`iYokaiDesktop.exe` e l'installatore: `ffmpeg.exe` è di terzi e resta com'è. Se lo SHA non coincide la costruzione si ferma.
