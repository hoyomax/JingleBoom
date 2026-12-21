package com.hoyomax.xmasspace.spatial

import kotlin.math.abs
import kotlin.math.sin
import org.junit.Assert.*
import org.junit.Test

class HeadBasisTest {
    @Test fun lookingDownInProfileDoesNotShowTheBottomOfTheHat() {
        val deg = Math.PI.toFloat() / 180f
        val b = HeadBasis(69f * deg, 5f * deg, -35f * deg)
        assertTrue(b.r12 < -.4f)
        assertTrue(b.r01 > .48f)
        assertTrue(abs(b.r21) < .05f)
        assertEquals(1f, b.r01*b.r01 + b.r11*b.r11 + b.r21*b.r21, .0001f)
        assertEquals(0f, b.r01*b.r02 + b.r11*b.r12 + b.r21*b.r22, .0001f)
    }
    @Test fun singleAxisSignsRemainUnchanged() {
        val p = HeadBasis(0f,.32f,0f)
        assertEquals(sin(.32f),p.r12,.0001f)
        val y = HeadBasis(.57f,0f,0f)
        assertEquals(sin(.57f),y.r02,.0001f)
        val r = HeadBasis(0f,0f,.3f)
        assertEquals(-sin(.3f),r.r01,.0001f)
    }
}
