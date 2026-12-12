package it.iyokai.app.sicurezza

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import java.security.KeyStore
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey

/**
 * La chiave che cifra il token sta nell'Android Keystore: non esce dal telefono e l'app non ne vede i byte.
 * Se la chiave sparisce (ripristino, cambio di blocco schermo) il token non si legge più e si collega di nuovo.
 */
object ChiaveKeystore {
    private const val ALIAS = "iyokai_token"
    private const val FORNITORE = "AndroidKeyStore"

    @Synchronized
    fun ottieni(): SecretKey {
        val archivio = KeyStore.getInstance(FORNITORE).apply { load(null) }
        (archivio.getKey(ALIAS, null) as? SecretKey)?.let { return it }
        val generatore = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, FORNITORE)
        generatore.init(
            KeyGenParameterSpec.Builder(ALIAS, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256)
                .setRandomizedEncryptionRequired(true)
                .build()
        )
        return generatore.generateKey()
    }
}

/** Le preferenze private dell'app come deposito di testo. */
class DepositoPreferenze(contesto: Context) : Deposito {
    private val preferenze = contesto.applicationContext.getSharedPreferences("iyokai_sicuro", Context.MODE_PRIVATE)
    override fun leggi(chiave: String): String? = preferenze.getString(chiave, null)
    override fun scrivi(chiave: String, valore: String) = preferenze.edit().putString(chiave, valore).apply()
    override fun togli(chiave: String) = preferenze.edit().remove(chiave).apply()
}
