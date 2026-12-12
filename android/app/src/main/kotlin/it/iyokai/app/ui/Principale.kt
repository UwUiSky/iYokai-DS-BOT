package it.iyokai.app.ui

import androidx.compose.foundation.layout.padding
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import it.iyokai.app.R
import it.iyokai.app.Servizi
import it.iyokai.app.funzioni.ClipApi
import it.iyokai.app.funzioni.HubApi
import it.iyokai.app.funzioni.NotificheApi
import it.iyokai.app.funzioni.ProfiloApi
import it.iyokai.app.funzioni.TorneiApi

/** Le cinque funzioni dell'app a telefono collegato. */
@Composable
fun Principale(servizi: Servizi, scollega: () -> Unit) {
    var scheda by rememberSaveable { mutableIntStateOf(0) }
    val nomi = listOf(R.string.scheda_hub, R.string.scheda_clip, R.string.scheda_notifiche, R.string.scheda_tornei, R.string.scheda_profilo)
    Scaffold(bottomBar = {
        NavigationBar {
            nomi.forEachIndexed { i, nome ->
                NavigationBarItem(selected = scheda == i, onClick = { scheda = i }, icon = {}, label = { Text(stringResource(nome)) }, alwaysShowLabel = true)
            }
        }
    }) { margini ->
        androidx.compose.foundation.layout.Box(Modifier.padding(margini)) {
            when (scheda) {
                0 -> SchermataHub(HubApi(servizi.cliente))
                1 -> SchermataClip(ClipApi(servizi.cliente))
                2 -> SchermataNotifiche(NotificheApi(servizi.cliente), servizi.registroNotifiche)
                3 -> SchermataTornei(TorneiApi(servizi.cliente))
                else -> SchermataProfilo(ProfiloApi(servizi.cliente), scollega)
            }
        }
    }
}
