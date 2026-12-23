🇬🇧 [Read this page in English](Tournaments-and-anticheat.md)

# Tornei e anticheat

Tutti i comandi: [Comandi dei tornei](Comandi-Tornei.md).

## Organizzare un torneo

1. `/admin-torneo crea`: nome, gioco, regole, se serve l'anticheat. Resta in bozza.
2. `/admin-torneo piattaforme`: da cosa si può giocare.
3. `/admin-torneo documento`: regolamento e informativa.
4. `/admin-torneo staff`: il canale degli avvisi per i moderatori.
5. `/admin-torneo apri`: ora le persone si iscrivono con `/torneo iscriviti`.
6. `/admin-torneo match genera`: gironi o eliminazione, dagli iscritti. Oppure `/admin-torneo match crea` a mano.
7. `/admin-torneo match inizia` e `/admin-torneo match fine` per ogni partita.
8. `/admin-torneo classifica`: la classifica dal vivo nel canale.

## Per chi gioca

| Vuoi | Comando |
|---|---|
| iscriverti o ritirarti | `/torneo iscriviti`, `/torneo ritirati` |
| leggere cosa raccoglie l'anticheat e decidere | `/torneo consenso` |
| cambiare idea | `/torneo revoca` |
| dichiarare un risultato | `/torneo risultato`, con lo screenshot |
| confermarlo o contestarlo | `/torneo conferma`, `/torneo contesta` |
| vedere e cancellare i tuoi dati | `/torneo dati`, `/torneo cancella` |

Se i due giocatori non sono d'accordo decide lo staff, con `/admin-torneo match decidi` e un motivo scritto.

## iYokai AC, l'anticheat

> **In arrivo.** Si potrà accendere quando il suo driver avrà la firma di Microsoft. Fino ad allora il programma non lo installa.

- Funziona solo su Windows, dentro [iYokai Desktop](App-e-Desktop.md).
- È **dichiarato**: prima leggi l'elenco esatto di cosa guarda, poi accetti. Senza consenso non raccoglie niente.
- È acceso **solo durante le partite** del torneo, e si vede.
- Guarda i programmi aperti, i moduli caricati dal gioco, gli overlay, segni di hardware falsificato.
- Non legge i tuoi file, le password, le chat o la memoria degli altri programmi.
- Il video della partita resta sul **tuo** PC. Lo carichi solo se un moderatore lo chiede.
- Un segnale non è una condanna: i casi dubbi li guarda una persona.

**Ban.** Chi viene trovato a barare è escluso da tutti i tornei con l'anticheat del bot. Un admin può farlo giocare nel **suo** server con `/admin-torneo whitelist-ac`; negli altri il ban resta.

Chi gioca da console o telefono non ha l'anticheat: valgono le regole scritte con `/admin-torneo regola`.

## Cosa non fa

- Non blocca un gioco e non chiude programmi.
- Non garantisce che nessuno bari: rende più difficile farlo e lascia delle prove.
- Non banna dal server di Discord: decide lo staff.
