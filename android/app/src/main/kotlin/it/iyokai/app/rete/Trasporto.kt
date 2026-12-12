package it.iyokai.app.rete

import java.io.ByteArrayOutputStream
import java.io.IOException
import java.io.InputStream
import java.io.OutputStream
import java.net.HttpURLConnection
import java.net.URL

/** Un corpo grande (una clip) scritto a pezzi nella connessione: mai tutto in memoria. */
class CorpoFlusso(val tipo: String, val lunghezza: Long, val scrivi: (OutputStream) -> Unit)

class Richiesta(
    val metodo: String,
    val url: String,
    val intestazioni: Map<String, String> = emptyMap(),
    val corpo: ByteArray? = null,
    val flusso: CorpoFlusso? = null,
    val secondi: Int = 20,
)

class Risposta(val stato: Int, val corpo: ByteArray, val intestazioni: Map<String, String>)

/** Chi parla davvero in rete. Nei test se ne mette uno finto. */
fun interface Trasporto {
    @Throws(IOException::class)
    fun esegui(richiesta: Richiesta): Risposta
}

/**
 * HTTPS soltanto (HTTP solo se `consentiHttp`, per le prove su 127.0.0.1), nessun redirect (il token non deve seguire
 * un'indirizzo che non abbiamo scelto), tetto sulla risposta e tempi massimi.
 */
class TrasportoHttp(private val consentiHttp: Boolean = false, private val massimoRisposta: Int = MAX_RISPOSTA) : Trasporto {
    override fun esegui(richiesta: Richiesta): Risposta {
        val url = URL(richiesta.url)
        if (url.protocol != "https" && !(consentiHttp && url.protocol == "http")) throw IOException("protocollo_non_ammesso")
        val connessione = url.openConnection() as HttpURLConnection
        try {
            connessione.requestMethod = richiesta.metodo
            connessione.instanceFollowRedirects = false
            connessione.connectTimeout = 10_000
            connessione.readTimeout = richiesta.secondi * 1000
            connessione.useCaches = false
            richiesta.intestazioni.forEach { (k, v) -> connessione.setRequestProperty(k, v) }
            val flusso = richiesta.flusso
            val corpo = richiesta.corpo
            if (flusso != null) {
                connessione.doOutput = true
                connessione.setRequestProperty("Content-Type", flusso.tipo)
                connessione.setFixedLengthStreamingMode(flusso.lunghezza)
                connessione.outputStream.use { flusso.scrivi(it) }
            } else if (corpo != null) {
                connessione.doOutput = true
                connessione.setFixedLengthStreamingMode(corpo.size)
                connessione.outputStream.use { it.write(corpo) }
            }
            val stato = connessione.responseCode
            val ricevuto = (if (stato >= 400) connessione.errorStream else connessione.inputStream)?.use { leggiConTetto(it) } ?: ByteArray(0)
            val testate = connessione.headerFields.filterKeys { it != null }.mapKeys { it.key.lowercase() }.mapValues { it.value.firstOrNull().orEmpty() }
            return Risposta(stato, ricevuto, testate)
        } finally {
            connessione.disconnect()
        }
    }

    private fun leggiConTetto(dentro: InputStream): ByteArray {
        val fuori = ByteArrayOutputStream()
        val pezzo = ByteArray(8192)
        while (true) {
            val letti = dentro.read(pezzo)
            if (letti < 0) break
            if (fuori.size() + letti > massimoRisposta) throw IOException("risposta_troppo_grande")
            fuori.write(pezzo, 0, letti)
        }
        return fuori.toByteArray()
    }

    companion object {
        const val MAX_RISPOSTA = 2 * 1024 * 1024
    }
}
