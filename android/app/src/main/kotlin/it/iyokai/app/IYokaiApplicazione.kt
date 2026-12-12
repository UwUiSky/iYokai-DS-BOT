package it.iyokai.app

import android.app.Application

class IYokaiApplicazione : Application() {
    val servizi: Servizi by lazy { Servizi(this) }
}
