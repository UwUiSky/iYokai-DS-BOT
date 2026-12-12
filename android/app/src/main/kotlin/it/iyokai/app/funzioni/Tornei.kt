package it.iyokai.app.funzioni

import it.iyokai.app.rete.ClienteApi
import org.json.JSONObject

data class Dichiarazione(val versione: String, val raccolta: List<String>, val partner: List<String>, val documenti: Map<String, String>, val giorni: Int)
data class Torneo(
    val id: Long, val nome: String, val gioco: String, val regole: String, val consensoValido: Boolean, val consensoScade: String?,
    val matchAttivo: Long?, val microfono: String?, val dichiarazione: Dichiarazione,
)

data class RigaClassifica(val nome: String, val giocati: Int, val vittorie: Int, val pareggi: Int, val sconfitte: Int, val punti: Int, val differenza: Int)
data class Classifica(val torneo: String, val righe: List<RigaClassifica>)
data class DettaglioMatch(val id: Long, val nome: String, val stato: String, val torneo: String, val previstoIl: String?, val avversari: List<String>, val microfono: String?)

/**
 * Tornei sul telefono (D193): elenco e stato, iscrizione con il codice dato al briefing, consenso del SOLO modulo `tornei`
 * (l'anti-cheat e la registrazione sono di Windows: il servizio le rifiuta ai telefoni con `solo_windows`).
 */
class TorneiApi(private val api: ClienteApi) {
    fun elenco(): List<Torneo> = api.chiama("GET", "/api/ac/tornei").optJSONArray("tornei").mappa(::torneo)

    /** Il codice si ripulisce (spazi, maiuscole non toccate: lo normalizza il servizio) e si manda corto. */
    fun entraConCodice(codice: String): String {
        val r = api.chiama("POST", "/api/ac/codice", corpo = JSONObject().put("codice", codice.trim().take(40)))
        return r.optJSONObject("torneo")?.testo("nome", 100).orEmpty()
    }

    fun accettaConsenso(torneo: Long, versione: String) {
        api.chiama("POST", "/api/ac/consenso", corpo = JSONObject().put("torneo", torneo).put("versione", versione).put("invio_partner", false).put("modulo", MODULO))
    }

    fun revocaConsenso(torneo: Long) {
        api.chiama("DELETE", "/api/ac/consenso/$torneo", mapOf("modulo" to MODULO))
    }

    fun classifica(torneo: Long): Classifica {
        val r = api.chiama("GET", "/api/ac/classifica/$torneo")
        return Classifica(r.testo("torneo", 100), r.optJSONArray("righe").mappa { c ->
            RigaClassifica(c.testo("nome", 60).ifEmpty { "?" }, c.optInt("giocati"), c.optInt("vittorie"), c.optInt("pareggi"), c.optInt("sconfitte"), c.optInt("punti"), c.optInt("differenza"))
        })
    }

    fun match(id: Long): DettaglioMatch {
        val r = api.chiama("GET", "/api/ac/match/$id")
        return DettaglioMatch(
            r.optLong("match"), r.testo("nome", 100), r.testo("stato", 30), r.optJSONObject("torneo")?.testo("nome", 100).orEmpty(),
            r.testoOpzionale("previsto_il", 40), r.optJSONArray("avversari").mappa { a -> a.testo("nome", 60) }, r.testoOpzionale("microfono", 30),
        )
    }

    private fun torneo(t: JSONObject): Torneo? {
        if (!t.has("id")) return null
        val consenso = t.optJSONObject("consenso")?.optJSONObject(MODULO)
        val d = t.optJSONObject("dichiarazione") ?: JSONObject()
        val documenti = d.optJSONObject("documenti")
        val mappaDocumenti = documenti?.keys()?.asSequence()?.associateWith { documenti.optString(it).take(4000) }.orEmpty()
        val raccolta = d.optJSONArray("raccolta")
        val partner = d.optJSONArray("partner")
        return Torneo(
            t.optLong("id"), t.testo("nome", 100), t.testo("gioco", 100), t.testo("regole", 4000),
            consenso?.optString("stato") == "valido", consenso?.testoOpzionale("scade_il", 40),
            if (t.isNull("match_attivo")) null else t.optLong("match_attivo"), t.testoOpzionale("microfono", 30),
            Dichiarazione(
                d.testo("versione", 80), (0 until (raccolta?.length() ?: 0)).map { raccolta!!.optString(it) },
                (0 until (partner?.length() ?: 0)).map { partner!!.optString(it).take(60) }, mappaDocumenti, d.optInt("giorni"),
            ),
        )
    }

    companion object {
        const val MODULO = "tornei"
    }
}
