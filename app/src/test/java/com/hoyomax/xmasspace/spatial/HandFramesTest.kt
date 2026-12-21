package com.hoyomax.xmasspace.spatial

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class HandFramesTest {
    @Test
    fun deliversOrderedSamplesAndHandlesSuspend() {
        val frames = HandFrames<String>()
        val t0 = 1_000_000_000L
        frames.offer("f1", t0)
        frames.offer("f2", t0 + 16_000_000L)
        frames.drain(t0 + 20_000_000L, active = true)

        assertEquals(2, frames.count)
        assertEquals("f1", frames.sample(0))
        assertEquals("f2", frames.sample(1))
        assertEquals("f2", frames.newest)
        assertFalse(frames.interrupted)

        frames.suspendInput()
        frames.offer("ignored", t0 + 25_000_000L)
        frames.drain(t0 + 30_000_000L, active = true)
        assertTrue(frames.interrupted)
        assertEquals(0, frames.count)
        assertNull(frames.newest)
    }

    @Test
    fun freshnessFiltersStaticHandAfterTimeout() {
        val freshness = HandFreshness()
        val buf = FloatArray(SimFrame.HAND_STRIDE)
        buf[0] = 1f
        buf[13] = 1f
        buf[14] = 0.25f

        val t0 = 5_000_000_000L
        freshness.filter(buf, 0, t0)
        assertFalse(freshness.frozen)
        assertEquals(1f, buf[0], 0f)

        freshness.filter(buf, 0, t0 + 450_000_000L)
        assertTrue(freshness.frozen)
        assertEquals(0f, buf[0], 0f)
    }
}
