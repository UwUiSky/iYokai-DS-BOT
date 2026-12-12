package it.iyokai.app.sicurezza

import it.iyokai.app.rete.Credenziali
import java.util.Base64
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ArchivioTokenTest {
    private class Mappa : Deposito {
        val dati = mutableMapOf<String, String>()
        override fun leggi(chiave: String) = dati[chiave]
        override fun scrivi(chiave: String, valore: String) { dati[chiave] = valore }
        override fun togli(chiave: String) { dati.remove(chiave) }
    }

    private fun chiave(): SecretKey = KeyGenerator.getInstance("AES").apply { init(256) }.generateKey()

    @Test
    fun ilTokenTornaUgualeEnonStaInChiaroNelDeposito() {
        val deposito = Mappa()
        val k = chiave()
        val archivio = ArchivioTokenCifrato(deposito, CifrarioAesGcm { k })
        val token = Credenziali.nuovoToken()
        assertNull(archivio.leggi())
        archivio.salva(token)
        assertEquals(token, archivio.leggi())
        val grezzo = deposito.dati.values.single()
        assertFalse(grezzo.contains(token))
        assertFalse(String(Base64.getDecoder().decode(grezzo), Charsets.ISO_8859_1).contains(token.substring(4, 20)))
    }

    @Test
    fun lIvCambiaADogniSalvataggio() {
        val deposito = Mappa()
        val k = chiave()
        val archivio = ArchivioTokenCifrato(deposito, CifrarioAesGcm { k })
        archivio.salva("dsk_x")
        val primo = deposito.dati.values.single()
        archivio.salva("dsk_x")
        assertTrue(primo != deposito.dati.values.single())
    }

    @Test
    fun undatoToccatoOUnaChiaveDiversaValgonoNessunToken() {
        val deposito = Mappa()
        val k = chiave()
        val archivio = ArchivioTokenCifrato(deposito, CifrarioAesGcm { k })
        archivio.salva(Credenziali.nuovoToken())
        val originale = deposito.dati.values.single()
        val byte = Base64.getDecoder().decode(originale)
        byte[byte.size - 1] = (byte[byte.size - 1].toInt() xor 1).toByte()
        deposito.dati["token_cifrato"] = Base64.getEncoder().encodeToString(byte)
        assertNull(archivio.leggi())
        deposito.dati["token_cifrato"] = originale
        assertNotNull(archivio.leggi())
        val altra = chiave()
        assertNull(ArchivioTokenCifrato(deposito, CifrarioAesGcm { altra }).leggi())
        deposito.dati["token_cifrato"] = "non base64 !!"
        assertNull(archivio.leggi())
        deposito.dati["token_cifrato"] = Base64.getEncoder().encodeToString(ByteArray(5))
        assertNull(archivio.leggi())
    }

    @Test
    fun cancellaDimenticaIlToken() {
        val deposito = Mappa()
        val k = chiave()
        val archivio = ArchivioTokenCifrato(deposito, CifrarioAesGcm { k })
        archivio.salva(Credenziali.nuovoToken())
        archivio.cancella()
        assertNull(archivio.leggi())
        assertTrue(deposito.dati.isEmpty())
    }
}
