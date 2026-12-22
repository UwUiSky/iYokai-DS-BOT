package it.iyokai.app.ui

import android.app.Activity
import android.content.Context
import android.content.ContextWrapper
import android.view.WindowManager
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.ui.platform.LocalContext

/**
 * Finché la schermata che la chiama è visibile, la finestra non si può fotografare né registrare e non compare
 * nell'anteprima delle app recenti (FLAG_SECURE): per le schermate con un codice o un collegamento.
 */
@Composable
fun SchermoRiservato() {
    val contesto = LocalContext.current
    DisposableEffect(contesto) {
        val finestra = contesto.attivita()?.window
        finestra?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        onDispose { finestra?.clearFlags(WindowManager.LayoutParams.FLAG_SECURE) }
    }
}

private tailrec fun Context.attivita(): Activity? = when (this) {
    is Activity -> this
    is ContextWrapper -> baseContext.attivita()
    else -> null
}
