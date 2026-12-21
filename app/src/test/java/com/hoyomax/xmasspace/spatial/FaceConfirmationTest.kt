package com.hoyomax.xmasspace.spatial

import org.junit.Assert.*
import org.junit.Test

class FaceConfirmationTest {
    @Test fun twoConsistentExposuresCanBridgeSlowInferenceButOneCannot(){
        val g=FaceConfirmation()
        val t=1_000_000_000L
        g.observe(t,.1f,.04f,true)
        g.observe(t,.12f,.02f,true)
        assertFalse(g.ready)
        g.observe(t+304_000_000L,.12f,.01f,true)
        assertTrue(g.ready)
        g.reset()
        g.observe(t,.1f,.04f)
        g.observe(t+304_000_000L,.12f,.01f,false)
        assertFalse(g.ready)
        g.observe(t+709_000_000L,.12f,.01f,true)
        assertFalse(g.ready)
    }

    @Test fun clippedRollCannotAcquireButDoesNotDropAnExistingWearer() {
        val gate = FaceConfirmation()
        repeat(6) { gate.observe(1_000_000_000L+it*40_000_000L, -.42f, -.95f) }
        assertFalse(gate.ready)
        repeat(3) { gate.observe(1_300_000_000L+it*40_000_000L, -.42f, -.03f) }
        assertTrue(gate.ready)
        gate.observe(1_430_000_000L, -.42f, -.95f)
        assertTrue(gate.ready)
    }

    @Test fun isolatedOrContradictoryProfileIsNotAWearer() {
        val gate = FaceConfirmation()
        repeat(4) { gate.observe(1_000_000_000L+it*40_000_000L,-1.06f,.94f) }
        assertFalse(gate.ready)
        gate.observe(1_400_000_000L,.9f,.02f)
        gate.observe(1_450_000_000L,-.8f,.02f)
        gate.observe(1_500_000_000L,.9f,.02f)
        assertFalse(gate.ready)
    }
    @Test fun confirmedFaceCanTurnButReuseRequiresNewEvidence() {
        val gate = FaceConfirmation()
        repeat(3) { gate.observe(1_000_000_000L+it*40_000_000L,1f,.06f) }
        assertTrue(gate.ready)
        gate.observe(1_190_000_000L,1.12f,-.78f)
        assertTrue(gate.ready)
        gate.observe(2_250_000_000L,1f,.06f)
        assertFalse(gate.ready)
        gate.reset()
        assertFalse(gate.ready)
    }
}
