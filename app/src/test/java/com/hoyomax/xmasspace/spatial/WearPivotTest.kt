package com.hoyomax.xmasspace.spatial

import kotlin.math.*
import org.junit.Test
import org.junit.Assert.*

class WearPivotTest {
    private val p = WearPivot()
    private val t = 41_666_667L
    @Test fun yawIsRotationOnlyDespiteBrimOffsetAndEarErrors() {
        p.reset(0,1.74f,1.62f,0f)
        for (i in 1..120) {
            p.observeYaw(t*i,1.17f*sin(i*.18f))
            p.update(t*i,1.74f+.032f*sin(i*.17f),1.62f+.01f*sin(i*.3f),.017f,.013f)
            assertEquals(1.74f,p.y,0f)
            assertTrue(p.pinXZ)
        }
    }
    @Test fun largeSingleLandmarkSpikeIsIgnoredEvenWithFaceBoxSpike() {
        p.reset(0,1.70f,1.6f,0f)
        for (i in 1..90) {
            val jump = if (i%5==0) .10f else 0f
            p.observeYaw(t*i,0f)
            p.update(t*i,1.70f+jump,1.60f+jump,0f,0f)
            assertEquals(1.70f,p.y,0f)
        }
    }
    @Test fun cropOnlyExcursionFromMeasuredGlassesOcclusionCannotChangeRange() {
        p.reset(0,1.89f,1.8f,.8f)
        p.resetRange(.713f,42f,.713f)
        val trace=floatArrayOf(.736f,.743f,.797f,.922f,1.275f,1.234f,.994f,1.007f,.722f)
        var n=1
        for (box in trace) repeat(5) {
            val time=t*n++
            p.observeYaw(time,if (box>.95f) -.91f else .81f)
            assertFalse(p.allowRange(time,.713f,box,42f,0f,false))
        }
    }

    @Test fun persistentScaleAndLandmarkChangeAllowsWalkingInBothDirections() {
        for (ratio in listOf(.72f,1.45f)) {
            p.reset(0,1.80f,1.7f,0f)
            p.resetRange(1f,42f,1f)
            for (i in 1..8) {
                val allowed=p.allowRange(t*i,1f,ratio,42f/ratio,0f,false)
                assertEquals(i>=4,allowed)
            }
            assertFalse(p.allowRange(t*9,ratio,ratio,42f/ratio,0f,false))
        }
    }
    @Test fun closeTrimFadesSmoothlyForDistantWearers() {
        assertEquals(0f,HeadSizing.remoteWeight(.72f),0f)
        assertEquals(.5f,HeadSizing.remoteWeight(1.60f),.0001f)
        assertEquals(1f,HeadSizing.remoteWeight(2.7f),0f)
        for (i in 80..280) {
            val delta=HeadSizing.remoteWeight((i+1)*.01f)-HeadSizing.remoteWeight(i*.01f)
            assertTrue(delta in 0f..0.013f)
        }
    }

    @Test fun stationaryAtNewDistanceCannotLockOldProjectedSize() {
        p.resetRange(1.009f,0f,1.009f)
        var d=1.009f
        val trace=floatArrayOf(1.562f,1.500f,1.628f,1.594f,1.594f,1.594f,1.628f)
        for (i in 1..65) {
            val old=d
            d=p.recoverRange(t*i,d,trace[i%trace.size],0f,0f,true)
            assertTrue(abs(d-old)<.112f)
        }
        assertEquals(1f,1.594f/d,.06f)
    }

    @Test fun largeWalkAwayAndReturnWhileTurning() {
        p.resetRange(.72f,42f,.72f)
        var d=.72f
        for (i in 1..80) {
            val goal=if (i<=40) 2.45f else .72f
            p.observeYaw(t*i,sin(i*.24f))
            d=p.recoverRange(t*i,d,goal,42f*.72f/goal*1.1f,0f,true)
            if (i==40 || i==80) assertEquals(1f,goal/d,.05f)
        }
    }

    @Test fun briefOcclusionAndMissingFaceDoNotMoveOrTransferDepth() {
        p.resetRange(.713f,42f,.713f)
        val trace=floatArrayOf(.736f,.743f,.797f,.922f,1.275f,1.234f,.994f,1.007f,.722f)
        var n=1
        for (box in trace) repeat(5) {
            assertEquals(.713f,p.recoverRange(t*n++,.713f,box,42f,0f,true),0f)
        }
        repeat(9) { p.recoverRange(t*n++,.713f,1.5f,0f,0f,true) }
        p.resetRange(1f,35f,1f)
        assertEquals(1f,p.recoverRange(t*n,1f,1.5f,0f,0f,true),0f)
    }

    @Test fun confirmationNeverAppliesAWholeHeightJumpAtOnce() {
        p.reset(0,1.74f,1.62f,0f)
        for (i in 1..14) {
            val before=p.y
            p.commit(t*i)
            p.update(t*i,1.82f,1.70f,0f,0f)
            assertTrue(abs(p.y-before)<.0101f)
            assertEquals(before,p.displayHeight(t*i),.0001f)
            assertTrue(p.displayHeight(t*i+16_000_000L) in before..p.y)
        }
        assertEquals(1.82f,p.y,.006f)
    }

    @Test fun sittingAndStandingFollowWithoutTwoSecondsOfHover() {
        p.reset(0,2.43f,2.33f,0f)
        var n = 0
        for (dest in listOf(1.87f,2.43f)) {
            val start = p.y
            for (i in 1..14) {
                val h = start+(dest-start)*minOf(i/11f,1f)
                val time=t*++n
                p.observeYaw(time,.6f*sin(n*.2f))
                p.update(time,h,h-.1f,.003f,0f)
                if (i>=4) assertEquals(h,p.y,.065f)
            }
            assertEquals(dest,p.y,.011f)
        }
    }

    @Test fun riseAndWalkOverrideTurnLockAndNewPersonResetsHeight() {
        p.reset(0,1.74f,1.62f,0f)
        for(i in 1..12) {
            val v=i*.013f
            p.observeYaw(t*i,.08f*i)
            p.update(t*i,1.74f+v,1.62f+v,.046f,0f)
            if(i>=2) assertFalse(p.pinXZ)
        }
        assertEquals(1.896f,p.y,.015f)
        p.reset(20*t,1.30f,1.18f,.5f)
        assertEquals(1.30f,p.y,0f)
        assertFalse(p.turning)
    }
}
