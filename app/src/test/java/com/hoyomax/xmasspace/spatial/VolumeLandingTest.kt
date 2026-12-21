package com.hoyomax.xmasspace.spatial

import org.junit.Assert.*
import org.junit.Test

class VolumeLandingTest {
    @Test fun transientAnimatorFailureRetriesOnceReadyAndDoesNotRepeatWish(){
        step(0f,true,hit=false)
        val a=step(.2f,true)
        assertTrue(a.mayPlay)
        a.retryPlayback()
        assertFalse(step(.22f,true).mayPlay)
        assertTrue(step(.28f,true).mayPlay)
        assertTrue(a.openWish(15))
        assertFalse(a.openWish(15))
        repeat(4){ a.retryPlayback() }
        assertFalse(step(1.1f,true).mayPlay)
        step(1.2f,true,hit=false)
        assertTrue(step(1.6f,true).mayPlay)
        assertTrue(a.openWish(15))
    }

    private val world = VolumeWorld()
    private fun step(t: Float, visible: Boolean, hit: Boolean = true, first: Boolean = false): VolumeWorld.Lane {
        world.begin(t,0f,1.6f,0f,0f)
        world.advance(0,0,!hit,hit,false,visible,.1f,1.8f,-1.1f,1f,first)
        world.finish()
        return world.lanes[0]
    }
    @Test fun treeHatResumesBurstAndGoldLettersAfterShortDropout() {
        step(1f,true,hit=false)
        assertTrue(step(1.3f,true).fresh)
        assertFalse(step(1.39f,false).active)
        assertEquals(0,world.solid.used)
        val a = step(1.56f,true)
        assertTrue(a.active)
        assertFalse(a.fresh)
        assertEquals(.26f,a.age,.001f)
        assertTrue(world.solid.used>0)
        assertFalse(step(1.67f,false).active)
        assertTrue(step(1.80f,true).active)
        assertEquals(1.30f,a.start,.001f)
        assertTrue(step(3.5f,true).active)
        assertFalse(step(5.7f,true).active)
    }
    @Test fun invisibleTouchdownDefersFirstVisibleBurstOnce() {
        step(1f,true,hit=false)
        assertFalse(step(1.3f,false).fresh)
        assertTrue(step(1.49f,true).fresh)
        assertFalse(step(1.51f,true).fresh)
    }
    @Test fun oldLandingCannotRestartOnReentryOrEffectsToggle() {
        step(1f,true,hit=false)
        assertTrue(step(1.1f,true).fresh)
        step(1.2f,false)
        assertFalse(step(2.3f,true).active)
        assertFalse(step(2.4f,true).fresh)
        world.clear()
        assertFalse(step(3f,false,first=true).fresh)
        assertFalse(step(3.1f,true).active)
        step(4f,true,hit=false)
        assertTrue(step(4.4f,true).fresh)
    }
}
