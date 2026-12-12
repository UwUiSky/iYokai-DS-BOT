package it.iyokai.app

import java.io.File
import javax.xml.parsers.DocumentBuilderFactory
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** I testi esistono in italiano e in inglese con le stesse chiavi, e i segnaposto sono gli stessi. */
class RisorseTest {
    private fun testi(cartella: String): Map<String, String> {
        val mappa = mutableMapOf<String, String>()
        val dir = File("src/main/res/$cartella")
        for (file in dir.listFiles { f -> f.name.startsWith("testi") && f.extension == "xml" }.orEmpty().sortedBy { it.name }) {
            val documento = DocumentBuilderFactory.newInstance().newDocumentBuilder().parse(file)
            val nodi = documento.getElementsByTagName("string")
            for (i in 0 until nodi.length) {
                val nodo = nodi.item(i)
                mappa[nodo.attributes.getNamedItem("name").nodeValue] = nodo.textContent
            }
        }
        return mappa
    }

    private fun segnaposto(testo: String): List<String> = Regex("%\\d*\\$?[sd]").findAll(testo).map { it.value }.sorted().toList()

    @Test
    fun italianoEInglesehannoLeStesseChiavi() {
        val it = testi("values")
        val en = testi("values-en")
        assertTrue("manca il testo italiano", it.isNotEmpty())
        assertEquals(it.keys, en.keys)
    }

    @Test
    fun isegnapostoCoincidono() {
        val it = testi("values")
        val en = testi("values-en")
        for ((chiave, testo) in it) assertEquals("segnaposto di $chiave", segnaposto(testo), segnaposto(en.getValue(chiave)))
    }

    @Test
    fun nessunTestoInglesePerDefaultUgualeAllItalianoOltre24Caratteri() {
        val it = testi("values")
        val en = testi("values-en")
        for ((chiave, testo) in it) if (testo.length > 24) assertTrue("$chiave non tradotto", testo != en[chiave])
    }
}
