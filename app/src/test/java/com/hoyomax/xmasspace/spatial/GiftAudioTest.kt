package com.hoyomax.xmasspace.spatial

import org.junit.Assert.*
import org.junit.Test

class GiftAudioTest {
    @Test fun eighteenPairsAndNoRepeat() {
        val s=GiftSounds()
        for(key in 0..17){
            assertEquals(key,s.grab(key,false))
            assertEquals(-1,s.arrived())
            s.drop(key,3f)
            assertEquals(-1,s.seat(3.19f))
            assertEquals(key,s.seat(3.20f))
            assertEquals(-1,s.seat(3.35f))
            assertEquals(-1,s.grab(key,true))
            assertEquals(key,s.arrived())
            assertEquals(-1,s.arrived())
        }
    }

    @Test fun cancelAndRegrabDoNotTransferSound() {
        val s=GiftSounds()
        s.grab(14,true)
        s.clear()
        assertEquals(-1,s.arrived())
        s.grab(14,false)
        assertEquals(-1,s.seat(99f))
        s.drop(14,99f)
        s.clear()
        assertEquals(-1,s.seat(100f))
        assertEquals(13,s.grab(13,false))
        assertEquals(-1,s.arrived())
    }

    @Test fun wishTracksActorStartAndSurvivesVisibilityLoss() {
        val w=VolumeWorld()
        for(clip in 0..17){
            w.clear()
            fun frame(t:Float,hit:Boolean,visible:Boolean=true){
                w.begin(t,0f,1.6f,0f,0f)
                w.advance(0,giftEffect(clip),!hit,hit,false,visible,.25f,1.6f,-2f,1f,false)
            }
            val lane=w.lanes[0]
            frame(.1f,false)
            assertFalse(lane.openWish(clip))
            if(clip==12) {
                lane.active=true
                assertFalse(lane.openWish(clip))
                continue
            }
            frame(.25f,true)
            frame(.36f,true)
            assertTrue(lane.openWish(clip))
            assertFalse(lane.openWish(clip))
            frame(.38f,true,false)
            frame(.41f,true)
            assertFalse(lane.openWish(clip))
            frame(.90f,false)
            frame(1.25f,true)
            assertTrue(lane.openWish(clip))
        }
    }

    @Test fun distanceAndHeadRotationFollowTheListener(){
        val m=ListenerMix()
        val p=GiftPose().apply{set(.8f,0f,0f)}
        assertEquals(1f,m.pan(p,m.distance(p)),.001f)
        m.pose(0f,0f,0f,0f,1f,0f,0f)
        assertEquals(-1f,m.pan(p,m.distance(p)),.001f)
        m.pose(0f,0f,0f,0f,0f,.707107f,.707107f)
        p.set(0f,1f,0f)
        assertEquals(1f,m.pan(p,m.distance(p)),.001f)
        assertEquals(1f,m.gain(0f),.001f)
        assertTrue(m.gain(4.5f) in .64f.. .70f)
        assertTrue(m.gain(1f)>m.gain(3f))
        assertEquals(0f,m.gain(Float.NaN),.0f)
        assertTrue(m.headroom(3f)<m.headroom(1f))
        assertTrue(m.headroom(14f)>0f)
    }
}
