package it.iyokai.app.funzioni

import java.net.URI

/**
 * Un indirizzo che arriva dal servizio si apre solo se è https, senza nome utente, sulla porta normale e su un sito che
 * conosciamo (il nostro, Twitch, Kick, Discord). Ciò che arriva da fuori è ostile: mai `javascript:`, `intent:` o `file:`.
 */
object LinkSicuri {
    private val SITI_FISSI = setOf("twitch.tv", "kick.com", "discord.com")

    fun apribile(indirizzo: String?, hostNostro: String): Boolean {
        if (indirizzo.isNullOrBlank() || indirizzo.length > 2000) return false
        val uri = try { URI(indirizzo.trim()) } catch (_: Exception) { return false }
        if (uri.scheme != "https" || uri.userInfo != null || (uri.port != -1 && uri.port != 443)) return false
        val host = uri.host?.lowercase() ?: return false
        return (SITI_FISSI + hostNostro.lowercase()).any { host == it || host.endsWith(".$it") }
    }

    /** Il nome del sito di una base (`https://iyokai.it` → `iyokai.it`). */
    fun hostDi(base: String): String = try { URI(base).host.orEmpty() } catch (_: Exception) { "" }
}
