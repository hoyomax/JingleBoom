package com.hoyomax.xmasspace

import android.content.Intent
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.hoyomax.xmasspace.platform.LaunchActivity
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class LaunchLivenessTest {
    @Test
    fun packageAndLaunchActivityAreResolvable() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        assertEquals("com.hoyomax.xmasspace", context.packageName)

        val launchIntent = Intent(context, LaunchActivity::class.java).apply {
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        }
        val resolved = context.packageManager.resolveActivity(launchIntent, 0)
        assertNotNull("LaunchActivity must resolve in PackageManager", resolved)
    }
}
