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
import androidx.compose.material3.OutlinedTextField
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
import it.iyokai.app.funzioni.Classifica
import it.iyokai.app.funzioni.DettaglioMatch
import it.iyokai.app.funzioni.Torneo
import it.iyokai.app.funzioni.TorneiApi
import it.iyokai.app.rete.ErroreServizio

/**
 * Tornei (iscrizione e stato). Niente anti-cheat sul telefono (D180): qui solo il codice del torneo, il consenso ai dati dei punteggi
 * (modulo `tornei`), la classifica e il prossimo match. L'anti-cheat e la registrazione restano di iYokai AC su Windows.
 */
@Composable
fun SchermataTornei(api: TorneiApi) {
    SchermoRiservato()
    val lavoro = rememberLavoro()
    val elenco = rememberCaricamento(Unit) { api.elenco() }
    var codice by remember { mutableStateOf("") }
    var errore by remember { mutableStateOf<ErroreServizio?>(null) }
    var entrato by remember { mutableStateOf<String?>(null) }

    Column(Modifier.padding(horizontal = 16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text(stringResource(R.string.tornei_titolo), style = MaterialTheme.typography.headlineSmall, modifier = Modifier.padding(top = 16.dp))
        Text(stringResource(R.string.tornei_nota), color = MaterialTheme.colorScheme.onSurfaceVariant)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedTextField(codice, { codice = it.take(40) }, label = { Text(stringResource(R.string.tornei_codice)) }, singleLine = true, modifier = Modifier.weight(1f))
            Button(enabled = codice.trim().length >= 4, onClick = {
                lavoro.avvia({ api.entraConCodice(codice) }) { nome, e ->
                    errore = e
                    entrato = nome
                    if (e == null) { codice = ""; elenco.ricarica() }
                }
            }) { Text(stringResource(R.string.tornei_entra)) }
        }
        errore?.let { ErroreVista(it) }
        entrato?.let { Text(stringResource(R.string.tornei_entrato, it), color = MaterialTheme.colorScheme.primary) }
        elenco.Vista { tornei ->
            if (tornei.isEmpty()) Text(stringResource(R.string.tornei_vuoti), color = MaterialTheme.colorScheme.onSurfaceVariant)
            LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                items(tornei, key = { it.id }) { t -> CartaTorneo(api, t, lavoro, { errore = it }, elenco.ricarica) }
            }
        }
    }
}

@Composable
private fun CartaTorneo(api: TorneiApi, t: Torneo, lavoro: Lavoro, errore: (ErroreServizio?) -> Unit, ricarica: () -> Unit) {
    var classifica by remember { mutableStateOf<Classifica?>(null) }
    var match by remember { mutableStateOf<DettaglioMatch?>(null) }
    var leggi by remember { mutableStateOf(false) }
    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text(t.nome, style = MaterialTheme.typography.titleMedium)
            Text(t.gioco, color = MaterialTheme.colorScheme.onSurfaceVariant)
            if (t.regole.isNotEmpty()) Text(t.regole, maxLines = 6)
            Text(
                if (t.consensoValido) stringResource(R.string.tornei_consenso_si, (t.consensoScade ?: "").take(16).replace('T', ' ')) else stringResource(R.string.tornei_consenso_no),
                color = if (t.consensoValido) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant,
            )
            if (leggi && !t.consensoValido) {
                Text(stringResource(R.string.tornei_raccolta, t.dichiarazione.raccolta.map { nomeDato(it) }.joinToString(", ")))
                if (t.dichiarazione.partner.isNotEmpty()) Text(stringResource(R.string.tornei_partner, t.dichiarazione.partner.joinToString(", ")))
                t.dichiarazione.documenti.forEach { (nome, testo) -> Text("$nome: ${testo.take(300)}", style = MaterialTheme.typography.bodySmall) }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                if (!t.consensoValido && !leggi) OutlinedButton(onClick = { leggi = true }) { Text(stringResource(R.string.tornei_leggi)) }
                if (!t.consensoValido && leggi) Button(onClick = {
                    lavoro.avvia({ api.accettaConsenso(t.id, t.dichiarazione.versione) }) { _, e -> errore(e); ricarica() }
                }) { Text(stringResource(R.string.tornei_accetta)) }
                if (t.consensoValido) OutlinedButton(onClick = { lavoro.avvia({ api.revocaConsenso(t.id) }) { _, e -> errore(e); ricarica() } }) { Text(stringResource(R.string.tornei_revoca)) }
                OutlinedButton(onClick = { lavoro.avvia({ api.classifica(t.id) }) { c, e -> errore(e); classifica = c } }) { Text(stringResource(R.string.tornei_classifica)) }
            }
            t.matchAttivo?.let { id ->
                OutlinedButton(onClick = { lavoro.avvia({ api.match(id) }) { m, e -> errore(e); match = m } }) { Text(stringResource(R.string.tornei_match)) }
            }
            match?.let { m -> Text(stringResource(R.string.tornei_match_dettaglio, m.nome, m.stato, m.avversari.joinToString(", ").ifEmpty { "-" })) }
            classifica?.righe?.forEachIndexed { i, r ->
                Text("${i + 1}. ${r.nome}  ${r.punti} pt  (${r.vittorie}-${r.pareggi}-${r.sconfitte})", style = MaterialTheme.typography.bodyMedium)
            }
        }
    }
}

@Composable
private fun nomeDato(chiave: String): String = when (chiave) {
    "iscrizione" -> stringResource(R.string.dato_iscrizione)
    "punteggi" -> stringResource(R.string.dato_punteggi)
    "screenshot_punteggio" -> stringResource(R.string.dato_screenshot)
    else -> chiave
}
