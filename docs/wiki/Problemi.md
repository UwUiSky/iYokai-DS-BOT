🇬🇧 [Read this page in English](Troubleshooting.md)

# Qualcosa non va

Prima di tutto: `/admin-bot politica diagnosi` con il nome del comando. Dice il motivo esatto per cui non funziona, qui e adesso.

## I comandi non si vedono

1. Riavvia Discord (`Ctrl+R` sul PC).
2. Controlla di avere il livello giusto: `/admin-bot-config permessi`.
3. **Impostazioni server → Integrazioni → iYokai**: qualcuno può aver spento i comandi per il tuo ruolo.
4. Un admin può usare `/admin-bot-config sincronizza`.
5. Nel canale serve il permesso **Usare i comandi dell'app**.

## «L'applicazione non ha risposto»

Il bot è spento o si sta riavviando. Riprova tra un minuto con `/utility ping`.

## Il bot risponde ma non fa quello che deve

| Sintomo | Causa più comune |
|---|---|
| non dà un ruolo | il suo ruolo è sotto: `/admin-ruoli diagnosi` |
| non punisce una persona | ha un ruolo pari o sopra il tuo, o sopra quello del bot |
| non scrive in un canale | gli manca «Inviare messaggi» o «Incorporare link»: `/utility scheda permessi` |
| non dà XP | `/admin-livelli diagnosi` |
| non conta le statistiche | `/admin-moduli statistiche diagnosi` |
| l'AutoMod non scatta | modulo spento, canale esente, oppure sei staff: `/admin-automod status` |
| il messaggio privato non arriva | la persona ha chiuso i messaggi privati |
| i log sono vuoti | `/admin-log stato` |

## La musica non parte

- Nessun bot musicale libero: invitane un altro, o aspetta.
- Il bot musicale non ha «Connettersi» e «Parlare» in quel canale.
- Il brano è bloccato: prova con un altro link.
- Non suona in nessun server: il motore musicale è spento. Lo può riaccendere solo il proprietario del bot.

## Ho sbagliato un'impostazione

`/admin-bot-config history` mostra le ultime modifiche con un numero. `/admin-bot-config rollback` con quel numero torna indietro.

## Ho chiuso fuori tutti

- Dopo un blocco: `/mod-canali blocco togli`.
- Dopo il panico: `/admin-sicurezza panico togli`.
- Dopo la verifica: dai il ruolo a mano con `/admin-sicurezza-verifica manuale`.

Il proprietario del server vede sempre tutti i canali.

## Ancora niente?

- `/supporto apri`, se hai iYokai App.
- Il server di supporto: il link è in `/utility info`.
- Un'[issue su GitHub](https://github.com/UwUiSky/iYokai-DS-BOT/issues), con il comando usato e cosa ti ha risposto. **Mai** password, token o dati di altre persone.
