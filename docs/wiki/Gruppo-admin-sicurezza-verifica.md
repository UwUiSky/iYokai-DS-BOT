<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-security-verification.md)

# /admin-sicurezza-verifica

Chi entra deve dimostrare di essere una persona prima di vedere il server. Si prepara una volta: un ruolo «verificato», un canale visibile a tutti, `setup` e poi `panel`.

12 comandi · Categoria: [Sicurezza e verifica](Comandi-Sicurezza.md) · Guida: [Sicurezza e verifica](Sicurezza.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Preparare la verifica](#preparare-la-verifica)**

- [`/admin-sicurezza-verifica setup`](#admin-sicurezza-verifica-setup): Configura il Verify.
- [`/admin-sicurezza-verifica panel`](#admin-sicurezza-verifica-panel): Pubblica il pannello di verifica.
- [`/admin-sicurezza-verifica opzioni`](#admin-sicurezza-verifica-opzioni): Ruolo «non verificato» e ruoli extra.
- [`/admin-sicurezza-verifica tempi`](#admin-sicurezza-verifica-tempi): Promemoria, tempo massimo, azione su chi fallisce, verifica solo ai sospetti.

**[Aiutare una persona](#aiutare-una-persona)**

- [`/admin-sicurezza-verifica manuale`](#admin-sicurezza-verifica-manuale): Verifica a mano un membro, senza controlli.
- [`/admin-sicurezza-verifica invia`](#admin-sicurezza-verifica-invia): Rimanda a un membro il messaggio per verificarsi.
- [`/admin-sicurezza-verifica tentativi`](#admin-sicurezza-verifica-tentativi): Tentativi di verifica di un utente.

**[Chi passa sempre e chi mai](#chi-passa-sempre-e-chi-mai)**

- [`/admin-sicurezza-verifica whitelist-add`](#admin-sicurezza-verifica-whitelist-add): Aggiungi un utente alla whitelist.
- [`/admin-sicurezza-verifica whitelist-remove`](#admin-sicurezza-verifica-whitelist-remove): Rimuovi un utente dalla whitelist.
- [`/admin-sicurezza-verifica blacklist-add`](#admin-sicurezza-verifica-blacklist-add): Aggiungi un utente alla blacklist.
- [`/admin-sicurezza-verifica blacklist-remove`](#admin-sicurezza-verifica-blacklist-remove): Rimuovi un utente dalla blacklist.

**[Numeri](#numeri)**

- [`/admin-sicurezza-verifica statistiche`](#admin-sicurezza-verifica-statistiche): Ingressi, uscite, captcha e verifiche.

## Preparare la verifica

### /admin-sicurezza-verifica setup

**Configura il Verify.**

Sceglie il metodo (bottone, reazione o pagina web), il ruolo da dare, l'età minima dell'account e il captcha. La pagina web è l'unica che riconosce account doppi e VPN.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-verifica setup method:Button verified_role:@Verificato captcha_enabled:True captcha_tipo:Immagine`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `method` | sì | Modalità: bottone (supporta captcha), reazione o pagina web (riconosce gli account doppi) (testo) | scegli tra: Button, Reaction, Pagina web |
| `verified_role` | sì | Ruolo da assegnare dopo la verifica (ruolo) |  |
| `min_account_age_days` | no | Età minima dell'account in giorni (0 = disattivato) (numero intero) | da 0 a 3650 |
| `min_mutual_servers` | no | Server in comune minimi richiesti (0 = disattivato) (numero intero) | da 0 a 100 |
| `captcha_enabled` | no | Richiedi un captcha (solo modalità bottone) (sì o no) |  |
| `log_channel` | no | Canale dove loggare ogni tentativo (canale) | tipo: testo, annunci |
| `captcha_tipo` | no | Tipo di captcha: somma scritta o immagine con lettere storte (testo) | scegli tra: Somma scritta, Immagine |

**Quando dice di no, o avvisa:**

- Il captcha non è supportato in modalità reaction: una reazione non può aprire una finestra di verifica. Usa la modalità Button se vuoi il captcha.
- La pagina web sostituisce il captcha: scegli la pagina web senza captcha, oppure il bottone con il captcha.
- La verifica dalla pagina web richiede il pannello web del bot acceso: per ora non lo è. Scegli il bottone o la reazione.

### /admin-sicurezza-verifica panel

**Pubblica il pannello di verifica.**

Pubblica il messaggio con il bottone **nel canale dove usi il comando**. Titolo, testo, colore e scritta del bottone sono tuoi.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-verifica panel titolo:Benvenuto testo:Premi qui per entrare bottone:Entra`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `titolo` | no | Titolo del pannello (vuoto: quello di base) (testo) | da 1 a 256 caratteri |
| `testo` | no | Testo del pannello (vuoto: quello di base) (testo) | da 1 a 2000 caratteri |
| `colore` | no | Colore, per esempio #c24a3a (testo) | da 6 a 7 caratteri |
| `bottone` | no | Scritta del bottone (vuoto: «Verify») (testo) | da 1 a 80 caratteri |
| `emoji` | no | Emoji del bottone (testo) | da 1 a 60 caratteri |

**Quando dice di no, o avvisa:**

- Configura prima il Verify con `/admin-sicurezza-verifica setup`.
- Non riesco ad aggiungere la reazione … al pannello (mi manca Aggiungi reazioni?). Aggiungila a mano: il pannello funziona lo stesso.

### /admin-sicurezza-verifica opzioni

**Ruolo «non verificato» e ruoli extra.**

I dettagli: ruolo «non verificato» dato all'ingresso, fino a 3 ruoli in più dopo la verifica, aspetto del captcha, testo della pagina web, chi avvisare per gli account doppi.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-verifica opzioni non_verificato:@Non verificato captcha_lunghezza:5`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `non_verificato` | no | Dato all'ingresso, tolto alla verifica (ruolo) |  |
| `extra_1` | no | Ruolo extra alla verifica (ruolo) |  |
| `extra_2` | no | Altro ruolo extra (ruolo) |  |
| `extra_3` | no | Altro ruolo extra (ruolo) |  |
| `azzera` | no | Togli questi ruoli (sì o no) |  |
| `log_compatto` | no | Nel log una riga sola per tentativo, invece della scheda completa (sì o no) |  |
| `ruolo_avviso_alt` | no | Ruolo avvisato a ogni account doppio (serve il permesso «Menziona tutti») (ruolo) |  |
| `captcha_lunghezza` | no | Lettere del captcha a immagine (da 4 a 8) (numero intero) | da 4 a 8 |
| `testo_pagina` | no | Testo mostrato sopra il bottone della pagina web di verifica (fino a 1000 caratteri) (testo) | da 1 a 1000 caratteri |
| `captcha_misura` | no | Grandezza dell'immagine del captcha (testo) | scegli tra: Piccola, Media, Grande |
| `captcha_colore` | no | Colore delle lettere, scuro, per esempio #3a2a2a (testo) | da 6 a 7 caratteri |

**Quando dice di no, o avvisa:**

- Il colore va scritto come #3a2a2a ed è troppo chiaro se non si legge sullo sfondo: scegline uno più scuro.
- Per scegliere il ruolo da avvisare serve il permesso «Menziona tutti», e non può essere @everyone.

### /admin-sicurezza-verifica tempi

**Promemoria, tempo massimo, azione su chi fallisce, verifica solo ai sospetti.**

Quando ricordarlo, quanto tempo c'è, cosa fare a chi non riesce. Può chiedere la verifica **solo agli account sospetti**, o sospenderla per qualche ora. Vale per chi entra da adesso.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-verifica tempi promemoria_minuti:30 scadenza_minuti:1440 azione_scadenza:Kick`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `promemoria_minuti` | no | DM di promemoria dopo questi minuti (0 = spento) (numero intero) | da 0 a 1440 |
| `scadenza_minuti` | no | Tempo massimo per verificarsi, in minuti (0 = nessun limite) (numero intero) | da 0 a 1440 |
| `azione_scadenza` | no | Cosa fare a chi non si verifica in tempo (testo) | scegli tra: Kick, Ban |
| `azione_fallita` | no | Cosa fare a chi non passa la verifica (testo) | scegli tra: Niente, Quarantena, Kick, Ban |
| `solo_sospetti` | no | Verifica solo account giovani (meno di 7 giorni) o senza avatar (sì o no) |  |
| `azione_eta` | no | Account più giovane dell'età minima: aspetta il via libera o viene espulso (testo) | scegli tra: Attendi, Kick |
| `sospendi_ore` | no | Modalità cieca: per queste ore chi entra riceve subito il ruolo (0 = spenta) (numero intero) | da 0 a 720 |
| `dm_ingresso` | no | Chi entra riceve subito un messaggio privato con il modo di verificarsi (sì o no) |  |

## Aiutare una persona

### /admin-sicurezza-verifica manuale

**Verifica a mano un membro, senza controlli.**

Verifica tu un membro, senza controlli. Per chi non riesce con il captcha.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-verifica manuale member:@Luca`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da verificare (membro) |  |

**Quando dice di no, o avvisa:**

- Configura prima il Verify con `/admin-sicurezza-verifica setup`.
- Non sono riuscito a dare i ruoli: controlla i miei permessi.

### /admin-sicurezza-verifica invia

**Rimanda a un membro il messaggio per verificarsi.**

Gli rimanda il messaggio privato con le istruzioni. Se ha i privati chiusi te lo dice.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-verifica invia membro:@Luca`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Il membro a cui mandare l'invito in DM (membro) |  |

**Quando dice di no, o avvisa:**

- Il membro è già verificato, oppure il Verify non è configurato.

### /admin-sicurezza-verifica tentativi

**Tentativi di verifica di un utente.**

Tutti i tentativi di una persona, con l'esito. Con `csv:True` un file; senza utente, quello di tutto il server (una volta all'ora).

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-verifica tentativi member:@Luca`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | no | L'utente (anche se non è nel server) (membro) |  |
| `csv` | no | Esporta in un file CSV (senza utente: tutto il server, una volta all'ora) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Indica un utente, oppure scegli l'esportazione CSV di tutto il server.
- Nessun tentativo registrato.
- L'esportazione di tutto il server si può chiedere una volta all'ora. Riprova più tardi, oppure indica un utente.

## Chi passa sempre e chi mai

Funzionano anche con l'ID di chi non è ancora entrato.

### /admin-sicurezza-verifica whitelist-add

**Aggiungi un utente alla whitelist.**

Questa persona salta i controlli.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-verifica whitelist-add member:@Luca`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | L'utente (anche se non è nel server) (membro) |  |

### /admin-sicurezza-verifica whitelist-remove

**Rimuovi un utente dalla whitelist.**

Torna ai controlli normali.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-verifica whitelist-remove member:@utente`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | L'utente (anche se non è nel server) (membro) |  |

### /admin-sicurezza-verifica blacklist-add

**Aggiungi un utente alla blacklist.**

Questa persona non può mai verificarsi, quindi non vede il server.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-verifica blacklist-add member:@Luca`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | L'utente (anche se non è nel server) (membro) |  |

### /admin-sicurezza-verifica blacklist-remove

**Rimuovi un utente dalla blacklist.**

Le ridà la possibilità di verificarsi.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-verifica blacklist-remove member:@utente`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | L'utente (anche se non è nel server) (membro) |  |

## Numeri

### /admin-sicurezza-verifica statistiche

**Ingressi, uscite, captcha e verifiche.**

Ingressi, uscite, captcha sbagliati, verifiche riuscite, persone espulse per tempo scaduto. Se i falliti sono tanti, il captcha è troppo difficile.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-verifica statistiche giorni:30`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `giorni` | no | Giorni indietro (default 7) (numero intero) | da 1 a 365 |
