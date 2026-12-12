package it.iyokai.app.rete

import java.io.IOException
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Before
import org.junit.Test

/** Il trasporto vero contro un servizio vero su 127.0.0.1. */
class TrasportoHttpTest {
    private lateinit var server: ServidorProva

    @Before
    fun avvia() {
        server = ServidorProva { r ->
            when (r.percorso) {
                "/ok" -> RispostaProva(200, """{"ok":true}""".toByteArray())
                "/rimanda" -> RispostaProva(302, intestazioni = mapOf("Location" to "${server.base}/ok"))
                "/grande" -> RispostaProva(200, ByteArray(5000) { 65 })
                "/errore" -> RispostaProva(429, """{"errore":"clip_limite"}""".toByteArray())
                else -> RispostaProva(404)
            }
        }
    }

    @After
    fun ferma() = server.close()

    private fun chiamate(percorso: String) = server.ricevute.count { it.percorso == percorso }

    @Test
    fun parlaConUnServizioVero() {
        val r = TrasportoHttp(consentiHttp = true).esegui(Richiesta("POST", "${server.base}/ok", mapOf("Authorization" to "Bearer x"), "{}".toByteArray()))
        assertEquals(200, r.stato)
        assertEquals("""{"ok":true}""", String(r.corpo))
        assertEquals("Bearer x", server.ricevute.single().intestazioni["authorization"])
        assertEquals("{}", String(server.ricevute.single().corpo))
    }

    @Test
    fun ilCorpoAFlussoArrivaInteroEConLaLunghezzaGiusta() {
        val dati = ByteArray(300_000) { (it % 251).toByte() }
        val flusso = CorpoFlusso("application/octet-stream", dati.size.toLong()) { it.write(dati) }
        TrasportoHttp(consentiHttp = true).esegui(Richiesta("POST", "${server.base}/ok", flusso = flusso))
        val ricevuta = server.ricevute.single()
        assertTrue(dati.contentEquals(ricevuta.corpo))
        assertEquals("300000", ricevuta.intestazioni["content-length"])
        assertEquals("application/octet-stream", ricevuta.intestazioni["content-type"])
    }

    @Test
    fun nonSegueIRedirect() {
        val r = TrasportoHttp(consentiHttp = true).esegui(Richiesta("GET", "${server.base}/rimanda", mapOf("Authorization" to "Bearer x")))
        assertEquals(302, r.stato)
        assertEquals(0, chiamate("/ok"))  // il token non va dove non l'abbiamo mandato noi
    }

    @Test
    fun unaRispostaTroppoGrandeSiFerma() {
        try {
            TrasportoHttp(consentiHttp = true, massimoRisposta = 1000).esegui(Richiesta("GET", "${server.base}/grande"))
            fail()
        } catch (e: IOException) {
            assertEquals("risposta_troppo_grande", e.message)
        }
    }

    @Test
    fun ilCorpoDegliErroriSiLegge() {
        val r = TrasportoHttp(consentiHttp = true).esegui(Richiesta("GET", "${server.base}/errore"))
        assertEquals(429, r.stato)
        assertTrue(String(r.corpo).contains("clip_limite"))
    }

    @Test
    fun senzaConsensoEsplicitoHttpNonPassa() {
        try {
            TrasportoHttp().esegui(Richiesta("GET", "${server.base}/ok"))
            fail()
        } catch (e: IOException) {
            assertEquals("protocollo_non_ammesso", e.message)
        }
        assertEquals(0, server.ricevute.size)
    }
}
