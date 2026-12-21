package com.hoyomax.xmasspace.spatial

import org.junit.Assert.*
import org.junit.Test

class HeadStillnessTest {
    private val still = HeadStillness(160,140)
    private val t = 33_333_333L
    private fun image(shift: Int = 0, light: Int = 0) = IntArray(160*140) {
        val x = it%160 - shift
        val y = it/160
        (if (((x/7) xor (y/9)) and 1 == 0) 57 + light else 161 + light) shl 8
    }
    @Test fun frozenTextureOverridesNoisyLandmarkButReleasesOnRealMotion() {
        for (i in 1..30) {
            val held = still.stationary(image(light=i%5), t*i, 80f+i%4, 70f-i%3, 108f)
            assertEquals(i>=3,held)
        }
        assertFalse(still.stationary(image(6),31*t,86f,70f,108f))
        assertFalse(still.stationary(image(6),39*t,86f,70f,108f))
    }
    @Test fun blankOrEdgeOrReusedIdentityCannotLock() {
        for (i in 1..9) assertFalse(still.stationary(IntArray(160*140),t*i,80f,70f,108f))
        for (i in 10..14) assertFalse(still.stationary(image(),t*i,8f,70f,108f))
        for (i in 15..20) still.stationary(image(),t*i,80f,70f,108f)
        assertTrue(still.locked)
        still.reset()
        assertFalse(still.stationary(image(),21*t,80f,70f,108f))
    }
    @Test fun crowdInputDoesNotOverlapGazeOrHandContacts() {
        val a=SimFrame.createInputBuffer(crowd=true)
        assertEquals(155,a.size)
        assertEquals(128,SimFrame.createInputBuffer().size)
        assertEquals(664,SimFrame.OUTPUT_SIZE)
        for(i in 121..127) a[i]=i.toFloat()
        for(i in 0..4) {
            val b=SimFrame.targetBase(i)
            val head=TrackedHead(i,true,true,com.pico.spatial.core.math.Vector3(i.toFloat(),1f,-2f),
                com.pico.spatial.core.math.Quat(0f,0f,0f,1f),epoch=100+i)
            SimFrame.writeTarget(i,head,a)
            assertEquals(i.toFloat(),a[b+2],0f)
            assertEquals(100f+i,a[SimFrame.IN_EPOCHS+i],0f)
        }
        SimFrame.clearTargets(a)
        for(i in 121..127) assertEquals(i.toFloat(),a[i],0f)
        for(i in 0..4) assertEquals(0f,a[SimFrame.targetBase(i)],0f)
    }
}
