package it.iyokai.app.rete

import java.io.ByteArrayOutputStream
import java.io.InputStream
import java.net.InetAddress
import java.net.ServerSocket
import kotlin.concurrent.thread

class RichiestaProva(val metodo: String, val percorso: String, val intestazioni: Map<String, String>, val corpo: ByteArray)
class RispostaProva(val stato: Int, val corpo: ByteArray = ByteArray(0), val intestazioni: Map<String, String> = emptyMap())

/** Un piccolo servizio HTTP su 127.0.0.1 (una richiesta per connessione) per provare il trasporto vero, senza librerie. */
class ServidorProva(private val risponde: (RichiestaProva) -> RispostaProva) : AutoCloseable {
    private val socket = ServerSocket(0, 5, InetAddress.getByName("127.0.0.1"))
    private val filo = thread(isDaemon = true) { ascolta() }
    val ricevute = java.util.Collections.synchronizedList(mutableListOf<RichiestaProva>())
    val base get() = "http://127.0.0.1:${socket.localPort}"

    private fun ascolta() {
        while (!socket.isClosed) {
            val connessione = try { socket.accept() } catch (_: Exception) { return }
            connessione.use { c ->
                val dentro = c.getInputStream()
                val riga = leggiRiga(dentro).split(" ")
                val testate = mutableMapOf<String, String>()
                while (true) {
                    val h = leggiRiga(dentro)
                    if (h.isEmpty()) break
                    testate[h.substringBefore(":").trim().lowercase()] = h.substringAfter(":").trim()
                }
                val lunghezza = testate["content-length"]?.toInt() ?: 0
                val corpo = dentro.readNBytes(lunghezza)
                val richiesta = RichiestaProva(riga[0], riga[1], testate, corpo)
                ricevute += richiesta
                val r = risponde(richiesta)
                val fuori = c.getOutputStream()
                val testa = StringBuilder("HTTP/1.1 ${r.stato} X\r\nContent-Length: ${r.corpo.size}\r\nConnection: close\r\n")
                r.intestazioni.forEach { (k, v) -> testa.append("$k: $v\r\n") }
                fuori.write((testa.toString() + "\r\n").toByteArray())
                fuori.write(r.corpo)
                fuori.flush()
            }
        }
    }

    private fun leggiRiga(dentro: InputStream): String {
        val b = ByteArrayOutputStream()
        while (true) {
            val x = dentro.read()
            if (x < 0 || x == '\n'.code) break
            if (x != '\r'.code) b.write(x)
        }
        return b.toString(Charsets.ISO_8859_1)
    }

    override fun close() {
        socket.close()
        filo.interrupt()
    }
}
