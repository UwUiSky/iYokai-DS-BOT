🇬🇧 [Read this page in English](Privacy-and-data.md)

# Privacy

In parole semplici. Il testo completo è nella pagina `/privacy` del sito.

## I tuoi diritti, in tre comandi

| Vuoi | Comando |
|---|---|
| una copia di tutto quello che il bot sa di te | `/utility privacy esporta` |
| cancellare i tuoi dati | `/utility privacy cancella` |
| non comparire con il tuo nome nelle statistiche | `/utility privacy statistiche` |

La cancellazione viene esaminata dal proprietario del bot e ti arriva la risposta. Restano solo i dati di sicurezza che servono a difendere gli altri, come un ban attivo.

## Quanto restano i dati

| Cosa | Quanto |
|---|---|
| Testo dei messaggi, solo se i log avanzati sono accesi | 7 giorni, cifrato |
| Storico degli eventi | 30 giorni (180 con Premium) |
| Trascrizioni dei ticket | 90 giorni, cifrate |
| Prove allegate ai casi | 180 giorni |
| Indirizzo IP della verifica dalla pagina web | 30 giorni dopo l'uscita, 180 dopo un'espulsione, 365 dopo un ban |
| Confronto tra account doppi | 90 giorni |
| Dati dell'anticheat | 90 giorni; quelli di un ban finché dura |
| Dati di un server che toglie il bot | 90 giorni |
| Copia notturna dell'intero database | 30 giorni |

Il proprietario del bot tiene anche una copia cifrata di ogni server, che resta finché non la elimina.

## L'indirizzo IP

Si raccoglie **solo** se il server usa la verifica dalla pagina web, o nei tornei con l'anticheat. È cifrato. Gli admin del tuo server **non lo vedono mai**: vedono solo «possibile account doppio» o «VPN». Lo può leggere solo il proprietario del bot, per la sicurezza, e ogni lettura resta registrata.

## Con chi vengono condivisi

- Con nessuno, per pubblicità o vendita. Mai.
- Se il server accende l'AI, il testo che chiedi di lavorare va al servizio che risponde. Vedi [Intelligenza artificiale](Intelligenza-artificiale.md).
- Se il server aderisce alla [rete di protezione](Sicurezza.md), gli altri server sanno che una persona è stata sanzionata, non cosa ha scritto.

## Per gli admin

`/admin-bot-config reset` con `anche_i_dati` cancella tutto ciò che riguarda il tuo server, dopo 30 giorni in cui puoi ripensarci.
