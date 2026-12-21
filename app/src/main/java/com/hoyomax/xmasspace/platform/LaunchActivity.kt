package com.hoyomax.xmasspace.platform

import android.content.Intent
import android.os.Bundle
import com.hoyomax.xmasspace.spatial.DoubaoCommandRouter
import com.pico.spatial.ui.platform.stub.SpatialLaunchActivity

class LaunchActivity : SpatialLaunchActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        dispatchDoubaoIntent(intent)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        dispatchDoubaoIntent(intent)
    }

    private fun dispatchDoubaoIntent(intent: Intent?) {
        if (intent == null) return
        val fromUri = intent.data?.getQueryParameter("cmd")
            ?: intent.data?.getQueryParameter("utterance")
        val cmd = fromUri
            ?: intent.getStringExtra(DoubaoCommandRouter.EXTRA_COMMAND)
            ?: intent.getStringExtra(DoubaoCommandRouter.EXTRA_UTTERANCE)
        val hatIdx = intent.data?.getQueryParameter("hat")?.toIntOrNull()
            ?: intent.getIntExtra(DoubaoCommandRouter.EXTRA_HAT_INDEX, -1)
        DoubaoCommandRouter.enqueueUtterance(cmd, hatIdx)
    }
}
