package it.iyokai.app.funzioni

import it.iyokai.app.rete.ClienteApi
import it.iyokai.app.rete.CorpoFlusso
import java.io.InputStream
import java.io.OutputStream
import java.security.SecureRandom
import org.json.JSONObject

data class Clip(val codice: String, val titolo: String, val gioco: String, val durata: Int, val dimensione: Long, val tipo: String, val quando: String, val link: String?)
data class ElencoClip(val clip: List<Clip>, val attiva: Boolean, val massimo: Long, val alGiorno: Int, val tenute: Int)
data class CanaleDestinazione(val id: String, val nome: String)
data class ServerDestinazione(val id: String, val nome: String, val canali: List<CanaleDestinazione>)

/** Cosa si controlla sul telefono PRIMA di spedire un file (il servizio rifà gli stessi controlli: questo risparmia solo la rete). */
object ClipLogica {
    const val MAX_BYTE_DEFAULT = 100_000_000L
    const val MAX_TITOLO = 100
    const val MAX_GIOCO = 60
    const val MAX_DURATA_S = 3600

    enum class Problema { VUOTA, TROPPO_GRANDE, FORMATO }

    /** `mp4` (campo «ftyp» al byte 4) o `webm` (intestazione EBML), guardando i primi byte: il nome del file non conta. */
    fun tipoDaiByte(testa: ByteArray): String? {
        if (testa.size >= 12 && testa[4] == 'f'.code.toByte() && testa[5] == 't'.code.toByte() && testa[6] == 'y'.code.toByte() && testa[7] == 'p'.code.toByte()) return "mp4"
        if (testa.size >= 4 && testa[0] == 0x1a.toByte() && testa[1] == 0x45.toByte() && testa[2] == 0xdf.toByte() && testa[3] == 0xa3.toByte()) return "webm"
        return null
    }

    fun controlla(dimensione: Long, massimo: Long, testa: ByteArray): Problema? = when {
        dimensione <= 0 -> Problema.VUOTA
        dimensione > massimo -> Problema.TROPPO_GRANDE
        tipoDaiByte(testa) == null -> Problema.FORMATO
        else -> null
    }

    /** Il titolo che si manda: senza caratteri di controllo, spazi ridotti, tagliato. Vuoto = non va (il servizio lo rifiuta). */
    fun pulisciTitolo(testo: String, massimo: Int = MAX_TITOLO): String =
        testo.filter { !it.isISOControl() || it.isWhitespace() }.split(Regex("\\s+")).filter { it.isNotEmpty() }.joinToString(" ").take(massimo).trim()

    /** Il nome del file scelto dalla persona senza estensione, come titolo proposto. */
    fun titoloDaNomeFile(nome: String?): String = pulisciTitolo((nome ?: "").substringBeforeLast('.'))
}

/**
 * Il corpo `multipart/form-data` di una clip, come lo vuole il servizio: campi `titolo`, `gioco`, `durata`, poi il file nel campo
 * `clip`. Il file si copia a pezzi dal telefono: mai tutto in memoria.
 */
object CorpoMultipart {
    private val casuale = SecureRandom()

    fun clip(
        titolo: String, gioco: String, durataS: Int, tipo: String, dimensione: Long, apri: () -> InputStream, avanzamento: (Long, Long) -> Unit = { _, _ -> },
    ): CorpoFlusso {
        require(tipo == "mp4" || tipo == "webm") { "tipo_non_valido" }
        val confine = "iyokai" + ByteArray(16).also { casuale.nextBytes(it) }.joinToString("") { "%02x".format(it) }
        val campi = mapOf("titolo" to titolo.take(ClipLogica.MAX_TITOLO), "gioco" to gioco.take(ClipLogica.MAX_GIOCO), "durata" to durataS.coerceIn(0, ClipLogica.MAX_DURATA_S).toString())
        val testa = (campi.entries.joinToString("") { (k, v) -> "--$confine\r\nContent-Disposition: form-data; name=\"$k\"\r\n\r\n$v\r\n" } +
            "--$confine\r\nContent-Disposition: form-data; name=\"clip\"; filename=\"clip.$tipo\"\r\nContent-Type: video/$tipo\r\n\r\n").toByteArray(Charsets.UTF_8)
        val coda = "\r\n--$confine--\r\n".toByteArray(Charsets.UTF_8)
        return CorpoFlusso("multipart/form-data; boundary=$confine", testa.size + dimensione + coda.size) { fuori ->
            fuori.write(testa)
            copiaEsatta(apri(), fuori, dimensione, avanzamento)
            fuori.write(coda)
        }
    }

    private fun copiaEsatta(dentro: InputStream, fuori: OutputStream, dimensione: Long, avanzamento: (Long, Long) -> Unit) {
        dentro.use {
            val pezzo = ByteArray(64 * 1024)
            var inviati = 0L
            while (inviati < dimensione) {
                val letti = it.read(pezzo, 0, minOf(pezzo.size.toLong(), dimensione - inviati).toInt())
                if (letti < 0) throw java.io.IOException("file_accorciato")  // la lunghezza dichiarata non si può più rispettare
                fuori.write(pezzo, 0, letti)
                inviati += letti
                avanzamento(inviati, dimensione)
            }
        }
    }
}

/** Le clip (D159): vedere, caricare un file dal telefono, mandarle in un canale, toglierle. Con il `codice` come identificatore. */
class ClipApi(private val api: ClienteApi) {
    fun elenco(): ElencoClip {
        val r = api.chiama("GET", "/api/desktop/clip")
        val limiti = r.optJSONObject("limiti")
        return ElencoClip(
            r.optJSONArray("clip").mappa(::clip), r.optBoolean("attiva"), r.optLong("massimo", ClipLogica.MAX_BYTE_DEFAULT),
            limiti?.optInt("al_giorno") ?: 0, limiti?.optInt("tenute") ?: 0,
        )
    }

    fun carica(corpo: CorpoFlusso): Clip =
        clip(api.chiama("POST", "/api/desktop/clip", flusso = corpo, secondi = 600)) ?: throw it.iyokai.app.rete.ErroreServizio("risposta_non_valida")

    fun destinazioni(): List<ServerDestinazione> = api.chiama("GET", "/api/desktop/clip/destinazioni").optJSONArray("server").mappa { s ->
        ServerDestinazione(s.testo("id", 30), s.testo("nome", 100), s.optJSONArray("canali").mappa { c -> CanaleDestinazione(c.testo("id", 30), c.testo("nome", 100)) })
    }

    fun condividi(codice: String, server: String, canale: String) {
        api.chiama("POST", "/api/desktop/clip/${codifica(codice)}/condividi", corpo = JSONObject().put("server", server).put("canale", canale))
    }

    fun rimuovi(codice: String) {
        api.chiama("DELETE", "/api/desktop/clip/${codifica(codice)}")
    }

    private fun codifica(codice: String): String = java.net.URLEncoder.encode(codice, "UTF-8")

    private fun clip(c: JSONObject): Clip? {
        val codice = c.testo("codice", 20)
        if (codice.isEmpty()) return null
        return Clip(codice, c.testo("titolo", 100), c.testo("gioco", 60), c.optInt("durata"), c.optLong("dimensione"), c.testo("tipo", 10), c.testo("quando", 40), c.testoOpzionale("link", 2000))
    }
}
