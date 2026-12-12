package it.iyokai.app.funzioni

import it.iyokai.app.rete.ClienteApi
import org.json.JSONObject

data class Diretta(
    val piattaforma: String, val canale: String, val nome: String, val titolo: String, val categoria: String,
    val spettatori: Int, val link: String,
)

data class PaginaHub(val dirette: List<Diretta>, val iyokai: List<Diretta>, val altre: Boolean, val pagina: Int)
data class Categoria(val id: String, val nome: String)
data class Preferito(val piattaforma: String, val canale: String, val inDiretta: Boolean, val diretta: Diretta?)
data class PaginaDaAprire(val pagina: String, val apri: String)

/** L'hub degli streamer (D158): le dirette di Twitch e Kick, i preferiti, la ricerca. Le piattaforme sono `twitch` e `kick`. */
class HubApi(private val api: ClienteApi) {
    fun dirette(piattaforma: String, categoria: String = "", pagina: Int = 1): PaginaHub {
        val r = api.chiama("GET", "/api/desktop/streamer", mapOf("piattaforma" to piattaforma, "categoria" to categoria.ifEmpty { null }, "pagina" to pagina.toString()))
        return PaginaHub(r.optJSONArray("dirette").mappa(::diretta), r.optJSONArray("iyokai").mappa(::diretta), r.optBoolean("altre"), r.optInt("pagina", pagina))
    }

    fun categorie(piattaforma: String): List<Categoria> =
        api.chiama("GET", "/api/desktop/streamer/categorie", mapOf("piattaforma" to piattaforma)).optJSONArray("categorie")
            .mappa { c -> c.testo("id", 30).takeIf { it.isNotEmpty() }?.let { Categoria(it, c.testo("nome", 100)) } }

    fun cerca(testo: String): List<Diretta> =
        api.chiama("GET", "/api/desktop/streamer/cerca", mapOf("q" to testo.trim().take(100))).optJSONArray("risultati").mappa(::diretta)

    fun preferiti(): List<Preferito> =
        api.chiama("GET", "/api/desktop/streamer/preferiti").optJSONArray("preferiti").mappa { p ->
            Preferito(p.testo("piattaforma", 20), p.testo("canale", 60), p.optBoolean("in_diretta"), p.optJSONObject("diretta")?.let(::diretta))
        }

    /** `ok`, `gia`; con 409 `preferiti_pieni` il servizio dice che non ce ne stanno altri. */
    fun aggiungiPreferito(piattaforma: String, canale: String): String =
        api.chiama("POST", "/api/desktop/streamer/preferiti", corpo = JSONObject().put("piattaforma", piattaforma).put("canale", canale)).optString("esito")

    fun togliPreferito(piattaforma: String, canale: String) {
        api.chiama("DELETE", "/api/desktop/streamer/preferiti", corpo = JSONObject().put("piattaforma", piattaforma).put("canale", canale))
    }

    /** La pagina NOSTRA dove si guarda (mai il lettore diretto) e il link al canale sulla piattaforma. */
    fun guarda(piattaforma: String, canale: String): PaginaDaAprire {
        val r = api.chiama("GET", "/api/desktop/streamer/guarda", mapOf("piattaforma" to piattaforma, "canale" to canale))
        return PaginaDaAprire(r.testo("pagina", 2000), r.testo("apri", 2000))
    }

    private fun diretta(d: JSONObject): Diretta? {
        val canale = d.testo("canale", 60)
        if (canale.isEmpty()) return null
        return Diretta(
            d.testo("piattaforma", 20), canale, d.testo("nome", 60).ifEmpty { canale }, d.testo("titolo", 200), d.testo("categoria", 100),
            d.optInt("spettatori"), d.testo("link", 2000),
        )
    }
}
