package it.iyokai.app

import android.content.ActivityNotFoundException
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewmodel.compose.viewModel
import it.iyokai.app.collegamento.StatoCollegamento
import it.iyokai.app.funzioni.LinkSicuri
import it.iyokai.app.ui.LocalApriLink
import it.iyokai.app.ui.LocalTokenPerso
import it.iyokai.app.ui.ModelloApp
import it.iyokai.app.ui.Principale
import it.iyokai.app.ui.SchermataCollega

class MainActivity : ComponentActivity() {
    private val servizi get() = (application as IYokaiApplicazione).servizi

    /** Gli indirizzi arrivati dal servizio si aprono solo se `LinkSicuri` li permette (https, siti noti). */
    private fun apriLink(indirizzo: String?) {
        if (!LinkSicuri.apribile(indirizzo, servizi.hostNostro)) return
        try {
            startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(indirizzo)))
        } catch (_: ActivityNotFoundException) {
            // nessun browser: niente da fare
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            TemaIYokai {
                Surface(modifier = Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
                    val modello: ModelloApp = viewModel(factory = object : ViewModelProvider.Factory {
                        @Suppress("UNCHECKED_CAST")
                        override fun <T : ViewModel> create(modelClass: Class<T>): T = ModelloApp(servizi) as T
                    })
                    val stato by modello.collegamento.collectAsState()
                    CompositionLocalProvider(LocalTokenPerso provides modello::tokenPerso, LocalApriLink provides ::apriLink) {
                        if (stato is StatoCollegamento.Collegato) Principale(servizi, modello::scollega)
                        else SchermataCollega(stato, modello::avviaCollegamento, modello::annullaCollegamento)
                    }
                }
            }
        }
    }
}
