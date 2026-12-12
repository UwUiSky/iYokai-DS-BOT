package it.iyokai.app.sicurezza

import java.security.GeneralSecurityException
import java.security.SecureRandom
import java.util.Base64
import javax.crypto.Cipher
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/** Dove sta il token del telefono. Mai in chiaro su disco. */
interface ArchivioToken {
    fun leggi(): String?
    fun salva(token: String)
    fun cancella()
}

/** Cifra e decifra byte. Chi lo usa non sa con quale chiave. */
interface Cifrario {
    fun cifra(chiaro: ByteArray): ByteArray

    /** `null` se il dato è stato toccato o la chiave non c'è più (nuovo telefono, chiave persa): il token va rifatto. */
    fun decifra(cifrato: ByteArray): ByteArray?
}

/** Un posto dove tenere testo (le preferenze dell'app; nei test una mappa). */
interface Deposito {
    fun leggi(chiave: String): String?
    fun scrivi(chiave: String, valore: String)
    fun togli(chiave: String)
}

/**
 * AES-256-GCM: iv casuale da 12 byte davanti al testo cifrato (con l'etichetta di autenticazione). La chiave arriva da fuori:
 * sul telefono è nell'Android Keystore (`ChiaveKeystore`) e non si può estrarre; nei test è una chiave qualsiasi.
 */
class CifrarioAesGcm(private val casuale: SecureRandom = SecureRandom(), private val chiave: () -> SecretKey) : Cifrario {
    override fun cifra(chiaro: ByteArray): ByteArray {
        val iv = ByteArray(IV).also { casuale.nextBytes(it) }
        val cifrario = Cipher.getInstance(TRASFORMAZIONE)
        cifrario.init(Cipher.ENCRYPT_MODE, chiave(), GCMParameterSpec(ETICHETTA_BIT, iv))
        return iv + cifrario.doFinal(chiaro)
    }

    override fun decifra(cifrato: ByteArray): ByteArray? {
        if (cifrato.size <= IV + ETICHETTA_BIT / 8) return null
        return try {
            val cifrario = Cipher.getInstance(TRASFORMAZIONE)
            cifrario.init(Cipher.DECRYPT_MODE, chiave(), GCMParameterSpec(ETICHETTA_BIT, cifrato.copyOfRange(0, IV)))
            cifrario.doFinal(cifrato, IV, cifrato.size - IV)
        } catch (_: GeneralSecurityException) {
            null
        }
    }

    companion object {
        const val TRASFORMAZIONE = "AES/GCM/NoPadding"
        const val IV = 12
        const val ETICHETTA_BIT = 128
    }
}

/** Il token cifrato nel deposito. Un valore storto o che non si decifra vale «nessun token». */
class ArchivioTokenCifrato(private val deposito: Deposito, private val cifrario: Cifrario) : ArchivioToken {
    override fun leggi(): String? {
        val salvato = deposito.leggi(CHIAVE) ?: return null
        val cifrato = try {
            Base64.getDecoder().decode(salvato)
        } catch (_: IllegalArgumentException) {
            return null
        }
        val chiaro = cifrario.decifra(cifrato) ?: return null
        return String(chiaro, Charsets.UTF_8)
    }

    override fun salva(token: String) {
        deposito.scrivi(CHIAVE, Base64.getEncoder().encodeToString(cifrario.cifra(token.toByteArray(Charsets.UTF_8))))
    }

    override fun cancella() = deposito.togli(CHIAVE)

    private companion object {
        const val CHIAVE = "token_cifrato"
    }
}
