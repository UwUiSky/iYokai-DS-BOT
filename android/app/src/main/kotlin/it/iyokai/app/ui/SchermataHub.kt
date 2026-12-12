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
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import it.iyokai.app.R
import it.iyokai.app.funzioni.Diretta
import it.iyokai.app.funzioni.HubApi
import it.iyokai.app.funzioni.Preferito
import it.iyokai.app.rete.ErroreServizio

private enum class Modo { DIRETTE, PREFERITI }

private class Risultato(val dirette: List<Diretta>, val iyokai: List<Diretta>, val altre: Boolean)

/** L'hub degli streamer (D158): dirette di Twitch e Kick, ricerca, preferiti. Si guarda sulla pagina del servizio, nel browser. */
@Composable
fun SchermataHub(hub: HubApi) {
    val apri = LocalApriLink.current
    val lavoro = rememberLavoro()
    var modo by rememberSaveable { mutableStateOf(Modo.DIRETTE) }
    var piattaforma by rememberSaveable { mutableStateOf("twitch") }
    var pagina by rememberSaveable { mutableIntStateOf(1) }
    var testo by rememberSaveable { mutableStateOf("") }
    var ricerca by rememberSaveable { mutableStateOf("") }
    var errore by remember { mutableStateOf<ErroreServizio?>(null) }
    val preferiti = rememberCaricamento(modo) { hub.preferiti() }
    val elenco = rememberCaricamento(Triple(piattaforma, pagina, ricerca)) {
        if (ricerca.isNotEmpty()) Risultato(hub.cerca(ricerca), emptyList(), false)
        else hub.dirette(piattaforma, "", pagina).let { Risultato(it.dirette, it.iyokai, it.altre) }
    }

    fun guarda(p: String, c: String) = lavoro.avvia({ hub.guarda(p, c) }) { r, e -> errore = e; r?.let { apri(it.pagina) } }
    fun alternaPreferito(p: String, c: String, eraPreferito: Boolean) = lavoro.avvia(
        { if (eraPreferito) hub.togliPreferito(p, c) else hub.aggiungiPreferito(p, c) }
    ) { _, e -> errore = e; preferiti.ricarica() }

    val seguiti: Set<Pair<String, String>> = (preferiti.stato as? Caricato.Pronto)?.dati?.map { it.piattaforma to it.canale }?.toSet().orEmpty()

    Column(Modifier.padding(horizontal = 16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text(stringResource(R.string.hub_titolo), style = MaterialTheme.typography.headlineSmall, modifier = Modifier.padding(top = 16.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilterChip(modo == Modo.DIRETTE, { modo = Modo.DIRETTE }, { Text(stringResource(R.string.hub_dirette)) })
            FilterChip(modo == Modo.PREFERITI, { modo = Modo.PREFERITI }, { Text(stringResource(R.string.hub_preferiti)) })
        }
        errore?.let { ErroreVista(it) }
        if (modo == Modo.PREFERITI) {
            preferiti.Vista { lista ->
                if (lista.isEmpty()) Text(stringResource(R.string.hub_nessun_preferito), color = MaterialTheme.colorScheme.onSurfaceVariant)
                LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) { items(lista, key = { it.piattaforma + "/" + it.canale }) { p -> RigaPreferito(p, { guarda(p.piattaforma, p.canale) }, { alternaPreferito(p.piattaforma, p.canale, true) }) } }
            }
        } else {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                FilterChip(piattaforma == "twitch", { piattaforma = "twitch"; pagina = 1; ricerca = "" }, { Text("Twitch") })
                FilterChip(piattaforma == "kick", { piattaforma = "kick"; pagina = 1; ricerca = "" }, { Text("Kick") })
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(testo, { testo = it.take(100) }, label = { Text(stringResource(R.string.hub_cerca)) }, singleLine = true, modifier = Modifier.weight(1f))
                Button(onClick = { ricerca = testo.trim() }, enabled = testo.trim().length >= 2) { Text(stringResource(R.string.hub_cerca_vai)) }
            }
            elenco.Vista { r ->
                LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (r.iyokai.isNotEmpty()) {
                        item { Text(stringResource(R.string.hub_iyokai), style = MaterialTheme.typography.titleMedium) }
                        items(r.iyokai, key = { "i" + it.piattaforma + it.canale }) { d -> RigaDiretta(d, (d.piattaforma to d.canale) in seguiti, { guarda(d.piattaforma, d.canale) }, { alternaPreferito(d.piattaforma, d.canale, (d.piattaforma to d.canale) in seguiti) }) }
                    }
                    items(r.dirette, key = { it.piattaforma + it.canale }) { d -> RigaDiretta(d, (d.piattaforma to d.canale) in seguiti, { guarda(d.piattaforma, d.canale) }, { alternaPreferito(d.piattaforma, d.canale, (d.piattaforma to d.canale) in seguiti) }) }
                    if (r.dirette.isEmpty() && r.iyokai.isEmpty()) item { Text(stringResource(R.string.hub_vuoto), color = MaterialTheme.colorScheme.onSurfaceVariant) }
                    if (r.altre && ricerca.isEmpty()) item { OutlinedButton(onClick = { pagina++ }, modifier = Modifier.fillMaxWidth()) { Text(stringResource(R.string.hub_altre)) } }
                }
            }
        }
    }
}

@Composable
private fun RigaDiretta(d: Diretta, preferito: Boolean, guarda: () -> Unit, alterna: () -> Unit) {
    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Text(d.nome, style = MaterialTheme.typography.titleMedium)
            if (d.titolo.isNotEmpty()) Text(d.titolo, maxLines = 2)
            Text(stringResource(R.string.hub_spettatori, d.categoria.ifEmpty { "-" }, d.spettatori), color = MaterialTheme.colorScheme.onSurfaceVariant)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = guarda) { Text(stringResource(R.string.hub_guarda)) }
                OutlinedButton(onClick = alterna) { Text(stringResource(if (preferito) R.string.hub_togli_preferito else R.string.hub_aggiungi_preferito)) }
            }
        }
    }
}

@Composable
private fun RigaPreferito(p: Preferito, guarda: () -> Unit, togli: () -> Unit) {
    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Text("${p.canale} (${p.piattaforma})", style = MaterialTheme.typography.titleMedium)
            Text(stringResource(if (p.inDiretta) R.string.hub_in_diretta else R.string.hub_offline), color = MaterialTheme.colorScheme.onSurfaceVariant)
            p.diretta?.let { if (it.titolo.isNotEmpty()) Text(it.titolo, maxLines = 2) }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                if (p.inDiretta) Button(onClick = guarda) { Text(stringResource(R.string.hub_guarda)) }
                OutlinedButton(onClick = togli) { Text(stringResource(R.string.hub_togli_preferito)) }
            }
        }
    }
}
