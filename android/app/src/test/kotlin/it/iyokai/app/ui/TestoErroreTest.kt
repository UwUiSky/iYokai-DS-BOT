package it.iyokai.app.ui

import it.iyokai.app.R
import it.iyokai.app.rete.ErroreServizio
import org.junit.Assert.assertEquals
import org.junit.Test

class TestoErroreTest {
    @Test
    fun `una versione troppo vecchia dice di aggiornare`() {
        assertEquals(R.string.errore_aggiorna, testoErrore(ErroreServizio("aggiornamento_richiesto", 426)))
    }
}
