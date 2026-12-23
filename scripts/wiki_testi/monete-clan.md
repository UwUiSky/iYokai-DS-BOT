I clan (gilde): un gruppo con sigla, tesoreria, canali privati e una classifica. Il Capo Clan può nominare vice e moderatori.

## Entrare e uscire

### crea
Fonda un clan. Nasce in debito: la tesoreria va riempita entro il tempo scritto nella risposta, altrimenti il clan si scioglie da solo. Non puoi essere già in un altro.
> /monete-clan crea tag:KITSU name:Volpi della Luna

### invita
Manda un invito, che scade. L'altro deve accettare.
> /monete-clan invita membro:@Sara

### lascia
Esci dal clan.

### espelli
Fai uscire un membro. Solo chi ha un grado abbastanza alto.
> /monete-clan espelli membro:@Luca

### promuovi
Cambia il grado: vice (`co_owner`), `admin`, `mod` o membro.
> /monete-clan promuovi membro:@Sara ruolo:mod

### sciogli
Chiude il clan per sempre.

## Informazioni

### info
La scheda: membri, XP, tesoreria e cosa manca al prossimo canale. Senza sigla, il tuo.
> /monete-clan info tag:KITSU

### membri
Chi c'è e con quale grado.

### classifica
I clan per XP, del mese o di sempre.
> /monete-clan classifica period:Questo mese

## Tesoreria

### tesoreria dona
Le tue monete vanno al clan. Non si riprendono.
> /monete-clan tesoreria dona importo:500

### tesoreria trasferisci
Sposta monete verso un **altro clan tuo**, anche in un altro server.
> /monete-clan tesoreria trasferisci tag_destinazione:LUNA importo:1000

## Migliorare il clan

### compra-canale
Sblocca un canale privato del clan. Servono monete in tesoreria **e** ore passate insieme in vocale: quante, lo dice `info`.
> /monete-clan compra-canale tipo:vocale nome:Tana

### boost gilda
Raddoppia per 24 ore esperienza, monete o entrambe per **tutto** il clan. Paga la tesoreria.
> /monete-clan boost gilda tipo:Exp: ×2 ai punti esperienza (60000 coin)

### boost individuale
Lo stesso, solo per te.
> /monete-clan boost individuale tipo:Coin: ×2 alle coin (6000 coin)
