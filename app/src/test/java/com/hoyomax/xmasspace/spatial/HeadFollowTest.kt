package com.hoyomax.xmasspace.spatial

import org.junit.Assert.*
import org.junit.Test
import kotlin.math.abs
import kotlin.math.sin

class HeadFollowTest {
    private val t0 = 1_000_000_000L
    private val step = 33_333_333L

    @Test fun observedPicoClockIsMonotonicAndUsesExposureTime() {
        val first = ExposureClock.resolve(17476221927424L, 1285009319670054912L, 4069351840634L)
        val second = ExposureClock.resolve(17476221927424L, 2191700074319314944L, 4069528352092L)
        assertEquals(4069299189547L, first)
        assertEquals(4069510294939L, second)
        assertNull(ExposureClock.resolve(0L, 0L, 4069528352092L))
    }

    @Test fun quietNoiseDoesNotCauseJitter() {
        val f = HeadFollow()
        f.reset(0f, 1.7f, -1f, t0)
        for (i in 1..80) {
            f.advance(.003f * sin(i * .66f), 1.7f, -1f, t0 + i * step, 1f, 1f)
            assertEquals(0f, f.x, 0f)
            assertEquals(0f, f.vx, 0f)
        }
    }

    @Test fun followsStepAndRejectsLargeIsolatedOutlier() {
        val f = HeadFollow()
        f.reset(0f, 0f, -1f, t0)
        assertFalse(f.advance(.38f, 0f, -1f, t0 + step, 1f, 1f))
        assertEquals(0f, f.x, 0f)
        assertTrue(f.advance(.08f, 0f, -1f, t0 + step * 2, 1f, 1f))
        assertTrue(f.x > .075f)
        assertFalse(f.advance(-.08f, 0f, -1f, t0 + step * 2, 1f, 1f))
        f.advance(.08f, 0f, -1f, t0 + step * 3, 1f, 1f)
        assertEquals(0f, f.vx, .001f)
    }

    @Test fun predictionIsBoundedAndResetOnReacquisition() {
        val f = HeadFollow()
        f.reset(0f, 0f, -1f, t0)
        for (i in 1..8) {
            f.advance(i * .045f, 0f, -1f, t0 + step * i, 1f, 1f)
            assertTrue(abs(f.vx * f.horizon(t0 + 800_000_000L)) <= .0511f)
        }
        assertTrue(f.vx > 1f)
        f.advance(-.14f, .03f, -1f, t0 + 620_000_000L, 1f, 1f)
        assertEquals(-.14f, f.x, .0001f)
        assertEquals(0f, f.vx, 0f)
    }

    @Test fun constantSpeedHasLessDisplayedErrorThanUnpredictedSample() {
        val f = HeadFollow()
        f.reset(0f, 0f, -1f, t0)
        for (i in 1..15) {
            val t = t0 + i * step
            f.advance(.025f * i, 0f, -1f, t, 1f, 1f)
            if (i >= 4) {
                val rendered = f.x + f.vx * f.horizon(t + 55_000_000L)
                assertTrue(abs(rendered - (.025f * i + .0495f)) < .022f)
            }
        }
    }

    @Test fun isolatedCentimetreErrorNeverStartsAFalseThrow() {
        val f = HeadFollow()
        f.reset(0f, .1f, -.72f, t0)
        for (i in 1..80) {
            f.advance(if (i%7 == 0) .038f else 0f, .1f, -.72f, t0+i*step, .72f, 1f)
            assertEquals(0f, f.x, .0001f)
            assertEquals(0f, f.vx, 0f)
        }
    }

    @Test fun slowSweepMovesBeforeTwoCentimetresAndStopsWithoutDrifting() {
        val f = HeadFollow()
        f.reset(0f, 0f, -.72f, t0)
        for (i in 1..18) {
            val goal = i * .005f
            f.advance(goal, 0f, -.72f, t0+i*step, .72f, 1f)
            if (i >= 3) assertTrue(abs(f.x - goal) < .008f)
        }
        f.advance(.09f, 0f, -.72f, t0+19*step, .72f, 1f)
        assertEquals(0f, f.vx, .0001f)
    }

    @Test fun sameHeadAtDifferentRangesUsesSameScale() {
        val a = HeadSizing.estimate(31f, 82f, 500f, 1f, 1f)
        val b = HeadSizing.estimate(15.5f, 41f, 500f, 1f, 2f)
        assertEquals(a, b, .0001f)
        assertTrue(a in .96f..1.04f)
        assertTrue(HeadSizing.estimate(35f, 92f, 500f, 1f, 1f) > a + .08f)
    }
}
