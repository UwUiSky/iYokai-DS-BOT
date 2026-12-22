package it.iyokai.app.notifiche

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import androidx.work.Constraints
import androidx.work.CoroutineWorker
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.NetworkType
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import it.iyokai.app.IYokaiApplicazione
import it.iyokai.app.R
import it.iyokai.app.funzioni.ControlloNotifiche
import it.iyokai.app.funzioni.Evento
import it.iyokai.app.funzioni.LinkSicuri
import it.iyokai.app.funzioni.NotificheApi
import it.iyokai.app.funzioni.TestoNotifica
import it.iyokai.app.rete.ErroreServizio
import java.util.concurrent.TimeUnit

/** Il lavoro in background che chiede gli avvisi nuovi (ogni 15 minuti, il minimo di Android) e li mostra come notifiche. */
object PianoNotifiche {
    private const val NOME = "iyokai_avvisi"

    fun programma(contesto: Context) {
        val richiesta = PeriodicWorkRequestBuilder<LavoroNotifiche>(15, TimeUnit.MINUTES)
            .setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build()).build()
        WorkManager.getInstance(contesto).enqueueUniquePeriodicWork(NOME, ExistingPeriodicWorkPolicy.UPDATE, richiesta)
    }

    fun ferma(contesto: Context) {
        WorkManager.getInstance(contesto).cancelUniqueWork(NOME)
    }
}

class LavoroNotifiche(contesto: Context, parametri: WorkerParameters) : CoroutineWorker(contesto, parametri) {
    override suspend fun doWork(): Result {
        val servizi = (applicationContext as IYokaiApplicazione).servizi
        if (!servizi.registroNotifiche.accese() || !servizi.collegamento.collegato()) return Result.success()
        return try {
            val nuovi = ControlloNotifiche(NotificheApi(servizi.cliente), servizi.registroNotifiche).nuovi()
            nuovi.forEach { mostra(applicationContext, it, servizi.hostNostro) }
            Result.success()
        } catch (e: ErroreServizio) {
            if (e.tokenPerso) {
                servizi.archivio.cancella()  // revocato da Discord: si torna al codice breve alla prossima apertura
                Result.success()
            } else {
                Result.retry()
            }
        }
    }

    private fun mostra(contesto: Context, e: Evento, hostNostro: String) {
        if (Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(contesto, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) return
        val gestore = contesto.getSystemService(NotificationManager::class.java)
        gestore.createNotificationChannel(NotificationChannel(CANALE, contesto.getString(R.string.notifiche_canale), NotificationManager.IMPORTANCE_DEFAULT))
        val costruttore = NotificationCompat.Builder(contesto, CANALE)
            .setSmallIcon(R.drawable.ic_sigillo)
            .setContentTitle(TestoNotifica.titolo(e))
            .setContentText(TestoNotifica.corpo(e))
            .setStyle(NotificationCompat.BigTextStyle().bigText(TestoNotifica.corpo(e)))
            .setAutoCancel(true)
            .setVisibility(NotificationCompat.VISIBILITY_PRIVATE)  // sul blocco schermo niente testo
        if (LinkSicuri.apribile(e.link, hostNostro)) {
            val apri = Intent(Intent.ACTION_VIEW, Uri.parse(e.link))
            costruttore.setContentIntent(PendingIntent.getActivity(contesto, e.id.toInt(), apri, PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT))
        }
        NotificationManagerCompat.from(contesto).notify(e.id.toInt(), costruttore.build())
    }

    private companion object {
        const val CANALE = "avvisi"
    }
}
