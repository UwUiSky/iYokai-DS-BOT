<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-levels-rep.md)

# /admin-livelli-rep

La reputazione: punti che i membri si danno per ringraziarsi. È spenta finché non la accendi.

5 comandi · Categoria: [Livelli, monete e clan](Comandi-Livelli-ed-economia.md) · Guida: [Livelli, monete e clan](Livelli-ed-economia.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Regole e premi](#regole-e-premi)**

- [`/admin-livelli-rep impostazioni`](#admin-livelli-rep-impostazioni): Accendi la reputazione e scegli nome, pausa, limiti, ruoli e «grazie».
- [`/admin-livelli-rep premio`](#admin-livelli-rep-premio): Ruoli dati a una soglia di reputazione (senza soglia: l'elenco).

**[Correggere](#correggere)**

- [`/admin-livelli-rep imposta`](#admin-livelli-rep-imposta): Fissa i punti reputazione di un membro.
- [`/admin-livelli-rep cancella`](#admin-livelli-rep-cancella): Porta a zero la reputazione di un membro.
- [`/admin-livelli-rep azzera`](#admin-livelli-rep-azzera): Azzera la reputazione di tutto il server (serve la parola di conferma).

## Regole e premi

### /admin-livelli-rep impostazioni

**Accendi la reputazione e scegli nome, pausa, limiti, ruoli e «grazie».**

Accende la reputazione e decide nome dei punti, pausa, quanti se ne danno, chi può darli o toglierli, e se vale scrivere «grazie @utente».

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli-rep impostazioni attiva:True nome:Volpi pausa_ore:12 grazie:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attiva` | no | Accendi o spegni la reputazione (sì o no) |  |
| `nome` | no | Nome dei punti (max 20 caratteri) (testo) | da 1 a 20 caratteri |
| `pausa_ore` | no | Ore di pausa tra un comando e l'altro (1-168) (numero intero) | da 1 a 168 |
| `massimo` | no | Punti al massimo per comando (1-10) (numero intero) | da 1 a 10 |
| `tetto` | no | Punti al massimo per persona ogni 24 ore (1-100) (numero intero) | da 1 a 100 |
| `ruolo_togliere` | no | Chi ha questo ruolo può togliere punti (ruolo) |  |
| `dare_richiesto` | no | Per dare serve questo ruolo (ruolo) |  |
| `dare_escluso` | no | Chi ha questo ruolo non può dare (ruolo) |  |
| `ricevere_richiesto` | no | Per ricevere serve questo ruolo (ruolo) |  |
| `ricevere_escluso` | no | Chi ha questo ruolo non può ricevere (ruolo) |  |
| `togli_ruoli` | no | Sì = togli tutte le scelte sui ruoli (sì o no) |  |
| `grazie` | no | Accendi «grazie @utente» (sì o no) |  |
| `grazie_canale` | no | Aggiungi o togli un canale dove vale «grazie» (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Questo ruolo non si può usare qui.

### /admin-livelli-rep premio

**Ruoli dati a una soglia di reputazione (senza soglia: l'elenco).**

Un ruolo a chi arriva a una soglia. Senza soglia mostra l'elenco.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli-rep premio soglia:50 ruolo:@Stimato`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `soglia` | no | Punti da raggiungere (numero intero) | da 1 a 1000000 |
| `ruolo` | no | Il ruolo da dare (ruolo) |  |
| `togli` | no | Sì = togli il premio di questa soglia (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun ruolo premio per la reputazione.
- Scegli anche il ruolo da dare.

## Correggere

### /admin-livelli-rep imposta

**Fissa i punti reputazione di un membro.**

Fissa i punti di una persona, anche sotto zero.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli-rep imposta membro:@Luca punti:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Di chi (membro) |  |
| `punti` | sì | Punti (anche negativi) (numero intero) | da -1000000 a 1000000 |

**Quando dice di no, o avvisa:**

- Non puoi dare né togliere reputazione a te stesso o a un bot.

### /admin-livelli-rep cancella

**Porta a zero la reputazione di un membro.**

La riporta a zero.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli-rep cancella membro:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Di chi (membro) |  |

### /admin-livelli-rep azzera

**Azzera la reputazione di tutto il server (serve la parola di conferma).**

Riporta a zero tutto il server. Va scritta la parola di conferma.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli-rep azzera conferma:AZZERA`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `conferma` | sì | Scrivi AZZERA per confermare (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Per azzerare la reputazione di tutto il server scrivi … nella conferma.
