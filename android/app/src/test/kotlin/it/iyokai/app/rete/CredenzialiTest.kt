package it.iyokai.app.rete

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class CredenzialiTest {
    @Test
    fun ilTokenHaIlFormatoDelServizio() {
        val token = Credenziali.nuovoToken()
        assertTrue(token, Credenziali.tokenBenFormato(token))
        assertEquals(47, token.length)
        assertNotEquals(token, Credenziali.nuovoToken())
    }

    @Test
    fun tokenStortiNonVannoBene() {
        for (storto in listOf(null, "", "dsk_corto", "abc_" + "a".repeat(43), "dsk_" + "a".repeat(44), "dsk_" + "a".repeat(42) + "!")) {
            assertFalse("$storto", Credenziali.tokenBenFormato(storto))
        }
    }

    @Test
    fun lImprontaESha256InEsadecimaleMinuscolo() {
        assertEquals("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", Credenziali.impronta("abc"))
        assertTrue(Credenziali.improntaBenFormata(Credenziali.impronta(Credenziali.nuovoToken())))
        assertFalse(Credenziali.improntaBenFormata("ABC"))
    }

    @Test
    fun ilNomeDelTelefonoSiRipulisceComeVuoleIlServizio() {
        assertEquals("Pixel 8 Pro", Credenziali.nomeDispositivo("Pixel 8 Pro"))
        assertEquals("Galaxy S23 Ultra", Credenziali.nomeDispositivo("  Galaxy   S23 *Ultra*! "))
        assertEquals("Telefono Android", Credenziali.nomeDispositivo(null))
        assertEquals("Telefono Android", Credenziali.nomeDispositivo("@#*"))
        assertEquals("x", Credenziali.nomeDispositivo("_._x"))
        assertEquals("Mario s phone", Credenziali.nomeDispositivo("Mario's phone"))
        val lungo = Credenziali.nomeDispositivo("a".repeat(100))
        assertEquals(40, lungo.length)
    }

    @Test
    fun ilNomePulitoPassaLaRegolaDelServizio() {
        val regola = Regex("^[A-Za-z0-9][A-Za-z0-9 ._()\\-]*$")
        for (modello in listOf("Pixel 8", "SM-S918B", "(strano)", "Redmi Note 12 (Pro+)", "   ", "\u0000\u202E evil", "🙂 Phone")) {
            val nome = Credenziali.nomeDispositivo(modello)
            assertTrue(nome, nome.length in 1..40 && regola.matches(nome))
        }
    }
}
