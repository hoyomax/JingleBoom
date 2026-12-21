package com.hoyomax.xmasspace.spatial

import org.junit.Assert.*
import org.junit.Test

class GiftEffectsTest {
    @Test fun fixedAcrossAllSlotsAndNoOverlapBetweenPromotedGifts() {
        val out=SimFrame.createDisplayBuffer()
        for(slot in 0 until SimFrame.HAT_COUNT) {
            val keys=IntArray(5) { i ->
                out[SimFrame.OUT_HAT_STYLE_BASE+slot]=(((i+1) shl 4) or 3).toFloat()
                val fit=HeadCover.read(out,slot)!!
                assertEquals(13+i,fit.key)
                fit.effect
            }
            assertArrayEquals(intArrayOf(2,11,1,6,4),keys)
            assertEquals(5,keys.toSet().size)
        }
        for(k in 0..12)assertEquals(k,giftEffect(k))
    }

    @Test fun distinctTrailMeshesForIdenticalPath() {
        val hashes=mutableSetOf<Int>()
        val w=VolumeWorld()
        for(k in 0..11) {
            w.clear()
            for(n in 0..44) {
                val t=(n-44)/72f
                w.begin(t+2f,0f,1.6f,0f,0f)
                w.advance(0,k,true,false,false,true,.60f+3.8f*t,1.35f+.35f*t,-2f-.32f*t,1f,n==0)
                w.finish()
            }
            assertEquals(0,w.solid.used+w.light.used)
            val g=w.flight
            assertTrue(g.used>0)
            assertEquals(0,g.dropped)
            assertTrue(hashes.add(g.packed.copyOf(g.used).contentHashCode()))
            val tiles=mutableSetOf<Int>()
            for(i in 0 until g.used step 24) {
                val u=Float.fromBits(g.packed[i+4]);val v=Float.fromBits(g.packed[i+5])
                tiles.add((v*4).toInt()*4+(u*4).toInt())
            }
            assertTrue("Missing detail in hat $k",tiles.contains(k+3))
            assertTrue(2 in tiles && 3 in tiles)
        }
    }

    @Test fun boundedFlightBatchAtEveryTierWithOverlappingFireTrails() {
        val w=VolumeWorld()
        for(hz in listOf(30,72,90,120))for(n in 1..6){
            w.clear()
            for(j in 0..hz){
                val t=j.toFloat()/hz
                w.begin(t,0f,1.6f,0f,0f)
                for(i in 0 until n) w.advance(i,2,true,false,false,true,0f,1.6f,-.4f-3*t,1f,j==0)
                w.finish()
                val g=w.flight
                assertEquals(0,g.dropped)
                assertEquals(0,g.used%24)
                assertTrue(g.used<=768*12)
                if(j>hz/2)assertTrue(g.used>n*24)
                for(i in 0 until g.used step 6) {
                    for(d in 0..2)check(Float.fromBits(g.packed[i+d]).isFinite())
                    for(d in 4..5)check(Float.fromBits(g.packed[i+d]) in 0f..1f)
                }
            }
        }
        w.clear()
        assertEquals(0,w.flight.used)
    }

    @Test fun failedTextureStreamKeepsTheLegacyFallbackVisible() {
        val w=VolumeWorld()
        w.atlasReady=false
        for(i in 0..20) {
            w.begin(i/72f,0f,1.6f,0f,0f)
            w.advance(0,2,true,false,false,true,.12f*i,1.6f,-2f,1f,i==0)
            w.finish()
        }
        assertTrue(w.solid.used>0 && w.light.used>0)
        assertEquals(0,w.flight.used)
    }

    @Test fun fiveSimultaneousGiftsCarryTheirOwnTitleAndFollowMovingHeads() {
        val w=VolumeWorld()
        val keys=IntArray(5)
        for(n in 0..200) {
            val t=n/72f
            w.begin(t,0f,1.6f,0f,0f)
            for(i in keys.indices) {
                val fly=n<30
                val key=HeadCover.forProp(i+1)!!.effect
                if(n==0)keys[i]=key
                assertEquals(keys[i],key)
                val x=.35f*i-.8f+.1f*t
                w.advance(i,key,fly,!fly,false,true,x,1.6f,-1f,1f,n==0)
                val a=w.lanes[i]
                a.crest=HeadCover.forProp(i+1)!!.crest
                assertEquals(n==30,a.fresh)
                assertEquals(!fly,a.active)
                assertEquals(x,a.x,.00001f)
                assertTrue(w.titleLift(a)>=a.crest)
            }
            w.finish()
            assertEquals(0,w.solid.dropped+w.light.dropped+w.flight.dropped)
        }
        assertEquals(5,keys.toSet().size)
    }
}
