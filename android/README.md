# iYokai per Android

App nativa (Kotlin e Jetpack Compose) che collega il telefono all'account Discord e porta con sé le funzioni di iYokai Desktop che
hanno senso su un telefono: hub degli streamer, clip, avvisi, tornei e profilo. Usa la stessa API del programma per PC
(`core/app/desktop_api.py`) con `piattaforma = android`. **Non c'è l'anti-cheat** (D180): le funzioni solo Windows (iYokai AC, clip dallo
schermo del PC, Rich Presence) il servizio le rifiuta ai token Android con `solo_windows`.
Decisioni: D155, D179, D180, D193. Issue: #183.

## Cosa serve per costruirla

- Java 17 o più nuovo e Gradle (il progetto ha già il suo `./gradlew`, versione 9.9).
- L'SDK di Android **fuori dal repository**, per esempio in `/home/user/android-sdk`: `platforms;android-37.1` e `build-tools;37.0.0`
  (con `sdkmanager`). Dì a Gradle dov'è: `export ANDROID_HOME=/home/user/android-sdk` (oppure un `local.properties` con `sdk.dir=…`,
  che non va nel repository).
- Il primo giro scarica da Google e da Maven Central: se risponde «429», basta rilanciare.

## Comandi

```
cd android
./gradlew :app:testDebugUnitTest          # test unitari (JVM, senza telefono)
./gradlew :app:assembleDebug              # APK di prova in app/build/outputs/apk/debug/
./gradlew :app:assembleRelease            # APK di rilascio (firmato se c'è keystore.properties)
```

Per provare l'app su un servizio di sviluppo: `./gradlew :app:assembleDebug -PiyokaiBase=https://indirizzo-di-prova`.
L'indirizzo deve essere HTTPS (il telefono non parla in chiaro).

## Come funziona il collegamento

1. L'app crea sul telefono un token casuale (`dsk_…`) e manda al servizio **solo la sua impronta** SHA-256 con il nome del telefono.
2. Il servizio dà un codice breve (`ABC-DEF`, vale 5 minuti). La persona scrive su Discord `/desktop collega` con quel codice.
3. L'app aspetta la conferma e **solo allora** salva il token, cifrato con una chiave dell'Android Keystore (AES-256-GCM, la chiave non
   esce dal telefono). Al massimo 2 telefoni a persona (D179); se sono già 2 l'app lo dice e il codice resta valido.
4. Se la persona toglie il telefono da Discord (`/desktop dispositivi`) o il token scade (90 giorni senza uso), l'app torna al codice.

Il token non finisce mai in un indirizzo, in un log o in una copia di sicurezza (`allowBackup` è spento e le regole di estrazione
escludono tutto).

## Rilascio (APK firmato)

La chiave di rilascio **non va mai nel repository** (né il file `.jks`, né le password).

1. Crea la chiave una volta sola, in una cartella fuori dal repository, e conservane una copia al sicuro (senza la stessa chiave gli
   aggiornamenti non si installano sopra la versione vecchia):
   ```
   keytool -genkeypair -v -keystore /percorso/sicuro/iyokai-rilascio.jks -alias iyokai -keyalg RSA -keysize 4096 -validity 10000
   ```
2. Copia `keystore.properties.esempio` in `keystore.properties` (è ignorato da git) e metti il percorso e le password vere.
3. Alza `versione` in `app/build.gradle.kts` (`versionCode` si ricava da lì), poi:
   ```
   ./gradlew :app:testDebugUnitTest :app:assembleRelease
   ```
4. Controlla la firma: `$ANDROID_HOME/build-tools/35.0.0/apksigner verify --print-certs app/build/outputs/apk/release/app-release.apk`.
   Senza `keystore.properties` la costruzione produce un APK **non firmato** (`app-release-unsigned.apk`): non si distribuisce.
5. Calcola l'impronta (`sha256sum`) e pubblica l'APK dal sito insieme a quella. Il Play Store verrà più avanti (D193).

## Cartelle

- `app/src/main/kotlin/it/iyokai/app/rete/` — client dell'API (solo HTTPS, nessun redirect, tetto sulle risposte).
- `…/sicurezza/` — token cifrato (Android Keystore).
- `…/collegamento/` — codice breve e stato del collegamento.
- `…/funzioni/` — hub, clip, avvisi, tornei, profilo (logica senza Android, provata con test JVM).
- `…/ui/`, `…/notifiche/` — schermate Compose e controllo degli avvisi in background (ogni 15 minuti).
- `app/src/main/res/values/` e `values-en/` — testi in italiano e in inglese (un test controlla che le chiavi coincidano).
