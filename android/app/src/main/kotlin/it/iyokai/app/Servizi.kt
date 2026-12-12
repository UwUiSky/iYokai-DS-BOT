package it.iyokai.app

import android.content.Context
import it.iyokai.app.collegamento.Collegamento
import it.iyokai.app.rete.ClienteApi
import it.iyokai.app.rete.Credenziali
import it.iyokai.app.rete.TrasportoHttp
import it.iyokai.app.sicurezza.ArchivioToken
import it.iyokai.app.sicurezza.ArchivioTokenCifrato
import it.iyokai.app.sicurezza.ChiaveKeystore
import it.iyokai.app.sicurezza.CifrarioAesGcm
import it.iyokai.app.sicurezza.DepositoPreferenze

/** I pezzi dell'app messi insieme una volta sola (nessun contenitore di dipendenze: sono tre oggetti). */
class Servizi(contesto: Context) {
    val archivio: ArchivioToken = ArchivioTokenCifrato(DepositoPreferenze(contesto), CifrarioAesGcm { ChiaveKeystore.ottieni() })
    val cliente = ClienteApi(BuildConfig.BASE_SERVIZIO, TrasportoHttp(), BuildConfig.VERSION_NAME) { archivio.leggi() }
    val collegamento = Collegamento(cliente, archivio, Credenziali.nomeDispositivo(android.os.Build.MODEL))
}
