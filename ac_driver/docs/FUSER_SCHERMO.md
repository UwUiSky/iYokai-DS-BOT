# iYokai AC — fuser dello schermo: EDID e DDC

Decisione: D235. Issue: #187. Completa MINACCE.md §3.4-bis e §5 e DMA_COERENZA.md. Ricerca del 24/12/2026.

## 1. Che cos'è un fuser
Chi bara con una scheda DMA legge la memoria del gioco da un **secondo PC**. Per vedere il disegno del cheat sullo stesso monitor
usa un «fuser»: una scatola HDMI o DisplayPort che unisce le due immagini. Sul PC del gioco non gira niente e non c'è nessuna
finestra da trovare. Riot li cita come la forma più avanzata del cheat DMA [1].

L'unica cosa che cambia per Windows è **lo schermo**: al posto del monitor vede ciò che il fuser racconta.

- **EDID**: la carta d'identità del monitor. Costruttore, modello, numero di prodotto, seriale, settimana e anno, nome, risoluzioni,
  frequenze e tempi. Primo blocco da 128 byte, più le estensioni [2].
- **DDC**: il canale I²C tra scheda video e monitor. Serve a leggere l'EDID e, con DDC/CI, a parlare con il monitor (luminosità,
  capacità, tipo di controllore) [3].

Sono due cose diverse: cambiare l'EDID non vuol dire saper rispondere sul DDC come il monitor dichiarato.

## 2. Che cosa dichiara chi li vende
Dal testo di un venditore («GodLike Fusers Super Series»), portato dall'owner. **Sono frasi pubblicitarie, non prove.**

| Dichiarazione | Che cosa vuol dire per noi |
|---|---|
| Un tasto del telecomando (DEF2) inventa modello e seriale nuovi e unici, senza file EDID | l'identità cambia, ma non c'è un file uguale per tutti da riconoscere |
| Legge l'EDID vero e ne conserva i parametri | **la struttura resta quella del monitor vero**: è il punto debole che usiamo (§3, segnale 1) |
| Emulazione DDC dentro al fuser: risponde lui, non il monitor | la risposta può non essere quella del modello dichiarato (§3, segnale 3) |
| Altri fuser inoltrano il DDC del monitor (pass-through) | la risposta è quella vera: dal DDC non si vede niente |
| Avvio, riconnessione e cambio di schermo sono i momenti delicati | il DDC si rilegge ogni volta che cambiano gli schermi collegati |
| «L'emulazione DDC è una parte del progetto, non la prova di una sicurezza assoluta» | lo dicono anche loro |

## 3. Che cosa controlla iYokai AC
Solo a torneo aperto, solo lettura. Escono modello, nome, impronte e numeri; il seriale solo come SHA-256, che il server rifà in HMAC.
**Tutti segnali per lo staff.** Anche i quattro nuovi insieme restano sotto la soglia di avviso: servono a dare peso ad altri indizi (D164).

| # | Segnale | Peso | Quando scatta |
|---|---|---|---|
| 1 | `monitor_identita_cambiata` | 15 | stesso PC, monitor con la **stessa struttura** di prima, ma modello **e** seriale nuovi, e quello di prima non c'è più |
| 2 | `monitor_nome_diverso_dal_modello` | 10 | almeno 10 persone con quel modello, il 90% ha lo stesso nome e questo ne ha un altro |
| 3 | `monitor_ddc_diverso_dal_modello` | 5 | come sopra, per la risposta DDC/CI (campo `model` delle capacità e tipo di controllore, codice C8h) |
| 4 | `monitor_edid_sostituito` | 3 | Windows usa un EDID cambiato nel registro (`EDID_OVERRIDE`) |
| — | `monitor_edid_non_valido` (c'era già) | 10 | ora controlla la somma di **tutti** i blocchi, non solo del primo |
| — | `identita_monitor_su_altri_pc` (c'era già) | 5 | lo stesso seriale su un altro account: succede con i fuser che escono con un EDID uguale per tutti |

La **struttura** è l'EDID senza costruttore, prodotto, seriale, data, nome, presa HDMI e somme di controllo. Restano tempi, colori,
limiti ed estensioni. Il DDC lo legge il Desktop, perché la sessione 0 non vede gli schermi: comando `SCHERMI`. Una lettura può
durare secondi [4], perciò si fa in un filo a parte, all'inizio, e di nuovo solo se cambiano gli schermi. Mai un comando di scrittura.

## 4. Le misure
Regole provate su 143.283 EDID digitali veri di [linuxhw/EDID](https://github.com/linuxhw/EDID) (CC BY 4.0) [5]. Il codice C li legge tutti
senza errori, con i controlli di memoria accesi.

| Regola | Monitor onesti che ci cascano | Scelta |
|---|---|---|
| estensione con somma sbagliata | 0,08% (109) | tenuta |
| nome fuori dalla maggioranza del 90% (almeno 10 campioni) | 0,24% | tenuta |
| nome fuori dalla maggioranza dell'80% | 0,66% | scartata: soglia alzata a 90% |
| struttura diversa dalla maggioranza dello stesso modello | dal 3% al 5% | **scartata** |
| struttura mai vista per quel modello | 10-11% | **scartata** |
| ingresso DisplayPort ma dati HDMI nelle estensioni | 6,5% dei monitor dal 2015 | **scartata** |
| anno di fabbrica nel futuro | 0,5% dei monitor dal 2015 | **scartata** |
| meno estensioni di quelle dichiarate | 0,5% | **scartata**: spesso è la lettura che è corta |

Fuser simulato: identità inventata su ognuno di quegli EDID. La struttura resta uguale nel 100% dei casi; nell'82,9% c'è anche il seriale
prima e dopo, che il segnale 1 richiede (chi non ce l'ha è quasi sempre lo schermo di un portatile).

Quell'archivio non ha dati DDC: il segnale 3 **non è misurato** e per questo pesa poco. L'archivio potrebbe non raccogliere gli EDID con
il primo blocco rotto: lo 0 trovato lì non prova che non esistano.

## 5. Che cosa non fa scattare niente
Monitor nuovo, stesso modello ricomprato o cambiato in garanzia, due monitor gemelli, un'altra presa dello stesso monitor, un altro PC
della stessa persona, DDC spento dal menu, dock, KVM e adattatori che non fanno passare il DDC, immagine duplicata, modelli economici con
prodotto `0000`. Un valore non letto non è mai una colpa.

## 6. Limiti onesti
- Un fuser che copia tutto e inoltra il DDC **non si vede dal PC**. Vale anche per chi lo usa già dalla prima partita: il segnale 1 ha
  bisogno di aver visto prima il monitor vero.
- Il DDC passa da un programma dell'utente: chi controlla il PC può mentire.
- Nessuna fonte pubblica spiega come gli altri anti-cheat trovano i fuser. Riot dice solo che trova «la maggior parte» dei cheat DMA [1]:
  è una sua dichiarazione.
- Il fuser serve a vedere, ma i dati arrivano dalla scheda DMA: **è quella il punto da fermare** (DMA_COERENZA.md, IOMMU).

Che cosa aiuta di più, fuori dal programma: chiedere IOMMU, Secure Boot e TPM accesi; nelle finali una foto o un video della postazione
con il cavo dal PC al monitor; nel regolamento «cavo diretto tra PC e monitor, niente scatole in mezzo» e un controllo dello staff
quando questi segnali si sommano ad altri.

## 7. Fonti
1. [TechCrunch, 3 maggio 2025: come Riot combatte i cheat](https://techcrunch.com/2025/05/03/how-riot-games-is-fighting-the-war-against-video-game-hackers/)
2. [Wikipedia: Extended Display Identification Data](https://en.wikipedia.org/wiki/Extended_Display_Identification_Data)
3. [ddcutil, pagina del manuale](https://manpages.debian.org/testing/ddcutil/ddcutil.1.en.html)
4. [Microsoft: CapabilitiesRequestAndCapabilitiesReply](https://learn.microsoft.com/en-us/windows/win32/api/lowlevelmonitorconfigurationapi/nf-lowlevelmonitorconfigurationapi-capabilitiesrequestandcapabilitiesreply)
   (molti monitor seguono male lo standard) e [GetVCPFeatureAndVCPFeatureReply](https://learn.microsoft.com/en-us/windows/win32/api/lowlevelmonitorconfigurationapi/nf-lowlevelmonitorconfigurationapi-getvcpfeatureandvcpfeaturereply)
5. [linuxhw/EDID](https://github.com/linuxhw/EDID), copia dell'8 gennaio 2026
