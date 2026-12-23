Chi entra deve dimostrare di essere una persona prima di vedere il server. Si prepara una volta: un ruolo «verificato», un canale visibile a tutti, `setup` e poi `panel`.

## Preparare la verifica

### setup
Sceglie il metodo (bottone, reazione o pagina web), il ruolo da dare, l'età minima dell'account e il captcha. La pagina web è l'unica che riconosce account doppi e VPN.
> /admin-sicurezza-verifica setup method:Button verified_role:@Verificato captcha_enabled:True captcha_tipo:Immagine

### panel
Pubblica il messaggio con il bottone **nel canale dove usi il comando**. Titolo, testo, colore e scritta del bottone sono tuoi.
> /admin-sicurezza-verifica panel titolo:Benvenuto testo:Premi qui per entrare bottone:Entra

### opzioni
I dettagli: ruolo «non verificato» dato all'ingresso, fino a 3 ruoli in più dopo la verifica, aspetto del captcha, testo della pagina web, chi avvisare per gli account doppi.
> /admin-sicurezza-verifica opzioni non_verificato:@Non verificato captcha_lunghezza:5

### tempi
Quando ricordarlo, quanto tempo c'è, cosa fare a chi non riesce. Può chiedere la verifica **solo agli account sospetti**, o sospenderla per qualche ora. Vale per chi entra da adesso.
> /admin-sicurezza-verifica tempi promemoria_minuti:30 scadenza_minuti:1440 azione_scadenza:Kick

## Aiutare una persona

### manuale
Verifica tu un membro, senza controlli. Per chi non riesce con il captcha.
> /admin-sicurezza-verifica manuale member:@Luca

### invia
Gli rimanda il messaggio privato con le istruzioni. Se ha i privati chiusi te lo dice.
> /admin-sicurezza-verifica invia membro:@Luca

### tentativi
Tutti i tentativi di una persona, con l'esito. Con `csv:True` un file; senza utente, quello di tutto il server (una volta all'ora).
> /admin-sicurezza-verifica tentativi member:@Luca

## Chi passa sempre e chi mai

Funzionano anche con l'ID di chi non è ancora entrato.

### whitelist-add
Questa persona salta i controlli.
> /admin-sicurezza-verifica whitelist-add member:@Luca

### whitelist-remove
Torna ai controlli normali.

### blacklist-add
Questa persona non può mai verificarsi, quindi non vede il server.
> /admin-sicurezza-verifica blacklist-add member:@Luca

### blacklist-remove
Le ridà la possibilità di verificarsi.

## Numeri

### statistiche
Ingressi, uscite, captcha sbagliati, verifiche riuscite, persone espulse per tempo scaduto. Se i falliti sono tanti, il captcha è troppo difficile.
> /admin-sicurezza-verifica statistiche giorni:30
