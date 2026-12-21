package com.hoyomax.xmasspace.platform

import android.app.Application
import com.pico.spatial.ui.foundation.dsl.launch
import com.hoyomax.xmasspace.mainApp

class SpatialApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        launch(::mainApp)
    }
}
