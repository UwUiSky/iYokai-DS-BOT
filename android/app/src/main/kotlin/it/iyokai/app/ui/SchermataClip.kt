package it.iyokai.app.ui

import android.net.Uri
import android.provider.OpenableColumns
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import it.iyokai.app.R
import it.iyokai.app.funzioni.Clip
import it.iyokai.app.funzioni.ClipApi
import it.iyokai.app.funzioni.ClipLogica
import it.iyokai.app.funzioni.CorpoMultipart
import it.iyokai.app.funzioni.ElencoClip
import it.iyokai.app.rete.ErroreServizio

private class Scelta(val uri: Uri, val dimensione: Long, val tipo: String, val titolo: String)

/** Le clip (D159): quelle caricate, un file dal telefono (mp4 o webm, fino al limite del servizio), mandarle in un canale. */
@Composable
fun SchermataClip(clipApi: ClipApi) {
    val contesto = LocalContext.current
    val apri = LocalApriLink.current
    val lavoro = rememberLavoro()
    val elenco = rememberCaricamento(Unit) { clipApi.elenco() }
    var errore by remember { mutableStateOf<ErroreServizio?>(null) }
    var problema by remember { mutableStateOf<Int?>(null) }
    var scelta by remember { mutableStateOf<Scelta?>(null) }
    var titolo by remember { mutableStateOf("") }
    var gioco by remember { mutableStateOf("") }
    var avanzamento by remember { mutableFloatStateOf(-1f) }
    var daCondividere by remember { mutableStateOf<Clip?>(null) }
    var daTogliere by remember { mutableStateOf<Clip?>(null) }
    val massimo = ((elenco.stato as? Caricato.Pronto)?.dati?.massimo) ?: ClipLogica.MAX_BYTE_DEFAULT

    val selettore = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri: Uri? ->
        if (uri == null) return@rememberLauncherForActivityResult
        problema = null
        // Si guarda il file: nome e peso dal telefono, tipo dai primi byte (il nome non conta).
        var nome: String? = null
        var peso = -1L
        contesto.contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE), null, null, null)?.use { c ->
            if (c.moveToFirst()) {
                nome = c.getString(0)
                if (!c.isNull(1)) peso = c.getLong(1)
            }
        }
        val testa = ByteArray(80)
        val letti = try { contesto.contentResolver.openInputStream(uri)?.use { it.read(testa).coerceAtLeast(0) } ?: 0 } catch (_: Exception) { 0 }
        val esito = ClipLogica.controlla(peso, massimo, testa.copyOf(letti))
        val tipo = ClipLogica.tipoDaiByte(testa.copyOf(letti))
        if (esito != null || tipo == null) {
            problema = when (esito) {
                ClipLogica.Problema.TROPPO_GRANDE -> R.string.errore_clip_grande
                ClipLogica.Problema.VUOTA -> R.string.clip_vuota
                else -> R.string.clip_formato
            }
        } else {
            titolo = ClipLogica.titoloDaNomeFile(nome)
            gioco = ""
            scelta = Scelta(uri, peso, tipo, titolo)
        }
    }

    fun carica(s: Scelta) {
        avanzamento = 0f
        val corpo = CorpoMultipart.clip(
            ClipLogica.pulisciTitolo(titolo), ClipLogica.pulisciTitolo(gioco, ClipLogica.MAX_GIOCO), 0, s.tipo, s.dimensione,
            { contesto.contentResolver.openInputStream(s.uri) ?: throw java.io.IOException("file_non_aperto") },
            { fatti, totale -> avanzamento = fatti.toFloat() / totale },
        )
        lavoro.avvia({ clipApi.carica(corpo) }) { _, e ->
            avanzamento = -1f
            errore = e
            if (e == null) elenco.ricarica()
        }
    }

    Column(Modifier.padding(horizontal = 16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text(stringResource(R.string.clip_titolo), style = MaterialTheme.typography.headlineSmall, modifier = Modifier.padding(top = 16.dp))
        errore?.let { ErroreVista(it) }
        problema?.let { Text(stringResource(it), color = MaterialTheme.colorScheme.error) }
        if (avanzamento >= 0f) {
            Text(stringResource(R.string.clip_invio))
            LinearProgressIndicator(progress = { avanzamento }, modifier = Modifier.fillMaxWidth())
        } else {
            Button(onClick = { selettore.launch("video/*") }, modifier = Modifier.fillMaxWidth()) { Text(stringResource(R.string.clip_carica)) }
        }
        elenco.Vista { dati: ElencoClip ->
            if (!dati.attiva) Text(stringResource(R.string.errore_clip_spenta), color = MaterialTheme.colorScheme.onSurfaceVariant)
            Text(stringResource(R.string.clip_limiti, dati.alGiorno, dati.tenute, dati.massimo / 1_000_000), color = MaterialTheme.colorScheme.onSurfaceVariant)
            LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                items(dati.clip, key = { it.codice }) { c ->
                    Card(Modifier.fillMaxWidth()) {
                        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                            Text(c.titolo, style = MaterialTheme.typography.titleMedium)
                            Text("${c.gioco.ifEmpty { "-" }} · ${c.durata}s · ${c.dimensione / 1000} kB", color = MaterialTheme.colorScheme.onSurfaceVariant)
                            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                c.link?.let { OutlinedButton(onClick = { apri(it) }) { Text(stringResource(R.string.clip_apri)) } }
                                Button(onClick = { daCondividere = c }) { Text(stringResource(R.string.clip_condividi)) }
                                TextButton(onClick = { daTogliere = c }) { Text(stringResource(R.string.clip_rimuovi)) }
                            }
                        }
                    }
                }
            }
        }
    }

    scelta?.let { s ->
        AlertDialog(
            onDismissRequest = { scelta = null },
            title = { Text(stringResource(R.string.clip_carica)) },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(titolo, { titolo = it.take(ClipLogica.MAX_TITOLO) }, label = { Text(stringResource(R.string.clip_campo_titolo)) }, singleLine = true)
                    OutlinedTextField(gioco, { gioco = it.take(ClipLogica.MAX_GIOCO) }, label = { Text(stringResource(R.string.clip_campo_gioco)) }, singleLine = true)
                }
            },
            confirmButton = { TextButton(enabled = ClipLogica.pulisciTitolo(titolo).isNotEmpty(), onClick = { scelta = null; carica(s) }) { Text(stringResource(R.string.clip_invia)) } },
            dismissButton = { TextButton(onClick = { scelta = null }) { Text(stringResource(R.string.annulla)) } },
        )
    }
    daTogliere?.let { c ->
        AlertDialog(
            onDismissRequest = { daTogliere = null },
            title = { Text(stringResource(R.string.clip_rimuovi)) },
            text = { Text(stringResource(R.string.clip_rimuovi_chiedi, c.titolo)) },
            confirmButton = { TextButton(onClick = { daTogliere = null; lavoro.avvia({ clipApi.rimuovi(c.codice) }) { _, e -> errore = e; elenco.ricarica() } }) { Text(stringResource(R.string.clip_rimuovi)) } },
            dismissButton = { TextButton(onClick = { daTogliere = null }) { Text(stringResource(R.string.annulla)) } },
        )
    }
    daCondividere?.let { c -> DialogoCondividi(clipApi, c, lavoro, { daCondividere = null }) { e -> errore = e } }
}

@Composable
private fun DialogoCondividi(clipApi: ClipApi, clip: Clip, lavoro: Lavoro, chiudi: () -> Unit, esito: (ErroreServizio?) -> Unit) {
    val destinazioni = rememberCaricamento(Unit) { clipApi.destinazioni() }
    AlertDialog(
        onDismissRequest = chiudi,
        title = { Text(stringResource(R.string.clip_condividi_dove)) },
        text = {
            destinazioni.Vista { server ->
                if (server.isEmpty()) Text(stringResource(R.string.clip_nessun_canale))
                LazyColumn(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    server.forEach { s ->
                        item { Text(s.nome, style = MaterialTheme.typography.titleSmall) }
                        items(s.canali, key = { s.id + "/" + it.id }) { canale ->
                            TextButton(onClick = {
                                chiudi()
                                lavoro.avvia({ clipApi.condividi(clip.codice, s.id, canale.id) }) { _, e -> esito(e) }
                            }) { Text("#" + canale.nome) }
                        }
                    }
                }
            }
        },
        confirmButton = {},
        dismissButton = { TextButton(onClick = chiudi) { Text(stringResource(R.string.annulla)) } },
    )
}
