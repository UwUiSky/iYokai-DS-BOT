package it.iyokai.app.funzioni

import it.iyokai.app.rete.ClienteApi
import it.iyokai.app.sicurezza.Deposito

data class Evento(val id: Long, val tipo: String, val autore: String, val canale: String, val testo: String, val link: String?, val quando: String)

class NotificheApi(private val api: ClienteApi) {
    /** Gli avvisi dopo `dopo` (dal più vecchio). Con `attesaSecondi > 0` il servizio aspetta un avviso nuovo (fino a 20 secondi). */
    fun eventi(dopo: Long, limite: Int = 50, attesaSecondi: Int = 0): List<Evento> =
        api.chiama(
            "GET", "/api/desktop/eventi", mapOf("dopo" to dopo.toString(), "limite" to limite.coerceIn(1, 100).toString(), "attesa" to attesaSecondi.coerceIn(0, 20).toString()),
            secondi = attesaSecondi + 15,
        ).optJSONArray("eventi").mappa { e ->
            Evento(e.optLong("id"), e.testo("tipo", 20), e.testo("autore", 100), e.testo("canale", 100), e.testo("testo", 200), e.testoOpzionale("link", 2000), e.testo("quando", 40))
        }

    /** L'ultimo avviso che esiste (dal riepilogo): serve a non mostrare tutto il passato la prima volta. */
    fun ultimoEvento(): Long = api.riepilogo().optLong("ultimo_evento")
}

/** Cosa mostra una notifica del telefono. Il testo arriva da altre persone: si tronca e si usa come testo semplice, mai come markup. */
object TestoNotifica {
    const val MAX_TITOLO = 60
    const val MAX_CORPO = 140

    fun titolo(e: Evento): String {
        val dove = if (e.canale.isNotEmpty()) "#${e.canale}" else ""
        val chi = e.autore.ifEmpty { "iYokai" }
        return listOf(chi, dove).filter { it.isNotEmpty() }.joinToString(" · ").take(MAX_TITOLO)
    }

    fun corpo(e: Evento): String = e.testo.filter { !it.isISOControl() || it == '\n' }.take(MAX_CORPO)
}

/** Dove il telefono ricorda l'ultimo avviso già visto e se le notifiche sono accese. */
class RegistroNotifiche(private val deposito: Deposito) {
    /** `null` finché non si è mai segnato niente. */
    fun ultimo(): Long? = deposito.leggi(ULTIMO)?.toLongOrNull()
    fun salvaUltimo(id: Long) = deposito.scrivi(ULTIMO, id.toString())
    fun accese(): Boolean = deposito.leggi(ACCESE) == "1"
    fun imposta(accese: Boolean) = if (accese) deposito.scrivi(ACCESE, "1") else deposito.togli(ACCESE)

    /** Telefono scollegato: si dimentica tutto. */
    fun azzera() {
        deposito.togli(ULTIMO)
        deposito.togli(ACCESE)
    }

    private companion object {
        const val ULTIMO = "notifiche_ultimo"
        const val ACCESE = "notifiche_accese"
    }
}

/** Il giro in background: quali avvisi sono nuovi dall'ultima volta. Il primo giro non mostra il passato: segna dove siamo. */
class ControlloNotifiche(private val api: NotificheApi, private val registro: RegistroNotifiche, private val massimoPerGiro: Int = 5) {
    fun nuovi(): List<Evento> {
        val ultimo = registro.ultimo()
        if (ultimo == null) {
            registro.salvaUltimo(api.ultimoEvento())
            return emptyList()
        }
        val eventi = api.eventi(ultimo, limite = 50).sortedBy { it.id }
        if (eventi.isEmpty()) return emptyList()
        registro.salvaUltimo(eventi.last().id)  // anche quelli oltre il tetto contano come visti: niente raffica al giro dopo
        return eventi.takeLast(massimoPerGiro)
    }
}
