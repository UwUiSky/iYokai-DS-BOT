package it.iyokai.app

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

/** I colori del marchio (gli stessi di iYokai Desktop, `gui/tema.py`). Il tema è sempre scuro. */
object Marchio {
    val Vuoto = Color(0xFF07070B)
    val Cinabro = Color(0xFFC24A3A)
    val Inchiostro = Color(0xFFC8C4BC)
    val Nebbia = Color(0xFF8A8680)
    val Cenere = Color(0xFF2A2928)
    val Bordo = Color(0xFF3A3837)
    val Orchidea = Color(0xFF9B4D7A)
}

private val Schema = darkColorScheme(
    primary = Marchio.Cinabro,
    onPrimary = Color(0xFFECE8E1),
    secondary = Marchio.Orchidea,
    background = Marchio.Vuoto,
    onBackground = Marchio.Inchiostro,
    surface = Marchio.Cenere,
    onSurface = Marchio.Inchiostro,
    surfaceVariant = Marchio.Cenere,
    onSurfaceVariant = Marchio.Nebbia,
    outline = Marchio.Bordo,
    error = Color(0xFFE07A6A),
)

@Composable
fun TemaIYokai(contenuto: @Composable () -> Unit) {
    MaterialTheme(colorScheme = Schema, content = contenuto)
}
