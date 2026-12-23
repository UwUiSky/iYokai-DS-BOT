# 7. App Android

Si compila su Windows, Linux e macOS. Il telefono parla solo in **https**: serve il [pannello con un indirizzo vero](04-pannello-web.md).

## 7.1 La strada semplice: Android Studio

1. Installa **Android Studio** da <https://developer.android.com/studio>.
2. **Open** → scegli la cartella `android` del repository. Aspetta che finisca di scaricare.
3. **Settings → Languages & Frameworks → Android SDK**: installa la piattaforma **37.1** e, in **SDK Tools**, i **Build-Tools 37.0.0**.
4. Collega il telefono con il cavo e la **modalità sviluppatore** accesa, poi premi ▶.

## 7.2 Da terminale

1. Java 17 o più nuovo: `sudo apt install openjdk-17-jdk` (Arch: `sudo pacman -S jdk17-openjdk`).
2. Scarica i **Command line tools** dal fondo di <https://developer.android.com/studio>, poi:

   ```bash
   export ANDROID_HOME=$HOME/android-sdk
   mkdir -p $ANDROID_HOME/cmdline-tools
   unzip commandlinetools-linux-*.zip -d $ANDROID_HOME/cmdline-tools
   mv $ANDROID_HOME/cmdline-tools/cmdline-tools $ANDROID_HOME/cmdline-tools/latest
   yes | $ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager --licenses
   $ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager "platforms;android-37.1" "build-tools;37.0.0"
   ```

   Tieni questa cartella **fuori** dal repository.
3. Compila:

   ```bash
   cd android
   ./gradlew :app:testDebugUnitTest                                              # prove
   ./gradlew :app:assembleDebug -PiyokaiBase=https://pannello.tuosito.it         # APK di prova
   ```

   Su Windows: `gradlew.bat` al posto di `./gradlew`.

L'APK è in `android/app/build/outputs/apk/debug/`. Senza `-PiyokaiBase` l'app cerca `https://iyokai.it`.

Se scaricando compare «429», aspetta un minuto e rilancia.

## 7.3 L'APK da distribuire

**Una volta sola**, crea la chiave, fuori dal repository:

```bash
keytool -genkeypair -v -keystore ~/chiavi/iyokai-rilascio.jks -alias iyokai -keyalg RSA -keysize 4096 -validity 10000
```

Fanne una copia al sicuro. **Se la perdi, nessuno potrà più aggiornare l'app**: dovrebbe disinstallarla.

Poi:

```bash
cd android
cp keystore.properties.esempio keystore.properties
nano keystore.properties          # percorso e password veri; git lo ignora
```

**Per ogni versione:**

1. Alza `versione` in `android/app/build.gradle.kts`.
2. Compila e controlla la firma:

   ```bash
   ./gradlew :app:testDebugUnitTest :app:assembleRelease -PiyokaiBase=https://pannello.tuosito.it
   $ANDROID_HOME/build-tools/37.0.0/apksigner verify --print-certs app/build/outputs/apk/release/app-release.apk
   sha256sum app/build/outputs/apk/release/app-release.apk
   ```

3. Pubblica sul sito l'APK con la sua impronta.

Se il file si chiama `app-release-unsigned.apk` manca `keystore.properties`: non distribuirlo.

## iPhone

Non serve un'app: il pannello si aggiunge alla schermata Home. Vedi [App e Desktop](../wiki/App-e-Desktop.md).
