Compra un animale, tienilo in salute, fallo giocare e lottare. E la pesca, con specie da scoprire. Ogni animale ha un numero (ID): si vede con `lista`.

## Il tuo animale

### compra
Gatto, volpe, civetta o rana, con il nome che vuoi.
> /giochi-animali compra specie:Volpe (800) nome:Kitsu

### lista
Fame, pulizia, gioco e livello di tutti i tuoi animali.

### cura
Dai da mangiare, pulisci o gioca: una volta all'ora per ogni cosa. Se lo trascuri, non può fare attività.
> /giochi-animali cura animale:3 cosa:Gioca

### attivita
Se sta bene, riporta monete: riporto, nuoto o canto, ogni 2 ore.
> /giochi-animali attivita animale:3 tipo:Riporto

### sitter
Parti? Qualcuno se ne occupa per te, a 40 monete al giorno.
> /giochi-animali sitter animale:3 giorni:3

### posto
Compra spazio per un altro animale, fino a 2 posti in più.

## Con gli altri

### incontro
I vostri animali giocano insieme, e può nascere un cucciolo. L'altro deve accettare.
> /giochi-animali incontro animale:3 membro:@Sara suo_animale:8

### lotta
Una lotta amichevole, senza puntata: esperienza a tutti e due.
> /giochi-animali lotta animale:3 membro:@Sara suo_animale:8

### adozioni
Gli animali che aspettano una famiglia.

### adotta
Ne prendi uno, se hai un posto libero.
> /giochi-animali adotta animale:12

### abbandona
Lasci il tuo in adozione: qualcun altro potrà prenderlo.
> /giochi-animali abbandona animale:3

## Pesca

### pesca lancia
Getta la lenza in uno stagno, un fiume o nel mare, ogni 15 minuti. Ogni posto ha i suoi pesci.
> /giochi-animali pesca lancia luogo:Mare

### pesca vendi
Vende tutti i pesci che hai in deposito.

### pesca guida
Il deposito e le specie già scoperte.

### pesca acquario
La tua collezione: quali specie e quante.

### pesca attrezzi
Esche per la fortuna, una rete che pesca da sola, una canna più veloce. Si pagano in **perle**, che si trovano pescando.
> /giochi-animali pesca attrezzi compra:rete

### pesca rete
Raccoglie quello che la rete ha preso mentre eri via.

### pesca abilita
Le abilità, da sbloccare con i punti delle sfide.
> /giochi-animali pesca abilita sblocca:pazienza

### pesca stagione
Il pass del mese: ogni 100 punti un premio. È gratis.
> /giochi-animali pesca stagione riscuoti:True

### pesca classifica
I migliori pescatori di oggi.

### pesca storico
Le tue ultime catture e vendite, per 30 giorni.
