package it.iyokai.app.rete

import java.io.IOException
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test

class ClienteApiTest {
    private val token = Credenziali.nuovoToken()

    private fun cliente(servizio: FintoServizio, t: String? = token) = ClienteApi("https://iyokai.test/", servizio, "0.1.0") { t }

    @Test
    fun ognRichiestaDiceDiEssereAndroidEDaLaVersione() {
        val s = FintoServizio { FintoServizio.json(200, """{"utente":"1"}""") }
        cliente(s).io()
        val r = s.richieste.single()
        assertEquals("https://iyokai.test/api/desktop/io", r.url)
        assertEquals("android", r.intestazioni["X-Iyokai-Piattaforma"])
        assertEquals("0.1.0", r.intestazioni["X-Iyokai-Versione"])
        assertEquals("Bearer $token", r.intestazioni["Authorization"])
    }

    @Test
    fun ilTokenNonStaMaiNelIndirizzoNeNelCorpo() {
        val s = FintoServizio { FintoServizio.json(200, "{}") }
        val c = cliente(s)
        c.chiama("GET", "/api/desktop/streamer", mapOf("piattaforma" to "twitch", "q" to "a b&c=d"))
        c.chiama("POST", "/api/desktop/streamer/preferiti", corpo = org.json.JSONObject().put("canale", "x"))
        for (r in s.richieste) {
            assertFalse(r.url.contains(token))
            assertFalse(String(r.corpo ?: ByteArray(0)).contains(token))
        }
        assertTrue(s.richieste[0].url.endsWith("?piattaforma=twitch&q=a+b%26c%3Dd"))
    }

    @Test
    fun l_accoppiamentoNonManda_Authorization_eDichiaraAndroid() {
        val s = FintoServizio { FintoServizio.json(200, """{"id":"abc","codice":"ABC-DEF","scade_tra":300}""") }
        val impronta = Credenziali.impronta(token)
        val giro = cliente(s).accoppia(impronta, "Pixel 8")
        assertEquals(Accoppiamento("abc", "ABC-DEF", 300).codice, giro.codice)
        val r = s.richieste.single()
        assertNull(r.intestazioni["Authorization"])
        val corpo = org.json.JSONObject(String(r.corpo!!))
        assertEquals("android", corpo.getString("piattaforma"))
        assertEquals(impronta, corpo.getString("impronta"))
        assertEquals("Pixel 8", corpo.getString("nome"))
        assertFalse(String(r.corpo!!).contains(token))
    }

    @Test
    fun senzaTokenNonSiChiamaNiente() {
        val s = FintoServizio { FintoServizio.json(200, "{}") }
        try {
            cliente(s, null).io()
            fail()
        } catch (e: ErroreServizio) {
            assertTrue(e.tokenPerso)
        }
        try {
            cliente(s, "dsk_storto").io()
            fail()
        } catch (e: ErroreServizio) {
            assertEquals("non_collegato", e.codice)
        }
        assertTrue(s.richieste.isEmpty())
    }

    @Test
    fun glErroriDelServizioPortanoLaParolaEIlNumero() {
        val s = FintoServizio { FintoServizio.json(403, """{"errore":"solo_windows"}""") }
        try {
            cliente(s).chiama("POST", "/api/ac/verdetto")
            fail()
        } catch (e: ErroreServizio) {
            assertEquals("solo_windows", e.codice)
            assertEquals(403, e.stato)
        }
        val senzaCorpo = FintoServizio { FintoServizio.json(502, "<html>") }
        try {
            cliente(senzaCorpo).io()
            fail()
        } catch (e: ErroreServizio) {
            assertEquals("http_502", e.codice)
        }
    }

    @Test
    fun unaRispostaBuonaMaStortaEUnErrore() {
        val s = FintoServizio { FintoServizio.json(200, "non json") }
        try {
            cliente(s).io()
            fail()
        } catch (e: ErroreServizio) {
            assertEquals("risposta_non_valida", e.codice)
        }
    }

    @Test
    fun laReteCheCadeDiventaUnErroreChiaro() {
        val s = FintoServizio { throw IOException("giù") }
        try {
            cliente(s).io()
            fail()
        } catch (e: ErroreServizio) {
            assertEquals("rete_non_raggiungibile", e.codice)
        }
    }

    @Test
    fun ilRitiroLeggeLavvisoDeiTroppiDispositivi() {
        val s = FintoServizio { FintoServizio.json(200, """{"stato":"in_attesa","avviso":"troppi_dispositivi","piattaforma":"android"}""") }
        val e = cliente(s, null).ritira("id/strano", 15)
        assertFalse(e.collegato)
        assertTrue(e.troppiDispositivi)
        assertTrue(s.richieste.single().url.contains("id%2Fstrano"))
        assertNull(s.richieste.single().intestazioni["Authorization"])
    }

    @Test
    fun soloHttpsOLoopback() {
        for (base in listOf("http://iyokai.it", "ftp://x", "iyokai.it")) {
            try {
                ClienteApi(base, FintoServizio { FintoServizio.json(200, "{}") }, "1") { null }
                fail(base)
            } catch (_: IllegalArgumentException) {
            }
        }
        ClienteApi("http://127.0.0.1:8080", FintoServizio { FintoServizio.json(200, "{}") }, "1") { null }
    }
}
