package it.iyokai.app.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import it.iyokai.app.R
import it.iyokai.app.funzioni.ProfiloApi
import it.iyokai.app.rete.ErroreServizio

/** Chi sono, in quali server, quali dispositivi (con revoca) e come scollegare questo telefono. */
@Composable
fun SchermataProfilo(api: ProfiloApi, scollega: () -> Unit) {
    val lavoro = rememberLavoro()
    val profilo = rememberCaricamento(Unit) { api.profilo() }
    val dispositivi = rememberCaricamento(Unit) { api.dispositivi() }
    var errore by remember { mutableStateOf<ErroreServizio?>(null) }
    Column(Modifier.padding(horizontal = 16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text(stringResource(R.string.profilo_titolo), style = MaterialTheme.typography.headlineSmall, modifier = Modifier.padding(top = 16.dp))
        errore?.let { ErroreVista(it) }
        profilo.Vista { p ->
            Text(stringResource(R.string.profilo_avvisi, stringResource(if (p.avvisi) R.string.si else R.string.no), p.parole), color = MaterialTheme.colorScheme.onSurfaceVariant)
            Text(stringResource(R.string.profilo_server, p.server.joinToString(", ") { it.nome }.ifEmpty { "-" }))
        }
        Text(stringResource(R.string.profilo_dispositivi), style = MaterialTheme.typography.titleMedium)
        dispositivi.Vista { elenco ->
            LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.weight(1f, fill = false)) {
                items(elenco, key = { it.id }) { d ->
                    Card(Modifier.fillMaxWidth()) {
                        Row(Modifier.padding(12.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            Column(Modifier.weight(1f)) {
                                Text(d.nome + if (d.questo) " " + stringResource(R.string.profilo_questo) else "", style = MaterialTheme.typography.titleSmall)
                                Text("${d.piattaforma} · ${d.ultimoUso?.take(10) ?: "-"}", color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.bodySmall)
                            }
                            if (!d.questo) OutlinedButton(onClick = { lavoro.avvia({ api.revoca(d.id) }) { _, e -> errore = e; dispositivi.ricarica() } }) { Text(stringResource(R.string.profilo_togli)) }
                        }
                    }
                }
            }
        }
        Button(onClick = scollega, modifier = Modifier.fillMaxWidth()) { Text(stringResource(R.string.scollega)) }
    }
}
