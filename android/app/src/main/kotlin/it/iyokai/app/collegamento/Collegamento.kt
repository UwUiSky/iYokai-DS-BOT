package it.iyokai.app.collegamento

import it.iyokai.app.rete.ClienteApi
import it.iyokai.app.rete.Credenziali
import it.iyokai.app.rete.ErroreServizio
import it.iyokai.app.sicurezza.ArchivioToken

/** Dove si trova il telefono nel collegamento all'account (D155, D179). */
sealed interface StatoCollegamento {
    data object NonCollegato : StatoCollegamento

    /** Il codice si scrive su Discord con `/desktop collega`. `troppi`: il codice è giusto ma ci sono già 2 telefoni. */
    data class InAttesa(val codice: String, val scadeAlMs: Long, val troppi: Boolean = false) : StatoCollegamento

    data class Collegato(val nome: String?) : StatoCollegamento
    data class Fallito(val motivo: Motivo) : StatoCollegamento
}

enum class Motivo { CODICE_SCADUTO, RETE, SERVIZIO, TROPPE_RICHIESTE }

/**
 * Il codice breve da 5 minuti (come il programma per PC). Il token nasce sul telefono e al servizio va solo la sua impronta:
 * si salva nell'archivio cifrato SOLO quando il servizio dice «collegato». Un solo giro alla volta.
 */
class Collegamento(
    private val cliente: ClienteApi,
    private val archivio: ArchivioToken,
    private val nomeDispositivo: String,
    private val oraMs: () -> Long = System::currentTimeMillis,
    private val nuovoToken: () -> String = Credenziali::nuovoToken,
    private val attesaSecondi: Int = 15,
    private val tentativiRete: Int = 3,
) {
    fun collegato(): Boolean = Credenziali.tokenBenFormato(archivio.leggi())

    /** Bloccante: chiamarla fuori dal filo grafico. `mostra` riceve ogni cambio di stato; ritorna lo stato finale. */
    fun collega(mostra: (StatoCollegamento) -> Unit, annullato: () -> Boolean = { false }): StatoCollegamento {
        val token = nuovoToken()
        val giro = try {
            cliente.accoppia(Credenziali.impronta(token), nomeDispositivo)
        } catch (e: ErroreServizio) {
            return fine(mostra, StatoCollegamento.Fallito(motivoDi(e)))
        }
        val scade = oraMs() + giro.scadeTraSecondi * 1000L
        var troppi = false
        mostra(StatoCollegamento.InAttesa(giro.codice, scade, troppi))
        var errori = 0
        while (!annullato()) {
            if (oraMs() >= scade) return fine(mostra, StatoCollegamento.Fallito(Motivo.CODICE_SCADUTO))
            val secondiRimasti = ((scade - oraMs()) / 1000).toInt().coerceAtLeast(1)
            try {
                val esito = cliente.ritira(giro.id, minOf(attesaSecondi, secondiRimasti))
                errori = 0
                if (esito.collegato) {
                    archivio.salva(token)
                    return fine(mostra, StatoCollegamento.Collegato(esito.nome))
                }
                if (esito.troppiDispositivi != troppi) {
                    troppi = esito.troppiDispositivi
                    mostra(StatoCollegamento.InAttesa(giro.codice, scade, troppi))
                }
            } catch (e: ErroreServizio) {
                if (e.codice == "rete_non_raggiungibile" && ++errori < tentativiRete) continue
                return fine(mostra, StatoCollegamento.Fallito(motivoDi(e)))
            }
        }
        return StatoCollegamento.NonCollegato
    }

    /** Toglie questo telefono dall'elenco dei dispositivi (se il servizio risponde) e dimentica il token in ogni caso. */
    fun scollega() {
        try {
            val elenco = cliente.dispositivi().optJSONArray("dispositivi")
            for (i in 0 until (elenco?.length() ?: 0)) {
                val voce = elenco!!.getJSONObject(i)
                if (voce.optBoolean("questo")) cliente.revocaDispositivo(voce.getLong("id"))
            }
        } catch (_: ErroreServizio) {
            // Rete assente o token già revocato: il telefono si dimentica comunque; il resto lo si toglie da Discord.
        } finally {
            archivio.cancella()
        }
    }

    private fun fine(mostra: (StatoCollegamento) -> Unit, stato: StatoCollegamento): StatoCollegamento {
        mostra(stato)
        return stato
    }

    private fun motivoDi(e: ErroreServizio): Motivo = when {
        e.codice == "rete_non_raggiungibile" -> Motivo.RETE
        e.stato == 410 || e.stato == 404 -> Motivo.CODICE_SCADUTO
        e.stato == 429 -> Motivo.TROPPE_RICHIESTE
        else -> Motivo.SERVIZIO
    }
}
