# 1. Account e chiavi

Alla fine avrai: 7 bot creati, 7 token, il tuo ID e l'ID del tuo server.

Apri un gestore di password (Bitwarden, KeePass…) e crea una nota «iYokai»: ogni codice va lì, non in una chat e non in un file sul desktop.

## 1.1 Un account Discord protetto

Chi entra nel tuo account comanda il bot. Prima di tutto: Discord → **Impostazioni utente** → **Il mio account** → **Attiva autenticazione a due fattori**.

## 1.2 Il tuo ID e quello del server

1. Discord → **Impostazioni utente** → **Avanzate** → accendi **Modalità sviluppatore**.
2. Clic destro sul tuo nome → **Copia ID utente**. È `OWNER_ID`.
3. Crea (o scegli) il **tuo** server: è quello dove arriveranno richieste, avvisi e copie. Clic destro sulla sua icona → **Copia ID server**. È `MAIN_GUILD_ID`.
4. In quel server accendi la **Comunità**: Impostazioni server → **Attiva Comunità**. Serve al forum delle copie.

## 1.3 I bot

iYokai non è un bot solo: è una squadra. **Sette sono obbligatori**, perché senza il programma si ferma all'avvio.

| Nome da dare | Riga nel `.env` | Obbligatorio | Cosa fa |
|---|---|---|---|
| iYokai | `YOKAI_BOT_TOKEN` | sì | quello principale |
| iYokai Creator | `YOKAI_CREATOR_TOKEN` | sì | i server di riserva |
| iYokai Music 1 … 5 | `MUSIC_TOKEN_1` … `MUSIC_TOKEN_5` | sì, tutti e 5 | un canale vocale ciascuno |
| iYokai Mod | `YOKAI_MOD_TOKEN` | no | alleggerisce il principale: log e sicurezza |
| iYokai NSFW | `NSFW_TOKEN` | no | contenuti per adulti, separati |
| iYokai App | `YOKAI_APP_TOKEN` | no | comandi sull'account, senza server |

Per **ognuno**:

1. Vai su <https://discord.com/developers/applications> ed entra con il tuo account.
2. **New Application** → scrivi il nome → accetta → **Create**.
3. In **General Information** copia **Application ID**: serve per invitarlo.
4. Apri **Bot** → **Reset Token** → **Copy**. È il token: si vede **una volta sola**. Salvalo subito.
5. Metti icona e descrizione, se vuoi.

### Solo per il principale

Nella scheda **Bot**, sotto **Privileged Gateway Intents**, accendi:

- **Server Members Intent**
- **Message Content Intent**

poi **Save Changes**. Senza, il bot non si collega. **Presence Intent** serve solo al ruolo «in diretta»: puoi lasciarlo spento.

> Oltre i 100 server Discord chiede di verificare il bot e di spiegare a cosa servono questi due intent. I testi pronti sono in [INTENT_PRIVILEGIATI.md](../sviluppo/INTENT_PRIVILEGIATI.md).

### Solo per iYokai App

Scheda **Installation**: lascia accesa solo **User Install** e spegni **Guild Install**.

### Solo per iYokai NSFW

Non accendere **App Discovery**: Discord lo vieta per questi comandi.

## 1.4 Invitarli nel tuo server

Sostituisci `ID` con l'**Application ID** del bot e apri il link:

| Bot | Link |
|---|---|
| Principale e Creator | `https://discord.com/oauth2/authorize?client_id=ID&permissions=8&scope=bot+applications.commands` |
| Music 1-5 | `https://discord.com/oauth2/authorize?client_id=ID&permissions=4398049657856&scope=bot` |
| Mod | `https://discord.com/oauth2/authorize?client_id=ID&permissions=1409017834502&scope=bot` |
| NSFW | `https://discord.com/oauth2/authorize?client_id=ID&permissions=274878024704&scope=bot+applications.commands` |

Poi Impostazioni server → **Ruoli**: trascina il ruolo di **iYokai** in cima.

## 1.5 Il codice di sicurezza dei comandi tuoi

I comandi `/owner` delicati chiedono un codice a 6 cifre, come quello della banca.

1. Installa un'app di autenticazione sul telefono (Aegis, 2FAS, Google Authenticator…).
2. Crea la chiave, su un computer con Python:

   ```bash
   python3 -c "import base64, secrets; print(base64.b32encode(secrets.token_bytes(20)).decode())"
   ```

3. Nell'app: aggiungi account → **inserisci chiave a mano** → incolla. Tipo: a tempo.
4. La stessa chiave andrà nel `.env`, alla riga `OWNER_TOTP_SECRET`.

Finché quella riga è vuota, i comandi delicati **si rifiutano**.

## Controllo

- [ ] 7 token salvati, tutti diversi
- [ ] `OWNER_ID` e `MAIN_GUILD_ID` salvati
- [ ] i due intent accesi sul principale
- [ ] i bot si vedono nel server (spenti, è giusto)
- [ ] la chiave del codice a 6 cifre salvata

Ora: [installa su un server](02-bot-sul-server.md) oppure [sul tuo PC](03-bot-sul-tuo-pc.md).
