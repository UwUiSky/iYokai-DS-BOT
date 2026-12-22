package it.iyokai.app

import java.io.File
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** W13: protezioni che si vedono solo nei sorgenti e nei file di costruzione. */
class SicurezzaAppTest {
    private fun leggi(percorso: String) = File(percorso).readText()
    private val sorgenti = "src/main/kotlin/it/iyokai/app"

    @Test
    fun leSchermateConUnCodiceNonSiFotografano() {
        assertTrue("FLAG_SECURE" in leggi("$sorgenti/ui/SchermoRiservato.kt"))
        for (schermata in listOf("SchermataCollega", "SchermataTornei")) {
            assertTrue(schermata, "SchermoRiservato()" in leggi("$sorgenti/ui/$schermata.kt"))
        }
    }

    @Test
    fun leNotificheSonoPrivateSulBloccoSchermo() {
        assertTrue("setVisibility(NotificationCompat.VISIBILITY_PRIVATE)" in leggi("$sorgenti/notifiche/Notifiche.kt"))
    }

    @Test
    fun ilWrapperControllaLImprontaDiGradle() {
        val proprieta = leggi("../gradle/wrapper/gradle-wrapper.properties")
        assertTrue(Regex("(?m)^distributionSha256Sum=[0-9a-f]{64}$").containsMatchIn(proprieta))
    }

    @Test
    fun ilNumeroDiVersioneSegueIlNome() {
        val (maggiore, minore, correzione) = BuildConfig.VERSION_NAME.split(".").map { it.toInt() }
        assertEquals(maggiore * 10_000 + minore * 100 + correzione, BuildConfig.VERSION_CODE)
    }
}
