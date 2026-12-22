package it.iyokai.app.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import it.iyokai.app.R
import it.iyokai.app.rete.ErroreServizio
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

sealed interface Caricato<out T> {
    data object InCorso : Caricato<Nothing>
    data class Pronto<T>(val dati: T) : Caricato<T>
    data class Errore(val errore: ErroreServizio) : Caricato<Nothing>
}

/** Chiamata quando il servizio dice «token non valido»: si torna al codice breve. */
val LocalTokenPerso = staticCompositionLocalOf<() -> Unit> { {} }

/** Apre un indirizzo nel browser, solo se `LinkSicuri` lo permette. */
val LocalApriLink = staticCompositionLocalOf<(String?) -> Unit> { {} }

class Caricamento<T>(val stato: Caricato<T>, val ricarica: () -> Unit)

/** Carica `lavoro` fuori dal filo grafico; si rifà quando cambia `chiave` o si chiama `ricarica`. */
@Composable
fun <T> rememberCaricamento(chiave: Any?, lavoro: () -> T): Caricamento<T> {
    var giro by remember { mutableIntStateOf(0) }
    var stato by remember { mutableStateOf<Caricato<T>>(Caricato.InCorso) }
    LaunchedEffect(giro, chiave) {
        stato = Caricato.InCorso
        stato = withContext(Dispatchers.IO) {
            try {
                Caricato.Pronto(lavoro())
            } catch (e: ErroreServizio) {
                Caricato.Errore(e)
            }
        }
    }
    return Caricamento(stato) { giro++ }
}

@Composable
fun <T> Caricamento<T>.Vista(contenuto: @Composable (T) -> Unit) {
    when (val s = stato) {
        is Caricato.InCorso -> Box(Modifier.fillMaxWidth().padding(24.dp), Alignment.Center) { CircularProgressIndicator() }
        is Caricato.Errore -> ErroreVista(s.errore, ricarica)
        is Caricato.Pronto -> contenuto(s.dati)
    }
}

@Composable
fun ErroreVista(errore: ErroreServizio, riprova: (() -> Unit)? = null) {
    val tokenPerso = LocalTokenPerso.current
    LaunchedEffect(errore) { if (errore.tokenPerso) tokenPerso() }
    Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text(stringResource(testoErrore(errore)), color = MaterialTheme.colorScheme.error)
        if (riprova != null) Button(onClick = riprova) { Text(stringResource(R.string.riprova)) }
    }
}

fun testoErrore(e: ErroreServizio): Int = when {
    e.codice == "rete_non_raggiungibile" -> R.string.errore_rete
    e.stato == 429 -> R.string.errore_troppe_richieste
    e.stato == 426 -> R.string.errore_aggiorna
    e.codice == "solo_windows" -> R.string.errore_solo_windows
    e.codice == "clip_spenta" -> R.string.errore_clip_spenta
    e.codice == "clip_limite" || e.codice == "caricamento_in_corso" -> R.string.errore_clip_limite
    e.codice == "clip_troppo_grande" -> R.string.errore_clip_grande
    e.codice == "permesso_negato" -> R.string.errore_permesso
    e.codice == "preferiti_pieni" -> R.string.errore_preferiti_pieni
    e.stato == 404 -> R.string.errore_non_trovato
    e.stato == 409 -> R.string.errore_conflitto
    else -> R.string.errore_servizio
}

/** Un lavoro di rete lanciato da un bottone: fuori dal filo grafico, l'esito torna sul filo grafico. */
class Lavoro(private val scope: CoroutineScope) {
    fun <T> avvia(lavoro: () -> T, fine: (T?, ErroreServizio?) -> Unit) {
        scope.launch {
            val esito = withContext(Dispatchers.IO) {
                try {
                    Result.success(lavoro())
                } catch (e: ErroreServizio) {
                    Result.failure(e)
                }
            }
            fine(esito.getOrNull(), esito.exceptionOrNull() as? ErroreServizio)
        }
    }
}

@Composable
fun rememberLavoro(): Lavoro {
    val scope = rememberCoroutineScope()
    return remember(scope) { Lavoro(scope) }
}
