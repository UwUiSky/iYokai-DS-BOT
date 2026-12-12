package it.iyokai.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewmodel.compose.viewModel
import it.iyokai.app.collegamento.StatoCollegamento
import it.iyokai.app.ui.ModelloApp
import it.iyokai.app.ui.SchermataCollega

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val servizi = (application as IYokaiApplicazione).servizi
        setContent {
            TemaIYokai {
                Surface(modifier = Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
                    val modello: ModelloApp = viewModel(factory = object : ViewModelProvider.Factory {
                        @Suppress("UNCHECKED_CAST")
                        override fun <T : ViewModel> create(modelClass: Class<T>): T = ModelloApp(servizi) as T
                    })
                    val stato by modello.collegamento.collectAsState()
                    if (stato is StatoCollegamento.Collegato) {
                        Column(modifier = Modifier.padding(24.dp), verticalArrangement = Arrangement.Center) {
                            Text(stringResource(R.string.collegato_titolo), style = MaterialTheme.typography.headlineMedium)
                            Spacer(Modifier.height(16.dp))
                            Button(onClick = modello::scollega, modifier = Modifier.fillMaxWidth()) { Text(stringResource(R.string.scollega)) }
                        }
                    } else {
                        SchermataCollega(stato, modello::avviaCollegamento, modello::annullaCollegamento)
                    }
                }
            }
        }
    }
}
