package com.hoyomax.xmasspace.spatial

import org.junit.Test
import org.junit.Assert.*
import java.io.*

class ImpactShowTest {
    @Test fun allSixAreDistinctBoundedAndRetireOnTime() {
        val seen=hashSetOf<Int>()
        for(key in 12..17) {
            val w=VolumeWorld()
            var peak=0
            replay(w,key,1,90){i->
                for(buf in arrayOf(w.solid,w.light)){
                    assertEquals(0,buf.dropped)
                    for(k in 0 until buf.used step 4)for(d in 0..2)assertTrue(Float.fromBits(buf.packed[k+d]).isFinite())
                }
                peak=maxOf(peak,w.solid.used)
                if(i==28)assertTrue(seen.add(w.solid.packed.contentHashCode()))
            }
            assertTrue(peak>1200)
            assertEquals(0,w.solid.used)
            assertEquals(0,w.light.used)
        }
    }
    @Test fun fourConcurrentHitsDoNotClipBuffers(){
        for(key in 12..17){
            val w=VolumeWorld()
            replay(w,key,4,90){i->
                assertEquals("key $key at $i",0,w.solid.dropped+w.light.dropped)
            }
        }
    }
    companion object {
        private fun replay(w:VolumeWorld,key:Int,count:Int,hz:Int,callback:(Int)->Unit){
            for(i in -hz/3..hz*2){
                val t=i.toFloat()/hz
                w.begin(1f+t,0f,1.55f,2f,0f)
                for(j in 0 until count){
                    w.advance(6+j,12+(key-12+j)%6,t<0f,t>=0f,false,true,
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
                var solid=0;var light=0;var drops=0
                DataOutputStream(File(args[0],"impact$key.bin").outputStream().buffered()).use{out->
                    replay(w,key,1,60){
                        solid=maxOf(solid,w.solid.used/12)
                        light=maxOf(light,w.light.used/12)
                        drops+=w.solid.dropped+w.light.dropped
                        for(buf in arrayOf(w.solid,w.light)){
                            out.writeInt(buf.used)
                            for(i in 0 until buf.used)out.writeInt(buf.packed[i])
                        }
                    }
                }
                println("key=$key peakTriangles=$solid light=$light dropped=$drops")
            }
        }
    }
}
