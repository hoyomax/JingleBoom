package com.hoyomax.xmasspace.spatial

import org.junit.Assert.*
import org.junit.Test

class CrownPatchTest {
    private val t = 1_000_000_000L
    private fun image(dx: Int = 0) = IntArray(160 * 120) { i ->
        val x = i % 160 - 80 - dx
        val y = i / 160 - 60
        (if (x*x + y*y < 24*24) 41 else 183) shl 8
    }

    @Test fun followsObservedMotionThenExpires() {
        val patch = CrownPatch(160,120)
        patch.remember(image(), t,80f,60f,72f,85f,65f)
        for (i in 1..17) {
            assertTrue(patch.match(image(i*2), t+i*50_000_000L))
            assertEquals((85+i*2).toFloat(),patch.u,1.5f)
        }
        assertFalse(patch.match(image(34), t+900_000_000L))
    }

    @Test fun blankOrLostFramesDoNotExtendTracking() {
        val patch = CrownPatch(160,120)
        val blank = IntArray(160*120)
        patch.remember(blank,t,80f,60f,72f,85f,65f)
        assertFalse(patch.match(blank,t+40_000_000L))
        patch.remember(image(),t,80f,60f,72f,85f,65f)
        assertFalse(patch.match(blank,t+50_000_000L))
        assertFalse(patch.match(image(),t+200_000_000L))
    }

    @Test fun turningWithoutTranslationKeepsDepth() {
        val d = HeadRange()
        d.reset(.72f,0f)
        for (i in 0..50) {
            val box = if (i%2==0) .68f else .76f
            assertEquals(.72f,d.update(box, if (i%3 == 0) .85f else 0f,.05f,1f,true),.001f)
        }
    }
}
