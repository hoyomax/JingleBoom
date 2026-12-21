package com.hoyomax.xmasspace.spatial

import com.hoyomax.xmasspace.content.PlayCosts
import kotlin.math.*
import org.junit.Assert.*
import org.junit.Test

class PlayPerformanceTest {
    @Test fun backKeysAlwaysReturnAndActiveCapNeverHides() {
        val v=NoelVisibility()
        var total=0;var changes=0;var minKeys=18;var maxKeys=0
        var previous=0
        val eyeX=.412f*cos(.452f)-.992f*sin(.452f)
        val eyeZ=.412f*sin(.452f)+.992f*cos(.452f)
        for(f in 0 until 540) {
            val a=7f*2f*PI.toFloat()*f/540
            val y=.314f*cos(a)+eyeZ*sin(a)
            val z=eyeZ*cos(a)-.314f*sin(a)
            val diff=v.sample(eyeX,y,z,-1)
            assertEquals(previous xor v.hidden,diff)
            previous=v.hidden
            val count=Integer.bitCount(v.hidden)
            total+=count;changes+=Integer.bitCount(diff)
            minKeys=min(minKeys,count);maxKeys=max(maxKeys,count)
            for(i in 0..17) {
                val theta=(i-2)*NoelWheel.STEP
                if(z*cos(theta)-y*sin(theta)>.30f)assertEquals(0,v.hidden and (1 shl i))
            }
        }
        println("Noel sweep 540 frames hidden=$total of 9720 keys min=$minKeys max=$maxKeys toggles=$changes")
        assertTrue(total>540*4)
        val far=Integer.numberOfTrailingZeros(v.hidden)
        assertTrue(far<18)
        v.sample(0f,0f,1.1f,11)
        assertEquals(0,v.hidden and (1 shl 11))
        for(p in arrayOf(floatArrayOf(1f,0f,1f),floatArrayOf(0f,0f,.65f),floatArrayOf(Float.NaN,0f,1f))) {
            v.sample(p[0],p[1],p[2],-1)
            assertEquals(0,v.hidden)
        }
    }
    @Test fun occludedCapsAreBlockedForBothEyesEvenAtTheCorners() {
        val v=NoelVisibility()
        var rays=0
        for(x in listOf(-.24f,-.11f,-.07f,0f,.07f,.11f,.24f))for(d in listOf(.70f,1.1f,2.1f,4f)) {
            for(step in 0..36) {
                val eyeAngle=.173f*step
                val y=d*sin(eyeAngle);val z=d*cos(eyeAngle)
                v.sample(x,y,z,-1)
                for(i in 0..17) {
                    if(v.hidden and (1 shl i)==0)continue
                    val a=(i-2)*NoelWheel.STEP
                    for(j in 0..15)for(eye in listOf(-.042f,.042f)) {
                        val px=if(j and 1==0)-.0811f else .0811f
                        val h=if(j and 2==0)-.0811f else .0811f
                        val r=if(j and 4==0).5432f else .594f
                        val py=h*cos(a)-r*sin(a);val pz=h*sin(a)+r*cos(a)
                        val vy=y+(if(j and 8==0)-.03f else .03f)-py
                        val vz=z-pz
                        // Intersect the inscribed cylinder independently.
                        val b=py*vy+pz*vz
                        val c=py*py+pz*pz-.53f*.53f
                        val k=vy*vy+vz*vz
                        val t=(-b-sqrt(b*b-k*c))/k
                        assertTrue(t in 0f..1f)
                        assertTrue(abs(px+t*(x+eye-px))<.096f)
                        rays++
                    }
                }
            }
        }
        println("Noel occlusion samples=$rays")
        assertTrue(rays>10000)
    }
    @Test fun simulatedHandRepeatsRestoreOriginalJointsOnly() {
        val cache=StageHands()
        val input=FloatArray(SimFrame.CROWD_INPUT_SIZE){it.toFloat()}
        assertFalse(cache.restore(input,true))
        cache.save(input)
        input.fill(-1f)
        assertTrue(cache.restore(input,true))
        for(j in input.indices)assertEquals(if(j<72)j.toFloat() else -1f,input[j],0f)
        input[0]=0f;input[36]=0f;input[37]=999f
        assertTrue(cache.restore(input,true))
        assertEquals(37f,input[37],0f)
        assertFalse(cache.restore(input,false))
        assertFalse(cache.restore(input,true))
    }
    @Test fun depthOrderingIsReservedForOrdinaryWornHats() {
        for(index in 1..12) {
            val style=SimFrame.STYLE_COUNT+index-1
            for(phase in -1..4) {
                val expected=phase==3 && index !in setOf(3,4,6,9,10)
                assertEquals(expected,HatPass.ordered(style,phase,false))
                assertFalse(HatPass.ordered(style,phase,true))
            }
        }
    }
    @Test fun costWindowDoesNotLogEveryFrameOrKeepPauseTime() {
        val p=PlayCosts()
        fun sample(n:Long,dt:Float)=p.frame(n,dt,n,n+10,n+10,n+30,n+40,n+70,n+80,15,true,6,true,2,47)
        assertNull(sample(1L,.01f))
        assertNull(sample(3_000_000_001L,.5f))
        for(i in 1..199)assertNull(sample(3_000_000_001L+i*10_000_000L,.01f))
        val report=sample(5_000_000_001L,.01f)!!
        assertTrue(report.contains("hidden10=60") && report.contains("ageMs=47"))
        assertNull(sample(5_010_000_001L,.01f))
    }
}
