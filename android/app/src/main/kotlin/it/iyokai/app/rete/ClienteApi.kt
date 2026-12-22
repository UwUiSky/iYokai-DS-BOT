package it.iyokai.app.rete

import java.io.IOException
import java.net.URLEncoder
import org.json.JSONException
import org.json.JSONObject

/** Un errore del servizio (`codice` è la parola che il servizio dà: `token_non_valido`, `clip_limite`…) o della rete. */
class ErroreServizio(val codice: String, val stato: Int = 0, val dati: JSONObject? = null) : Exception(codice) {
    val tokenPerso: Boolean get() = stato == 401
}

class Accoppiamento(val id: String, val codice: String, val scadeTraSecondi: Int)

/** `collegato` solo una volta: il servizio dimentica l'esito dopo averlo dato. */
class EsitoRitiro(val collegato: Boolean, val nome: String?, val troppiDispositivi: Boolean)

/**
 * Il collegamento con l'API di iYokai (la stessa del programma per PC, `core/app/desktop_api.py`) con `piattaforma = android`.
 * Il token va solo nell'intestazione `Authorization`, solo verso `base`, mai in un indirizzo né in un log.
 */
class ClienteApi(
    base: String,
    private val trasporto: Trasporto,
    private val versione: String,
    private val token: () -> String?,
) {
    val base: String = base.trimEnd('/')

    init {
        require(this.base.startsWith("https://") || this.base.startsWith("http://127.0.0.1")) { "base_non_sicura" }
    }

    // ---------------------------------------------------------------- accoppiamento (senza token)
    fun accoppia(impronta: String, nome: String): Accoppiamento {
        val corpo = JSONObject().put("impronta", impronta).put("nome", nome).put("piattaforma", "android")
        val r = chiama("POST", "/api/desktop/accoppia", corpo = corpo, pubblico = true)
        return Accoppiamento(r.getString("id"), r.getString("codice"), r.optInt("scade_tra", 300))
    }

    fun ritira(id: String, attesaSecondi: Int): EsitoRitiro {
        val r = chiama("GET", "/api/desktop/accoppia/" + codifica(id), mapOf("attesa" to attesaSecondi.toString()), pubblico = true, secondi = attesaSecondi + 15)
        return EsitoRitiro(r.optString("stato") == "collegato", r.optString("nome").ifEmpty { null }, r.optString("avviso") == "troppi_dispositivi")
    }

    // ---------------------------------------------------------------- profilo e dispositivi
    fun io(): JSONObject = chiama("GET", "/api/desktop/io")
    fun riepilogo(): JSONObject = chiama("GET", "/api/desktop/riepilogo")
    fun dispositivi(): JSONObject = chiama("GET", "/api/desktop/dispositivi")
    fun revocaDispositivo(numero: Long): JSONObject = chiama("DELETE", "/api/desktop/dispositivi/$numero")

    // ---------------------------------------------------------------- generico (le funzioni in `funzioni/`)
    fun chiama(
        metodo: String, percorso: String, query: Map<String, String?> = emptyMap(), corpo: JSONObject? = null,
        pubblico: Boolean = false, secondi: Int = 20, flusso: CorpoFlusso? = null,
    ): JSONObject {
        val intestazioni = mutableMapOf(
            "Accept" to "application/json", "User-Agent" to "iyokai-android/$versione",
            "X-Iyokai-Piattaforma" to "android", "X-Iyokai-Versione" to versione,
        )
        if (!pubblico) {
            val t = token()
            if (!Credenziali.tokenBenFormato(t)) throw ErroreServizio("non_collegato", 401)
            intestazioni["Authorization"] = "Bearer $t"
        }
        val dati = corpo?.toString()?.toByteArray(Charsets.UTF_8)
        if (dati != null) intestazioni["Content-Type"] = "application/json"
        val coda = query.filterValues { it != null }.entries.joinToString("&") { "${codifica(it.key)}=${codifica(it.value!!)}" }
        val url = base + percorso + if (coda.isEmpty()) "" else "?$coda"
        val risposta = try {
            trasporto.esegui(Richiesta(metodo, url, intestazioni, dati, flusso, secondi))
        } catch (_: IOException) {
            throw ErroreServizio("rete_non_raggiungibile")
        }
        val testo = risposta.corpo.toString(Charsets.UTF_8)
        val json = try {
            if (testo.isBlank()) JSONObject() else JSONObject(testo)
        } catch (_: JSONException) {
            if (risposta.stato in 200..299) throw ErroreServizio("risposta_non_valida", risposta.stato)
            JSONObject()
        }
        if (risposta.stato !in 200..299) {
            val codice = json.optString("errore").ifEmpty { json.optString("esito") }.ifEmpty { "http_${risposta.stato}" }
            throw ErroreServizio(codice.take(80), risposta.stato, json)
        }
        return json
    }

    private fun codifica(testo: String): String = URLEncoder.encode(testo, "UTF-8")
}
