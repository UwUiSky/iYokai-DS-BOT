package it.iyokai.app.collegamento

import it.iyokai.app.rete.ClienteApi
import it.iyokai.app.rete.Credenziali
import it.iyokai.app.rete.FintoServizio
import it.iyokai.app.rete.Richiesta
import it.iyokai.app.sicurezza.ArchivioToken
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class CollegamentoTest {
    private class ArchivioInMemoria : ArchivioToken {
        var valore: String? = null
        var salvataggi = 0
        override fun leggi() = valore
        override fun salva(token: String) { valore = token; salvataggi++ }
        override fun cancella() { valore = null }
    }

    private val token = Credenziali.nuovoToken()
    private var ora = 1_000_000L

    private fun collegamento(servizio: FintoServizio, archivio: ArchivioToken) = Collegamento(
        ClienteApi("https://iyokai.test", servizio, "0.1.0") { archivio.leggi() }, archivio, "Pixel 8",
        oraMs = { ora }, nuovoToken = { token }, attesaSecondi = 15,
    )

    private fun accoppia(r: Richiesta) = r.metodo == "POST" && r.url.endsWith("/api/desktop/accoppia")

    @Test
    fun ilTokenSiSalvaSoloQuandoIlServizioDiceCollegato() {
        val archivio = ArchivioInMemoria()
        var giri = 0
        val s = FintoServizio { r ->
            when {
                accoppia(r) -> FintoServizio.json(200, """{"id":"id1","codice":"ABC-DEF","scade_tra":300}""")
                else -> {
                    assertNull("fino al collegamento niente salvato", if (giri < 2) archivio.valore else null)
                    giri++
                    if (giri < 3) FintoServizio.json(200, """{"stato":"in_attesa"}""") else FintoServizio.json(200, """{"stato":"collegato","nome":"Pixel 8"}""")
                }
            }
        }
        val stati = mutableListOf<StatoCollegamento>()
        val fine = collegamento(s, archivio).collega({ stati += it })
        assertEquals(StatoCollegamento.Collegato("Pixel 8"), fine)
        assertEquals(token, archivio.valore)
        assertEquals(1, archivio.salvataggi)
        assertEquals(StatoCollegamento.InAttesa("ABC-DEF", 1_000_000L + 300_000L), stati.first())
        assertEquals(Credenziali.impronta(token), JSONObject(String(s.richieste.first().corpo!!)).getString("impronta"))
        assertTrue(s.richieste.none { it.url.contains(token) })
    }

    @Test
    fun ilCodiceScadutoNonLasciaNiente() {
        val archivio = ArchivioInMemoria()
        val s = FintoServizio { r ->
            if (accoppia(r)) FintoServizio.json(200, """{"id":"id1","codice":"ABC-DEF","scade_tra":300}""")
            else FintoServizio.json(410, """{"errore":"accoppiamento_scaduto"}""")
        }
        val fine = collegamento(s, archivio).collega({})
        assertEquals(StatoCollegamento.Fallito(Motivo.CODICE_SCADUTO), fine)
        assertNull(archivio.valore)
    }

    @Test
    fun passatiICinqueMinutiSiFermaSenzaChiedereAncora() {
        val archivio = ArchivioInMemoria()
        val s = FintoServizio { r ->
            if (accoppia(r)) FintoServizio.json(200, """{"id":"id1","codice":"ABC-DEF","scade_tra":300}""")
            else { ora += 400_000; FintoServizio.json(200, """{"stato":"in_attesa"}""") }
        }
        assertEquals(StatoCollegamento.Fallito(Motivo.CODICE_SCADUTO), collegamento(s, archivio).collega({}))
        assertEquals(2, s.richieste.size)
        assertNull(archivio.valore)
    }

    @Test
    fun conDueTelefoniGiaCollegatiLoDiceEIlCodiceResta() {
        val archivio = ArchivioInMemoria()
        var giri = 0
        val s = FintoServizio { r ->
            when {
                accoppia(r) -> FintoServizio.json(200, """{"id":"id1","codice":"ABC-DEF","scade_tra":300}""")
                ++giri == 1 -> FintoServizio.json(200, """{"stato":"in_attesa","avviso":"troppi_dispositivi","piattaforma":"android"}""")
                else -> FintoServizio.json(200, """{"stato":"collegato","nome":"Pixel 8"}""")
            }
        }
        val stati = mutableListOf<StatoCollegamento>()
        assertEquals(StatoCollegamento.Collegato("Pixel 8"), collegamento(s, archivio).collega({ stati += it }))
        assertTrue(stati.any { it is StatoCollegamento.InAttesa && it.troppi })
    }

    @Test
    fun laReteCheCadeUnaVoltaSiRiprovaTreVolteNo() {
        val archivio = ArchivioInMemoria()
        var chiamate = 0
        val s = FintoServizio { r ->
            if (accoppia(r)) FintoServizio.json(200, """{"id":"id1","codice":"ABC-DEF","scade_tra":300}""")
            else if (++chiamate < 3) FintoServizio.cadutaDiRete() else FintoServizio.json(200, """{"stato":"collegato","nome":"x"}""")
        }
        assertEquals(StatoCollegamento.Collegato("x"), collegamento(s, archivio).collega({}))
        val sempreGiu = FintoServizio { r ->
            if (accoppia(r)) FintoServizio.json(200, """{"id":"id1","codice":"ABC-DEF","scade_tra":300}""") else FintoServizio.cadutaDiRete()
        }
        assertEquals(StatoCollegamento.Fallito(Motivo.RETE), collegamento(sempreGiu, ArchivioInMemoria()).collega({}))
    }

    @Test
    fun troppeRichiesteEServizioSiDistinguono() {
        val s = FintoServizio { FintoServizio.json(429, """{"errore":"troppe_richieste"}""") }
        assertEquals(StatoCollegamento.Fallito(Motivo.TROPPE_RICHIESTE), collegamento(s, ArchivioInMemoria()).collega({}))
        val s2 = FintoServizio { FintoServizio.json(503, """{"errore":"troppi_accoppiamenti"}""") }
        assertEquals(StatoCollegamento.Fallito(Motivo.SERVIZIO), collegamento(s2, ArchivioInMemoria()).collega({}))
    }

    @Test
    fun annullareNonSalvaNiente() {
        val archivio = ArchivioInMemoria()
        val s = FintoServizio { r ->
            if (accoppia(r)) FintoServizio.json(200, """{"id":"id1","codice":"ABC-DEF","scade_tra":300}""") else FintoServizio.json(200, """{"stato":"in_attesa"}""")
        }
        var richieste = 0
        val fine = collegamento(s, archivio).collega({}, annullato = { ++richieste > 2 })
        assertEquals(StatoCollegamento.NonCollegato, fine)
        assertNull(archivio.valore)
    }

    @Test
    fun scollegareTogliQuestoTelefonoEDimenticaIlToken() {
        val archivio = ArchivioInMemoria().also { it.valore = token }
        val s = FintoServizio { r ->
            when {
                r.metodo == "GET" -> FintoServizio.json(200, """{"dispositivi":[{"id":4,"questo":false},{"id":9,"questo":true}]}""")
                else -> FintoServizio.json(200, """{"esito":"ok"}""")
            }
        }
        collegamento(s, archivio).scollega()
        assertEquals(listOf("GET", "DELETE"), s.richieste.map { it.metodo })
        assertTrue(s.richieste[1].url.endsWith("/api/desktop/dispositivi/9"))
        assertNull(archivio.valore)
    }

    @Test
    fun scollegareSenzaReteDimenticaComunqueIlToken() {
        val archivio = ArchivioInMemoria().also { it.valore = token }
        collegamento(FintoServizio { FintoServizio.cadutaDiRete() }, archivio).scollega()
        assertNull(archivio.valore)
        assertFalse(collegamento(FintoServizio { FintoServizio.cadutaDiRete() }, archivio).collegato())
    }
}
