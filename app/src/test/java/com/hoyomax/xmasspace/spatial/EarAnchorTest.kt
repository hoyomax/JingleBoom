package com.hoyomax.xmasspace.spatial

import org.junit.Assert.*
import org.junit.Test
import kotlin.math.abs

class EarAnchorTest {
    private val no = Float.NaN
    private val face = HeadBasis(0f,0f,0f)
    // Front view at .712 m eye depth, .8 m at the ear. f=400 px.
    private fun observe(ear: EarAnchor, left: Float, right: Float, height: Float = 249f) =
        ear.update(320f,240f,.712f,1f,400f,400f,320f,240f,face,
            left,height,right,height,.033f,1f)

    @Test fun physicalEarMidpointsMatchEyeBasedSeat() {
        val ear = EarAnchor()
        repeat(20) { observe(ear,359f,281f) }
        assertEquals(3,ear.accepted)
        assertEquals(0f,ear.dx,.0001f)
        assertEquals(0f,ear.dy,.0001f)
    }

    @Test fun wrongSideMissingOrIsolatedEarDoesNotMoveTheHat() {
        val ear = EarAnchor()
        repeat(10) { observe(ear,317f,324f) }
        assertEquals(0,ear.accepted)
        observe(ear,366f,no,256f)
        repeat(10) { observe(ear,no,no) }
        assertEquals(0f,ear.dx,0f)
        assertEquals(0f,ear.dy,0f)
    }

    @Test fun realProfileUsesOnlyTheVisibleEarEvenWithTwoReturnedPoints() {
        val ear = EarAnchor()
        repeat(12) {
            ear.update(300.7f,289.53f,.856f,1f,407f,407f,319.5f,239.5f,
                HeadBasis(.865f,.133f,.029f),252.61f,299.33f,298.1f,301.05f,.033f,1f)
        }
        assertEquals(1,ear.accepted)
        assertTrue(abs(ear.dx) + abs(ear.dy) > .0001f)
    }

    @Test fun consistentSingleEarInfluencesHeightButCannotSnapWhenLost() {
        val ear = EarAnchor()
        repeat(10) {
            val before = ear.dy
            observe(ear,359f,no,260f)
            assertTrue(abs(ear.dy-before)<.0036f)
        }
        assertTrue(ear.dy in -.014f..-.002f)
        val last = ear.dy
        observe(ear,no,no)
        assertTrue(abs(last-ear.dy)<.0036f)
        repeat(20) { observe(ear,no,no) }
        assertEquals(0f,ear.dy,.0001f)
        ear.reset()
        assertEquals(0,ear.accepted)
    }
}
