package com.hoyomax.xmasspace.spatial

import org.junit.Assert.*
import org.junit.Test
import kotlin.math.abs

class PropRingTest {
    @Test fun idsCoexistWithEventsAndHatBits() {
        val out = FloatArray(SimFrame.OUTPUT_SIZE)
        out[SimFrame.OUT_WINTER_IDS] = 0xCBA987.toFloat()
        assertEquals(listOf("snow","pig","clock","coal","cookie","turkey"), SimFrame.propNames)
        for (first in 0 until 6) for (flags in 0..3) {
            var bits = flags
            for (i in 0..3) bits = bits or (((first+i)%6) shl (8+3*i))
            out[SimFrame.OUT_GESTURE_FLAGS] = bits.toFloat()
            for (i in 0..3) assertEquals((first+i)%6, SimFrame.propId(out,i))
            assertEquals(flags, out[31].toInt() and 3)
            for (i in 0..5) assertEquals(i+7,SimFrame.winterId(out,i))
        }
    }

    @Test fun fullWristTurnAndHalfTurnRounding() {
        val out = FloatArray(SimFrame.OUTPUT_SIZE)
        for (slot in 0..3) for (degrees in 0..360) {
            val a = degrees * Math.PI / 360
            val base = SimFrame.snowballBase(slot)
            val x = kotlin.math.sin(a).toFloat()
            val w = kotlin.math.cos(a).toFloat()
            val sign = if (w < 0f) -1f else 1f
            out[base+9] = .6f*x*sign
            out[base+10] = -.8f*x*sign
            val q = SimFrame.propRotation(out,slot)
            assertTrue(abs(.6f*x*q.x - .8f*x*q.y + w*q.w) > .99999f)
        }
    }

    @Test fun gingerBlinkMatchesArtTiming() {
        for (start in listOf(.85f,2.83f,3.18f)) {
            assertTrue(PropBlink.sample(start-.01f).all { it == 0f })
            assertEquals(1f,PropBlink.sample(start+.11f)[0],.0001f)
            assertEquals(1f,PropBlink.sample(start+5.11f)[0],.0001f)
            assertTrue(PropBlink.sample(start+.29f).all { it == 0f })
        }
        for (i in 0..5000) {
            val weights = PropBlink.sample(i*.001f)
            assertEquals(4,weights.size)
            assertTrue(weights.all { it in 0f..1f })
            assertTrue(weights.sum() <= 1.00001f)
        }
    }

    @Test fun onlyInstalledMeshesAreAddressed() {
        for (i in 0 until SimFrame.MESH_COUNT) {
            assertTrue(SimFrame.meshUri(i).matches(Regex("asset://winter/hat_([1-9]|1[0-2])[.]glb")))
        }
        assertEquals(125,SimFrame.IN_PROP_READY)
        assertTrue(SimFrame.IN_PROP_READY < SimFrame.INPUT_SIZE)
    }
}
