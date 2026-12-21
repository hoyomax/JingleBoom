package com.hoyomax.xmasspace.spatial

import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test

class HeadTrackerTest {
    @Test
    fun visibilityGateEnforcesFovAndExpiry() {
        val headPos = Vector3(0f, 1.6f, 0f)
        val headRot = Quat(0f, 0f, 0f, 1f) // facing -Z
        val now = 2_000_000_000L

        // In front of camera and fresh -> visible
        val front = TrackedHead(0, true, true, Vector3(0f, 1.65f, -2.0f), headRot, 1f, 0.95f, now - 30_000_000L)
        val frontGated = HeadVisibilityGate.applyGate(front, now, headPos, headRot)
        assertNotNull(frontGated)
        assertTrue(frontGated!!.inFrame)

        // Behind camera -> out of frame
        val behind = front.copy(position = Vector3(0f, 1.65f, 1.5f))
        assertFalse(HeadVisibilityGate.applyGate(behind, now, headPos, headRot)!!.inFrame)

        // Far off to the side beyond horizontal FOV -> out of frame
        val side = front.copy(position = Vector3(3.0f, 1.65f, -1.5f))
        assertFalse(HeadVisibilityGate.applyGate(side, now, headPos, headRot)!!.inFrame)

        // Stale > 220ms -> out of frame
        val stale = front.copy(timestampNanos = now - 300_000_000L)
        assertFalse(HeadVisibilityGate.applyGate(stale, now, headPos, headRot)!!.inFrame)
    }
}
