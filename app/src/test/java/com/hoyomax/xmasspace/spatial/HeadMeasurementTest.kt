package com.hoyomax.xmasspace.spatial

import org.junit.Assert.*
import org.junit.Test
import kotlin.math.abs

class HeadMeasurementTest {
    @Test fun seatedSideViewDoesNotSwitchToMonocularDistance() {
        val r = HeadRange()
        r.reset(76.5f/129, .645f)
        val boxes = intArrayOf(129,132,129,129,132,126,132,130,130)
        val samples = floatArrayOf(0f,0f,0f,.655f,.638f,0f,0f,0f,0f)
        repeat(180) { i ->
            val j = i % boxes.size
            assertEquals(.645f, r.update(76.5f/boxes[j], samples[j], .05f, 1f), .001f)
        }
    }

    @Test fun backgroundAndSingleBadDisparityAreIgnored() {
        val r = HeadRange()
        r.reset(.62f, .62f)
        for (bad in listOf(.71f, .62f, 1.4f, .73f, .73f, .73f, .62f, Float.NaN)) {
            assertEquals(.62f, r.update(.62f, bad, .05f, 1f), .001f)
        }
    }

    @Test fun confirmedApproachAndRetreatAreFollowedEvenWithoutStereo() {
        for (stereo in listOf(true, false)) {
            val r = HeadRange()
            r.reset(.85f, .85f)
            for (sign in listOf(-1,1)) {
                val start = r.value
                repeat(23) { i ->
                    val range = start + sign * .025f * minOf(12, i)
                    val old = r.value
                    r.update(range, if (stereo) range else 0f, .05f, 1f)
                    assertTrue(abs(old - r.value) <= if (stereo) .0551f else .0271f)
                }
                assertEquals(start + sign * .3f, r.value, .03f)
            }
        }
    }

    @Test fun obliqueCropAndUncorroboratedDisparityDoNotPumpDepth() {
        val range = HeadRange()
        range.reset(.748f, .748f)
        repeat(4) {
            for (d in listOf(.699f, .632f, .581f, .78f, .89f, .92f)) {
                assertEquals(.748f, range.update(d, d, .05f, 1f, true), .001f)
                assertEquals(.748f, range.update(d, 0f, .05f, 1f, true), .001f)
            }
        }
        repeat(20) { range.update(.60f, .60f, .05f, 1f) }
        assertEquals(.60f, range.value, .025f)
    }

    @Test fun sideViewReacquiresAfterWalkingCloserWithoutPopping() {
        val r = HeadRange()
        r.reset(1.375f, 0f)
        repeat(4) { assertEquals(1.375f, r.update(.78f, 0f, .05f, 1f, true), .001f) }
        repeat(22) {
            val before = r.value
            r.update(.78f, 0f, .05f, 1f, true)
            assertTrue(abs(before - r.value) <= .047f)
        }
        assertEquals(.78f, r.value, .042f)
    }

    @Test fun growingAndShrinkingCropReactsDuringContinuousMotion() {
        for (sign in intArrayOf(-1,1)) {
            val r = HeadRange()
            r.reset(.68f,0f)
            repeat(8) { i ->
                val d = .68f + sign * (i+1) * .024f
                val previous = r.value
                r.update(d,0f,.033f,1f,oblique=true,turning=true)
                assertTrue(abs(previous-r.value)<.031f)
                if (i >= 3) assertTrue(abs(r.value-d)<.06f)
            }
            assertEquals(.68f + sign*.192f,r.value,.012f)
        }
    }

    @Test fun fastRetreatDuringLongTurnDoesNotFreezeTheNearRange() {
        val r = HeadRange()
        r.reset(.504f, 0f)
        // Observed with a sustained horizontal sweep. Previously locked at 50 cm for 2 s.
        for (d in listOf(.539f,.627f,.709f,.709f,.729f,.890f,.805f,.781f,.805f,.765f,.722f,.715f)) {
            repeat(3) {
                val old = r.value
                r.update(d, 0f, .04f, 1f, oblique=true, turning=true)
                assertTrue(abs(old - r.value) < .038f)
            }
        }
        assertTrue(r.value in .67f.. .84f)
    }

    @Test fun spuriousRollAndSmallTranslationsStayLockedButActualTurnFollows() {
        val roll = HeadAngle(.065f)
        val anchor = HeadFollow()
        val start = 1_000_000_000L
        anchor.reset(0f, 0f, -.70f, start)
        roll.reset(.1f)
        repeat(80) { i ->
            val s = if (i%2 == 0) 1f else -1f
            roll.update(.1f + s * (if (i%7 == 0) .19f else .060f), .04f, 1f)
            anchor.advance(s*.009f, s*.004f, -.70f, start + (i+1)*40_000_000L, .70f, 1f)
            assertEquals(.1f, roll.value, 0f)
            assertEquals(0f, anchor.x, 0f)
        }
        repeat(4) { roll.update(.57f, .04f, 1f) }
        assertEquals(.57f, roll.value, .04f)
    }

    @Test fun angularNoiseHoldsButDeliberateTurnFollows() {
        val angle = HeadAngle(.056f)
        angle.reset(.71f)
        repeat(70) { angle.update(if (it%2 == 0) .76f else .66f,.04f,1f) }
        assertEquals(.71f, angle.value, 0f)
        repeat(4) { angle.update(-.14f,.04f,1f) }
        assertEquals(-.14f, angle.value, .06f)
    }

    @Test fun nearFieldNoiseAndStalePrediction() {
        val f = HeadFollow()
        val start = 1_000_000_000L
        f.reset(0f,0f,-.6f,start)
        for (i in 1..30) f.advance(if (i%2==0) .006f else -.006f,0f,-.6f,start+i*40_000_000L,.6f,1f)
        assertEquals(0f, f.x, 0f)
        assertEquals(0f, f.horizon(start + 1_500_000_000L), 0f)
    }
}
