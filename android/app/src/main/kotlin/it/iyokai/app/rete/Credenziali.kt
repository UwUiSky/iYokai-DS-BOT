package it.iyokai.app.rete

import java.security.MessageDigest
import java.security.SecureRandom
import java.util.Base64

/**
 * Il token del telefono nasce QUI e non lascia il telefono: al servizio va solo la sua impronta SHA-256 (D155).
 * Stesso formato del programma per PC: `dsk_` + 43 caratteri URL-safe.
 */
object Credenziali {
    const val PREFISSO = "dsk_"
    const val NOME_PREDEFINITO = "Telefono Android"
    const val MAX_NOME = 40
    private val FORMATO_TOKEN = Regex("^dsk_[A-Za-z0-9_-]{43}$")
    private val FORMATO_IMPRONTA = Regex("^[0-9a-f]{64}$")
    private val CARATTERI_NON_AMMESSI = Regex("[^A-Za-z0-9 ._()\\-]")

    fun nuovoToken(casuale: SecureRandom = SecureRandom()): String {
        val byte = ByteArray(32)
        casuale.nextBytes(byte)
        return PREFISSO + Base64.getUrlEncoder().withoutPadding().encodeToString(byte)
    }

    fun tokenBenFormato(token: String?): Boolean = token != null && FORMATO_TOKEN.matches(token)

    fun impronta(token: String): String =
        MessageDigest.getInstance("SHA-256").digest(token.toByteArray(Charsets.UTF_8)).joinToString("") { "%02x".format(it) }

    fun improntaBenFormata(impronta: String?): Boolean = impronta != null && FORMATO_IMPRONTA.matches(impronta)

    /**
     * Il nome che la persona vede nell'elenco dei dispositivi (stessa regola del servizio): da 1 a 40 caratteri tra lettere,
     * cifre, spazio e `.()-_`, e deve cominciare con una lettera o una cifra. Il modello del telefono si ripulisce: ciò che non
     * va si toglie; se non resta niente vale `Telefono Android`.
     */
    fun nomeDispositivo(modello: String?): String {
        val pulito = CARATTERI_NON_AMMESSI.replace(modello.orEmpty(), " ").trim().split(Regex("\\s+")).filter { it.isNotEmpty() }.joinToString(" ")
        val iniziale = pulito.dropWhile { !it.isLetterOrDigit() }.take(MAX_NOME).trimEnd()
        return iniziale.ifEmpty { NOME_PREDEFINITO }
    }
}
