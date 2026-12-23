Le regole fini su cosa dà XP. Quelle di base vanno bene per quasi tutti: si cambiano se qualcuno «bara» o se il server vive di vocali, forum o reazioni.

## Messaggi

### messaggi
XP fisso per messaggio, oppure **a parola** (chi scrive di più guadagna di più, fino a un tetto). In più un bonus per messaggi lunghi o con immagini.
> /admin-livelli-guadagno messaggi modo:A parola xp_parola:2 parole_max:20

### prefissi
I messaggi che iniziano così non contano: serve per i comandi di altri bot.
> /admin-livelli-guadagno prefissi azione:Aggiungi prefisso:!

### contesti
Se contano anche thread, post dei forum e chat dei canali vocali.
> /admin-livelli-guadagno contesti thread:True forum:True chat_vocale:False

### canali
L'elenco di `/admin-livelli escludi` può funzionare al contrario: XP **solo** nei canali elencati.
> /admin-livelli-guadagno canali modo:Solo i canali dell'elenco

## Vocale

### vocale
Quante persone servono nel canale, il controllo su chi sta da solo o senza audio, e quanti minuti al giorno contano.
> /admin-livelli-guadagno vocale persone:2 anti_farm:True max_minuti:240

## Altri guadagni

### reazioni
XP a chi mette e a chi riceve una reazione. Spento di base.
> /admin-livelli-guadagno reazioni messa:1 ricevuta:3

### comandi
XP per l'uso dei comandi. Spento di base.
> /admin-livelli-guadagno comandi attivo:True

## Curva dei livelli

### formula
Quanto diventa difficile salire: classica, lineare, esponenziale o costante. **Ricalcola il livello di tutti** partendo dagli XP, che non cambiano.
> /admin-livelli-guadagno formula formula:Lineare
