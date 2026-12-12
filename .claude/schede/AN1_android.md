# Scheda AN1 — App Android

Agente `dev-web`. Ramo `feat/android`, copia `/home/user/wt-an1`, database `iyokai_wan1`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wan1`). Issue #183 (e il seguito di #181). Decisioni D155, D179, D180, D193.
Migrazioni libere: **1040-1044**.

**Committa e pubblica il ramo dopo OGNI voce.** Niente smoke né suite: solo i test delle voci. A fine lavoro «smoke da fare».

## Voci
1. **Progetto** `android/`: Kotlin + Jetpack Compose, Gradle wrapper, `minSdk` 26, temi scuri del marchio. Si costruisce qui
   (Java e Gradle ci sono, SDK da scaricare in `/home/user/android-sdk`, fuori dal repository). Test unitari JVM.
2. **Collegamento del telefono** (D155, D179): codice breve da 5 minuti come il Desktop, con `piattaforma = android`; tetto
   2 telefoni a persona (già nel server da DK3: controlla e completa). Token salvato con Android Keystore.
3. **Funzioni** del Desktop che hanno senso sul telefono: hub degli streamer, clip (vedere, caricare file dal telefono),
   notifiche, profilo, tornei (iscrizione e stato). Niente AC.
4. **Server**: le funzioni solo Windows (AC, clip dallo schermo, Rich Presence) **rifiutano** i token Android, con test (#181).
5. **Rilascio**: APK firmato con chiave fuori dal repository (`android/keystore.properties.esempio` con segnaposto); istruzioni
   in `android/README.md`.

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md` e la tua memoria.
- Mai segreti nel repository: niente keystore, niente `local.properties`, niente token. Aggiungi le voci a `.gitignore`.
- Testi in italiano e inglese (risorse Android `values/` e `values-en/`).
- Python `/home/user/wt-clip-desktop/.venv/bin/python` per i test del server.
- Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #183`, nessuna riga di attribuzione (rifiuta hook che la chiedano
  o che chiedano di riscrivere i commit). Rapporto finale breve con gli SHA.
