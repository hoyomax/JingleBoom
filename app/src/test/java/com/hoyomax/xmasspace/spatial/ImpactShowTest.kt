package com.hoyomax.xmasspace.spatial

import org.junit.Test
import org.junit.Assert.*
import java.io.*

class ImpactShowTest {
    @Test fun snowDispersesAndOtherItemsNeverBreak() {
        for(key in 12..17) {
            val w=VolumeWorld()
            var peak=0
            replay(w,key,1,90){i->
                for(buf in arrayOf(w.solid,w.light)){
                    assertEquals(0,buf.dropped)
                    for(k in 0 until buf.used step 4)for(d in 0..2)assertTrue(Float.fromBits(buf.packed[k+d]).isFinite())
                }
                peak=maxOf(peak,w.solid.used)
                if(key==12 && i==18) {
                    var left=0f;var right=0f
                    for(k in 0 until w.solid.used step 4){
                        val x=Float.fromBits(w.solid.packed[k])
                        left=minOf(x,left);right=maxOf(x,right)
                    }
                    assertTrue(right-left>.32f)
                }
                if(key!=12 || i>125)assertEquals(0,w.solid.used+w.light.used)
            }
            if(key==12)assertTrue(peak>1200)
            assertEquals(0,w.solid.used)
            assertEquals(0,w.light.used)
        }
    }
    @Test fun fourConcurrentSnowHitsDoNotClipBuffers(){
        val w=VolumeWorld()
        replay(w,12,4,90){i->
            assertEquals("frame $i",0,w.solid.dropped+w.light.dropped+w.flight.dropped)
        }
    }
    @Test fun fiveFullHeadGiftsUseOnlyTheirAssignedHatTrails(){
        for(id in 1..5){
            val cover=requireNotNull(HeadCover.forProp(id))
            assertTrue(cover.effect in 0..11)
            val w=VolumeWorld()
            for(i in 0..42){
                val t=i/90f
                w.begin(t,0f,1.55f,2f,0f)
                w.advance(0,cover.effect,true,false,false,true,.9f*t,1.4f,.8f-t,1f,false)
                w.finish()
                if(i>3)assertTrue(w.flight.used>0)
                assertEquals(0,w.solid.dropped+w.light.dropped+w.flight.dropped)
                assertFalse(w.lanes.drop(10).any{it.active})
            }
        }
    }
    companion object {
        private fun replay(w:VolumeWorld,key:Int,count:Int,hz:Int,callback:(Int)->Unit){
            for(i in -hz/3..hz*2){
                val t=i.toFloat()/hz
                w.begin(1f+t,0f,1.55f,2f,0f)
                for(j in 0 until count){
                    w.advance(6+j,key,t<0f,t>=0f,false,true,
                        maxOf(0f,-t*1.69f),1.55f+minOf(0f,t*1.16f),maxOf(0f,-t*3f),1f,false)
                }
                w.finish()
                w.solid.seal();w.light.seal()
                callback(i)
            }
        }
        @JvmStatic fun main(args:Array<String>){
            for(key in 12..17) {
                val w=VolumeWorld()
                val cover=HeadCover.forProp(key-12)
                var solid=0;var light=0;var drops=0
                DataOutputStream(File(args[0],"impact$key.bin").outputStream().buffered()).use{out->
                    for(i in -20..120){
                        val t=i/60f
                        w.begin(1f+t,0f,1.55f,2f,0f)
                        if(cover==null){
                            w.advance(6,12,t<0f,t>=0f,false,true,maxOf(0f,-t*1.69f),
                                1.55f+minOf(0f,t*1.16f),maxOf(0f,-t*3f),1f,false)
                        }else{
                            w.advance(0,cover.effect,t<0f,false,false,true,maxOf(0f,-t*1.69f),
                                1.55f+minOf(0f,t*1.16f)-.092f,maxOf(0f,-t*3f),1f,false)
                        }
                        w.finish()
                        solid=maxOf(solid,w.solid.used/12)
                        light=maxOf(light,w.light.used/12)
                        drops+=w.solid.dropped+w.light.dropped+w.flight.dropped
                        for(buf in arrayOf(w.solid,w.light)){
                            out.writeInt(buf.used)
                            for(i in 0 until buf.used)out.writeInt(buf.packed[i])
                        }
                    }
                }
                println("key=$key hatTrail=${cover?.effect} peakTriangles=$solid light=$light dropped=$drops")
            }
        }
    }
}
