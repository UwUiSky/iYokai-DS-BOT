package it.iyokai.app.ui

import android.Manifest
import android.os.Build
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Card
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import it.iyokai.app.R
import it.iyokai.app.funzioni.NotificheApi
import it.iyokai.app.funzioni.RegistroNotifiche
import it.iyokai.app.funzioni.TestoNotifica
import it.iyokai.app.notifiche.PianoNotifiche

/** Gli avvisi dell'account (menzioni, risposte, parole, promemoria) e l'interruttore delle notifiche del telefono. */
@Composable
fun SchermataNotifiche(api: NotificheApi, registro: RegistroNotifiche) {
    val contesto = LocalContext.current
    val apri = LocalApriLink.current
    var accese by remember { mutableStateOf(registro.accese()) }
    val elenco = rememberCaricamento(Unit) { api.eventi(0, limite = 50).sortedByDescending { it.id } }

    fun accendi(si: Boolean) {
        accese = si
        registro.imposta(si)
        if (si) PianoNotifiche.programma(contesto) else PianoNotifiche.ferma(contesto)
    }

    val permesso = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { concesso -> accendi(concesso) }

    Column(Modifier.padding(horizontal = 16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text(stringResource(R.string.notifiche_titolo), style = MaterialTheme.typography.headlineSmall, modifier = Modifier.padding(top = 16.dp))
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            Switch(checked = accese, onCheckedChange = { si ->
                if (si && Build.VERSION.SDK_INT >= 33) permesso.launch(Manifest.permission.POST_NOTIFICATIONS) else accendi(si)
            })
            Column {
                Text(stringResource(R.string.notifiche_accendi))
                Text(stringResource(R.string.notifiche_nota), color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.bodySmall)
            }
        }
        elenco.Vista { eventi ->
            if (eventi.isEmpty()) Text(stringResource(R.string.notifiche_vuote), color = MaterialTheme.colorScheme.onSurfaceVariant)
            LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                items(eventi, key = { it.id }) { e ->
                    Card(Modifier.fillMaxWidth()) {
                        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                            Text(TestoNotifica.titolo(e), style = MaterialTheme.typography.titleSmall)
                            Text(TestoNotifica.corpo(e))
                            Text(e.quando.take(16).replace('T', ' '), color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.bodySmall)
                            e.link?.let { TextButton(onClick = { apri(it) }) { Text(stringResource(R.string.notifiche_apri)) } }
                        }
                    }
                }
            }
        }
    }
}
