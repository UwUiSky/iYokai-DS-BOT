<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Commands-Moderation.md)

# Comandi: Moderazione

85 comandi. Come si configura, passo per passo: [Moderazione](Moderazione.md).

## [/mod-sanzioni](Gruppo-mod-sanzioni.md)

Tutto ciò che si dà a una persona che **resta nel server**: avvisi, timeout, mute, quarantena, shadowban. Per farla uscire c'è [`/mod-ban`](Gruppo-mod-ban.md). Ogni sanzione crea un caso numerato, che poi si legge e si corregge con [`/mod-casi`](Gruppo-mod-casi.md).

| Sottocategoria | Comandi |
|---|---|
| [Avvisi](Gruppo-mod-sanzioni.md#avvisi) | [warn](Gruppo-mod-sanzioni.md#mod-sanzioni-warn), [massa warn](Gruppo-mod-sanzioni.md#mod-sanzioni-massa-warn), [applica](Gruppo-mod-sanzioni.md#mod-sanzioni-applica) |
| [Togliere la parola](Gruppo-mod-sanzioni.md#togliere-la-parola) | [timeout](Gruppo-mod-sanzioni.md#mod-sanzioni-timeout), [untimeout](Gruppo-mod-sanzioni.md#mod-sanzioni-untimeout), [massa timeout](Gruppo-mod-sanzioni.md#mod-sanzioni-massa-timeout), [mute](Gruppo-mod-sanzioni.md#mod-sanzioni-mute), [unmute](Gruppo-mod-sanzioni.md#mod-sanzioni-unmute) |
| [Isolare una persona](Gruppo-mod-sanzioni.md#isolare-una-persona) | [quarantena](Gruppo-mod-sanzioni.md#mod-sanzioni-quarantena), [libera](Gruppo-mod-sanzioni.md#mod-sanzioni-libera), [shadowban dai](Gruppo-mod-sanzioni.md#mod-sanzioni-shadowban-dai), [shadowban togli](Gruppo-mod-sanzioni.md#mod-sanzioni-shadowban-togli), [shadowban canali](Gruppo-mod-sanzioni.md#mod-sanzioni-shadowban-canali) |
| [Soprannomi](Gruppo-mod-sanzioni.md#soprannomi) | [nick](Gruppo-mod-sanzioni.md#mod-sanzioni-nick) |
| [Opzioni delle sanzioni](Gruppo-mod-sanzioni.md#opzioni-delle-sanzioni) | [opzioni imposta](Gruppo-mod-sanzioni.md#mod-sanzioni-opzioni-imposta), [opzioni dm](Gruppo-mod-sanzioni.md#mod-sanzioni-opzioni-dm), [opzioni avvisi](Gruppo-mod-sanzioni.md#mod-sanzioni-opzioni-avvisi), [opzioni azioni](Gruppo-mod-sanzioni.md#mod-sanzioni-opzioni-azioni), [opzioni muto](Gruppo-mod-sanzioni.md#mod-sanzioni-opzioni-muto), [opzioni memoria](Gruppo-mod-sanzioni.md#mod-sanzioni-opzioni-memoria), [opzioni aspetto](Gruppo-mod-sanzioni.md#mod-sanzioni-opzioni-aspetto) |

## [/mod-ban](Gruppo-mod-ban.md)

Tutto ciò che **fa uscire** una persona dal server, i ban a tempo e i ricorsi. Prima di ogni sanzione il bot prova ad avvisare in privato; se la persona ha i messaggi chiusi, la sanzione parte lo stesso e la risposta lo dice.

| Sottocategoria | Comandi |
|---|---|
| [Espellere e bannare](Gruppo-mod-ban.md#espellere-e-bannare) | [kick](Gruppo-mod-ban.md#mod-ban-kick), [softban](Gruppo-mod-ban.md#mod-ban-softban), [tempban](Gruppo-mod-ban.md#mod-ban-tempban), [ban](Gruppo-mod-ban.md#mod-ban-ban), [unban](Gruppo-mod-ban.md#mod-ban-unban), [cerca](Gruppo-mod-ban.md#mod-ban-cerca) |
| [Molte persone insieme](Gruppo-mod-ban.md#molte-persone-insieme) | [massa ban](Gruppo-mod-ban.md#mod-ban-massa-ban), [massa kick](Gruppo-mod-ban.md#mod-ban-massa-kick), [massa unban](Gruppo-mod-ban.md#mod-ban-massa-unban), [massa entrati](Gruppo-mod-ban.md#mod-ban-massa-entrati), [massa invito](Gruppo-mod-ban.md#mod-ban-massa-invito) |
| [Ricorsi (appelli)](Gruppo-mod-ban.md#ricorsi-appelli) | [appelli canale](Gruppo-mod-ban.md#mod-ban-appelli-canale), [appelli timeout](Gruppo-mod-ban.md#mod-ban-appelli-timeout), [appelli elenco](Gruppo-mod-ban.md#mod-ban-appelli-elenco) |

## [/mod-casi](Gruppo-mod-casi.md)

La memoria dello staff: ogni sanzione ha un numero, un motivo e un autore. Da qui si legge lo storico, si corregge un errore, si aggiungono prove e note. Le note non le vede mai la persona interessata.

| Sottocategoria | Comandi |
|---|---|
| [Conoscere una persona](Gruppo-mod-casi.md#conoscere-una-persona) | [scheda](Gruppo-mod-casi.md#mod-casi-scheda), [rischio](Gruppo-mod-casi.md#mod-casi-rischio), [nomi](Gruppo-mod-casi.md#mod-casi-nomi), [membri](Gruppo-mod-casi.md#mod-casi-membri), [invito](Gruppo-mod-casi.md#mod-casi-invito) |
| [I casi](Gruppo-mod-casi.md#i-casi) | [caso vedi](Gruppo-mod-casi.md#mod-casi-caso-vedi), [caso storico](Gruppo-mod-casi.md#mod-casi-caso-storico), [caso attive](Gruppo-mod-casi.md#mod-casi-caso-attive), [caso motivo](Gruppo-mod-casi.md#mod-casi-caso-motivo), [caso durata](Gruppo-mod-casi.md#mod-casi-caso-durata), [caso prova](Gruppo-mod-casi.md#mod-casi-caso-prova), [caso chat](Gruppo-mod-casi.md#mod-casi-caso-chat), [caso registra](Gruppo-mod-casi.md#mod-casi-caso-registra), [caso nascondi](Gruppo-mod-casi.md#mod-casi-caso-nascondi), [caso elimina](Gruppo-mod-casi.md#mod-casi-caso-elimina), [caso esporta](Gruppo-mod-casi.md#mod-casi-caso-esporta), [caso classifica-staff](Gruppo-mod-casi.md#mod-casi-caso-classifica-staff), [carico](Gruppo-mod-casi.md#mod-casi-carico) |
| [Avvisi accumulati](Gruppo-mod-casi.md#avvisi-accumulati) | [avvisi elenco](Gruppo-mod-casi.md#mod-casi-avvisi-elenco), [avvisi classifica](Gruppo-mod-casi.md#mod-casi-avvisi-classifica), [avvisi togli](Gruppo-mod-casi.md#mod-casi-avvisi-togli), [avvisi azzera](Gruppo-mod-casi.md#mod-casi-avvisi-azzera), [avvisi azzera-tutti](Gruppo-mod-casi.md#mod-casi-avvisi-azzera-tutti) |
| [Note dello staff](Gruppo-mod-casi.md#note-dello-staff) | [nota aggiungi](Gruppo-mod-casi.md#mod-casi-nota-aggiungi), [nota elenca](Gruppo-mod-casi.md#mod-casi-nota-elenca), [nota modifica](Gruppo-mod-casi.md#mod-casi-nota-modifica), [nota rimuovi](Gruppo-mod-casi.md#mod-casi-nota-rimuovi), [nota svuota](Gruppo-mod-casi.md#mod-casi-nota-svuota) |
| [Motivi pronti](Gruppo-mod-casi.md#motivi-pronti) | [motivi aggiungi](Gruppo-mod-casi.md#mod-casi-motivi-aggiungi), [motivi modifica](Gruppo-mod-casi.md#mod-casi-motivi-modifica), [motivi elenco](Gruppo-mod-casi.md#mod-casi-motivi-elenco), [motivi togli](Gruppo-mod-casi.md#mod-casi-motivi-togli) |

## [/mod-canali](Gruppo-mod-canali.md)

Lavorare sui canali invece che sulle persone: pulire, chiudere, rallentare, gestire i vocali. In emergenza chiude tutto il server con un comando.

| Sottocategoria | Comandi |
|---|---|
| [Pulire](Gruppo-mod-canali.md#pulire) | [clear](Gruppo-mod-canali.md#mod-canali-clear), [reazioni](Gruppo-mod-canali.md#mod-canali-reazioni), [esporta-chat](Gruppo-mod-canali.md#mod-canali-esporta-chat) |
| [Chiudere e rallentare un canale](Gruppo-mod-canali.md#chiudere-e-rallentare-un-canale) | [lock](Gruppo-mod-canali.md#mod-canali-lock), [unlock](Gruppo-mod-canali.md#mod-canali-unlock), [slowmode](Gruppo-mod-canali.md#mod-canali-slowmode), [thread](Gruppo-mod-canali.md#mod-canali-thread) |
| [Chiudere tutto il server](Gruppo-mod-canali.md#chiudere-tutto-il-server) | [blocco attiva](Gruppo-mod-canali.md#mod-canali-blocco-attiva), [blocco canali](Gruppo-mod-canali.md#mod-canali-blocco-canali), [blocco stato](Gruppo-mod-canali.md#mod-canali-blocco-stato), [blocco togli](Gruppo-mod-canali.md#mod-canali-blocco-togli) |
| [Canali vocali](Gruppo-mod-canali.md#canali-vocali) | [vocale dove](Gruppo-mod-canali.md#mod-canali-vocale-dove), [vocale sposta](Gruppo-mod-canali.md#mod-canali-vocale-sposta), [vocale sposta-tutti](Gruppo-mod-canali.md#mod-canali-vocale-sposta-tutti), [vocale muta](Gruppo-mod-canali.md#mod-canali-vocale-muta), [vocale sordina](Gruppo-mod-canali.md#mod-canali-vocale-sordina), [vocale scollega](Gruppo-mod-canali.md#mod-canali-vocale-scollega) |
| [Emoji e sticker](Gruppo-mod-canali.md#emoji-e-sticker) | [espressione](Gruppo-mod-canali.md#mod-canali-espressione) |
