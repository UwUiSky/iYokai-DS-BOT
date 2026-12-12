package it.iyokai.app.funzioni

import it.iyokai.app.rete.ClienteApi
import it.iyokai.app.rete.Credenziali
import it.iyokai.app.rete.FintoServizio
import it.iyokai.app.rete.Richiesta
import it.iyokai.app.sicurezza.Deposito
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.IOException
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test

class FunzioniTest {
    private val token = Credenziali.nuovoToken()
    private fun api(servizio: FintoServizio) = ClienteApi("https://iyokai.test", servizio, "0.1.0") { token }
    private fun ok(testo: String) = FintoServizio { FintoServizio.json(200, testo) }

    // ---------------------------------------------------------------- link
    @Test
    fun soloLinkHttpsDeiSitiConosciutiSiApronoDalTelefono() {
        val nostro = "iyokai.it"
        for (bene in listOf("https://iyokai.it/hub/guarda/twitch/x", "https://www.twitch.tv/x", "https://kick.com/x", "https://discord.com/channels/1/2/3", "https://pannello.iyokai.it/x")) {
            assertTrue(bene, LinkSicuri.apribile(bene, nostro))
        }
        for (male in listOf(
            null, "", "http://iyokai.it/x", "javascript:alert(1)", "intent://x#Intent;end", "file:///etc/passwd", "https://iyokai.it@evil.com/x",
            "https://evil.com/iyokai.it", "https://eviltwitch.tv/x", "https://iyokai.it:8443/x", "https://user:pw@iyokai.it/", "https://twitch.tv.evil.com/", "no uri",
        )) {
            assertFalse("$male", LinkSicuri.apribile(male, nostro))
        }
        assertEquals("iyokai.it", LinkSicuri.hostDi("https://iyokai.it/"))
    }

    // ---------------------------------------------------------------- hub
    @Test
    fun ilHubLeggeLeDiretteEIPreferiti() {
        val s = FintoServizio { r ->
            if (r.url.contains("preferiti")) FintoServizio.json(200, """{"preferiti":[{"piattaforma":"twitch","canale":"mario","in_diretta":true,"diretta":{"piattaforma":"twitch","canale":"mario","nome":"Mario","titolo":"Ciao","categoria":"Chat","spettatori":12,"link":"https://www.twitch.tv/mario"}},{"piattaforma":"kick","canale":"luigi","in_diretta":false,"diretta":null}]}""")
            else FintoServizio.json(200, """{"piattaforma":"twitch","dirette":[{"piattaforma":"twitch","canale":"a","nome":"A","titolo":"t","categoria":"c","spettatori":3,"link":"https://www.twitch.tv/a"},{"nome":"senza canale"}],"altre":true,"pagina":2,"iyokai":[]}""")
        }
        val hub = HubApi(api(s))
        val pagina = hub.dirette("twitch", pagina = 2)
        assertEquals(1, pagina.dirette.size)
        assertTrue(pagina.altre)
        assertEquals(2, pagina.pagina)
        assertTrue(s.richieste.single().url.endsWith("/api/desktop/streamer?piattaforma=twitch&pagina=2"))
        val p = hub.preferiti()
        assertEquals(listOf("mario", "luigi"), p.map { it.canale })
        assertTrue(p[0].inDiretta && p[0].diretta?.spettatori == 12)
        assertNull(p[1].diretta)
    }

    @Test
    fun ilHubMandaPreferitiERicercheComeVuoleIlServizio() {
        val s = ok("""{"esito":"ok","risultati":[]}""")
        val hub = HubApi(api(s))
        assertEquals("ok", hub.aggiungiPreferito("kick", "luigi"))
        hub.togliPreferito("kick", "luigi")
        hub.cerca("  " + "x".repeat(300))
        assertEquals(listOf("POST", "DELETE", "GET"), s.richieste.map { it.metodo })
        assertEquals("luigi", JSONObject(String(s.richieste[0].corpo!!)).getString("canale"))
        assertTrue(s.richieste[2].url.length < 400)
    }

    @Test
    fun guardaDaLaPaginaNostra() {
        val g = HubApi(api(ok("""{"pagina":"https://iyokai.test/hub/guarda/twitch/mario","apri":"https://www.twitch.tv/mario"}"""))).guarda("twitch", "mario")
        assertEquals("https://iyokai.test/hub/guarda/twitch/mario", g.pagina)
    }

    // ---------------------------------------------------------------- clip
    private fun mp4() = ByteArray(32).also { "ftypisom".toByteArray().copyInto(it, 4) }
    private fun webm() = ByteArray(80).also { byteArrayOf(0x1a, 0x45, 0xdf.toByte(), 0xa3.toByte()).copyInto(it, 0); "webm".toByteArray().copyInto(it, 20) }

    @Test
    fun ilTipoSiDecideDaiPrimiByteNonDalNome() {
        assertEquals("mp4", ClipLogica.tipoDaiByte(mp4()))
        assertEquals("webm", ClipLogica.tipoDaiByte(webm()))
        assertNull(ClipLogica.tipoDaiByte("<html>".toByteArray()))
        assertNull(ClipLogica.tipoDaiByte(ByteArray(0)))
        assertEquals(ClipLogica.Problema.VUOTA, ClipLogica.controlla(0, 100, mp4()))
        assertEquals(ClipLogica.Problema.TROPPO_GRANDE, ClipLogica.controlla(101, 100, mp4()))
        assertEquals(ClipLogica.Problema.FORMATO, ClipLogica.controlla(50, 100, "MZ".toByteArray()))
        assertNull(ClipLogica.controlla(50, 100, mp4()))
    }

    @Test
    fun ilTitoloSiRipulisce() {
        assertEquals("Il mio ace", ClipLogica.pulisciTitolo("  Il\u0000  mio\n ace "))
        assertEquals(100, ClipLogica.pulisciTitolo("a".repeat(300)).length)
        assertEquals("partita finale", ClipLogica.titoloDaNomeFile("partita finale.mp4"))
        assertEquals("", ClipLogica.titoloDaNomeFile(null))
    }

    @Test
    fun ilCorpoMultipartHaCampiFileELunghezzaGiusta() {
        val file = ByteArray(200_000) { (it % 251).toByte() }.also { mp4().copyInto(it) }
        val progressi = mutableListOf<Long>()
        val corpo = CorpoMultipart.clip("Titolo", "Gioco", 4000, "mp4", file.size.toLong(), { ByteArrayInputStream(file) }, { fatti, _ -> progressi += fatti })
        val fuori = ByteArrayOutputStream()
        corpo.scrivi(fuori)
        assertEquals(corpo.lunghezza, fuori.size().toLong())
        val testo = fuori.toString(Charsets.ISO_8859_1)
        assertTrue(corpo.tipo.startsWith("multipart/form-data; boundary=iyokai"))
        for (atteso in listOf("name=\"titolo\"\r\n\r\nTitolo", "name=\"gioco\"\r\n\r\nGioco", "name=\"durata\"\r\n\r\n3600", "name=\"clip\"; filename=\"clip.mp4\"\r\nContent-Type: video/mp4")) {
            assertTrue(atteso, testo.contains(atteso))
        }
        assertTrue(testo.endsWith("--\r\n"))
        assertEquals(file.size.toLong(), progressi.last())
    }

    @Test
    fun unFileCheSiAccorciaFermaIlCaricamento() {
        val corpo = CorpoMultipart.clip("T", "", 1, "webm", 1000, { ByteArrayInputStream(ByteArray(10)) })
        try {
            corpo.scrivi(ByteArrayOutputStream())
            fail()
        } catch (e: IOException) {
            assertEquals("file_accorciato", e.message)
        }
        try {
            CorpoMultipart.clip("T", "", 1, "exe", 1, { ByteArrayInputStream(ByteArray(1)) })
            fail()
        } catch (_: IllegalArgumentException) {
        }
    }

    @Test
    fun leClipSiLeggonoEsiCaricanoConUnaSolaChiamata() {
        val s = FintoServizio { r ->
            if (r.metodo == "GET") FintoServizio.json(200, """{"clip":[{"codice":"abc2345678","titolo":"Ace","gioco":"X","durata":12,"dimensione":1000,"tipo":"mp4","quando":"2026-12-12T10:00:00","link":null},{"titolo":"senza codice"}],"attiva":true,"massimo":50000000,"limiti":{"al_giorno":10,"tenute":100}}""")
            else FintoServizio.json(201, """{"codice":"zzz2345678","titolo":"Nuova","gioco":"","durata":3,"dimensione":10,"tipo":"mp4","quando":"x","link":"https://iyokai.test/clip/zzz2345678"}""")
        }
        val clip = ClipApi(api(s))
        val e = clip.elenco()
        assertEquals(1, e.clip.size)
        assertTrue(e.attiva)
        assertEquals(50_000_000L, e.massimo)
        assertEquals(10, e.alGiorno)
        val nuova = clip.carica(CorpoMultipart.clip("Nuova", "", 3, "mp4", 10, { ByteArrayInputStream(mp4().copyOf(10)) }))
        assertEquals("zzz2345678", nuova.codice)
        val r: Richiesta = s.richieste.last()
        assertEquals("POST", r.metodo)
        assertTrue(r.flusso != null && r.corpo == null)
        assertEquals("Bearer $token", r.intestazioni["Authorization"])
        assertFalse(r.intestazioni.containsKey("Content-Type"))  // lo imposta il trasporto dal corpo a flusso
    }

    @Test
    fun condividereERimuovereUsanoIlCodiceNelPercorso() {
        val s = ok("""{"esito":"ok"}""")
        val clip = ClipApi(api(s))
        clip.condividi("abc2345678", "5", "7")
        clip.rimuovi("abc2345678")
        assertTrue(s.richieste[0].url.endsWith("/api/desktop/clip/abc2345678/condividi"))
        assertEquals("5", JSONObject(String(s.richieste[0].corpo!!)).getString("server"))
        assertEquals("DELETE", s.richieste[1].metodo)
    }

    // ---------------------------------------------------------------- notifiche
    private class Mappa : Deposito {
        val dati = mutableMapOf<String, String>()
        override fun leggi(chiave: String) = dati[chiave]
        override fun scrivi(chiave: String, valore: String) { dati[chiave] = valore }
        override fun togli(chiave: String) { dati.remove(chiave) }
    }

    private fun eventiJson(vararg id: Int) = """{"eventi":[${id.joinToString(",") { """{"id":$it,"tipo":"menzione","autore":"Mario","canale":"chat","testo":"ciao $it","link":"https://discord.com/channels/1/2/$it","quando":"x"}""" }}]}"""

    @Test
    fun ilPrimoGiroSegnaDoveSiEESenzaMostrareIlPassato() {
        val s = FintoServizio { r -> if (r.url.contains("riepilogo")) FintoServizio.json(200, """{"ultimo_evento":40}""") else FintoServizio.json(200, eventiJson(41, 42)) }
        val registro = RegistroNotifiche(Mappa())
        val controllo = ControlloNotifiche(NotificheApi(api(s)), registro)
        assertTrue(controllo.nuovi().isEmpty())
        assertEquals(40L, registro.ultimo())
        val nuovi = controllo.nuovi()
        assertEquals(listOf(41L, 42L), nuovi.map { it.id })
        assertEquals(42L, registro.ultimo())
        assertTrue(s.richieste.last().url.contains("dopo=40"))
    }

    @Test
    fun ilPrimoGiroConZeroEventiNonPerdeIlPrimoEventoDopo() {
        val s = FintoServizio { r -> if (r.url.contains("riepilogo")) FintoServizio.json(200, """{"ultimo_evento":0}""") else FintoServizio.json(200, eventiJson(1)) }
        val controllo = ControlloNotifiche(NotificheApi(api(s)), RegistroNotifiche(Mappa()))
        controllo.nuovi()
        assertEquals(listOf(1L), controllo.nuovi().map { it.id })
    }

    @Test
    fun unaRafficaMostraSoloGliUltimiMaSiSegnaTutta() {
        val registro = RegistroNotifiche(Mappa()).also { it.salvaUltimo(10) }
        val s = ok(eventiJson(11, 12, 13, 14, 15, 16, 17, 18))
        val nuovi = ControlloNotifiche(NotificheApi(api(s)), registro, massimoPerGiro = 3).nuovi()
        assertEquals(listOf(16L, 17L, 18L), nuovi.map { it.id })
        assertEquals(18L, registro.ultimo())
    }

    @Test
    fun senzaNovitaNonSiCambiaNiente() {
        val registro = RegistroNotifiche(Mappa()).also { it.salvaUltimo(10) }
        assertTrue(ControlloNotifiche(NotificheApi(api(ok("""{"eventi":[]}"""))), registro).nuovi().isEmpty())
        assertEquals(10L, registro.ultimo())
    }

    @Test
    fun ilTestoDellaNotificaSiTroncaESenzaCaratteriDiControllo() {
        val e = Evento(1, "menzione", "A".repeat(100), "chat", "ciao\u0007 " + "x".repeat(300), null, "x")
        assertEquals(60, TestoNotifica.titolo(e).length)
        assertEquals(140, TestoNotifica.corpo(e).length)
        assertFalse(TestoNotifica.corpo(e).contains('\u0007'))
        assertEquals("iYokai · #chat", TestoNotifica.titolo(e.copy(autore = "")))
    }

    @Test
    fun leNotificheSiAccendonoEsiSpengono() {
        val registro = RegistroNotifiche(Mappa())
        assertFalse(registro.accese())
        registro.imposta(true)
        assertTrue(registro.accese())
        registro.imposta(false)
        assertFalse(registro.accese())
    }

    // ---------------------------------------------------------------- tornei e profilo
    private val tornei = """{"tornei":[{"id":7,"nome":"Coppa","gioco":"Gioco","regole":"Regole","consenso":{"tornei":{"stato":"valido","scade_il":"2026-12-13T00:00:00"},"anticheat":{"stato":"da_dare","scade_il":null}},"match_attivo":null,"dichiarazione":{"versione":"v1","raccolta":["iscrizione","punteggi"],"partner":["Casa Alfa"],"documenti":{"regolamento":"Testo"},"giorni":30},"microfono":"facoltativo","revisione_giorni":3},{"id":8,"nome":"Altra","gioco":"G","regole":"","consenso":{"tornei":{"stato":"da_dare","scade_il":null}},"match_attivo":99,"dichiarazione":{"versione":"v2","raccolta":[],"partner":[],"documenti":{},"giorni":30}}]}"""

    @Test
    fun iTorneiMostranoSoloIlConsensoDelModuloTornei() {
        val elenco = TorneiApi(api(ok(tornei))).elenco()
        assertEquals(2, elenco.size)
        assertTrue(elenco[0].consensoValido)
        assertEquals("2026-12-13T00:00:00", elenco[0].consensoScade)
        assertNull(elenco[0].matchAttivo)
        assertEquals(listOf("iscrizione", "punteggi"), elenco[0].dichiarazione.raccolta)
        assertEquals(mapOf("regolamento" to "Testo"), elenco[0].dichiarazione.documenti)
        assertFalse(elenco[1].consensoValido)
        assertEquals(99L, elenco[1].matchAttivo)
    }

    @Test
    fun ilConsensoDelTelefonoChiedeSempreIlModuloTornei() {
        val s = ok("""{"cosa":"raccolta","scade_il":"x","revocato":true,"torneo":{"nome":"Coppa"}}""")
        val t = TorneiApi(api(s))
        t.accettaConsenso(7, "v1")
        t.revocaConsenso(7)
        assertEquals("Coppa", t.entraConCodice("  ABC-123 "))
        val corpo = JSONObject(String(s.richieste[0].corpo!!))
        assertEquals("tornei", corpo.getString("modulo"))
        assertEquals("v1", corpo.getString("versione"))
        assertFalse(corpo.getBoolean("invio_partner"))
        assertTrue(s.richieste[1].url.endsWith("/api/ac/consenso/7?modulo=tornei"))
        assertEquals("ABC-123", JSONObject(String(s.richieste[2].corpo!!)).getString("codice"))
    }

    @Test
    fun classificaEMatch() {
        val c = TorneiApi(api(ok("""{"torneo":"Coppa","formato":"girone","righe":[{"giocatore":"1","nome":"Mario","giocati":2,"vittorie":1,"pareggi":1,"sconfitte":0,"punti":4,"differenza":3}]}"""))).classifica(7)
        assertEquals("Mario", c.righe.single().nome)
        assertEquals(4, c.righe.single().punti)
        val m = TorneiApi(api(ok("""{"match":5,"nome":"Finale","stato":"in_corso","torneo":{"id":7,"nome":"Coppa"},"previsto_il":null,"avversari":[{"id":"2","nome":"Luigi"}],"microfono":"vietato"}"""))).match(5)
        assertEquals(listOf("Luigi"), m.avversari)
        assertNull(m.previstoIl)
    }

    @Test
    fun ilProfiloEIDispositivi() {
        val s = FintoServizio { r ->
            if (r.url.contains("riepilogo")) FintoServizio.json(200, """{"utente":"10","avvisi":true,"parole":2,"ultimo_evento":9,"server":[{"id":"5","nome":"Casa","staff":true}]}""")
            else FintoServizio.json(200, """{"dispositivi":[{"id":1,"nome":"PC","piattaforma":"windows","ultimo_uso":null,"scade":"x","questo":false},{"id":2,"nome":"Pixel","piattaforma":"android","ultimo_uso":"y","scade":"x","questo":true}]}""")
        }
        val p = ProfiloApi(api(s))
        val profilo = p.profilo()
        assertEquals("Casa", profilo.server.single().nome)
        assertTrue(profilo.avvisi)
        val d = p.dispositivi()
        assertEquals(listOf("windows", "android"), d.map { it.piattaforma })
        assertNull(d[0].ultimoUso)
        assertTrue(d[1].questo)
    }
}
