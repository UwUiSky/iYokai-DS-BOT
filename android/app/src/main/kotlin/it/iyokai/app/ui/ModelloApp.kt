package it.iyokai.app.ui

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import it.iyokai.app.Servizi
import it.iyokai.app.collegamento.StatoCollegamento
import java.util.concurrent.atomic.AtomicBoolean
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch

/** Lo stato dell'app: collegata o no, e a che punto è il codice breve. Il lavoro di rete gira fuori dal filo grafico. */
class ModelloApp(private val servizi: Servizi) : ViewModel() {
    private val _collegamento = MutableStateFlow<StatoCollegamento>(
        if (servizi.collegamento.collegato()) StatoCollegamento.Collegato(null) else StatoCollegamento.NonCollegato
    )
    val collegamento: StateFlow<StatoCollegamento> = _collegamento
    private var annullato = AtomicBoolean(false)
    private var inCorso = false

    fun avviaCollegamento() {
        if (inCorso) return
        inCorso = true
        annullato = AtomicBoolean(false)
        val questo = annullato
        viewModelScope.launch(Dispatchers.IO) {
            try {
                servizi.collegamento.collega({ _collegamento.value = it }, { questo.get() })
            } finally {
                inCorso = false
            }
        }
    }

    fun annullaCollegamento() {
        annullato.set(true)
        _collegamento.value = StatoCollegamento.NonCollegato
    }

    /** Il servizio ha detto «token non valido» (revocato da Discord o scaduto): si torna al codice breve. */
    fun tokenPerso() {
        servizi.archivio.cancella()
        servizi.registroNotifiche.azzera()
        _collegamento.value = StatoCollegamento.NonCollegato
    }

    fun scollega() {
        viewModelScope.launch(Dispatchers.IO) {
            servizi.collegamento.scollega()
            servizi.registroNotifiche.azzera()
            _collegamento.value = StatoCollegamento.NonCollegato
        }
    }

    override fun onCleared() = annullato.set(true)
}
