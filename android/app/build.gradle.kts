import java.util.Properties

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}

// Chiave di rilascio: solo in `keystore.properties` (fuori dal repository, vedi keystore.properties.esempio).
val chiaveRilascio = Properties().apply {
    val file = rootProject.file("keystore.properties")
    if (file.exists()) file.inputStream().use { load(it) }
}

android {
    namespace = "it.iyokai.app"
    compileSdk = 35

    defaultConfig {
        applicationId = "it.iyokai.app"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0"
        // Indirizzo del servizio: si cambia con -PiyokaiBase=... (prove su un server di sviluppo)
        val base = (project.findProperty("iyokaiBase") as String?) ?: "https://iyokai.it"
        buildConfigField("String", "BASE_SERVIZIO", "\"$base\"")
    }

    signingConfigs {
        if (chiaveRilascio.containsKey("storeFile")) {
            create("rilascio") {
                storeFile = rootProject.file(chiaveRilascio.getProperty("storeFile"))
                storePassword = chiaveRilascio.getProperty("storePassword")
                keyAlias = chiaveRilascio.getProperty("keyAlias")
                keyPassword = chiaveRilascio.getProperty("keyPassword")
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            signingConfigs.findByName("rilascio")?.let { signingConfig = it }
        }
    }

    buildFeatures {
        compose = true
        buildConfig = true
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }

    lint {
        abortOnError = true
        checkReleaseBuilds = false  // il controllo si lancia a mano (`./gradlew :app:lintDebug`): non deve fermare la costruzione dell'APK
    }
    testOptions { unitTests.isReturnDefaultValues = true }
}

dependencies {
    val bom = platform("androidx.compose:compose-bom:2024.10.01")
    implementation(bom)
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.activity:activity-compose:1.9.3")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.8.7")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.foundation:foundation")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.9.0")
    implementation("androidx.work:work-runtime-ktx:2.9.1")

    testImplementation("junit:junit:4.13.2")
    testImplementation("org.json:json:20240303")
    testImplementation("org.jetbrains.kotlinx:kotlinx-coroutines-test:1.9.0")
}
