package it.iyokai.app.funzioni

import it.iyokai.app.rete.ClienteApi

data class ServerDelProfilo(val id: String, val nome: String, val staff: Boolean)
data class Profilo(val utente: String, val avvisi: Boolean, val parole: Int, val server: List<ServerDelProfilo>, val ultimoEvento: Long)
data class Dispositivo(val id: Long, val nome: String, val piattaforma: String, val ultimoUso: String?, val scade: String, val questo: Boolean)

class ProfiloApi(private val api: ClienteApi) {
    fun profilo(): Profilo {
        val r = api.riepilogo()
        return Profilo(
            r.testo("utente", 30), r.optBoolean("avvisi"), r.optInt("parole"),
            r.optJSONArray("server").mappa { s -> ServerDelProfilo(s.testo("id", 30), s.testo("nome", 100), s.optBoolean("staff")) },
            r.optLong("ultimo_evento"),
        )
    }

    fun dispositivi(): List<Dispositivo> = api.dispositivi().optJSONArray("dispositivi").mappa { d ->
        Dispositivo(d.optLong("id"), d.testo("nome", 40), d.testo("piattaforma", 10), d.testoOpzionale("ultimo_uso", 40), d.testo("scade", 40), d.optBoolean("questo"))
    }

    fun revoca(id: Long) {
        api.revocaDispositivo(id)
    }
}
