package it.iyokai.app.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import it.iyokai.app.R
import it.iyokai.app.collegamento.Motivo
import it.iyokai.app.collegamento.StatoCollegamento
import kotlinx.coroutines.delay

@Composable
fun SchermataCollega(stato: StatoCollegamento, avvia: () -> Unit, annulla: () -> Unit) {
    SchermoRiservato()
    Column(
        modifier = Modifier.fillMaxSize().padding(24.dp),
        verticalArrangement = Arrangement.Center,
    ) {
        Text(stringResource(R.string.benvenuto_titolo), style = MaterialTheme.typography.headlineMedium)
        Spacer(Modifier.height(12.dp))
        when (stato) {
            is StatoCollegamento.InAttesa -> InAttesa(stato, annulla)
            is StatoCollegamento.Fallito -> {
                Text(stringResource(testoMotivo(stato.motivo)), color = MaterialTheme.colorScheme.error)
                Spacer(Modifier.height(16.dp))
                Button(onClick = avvia, modifier = Modifier.fillMaxWidth()) { Text(stringResource(R.string.collega_riprova)) }
            }
            else -> {
                Text(stringResource(R.string.benvenuto_testo), style = MaterialTheme.typography.bodyLarge)
                Spacer(Modifier.height(16.dp))
                Button(onClick = avvia, modifier = Modifier.fillMaxWidth()) { Text(stringResource(R.string.collega_avvia)) }
            }
        }
    }
}

@Composable
private fun InAttesa(stato: StatoCollegamento.InAttesa, annulla: () -> Unit) {
    var rimasti by remember(stato.scadeAlMs) { mutableLongStateOf(secondiRimasti(stato.scadeAlMs)) }
    LaunchedEffect(stato.scadeAlMs) {
        while (rimasti > 0) {
            delay(1000)
            rimasti = secondiRimasti(stato.scadeAlMs)
        }
    }
    Text(stringResource(R.string.collega_istruzioni), style = MaterialTheme.typography.bodyLarge)
    Spacer(Modifier.height(16.dp))
    Text(stato.codice, fontSize = 44.sp, fontFamily = FontFamily.Monospace, fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.primary)
    Text(stringResource(R.string.collega_scade, rimasti / 60, rimasti % 60), color = MaterialTheme.colorScheme.onSurfaceVariant)
    if (stato.troppi) {
        Spacer(Modifier.height(12.dp))
        Text(stringResource(R.string.collega_troppi), color = MaterialTheme.colorScheme.error)
    }
    Spacer(Modifier.height(16.dp))
    OutlinedButton(onClick = annulla, modifier = Modifier.fillMaxWidth()) { Text(stringResource(R.string.collega_annulla)) }
}

private fun secondiRimasti(scadeAlMs: Long): Long = ((scadeAlMs - System.currentTimeMillis()) / 1000).coerceAtLeast(0)

private fun testoMotivo(motivo: Motivo): Int = when (motivo) {
    Motivo.CODICE_SCADUTO -> R.string.collega_errore_scaduto
    Motivo.RETE -> R.string.errore_rete
    Motivo.TROPPE_RICHIESTE -> R.string.errore_troppe_richieste
    Motivo.SERVIZIO -> R.string.errore_servizio
}
