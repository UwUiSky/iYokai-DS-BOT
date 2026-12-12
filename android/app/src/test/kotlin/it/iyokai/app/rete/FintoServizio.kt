package it.iyokai.app.rete

import java.io.IOException

/** Un servizio finto: registra le richieste e risponde con ciò che gli si dà. Per i test senza rete. */
class FintoServizio(private val risponde: (Richiesta) -> Risposta) : Trasporto {
    val richieste = mutableListOf<Richiesta>()

    override fun esegui(richiesta: Richiesta): Risposta {
        richieste += richiesta
        return risponde(richiesta)
    }

    companion object {
        fun json(stato: Int, testo: String) = Risposta(stato, testo.toByteArray(Charsets.UTF_8), emptyMap())
        fun cadutaDiRete(): Nothing = throw IOException("giù")
    }
}
