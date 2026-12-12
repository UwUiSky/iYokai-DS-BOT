package it.iyokai.app.funzioni

import org.json.JSONArray
import org.json.JSONObject

/** Gli elementi-oggetto di un array, saltando quelli che non lo sono (una voce storta non rompe l'elenco). */
internal fun <T> JSONArray?.mappa(f: (JSONObject) -> T?): List<T> {
    if (this == null) return emptyList()
    return (0 until length()).mapNotNull { i -> optJSONObject(i)?.let(f) }
}

internal fun JSONObject.testo(chiave: String, massimo: Int = 500): String = optString(chiave, "").take(massimo)

internal fun JSONObject.testoOpzionale(chiave: String, massimo: Int = 500): String? =
    if (isNull(chiave) || !has(chiave)) null else optString(chiave, "").take(massimo).ifEmpty { null }
